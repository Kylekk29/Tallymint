"""Operator-only merchant account console.

Run inside the Tallymint app container through the host wrapper
``admin_accounts.sh``. This is intentionally a shell/terminal tool, not an
authenticated HTTP admin endpoint: the OS/container operator owns execution.
"""
import argparse
import getpass
import json
import os
import re
from datetime import datetime, timedelta, timezone

try:
    from . import app, admin_directory, access_guards, billing, commercial_policy, deletion_journal
except ImportError:
    import app
    import admin_directory
    import access_guards
    import billing
    import commercial_policy
    import deletion_journal


class AccountDeletionError(Exception):
    """A safe, operator-readable refusal before any deletion is committed."""


def _hkt_text(timestamp):
    hkt = timezone(timedelta(hours=8))
    return datetime.fromtimestamp(timestamp, hkt).strftime("%Y-%m-%d %H:%M HKT")


def _safe_text(value, limit=180):
    text = "".join(" " if ord(ch) < 32 else ch for ch in str(value or "")).strip()
    return text[:limit]


def _actor_name(value):
    actor = _safe_text(value, 60)
    return re.sub(r"[^A-Za-z0-9 ._@-]+", "_", actor).strip() or "cli-operator"


def list_merchants():
    """Return safe merchant summary DTOs across the whole database."""
    rows, page = [], 1
    with app.db() as c:
        while True:
            result = admin_directory.query(
                app, c, {"page": page, "page_size": 100, "sort": "account"}, role="operator")
            rows.extend(result["shops"])
            if page >= result["pagination"]["pages"]:
                return rows
            page += 1


def print_merchants(rows):
    if not rows:
        print("未有商戶帳戶。")
        return
    print("  #  登入帳號                 店名／店主                              方案       狀態")
    print("  -- ------------------------ --------------------------------------- ---------- ----------")
    for index, row in enumerate(rows, 1):
        shop_name = _safe_text(row.get("shop_name") or "未提供店名", 24)
        owner_name = _safe_text(row.get("owner_name") or "未知", 16)
        label = shop_name + "／" + owner_name
        print(f"{index:>3}. {row['user']:<24} {label:<39} {row.get('plan_label') or row.get('plan') or '未知':<10} {row.get('status_label') or row.get('status') or '未知'}")


def _select_merchant(rows):
    raw = input("輸入商戶編號或登入帳號（q 取消）: ").strip()
    if raw.lower() in ("", "q", "quit", "cancel"):
        return None
    if raw.isdigit():
        index = int(raw)
        return rows[index - 1] if 1 <= index <= len(rows) else None
    matches = [row for row in rows if row["user"].lower() == raw.lower()]
    return matches[0] if len(matches) == 1 else None


def schedule_deletion(admin_app, c, user, actor, reason=""):
    """Schedule deletion in one transaction, mirroring merchant self-deletion.

    Only access revocation, retention scheduling and audit are performed now.
    The encrypted backup and the retention purge remain governed by policy.
    """
    actor = _actor_name(actor)
    reason = _safe_text(reason, 180)
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT * FROM shops WHERE user=?", (user,)).fetchone()
        if not row:
            raise AccountDeletionError("找不到這個商戶登入帳號")
        if row["status"] == "deletion_scheduled":
            raise AccountDeletionError("此帳戶已經排程刪除")
        if os.environ.get("TALLY_ENABLE_STRIPE", "0") == "1" and row["stripe_subscription"]:
            raise AccountDeletionError("此帳戶有 Stripe 訂閱；請先取消訂閱，再由正式流程刪除")

        policy = commercial_policy.active(c)
        retention_days = int(policy.get("retention_days", 90))
        backup_days = int(policy.get("backup_retention_days", 30))
        requested = admin_app.now()
        purge_after = requested + retention_days * 86400
        backup_until = requested + backup_days * 86400

        # The journal is outside the restorable DB and is intentionally
        # fail-closed if the transaction below is interrupted.
        deletion_journal.record(admin_app.DATA, user, requested)
        c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user=?", (user,))
        c.execute("""INSERT INTO account_deletions(user,requested,purge_after,backup_until)
                     VALUES(?,?,?,?) ON CONFLICT(user) DO UPDATE SET
                     requested=excluded.requested,
                     purge_after=excluded.purge_after,
                     backup_until=excluded.backup_until""",
                  (user, requested, purge_after, backup_until))
        billing.close_deleted_shop_requests(c, user, requested)
        access_guards.revoke_deleted_shop_access(c, user, staff_enabled=True)
        previous_status = row["status"]
        detail = (f"admin operator CLI deletion scheduled by {actor}; previous_status={previous_status}; "
                  f"data retention {retention_days} days; backups expire within {backup_days} days")
        if reason:
            detail += "; reason: " + reason
        admin_app.audit(c, "shop.delete", admin_app.digest(user)[:16], detail)
        c.commit()
    except Exception:
        c.rollback()
        raise
    return {
        "user": user, "actor": actor, "requested": requested,
        "previous_status": previous_status,
        "purge_after": purge_after, "backup_until": backup_until,
        "data_retention_days": retention_days, "backup_retention_days": backup_days,
        "reason": reason,
    }


def recover_deletion(admin_app, c, user, actor, reason=""):
    """Recover any scheduled deletion before its purge deadline.

    The server owner has explicitly authorized operator recovery regardless of
    whether the deletion was requested by the merchant or scheduled from a
    shell tool. Purged accounts and deadlines already reached are still refused.
    """
    actor = _actor_name(actor)
    reason = _safe_text(reason, 180)
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT * FROM shops WHERE user=?", (user,)).fetchone()
        if not row:
            raise AccountDeletionError("找不到這個商戶（可能已被清除）")
        if row["status"] != "deletion_scheduled":
            raise AccountDeletionError("此帳戶不是已排程刪除")
        deletion = c.execute(
            "SELECT requested,purge_after,backup_until FROM account_deletions WHERE user=?",
            (user,)).fetchone()
        if not deletion:
            raise AccountDeletionError("找不到刪除排程")
        now = admin_app.now()
        if deletion["purge_after"] <= now:
            raise AccountDeletionError("保留期已到，不能再由 CLI 復原；請由備份還原流程處理")
        audit_row = c.execute(
            "SELECT detail FROM admin_audit WHERE action='shop.delete' AND target=? ORDER BY id DESC LIMIT 1",
            (admin_app.digest(user)[:16],)).fetchone()
        detail = audit_row["detail"] if audit_row else ""
        match = re.search(r"(?:^|; )previous_status=([a-z_]{1,24})", detail)
        previous_status = match.group(1) if match else ""
        origin = ("merchant-requested" if "merchant-requested" in detail
                  else "admin-cli" if ("admin CLI deletion scheduled by" in detail
                                        or "admin operator CLI deletion scheduled by" in detail)
                  else "unknown")
        if not previous_status or previous_status == "deletion_scheduled":
            # Older admin-script and merchant self-service schedules did not
            # persist the previous status. Infer effective access from the
            # retained deadline; the operator can still correct it manually.
            previous_status = "active" if row["until"] > now else "expired"
        c.execute("UPDATE shops SET status=? WHERE user=? AND status='deletion_scheduled'",
                  (previous_status, user))
        c.execute("DELETE FROM account_deletions WHERE user=?", (user,))
        recovery_detail = (f"admin operator CLI recovered scheduled deletion by {actor}; "
                           f"original_schedule={origin}; restored_status={previous_status}; reason: {reason}")
        admin_app.audit(c, "shop.delete.recover", admin_app.digest(user)[:16], recovery_detail)
        c.commit()
    except Exception:
        c.rollback()
        raise
    journal_error = None
    try:
        deletion_journal.remove(admin_app.DATA, user)
    except Exception as error:
        journal_error = type(error).__name__
    return {
        "user": user, "actor": actor, "requested": deletion["requested"],
        "previous_status": previous_status, "reason": reason,
        "purge_after": deletion["purge_after"], "backup_until": deletion["backup_until"],
        "journal_cleanup_error": journal_error,
    }


def immediate_purge(actor, user, reason=""):
    """Bypass retention and permanently purge one merchant from the live system.

    The existing expiry purge function performs the same file/media and DB
    cleanup. It is explicitly narrowed to this one user and only run after the
    account is in deletion_scheduled and its purge deadline is forced to now.
    Encrypted historical backups are not selectively rewritten by this CLI.
    """
    actor = _actor_name(actor)
    reason = _safe_text(reason, 180)
    with app.db() as c:
        row = c.execute("SELECT status FROM shops WHERE user=?", (user,)).fetchone()
        if not row:
            raise AccountDeletionError("找不到這個商戶")
        scheduled_now = row["status"] != "deletion_scheduled"
    previous_status = None
    if scheduled_now:
        with app.db() as c:
            scheduled = schedule_deletion(app, c, user, actor, reason or "immediate purge")
        previous_status = scheduled["previous_status"]
    now = app.now()
    with app.db() as c:
        c.execute("BEGIN IMMEDIATE")
        try:
            deletion = c.execute(
                "SELECT requested,purge_after,backup_until FROM account_deletions WHERE user=?",
                (user,)).fetchone()
            if not deletion:
                raise AccountDeletionError("找不到刪除排程")
            c.execute("UPDATE account_deletions SET purge_after=? WHERE user=?", (now, user))
            app.audit(c, "shop.delete.force_purge", app.digest(user)[:16],
                      f"operator CLI forced immediate purge by {actor}; retention bypassed; reason: {reason}")
            c.commit()
        except Exception:
            c.rollback()
            raise
    app.purge_due_accounts(at=now, only_user=user)
    with app.db() as c:
        gone = c.execute("SELECT 1 FROM shops WHERE user=?", (user,)).fetchone() is None
        if gone:
            app.audit(c, "shop.delete.purged", app.digest(user)[:16],
                      f"operator CLI immediate purge completed by {actor}; retention bypassed; reason: {reason}")
            c.commit()
    if not gone:
        raise AccountDeletionError("立即清除未完成；帳戶仍在刪除排程，請檢查 expiry 及 app log")
    return {
        "user": user, "actor": actor, "previous_status": previous_status or "unknown",
        "reason": reason, "purged": True, "requested": deletion["requested"],
    }


def _usage_text(usage, key):
    item = (usage or {}).get(key) or {}
    used, limit = item.get("used"), item.get("limit")
    if not isinstance(used, int):
        return "未知"
    return f"{used} / {'不限' if limit == -1 else limit}"


def check_merchant(user):
    user = user.strip().lower()
    with app.db() as c:
        try:
            info = admin_directory.detail(app, c, user, role="operator")
        except admin_directory.DirectoryError as error:
            print("找不到商戶：", getattr(error, "message", str(error)))
            return
        deletion = c.execute(
            "SELECT requested,purge_after,backup_until FROM account_deletions WHERE user=?",
            (user,)).fetchone()
    print("商戶登入帳號：", info["user"])
    print("店名：", info.get("shop_name") or "未提供店名")
    print("店主：", info.get("owner_name") or "未知")
    print("電郵：", info.get("email_mask") or "未設定電郵", "·", "已驗證" if info.get("email_verified") else "未驗證")
    print("方案：", info.get("plan_label") or info.get("plan") or "未知")
    print("狀態：", info.get("status_label") or info.get("status") or "未知", "·", "有效" if info.get("active") else "無有效授權")
    print("到期：", _hkt_text(info["until"]) if info.get("until") else "未知")
    print("用量：貨品", _usage_text(info.get("usage"), "items"), "· 開單", _usage_text(info.get("usage"), "orders"))
    print("雙重認證：", "已啟用" if info.get("security", {}).get("mfa_enabled") else "未啟用",
          "· 有效登入工作階段", info.get("security", {}).get("active_sessions", "未知"))
    print("最近登入（現存紀錄）：", _hkt_text(info["last_login_at"]) if info.get("last_login_at") else "未有紀錄")
    if deletion:
        print("刪除排程：")
        print("  要求時間：", _hkt_text(deletion["requested"]))
        print("  資料 purge：", _hkt_text(deletion["purge_after"]))
        print("  備份到期：", _hkt_text(deletion["backup_until"]))
    else:
        print("刪除排程：未有")
    records = [item for item in read_cli_records(200) if item.get("user") == user]
    if records:
        print("最近 operator CLI 紀錄：")
        for item in records[-3:]:
            print(" ", _hkt_text(int(item.get("at", 0))), item.get("event"), item.get("outcome"),
                  "·", item.get("actor") or "未知")


def _audit_path():
    return app.DATA / "admin-cli-audit.jsonl"


def append_cli_record(record):
    """Append a no-secret operator record after a committed deletion."""
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
    fd = os.open(str(_audit_path()), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def read_cli_records(limit=20):
    try:
        lines = _audit_path().read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    records = []
    for line in lines[-max(1, min(int(limit), 200)):]:
        try:
            item = json.loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(item, dict):
            records.append(item)
    return records


def show_cli_records(limit=20):
    records = read_cli_records(limit)
    if not records:
        print("未有 operator CLI 操作紀錄。")
        return
    print("時間（香港）              操作                 操作者        商戶        結果")
    for item in records:
        stamp = _hkt_text(int(item.get("at", 0)))
        print(f"{stamp}  {item.get('event','未知'):<20} {str(item.get('actor','未知'))[:12]:<12} "
              f"{str(item.get('user','未知'))[:12]:<12} {item.get('outcome','未知')}")
        if item.get("reason"):
            print("    原因：" + _safe_text(item["reason"], 180))


def _delete_flow(actor):
    rows = list_merchants()
    print_merchants(rows)
    if not rows:
        return
    try:
        shop = _select_merchant(rows)
    except EOFError:
        print("已取消。")
        return
    if shop is None:
        print("找不到相符商戶，已取消；未有改動。")
        return
    if shop.get("status") == "deletion_scheduled":
        print("此帳戶已經排程刪除，未有改動。")
        return
    print()
    print("已選商戶：", shop["user"])
    print("店名：", shop.get("shop_name") or "未提供店名")
    print("店主：", shop.get("owner_name") or "未知")
    print("狀態：", shop.get("status_label") or shop.get("status") or "未知")
    print("這會即時封鎖商戶、員工及所有登入，並安排保留期後清除資料；舊備份會按備份保留期過期。")
    expected = "DELETE " + shop["user"]
    try:
        typed = input(f"如確認，請完整輸入「{expected}」（其他輸入取消）: ").strip()
    except EOFError:
        print("已取消。")
        return
    if typed != expected:
        print("確認字串不符，已取消；未有改動。")
        return
    try:
        reason = _safe_text(input("原因（選填，會寫入 audit；直接 Enter 跳過）: "), 180)
    except EOFError:
        reason = ""
    try:
        with app.db() as c:
            info = schedule_deletion(app, c, shop["user"], actor, reason)
    except AccountDeletionError as error:
        print("未能安排刪除：", error)
        return
    record = {
        "at": info["requested"], "event": "merchant.deletion.scheduled",
        "outcome": "scheduled", "actor": info["actor"], "user": info["user"],
        "previous_status": info["previous_status"],
        "data_retention_days": info["data_retention_days"],
        "backup_retention_days": info["backup_retention_days"],
        "purge_after": info["purge_after"], "backup_until": info["backup_until"],
        "reason": info["reason"],
    }
    try:
        append_cli_record(record)
    except OSError:
        print("警告：已排程刪除，但 operator CLI 紀錄檔未能寫入；資料庫 admin_audit 已寫入。")
    print("已安排刪除：", info["user"])
    print("即時封鎖商戶、員工、登入及 pending links。")
    print("資料 purge 日期：", _hkt_text(info["purge_after"]))
    print("備份保留：", info["backup_retention_days"], "日（", _hkt_text(info["backup_until"]), "）")
    print("operator CLI 紀錄已寫入：", _audit_path())


def _check_flow():
    rows = list_merchants()
    print_merchants(rows)
    if not rows:
        return
    try:
        shop = _select_merchant(rows)
    except EOFError:
        print("已取消。")
        return
    if shop is None:
        print("找不到相符商戶。")
        return
    print()
    check_merchant(shop["user"])


def _recover_flow(actor):
    rows = [row for row in list_merchants() if row.get("status") == "deletion_scheduled"]
    if not rows:
        print("冇已排程刪除嘅商戶。")
        return
    print("已排程刪除嘅商戶（任何來源；未到 purge 日期即可由 owner／operator 復原）：")
    print_merchants(rows)
    try:
        shop = _select_merchant(rows)
    except EOFError:
        print("已取消。")
        return
    if shop is None:
        print("找不到相符商戶，已取消。")
        return
    expected = "RECOVER " + shop["user"]
    try:
        typed = input(f"如確認復原，請完整輸入「{expected}」（其他輸入取消）: ").strip()
    except EOFError:
        print("已取消。")
        return
    if typed != expected:
        print("確認字串不符，已取消；未有改動。")
        return
    try:
        reason = _safe_text(input("復原原因（選填，會寫入 audit；直接 Enter 跳過）: "), 180)
    except EOFError:
        reason = ""
    try:
        with app.db() as c:
            info = recover_deletion(app, c, shop["user"], actor, reason)
    except AccountDeletionError as error:
        print("未能復原：", error)
        return
    record = {
        "at": app.now(), "event": "merchant.deletion.recovered", "outcome": "recovered",
        "actor": info["actor"], "user": info["user"], "previous_status": info["previous_status"],
        "reason": info["reason"],
    }
    try:
        append_cli_record(record)
    except OSError:
        print("警告：已復原，但 operator CLI 紀錄檔未能寫入；資料庫 admin_audit 已寫入。")
    if info["journal_cleanup_error"]:
        print("警告：帳戶已復原，但 deletion journal 清理失敗（", info["journal_cleanup_error"],
              "）；舊備份還原仍會被阻擋，請檢查 /db/deletion-journal.sqlite3。")
    print("已復原商戶：", info["user"])
    print("原狀態已恢復：", info["previous_status"], "；登入 sessions 仍需商戶重新登入。")


def _purge_flow(actor):
    rows = list_merchants()
    print_merchants(rows)
    if not rows:
        return
    try:
        shop = _select_merchant(rows)
    except EOFError:
        print("已取消。")
        return
    if shop is None:
        print("找不到相符商戶，已取消；未有改動。")
        return
    print()
    print("已選商戶：", shop["user"])
    print("店名：", shop.get("shop_name") or "未提供店名")
    print("店主：", shop.get("owner_name") or "未知")
    print("狀態：", shop.get("status_label") or shop.get("status") or "未知")
    print("⚠ 此操作會跳過資料保留期，立即永久清除資料庫紀錄及本機圖片／付款證明；不可由 CLI 復原。")
    print("   已存在嘅加密歷史備份唔會即時重寫，仍按備份保留政策到期；如需即時清除備份，要另外處理備份儲存。")
    expected = "PURGE " + shop["user"]
    try:
        typed = input(f"如確認立即永久清除，請完整輸入「{expected}」（其他輸入取消）: ").strip()
    except EOFError:
        print("已取消。")
        return
    if typed != expected:
        print("確認字串不符，已取消；未有改動。")
        return
    try:
        reason = _safe_text(input("原因（選填，會寫入 audit；直接 Enter 跳過）: "), 180)
    except EOFError:
        reason = ""
    try:
        info = immediate_purge(actor, shop["user"], reason)
    except AccountDeletionError as error:
        print("未能立即清除：", error)
        return
    try:
        append_cli_record({
            "at": app.now(), "event": "merchant.deletion.purged", "outcome": "purged",
            "actor": info["actor"], "user": info["user"], "reason": info["reason"],
            "previous_status": info["previous_status"],
        })
    except OSError:
        print("警告：已清除，但 operator CLI 紀錄檔未能寫入；資料庫 admin_audit 已寫入。")
    print("已立即永久清除：", info["user"])
    print("資料庫紀錄、本機圖片及付款證明已清除；舊加密備份仍需按備份政策處理。")


def _interactive(actor):
    while True:
        print()
        print("Tallymint 商戶帳戶管理（operator CLI）")
        print("操作者：", actor)
        print("1) 列出商戶")
        print("2) 檢查單一商戶帳戶")
        print("3) 安排刪除商戶（先列示，再揀選及確認）")
        print("4) 復原已排程刪除商戶（未到 purge）")
        print("5) 立即永久清除商戶（跳過保留期，不可復原）")
        print("6) 查看近期 operator CLI 操作紀錄")
        print("0) 離開")
        try:
            choice = input("選擇 [0-6]: ").strip()
        except EOFError:
            print("\n已離開。")
            return 0
        if choice == "1":
            print_merchants(list_merchants())
        elif choice == "2":
            _check_flow()
        elif choice == "3":
            _delete_flow(actor)
        elif choice == "4":
            _recover_flow(actor)
        elif choice == "5":
            _purge_flow(actor)
        elif choice == "6":
            show_cli_records()
        elif choice in ("0", "q", "quit", "exit"):
            print("已離開。")
            return 0
        else:
            print("請輸入 0 至 6。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="列出商戶後離開")
    parser.add_argument("--check", metavar="USER", help="檢查一個商戶帳戶後離開")
    parser.add_argument("--log", nargs="?", const=20, type=int, metavar="N", help="查看最近 N 筆 operator CLI 紀錄")
    args = parser.parse_args(argv)
    if args.list:
        print_merchants(list_merchants())
        return 0
    if args.check:
        check_merchant(args.check)
        return 0
    if args.log is not None:
        show_cli_records(args.log)
        return 0
    return _interactive(_actor_name(os.environ.get("ADMIN_ACTOR") or getpass.getuser()))


if __name__ == "__main__":
    raise SystemExit(main())

# Tallymint — Operator 商戶帳戶 CLI

呢個係**伺服器操作員**用嘅互動 terminal 工具，唔係 `/admin` HTTP 頁面嘅按鈕，亦唔係具名 admin 登入 API。只限有 Docker／shell 權限嘅人使用。工具會用 app 本身嘅資料庫 transaction、權限撤銷、retention、deletion journal 同 audit 流程，唔會直接 `DELETE FROM shops`。

## 更新同啟動

程式碼喺 image 入面，git pull 後要 rebuild 先會有新 CLI：

```sh
cd /opt/tallymint
git pull --ff-only
docker compose -p tallymint up -d --build
docker compose -p tallymint ps
```

你部機而家 Compose project 係 `tallymint`；下文用 `-p tallymint`。如專案名唔同（`docker compose ls` 可以睇到），改用實際名稱。`admin_accounts.sh` 預設用目前目錄嘅 Compose project；如果你有設定 `TALLY_COMPOSE_PROJECT` 或特別 project 名，可以：

```sh
TALLY_COMPOSE_PROJECT=tallymint ADMIN_ACTOR=kyle sh admin_accounts.sh
```

`ADMIN_ACTOR` 係寫入 audit 嘅操作者標籤（預設係 host 嘅 `$USER`）；佢唔係密碼／認證。只有真正有 shell 權限嘅操作員先可以執行。

## 互動 menu

```sh
cd /opt/tallymint
sh admin_accounts.sh
```

會見到：

```text
1) 列出商戶
2) 檢查單一商戶帳戶
3) 安排刪除商戶（先列示，再揀選及確認）
4) 復原已排程刪除商戶（未到 purge）
5) 立即永久清除商戶（跳過保留期，不可復原）
6) 查看近期 operator CLI 操作紀錄
0) 離開
```

### 1 — 列出商戶

顯示 `#`、登入帳號／URL slug、店名、店主、方案及狀態。唔會顯示 email 全文、密碼、token 或客戶資料。

### 2 — 檢查單一商戶

先列示所有商戶，再輸入編號或登入帳號。顯示：

- 店名／店主、遮罩 email、驗證狀態；
- 方案、授權狀態、到期日（HKT）；
- 貨品及開單用量；
- 雙重認證狀態、有效登入工作階段、最近登入；
- 有冇刪除排程（要求時間、資料 purge 日、備份到期日）；
- 最近 operator CLI 操作紀錄。

### 3 — 安排刪除商戶

1. 會先列出全部商戶。
2. 輸入**編號**或**登入帳號**（唔係店名／電郵）。
3. 系統顯示已選帳戶，要求你完整輸入 `DELETE <登入帳號>`，例如 `DELETE example-shop`。
4. 再可選填原因（寫入 audit；可留空）。
5. 成功後：
   - 商戶、員工、登入 sessions、pending links 即時失去存取；
   - `shops.status` 變成 `deletion_scheduled`；
   - `account_deletions` 寫入 `purge_after` 及 `backup_until`（按現行 policy，預設資料 90 日、備份 30 日）；
   - `admin_audit` 寫入 `shop.delete`；`/db/admin-cli-audit.jsonl` 追加一筆紀錄；
   - 舊 business document 仍會保留到 purge，作資料保留及還原防護用途。

刪除前建議先做備份：

```sh
docker compose -p tallymint exec -T backup python server/backup.py
```

`expiry` container 必須 running，否則到 `purge_after` 都唔會執行清除。

### 4 — 復原已排程刪除嘅商戶

只會列出 `deletion_scheduled` 商戶。你需要再完整輸入 `RECOVER <登入帳號>`（例如 `RECOVER example-shop`）及可選原因。Owner 明確授權 operator 可以復原任何來源嘅未到期刪除（包括商戶之前在 UI 自己要求，或由 admin shell script 安排）。

可以復原嘅條件：

- 商戶紀錄仍在，而且未過 `account_deletions.purge_after`；
- 會先讀最新 `admin_audit` 的 `shop.delete` 是否記錄 `previous_status`；如有就照還原。
- 舊 admin script／商戶 self-delete 冇記錄原狀態時，會按當時 `until` 推算：未到期還原 `active`，已到期還原 `expired`；operator 可在 audit 原因註明 override。需要其他歷史狀態可再手動修正。
- 已過 purge 期限或已被清除嘅帳戶唔會喺呢度復原；要用備份還原流程。

成功會：

- 還原原本 `shops.status`；
- 移除 `account_deletions` 排程；
- 移除 `/db/deletion-journal.sqlite3` 對應 intent（讓正式備份還原不被錯誤阻擋）；
- 追加 `admin_audit` 的 `shop.delete.recover` 及 JSONL 紀錄。

**唔會即時恢復舊登入 sessions**：員工及店主需要重新登入。已關閉的 billing requests 及已刪除的 email tokens 唔會自動重建。

### 5 — 立即永久清除商戶（跳過 90 日保留期）

Owner 明確授權 operator 可以跳過保留期，立即清除指定商戶：

1. 輸入 `5`，系統列出全部商戶。
2. 輸入編號或登入帳號。
3. 畫面會警告「跳過資料保留期、立即永久清除、不可由 CLI 復原」。
4. 必須完整輸入 `PURGE <登入帳號>`，例如 `PURGE example-shop`；可選原因。
5. 系統會：
   - 如商戶尚未排程刪除，先以同一安全流程建立排程（即時撤銷 access、sessions、pending links、關閉 billing requests）；
   - 把 `account_deletions.purge_after` 設為現在，然後只針對此商戶執行現有 `purge_due_accounts`；
   - 清除伺服器本機圖片／付款證明、detach billing history、刪除 sessions／public links／email tokens／trial／entitlement snapshots／shop row 等（沿用現有 expiry purge 清理及 FK cascade）；
   - 保留 deletion-journal intent（防止舊備份被還原時把已清除帳戶復活）；
   - 寫 `admin_audit`：`shop.delete.force_purge` 及 `shop.delete.purged`，JSONL 追加 `merchant.deletion.purged`。
6. 舊有**加密歷史備份**唔會即時重寫或抹除；佢仍會按備份保留政策過期。要即時清除備份，需要另外處理備份儲存（唔屬此 CLI 一鍵操作）。
7. 已 purge 後無法在 CLI menu 4 復原；只可以依備份還原流程處理。

### 6 — 查看近期 operator CLI 紀錄

讀取 `/db/admin-cli-audit.jsonl` 最後幾筆，顯示時間（HKT）、event、actor、商戶、結果及原因（如有）。該檔由容器 `tally` 建立，權限 `0600`，只含 operator CLI 嘅操作 metadata（登入帳號、actor、時間及原因）；唔含密碼、email 全文、token 或客戶資料。持久 DB 的 `admin_audit` 同步有 `shop.delete`／`shop.delete.recover` 紀錄（target 用 digest）。

## 非互動輔助命令

```sh
sh admin_accounts.sh --list
sh admin_accounts.sh --check example-shop
sh admin_accounts.sh --log 20
```

`--list`、`--check`、`--log` 都係只讀；刪除、復原及立即 purge 只會經互動 menu 並要求 typed confirmation，冇 `--delete`、`--recover` 或 `--purge` 嘅一鍵參數。

## 唔包括嘅操作

- 唔會刪除或修改 platform admin account；平台 owner 要由管理員頁面「安全設定 → 平台管理員」處理。
- 唔會刪除個別店舖員工；由店主在店舖設定管理。
- 唔會直接永久 purge 帳戶或手動執行備份還原；保留期後由 `expiry` worker purge，備份復原依 [ROLLBACK.md](ROLLBACK.md) 做完整演練。
- 永遠唔好把 `.env`、SQLite DB、備份或此 CLI 的 audit log 貼到公開渠道。

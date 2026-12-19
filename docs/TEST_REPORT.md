# V1.0 測試證據

## 2026-12-19 · Operator CLI：立即永久清除（跳過 retention）

- Code commit `bd91aec0c2a6fbd66dbb5652fbd23ed4fd195d21`。Owner 明確要求 bypass 90-day deletion timer；新增 operator CLI menu 5 `立即永久清除商戶（跳過保留期，不可復原）`，menu 6 查看紀錄。未喺 user server 執行 purge。
- 實作：`immediate_purge` 可處理 active 或已 `deletion_scheduled` 商戶；active 先走 `schedule_deletion`，然後將 `account_deletions.purge_after` 設為 now，呼叫 `app.purge_due_accounts(at=now, only_user=user)`（新 backward-compatible 可選參數），沿用既有 media/proofs/billing history/sessions/public links/email tokens/trial/snapshot/shop 清理及 FK cascade。保留 deletion_journal intent；舊加密備份不重寫，仍按備份 retention 過期。必須完整輸入 `PURGE <登入帳號>`；寫 `shop.delete.force_purge`、`shop.delete.purged`、JSONL `merchant.deletion.purged`。
- 測試：`cd server && python -m unittest test_admin_accounts -v` → **5 tests OK**。新 test 覆蓋 wrong confirmation cancel、active `alpha` 先 schedule 再 purge、已 scheduled `beta` 指定 purge、只清除選定商戶及 local images/proofs、強制 audit、JSONL。另 targeted `test_app.ApiTests.test_account_deletion_removes_sessions_and_local_images`、`test_billing` 兩個 purge tests、`test_trials...deleted_shop_cannot_restart...` → 4 PASS。以上測試要 `TEMP`/`TMP` 指向 workspace executable directory（Windows sandbox 限制）；預設 system temp 不可寫時 SQLite purge `unable to open database file`，設定 workspace TEMP 後 pass。
- CI：`[skip ci]`，exact-SHA Actions NOT RUN（billing/spending limit 仍阻塞）。Repo public（owner confirmed）；安全 history audit 仍未完成。Production NO-GO。

## 2026-12-19 · Owner override：任何未到期刪除可 recover；Docker build 權限固定

- Code commit `3721c23c74d2a56c6d0ddc3d88af3da757030f6a`（owner 明確指示最高權限、任何來源刪除都可 recover）及 Dockerfile commit `b06df2927dd375b6d253cd82d51c640df180c549`。
- `recover_deletion` 不再要求最新 `shop.delete` audit 必須由 operator CLI 建立：任何 `deletion_scheduled` 商戶只要仍存在且未到 `purge_after`，經 operator CLI menu `4` 完整輸入 `RECOVER <登入帳號>` 即可復原。原狀態優先由 audit `previous_status` 取回；舊 admin script／merchant self-delete 冇記錄時，按 `until` 推斷（未到期 `active`，到期 `expired`）。
- 復原保留 purge deadline 保護（已過 `purge_after` 拒絕），成功後移除 `account_deletions`、remove deletion-journal intent、寫 `shop.delete.recover` audit（`original_schedule`）及 JSONL。唔會重建舊 sessions、已關 billing 或已刪 email tokens。
- Tests：`cd server && python -m unittest test_admin_accounts -v` → **4 tests OK**（update 後包括 merchant-requested 可 recover、purge_after 已到仍拒、operator-CLI recovery、原子 schedule）。`py_compile` PASS。之前 clean-snapshot `b73f882` full local acceptance PASS 不包括此新 CLI；今次 delta 未重跑 full acceptance。
- Dockerfile 事故：`umask 077` pull 令 source 600 root-owned，COPY 到 image 後 tally 用戶 import `deletion_journal.py` 出現 PermissionError，app crash-loop。Dockerfile 已加 `chmod -R a+rX /app/server /app/web`；user 回報 app 已恢復、CLI 可執行。Host 臨時修法只 chmod source，不 chmod `.env`。
- 公開狀態：owner 確認刻意將 repo 轉 public。已由 current docs 移除實際商戶登入示例（改用 `example-shop`），但舊 commit history 仍包含；依 owner 指示冇自行 rewrite history。安全掃描 partial：current tracked files 未見真正 token pattern；`.env`／`token.txt` 未出現於 history path；完整 history blob 掃描未完成。CI：`[skip ci]`，exact-SHA Actions **NOT RUN**（billing/spending limit）；Production NO-GO。

## 2026-12-19 · Operator 商戶帳戶 CLI

- Commit `c0abf98087849cb54408464300107ef0741390eb`（base `833f727`）。只加 operator CLI、host wrapper、tests 及 docs；無 production deployment，無喺 user server 執行刪除，無 web/PWA build 變更。
- `cd server && python -m unittest test_admin_accounts -v` → **4 tests OK**：
  - `schedule_deletion` 單 transaction：成功寫 deletion_journal、status、account_deletions、保留 business document、撤銷 sessions/email tokens、admin_audit、previous_status；已排程／不存在帳號會拒絕。
  - Interactive menu 真 `input` flow：選「3 安排刪除」→列商戶→選編號→錯誤確認字串會取消→再選→`DELETE alpha`→原因→成功 schedule；`--list` 顯示兩個商戶、唔顯示未遮罩 email；JSONL 記錄 actor、user、previous_status、原因、outcome。
  - `RECOVER alpha` flow：選「4」→列出 scheduled→錯確認字串會取消→再輸入正確→還原 previous_status、刪 account_deletions 及 deletion_journal intent、寫 `shop.delete.recover` audit＋JSONL；`--check` 顯示遮罩 email 及「刪除排程：未有」。
  - 安全邊界（當時）：merchant-requested deletion 唔可由 CLI recover；`purge_after` 已到唔可 recover。**其後 owner override 已放寬 merchant-requested，只保留 purge deadline 保護（見頂部最新段落）。**
- `python -m py_compile server/admin_accounts.py server/deletion_journal.py server/test_admin_accounts.py`、`bash -n admin_accounts.sh`、`python server/admin_accounts.py --help` PASS。舊 clean-snapshot `b73f882` full local acceptance PASS 唔包括今次新模組；今次 delta 未重跑 full acceptance（owner 要求 fewer tests）。
- 功能：`admin_accounts.sh` host wrapper（Compose exec、TTY/pipe、optional `TALLY_COMPOSE_PROJECT`、`ADMIN_ACTOR`）；`--list`／`--check USER`／`--log [N]` 只讀，互動 menu 1 list、2 check、3 schedule delete（typed `DELETE <user>`）、4 recover（typed `RECOVER <user>`；其後 owner override 放寬為任何未到 purge 來源）、5 JSONL operation log。Doc：`docs/ADMIN_CLI.md`。
- CI／visibility：exact-SHA Actions 今次 **NOT RUN**（commit `[skip ci]`；billing/spending limit 仍阻塞）。該批 push 前 repo 仍 private；其後 owner 確認 public（見頂部）。ignored `token.txt` 未讀取；Production NO-GO。

## 2026-12-19 · Real SMTP failure/retry

- Test/harness commit `ab65f6c184e8c6cf59b7d9b8cda9259f7754ca68`（base `eee858b`；只新增／修改測試，冇 production 程式變更）。Owner 授權 go ahead；無 third-party customer email、無 production deployment。
- `cd server && python -m unittest test_smtp_transport -v` → **4 tests OK**。測試以真正 loopback TCP socket SMTP protocol server，未 mock `send_email`；首次 `MAIL FROM` 回 451 transient failure，之後重試。覆蓋：(1) 初始驗證 mail 真 451 失敗 → 201＋`verification_mail_sent:false`、帳號及未驗證狀態安全、無可用 verify token、無 email 入 log；resend 真 SMTP 成功、由實際 MIME 解出 token 並確認 email。(2) resend 真失敗 503 時保留原有有效 link；成功 replacement 後舊 link 400、新 link 200。(3) password reset 真 SMTP 失敗仍 generic 200/相同 response shape、沒有可用 reset code；retry 真 code 可重設密碼，舊密碼 401、新密碼 200。(4) email change 真失敗 503、舊電郵及驗證狀態不變、沒有 pending email-change token；retry 真 email link 可確認新電郵，舊地址收到真 SMTP 通知（此測試只用 loopback SMTP test server）。
- `tests/browser_server.py` test-only opt-in `TALLY_TEST_REAL_SMTP=1` 使用 app 真正 `smtplib`；`tests/auth_pages.cjs` 新增本地 socket SMTP server 及 390px 真 Chromium flow：`/register` 首次真 451 失敗 → success panel 顯示未能寄出 + `#retry-verification` 可見；按 retry → 真 SMTP 收到 MIME message → 提取 `#verify=` token 開 `/app#verify=...` → `/login?verified=1` →「電郵已驗證成功」。`node --check tests/auth_pages.cjs` PASS；`node tests/auth_pages.cjs` 全套 PASS（包含原有 MFA rotation、R04、deferred、invite/blocked、reset、onboarding）。
- Opt-in live provider smoke：owner-controlled test inbox，app `send_email` 先以關閉 loopback port 觸發真正 `ConnectionRefusedError`，再 restore local Git-ignored `.env` SMTP 設定重試；configured Resend SMTP 接受（程式回報 ACCEPTED）。冇 print 密碼／recipient；沒有 IMAP，所以 inbox receipt 未獨立確認。證據摘要 `.local-pilot/smtp-live-smoke.txt`（ignored、無秘密）。
- Full local acceptance 上次 clean committed snapshot `b73f882` 已 PASS（24 steps、469 server tests、64 skipped、全部 JS/browser）。今次 delta 只係 tests/harness/docs，冇 production code／build asset 改動；按 owner「fewer tests」要求沒有重跑 server full suite 或 full local_acceptance。
- **C08**：real-SMTP failure/retry 已覆蓋；新頁 429 countdown 及 physical devices 仍未 browser／實機驗收，C08 保持 `IMPLEMENTED — TESTS PENDING`。Exact-SHA GitHub Actions 今次 **NOT RUN**（commit 用 `[skip ci]`；billing/spending limit 仍阻塞，之前 `b73f882` runs 50329598544／50329598522 jobs 未開始）。Repo private；`token.txt` ignored 未讀取，公開程序 STOP。Production **NO-GO**。

## 2026-12-18 · SYS-001、SYS-003、全庫 Admin directory；fresh DB

- Code commit `b73f882cf538c35eed799fca3c2d4accff159ec8`（base `faa940cc...`；上述舊資料/handoff 紀錄保留為歷史）。Owner direction: 全新 database，無舊資料 migration；fresh Docker guide 見 [FRESH_DOCKER_DEPLOY.md](FRESH_DOCKER_DEPLOY.md)。
- **SYS-001 server**：`cd server && python -m unittest test_workspaces test_admin_identity -v` → 15 tests OK（workspace 12 含 6 個新 MFA 測項；admin 3）。覆蓋無 MFA `mfa_required:false`、錯密碼唔揭露 MFA、正確密碼後 challenge、錯 TOTP／復原碼、復原碼單次使用、recovery 更新、MFA 重設保持、舊 secret 保留、輪替 successful atomic switch、cancel、expiry、wrong-new-code、recent-session、CSRF、owner/staff/tenant scope、並發 confirm 一個成功一個拒、legacy pending purpose migration、10 次 rate limit。Admin named MFA 原有 suite 仍 PASS。
- **SYS-001 browser**：`node tests/auth_pages.cjs` → PASS（全部舊有 standalone / R04 / deferred verification / invite / reset 流程，加新 MFA 流程：安裝後登入只有正確密碼先顯示 MFA、標籤「雙重認證碼或復原碼」、初始 hidden/not-required、切換帳號及 back 會重置、錯舊 TOTP 保持欄位及清空 aria-invalid、設定頁 QR 輪替、舊 credential 失效、新 TOTP 有效、新復原碼一次用後重放拒絕、目前 session 保持且其他 session 撤銷）。
- **SYS-003**：`node tests/register_layout.cjs` 真 Chromium + 真 loopback HTTPS → **12 scenarios、6773 assertions PASS**（320/360/390/430/768/1024/1440 直向、844×390/740×360 橫向、12 個邊界寬度；grid clipping 修復、長錯誤／成功長 email 換行、Tab 18 站、44px targets、R04、deferred verification、invite 及 disabled policies）。`node tests/auth_pages.cjs` 亦 PASS。
- **Admin directory server**：`cd server && python -m unittest test_admin_directory -v` → 2 tests OK（1,105 synthetic shops，包括 legacy/invalid docs）。實測 >1,000 search、穩定分頁、history/invalid usage 未知、global vs filtered count、filter/sort、exact email only（partial 0）、SQLi/特殊字元、response key/body privacy allowlist、email mask、CSRF、anonymous/merchant 403、auditor capability、indexes。`test_admin_identity` 增加 auditor 可 read-only `shops/query` 但 mutation 仍 403；3 tests PASS。
- **Admin directory browser**：`node tests/admin_directory.cjs` → PASS（真 Chromium，1,007 seeded shops）：pagination page 2、`zz-far-shop` beyond 1,000、店名/店主/完整 email 搜尋、partial email 無結果、usage/verification filter、expiry/account sort、masked email/no private fields、鍵盤開 detail/Escape focus return、500 error/retry、loading aria-busy、320px 無橫向溢出、dialog fit、按鈕 ≥44px、截圖 `browser-artifacts/admin-directory-*.png`。此測試用 Python stdlib seeder，避免依賴 Node 22 未啟用 `node:sqlite`。
- **其他回歸**：`node test.cjs` → **60 test groups passed**；`node tests/merchant_ui.cjs` PASS；`node tests/specs.cjs` PASS；`node tests/p2_browser.cjs` PASS；`node --check` core/ui/test/sw/auth_pages/admin_directory/register_layout PASS；`python build_frontend.py` 及 `python build.py` 生成物一致；PWA cache `tmshop-cloud-v80`；`python validate_tracker.py` PASS（488 IDs，更新後會再跑 `--write-summary`）。
- **Full local acceptance**：`python local_acceptance.py --timeout 1200` on clean committed snapshot `b73f882cf538c35eed799fca3c2d4accff159ec8` → **PASS**（24 steps；報告 `.local-pilot/acceptance-report-b73f882/summary.json`：build／compat-build asset parity、tracker、python syntax、**469 server tests OK（64 skipped）**、`test.cjs` 60 groups、merchant_ui/specs/workbook/V2 smoke、landing/track/catalogue、`auth_pages`、`register_layout`、`admin_directory`、完整 merchant browser 及 p2 browser 全部 PASS；NOT RUN 清單見該 summary：GitHub Actions、PostgreSQL integration、Docker/Compose/Caddy/Windows launcher、physical devices、real SMTP、offsite restore、production deployment）。先前 green 屬於 `7bebde6`，不當作此 SHA 的證據。
- **CI／visibility／production**：`b73f882cf538c35eed799fca3c2d4accff159ec8` 已正常 push main。Exact-SHA `Tallymint CI` run [50329598544](https://github.com/Kylekk29/Tallymint/actions/runs/50329598544) 及 `Static Security Checks` [50329598522](https://github.com/Kylekk29/Tallymint/actions/runs/50329598522) 都完結為 **failure**，但 runner job 未開始、steps 係空，GitHub annotation 指 account billing／spending limit；實際 CI tests **NOT RUN**，不是測試程式碼失敗，冇 CI PASS。因 billing 仍未可用，之後 docs-only commit 用 `[skip ci]`。Repo 仍 private（`gh api`）；ignored `token.txt` 未讀取，公開程序已停止，未改歷史。Production NO-GO：未部署 server、未正式收費、未寄第三方客戶電郵；實體 iPhone/Android、staging Nginx、真 SMTP failure/retry、異地備份完整還原仍未實測。實驗 PostgreSQL admin directory 回 409；舊資料 migration 非本輪要求（owner 全新 database）。

## 2026-12-17 · Production exact origin allowlist acceptance

- Commit `6ca800ee1747938cea9d93b443486f52284017f7`: production write gate accepts `TALLY_ORIGIN` plus default exact `https://tallymint.shop` and `http://localhost` / `http://127.0.0.1` on 5555 and 8000; `TALLY_ALLOWED_ORIGINS` adds validated exact origins; wildcard/path/:443 rejected.
- server test_app 52 tests PASS; test_production_config PASS (7 tests); test_development 11 tests PASS.

## 2026-12-17 · G15 staff customer privacy role acceptance

- Existing suites executed: server.test_staff 9 tests PASS; server.test_workspaces 5 tests PASS; server.test_access_guards 11 tests PASS — role isolation, viewer projection, private docs/images/backups, revocation immediate denial.
- G15 → VERIFIED；P0 72/2/63/63；overall 118/22/106/233/9；UI/UX 42.

## 2026-12-17 · N24 CSV formula-injection protection acceptance

- Commit `0a5a163ca99a9909fb21c69be54cc785300947af`: dangerous formula prefixes incl. whitespace/newline/apostrophe get apostrophe prefix; safe quoted values round-trip; source rows unchanged; BOM; numeric negative unchanged.
- node test.cjs 60 groups PASS.
- N24 → VERIFIED；P0 71/2/63/64；overall 117/22/106/234/9；UI/UX 42.

## 2026-12-17 · G07 IG / WhatsApp contact field acceptance

- Commit `b004d775170e70385869a233d7e71ed3a1aedd76`: optional field boundary validation, saved valid contacts, CSV contains contacts, clear wipes all contact fields, viewer crmEnabled/edit denied; server contact export row includes @amy/phone only with opt-in.
- node test.cjs 59 groups PASS; targeted server unittest exit 0.
- G07 → VERIFIED；P0 70/2/63/65；overall 116/22/106/235/9；UI/UX 42.

## 2026-12-17 · G06 customer shipping defaults switch acceptance

- Commit `6bfb76258becb9a16bf0f7d587f335df10d34dfa`: temporary form picks customer A then B then blank; receiver/tel/where follow selected profile and clear on switch; old order snapshot test retained. F20 toast wait removed as flaky, cart-strip restore assertion kept.
- browser full suite exit 0 port 8971 (TALLY_TEST_CUSTOMERS=1).
- G06 → VERIFIED；P0 69/2/63/66；overall 115/22/106/236/9；UI/UX 42.

## 2026-12-17 · I12 unpaid message guard and stale submit acceptance

- Commit `cd877d6a9369e199692099d51164e637aa80b4ae`: unpaid/partial/cancelled states exclude 收款確認; full paid includes; dm stale messageType rejected without copying.
- node test.cjs 58 groups PASS; merchant_ui PASS.
- I12 → VERIFIED；P0 68/2/63/67；overall 114/22/106/237/9；UI/UX 42.

## 2026-12-17 · I11 reply template privacy allowlist acceptance

- Commit `037b05af36bdfddd0cd854f6e59e2d9f5838f0c2`: 18 reply templates covered; assert no address/phone/note/proof/cost secrets; custom variables address/phone/note/cost/proof rejected.
- node test.cjs 58 groups PASS; merchant_ui PASS.
- I11 → VERIFIED；P0 67/2/63/68；overall 113/22/106/238/9；UI/UX 42.

## 2026-12-17 · G12 customer CSV import UI acceptance

- Commit `007832b9a74576d5e4b37d815d56b2cdbafc653f`: browser upload→mapping→preview→consent→confirm imports 2 customers with unique IDs; second run marks suspected duplicate 2; viewer/editor blocked; test-server TALLY_TEST_CUSTOMERS opt-in.
- browser full suite exit 0 port 8968; node test.cjs 58 groups PASS.
- G12 → VERIFIED；P0 66/2/63/69；overall 112/22/106/239/9；UI/UX 42.

## 2026-12-17 · G02 CRM order origin persistence acceptance

- Commit `ddbf80a8e8117c005747b129c452aa62d121e7b6`: crmOrder returns to original page; same-order re-render after modifications retains origin; direct order clears; stale/deidentified membership and viewer blocked.
- node test.cjs 58 groups PASS; merchant_ui PASS; browser full suite exit 0 port 8966.
- G02 → VERIFIED；P0 65/2/64/69；overall 111/22/107/239/9；UI/UX 42.

## 2026-12-17 · G13 customer export download, minimization and audit acceptance

- Commit `8ea69aea7dab853abb5bf96952785293098482ea`: server audit asserts basic/contacts actor and detail, denied does not add; browser UI default 3-column download, contact opt-in 6-column download.
- targeted server unittest exit 0; browser full suite exit 0 port 8965.
- G13 → VERIFIED；P0 64/2/65/69；overall 110/22/108/239/9；UI/UX 42.

## 2026-12-17 · L03 channel CSV snapshot rename reconciliation

- Commit `9e080091214560941a6de06020a51f36695da7ba`: browser synthetic shop with renamed custom channel catalog while order snapshot remains original; exported sales-channel CSV retains snapshot name and every numeric column equals salesChannelStats.
- browser full suite exit 0 port 8963; node test.cjs 58 groups PASS.
- L03 → VERIFIED；P0 63/2/66/69；overall 109/22/109/239/9；UI/UX 42.

## 2026-12-16 · L04 multiple partial refunds channel acceptance

- Commit `c301ab2bf1259686b29c3db5196421b1f723faf8`: three partial refunds attributed to their event months, snapshot channel label preserved after rename/archive, total refunds 600, Jan revenue not double counted.
- node test.cjs 58 groups PASS.
- L04 → VERIFIED；P0 62/2/67/69；overall 108/22/110/239/9；UI/UX 42.

## 2026-12-16 · G05 pending balance recomputation acceptance

- Commit `4a5da4e396af172e266420f695a3986e1fa2b1b5`: deposit, second payment, receipt reversal, full payment, partial/full refund, cancelled deposit and other-shop money isolation all recompute paymentSummary.due correctly.
- node test.cjs 57 groups PASS.
- G05 → VERIFIED；P0 61/2/68/69；overall 107/22/111/239/9；UI/UX 42.

## 2026-12-16 · G10 new-order duplicate customer hint acceptance

- Commit `5d3e79d0ae9a9c015af875b6fdd69bf5f4a73423`: new-order similar customer warning with names only and required keepDistinct; checkoutCustomer recheck prevents silent new profile; PWA v64.
- node test.cjs 56 groups PASS; merchant_ui PASS; CORRECTION: port 8959 omitted G10 browser assertions after a test patch; restored in 18e332c and port 8961/8963 full suite exit 0 with G10 PASS.
- G10 → VERIFIED；P0 60/2/69/69；overall 106/22/112/239/9；UI/UX 42.

## 2026-12-16 · L13 CSV confirmed-zero-cost marker acceptance

- Commit `8cc957489e4c3ef45c532c869c1d8f044fb8f859`: optional 成本已核實 CSV column round-trips known zero, legacy CSV lacks marker stays unknown, preview/load support, UI mapping selector, PWA v63.
- node test.cjs 55 groups PASS; merchant_ui PASS; browser full suite exit 0 port 8957.
- L13 → VERIFIED；P0 59/2/70/69；overall 105/22/113/239/9；UI/UX 42.

## 2026-12-16 · L08 repeat customer and analytics CSV acceptance

- Commit `aadde8e54b1bd8423276a56e26a15c8faa6d7113`: stable-ID period boundaries (known/repeat/unknown/deleted); browser analytics values equal CSV rows.
- node test.cjs 54 groups PASS; browser full suite exit 0 port 8956 after one earlier F20 toast wait timeout retry.
- L08 → VERIFIED；P0 58/2/71/69；overall 104/22/114/239/9；UI/UX 42.

## 2026-12-16 · L16 inventory valuation CSV and preorder reservation acceptance

- Commit `8eb89fc002bd76eadea76742e0f04c2eb6bf6b6d`: unit preorder reservation totals; browser valuation CSV every row equals currentValuation, includes reservation and blank unknown cost.
- node test.cjs 53 groups PASS; browser full suite exit 0 port 8954.
- L16 → VERIFIED；P0 57/2/72/69；overall 103/22/115/239/9；UI/UX 42.

## 2026-12-16 · L12 multi-page operating report A4 PDF acceptance

- Commit `c5988162c49e000dd81df5e105a222a31c5aba73`: filtered report print DOM retains period label, HKD/time, 實收 line; excludes sensitive contact/address fields and controls; A4 PDF has multiple pages and break-inside avoid.
- browser full suite exit 0 port 8953; physical printer not tested.
- L12 → VERIFIED；P0 56/2/73/69；overall 102/22/116/239/9；UI/UX 42.

## 2026-12-16 · G04 CRM cross-period reconciliation acceptance

- Commit `e97b07462c25a07579c31d8ca436090cbc6cefe8`: CRM fixture with two same-name customers, unlinked legacy order, cross-month partial refund, full refund and due; group stats and advancedStats totals reconcile.
- node test.cjs 53 groups PASS.
- G04 → VERIFIED；P0 55/2/74/69；overall 101/22/117/239/9；UI/UX 42.

## 2026-12-16 · L11 annual summary and historic refund acceptance

- Commit `505eb7d130cdc1e1e09b6932df40e115051b3a4b`: unit 12-month totals/refund-year split; browser annual report 12 months, annual-YYYY.csv parse sums reconcile with full-year advancedStats.
- node test.cjs 52 groups PASS; browser full suite exit 0 port 8952.
- L11 → VERIFIED；P0 54/2/75/69；overall 100/22/118/239/9；UI/UX 42.

## 2026-12-16 · G03 CRM legacy last-purchase date acceptance

- Commit `5ede23b06b49e210143581aef06ea4ee5a2fd016`: unit legacy paid with no money row → lastPurchase null; HKT 2027-01-01 payment row → date; full refund → null. VM crmDetail label shows 未有購買.
- node test.cjs 52 groups PASS; merchant_ui PASS.
- G03 → VERIFIED；P0 53/2/76/69；overall 99/22/119/239/9；UI/UX 42.

## 2026-12-16 · L10 comparison zero denominator and HKT boundary

- Commit `17594ac54be641479b3192ba083722c36af2fb76`: day(UTC) boundary units; browser comparison shows 未有可比較基數 with no NaN/Infinity; temporary Date.now 2026-12-31T16:30Z produces 2027-01 vs 2026-12 labels.
- node test.cjs 52 groups PASS; browser full suite exit 0 port 8951.
- L10 → VERIFIED；P0 52/2/77/69；overall 98/22/120/239/9；UI/UX 42.

## 2026-12-16 · L09 cross-year custom range and export acceptance

- Commit `8372e13735c0aaaab7bf16e7ec8a2a3133c4e2b3`: core cross-year boundary assertions; browser empty 2020-12-31..2021-01-01 range (main/channel empty, no channel export), analytics CSV filename+range+zero; broad 2020-01-01..today channel CSV filename+range+data.
- node test.cjs 52 groups PASS; browser full suite exit 0 port 8950.
- L09 → VERIFIED；P0 51/2/78/69；overall 97/22/121/239/9；UI/UX 42.

## 2026-12-16 · F24 receipt and A4 print acceptance

- Commit `cbafc3b724ea53b65118c05a8d8e446effd4c18b`: paid receipt vs non-receipt document; print DOM has HKD/HK$, no internal memo/address/timeline/customer self-service/controls; print media display block and break-inside avoid; A4 PDF generated via page.pdf; 390px print no horizontal overflow.
- browser full suite exit 0 port 8949.
- F24 → VERIFIED；P0 50/2/79/69；overall 96/22/122/239/9；UI/UX 42.

## 2026-12-16 · F17 internal memo privacy acceptance

- Commit `b9f3a862d069299c73a2f2218634af1aaa7fd1a3`: browser privacy probe confirms memo absent from publicOrders, all default replies and customers export (contact false/true); VM confirms reply no memo, backup allowed owner-only, erase removes internalHistory.
- node test.cjs 52 groups PASS; merchant_ui PASS; browser full suite exit 0 port 8947.
- F17 → VERIFIED；P0 49/2/80/69；overall 95/22/123/239/9；UI/UX 42.

## 2026-12-16 · F20 checkout draft reload and mobile acceptance

- Commit `4ad5a2644cff23bf3c3a5c323468dbd20ddf8265`: sessionStorage stores only cart id/qty and draftId; pagehide stash; restore revalidates current free, drops unavailable, resets tab0 with recheck toast; logout clear.
- unit asserts no PII in storage, valid restore, overstock drop/key cleanup; browser repeat old order → reload → toast → 390 cart strip → basket HK$125; full suite exit 0 port 8946.
- F20 → VERIFIED；P0 48/2/81/69；overall 94/22/124/239/9；UI/UX 42.

## 2026-12-16 · F19 order timeline reason and actor acceptance

- Commit `6174dc7c521ecdbab1a6ed20e49ec2dd143fb8bb`: address change timeline now includes reason; VM asserts payment, delivery move, HKT, legacy old order only shows start/未記錄 with no undefined/fabricated modifiers.
- node test.cjs 52 groups PASS; merchant_ui PASS; browser full suite exit 0 port 8944; PWA v61.
- F19 → VERIFIED；P0 47/2/82/69；overall 93/22/125/239/9；UI/UX 42.

## 2026-12-16 · E20 restock insight edge acceptance

- Commit `2b12c8337977cce12eb5412eb3e071ce77aaa565`: unit covers short-history null forecast/suggested 4/cost null; partial refund keeps sold=1; full refund sold=0; return after refund sold=0.
- browser opens 智能補貨與銷售預測, E05-02 card shows 預測樣本不足/建議補貨/成本未確認; forecast CSV includes E05-02 and 樣本不足.
- node test.cjs 52 groups PASS; browser full suite exit 0 port 8943.
- E20 → VERIFIED；P0 46/2/83/69；overall 92/22/126/239/9；UI/UX 42.

## 2026-12-16 · E19 supplier contact and CSV permission acceptance

- Commit `78cb167360527f450f817f45bdd1bc1235354959`: owner creates supplier with contact, links E05-01, contact visible in group manager, supplier CSV download includes name/contact/SKU and SKU unchanged; allowed('suppliersCsv') owner true, editor/viewer false.
- Browser full suite exit 0 port 8942; merchant_ui PASS; server cross-shop/archived tests remain PASS.
- E19 → VERIFIED；P0 45/2/84/69；overall 91/22/127/239/9；UI/UX 42.

## 2026-12-16 · E01 category/tag multiselect browser acceptance

- Commit `4f1383ae98c5b4674232ac63310958995569a821`: UI creates category and tag, assigns category+tag to item A and category only to item B; category filter → 2 items; add tag filter → 1 intersection; aria-pressed true; 390px no horizontal overflow.
- Full browser suite exit 0 port 8941; existing server test_specs cross-shop/archived checks remain PASS.
- E01 → VERIFIED；P0 44/2/85/69；overall 90/22/128/239/9；UI/UX 42.

## 2026-12-16 · E06 bulk price/cost browser acceptance

- Commit `a606baf3c9d802c7b049062a30f3b2e153c9c79c`: source SKU filter → fixed difference -10 + cost 45 → preview old/new → 390px layout → confirm price 11000/cost 4500; historical discount order lines/total unchanged; external concurrent price change 12500 then stale preview rejected without overwrite.
- Browser full suite exit 0 port 8940; existing test.cjs bulkPriceAfter 51 groups remain PASS.
- E06 → VERIFIED；P0 43/2/86/69；overall 89/22/129/239/9；UI/UX 42.

## 2026-12-16 · E05 variant-grid browser acceptance

- Commit `0c13bcb5276fb6c0426075fcaea521b55b11c9a4`: browser 4-combination preview, price/cost edit, 390px dialog layout, cancel zero-write, stale concurrent preview zero-write, duplicate SKU atomic abort, corrected 4-variant success (price/cost persisted); reload latest data after 409.
- test.cjs adds 5×5×2=50 unique-SKU variant assertion; node test.cjs 51 groups PASS; browser full suite exit 0 port 8937.
- E05 → VERIFIED；P0 42/2/87/69；overall 88/22/130/239/9；UI/UX 42.

## 2026-12-16 · E04 copied-product browser acceptance

- Commit `718a68225658d5ddaa9fdf7f1086f4ee97501b81`: browser detail → 複製貨品; blank inherited sku/stock/barcode, retains name/price; fill required spec row; duplicate source SKU shows 重複; 390px dialog no overflow; new SKU creation success; new id not referenced by old orders.
- Full browser suite exit 0 port 8928; existing test.cjs copyProduct invariants remain PASS.
- E04 → VERIFIED；P0 41/2/88/69；overall 87/22/131/239/9；UI/UX 42.

## 2026-12-16 · CP-04 admin coupon creation preview

- Commit `38ebac57353b8c9eb977b66bdcdeb3f5de602d53`: read-only POST /api/admin/coupons/preview; server validates payload/duplicate and computes Pro/Max integer-minor quotes, zero-due/fixed-price warnings; admin form preview button/panel; PWA v60.
- server test_commercial_codes 11 tests OK (new preview no-write/arithmetic/duplicate/zero/unauth test); p2 browser preview PASS + full suite exit 0 port 8921.
- CP-04 → VERIFIED；P0 40/2/89/69；overall 86/22/132/239/9；UI/UX 42.

## 2026-12-16 · RD-04 admin redemption copy/search/CSV

- Commit `171751ec8baa6e3ae13c1c48a49f704c95674a77`: admin redemption search/filter/count, metadata CSV export (no one-time plaintext), copy button enabled after code creation, logout sanitization; PWA v59.
- p2 browser clipboard stub copy equality, search count, CSV download check; full p2 suite exit 0 port 8920.
- RD-04 → VERIFIED；P0 39/3/89/69；overall 85/23/132/239/9；UI/UX 42.

## 2026-12-16 · RD-02 merchant redemption browser flow

- Commit `e074b33d36d1ab15a7ebd0731bedfd7180f9f60b`: p2 browser admin creates one-time service redemption code; merchant input → preview service×3/no price → back to subscription → re-enter → confirm → grant record used 0/3; original P2 flow continues and exits 0.
- merchant_ui plan_days confirm asserts current/until and new-until copy and no HK$; p2 exit 0 port 8919 after scoping duplicate crmEdit from CRM empty CTA.
- RD-02 → VERIFIED；P0 38/4/89/69；overall 84/24/132/239/9；UI/UX 42.

## 2026-12-16 · UX-VIS-05 unified icon stroke

- Commit `19a0283408070f85ac7493997edc09d0e18fd59c`: outline icons unified to 1.8 (ui.js, admin .ico, landing five icons); aria-hidden retained; decorative artwork unchanged; PWA v58.
- merchant_ui static assertion PASS; node test.cjs 51 groups PASS; merchant_ui/specs/landing PASS; browser full suite exit 0.
- UX-VIS-05 → VERIFIED；UI/UX 42/0/5/45；overall 83/25/132/239/9；P0 37/5/89/69.

## 2026-12-16 · UX-NAV-07 unified paid awaiting-delivery wording

- Commit `cda6d7a30d15322b8ea16f305ab0cd001bd5082a`: paid state/orderStatus/overview grouping/shipping stats/CRM/landing now use 已付款待交收 (qualifiers only where needed); no 待寄件／待交付／待自取; PWA v57.
- tests/merchant_ui.cjs VM test PASS; node test.cjs 51 groups PASS; merchant_ui/specs/landing PASS; browser full suite exit 0.
- UX-NAV-07 → VERIFIED；UI/UX 41/0/5/46；overall 82/25/132/240/9；P0 37/5/89/69.

## 2026-12-16 · UX-VIS-04/06 visual density review

- Current 1366 overview screenshot (audit-1366-tab-5.png) reviewed: task workbench dense rows before charts; panel/tile/stat/stock-row shadow removed via final page.html rule; only dialogs/control states retain shadows.
- tests/browser.cjs daily-workbench precedes analytics assertion; current browser full suite exit 0.
- UX-VIS-04, UX-VIS-06 → VERIFIED；UI/UX 40/0/6/46；overall 81/25/133/240/9；P0 37/5/89/69.

## 2026-12-16 · PAGE-UX-11 image zoom and fallback

- Commit `3c4754dac8fdc562f87fd212dc3f7f0ba3561f00`: detail hero images clickable to 商品大圖 (owner+viewer); all img get data-fallback and error handler hides broken image/adds .img-broken placeholder; PWA v56.
- tests/browser.cjs detail→photo→返回商品詳情 PASS; 404 image probe gives .img-broken and img hidden; merchant_ui viewer/owner photo allowed VM PASS; fast suites and browser full exit 0.
- PAGE-UX-11 → VERIFIED；UI/UX 38/0/6/48；overall 79/25/133/242/9；P0 37/5/89/69.

## 2026-12-16 · UX-FEED-08 role-aware empty-state CTAs

- Commit `b3ad5a236aa05169048970608bc3368e12a407e4`: stock list/grid filters, shipping, CRM empty states now expose role-aware CTAs (add/import/reset); viewer sees no write CTA; PWA v55.
- tests/merchant_ui.cjs new VM test PASS; node test.cjs 51 groups PASS; merchant_ui/specs/landing PASS; browser full suite exit 0.
- UX-FEED-08 → VERIFIED；UI/UX 37/0/6/49；overall 78/25/133/243/9；P0 37/5/89/69.

## 2026-12-16 · PAGE-UX-21 mobile chart readability

- Commit `55ff452b3b4dda4d2885ffb00355056a4d59b841`: media <=500px chart ticks/dates 12px; browser audit at 390px asserts visible chart labels have computed font-size >=12 and do not overflow viewport.
- Combined with existing boundary/cross-month refund tests and month quick controls. node test.cjs 51 groups PASS; merchant_ui/specs PASS; browser full suite exit 0; PWA v54.
- PAGE-UX-21 → VERIFIED；UI/UX 36/0/6/50；overall 77/25/133/244/9；P0 37/5/89/69.

## 2026-12-16 · UX-FEED-05/06 offline state and last sync time

- Commit `d3bbce57673da90ed1ca241427ab2188a003029a`: server_time added to login/register/GET shop/PUT shop; header shows confirmed 最後同步 HKT, switches to 離線 · 未同步 when offline; offline banner and update guard; online reminder; PWA v53.
- tests/merchant_ui.cjs sync status VM test PASS; tests/browser.cjs setOffline online cycle PASS; full browser and p2 browser exit 0; server unittest test_email_delivery/test_specs 18 tests OK; node test.cjs 51 groups PASS.
- UX-FEED-05, UX-FEED-06 → VERIFIED；UI/UX 35/0/7/50；overall 76/25/134/244/9；P0 37/5/89/69.

## 2026-12-16 · UX-TBL-07 bulk selection live counts

- Commit `b29c46249dd4253e32d6437937b2a6a2bceb284b`: bulk dispatch (orders), bulk listing (products), batch tags all show live 已選 N／total and scoped select-all; batch tags adds select-all checkbox; PWA v52.
- tests/browser.cjs batch-tag count 0→1 PASS; tests/p2_browser.cjs bulkDispatch 0→2 and bulkListing updates PASS; node test.cjs 51 groups PASS; merchant_ui/specs/landing PASS; both browser suites exit 0.
- UX-TBL-07 → VERIFIED；UI/UX 33/0/7/52；overall 74/25/134/246/9；P0 37/5/89/69.

## 2026-12-16 · account email change, order actors, teamMember UI removal

- Commit `d7163087cd607063a029a7e9504ce567283d44ce`.
- Account email change: `/api/auth/email/change/request` (current-password gated; new-address confirmation), `/api/auth/verify/confirm` handles `email_change:` token; old email stays until confirm. Test `server/test_email_delivery.py::test_email_change_requires_current_password_and_confirms_via_new_address` PASS.
- PAGE-UX-17 agent fields: core records, UI timeline display, managed_validation optional actor (max 128 text); tests in test.cjs, server/test_specs.py, merchant_ui, browser.
- Unused 其他店舖帳號／授權其他店主 UI removed; browser test grants via API then validates switch flow.
- Suites: server unittest test_specs/test_email_delivery/test_order_address/test_order_amendment 25 tests OK; node test.cjs 51 groups PASS; merchant_ui/specs/landing PASS; browser full suite exit 0; PWA v51. Counts 73/25/134/247/9; P0 37/5/89/69; UIUX 32/0/7/53.

## 2026-12-16 · UI/UX round-2 audit (11 promotions)

- Read-only audit at b677187 after earlier UI fixes; fast suites rerun at c937883: node test.cjs 51 groups, merchant_ui, specs, landing PASS；browser.cjs full suite exit 0 at d8bb22b。
- Promoted to VERIFIED: UX-NAV-01, UX-NAV-05, UX-NAV-06, UX-BTN-07, UX-BTN-08, UX-FORM-03, UX-FORM-06, UX-TBL-03, UX-MOB-06, PAGE-UX-12, PAGE-UX-22。
- Result: UI/UX 31/0/8/53; overall 72/25/135/247/9; P0 37/5/89/69.

## 2026-12-16 · settings email-verification entry and Stripe wording

- Commit `d8bb22b077b7a4c9e0215dfdb4c29cb12dc12586`: settings email verification section for unverified owners; resend guidance + paste link/token dialog; token parser accepts raw/query/hash; hides onboarding until verified; PWA v50.
- Removed "Stripe 訂閱" from delete-account confirmation; wording now "會停止仍有效的訂閱（如有）".
- tests/merchant_ui.cjs new VM test PASS; tests/browser.cjs full suite exit 0 after it opens 更多操作及歷史紀錄 before the now-secondary refund button; node test.cjs 51 groups PASS; specs PASS.

## 2026-12-16 · dev-only origin bypass (plain HTTP)

- Cause: dev server ORIGIN `http://192.168.1.30:8000` rejected localhost/127.0.0.1 POST with 403 來源驗證失敗. Not CORS.
- Fix (server/app.py:728): skip exact Origin guard only when INSECURE_HTTP=true (set by --plain-http; rejected in production config). Production still requires exact TALLY_ORIGIN.
- Tests PASS: `server.test_app.ApiTests.test_origin_guard_rejects_missing_and_cross_site_origin` and `test_plain_http_dev_allows_local_alias_origins_only_when_enabled`.
- Restarted 0.0.0.0:8000 dev server; probe POST /api/__origin_probe from 127.0.0.1 / localhost / 192.168.1.30 / https://tallymint.shop all returned 401 (guard passed) instead of 403.

## 2026-12-16 · PAGE-UX-16 per-tab scroll memory and pagination

- Commit `bafeaeddc0ab46a5aecb0116cf44efa851f32c61`: pageScroll preserves and restores scroll per tab; reset clears; PWA v49.
- tests/merchant_ui.cjs VM tests PASS：per-tab scroll memory (5→8→5 restores 111), order pagination 26 rows →25/1 with 第 1/2 頁；existing sort/click tests. node test.cjs 51 groups PASS；merchant_ui/specs PASS.
- PAGE-UX-16 PARTIAL → VERIFIED under owner waiver；UI/UX 20／0／9／63；overall 61／25／136／257／9.

## 2026-12-16 · PAGE-UX-17 move dangerous order actions to secondary details

- Commit `56900201641d60349737888410a66e4d7dc909d2`: cancel hold, cancel order, and refund warn buttons moved from primary order actions into 更多操作及歷史紀錄 details; PWA v48.
- tests/merchant_ui.cjs VM test PASS（hold cancel + paid refund: absent main block, present details; timeline exists）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。PAGE-UX-17 remains PARTIAL.

## 2026-12-16 · PAGE-UX-21 quick month controls and current browser suite

- Commit `2ace0c157ef5fb4725505b210da513a90882c438`: monthNow/monthPrev buttons and shiftMonth boundary helper; PWA v47.
- tests/merchant_ui.cjs month boundary VM test PASS；node test.cjs 51 groups PASS；current tests/browser.cjs full suite exit 0.
- PAGE-UX-21 NOT REVIEWED → PARTIAL；UI/UX 19/0/10/63；overall 60/25/137/257/9.

## 2026-12-16 · PAGE-UX-16 order list sort and whole-row activation

- Commit `707629cb5f52139e8ec4e4796048d2d49c1867ee`: four order sort modes, sort select, whole-row role=link/click+Enter delegation ignoring inner controls; PWA v46.
- tests/merchant_ui.cjs new VM test PASS（recent/oldest/amount/amountAsc order, sort control, row attributes, handler)；node test.cjs 51 groups PASS；merchant_ui/specs PASS。PAGE-UX-16 remains PARTIAL（scroll/tab + pagination + responsive state matrix）。

## 2026-12-16 · PAGE-UX-13 scan entry and frequent/recent shortcuts

- Commit `499e849aba24970f81ecb387395050d7ad7c1957`: added reachable `scan` toolbar button; `shortcutItems()` frequent/recent item chips from stored orders (active only); PWA v45.
- tests/merchant_ui.cjs VM test PASS（scan button、frequent/recent chips、detail action）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。UI/UX 19 VERIFIED；overall 60／25／136／258／9.

## 2026-12-16 · current p2_browser PASS and PAGE-UX-18

- `tests/p2_browser.cjs` on current code (port 8898) exit 0, 2 PASS: partner campaign; CRM create/edit/search/archive/restore, customer picker/autocomplete/new clearing, legacy order→customer keepDistinct, customer CSV, bulk dispatch, deposit/balance/refund/templates/channel/analytics.
- PAGE-UX-18 → VERIFIED under owner CI waiver; UI/UX 18/0/10/64；overall 59/25/137/258/9.

## 2026-12-16 · UX-TBL-01/02 search clear and empty states

- Commit `cb5969a12bf43fbf8c8690546863826392b03f2b`: added customerReset/shippingReset buttons and render wiring; distinct no-data/no-match empty states.
- tests/merchant_ui.cjs VM test PASS（button presence in customers()/shipping() HTML; four empty-state messages）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。UI/UX 17 VERIFIED；overall 58／25／137／259／9.

## 2026-12-16 · PAGE-UX-15 order success available stock

- Commit `546a9ab09829aaadc6b6912431885a67e047d6fe`: order success panel now shows 可售更新 per line; only created order; PWA v43.
- tests/merchant_ui.cjs new VM test PASS（hold qty2 from stock5 → 可售3；created=false no panel）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。PAGE-UX-15 VERIFIED; UI/UX 15／0／10／67；overall 56／25／137／261／9.

## 2026-12-16 · PAGE-UX-23 coupon quote UI fixes

- Commit `3d54feb1bf5393759f3d36275db6690b652b0fe1`: fixed stale quote closure (`attempt===quoteVersion`), added remaining_total/remaining_shop copy and explicit remove button; invalid code retains plan summary; PWA v42.
- New tests/merchant_ui.cjs VM test PASS（quote text/remaining/removal/invalid summary）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。PAGE-UX-23 VERIFIED under owner waiver; UI/UX 14/0/11/67; overall 55/25/138/261/9.

## 2026-12-16 · PAGE-UX-24 redemption records UI fix

- Commit `fe6f2b9a6955e82ce08e094fd003df7731e4e890`: add『我的兌換及權益』entries to settings/billing; open commercialAccount after redeem/license success; add not-a-discount copy; PWA v41.
- tests/merchant_ui.cjs VM test PASS（entry present, redeem copy, confirm title, post-redeem records view with grant/effective date）；node test.cjs 51 groups PASS；merchant_ui/specs PASS。PAGE-UX-24 VERIFIED under owner waiver; UI/UX → 13／0／12／67；overall → 54／25／139／261／9.

## 2026-12-16 · UI/UX evidence audit (12 VERIFIED)

- Audit re-ran at 778f0c3: test.cjs 50 groups PASS, merchant_ui/specs/landing 5 widths PASS, validate_tracker PASS. Full browser PASS recorded at 5bb9460, source lines unchanged.
- Promoted under owner waiver: UX-NAV-02, UX-NAV-03, UX-MOB-07, UX-TBL-09, UX-FEED-07, PAGE-UX-09, PAGE-UX-10, UX-VIS-08 + UX-BTN-04/05, PAGE-UX-14, PAGE-UX-19 (code-review-backed caveats recorded).
- UI/UX 0→12 VERIFIED; current totals 53／25／140／261／9 (488). P0 unchanged 37／5／89／69. No CI claim.

## 2026-12-16 · R04-39 categorized stock adjustment reasons

- Commit `b16eed2a7b1385f63c7fffc54d64c8e729743ed5`: `stockAdjustmentReason(reason,category)` supports 盤點／補貨／損壞／遺失／退貨／其他 and legacy 盤點調整; UI select in item edit; server validation updated; PWA v40.
- node test.cjs 51 groups PASS；Python test_specs 11 OK；merchant_ui/specs PASS. E10 remains PARTIAL (import/legacy write paths).

## 2026-12-16 · cycle_limit investigation and acceptance correction

- Read-only investigation: cycle_limit stored/returned/displayed but never enforced; quote/consume only gate max_uses/per_shop_limit/max_shops; one claim discounts one request; no per-cycle entitlement ledger. No code/test run can claim cycle cap works.
- Correction: J07、J08 VERIFIED → PARTIALLY IMPLEMENTED；CP-02 remains pending; CP-01 VERIFIED limited to DB schema/version storage. Owner must choose cycle model A vs B before implementation. P0 → 37 VERIFIED／5 pending／89 partial／69 NOT REVIEWED；overall → 41／25／144／269／9.

## 2026-12-16 · R04-16 copyProduct preserves photos/art/groups

- Commit `584f888e8874a9901baae9aec38732f10bdb5c79`：copyProduct keeps img/extraImages/art/groupIds, excludes sku/barcode/skuHistory/stock/inbound; duplicate edit no longer strips images; PWA v39.
- test.cjs 50 groups PASS（新增 copy photo assertions）；merchant_ui、specs PASS。E04 remains PARTIAL；no count change.

## 2026-12-16 · P0 evidence audit batch (browser full suite PASS)

- Audit local rerun: test_billing 11 OK、test_commercial_codes 10 OK、test_policy_v2 11 OK、test_sales_channels 5 OK、node test.cjs 50 groups PASS；tests/browser.cjs full suite exit 0 all PASS（channelPicker、demo、signin、admin flows、mobile）。
- Promoted under owner CI waiver: J10、BIL-03、L02、CP-06、DM-01、L01 → VERIFIED。Downgraded with real gaps: J13（notification、manual_exception resolution）、J12（no full image decode、no merchant upload browser test）→ PARTIAL。
- CP-02 not promoted: cycle_limit stored/returned/displayed but no enforcement observed; owner semantics needed. P0 → 39／5／87／69；overall → 43／25／142／269／9.

## 2026-12-16 · E15 SKU-history uniqueness integrity follow-up

- Commit `acb8b119e12e84f5ae1df4a8f2d8e427d9d27fb3`：`skuHistory` shape validation + canonical uppercase; shop-wide uniqueness across sku/barcode/history in client upsert/validateMergedShop and server managed_validation; duplicate barcode-validation fragment removed; PWA v38.
- Tests: `tests/merchant_ui.cjs` new skuHistory reuse/ambiguity test PASS；`server/test_specs.py` SkuHistoryTests PASS；test_specs 10/10 OK；test.cjs 50 groups PASS；merchant_ui、specs PASS。
- E15 remains VERIFIED; no count change. Evidence now includes old-SKU reuse rejection and malformed history rejection.

## 2026-12-16 · Owner CI waiver batch 3: CP-03/J14/J19/RD-01 VERIFIED

- `test_commercial_codes` 10/10 OK（coupon reservation quota release/idempotency、redemption plan-days/replay/quota/last slot race）；`test_billing` suite OK（concurrent admin approval only once；expired shop restore/restart）；code review: TMRD plaintext only once, DB stores sha256 digest + hint.
- 按 owner CI waiver，CP-03、J14、J19、RD-01 IMPLEMENTED — TESTS PENDING → VERIFIED。P0 → 33 VERIFIED／11 pending／87 partial／69 NR；overall → 37／31／142／269／9。tracker 記錄 OWNER CI WAIVED 2026-12-16。

## 2026-12-16 · Owner CI waiver batch 2: E12/F10/G01/G16 VERIFIED

- Commit `33b71e133d46e0ba91d04f56a85eb82288c23c2b`：clipboard denial fallback VM test 新增（navigator.clipboard reject → 顯示手動複製 modal + textarea，returns false）。
- 按 owner local-verification acceptance，E12（CSV 錯誤下載）、F10（未收款改單）、G01（CRM 歷史）、G16（交收資料複製）升為 VERIFIED。
- 證據：node test.cjs 50 groups PASS（含 CSV error 行號／formula 測試）；Python test_order_amendment 4/4 OK；merchant_ui crmDetail/shipping-copy + new fallback PASS；specs exit 0。P0 → 29 VERIFIED／15 pending／87 partial／69 NR；overall → 33／35／142／269／9。tracker 標記 OWNER CI WAIVED 2026-12-16。

## 2026-12-16 · ST-03 product detail fields, viewer cost redaction, PWA v37

- Commit `efef5166eeed566f57c83d2eb61d788393abaa29`：detail modal 顯示 barcode、狀態、低庫存提示線、成本（viewer 隱藏）、供應商及最近庫存移動；`tests/merchant_ui.cjs` VM detail assertions PASS。
- node test.cjs 50 groups PASS；merchant_ui PASS；specs exit 0；validate_tracker PASS。Owner CI waiver：ST-03 NOT REVIEWED → VERIFIED（local tests＋code review；tracker 記錄 OWNER CI WAIVED 2026-12-16）。PWA cache bump to `tmshop-cloud-v37`（web/sw.js）。
- P0 → 25 VERIFIED／19 pending／87 partial／69 NOT REVIEWED；overall → 29／39／142／269／9。真機視覺 optional follow-up。

## 2026-12-16 · Independent barcode + owner CI waiver + local VERIFIED promotions

- Commit `a23250eefb9ee0073fbdcb5f8c6bf837255cdf76`：可選獨立 `barcode`（normalize uppercase、不可與任何 SKU／barcode 重複、server validation、精確搜尋優先、variant／duplicate 清除）。`node test.cjs` 50 groups PASS；`merchant_ui.cjs` PASS（5000 SKU + barcode exact／uniqueness）；`specs` exit 0；`test_specs.py` 9 tests OK；server validate 接受有效 barcode、拒絕重複／等於 SKU／lowercase。
- Commit `f536c899d518eb9d7d0a59f4e46532a659c706ab`：validator 支援 `OWNER CI WAIVED 2026-12-16`（`tests/test_tracker.py` 7 tests OK，冇 waiver 時仍要求 CI）。
- Owner 2026-12-16 明確指示唔需要 CI verification，接受深入本地驗證。按本地 WSGI／JS tests＋code review 將 F14、PAY-04、CP-01、E15 由 IMPLEMENTED — TESTS PENDING 升為 VERIFIED，並在 tracker 記錄 waiver（未聲稱任何新 CI run）。P0 → 24 VERIFIED／19 pending／87 partial／70 NR；全部 → 28／39／142／270／9。

## 2026-12-16 · R04 bulk price adjustment modes

- Commit `ec3b3fb8de2a840c4bae78024ba3d60ad26dd0fe`：core.js `bulkPriceAfter()` 支援指定新價、固定差額（可負）、百分比（可負），整數港仙及非法 input rejection；ui.js 批量改價 modal 新增模式／幅度控制及預覽，更新 updatedAt。
- `node test.cjs` 50 groups PASS（新增 bulk price adjustment modes 測試）；`tests/merchant_ui.cjs`、`tests/specs.cjs` exit 0；`node --check` core/ui PASS；`validate_tracker.py` PASS。手機／成本改價 UI／並行競爭／browser／真機 NOT RUN；exact-commit CI NOT RUN (`[skip ci]`)。

## 2026-12-16 · R04 catalog sort and updatedAt tracking

- Commit `e2eefd1b97f446a507569d86895cde57690e48d5`：ui.js 庫存排序 select（recent／name／stock／price／created）；core.js upsert 更新 updatedAt、保留 createdAt；build 重建 Tallymint.html／web/index.html。
- `node --check` core/ui/sw PASS；`node test.cjs` 49 groups PASS；`tests/merchant_ui.cjs` PASS（五種 sort mode 及 updatedAt stamp 測試）；`tests/specs.cjs` exit 0；server managed_validation validate 接受 item updatedAt。browser／真機 NOT RUN；exact-commit CI NOT RUN ([skip ci])。

## 2026-12-16 · R04 formal UI wording 「貨品」 unification

- Commit `827934659ec496e5e411a9fca1178eaeacbdc227`：ui.js 51、admin 5、landing 3、core 4 處使用者文字由「商品」改為「貨品」；保留兩個舊 CSV import aliases；PWA cache v36；生成 assets rebuilt。
- `node --check` core/ui/sw PASS；`node test.cjs` 49 groups PASS；`tests/merchant_ui.cjs`、`tests/specs.cjs` exit 0；`tests/landing.cjs` 五寬度 PASS；`validate_tracker.py` PASS。
- `tests/browser.cjs`：加入 list→grid 測試切換及 detail `<details>` 展開修正；最後完整 run 到 `PASS mobile hold extension...` 後 timeout 於 `內部備註及標籤`；修正後未重跑（owner 指示跳過長 retry）。browser.cjs NOT fully verified；真機／WebKit／exact-commit CI NOT RUN。
- Tracker UX-NAV-07／UX-VIS-10 → PARTIALLY IMPLEMENTED；冇新增 VERIFIED。

## 2026-12-16 · F28／OR-01 direct-vs-hold last-unit parity WSGI test

- Commit `d3adee4a91e27a5ef42418b1e1555f5b054de545`：新增 `server/test_direct_hold_parity_api.py`。
- stock 1：hold 佔用最後一件後，已 rebase 到最新 revision 的 direct unpaid 單 → 400、revision 不變、訂單數 1；取消 hold 後 release → 同一 direct 單 → 200。
- 本機：`test_direct_hold_parity_api` 1/1 PASS；`test_shop_commit` 7/7 PASS；`test.cjs` 49 groups PASS。exact-commit CI NOT RUN (`[skip ci]`)；F28／OR-01 仍 PARTIAL。

## 2026-12-16 · F27 two-session receipt fencing WSGI test

- Commit `a8af562bc7a7d4ec9d29694301582dc8c0b31514`：新增 `server/test_receipt_fencing_api.py`。
- 兩個獨立 owner session cookie：同一 operation 並行同 payload → 200/200 同一 revision，只有一次真正 commit（一次 duplicate）；兩 session reconcile 都見 committed；同 op 改 payload → 409 不變；stale revision 新 op → 409 回最新 revision；第二 session 新 op → 200 rev+2，第一 session 見到。
- 本機：`test_receipt_fencing_api` 1/1 PASS；`test_shop_commit` 7/7 PASS；`test_payment_ledger/test_order_amendment/test_dispatch_cash/test_ledger` 33/33 PASS；`test.cjs` 49 groups PASS。exact-commit CI NOT RUN (`[skip ci]`)；真正多進程 worker／跨裝置斷網未驗。

## 2026-12-16 · F15／OR-06 expired-hold partial-cancellation race

- Commit `2443068d87f15132de036af61ced6b0bdd43da3e`：`server/test_partial_cancel_api.py` 第三個 WSGI test。
- Patch app.now 模擬 hold 到期；舊 revision partial cancel PUT → 409 並原子過期（state=expired、revision+1）；lines qty 不變、無 itemChanges、stock 5 不變；以新 revision 重試 → 400。
- 本機：`test_partial_cancel_api` 3/3 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS；exact-commit CI NOT RUN (`[skip ci]`)。F15／OR-06 仍 PARTIAL；paid／preorder／browser／真機未驗。

## 2026-12-16 · F15／OR-06 parallel partial-cancellation WSGI test

- Commit `458b41063fe2944539dd44393cc53e60156d14d2`：`server/test_partial_cancel_api.py` 第二個 test。
- 兩個並行 hold partial cancel（同一 revision、不同 operation，3→2 與 3→1）：只有一個 200、另一個 409；最終 revision +1、只有一個 `itemChanges`、state 仍 hold、total 與 winning qty 一致、stock 5 不變。
- 本機：`test_partial_cancel_api` 2/2 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS。exact-commit CI NOT RUN (`[skip ci]`)；paid／preorder／expiry race、browser／真機未驗。

## 2026-12-16 · F15／OR-06 hold partial cancellation WSGI test

- Commit `01e4b77b7a782b60aa7d004e6dd0247c7ad0826b`：新增 `server/test_partial_cancel_api.py`（1 test）。
- Hold order qty 2→1 through locked `/api/shop` PUT：itemChanges 保留原 snapshot 及「部分取消」原因；total 2000→1000、state 仍 hold、stock 不變；same-operation replay -> duplicate、stale revision -> 409；quantity increase 及 paid order -> 400。
- 本機：`test_partial_cancel_api` 1/1 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS。exact-commit CI NOT RUN（`[skip ci]`）。F15／OR-06 維持 PARTIALLY IMPLEMENTED；paid／preorder／expiry race、browser／真機未驗。

## 2026-12-16 · F14／PAY-04 receipt reversal API, race and cross-month reports

- Commit `a8016ab20222c985e2f9c7122aed71db2874fb99`（base `2ca8892`；產品 code 仍為 `7e2dc67`）。
- 新增 `server/test_payment_reversal_api.py`（2 WSGI tests）：owner-only reversal through `/api/shop` PUT；editor 及 wrong actor 被拒；原款不可改；同 operation replay 不新增 reversal；新 operation 重複沖銷被拒；兩個並行不同 operation 只有一個 200、一個 409、只有一筆 reversal。
- 新增 `test.cjs` 跨月 reversal 報表 case：2026-11-30 原收款沖銷後，`effectiveMoney` 及 11／12 月 reports 都排除原款及 reversal；新收款才计入。
- 本機命令／結果：`cd server && ..\.venv\Scripts\python.exe -m unittest test_payment_reversal_api -v` → 2/2 PASS；`test_payment_ledger test_order_amendment test_dispatch_cash test_ledger` → 33/33 PASS；`node test.cjs` → 49 groups PASS；`node --check test.cjs` PASS。
- exact-commit Actions NOT RUN（`[skip ci]`）；完整 reversal UI dialog／browser role flow、WebKit、實體裝置、PostgreSQL 未跑。F14／PAY-04 → IMPLEMENTED — TESTS PENDING；冇新增 VERIFIED。

## 2026-12-16 · Coupon version revision and latest-main regression pass

- Commit `7e2dc674c69b08f12cdab619d43ece501fa58ee0`（base `dc3ddce73775422f8ed1823496fba9fca983cd98`）。
- `server/test_commercial_codes.py`：10 tests PASS（新版本修訂、舊預留報價核銷不變、名額下限、已封存拒絕修訂、修訂 audit、舊 DB migration 回填 v1 及 idempotent）。
- 完整 Python suite（3.12.9／SQLite／repo `.venv`）：`Ran 376 tests in 372.086s` → `OK (skipped=61)`。
- JS：`node --check` core/ui/test/web sw PASS；`node test.cjs` 48 groups PASS；`tests/merchant_ui.cjs`、`tests/specs.cjs`、`tests/workbook.cjs` exit 0；`build_frontend.py` 無 generated diff。
- Chromium（Playwright、loopback HTTPS、`TALLY_TEST_PORT=8899`）：`tests/p2_browser.cjs` 兩條 flow PASS，包括 admin 優惠碼修訂、v2 列表、版本紀錄對話框、CSV。
- 只因最新 main 產品行為更新過時測試：P2 登入導覽 race（改用 `/app` reload）、預設客為「散客」、相似客戶需勾 `keepDistinct`；sales channel 比較移除並核對伺服器 `merchantActorV1`；`test_shop_commit` 關閉 SQLite 連線。沒有放寬 coupon assertions。
- CI：`[skip ci]` quota restriction；exact-head Actions NOT RUN；WebKit、實體裝置、PostgreSQL NOT RUN。

## 2026-12-16 · 商品、客戶及報表

78bc2c2 至 6eadbf0 分批執行 workbook.cjs、CRM 及權限、鎖定目錄、定價、規格、圖像及備份測試。最終 JS 45 組 PASS。首次單獨跑工作區測試時載入 WSGI 早於測試 Origin 設定，已更正載入次序，11 項圖片及規格相關測試通過。此批未重跑完整瀏覽器及 PostgreSQL 套件。

## 2026-12-16 · 訂單與庫存

84a9a45 至 5ea7ff0 分批測試見 P0_COMMERCIAL_ACCEPTANCE_REPORT.md。訂單階段 Chromium 覆蓋手機延長、標籤及內部備註。之後商品修改執行 43 JS groups、merchant_ui 及 test_specs、test_staff 共 15 項。商品新增流程的真機及完整瀏覽器驗收 NOT RUN。

## 2026-12-16 · P0

基線 6a88905 至 af8bab5。本機 Python 3.12 SQLite 及獨立 PostgreSQL tally_ci 共 346 項，345 PASS，1 SKIP（PostgreSQL 下不適用的 SQLite 舊版遷移）。41 JS groups、merchant_ui（含同名及複製確認）、specs、6 launcher smoke、6 tracker tests、兩個 canonical builds 通過。系統 Chromium tests/browser.cjs 38 PASS，tests/p2_browser.cjs 兩條流程通過。WebKit、實體 Safari、正式收款、正式部署及新提交 Actions 均 NOT RUN。詳見 [逐項紀錄](P0_COMMERCIAL_ACCEPTANCE_REPORT.md)。

## Locked catalogue guard (2026-12-16)

- Base `fd0fd7adb119bbf2cc395d6f1d5e4cc5241c1e9b`. New direct orders and reservations for existing items now require matching locked prior catalogue identity, price and cost, and must not restore an archived item in the same revision. Existing opening imports for previously unknown items remain compatible. No historical order, schema, payment or frontend changes.
- Related IDs OR-01 (P0) and E07 (P1) are partial only; no new VERIFIED. This is one scoped fix, not 30 independent requirements.
- Python 3.13.5: 13 focused unit cases exercised the exact new-order source excerpt; baseline 6 pass / 7 fail, fixed 13 pass / 0 fail. Isolated syntax check passed. Patch context checked against the reconstructed excerpt only. Full module, WSGI/API, stock allocation, concurrent writer, browser, canonical build and tracker validator not executed: full Git worktree unavailable (DNS failure).
- Owner subsequently authorized commit/push. Existing CI and Static Security Checks use push/pull_request; commit uses [skip ci] to avoid push-triggered runs. No workflow configuration, billing or deployment changes. No CI evidence for this increment; full local tests remain required. Next P0: ST-02, N19, PAY-02; verify OR-01 inventory parity and E07 role/browser flows. No physical-device or commercial release approval.

## P0 revision/receipt and dispatch cash integrity (2026-12-16)

- Base `b7e3156dc5289d69ed63cc0ac5af93f2dbff58f7`. Shop PUT checks affected revision row count before persisting committed operation receipt. A failed CAS rolls back the caller's transaction (including public projections), not a false success. Existing writer lock, receipt retention (30 days), authorization and HTTP upstream configuration retained.
- Legacy paid-to-sent transitions now require exact existing linked cash total and no prior linked refund; any failing order rejects the entire proposed batch. New collected sale and event-payment branches unchanged. Historic discrepancies remain readable and unrelated edits allowed. No automatic cash adjustment or stock mutation outside the existing transaction. Existing frontend may display generic rejection; targeted merchant guidance is still needed.
- F28, ST-01, DB-03, PAY-01, F27, OR-03 advanced, all remain PARTIALLY IMPLEMENTED. P0 19 VERIFIED / 15 pending / 31 partial / 57 not reviewed. P1/P2 unchanged. Six related requirements, not six independent features; 30-ID target unmet.
- Actual local Python 3.13.5: `test_shop_commit.py` 7/7 PASS using independent SQLite connections (including same-revision competition, stale/missing rows, rollback, receipt collision); exact source/test Git blobs 94bac5569bb22e74d57888b299e1390e83c1250d / fcf5a455fcc833b2237d7f9a71482c21c6128cc6. Extracted real legacy _cash_changes function: baseline 5/11 PASS, fixed 11/11 PASS (event-payment branch not exercised); fixed excerpt hash e8fba36d217dd239dbca38a269de2f8d226514b9, test blob 03d60874780f03b28b4f8d61ad3bc138bc6d27ea. py_compile of isolated source/test files PASS. Full new ledger and API last-unit/rebase/receipt tests NOT RUN. Updated expired fixed-date new-hold fixture in test_ledger.py to clock-relative dates; historical fixtures otherwise preserved.
- Canonical Git clone still blocked by DNS; no complete worktree, full Python/JS/API suite, canonical validator/build, PostgreSQL, staging/mobile or load test. Structural 488 IDs checked; no new VERIFIED. No frontend assets/schema/production/billing changes. [skip ci] only; no Actions used as acceptance.
- Next P0: ST-02 inventory invariant and preorder allocation; N19 genuine concurrent business/load tests; PAY-02 refund/return; finish actual browser/API validation and clear historical discrepancies without rewriting the ledger. Continue P0 before P1/P2.


## P0 retained-shop access and locked writer safety (2026-12-16)

- Base `fefe9339a8ed81b6de72b8e1d90a32bb6a9421e6`. Account deletion now revokes owner/staff sessions, email tokens and public tracking projections atomically with scheduling; existing retained deleted shops are denied by central auth, staff eligibility and public lookup. No physical deletion or policy change: retained business documents and other tenants remain intact; expired subscriptions remain readable.
- Shop PUT, reconcile and image upload explicitly recheck same tenant and current owner/editor role under the write lock; PUT/reconcile also reevaluate the current email-verification requirement. Existing operation receipt/fence, revision, entitlement, CSRF and Nginx HTTP-upstream configuration remain in place.
- G14, N17, N18, AUTH-04, F27, DB-03 advanced but not fully verified. P0: 19 VERIFIED, 15 pending, 28 partial, 60 not reviewed. P1/P2 unchanged. Six related requirement rows, not six independent new features; 30-ID target unmet.
- New server/access_guards.py and server/test_access_guards.py: actual Python 3.13.5 SQLite isolated 11/11 PASS and py_compile PASS. Local/remote blob hashes match (53e61aea3501df9dfc82727d7a0062c494c4a691 / e5f45a37e11ec57786ff45df5a0af923539bfb73). Added WSGI cases in test_app.py, test_staff.py, test_workspaces.py; NOT RUN (Git clone unavailable/DNS, no complete worktree). 488 IDs structurally checked against plan; canonical Python tracker validator, full API, PostgreSQL, concurrent load and browser/device checks not run. No frontend/schema change. No production deployment or billing changes.
- [skip ci] to honor quota restriction; no new VERIFIED. Next: F28/ST-01/ST-02/OR-03/N19, full role-revocation races, production retention/retired-link lifecycle and API integration.


## P0 reservation and active public-link safety (2026-12-16)

- Base `caebbd88385890baaea59a0c84fee9ac5406e3a8`. Integrated previous unmerged reservation patch: new holds maximum 720 hours and five-minute future clock tolerance; keep shorter API and historical holds. Added active public-link binding to tenant/order number and locked managed snapshot order ID; allow legitimate status updates, rotation and revocation; preserve existing duplicate historical snapshots so they can be repaired. No permanent retired-token tombstone yet, so this is not full token lifecycle acceptance.
- F05, F08, OR-02, N17, SEC-06 reviewed/partially implemented; F05 adds unpaid hold API evidence assertions, not a separately implemented feature. P0 now 19 verified / 15 pending / 25 partial / 63 unreviewed (122 total); P1/P2 unchanged. No new VERIFIED. 30-ID target not met.
- Isolated Python 3.13 regression on connector-derived order-change/portal functions: baseline 13/20 pass, after 20/20 pass. The baseline for new link helpers represents the prior inline comparison and absence of a binding check. Added two unit test files and API rollback tests; full repository/API/browser/parallel tests and canonical Python validator/build NOT RUN (no full checkout; Git DNS failure). Structural tracker IDs/counts checked separately. No front-end changes, schema changes, production deployment, billing or workflow settings changes. HTTP upstream policy retained.
- Push with [skip ci] only; no workflow run used as acceptance. Next P0: full transaction/role/receipt tests F27/F28/ST-01/ST-02/DB-03; separate durable retired-token lifecycle design/acceptance.

## 2026-12-16 — 預設 HTTP upstream

- 基準 `bbbc6a2af4c9551ed5722705e7431ad7beea6494`。隔離 Python 3.13 設定解析測試 10/10 PASS，涵蓋預設、覆寫、Codespaces、LAN、密碼復原、明確 TLS／直接 HTTP、衝突及錯誤設定。原始碼對應 helper 與既有設定解析函式，非完整 WSGI 測試。
- 新增 `server/test_development.py` regression；完整套件、Nginx staging、實際瀏覽器及 Tracker Validator 尚未執行。沒有前端改動、沒有 production deployment，使用 [skip ci] 避免本次 push 觸發 CI；不提升 VERIFIED。

## 2026-12-15 — 付款證明 request ID guard

- Exact parent `2c42f8bd5bfb5be24a55b5426d57e4261945a72c`: CI 49563658374 and Security 49563658503 both completed / success.
- 隔離 Linux Python / in-memory SQLite：4 項 PASS（重現原查詢對 list/dict 綁定失敗、拒絕 8 種畸形 ID、合法 ID 查詢、未知 ID 查詢）。此為提取 guard／SQL 測試，並非完整 WSGI。新增 `test_proof_rejects_invalid_request_ids_without_mutation` 涵蓋 malformed / unknown / cross-tenant / no mutation / successful retry；本機 NOT RUN，待 exact-commit CI。
- 無完整工作樹：直接 GitHub DNS 失敗、Windows F: 不可存取。無前端修改、無真資料或真付款；完整 validator、build、API、瀏覽器均未在本機執行。J12 / BIL-04 保持原狀態，production NO-GO。

## 2026-12-15 開單、訂單、教學與文件交接

- Launcher 修正 `721f20c71e0c797c3762230b6b57839840ad9e3c` 在本機 Windows 驗證預設 HTTPS、HTTP upstream、開發 LAN HTTP、模擬 Codespaces 及正式模式拒絕不安全旗標。[Tallymint CI 49553673043](https://github.com/Kylekk29/Tallymint/actions/runs/49553673043) 和 [安全掃描 49553672961](https://github.com/Kylekk29/Tallymint/actions/runs/49553672961) PASS。
- 商戶介面 `d2a92722ce063cf8dbb5f0af09f4184593f1a26d` 的 [CI 49557001693](https://github.com/Kylekk29/Tallymint/actions/runs/49557001693) 中，Windows／Linux Launcher PASS，Chromium suite 在測試定位失敗；[安全掃描 49557001894](https://github.com/Kylekk29/Tallymint/actions/runs/49557001894) PASS。後續已收窄兩個重複文字測試定位，最新結果以 exact SHA 核對。
- 本機 Python 教學、試用、員工及備份共 22 項 PASS。JavaScript 核心 39 組、商戶 UI、規格及 3 項 Tracker 測試 PASS。商戶 Chromium 已走到註冊、教學跳過／重載／恢復、最後一件商品的舊購物籃，以及遺失開單回應／重載後核對原單。真正同步競爭由 API 測試另行覆蓋。
- 商戶頁面 Chromium／WebKit 操作寬度為 320、360、390、430、768、820、1024、1366、1440、1920px。WebKit 用實際 Demo session 回應覆查後，能以鍵盤關閉原單並還原焦點。Admin 合成資料驗證了審核、批准收據、拒絕、金額不符轉人工處理及私人證明讀取權限。該項使用預先建立的證明，商戶 file input 和重試仍待驗。
- 真機 iPhone、Android、iPad、Safari、真 SMTP、異地備份和 production deployment 未執行。發佈保持 NO-GO。

## 歷史基準

Git 基準 `569a959d52a712fad380953603f0a381567d44ab`。本機測試涵蓋程式提交 `407d2d3` 的工作樹。更新後 GitHub Actions 必須以相同 head SHA 的 push 結果核對。正式環境使用獨立的 [放行條件](V1_RELEASE_ACCEPTANCE.md)。

## GitHub 基準

| 測試 SHA | 執行 | 結果 |
| --- | --- | --- |
| `569a959d52a712fad380953603f0a381567d44ab` | [Tallymint CI](https://github.com/Kylekk29/Tallymint/actions/runs/49266957441) | PASS，基準工作流完成 |
| `569a959d52a712fad380953603f0a381567d44ab` | [Static Security Checks](https://github.com/Kylekk29/Tallymint/actions/runs/49266957418) | PASS，基準工作流完成 |
| `15be20d24a45a630df02caf029becc771680f0a6` | [Tallymint CI](https://github.com/Kylekk29/Tallymint/actions/runs/49271527162) | PASS，Python 177 通過、1 跳過，39.926 秒。含新增隔離 Compose 啟動、Gunicorn 讀取 SQLite、worker、備份檔驗證及日誌斷言。Windows 和 Linux launcher、EXE build、Caddy、Docker build、依賴審計及封包亦通過。 |
| `15be20d24a45a630df02caf029becc771680f0a6` | [Static Security Checks](https://github.com/Kylekk29/Tallymint/actions/runs/49271527247) | PASS |

## 本輪 Windows 隔離測試

Windows、Python 3.12.9、Node 24.20.0、Playwright 1.57.0、Chromium 143。SQLite 使用獨立暫存路徑。瀏覽器使用 loopback HTTPS、自簽測試憑證及模擬郵件。

| 指令或驗收 | 結果 |
| --- | --- |
| `python build_frontend.py`、`node --check core.js`、`node --check ui.js`、`node --check web/sw.js` | PASS |
| `node test.cjs` | PASS 23 組 |
| `node tests/merchant_ui.cjs` | PASS 5 組，含訊息私隱與付款通知 |
| `node tests/specs.cjs` | PASS 1 組 |
| `python -m compileall -q server` | PASS |
| `python -m unittest discover -s server -p 'test_*.py'` | PASS，178 項中 121 通過、57 跳過、0 失敗，194.854 秒。跳過包含需隔離 PostgreSQL 的測試。首輪在安全回歸測試仍在整合時有 6 個失敗、1 個例外及 56 跳過，原因是新增測試遺留正式模式變數。已修正並重跑。 |
| `python -m unittest` 個別帳簿、權限、備份回歸 | PASS。帳簿 9 項、帳戶及權限 29 項、備份 11 項。測試有重疊，不能與完整套件相加。 |
| `node tests/landing.cjs`、`node tests/track.cjs`、`node tests/browser.cjs` | PASS。首頁及追蹤各驗 5 個寬度，商戶巡頁 8 個寬度及 64 個頁面組合。第二輪整合瀏覽器測試包含新訊息選項。 |
| `python tests/local_smoke.py` | PASS，本機 Windows HTTPS launcher 及初始管理登入。 |
| `bandit -r server -x server/test_app.py,server/test_backup.py -ll` | PASS，0 中／高嚴重度發現。 |
| `pip-audit -r server/requirements.txt` | PASS，執行時沒有已知漏洞。 |
| 390px Chromium 正式模式隔離 MFA 設定 | PASS，首次登入、密碼更改、TOTP 登記、登出及重新登入、管理 API 權限，無頁面例外。 |
| 隔離 CLI 備份、唯讀驗證、還原與核對 | PASS，一間虛構店舖的商品圖片、庫存移動、訂單、收款及授權保留，既有會話清除、SQLite integrity check 成功。加密檔 5,305 bytes，備份 1.45 秒，驗證、還原及核對 1.06 秒。網絡取檔及重開服務未包含在計時內。 |
| CI Bash 腳本與 Docker CMD 靜態語法 | PASS，`bash -n` |
| Docker Compose、Caddy、Docker build、隔離容器真實啟動、Windows EXE build、Linux launcher 及封包 | 本機 NOT RUN。Windows 無 Docker，這些工作由 GitHub Actions 執行。 |
| Firefox、WebKit、macOS 及實體 iPhone／Android | NOT RUN |
| 正式 SMTP、異地備份、Nginx、告警、RPO／RTO 及真實商戶 | NOT RUN，由獨立環境及負責人驗收。 |

## 第二批商戶及隔離驗證

程式提交 `e07e5296fab1836a115085ccc5e57d23e45b2c43`。

- `node test.cjs` PASS 25 組，`node tests/merchant_ui.cjs` PASS 6 組，另有規格 CSV 往返測試 PASS。包含加貨預覽、保留欄位映射、拒絕舊預覽、未知成本及模板純文字檢查。
- 完整 Python `python -m unittest discover -s server -p 'test_*.py'` PASS，180 項中 123 通過、57 跳過、0 失敗，184.612 秒。新版程式亦通過 Python compileall、JavaScript 語法及本機 Bandit。
- Chromium 真實服務流程補驗增加現貨、範本持久化及庫存／帳簿重新核對。Browser fixture 才開啟 `TALLY_CUSTOM_ORDER_MESSAGES`。正式範本維持關閉。
- 權限子套件 14 項通過，兩個合成店舖透過正常 API 驗證不同角色、私人圖片、同一登入降級、會話撤銷及備份存取邊界。

## 月報效能

使用 Node VM 載入同一前端入口及固定虛構資料，包含一店 5,000 商品規格、10,000 單及 10,000 筆帳簿記錄，半數在查詢月份。預熱一次後各測七次。中位耗時由 410.72 ms 降至 18.61 ms，兩版本的月報 HTML SHA-256 均為 `44687fc7811b23088c76d4e8182936db27e76ed447ff776b0c0b64679be10b28`。測量涵蓋月報資料篩選及 HTML 組裝，瀏覽器繪製、同步、圖片載入及多店負載仍待量度。

## 折扣數學基礎（隔離 Linux Python）

- `python -m unittest -v`，只含新增 `order_pricing.py` 及 `test_order_pricing.py`：8 項通過（0.019 秒）；初次高額 fixture 原價小計超上限，修正 fixture 後全數重跑通過。未執行完整 repo、API、瀏覽器或資料庫遷移。本輪無正式資料或付款。

## P2-02 報價 API 增量

基準 `390268f07eed2efd831e690adf3b0d8a3bd6aec0` 的 [CI 49285884760](https://github.com/Kylekk29/Tallymint/actions/runs/49285884760) 和 [安全 49285884698](https://github.com/Kylekk29/Tallymint/actions/runs/49285884698) 已由 GitHub 確認 PASS。隔離 Linux Python 以提取的 quote 函數及新 quote_cart 執行 `python -m unittest -v`：4 項通過，涵蓋伺服器商品原價、分攤、未知／重複商品、額外欄位及無修改。新增 WSGI API 回歸涵蓋旗標、驗證、來源、版本、拒絕未知商品 ID 和偽造金額、報價及不修改店舖；本地 NOT RUN（無完整工作樹，GitHub DNS 不通），由既有 unittest discover CI 執行，待 exact-commit 核對。未修改前端，毋須重新生成。真機、部署及全 P2 整合 NOT RUN。

## P2-02 成交快照增量

隔離 Linux 使用提取的定價函數和新 helper，`python -m unittest -v`：6 組通過（包括上一增量 4 組及新增 2 組），核對合計、分攤、原價、版本型別、原因及拒絕竄改。新增 WSGI 測試涵蓋關旗標拒絕、鎖內舊價、公開查單、歷史不可改及全額退款對帳；完整 API、瀏覽器、備份還原本地 NOT RUN，待 exact-commit CI。公開查單為直接維護源檔，不是 build_frontend 生成物；商戶生成檔未改。


## P2-02 商戶開單增量

- P2-02 第三增量：商戶開單加入預設關閉的折扣／指定成交單價及原因、即時計算、訂單成交明細、CSV 與月報原價減免。JS 使用 BigInt 與 Python 同捨入／分攤規則；原價及成本仍由伺服器鎖內驗證。全額收款／退款沿用成交總額。新增 JS 回歸；獨立 V8 三個計算情景與完整 JS 語法檢查 PASS，未在本機執行完整 repo 或手機驗收。兩份生成 HTML 先與舊版逐字核對後按 generator 重建。旗標保持 0，待 exact-commit CI、折扣開單瀏覽器與備份還原驗收，不可正式啟用。


## P2-02 專項瀏覽器回歸

- P2-02 專項 Chromium：只於 loopback 合成環境開折扣旗標；新增實際開單百分比及指定單價、缺原因拒絕、七種 viewport 無橫向溢出、成交快照、實收及全額退款對帳。已做測試腳本語法檢查，完整 Chromium 尚待 exact-commit CI，不表示已通過。


## 付款事件增量

基準 `b95cce4be33e8e8eb79e2dfce259b71caeb91659` [CI](https://github.com/Kylekk29/Tallymint/actions/runs/49293294374) 及 [安全](https://github.com/Kylekk29/Tallymint/actions/runs/49293294391) PASS。新增 payment_ledger 單元測試本地 NOT RUN；完整新提交待 CI。


- P2-03 第二增量：待付款單可登記訂金／尾數、交付後部分退款及全退，交付前只可全退；付款事件不自動入庫。新增付款歷史、參考編號、交易日期、工作台尾數、公開查單、現金 CSV、尾數提醒及跨月渠道／營運報表。未分攤部分退款的毛利標示未知；現金跟隨各事件日期，商品收入暫按最後收款日期。新訊息暫用系統範本。保留現有全額付款路線；首次事件只能無關聯款項待付款單。獨立 JS 合成流程及語法 PASS，完整 CI、付款更正、部分退貨及遷移／還原驗收尚欠。旗標預設關閉。


- P2-01 CRM 第一增量：新增店舖文件可選 customers，獨立穩定 ID、店舖 ID、名稱、IG、電話、電郵、備註、時間及封存。新訂單鎖內核對身份；同名不合併，歷史身份不回填。唯讀仍只獲商品投影；店主及編輯可操作。TALLY_CUSTOMERS=0；未完成前端及專項 API 驗收，新增 Python 測試待 CI。


- P2-01 CRM 第二增量：商戶可新增、修改、搜尋、封存、開單選客或快速建立新客，查看歷史訂單、實收及待交付；同名不合併，舊單身份未確認，訂單去識別移除連結。獨立 JS 同名情景及語法 PASS；新增回歸待 CI。TALLY_CUSTOMERS=0，客戶專項匯出、私隱清理、回購分析及真機驗收尚欠。


- P2-04 第一增量：單 SKU 預訂批次及正式預訂單模型，伺服器截單時間、容量、實際收貨、分配、到貨待分配保留及交付閘門。未到貨數不加入現貨；到貨增加現貨須鎖內有相符庫存異動；未完成分配不可交付。沿用付款、折扣及 CRM 驗證。TALLY_PREORDERS=0，尚欠商戶 UI、取消不足量及報表、專項 API／備份回歸；新增單元測試待 CI。


- P2-04 第二增量：批次工作台建立、開單（單 SKU）、香港時間截單、部分到貨、分配、延期及完成；現貨只隨實際到貨增減，待分配不可售，未分配齊全不可交付。預訂單沿用折扣、CRM、渠道、訂金及尾數；缺貨可在原單全退／取消，未支援單內減量取消。獨立 JS 合成分配及語法 PASS，新增回歸待 CI。旗標預設關閉；公開查單專項預訂狀態、整合報表、部分取消及備份驗收尚欠。

- P2-07 合作碼 SQLite 單元測試已新增，完整執行待 exact-commit CI。

- 合作碼提交 `207b41e`／`5e90a44` CI 失敗：測試使用不適用 CI unittest discovery 的 `from server import`；日誌確認 ModuleNotFoundError。已改用同目錄 import；修正後 CI 待確認。亦修正訊息類別錯誤加入 STATES 的問題。

- P2 合成 SQLite WSGI 跨功能回歸新增於 server/test_p2_integration.py；待 CI，未聲稱通過。


## P2 全套驗收接續
- `4d659866cd2c35a5cbc150f87e5207d3dbb62609` [CI 49298333163](https://github.com/Kylekk29/Tallymint/actions/runs/49298333163) PASS（214 Python tests，1 skipped: PostgreSQL 不執行 SQLite-only migration；33 JS groups，商戶 UI／規格、Chromium、Windows/Linux launcher、Docker、Compose/Caddy、隔離備份驗證、dependency audit）。[Static Security 49298333074](https://github.com/Kylekk29/Tallymint/actions/runs/49298333074) PASS。
- 新增 all-P2 獨立瀏覽器、公開查單及跨功能備份實際還原測試，尚待此提交 CI。真機、正式 SMTP、實際商戶未測。

## Commercial Master Plan v2.1 increment (2026-12-15)

- Spec read in full (1016 lines; 488 tracked IDs). Register generated at `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md` with all 270 P0–P2 original IDs, 7 P3, 119 technical IDs, 64 UX micro IDs and 28 page UX groups.
- Commands run locally (Windows Python 3.12 venv, Node):
  - `python -m unittest discover -s server -p 'test_*.py'` → Ran 241 tests, OK, skipped=60 (PostgreSQL disposable-service tests).
  - `node test.cjs` → 39 groups PASS.
  - `node tests/merchant_ui.cjs` → 5 groups PASS.
  - `node tests/specs.cjs` → 1 group PASS.
  - `node --check core.js` / `node --check ui.js` → PASS.
  - `python build_frontend.py` → generated Tallymint.html, web/index.html, manifest/icons.
- New tests in `server/test_commercial_codes.py` (8): policy 14-day new trial/legacy until preserved, admin policy activation + audit, coupon creation/quote/limits/roles/partner-code isolation, coupon reservation quota/release/idempotency, redemption atomic replay/quota/restart/tenant isolation, cross-plan conflict/service usage, two-shop last-slot race (1×200, 1×409, 1 event, 1 grant), bad input validation.
- Exact commit `fb64011` GitHub Actions: Tallymint CI [49540485679](https://github.com/Kylekk29/Tallymint/actions/runs/49540485679) success; Static Security Checks [49540485651](https://github.com/Kylekk29/Tallymint/actions/runs/49540485651) success (including Chromium, both launchers, Compose/Caddy/Docker, dependency audit).
- NOT RUN locally: Chromium/WebKit Playwright browser suites, Docker Compose/Caddy/image build, Windows/Linux launcher build, real SMTP/HTTPS/device tests, production capacity tests. Exact-commit GitHub Actions to be checked after push.

## Manual billing centre tests (2026-12-15)

- New `server/test_billing.py` (9 tests): server-priced requests with coupon reservation/expiry/release, private proof validation/storage/admin-only access/tenant isolation, atomic approval with receipt/coupon consume/grant, duplicate reference and re-approval rejection, rejection releasing coupon, concurrent admin approval extending once, expired shop paying and restored write access across restart, quote-expired manual exception, role/staff/tenant/bad inputs, backup archive containing private proof, account deletion removing proof.
- Local Windows venv: `python -m unittest discover -s server -p 'test_*.py'` → Ran 250 tests, OK, skipped=60 (PostgreSQL disposable tests).
- JS: `node test.cjs` 39 groups PASS, `tests/merchant_ui.cjs` PASS, `tests/specs.cjs` PASS; `node --check ui.js/core.js` and admin inline script syntax PASS; `python build_frontend.py` regenerated assets.
- NOT RUN locally: Chromium/WebKit browser suites, Docker/Compose/Caddy/launcher, real SMTP/HTTPS/device tests. Exact-commit GitHub Actions must be checked after push.

## Persistent demo tests (2026-12-15)

- New `server/test_demo.py` (4 tests): persisted session reload/restart, demo cookie rejected by merchant/admin APIs, cross-session isolation, stale revision/idempotency, invalid data/image reference rejection, reset only current session, anonymous event dedupe/validation, TTL replacement/cleanup, item/operation/session quotas, no email/main-DB/external side effects, concurrent revision conflict, last-unit hold availability zero.
- New shop slug checks: `kk` → `kk`; `kk!` → `kk-2`; duplicate display names still rejected; existing URL behaviour preserved.
- Local: Python 254 tests OK (skipped=60 PostgreSQL); JS 39 groups + merchant_ui + specs PASS; frontend regenerated. Chromium/WebKit and exact-commit CI to be checked after push.

## Plain HTTP development mode tests (2026-12-15)

- `server/test_development.py`: 10 tests PASS (invalid `--plain-http` combinations rejected, origin/certificate/settings regression).
- Full local Python: Ran 254 tests, OK, skipped=60 (PostgreSQL); JS `test.cjs` 39 groups, `merchant_ui.cjs`, `specs.cjs` PASS; frontend rebuilt.
- CI exact commit `73396b1`: Tallymint CI 49548065280 success, Static Security 49548063639 success (Chromium, Compose, Docker, dependency audit). Exact-commit CI for `c6b2e60` to be verified after push.
- Local runtime smoke (HTTP LAN mode): `http://192.168.1.30:8000/api/health` 200, `/app`, `/shop/kk`, `/demo`, `/admin` 200; temporary admin login 200; dev cookie without `Secure`; signup options managed/open with 14-day policy.

## 2026-12-15 Wave 0/1 policy v2 and P0 acceptance

- Commits: `04eca52` (F03 mobile cart total + browser fixture port/handshake), `61e79a3` (policy v2, plans, admin payment/policy settings, retention/backup, P0 fixes), `7d91333` (IGSHOP50 seed, legal consent records, append-only billing adjustments, PostgreSQL schema parity).
- Python: `.venv\Scripts\python.exe -m unittest discover -s server -p "test_*.py"` -> Ran 268 tests, OK (61 skipped; PostgreSQL-only locally). New `server/test_policy_v2.py` covers default plans/prices/31-day period, Ultra `-1` unlimited vs Pro cap, legacy snapshot preservation, unconfigured payment rejection, old quotes/receipts/grants immutability, coupon shop/use/cycle separation, IGSHOP50 seed, legal consents and append-only adjustments.
- JavaScript/Browser: `node --check core.js` / `ui.js`; `node test.cjs` 39 groups; `tests/merchant_ui.cjs`, `tests/specs.cjs`, `tests/landing.cjs`, `tests/track.cjs`, `tests/browser.cjs` and `tests/p2_browser.cjs` passed on Chromium with isolated loopback port 8899, temporary SQLite and ready-file identity check. Chromium/WebKit simulated layouts are not physical device verification.
- Frontend rebuild: `python build_frontend.py`; `web/sw.js` cache `tmshop-cloud-v12`.
- CI: `04eca52` Tallymint CI + Security succeeded. `61e79a3` Security succeeded; Tallymint CI failed in PostgreSQL runtime tests because new tables were missing from the experimental PostgreSQL schema. `7d91333` adds `shop_entitlement_snapshots`, `legal_consents`, `account_deletions` and `trial_records` to `postgres_schema.py`; exact-commit CI result must be checked before Tracker rows claim VERIFIED. Production remains NO-GO.

- 2026-12-15 follow-up `1599ec0`: payment snapshot on billing requests, admin payment toggles and Trial product limit, Ultra contact action, landing plan product caps, coupon stale-response guard, product name/SKU edit flexibility and skuHistory search, PostgreSQL schema/backup parity for new tables. Local targeted Python suites passed; CI pending for this SHA.

# Tallymint — commercial development handoff

## 2026-12-19 · Operator CLI 立即永久清除（跳過 90 日保留期）（最新）

- Owner 明確要求「CLI 可以直接 bypass 90 日刪除 timer」。Code commit `bd91aec0c2a6fbd66dbb5652fbd23ed4fd195d21`：operator CLI 新增 menu **5「立即永久清除商戶（跳過保留期，不可復原）」**；查看紀錄改為 menu 6。
- 流程：先列全部商戶 → 選編號／登入帳號 → 顯示警告 → 必須完整輸入 `PURGE <登入帳號>` 及可選原因。若商戶未排程刪除，先經 `schedule_deletion` 安全排程（撤銷 access/sessions/links、關 billing、寫 deletion journal 及 audit）；再將該商戶 `account_deletions.purge_after=now`、寫 `shop.delete.force_purge` audit，呼叫現有 `app.purge_due_accounts(at=now, only_user=user)` 只針對此商戶清除，並寫 `shop.delete.purged` 及 JSONL `merchant.deletion.purged`。已排程帳戶亦可直接走呢條路（涵蓋用戶嘅舊 admin-script scheduled 案例）。
- `app.purge_due_accounts` 加 backward-compatible 可選 `only_user` 參數，只會選指定商戶；原有 expiry call 不變。清理沿用既有 purge：本機圖片／付款證明檔、billing_proofs DB、detach billing history、sessions、operations、email_tokens、license_codes、public_orders、trial_records、entitlement snapshots、deletion schedule 及 shop row（連同 FK cascade）；deletion_journal intent 保留，舊加密備份唔會被 CLI 即時抹除，仍按備份保留政策過期；如要即時清備份需要另行處理備份儲存。
- Tests（用 workspace `TEMP` 令 SQLite temp files 可寫）：`cd server && python -m unittest test_admin_accounts -v` → **5 tests OK**，包括新 `test_immediate_purge_bypasses_retention_and_removes_only_selected_shop`（先 cancel 錯確認、再 purge 已 active alpha 會 schedule+purge、beta 已排程只 purge 指定；media dirs 清除、另一商戶仍留、force_purge/purged audit、JSONL）；另 targeted `test_app...test_account_deletion_removes_sessions_and_local_images`、`test_billing` 2 個 purge-related tests、`test_trials...deleted_shop...` 全 PASS（4 tests）。之前 `python` direct run 因 TEMP 唔可寫而短暫失敗，設定 workspace TEMP 後全部 pass；非產品 bug。
- 未喺 user server 執行任何 purge；server 需 `git pull --ff-only && docker compose -p tallymint up -d --build` 後 menu 5 才可用。CI 用 `[skip ci]`，exact-SHA Actions **NOT RUN**（billing 仍阻塞）；repo public（owner confirmed）；Production NO-GO。Security history scan 仍未完成；current docs 已無實際商戶登入示例。

## 2026-12-19 · Owner override：任何未到期刪除都可 recover；Docker build 權限修正（前一批）

- Owner 明確指示「最高權限、照做」：commit `3721c23c74d2a56c6d0ddc3d88af3da757030f6a` 放寬 CLI 復原：任何 `deletion_scheduled` 商戶（無論係商戶自己 UI 要求、舊 admin shell script 或新 operator CLI 安排），只要商戶紀錄仍在且未到 `purge_after`，operator 可選 menu 4、完整輸入 `RECOVER <登入帳號>` 復原。唔會單純因為「唔係 operator CLI 安排」而拒絕；仍保留 purge 期限保護及 typed confirmation。
- 原狀態優先由最新 `admin_audit` `shop.delete` 的 `previous_status` 還原；舊 admin script／merchant self-delete 冇此欄位時，會按 `until` 推算：未到期還原 `active`，已到期還原 `expired`。復原會刪 `account_deletions`、移除 `/db/deletion-journal.sqlite3` 對應 intent（`deletion_journal.remove`）、寫 `shop.delete.recover` audit（含 `original_schedule`）及 JSONL；舊 sessions／已關 billing／已刪 email tokens 不會重建，商戶需重新登入。測試 `cd server && python -m unittest test_admin_accounts -v` → **4 tests OK**（包括 merchant-requested 可 recover、過 purge_after 仍拒、operator-CLI recovery、原子 schedule）。
- Dockerfile 權限事故：server 之前喺 `umask 077` pull，令修改過的 `server/deletion_journal.py` 在 image 變 root-only 600；tally 用戶 import 時 `PermissionError`，app crash-loop。已加 Dockerfile `chmod -R a+rX /app/server /app/web`（commit `b06df2927dd375b6d253cd82d51c640df180c549`）永久修正；即時 host 修法係只 chmod source（唔好 chmod `.env`）再 rebuild。User 之後已見 app healthy 及 CLI 可執行。
- 公開狀態：user 確認刻意將 repo 轉 **public**（`visibility:"public"`）；之前 HANDOFF/TEST_REPORT 寫 private 係 push 前觀察。已將我較早前寫入的實際商戶登入名稱示例從 current docs 改為 placeholder（`example-shop`），但舊 commit 歷史仍包含；依 owner 指令冇自行 rewrite history。安全掃描：current tracked files 未發現真正 token/private key pattern；`.env`／`token.txt` 未見於任何 history path；完整 history blob 掃描未完成及 docs 尚有舊私隱／歷史 exposure 待 owner 決定，唔可以當 public repo 已完成安全審查。`token.txt`（ignored）仍未被讀取或提交。
- CI／剩餘：commit `3721c23` 用 `[skip ci]`；exact-SHA Actions 0 runs／NOT RUN（GitHub billing/spending limit 仍阻塞）。Production 仍 **NO-GO**；未喺 user server 執行任何刪除或復原。

## 2026-12-19 · Operator 商戶帳戶 CLI：list／check／delete／recover／log（前一批）

- 實作 commit `c0abf98087849cb54408464300107ef0741390eb`（base `833f727`）。今次只加 server 模組、host shell wrapper、tests 及 docs；冇改 web/PWA 資產、冇改 production 設定、冇喺任何 server 執行刪除。之前 user 執行舊手動 script 時因 project 名錯而 service not running；後來已確認實際 project `tallymint`；本次 CLI 未喺該 server 執行。
- 新 [admin_accounts.sh](admin_accounts.sh)（host wrapper，executable）：由 `/opt/tallymint` 執行，經 `docker compose exec app python server/admin_accounts.py` 入容器；支援 `TALLY_COMPOSE_PROJECT`（可選，會先驗證 project name）及 `ADMIN_ACTOR` audit 標籤；stdin TTY／pipe 自動加減 `-T`。更新程式後要 `git pull --ff-only && docker compose -p tallymint up -d --build` 才會有新 module 喺 image。
- 新 [server/admin_accounts.py](server/admin_accounts.py) 互動 menu：**1 列出商戶、2 檢查單一商戶、3 安排刪除商戶、4 復原已排程刪除（其後頂部 owner override 放寬為任何來源）、5 查看近期 operator CLI 紀錄、0 離開**。另支援只讀 `--list`、`--check USER`、`--log [N]`；刻意冇 `--delete`／`--recover` 一鍵參數。
- 刪除流程：先列全庫商戶，接受編號或登入帳號；顯示所選店名／店主／狀態；必須完整輸入 `DELETE <登入帳號>`，可選原因；之後 `schedule_deletion` 在 `BEGIN IMMEDIATE` 單一 transaction 內寫 deletion_journal、`shops.status='deletion_scheduled'`、`account_deletions`、關閉 pending billing、撤銷 sessions／staff sessions／email tokens／public orders、寫 `admin_audit` `shop.delete`（含 `previous_status`）。保留期跟 policy（預設 90 日）、備份 30 日；舊 business document 保留到 expiry worker purge。成功後追加 JSONL `/db/admin-cli-audit.jsonl`（0600；actor、user、時間、原因、retention；不含密碼／email 全文／token／客戶資料）。
- 復原流程：只列出 `deletion_scheduled` 商戶；必須完整輸入 `RECOVER <登入帳號>` 加可選原因。當時限制為最新 `admin_audit` `shop.delete` 係由 operator CLI 建立（有 `previous_status`）才准；其後已由頂部 owner override 放寬至任何未到 purge 的來源。復原會還原原 status、刪 `account_deletions`、刪除 `/db/deletion-journal.sqlite3` 對應 intent（`deletion_journal.remove`），並寫 `shop.delete.recover` audit＋JSONL。已過 purge／已清除仍唔會假裝復原。成功只恢復帳戶狀態，唔會重建舊 sessions、email tokens、已關 billing 或已移除附件；商戶需重新登入。
- 檢查流程使用 `admin_directory.detail` 安全 DTO：只顯示遮罩 email、店名／店主、方案／授權、到期、用量、MFA、現存 sessions、最近登入、刪除排程及近期 CLI 紀錄；唔顯示密碼 hash、secret、token 或客戶資料。操作紀錄 menu 讀取 JSONL；JSONL 只作 operator CLI 紀錄，持久 DB `admin_audit` 同步有 delete／recover。
- 測試：`cd server && python -m unittest test_admin_accounts -v` → **4 tests OK**（原子 schedule／audit／保留商業文件；interactive 錯誤字串取消再成功刪除／records／--list 唔露 email；recovery 還原 status、刪 schedule、清 journal、禁止錯確認；其後 owner override 已放寬 merchant-requested 可 recover，已過 purge_after 仍不可）。`py_compile`、`bash -n admin_accounts.sh`、`python server/admin_accounts.py --help` PASS。今次只加新模組，冇重跑 14 分鐘 full local_acceptance／全 server suite（先前 clean snapshot `b73f882` full PASS 仍係上次 production-code baseline）；PWA cache 仍 v80。Docs：[ADMIN_CLI.md](docs/ADMIN_CLI.md) 已加入 docs README。
- **CI／visibility**：commit 用 `[skip ci]`；exact-SHA GitHub Actions **NOT RUN**（GitHub billing/spending limit 仍阻塞，上一次 `b73f882` runs 未開始）。該批 push 前 repo 仍 private；其後 owner 確認轉 public（見頂部最新段落）。ignored `token.txt` 未讀取。Production 仍 **NO-GO**；今次未部署。

## 2026-12-19 · Real SMTP failure/retry acceptance（前一批）

- 基準 `eee858b`；測試／harness commit `ab65f6c184e8c6cf59b7d9b8cda9259f7754ca68`。Owner 指示 go ahead 做真實 SMTP failure/retry；未做 production deployment、未寄第三方客戶電郵、未改 production。生產程式碼冇改；只加測試及 test-only harness。
- `server/test_smtp_transport.py` 用真正 loopback TCP SMTP protocol server（冇 mock `send_email`），第一次 `MAIL FROM` 回實際 transient `451 4.3.0`，令真 `smtplib` 路徑失敗，再由下一 request 成功送達。4 tests PASS：1) 初始註冊驗證寄件失敗：201、`verification_mail_sent:false`、email_verified 未變、無 verify token、log 無收件地址；resend 成功後真 SMTP MIME 內含 token 並可確認電郵。2) 已有驗證 link 時 resend 失敗：503、舊 link 仍存在；成功 resend 後舊 link 失效、新 link 有效。3) password reset SMTP 失敗：response 保持 generic 200/shape、未存 reset token；retry 成功後真 code 完成重設。4) email change SMTP 失敗：503、舊 email 未變、無 pending token；retry 成功 confirm 新 email 並寄出舊地址通知（經真 SMTP）。
- `tests/browser_server.py` 新增 opt-in `TALLY_TEST_REAL_SMTP=1`，用 app 真正 `smtplib` 而唔用假 `capture`；預設原有測試 capture 模式不變。`tests/auth_pages.cjs` 新增 `LocalSMTPServer` 及 real-SMTP flow：390px 真 Chromium `/register` 首次真是 451 失敗 → UI 顯示「暫時未能寄出」及 retry 按鈕 → 按「重新寄出驗證郵件」經真 SMTP 成功 → 由實際 SMTP MIME 提取驗證 link 開 `/app#verify=...` → `/login?verified=1` 並顯示「電郵已驗證成功」。`node tests/auth_pages.cjs` 全套 PASS（連原有 R04、deferred、invite、blocked、MFA、reset、onboarding）。
- Opt-in live provider smoke（owner-authorized、無客戶資料）：先向關閉嘅 loopback TCP port 用 app `send_email` 觸發真正 `ConnectionRefusedError`，再 restore 本機 Git-ignored `.env` 的 SMTP 設定用 app `send_email` 重試；configured provider（Resend SMTP）回傳 **ACCEPTED**。冇印出 recipient／secret；未有 IMAP，所以「provider accepted」不等於已獨立確認 inbox 收件。證據摘要只留喺 Git-ignored `.local-pilot/smtp-live-smoke.txt`。
- 結果：`python -m unittest test_smtp_transport -v`（server cwd）→ **4 tests OK**；`node --check tests/auth_pages.cjs`、`py_compile` PASS；`node tests/auth_pages.cjs` PASS。先前 clean-snapshot `b73f882` 的 full `local_acceptance.py --timeout 1200` 仍係 PASS；今次只改 tests/harness/docs，所以冇重跑 14 分鐘 server acceptance 或 build；沒有新 production code 變更。PWA cache 仍 v80。
- **C08**：real SMTP failure/retry 已由 server socket-level tests＋真 Chromium `/register` failure→retry→link confirm 覆蓋；`429 countdown on new pages` 及 physical devices 仍 **NOT RUN**，所以 C08 保持 `IMPLEMENTED — TESTS PENDING`（不升級 VERIFIED）。下一步：補 429 countdown browser state（或 owner 接受範圍），再做 TM-03-A／TM-04-A／TM-05-A／TM-10 blockers。
- **CI／visibility**：`ab65f6c` 用 `[skip ci]`；GitHub Actions billing/spending limit 仍阻塞（之前 `b73f882` exact-SHA jobs 未開始），所以今次 exact-SHA CI 為 **NOT RUN**，冇 CI PASS 聲明。Repo 仍 private；ignored `token.txt` 未讀取，公開程序繼續 STOP，未改歷史。Production 仍 **NO-GO**。

## 2026-12-18 · SYS-001、SYS-003、全庫商戶目錄；fresh DB Docker guide（前一批）

- 基準：origin/main 已用 proxy `git fetch` 安全 fast-forward 到 `faa940cc0dad28fece7dac57595e2e86beb51fcd`（先前交接 `daeaf317...` 嘅 code 已含在內）。實作 commit：`b73f882cf538c35eed799fca3c2d4accff159ec8`。用戶原有 `.gitignore` 修改（新增 `token.txt`）一直保留、冇 stage 或丟棄。
- 用戶最新方向：以**全新系統／全新空 database** 為準，唔需要舊資料 migration；現有舊資料完全唔理。新 Docker fresh-deployment guide 已加 [docs/FRESH_DOCKER_DEPLOY.md](docs/FRESH_DOCKER_DEPLOY.md)（由 DEPLOY/README/docs README 連結），用新 Compose project 名建立空 volume，包含 env、首次管理員、MFA、全庫搜尋、備份還原及 NO-GO 檢查。冇部署任何 server。
- **SYS-001 登入條件式 MFA**：server 成功無 MFA 回 `mfa_required:false`；已啟用者喺密碼正確後先回 401 `mfa_required:true`，錯誤密碼唔披露此欄。`web/login.html` 初始隱藏、冇 `required`；精確標籤「雙重認證碼或復原碼」；登出/返回、輸入帳號或密碼、非 MFA 錯誤及 stale response 會重設 challenge 同清 code，避免帳戶枚舉或跨帳戶沿用。
- **SYS-001 認證器輪替**：`/api/auth/mfa` 新增 `rotate_start`、`rotate_confirm`、`rotate_cancel`（現有 start/confirm/rotate_recovery/disable 保留）。需要最近 10 分鐘登入 session、正確密碼及現有 factor（TOTP 或未用復原碼）；新 secret 用 `TALLY_MFA_KEY` AES-GCM 封存，只存 server-side `pending_factors`（purpose=`rotate`），綁定 session、5 分鐘、每帳戶既有 10 次/15 分鐘限流；同一 transaction 以 compare-and-set 原子切舊 secret、重發 8 個新復原碼、清 pending、撤銷其他 sessions 及 email/reset links；目前 session 保留。取消、逾期、錯新碼、錯誤密碼或過期 session 都唔會改舊 factor。成功後舊 TOTP／復原碼即時失效，新復原碼只顯示一次且不可重用。新增 audit action 不含 secret；冇 secret 入 URL/log。
- **SYS-001 角色／私隱**：merchant MFA 路由明確只准 owner 自己 workspace；staff session、其他 workspace 或 cross-tenant header 被拒。Admin 具名 MFA、獨立密碼及 role gate 冇放寬；auditor 只新增獲准 exact read-only `POST /api/admin/shops/query`，其他 mutation 仍拒。新增 `server/test_workspaces` 6 個 MFA 測項（12 tests 全 PASS），連同 `test_admin_identity` 3 PASS，覆蓋無 MFA／錯密碼／錯碼／recovery 重用／輪替成功、取消、過期、錯新碼、recent-session、CSRF、owner/staff/tenant、並發兩個 confirm 只有一個成功。`tests/auth_pages.cjs` 真 Chromium 新增登入欄位 label/required/reset、設定頁輪替 QR、舊認證器失效、新 TOTP／新 recovery code 一次用及重放拒絕、密碼重設保留 MFA 等流程，整套 PASS。
- **SYS-003 註冊頁溢出**：真因係 `web/register.html` 兩欄 grid 最小寬度令 form 欄喺約 721–758px 被 `.auth-shell` 裁切，加上長錯誤／長 email 唔換行，以及 36px 高密碼 toggle 同部分 link 未達 44px、focus outline 太弱。已改 canonical CSS：grid tracks `minmax(0,...)`、mobile 單欄由 720→760px、`overflow-wrap:anywhere`、44px 控件及清楚 `:focus-visible`；冇用 `overflow:hidden` 蓋問題、冇移除功能。新 `tests/register_layout.cjs` 用真 Chromium 覆蓋 320/360/390/430/768/1024/1440、直橫屏、12 個邊界寬度、Tab 18 站、long 409/成功長 email、R04 重複公開店名＋唯一 login、invite-only、mail-not-ready、managed-accounts-disabled：**12 scenarios、6773 assertions PASS**。既有 `tests/auth_pages.cjs` 亦 PASS。
- **Admin 全庫商戶目錄**：新增 `server/admin_directory.py`，`/api/admin/shops/query`（POST body，唔把 email 放 URL）及 `/api/admin/shops/{user}`，舊 GET `/api/admin/shops` 相容返回 server 第一頁。全資料庫參數化查詢／搜尋（login、店名、店主、完整 email、plan、status、驗證、用量、日期、授權字眼）、filter、usage filter、穩定 sort（account/expiry/latest/created/activity，全部 user tie-break）、server clamp page 1..pages、page_size 1..100、q 最多 160 字及 8 詞、明確 filtered total 加 global stats（total/active/trial/subscription/soon/expired/unverified/verified/deletion_scheduled、active_by_plan、expiry_bins）。列表 email 只出遮罩，不回 pw/salt/document/iv/MFA secret/recovery hash/token/proof/bank ref；legacy/無效文件用量顯示未知而非 0；detail drawer 用 explicit allowlist 顯示授權、usage、trial、grants、最近付款摘要；CSRF/Origin/admin/auth/rate limit 保持。SQLite migration 只加索引（shops plan/status/until、email_verified、sessions user/created）；實驗 PostgreSQL 完整目錄回 409，不作取樣冒充全庫。Server `test_admin_directory` 2 tests PASS（1,105 shops、>1,000 search、分頁、filters、injection、隱私 keys、global vs filtered、CSRF/跨角色）及 `test_admin_identity` auditor read-only test PASS；真 Chromium `tests/admin_directory.cjs` PASS（1,007 shops、pagination/search/error-retry/loading/detail keyboard/320px mobile、masked/private fields）。
- **Docker guide**：[docs/FRESH_DOCKER_DEPLOY.md](docs/FRESH_DOCKER_DEPLOY.md) 以 fresh empty database 同新 Docker project/volume 為準，涵蓋三個 secrets、SMTP/設定、Nginx loopback、首次具名 admin + MFA、全庫目錄、商戶 MFA 輪替、備份還原、更新及仍然 NO-GO 清單。本輪未 deploy、未改 production。
- **建置／驗證**：`python build_frontend.py`（及 `python build.py`）重建成 `Tallymint.html`／`web/index.html`，PWA cache `tmshop-cloud-v80`；`node test.cjs` **60 groups PASS**、`tests/merchant_ui.cjs`／`tests/specs.cjs` PASS、`node --check` 全部 PASS。`node tests/p2_browser.cjs` PASS；`tests/auth_pages.cjs` PASS；`tests/register_layout.cjs` PASS；`tests/admin_directory.cjs` PASS。完整 `local_acceptance.py --timeout 1200` on committed snapshot `b73f882...`：**PASS**（24 steps：build/parity、469 server tests（64 skipped）、60 JS groups、merchant_ui/specs/workbook/V2 smoke、landing/track/catalogue、auth_pages、register_layout、admin_directory、merchant browser、p2_browser 全部 PASS）（見 `.local-pilot/acceptance-report-b73f882/summary.json`）。
- **CI／visibility**：已正常 push `main`（`faa940c..b73f882`，冇 force）。push 後 exact-SHA `b73f882...` 觸發 `Tallymint CI` run `50329598544` 及 `Static Security Checks` run `50329598522`；兩者都喺 job 開始前標 failure，GitHub annotation 明確寫「recent account payments have failed or your spending limit needs to be increased」，**steps 冇執行，CI tests NOT RUN，不能當 PASS**。因 billing 仍未可用，之後 docs-only commit 用 `[skip ci]`。repo API 實測仍 `private:true`；發現 ignored `token.txt`（未讀內容），按安全指示停止任何公開程序、未改歷史；需要你安全處置及完成 tracked/history/branches/tags/secrets/license 審查才可公開。
- **仍未完成／風險**：Production **NO-GO**。未做 TM-03-A、TM-04-A、TM-05-A 及 TM-10 blockers；未部署 staging Nginx、未做實體 iPhone/Android/Safari、真 SMTP failure/retry、異地備份還原、PostgreSQL 全庫目錄（實驗功能回 409）、到期窗口可配置化、paid-by-payment-evidence／gifted/admin-grant 獨立分類。`SYS-003` 真機／200% zoom／screen reader 未做；Chromium PASS 不等於真機。後續先查 CI，再按 V2 roadmap 做 TM-03-A/04-A/05-A 及 TM-10 blockers，勿盲目加功能。

## 2026-12-18 · 接手前 pending handoff（歷史；已被頂部新段落取代）

- Latest code HEAD checked before this documentation-only handoff: `daeaf317e6a53639b757cbaff341fbb3d18157d5` (immutable SKU + merchant custom code; PWA v79). Repository visibility observed: private. No push workflow runs found for that code SHA; no CI PASS claim.
- Existing code inspection: `web/login.html` already initially hides its MFA field and handles a server `mfa_required` response; verify the full flow and required-state transition, use exact visible label 「雙重認證碼或復原碼」, and clarify only after valid initial credentials. `web/register.html` uses a constrained two-column auth shell; reproduce actual narrow-width/scroll problem before correcting. `web/admin.html` explicitly warns that only the first 1,000 shops are loaded and that search/pagination/statistics cover that sample; existing search placeholder is 「帳號或電郵」. This is not whole-database search.
- Pending SYS-001: enforce conditional MFA on merchant login, preserve recovery code single-use semantics; authenticated, recent reauthentication and existing-factor verification for staged authenticator secret/QR rotation; verify the new authenticator before atomically retiring old secret, preserve one-time recovery-code regeneration with proper authorization, audit and rate limits. No account-enumeration shortcut, bypass or secret logging; verify owner/staff flows where supported and distinct admin policy.
- Pending SYS-003: fix reproduced registration overflow; real Chromium desktop/mobile tests including 320/360/390/430/768/1024/1440 px, accessible keyboard/focus, long field errors, no clipped controls or unintended horizontal scroll. Preserve existing R04, deferred verification, signup policy and server validation.
- Pending admin merchant directory: implement authorized server-side cross-database search/filter/sort/pagination/counts (not client sampling), including login/store/owner names, email, shop ID/slug, plan/subscription, status, usage/quota, verification, dates and non-sensitive operational summaries. Detail panel for authorized additional metadata, not password hashes/TOTP secrets/recovery codes/tokens/customer personal data. Parameterized queries, stable pagination, role gates, masked personal fields where appropriate, minimal responses, safe export, audit and regression tests including >1,000 shops. Never confuse sampled counts with global totals.
- Acceptance: check fresh main/AGENTS.md/README/DEPLOY.md/Tracker and relevant source; build assets from canonical sources; test exact committed snapshot, including `python local_acceptance.py --timeout 1200`; document truly executed results. Last full green snapshot reported in prior handoff was `7bebde6`; current code only has targeted PASS evidence from previous handoff. Remaining TM-03-A/TM-04-A/TM-05-A/TM-10 gates are not waived. Preserve history/tenant boundaries/transaction rules; no new unrelated scope.
- Commit/push normal fast-forward only. Prior owner direction was [skip ci] due to quota; check actual CI availability and record exact-SHA status honestly. Owner previously confirmed intent to make repo public after requested fixes; publishing is deliberately deferred to the continuation operator only after full tracked-file and Git-history secret/privacy/license audit, clean results and successful acceptance. If exposure is found, STOP and report (do not rewrite history without explicit approval). No production deploy or live billing authorization. Production remains NO-GO.
- This entry is a handoff only. No implementation, build, regression test, deployment, or visibility change was performed in this handoff turn.

## 2026-12-17 · SKU immutable business key + merchant custom code

- Owner direction (supersedes R04 controlled SKU rename): `sku` is the merchant-visible business key and is immutable after a product/variant has been created. Both `upsert` in `core.js` and `managed_validation.valid_transition` reject a SKU change; the edit dialog makes SKU read-only for existing products. Legacy `skuHistory` documents remain structurally readable and keep their old-code collision protection, but no new SKU history is generated.
- `barcode` stays a separate optional editable code. Added optional `customCode` (`店舖自訂代碼`, up to 40 chars, trimmed, no control chars) for the merchant's own reference; it is editable, searchable in inventory, shown in product detail, and is not a primary key or part of SKU/barcode uniqueness.
- Verification after this delta: `node test.cjs` 60 groups PASS, `tests/merchant_ui.cjs` PASS (immutable SKU, legacy history uniqueness/search, editable/searchable customCode), `server/test_specs.py` 13 PASS (immutable transition + customCode validation), `server/test_app.py` 55 PASS. Build assets regenerated and PWA cache is v79. Full `local_acceptance.py` was not rerun for this delta; its last full green run was `7bebde6` before the storage/docs tidy and this SKU change. No production claim.

## 2026-12-17 · Early Finish: standalone auth, R04, deferred verification, origin and account-action limits

- Base `aa962d7602ab4e6397acd018cda4f9eb95eab151`; implementation commits `611a1f7f35b5a62bfcc235ce64c0e2730f491de9` (standalone auth/R04/origin/limits/onboarding UI), `8066d18b20ae0803eae4c54007e8e804b62c575b` (deferred verification, local SMTP, HTTP-default launcher and package import fix) and `7bebde67841ad0e7cd20b78dfe00791982812ec0` (field-specific registration conflicts and deferred-verification test alignment). The storage/tidy/deployment-guide commit is the commit containing this section.
- Owner-directed scope: `/login` and `/register` are the only normal sign-in/registration entry points; `/app` and `/shop/<slug>` redirect unauthenticated visitors to `/login`. The old auth modal and the legacy Tallymint-1 encrypted-account compatibility login UI were removed. Existing legacy data is not deleted; the existing backup-import path remains. R04 requires an explicit unique login name and allows repeatable public shop names; public names no longer generate or identify login accounts.
- Deferred verification (owner decision, supersedes the older pending R04 research note): unverified managed owners can log in, enter the shop, add products, create direct orders, use onboarding, change their login email and use settings; old server 403 gates were removed. A persistent non-blocking reminder and settings modal offer verification/resend. Email-change confirmation is sent to the new address and confirms/verifies that address. The public `/register` open-signup trial-length sentence was removed; the `email_verified` value remains accurate in session/entitlement responses.
- Onboarding now uses the reference-aligned "完成店舖基本設定" progress card with `n / 3`, a progress bar, task hierarchy and responsive CSS. Real Chromium covers three-step completion, reload, skip/resume, cross-device resume and isolated practice without mutating trade data.
- Origin/CSRF standard: `127.0.0.1`, `localhost` and `tallymint.shop` are trusted over HTTP and HTTPS on any valid port in every environment; other origins must be exact HTTPS origins via `TALLY_ORIGIN`/`TALLY_ALLOWED_ORIGINS`. Wildcards, paths, credentials and malformed ports are rejected. The guard applies to all write requests, including plain-HTTP development.
- Account rate limit: each account has a separate rolling 15-minute action bucket, default 10 attempts per named action (`TALLY_ACCOUNT_ACTION_LIMIT` configures it). Login and registration are separate actions; authenticated POST/PUT endpoints use method plus normalized path. Existing IP, login-email, verification and reset limits remain.
- Local launcher: `python main.py` now selects direct plain HTTP itself when no transport/environment/.env/Codespaces override is present (no `--plain-http` argument required); `--http --origin ...`, `--https`, `--lan-ip` and env/.env overrides remain. `main.py` reads only explicit SMTP keys from the Git-ignored project `.env`; complete SMTP settings use real delivery (Resend), otherwise the server prints `[LOCAL EMAIL PREVIEW — NOT SENT]`. No credential is committed. `server/password_reset.py` now tries its package-relative import first so `from server import app`/launcher load cleanly.
- Verification evidence: **full `local_acceptance.py --timeout 1200` on committed snapshot `7bebde6`: PASS** — build parity, tracker, 460 server tests (64 skipped), `test.cjs` 60 groups, merchant UI/specs/workbook/V2 suites, landing/track/catalogue, `auth_pages` (including deferred product + direct order + email change), merchant Chromium and P2 Chromium. This includes the owner-directed deferred-verification flow and field-specific registration conflicts. `tests/local_smoke.py` PASS for localhost/proxy/LAN/Codespaces and production rejection. Storage/database-folder follow-up (below) passed 28 targeted server tests + launcher smoke.
- Exact-head GitHub Actions is **NOT RUN**: owner instructed `[skip ci]` because CI quota is exhausted. Do not claim CI PASS. Physical devices, real SMTP failure/resend/429 browser states, staging Nginx, offsite restore and production deployment remain NOT RUN. Production remains **NO-GO**.
- Tracker: 15 affected rows (C01, C02, C04, C05, C06, C08, C09, C10, C12, C13, N02, N03, N15, SEC-01, SEC-06) updated truthfully; see `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md`. Next: remaining TM-03-A, TM-04-A, TM-05-A necessary acceptance and TM-10 blockers, then Early Stop; no unrelated scope expansion.
- Storage/deploy tidy: default DB/data root is now `db/` (`db/tallymint.sqlite3`; local persistent mode uses project-root `db/`, with automatic unencrypted local SQLite snapshots in `db/backups/<timestamp>/`). Compose mounts `tally_data:/db` and passes `TALLY_ACCOUNT_ACTION_LIMIT`; Dockerfile uses `/db`. Added root [DEPLOY.md](DEPLOY.md), rewrote root [README.md](README.md) as a concise GitHub/quickstart guide, refreshed [docs/README.md](docs/README.md), removed obsolete historical snapshot docs, and removed local temporary databases, old kits/zips, caches and old acceptance artefacts. Existing `tally_data` volume remains valid when mounted at `/db` (same volume root). Local raw snapshots are for fictional local data only; production uses encrypted `server/backup.py`.

## 2026-12-17 · Standalone `/login` and `/register` integration, R04 public-name rule

- Commit `9d7f3c881b9ccf9c8cb7bc81d0ea1423b5613481` (pushed to `origin/main`; normal fast-forward, no force). Added the owner-supplied `web/login.html` and `web/register.html`; `/login` and `/register` now serve those files through the WSGI static allowlist. Landing links point to the new pages. Legacy `/app#login` remains only for the Tallymint-1 client-side compatibility path and old verification links.
- R04 decision applied: unique shop login name and public shop name are separate; public shop names may repeat. Removed registration and rename rejection through `shop_name_taken`, plus the now-unused helper. Explicit `user` remains the unique login name; existing auto-slug allocation remains for callers that omit it. The supplied registration page sends explicit `user`, file user, separate owner/store names and uses the current `/api/register` contract.
- Targeted validation in the repository venv passed: 8 tests (`test_shop_slug.ShopSlugTests` including concurrent same-public-name registrations and duplicate-name rename, plus `test_app.ApiTests.test_landing_and_app_routes`). The complete server suite was started but cancelled after it stopped producing progress; it is NOT a pass. Browser validation of `/login`, `/register`, open/invite/disabled signup, verification retry, MFA and reset on the new pages is NOT RUN. Exact-head CI is NOT RUN (`[skip ci]`).
- Next: run the new-page browser integration matrix from `INTEGRATION_NOTES.md`, then redesign onboarding (the supplied integration only covers login/register). No production deployment or real charging.

## 2026-12-17 · TM-01 browser acceptance, email design integration and shared-intent fix

- Base `3dee43fa6786f6d4d3d8cf2f53e59888a6e5ee87`; scoped code commits `e1b5fcba7d9eb66e26bf441ae44de7dab312e10d` and `7bfad8a2576dfc64be61b058f7148add4b0092f4`.
- TM-01-A local Chromium PASS: 1440/1366/1024/820/768 desktop and 430/390/360/320 mobile; 1440×900 long-list scroll restore, 1440×600 independent sidebar scrolling, keyboard collapse → settings → return restore, More dialog background-scroll lock/focus return, and read-only URL denial. Physical-device checks remain NOT RUN under TM-08-A. Added regression assertions in `tests/browser.cjs`; PWA cache v77.
- `server/email_templates.py` now renders all 12 supplied Email Design V1 layouts as multipart/alternative HTML + plain text with escaped dynamic data and configured-origin links. The four active production hooks are verification, password-reset code, email-change confirmation and old-address security notice. The other eight layouts are renderer-only and have no automatic subscription, receipt, marketing or promotion trigger.
- Owner-requested Resend delivery checks succeeded to `huangkyle0209@gmail.com`: one neutral HTML check, 12 labelled layout previews, and four emails triggered through real app routes (verification, reset, email change, old-address notice). `.env` is gitignored; no API key or SMTP secret is committed. Gmail/Apple Mail/Outlook rendering, image blocking and dark-mode acceptance are NOT RUN.
- Removed test-only UI wording and `preview_mail` branches from shipped sources; local development capture now uses neutral `[LOCAL EMAIL PREVIEW — NOT SENT]` wording. Corrected stale tests for staged reset codes, multipart plain parts, duplicate sidebar/header shop text, extra-only product gallery fixtures, and V2 Today shipping/pickup labels (order status remains `已付款待交收`).
- Shared-intent bug found during exact acceptance: a second tab could cache `session.sharedPending` after the first tab acknowledged its write, then block the next submit locally without asking the server. `ui.js` now calls `/api/shop/intents` to refresh a cached marker before blocking; genuinely pending writes still block. `tests/browser.cjs` forces a stale marker and verifies the final-item conflict path; post-fix full merchant browser suite PASS.
- Verification evidence: `local_acceptance.py` on `e1b5fcb` passed build, tracker, all 451 server tests, JS suites, landing/track/catalogue and P2 browser; its merchant browser suite exposed the shared-intent race. After `7bfad8a`, `node test.cjs` 60 groups, `tests/merchant_ui.cjs`, `tests/specs.cjs`, `tests/v2_smoke.cjs` 37 checks, `tests/v2_ui_smoke.cjs` 21 checks and `node tests/browser.cjs` all PASS. Full committed-snapshot `local_acceptance` was NOT rerun to green after `7bfad8a`; that is the remaining verification gap. `local_acceptance.py` now allocates a free port per Chromium suite because a stale Dec-15 `main.py --temporary --port 8765` process had collided with fixed port 8765.
- CI: exact-head Actions NOT RUN (`[skip ci]` per existing instruction); check the pushed SHA. Production remains NO-GO; no production deployment, live charging or third-party customer email.
- Next owner-directed product work: replace modal authentication with standalone `/login` and `/register` pages, then redesign the registration/email-verification/onboarding experience. Only after that complete TM-02-A and continue TM-03/TM-04/TM-05.

## 2026-12-17 · TM-09 guided demo and catalogue browser verification

- Base f3b519a23cd3e728e161a95f90a2ab4f2ef38dd7. Landing CTA opens /demo#reserve; guided last-item reservation uses existing isolated demo checkout and requires explicit confirmation. Protects existing drafts, missing/unavailable items and failed demo sessions, distinguishes actual last-item hold analytics from direct-order analytics. No real transaction path or commercial price change.
- Actual V8 source checks: 37 core (seven new demo guards) + 21 UI; JS syntax and baseline bundle parity passed. Both HTML clients regenerated and cache v74. Actual Chromium with mocked API on exact committed catalogue blob fd509f00e258f2fa4b60c6ae297acae231aa0779: 320/390/768/1440 layout, HTML injection rendered as text, currency, retry/revoked and malformed-token no-request; six cases passed. Equivalent Node Playwright test added to local acceptance, Node browser wrapper and full WSGI/merchant app tests NOT RUN.
- All TM-01 through TM-15 have implementation activity or existing functionality, but no full-release claim: full merchant browser, SMTP, real devices, cross-worker concurrency, backup/restore, pricing/policy and deployment acceptance remain open. Both experimental flags remain off. No CI per prior instruction. Production NO-GO.

## 2026-12-17 · TM-14/15 opt-in end-to-end implementation

- Base 12a32df93f42a26248e8550c227ca643120d43aa. Owner requests development through TM-15. Implemented separate SQLite handoff and publication tables, scoped routes, role gates, revision conflicts, assignee eligibility, independent work status and history; Today board, order handoff dialog, owner catalogue selection/preview/consent/revoke and public read-only page. No mutation of trade state. Catalogue allows only name/color/size/price and optional explicit store name; seven-day link rotates and can be withdrawn, changed fields/archived variants permanently withdraw on shop writes. Backup and restore strip public links. Default flags off; disposable preview `python main.py --experience-v2`.
- Actual tests: 12 local Python/SQLite unit tests PASS with mocked outer auth, Python module compiles; exact tested Git blobs verified (module 872fa2418a0ace3a79a0bbc2d7ae37bb06501ee5, tests 5594638180ebedd3558255b82a6d43033c998c2d). 12 isolated JS/integration source checks PASS, JS syntax and existing generated HTML parity PASS; regenerated HTML clients and PWA v73. Added WSGI test cases (NOT RUN). Full browser, auth/CSRF integration, backup/restore, production-like multi-worker, true devices, SMTP and CI NOT RUN; full Python app syntax not executed here. Neither flag enabled in production, no real publication or deployment. Production NO-GO.
- Engineering defaults: one handoff per order, owner and native editor staff only (no legacy cross-workspace or PostgreSQL); 500 recent board rows and 50 recent event display; 100 catalogue variants, 7-day link, no pictures or inventory/SKU disclosure, no indexing. Confirm with actual pilot and privacy review before enabling. Next: run full local acceptance and all TM-xx-A scenarios, no status promotion.

## 2026-12-17 · V2 home workflow, server-clock and catalogue/CRM refinement

- Base 684908d011fad999f498c2e79867719a0c829ccd. Inline owner onboarding checklist on Today derives progress from existing endpoint, distinguishes loading/error/skipped/completed and preserves existing demo isolation; no new formal transaction. TM-03 and TM-13 presentation time samples the server clock and monotonic elapsed time, handles unknown hold deadlines, refreshes boundary categories and labels failed sync. Transaction validation remains server authority. Staff login now supplies server time.
- TM-11 fixes extra-only photo gallery indexing and adds previous/next controls; TM-12 adds session/shop and stale profile checks before edits; no historical order rewrite.
- Re-executed committed-style V8 source assertions with mocked Node APIs, DOM and clipboard (30 core + 21 UI), plus 5 inline checklist markup fixtures. JS syntax and baseline generated HTML parity passed. Both HTML clients regenerated using the exact build composition; PWA cache v72. Full Node/Python suites, actual browser, SMTP, concurrency and physical devices NOT RUN. Production NO-GO.
- TM-14/15 remain unlaunched; Kyle requests development through TM-15, but do not publish live merchant data or enable paid/production flags. No CI per existing instruction. Next: full WSGI/browser, then gated handoff and opt-in catalogue implementation and privacy/restore checks.

## 2026-12-17 · V2 independent verification evidence (no CI)

- Implementation commit `2cad47bff9a1023e545c2f9f4d5d0099b0295802`; 19 actual core/pure UI source checks and 21 additional source-level checks against fetched committed JavaScript passed (40 total). Browser DOM/clipboard/network were mocked for UI checks; not a real browser.
- The committed `server/onboarding.py` SHA-256 `26f916c42e33412b6f2747b89a037ab9d7547570018726b3a55045778fe30f50` matched the locally executed Python copy exactly. Five independent SQLite route tests passed with mocked application auth, including persistence, idempotence, stale revision, prerequisite, tenant/role and no formal trade mutation.
- Added reproducible Node tests `node tests/v2_smoke.cjs` and `node tests/v2_ui_smoke.cjs`, plus `python -m unittest discover -s server -p test_onboarding_practice_unit.py`. Node wrappers/full local acceptance are not run here; source assertions executed in V8. `local_acceptance.py` now includes the two Node source checks. Full API, browser, auth/MFA, concurrency, actual clipboard, SMTP and physical devices remain NOT RUN.
- GitHub direct clone failed DNS in the isolated environment. GitHub Connector code retrieval and commit succeeded. Private Codespaces/local launcher is the next manual preview route; no hosted preview was started. No CI requested, no deployment, Production NO-GO.

## 2026-12-17 · V2 TM-01/02/04/05/06/07 · independent checks, no CI

- Base HEAD `09051ac555927a2bc81a1bc9caa167c81d3575a0`. Kyle requested local verification, not CI; this commit uses [skip ci]. Direct clone attempt failed DNS resolution in isolated environment; full app/real browser/WSGI/SMTP and cross-worker tests remain NOT RUN. No production deployment.
- TM-02: V2 server snapshot preserves legacy checklist and adds shop name, actual product and independent practice completion. Practice uses the same core place/stock functions on an isolated in-memory fictional shop; confirmed practice writes only tenant-scoped onboarding progress, not any trade records. SQLite migration idempotent; PostgreSQL onboarding remains unsupported. Local isolated SQLite route harness (mocked app auth) 5/5 passed including stale/duplicate, role, tenant and no trade mutation. New full API regression is added but NOT RUN.
- TM-01/04/05: reset sidebar preference on session reset, dialog focus fallback after rerender, distinct personal settings and shop display name, disabled unchanged/invalid save, cancellation and stale-name guard; owner name updates rendered header/sidebar. Existing email/password/MFA flows unchanged.
- TM-06/07: clearly distinguish formal order versus payment-free reservation; reply preview snapshots shop, order, payment, payment methods and templates, rejects stale/blank/cross-session copy; copy success explicitly asks merchant to paste, not sent. Core transaction semantics unchanged.
- Actual 19 source checks PASS in V8 on fetched core.js and patched pure UI functions; Node reproduction: `node tests/v2_smoke.cjs` (Node invocation here NOT RUN). JS syntax compilation PASS, baseline HTML parity PASS and both HTML bundles regenerated, PWA v71. These results do not qualify as full TM acceptance. Roadmap and historical acceptance retained; Production NO-GO.

## 2026-12-17 · V2 TM-01 mobile / TM-02 checklist / TM-03 follow-ups

- Base HEAD: `824e8be463185bebb3f931c00dffd77305b835b9`. Prior CI runs 49964546970 and 49964546904 both failed; job logs returned HTTP 404 BlobNotFound on retry, so root cause is unknown. Do not claim the failures resolved.
- Mobile owner navigation: 今日／開單／庫存／更多, with orders/settings/other existing routes in the more dialog. Viewer retains inventory and own-account direct entries, existing server authorization unchanged. Narrow desktop sidebar 184px, collapsed 76px. Browser assertions extended for independent scroll and mobile visibility.
- Today: use existing dailyWork source; unique orders by ID, overlapping reasons, action hints and clickable category counts, six preview rows plus full-list dialog. Inventory alerts separate. No payment, order, expiration or stock mutation changes.
- Onboarding: existing API/checklist remains authoritative; 0–3 actual task progress and next incomplete task CTA, separate demo link, existing skip/resume/restart. Server still counts first formal order, not demo practice, and profile completion uses owner name; do not claim V2 isolated practice completion or shop-name task implemented. No schema/auth changes.
- Actual checks: JS syntax compilation of source and test files, isolated follow-up dedup/order fixture, onboarding real-progress fixture and owner/viewer mobile markup fixture PASS; baseline HTML exact parity and regenerated two HTML clients. Full build script, Node suites, browser, real devices and SMTP NOT RUN here; PWA v70. New exact CI to check after push. Production NO-GO.
- Next: resolve CI and test live mobile/Today; design a server-backed isolated practice completion event that does not write real orders, then TM-04/05. No old tracker status promotion, production deployment or real charges.

## 2026-12-17 · Product Experience V2 / TM-01 initial shell

- Base HEAD: `5bd77ad3698607735b2c84d55bb52b46f25d9c21`. New [V2 outcome roadmap](docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md) supersedes the old 488-item queue for prioritization; retain historical evidence, validation and unresolved safety risks. No legacy status promotions.
- Source: grouped navigation, independent desktop nav scrolling, collapsible sidebar, persistent collapse for current page session, accessible names and active state, shop/account context. Existing mobile navigation and server auth, orders, stock and payment rules retained. Existing document scroll restoration preserved. Mobile four-entry redesign, complete focus restoration and physical-device acceptance remain pending.
- Actual checks: connector JS syntax compilation for ui.js, web/sw.js and browser test; isolated sidebar markup fixture for owner/viewer, escaping, active route and collapse; old HTML output exactly matched existing build algorithm, both generated HTML clients regenerated. Browser assertions added but NOT RUN; full build script and repo tests NOT RUN (private clone unavailable in this environment). PWA v69. Exact CI must be checked after push. Production NO-GO; no deployment.
- Next: TM-01-A browser/physical-device independent scroll, navigation and layout; then TM-02/03/04/05, or TM-10 blocker first.

## 2026-12-17 · 分步忘記密碼及條件式 MFA
- Owner 確認：先電郵驗證碼，只有已啟用 MFA 的帳戶再驗證認證碼／復原碼；未啟用者完全省略該步。每個成功狀態以真實 API 結果顯示，完成頁返回登入。失去必要驗證方式電郵聯絡客服，不設 bypass；正式客服信箱仍須設定及驗收。
- 後端 password_reset.py：8 位數字，10 分鐘，隨機 challenge 綁定、雜湊保存；各後續一次性證明 5 分鐘、每階段 5 次及 IP/mailbox rate limits；重新申請撤銷舊證明；MFA/密碼/電郵變更撤銷 reset proofs；舊 link 無法重設，商業文件不改，撤銷店主 sessions。SQLite MFA；實驗 PostgreSQL 仍未支援 merchant MFA。相同申請回應不披露帳戶/MFA 狀態，SMTP 時序等完整安全驗收仍待跑。
- 實際本機：6 helper + 6 route 單元測試（SQLite + mock app/SMTP/MFA）12/12 PASS、py_compile PASS；實際 UI 函式隔離 mock fixture 23/23 assertions PASS，JS 語法解析 PASS；按既有 build_frontend.py HTML 組合演算法生成兩份 HTML，基準輸出逐字一致；PWA v68。新增及修訂真 WSGI/MFA/browser tests 及完整 merchant_ui suite 未執行；不宣稱完整 repo 通過。
- 更新手冊、README、EMAIL-GUIDE 及 basic release checklist。未使用 Actions、未部署、未修改 Tracker 狀態。正式環境需完整 local_acceptance.py、真機、SMTP、實際 MFA/復原碼測試；舊重設 link 用戶須重新索取。Production NO-GO。

## 2026-12-17 · 基本功能缺口修正（本機有限驗收）

- C07：未驗證店主可更正地址；新電郵確認前仍禁止營運寫入，使用原試用期限及 trial claim。電郵確認時清除舊 verify/reset/change links；密碼更改/重設取消 pending change；已驗證帳戶改址要求現有密碼及已啟用的 MFA；嘗試通知舊已驗證地址。新增 helper unit/API regression。
- MFA：沿用現有驗證及 writer lock，可重新產生八個復原碼；舊碼失效，其他 session 撤銷；安全設定變更取消待確認電郵更改。新增 test_workspaces regression。
- A09/C17/M12/TR-04：設定/驗證頁加入使用協助、非敏感支援摘要、獲批准的可配置 TALLY_SUPPORT_EMAIL（預設空白）及店內七日到期提示。未開啟新旗標、未改收費或正式部署。
- [基本功能發布清單](docs/BASIC_FEATURE_RELEASE_CHECKLIST.md) 記錄餘下高風險功能及旗標。更新店主手冊，PWA v67。
- 實際本機：新 email_lifecycle helper 的 5/5 SQLite 單元測試及 py_compile PASS。Connector 隔離執行實際 UI 函式 mock fixture 10/10 assertions PASS，完整 JS 語法解析 PASS。以 build_frontend.py 既有 HTML 組合演算法生成兩份 HTML，未改動其他生成資產；舊 HEAD 兩份輸出逐字一致驗證 PASS；本環境不能 clone 或直接跑完整 Python build。新增 WSGI 與 MFA 回歸尚未實際執行；勿視為全產品驗收。
- No Actions；[skip ci]。Tracker 狀態不升級。下一輪本機 pull，先跑 python build_frontend.py、python local_acceptance.py、獨立新電郵 API/MFA tests、真機驗證、SMTP（測試信箱）；再處理完整資料可攜性、店舖品牌、帳戶人工復原與支援/通知、批准政策。Production NO-GO。

## 2026-12-17 · Owner 指示：獨立本機驗收、兌換重試、私隱及 Landing Page

- 本輪按 owner 指示不使用 GitHub Actions；所有新 commits 使用 `[skip ci]`，原 workflow 保留，無正式部署、真實收費或新商業政策批准。
- `7ad7501`：新增 `local_acceptance.py`，以 committed HEAD 隔離快照執行 build consistency、syntax、tracker、Python API、Node regression、Playwright，逐步 logs／summary.json；core-only 可明確縮減範圍。Python 語法及合成 repo 成功／故意失敗兩次驗收通過，確認未提交 .env 排除、指定正式 DB env 排除及非零 exit code；不是完整 Tallymint suite。
- `f7a23a6`／`c27562c`：Landing Page 首屏「免費試開一張單」、虛構資料提示、保留 demo CTA；註冊須有效 server options、未確認或郵件未就緒隱藏註冊，邀請模式清晰，保留 server policy 價格控制；新增 browser regressions。獨立 Chromium 合成 DOM＋mock fetch 7/7 情景 PASS；完整 landing/browser suite 未跑。
- `09c5bdb`／`70e53a1`：RD-06 idempotent replay 補回既有 grant_id/event_id，新增 API assertions 對照首次結果及重啟後重試。隔離 SQLite fixture 驗證歷史 result 重建 PASS；完整 commercial codes API 未跑；RD-06 不升級。
- `b4902a0`：[香港繁體中文私隱政策及條款審閱稿](docs/LEGAL_REVIEW_ZH_HK.md)。原公開頁的即時刪除／14 日備份、500 variants 與現行程式的排程刪除／30 日備份、trial 30 products 有差異；同時 README／AGENTS 價格敘述與目前 DEFAULT_POLICY 不一致。核對實際 DB policy、owner approved pricing、服務商及 legal consent 文件版本，待審批後才改公開頁；不自行改價或聲稱合規。
- `5fcdec1`：[獨立本機商業驗收計劃](docs/LOCAL_COMMERCIAL_ACCEPTANCE_PLAN.md)：交易／庫存／退款／同步、CP-02／RD-06、私隱／還原、onboarding／demo、Landing Page，逐一沿用既有 IDs。CP-02 推薦按成功核實付費週期消耗，但 A/B、退款與 first-payment 規則未批准，未修改商業規則。
- 阻礙：本環境無法直接 clone private repository；Connector 可讀寫但未能執行完整 repo 測試。獨立 Chromium fixture 的外部導航被環境政策阻止，改為 set_content + mock fetch，已通過；未視為完整真實 Landing E2E。未跑完整 frontend build、full regression、真機、PostgreSQL、SMTP、異地 restore。Landing 為獨立公開頁，無直接修改生成的商戶 app bundle；仍須在本機驗證 build consistency。
- Tracker 未變：118／22／106／233／9（P0 72／2／63／63）；無新增 VERIFIED。Production NO-GO。下一步：本機 pull main、python local_acceptance.py；先補 multi-worker 最後一件／F27 response lost／F28 stock parity、RD-06 race 及 restore；再按已批准 CP-02 規則實作，最後 onboarding／demo 及完整 landing 驗收。

## 2026-12-17 · Production exact origin allowlist update

- Commit `6ca800ee1747938cea9d93b443486f52284017f7`: production 及 local HTTPS 寫入的 Origin guard 改用 exact allowlist：`TALLY_ORIGIN` 為 primary，另預設接受 `https://tallymint.shop`、`http://localhost:5555`、`http://127.0.0.1:5555`、`http://localhost:8000`、`http://127.0.0.1:8000`。可用 comma-separated `TALLY_ALLOWED_ORIGINS` 加其他 exact origins。
- `validate_production_config` 逐個 validate extra origins；拒 wildcard、path、credentials、`:443`（HTTPS explicit default port）及非 allowlist host。其他寫入仍需 allowlisted Origin（非關閉 CSRF）。Compose 已傳遞 optional `TALLY_ALLOWED_ORIGINS`；`.env.example`、README、docs/VPS 已更新。
- 測試：`test_app` 52 tests PASS（包含新 default public/local gate assertions），`test_production_config` PASS，`test_development` 11 tests PASS。順手修正既有的 `server_time` volatile assertions（duplicate receipt test、兩處 snapshot compare 只 pop `server_time`）及 old plain-http test 的 expectation。
- 本項唔改 Tracker 的 VERIFIED counts：overall 118／22／106／233／9；P0 72/2/63/63；UIUX 42。PWA cache 無改（server-only change）。

## 2026-12-17 · G15 員工客戶私隱權限 → VERIFIED（最新）

- 本輪無 code/test 改動；review 並重跑既有 server suites：`server.test_staff` 9 tests PASS、`server.test_workspaces` 5 tests PASS、`server.test_access_guards` 11 tests PASS（合共 25）。覆蓋 writer role boundary、viewer inventory projection 唔 leak private data、private docs/images/backups 跨 shop/admin 角色、role revoke／pause／deletion 後舊 session 拒、cross-shop isolation、workspace deleted 拒、MFA/session、migration rollback。
- Tracker：**G15 → VERIFIED**（原 NOT REVIEWED）；P0 72 V／2 pending／63 partial／63 NR；overall 118／22／106／233／9；UI/UX 42。

## 2026-12-17 · N24 CSV formula-injection 防護 → VERIFIED（最新）

- Commit `0a5a163ca99a9909fb21c69be54cc785300947af`（test only）：dangerous prefix `=1+1`、`+1`、`-1`、`@SUM(A1)`、leading space／tab／newline、leading apostrophe 都加 `'`；safe comma／quote／newline round-trip 保留；source rows 不變；BOM 存在；numeric -5 不加 apostrophe。Review 確認所有 UI text/csv download 都經統一 `csv()`；兩個 JSON backup 唔係 CSV。
- `node test.cjs` 60 groups PASS；本輪只改 test.cjs，冇產品 code 改動。
- Tracker：**N24 → VERIFIED**（原 NOT REVIEWED）；P0 71 V／2 pending／63 partial／64 NR；overall 117／22／106／234／9；UI/UX 42。

## 2026-12-17 · G07 IG／WhatsApp 聯絡欄位 validation／權限／匯出／清理 → VERIFIED（最新）

- Commit `b004d775170e70385869a233d7e71ed3a1aedd76`（tests only）：test.cjs 驗 IG >80、newline、phone `abc`、bad email reject；合法 `@valid`／`+852 9123 4567` 保存；minimal customer 兩欄空；`customerCSV` 有 IG／phone；`clearCustomerProfile` 清空全部聯絡／常用／tags 並 archived；viewer `crmEnabled` false、`allowed('crmEdit')` false。server export contact row exact 有 `@amy`／phone，basic 不含 `@amy`；audit tests 保持。
- `node test.cjs` 59 groups PASS；server targeted unittest exit 0；本輪只改 tests，冇產品 code 變更。
- Tracker：**G07 → VERIFIED**（原 NOT REVIEWED）；P0 70 V／2 pending／63 partial／65 NR；overall 116／22／106／235／9；UI/UX 42。

## 2026-12-17 · G06 客戶常用交收資料切換 → VERIFIED（最新）

- Commit `6bfb76258becb9a16bf0f7d587f335df10d34dfa`：browser temporary form＋`bindCustomerPicker` — 選 G06 Alice 後 receiver／tel／where 為 A；切 G06 Bob 全部變 B（無 A 殘留）；選空客戶全部清空、name 空。finally restore d／signupOptions。原單 snapshot 既有 test.cjs CRM snapshot assertion 保留。
- 同時移除 F20 reload 後 ephemeral toast wait（多次 flaky）；仍保留 reload 後 cart strip 恢復／basket dialog／390px overflow assertions。Browser full suite exit 0（port 8971，TALLY_TEST_CUSTOMERS=1）。
- Tracker：**G06 → VERIFIED**（原 NOT REVIEWED）；P0 69 V／2 pending／63 partial／66 NR；overall 115／22／106／236／9；UI/UX 42。

## 2026-12-17 · I12 未付款狀態訊息 guard／stale 提交 → VERIFIED（最新）

- Commit `cd877d6a9369e199692099d51164e637aa80b4ae`（test only）：merchant_ui 驗 unpaid 唔出收款確認／自取通知；部分付款 300 後 pv1 只出訂金通知／尾數提醒；cancelled 只取消訂單通知；full pay 後才有收款確認。`dm` 開住時如 `d.orders` 變成 unpaid clone，舊 messageType「收款確認」confirm 會被 /已更新/ 拒，copy 0 次。
- `node test.cjs` 58 groups PASS；merchant_ui PASS；本輪冇產品 code 改動。
- Tracker：**I12 → VERIFIED**（原 NOT REVIEWED）；P0 68 V／2 pending／63 partial／67 NR；overall 114／22／106／237／9；UI/UX 42。

## 2026-12-17 · I11 訊息模板私隱欄位 allowlist → VERIFIED（最新）

- Commit `037b05af36bdfddd0cd854f6e59e2d9f5838f0c2`（test only）：merchant_ui fixture 以 12 個 state／payment／preorder cases 覆蓋全部 18 個 `orderTemplateIds`；逐 template assert `orderMessage` 冇 RECIPIENT／PHONE／ADDRESS／NOTE／TAG／PROOF／cost secret；custom `{{address}}`／`{{phone}}`／`{{note}}`／`{{cost}}`／`{{proof}}` 全部 reject，「不支援」；allowlist 不含敏感欄。
- `node test.cjs` 58 groups PASS；merchant_ui PASS；本輪冇產品 code 改動。
- Tracker：**I11 → VERIFIED**（原 NOT REVIEWED）；P0 67 V／2 pending／63 partial／68 NR；overall 113／22／106／238／9；UI/UX 42。

## 2026-12-17 · G12 客戶 CSV 匯入 UI／二次重複提示／角色 → VERIFIED（最新）

- Commit `007832b9a74576d5e4b37d815d56b2cdbafc653f`：browser 真 UI 上傳 `名稱,電話,標籤` 2 rows → auto mapping → preview 新增2／錯誤0 → required consent → 確認後 server `customers` +2，IDs 不同、phone/tags 正確。同名檔第二次 preview 顯示「疑似重複 2 位」且 consent unchecked；viewer／editor dispatch 被 owner-only 拒。`tests/browser_server.py` 加 opt-in `TALLY_TEST_CUSTOMERS=1`（default 不變）。
- Browser full suite exit 0（port 8968，TALLY_TEST_CUSTOMERS=1）；`node test.cjs` 58 groups PASS。
- Tracker：**G12 → VERIFIED**；P0 66 V／2 pending／63 partial／69 NR；overall 112／22／106／239／9；UI/UX 42。

## 2026-12-17 · G02 CRM 訂單返回 origin 持久化 → VERIFIED（最新）

- Commit `ddbf80a8e8117c005747b129c452aa62d121e7b6`：新增 `crmReturn` 記 CRM 來源 key/page；`orderView` 冇 explicit crmOrigin 時，同一個 order 的修改後 re-render（如 payment／amend 後）仍可用返回客戶紀錄 page；direct `order:` 開單及 reset 清空。PWA v65。
- VM dispatch 驗：27 單 page2 → crmHistory 返回 button data-page2 + 正確 order title；afterModify 仍保留；direct order reopen 清除；customerId 改走／customer 已刪除舊 link 被拒；viewer allowed 被拒。
- `node test.cjs` 58 groups PASS；merchant_ui PASS；browser full suite exit 0（port 8966）。
- Tracker：**G02 → VERIFIED**；P0 65 V／2 pending／64 partial／69 NR；overall 111／22／107／239／9；UI/UX 42。

## 2026-12-17 · G13 客戶 CSV 匯出（下載／最少欄位／審計）→ VERIFIED（最新）

- Commit `8ea69aea7dab853abb5bf96952785293098482ea`：server `test_customer_export_scopes_and_minimizes_contacts` 加 `admin_audit` assert：basic、contacts 各一條 `customers.export`，target=`channel-shop`、detail=`basic`／`contacts`；cross-workspace denied 不新增。browser G13：dispatch customerExport UI，default dialog 3 欄（客戶編號／名稱／狀態）下載；勾 contact 後 6 欄（加 Instagram／電話／電郵）；檔名 `customers-YYYY-MM-DD.csv`。
- `python -m unittest test_sales_channels.SalesChannelTests.test_customer_export_scopes_and_minimizes_contacts -v` exit 0；browser full suite exit 0（port 8965）。
- Tracker：**G13 → VERIFIED**；P0 64 V／2 pending／65 partial／69 NR；overall 110／22／108／239／9；UI/UX 42。

## 2026-12-17 · L03 渠道改名後 CSV snapshot 對帳／G10 evidence correction（最新）

- Commit `9e080091214560941a6de06020a51f36695da7ba`：browser L03 用 temporary synthetic shop（channel catalog 改名『改名後』、order snapshot 仍『原名』、2027-01 total1000 fee100 cost100）→ exportSalesChannels CSV：仍用原名、無 newName row，11 個 numeric 欄全部等於 salesChannelStats；finally restore d／reportRange／signupOptions。
- **Correction**：G10 之前 port8959 run 的 assertions 被 test patch 覆蓋，冇真正執行；已於 commit `18e332c` 補回 assertions，port8961／8963 full suite exit0 並有 `PASS new-order customer entry...` log；port8959 不計為 G10 browser evidence。亦把 F20 reload toast wait 移到 heading 之前減少 flaky timeout。
- `node test.cjs` 58 groups PASS；browser full suite exit 0（port 8963）。Tracker：**L03 → VERIFIED**；P0 63 V／2 pending／66 partial／69 NR；overall 109／22／109／239／9；UI/UX 42。

## 2026-12-16 · L04 多次部分退款／渠道快照 → VERIFIED（最新）

- Commit `c301ab2bf1259686b29c3db5196421b1f723faf8`：test.cjs 加 channel 多筆部分退款 fixture：2027-01 收 1000，2／3／4 月各退 −200／−300／−100。Jan row orders1 revenue1000 received1000 refunds0 + `unallocatedRefund:true`；Feb／Mar／Apr 各自 refunds 200／300／100、received0、orders0；四個月累計 refunds600；shop 已改名／archive 仍顯示 checkout 時 snapshot 原名「原名」。
- `node test.cjs` 58 groups PASS；本輪只改 test.cjs，冇產品／browser code 變更。
- Tracker：**L04 → VERIFIED**；P0 62 V／2 pending／67 partial／69 NR；overall 108／22／110／239／9；UI/UX 42。

## 2026-12-16 · G05 待付款金額更正／退款規則 → VERIFIED（最新）

- Commit `4a5da4e396af172e266420f695a3986e1fa2b1b5`：test.cjs 加 due 規則 fixture：deposit 300→due700；再收 200→500；另一店同 order id 的 money 唔影響；reverse 兩筆收款後 due 800→1000；全款付清 due0→send→partial refund 200 保持 sent due0→其後全退 refunded due0；未交付取消退 deposit → cancelled due0。
- `node test.cjs` 57 groups PASS；本輪只改 test.cjs，冇產品／browser code 變更。
- Tracker：**G05 → VERIFIED**；P0 61 V／2 pending／68 partial／69 NR；overall 107／22／111／239／9；UI/UX 42。

## 2026-12-16 · G10 新開單相似客戶提示 → VERIFIED（最新）

- Commit `5d3e79d0ae9a9c015af875b6fdd69bf5f4a73423`：`customerPicker` new-customer 模式加 `customerMatchWarning`；`bindCustomerPicker` 即時用 `similarCustomers` 顯示相似檔案數及姓名（只姓名，不輸出電話）＋ required `keepDistinct` checkbox；`checkoutCustomer` 提交前 recheck，未確認唔建立新客戶，確認後用新 stable ID、不合併。PWA **v64**。
- Unit：同名／同電話新客 blocked→keepDistinct 後獨立 ID；不相似直接可建。Browser 真實 form binding：warning 顯示相似姓名、checkbox required、唔 leak 電話；改不相似姓名 warning 清空。
- `node test.cjs` 56 groups PASS；merchant_ui PASS；G10 browser assertions 曾因 test patch 遺失（port 8959 不計）；已於 `18e332c` 補回，port 8961／8963 full suite PASS。
- Tracker：**G10 → VERIFIED**；P0 60 V／2 pending／69 partial／69 NR；overall 106／22／112／239／9；UI/UX 42。

## 2026-12-16 · L13 CSV 成本已核實標記雙向 round-trip → VERIFIED（最新）

- Commit `8cc957489e4c3ef45c532c869c1d8f044fb8f859`：`productCSV` 尾加 optional「成本已核實」欄（是／否）；`previewImport` mapping 接受舊 20/21 欄及新 22 欄，是→`costKnown:true`（只准 cost 0），否／舊 CSV 冇欄→成本 0 清 costKnown；`loadCSV` 支援新欄及舊 header；`importMapping` UI 加 optional selector／help。PWA **v63**。
- Unit：known-zero round-trip true、unknown zero 仍 unknown、舊 CSV 不猜、`是` 配非零成本 error、loadCSV 新格式；browser stockcsv header 有「成本已核實」、known-zero row 是、mapping[21] 對該欄及 preview round-trip 保持 true。
- `node test.cjs` 55 groups PASS；merchant_ui PASS；browser full suite exit 0（port 8957）。
- Tracker：**L13 → VERIFIED**；P0 59 V／2 pending／70 partial／69 NR；overall 105／22／113／239／9；UI/UX 42。

## 2026-12-16 · L08 回購客戶統計／匯出比對 → VERIFIED（最新）

- Commit `aadde8e54b1bd8423276a56e26a15c8faa6d7113`：unit fixture 同名不同 ID、same ID 多單跨月、單一客戶、缺 ID、已刪除 → Dec known3/repeat1/unknown2/recognized6；Nov known1/repeat0/unknown0。browser 進階分析同 analytics CSV 的「已識別買家／重複購買買家／未識別訂單」都等於 `advancedStats`。
- `node test.cjs` 54 groups PASS；browser full suite exit 0（port 8956）。第一次 browser run timeout 在早前 F20 的 toast wait，立即重跑完整 suite 通過（L08 assertion 第二次有跑到）。
- Tracker：**L08 → VERIFIED**；P0 58 V／2 pending／71 partial／69 NR；overall 104／22／114／239／9；UI/UX 42。

## 2026-12-16 · L16 庫存估值預訂預留／CSV 逐項 → VERIFIED（最新）

- Commit `8eb89fc002bd76eadea76742e0f04c2eb6bf6b6d`：unit preorder fixture（hold 2＋preorderAllocated1＋batchAvailable3）→ reserved6（唔重複計）、physical18、available12、unknown5、value2000n；known zero amount 0、unknown null。browser `valuationReport` 匯出 CSV header 6 欄，逐行 CSV 等於 `currentValuation` rows；包含 reserved row、unknown 空白；檔名 `valuation-YYYY-MM-DD.csv`。
- `node test.cjs` 53 groups PASS；browser full suite exit 0（port 8954）。
- Tracker：**L16 → VERIFIED**；P0 57 V／2 pending／72 partial／69 NR；overall 103／22／115／239／9；UI/UX 42。

## 2026-12-16 · L12 營運報告 A4 PDF 多頁 → VERIFIED（最新）

- Commit `c5988162c49e000dd81df5e105a222a31c5aba73`：browser 開「進階分析」→ printReport，print text 與畫面同 period label、HKD／香港時間、實收（訂單）；無收件人／電話／電郵／地址等敏感欄、無按鈕控件。A4 `page.pdf` 係多頁（page count >1）且 `.line break-inside:avoid`。
- `node test.cjs` 未改；browser full suite exit 0（port 8953）。實體打印機／裝置未另測（唔阻 A4 PDF acceptance）。
- Tracker：**L12 → VERIFIED**；P0 56 V／2 pending／73 partial／69 NR；overall 102／22／116／239／9；UI/UX 42。

## 2026-12-16 · G04 CRM 累計消費／跨期對帳 → VERIFIED（最新）

- Commit `e97b07462c25a07579c31d8ca436090cbc6cefe8`：新增 core test fixture（兩個同名但 stable customerId 不同、legacy 未連結 order、跨月部分退款、全退、未付尾數）。逐組 received／net／spent／paidCount／due 正確；groups `received` 等於 `advancedStats(shop,'2026').received`，`received-net` 等於 refunds，order count 等於 5；同名 unlinked legacy 無併入。
- `node test.cjs` 53 groups PASS（新 test group）；本輪只改 test.cjs，冇產品／browser code 變更。
- Tracker：**G04 → VERIFIED**；P0 55 V／2 pending／74 partial／69 NR；overall 101／22／117／239／9；UI/UX 42。

## 2026-12-16 · L11 年度營運總結／歷史退款 → VERIFIED（最新）

- Commit `505eb7d130cdc1e1e09b6932df40e115051b3a4b`：unit 12-month cash/revenue/expenses totals == full-year `advancedStats`，跨年 fully refunded order 於退款年有 refunds、原本收入年 revenue 0。browser 撳「進階分析」→「年度總結」，見 12 個月 label，匯出 `annual-YYYY.csv`（12 行），逐欄 sum 對 `advancedStats` full-year；檔名正確。
- `node test.cjs` 52 groups PASS；browser full suite exit 0（port 8952）。
- Tracker：**L11 → VERIFIED**；P0 54 V／2 pending／75 partial／69 NR；overall 100／22／118／239／9；UI/UX 42。

## 2026-12-16 · G03 最後購買日期 legacy 處理 → VERIFIED（最新）

- Commit `5ede23b06b49e210143581aef06ea4ee5a2fd016`（tests only）：legacy paid order 冇 effectiveMoney 收款 row → `lastPurchase` null／`purchaseDates` 空；UI `crmDetail` 顯示「最後收齊款項日（香港）未有購買」。加 HKT 2027-01-01 收款 row → lastPurchase 該日；全退（state refunded + 負數）→ null，唔會用 order.at 猜日期。
- `node test.cjs` 52 groups PASS；`merchant_ui` PASS。本輪冇產品 code 改變，所以冇重跑 browser（上一次 browser full suite exit 0 port 8951）。
- Tracker：**G03 → VERIFIED**；P0 53 V／2 pending／76 partial／69 NR；overall 99／22／119／239／9；UI/UX 42。

## 2026-12-16 · L10 本月與上月比較／HKT 新曆年 → VERIFIED（最新）

- Commit `17594ac54be641479b3192ba083722c36af2fb76`：unit `day(UTC)` 15:59:59 仍 2026-12-31、16:00→2027-01-01。browser 開本月與上月比較見到「未有可比較基數」且無 NaN／Infinity；暫把 `Date.now` 設 2026-12-31T16:30Z（HKT 2027-01）再開比較，顯示 2027-01 HK$0 對 2026-12 HK$，之後 restore Date.now。
- `node test.cjs` 52 groups PASS；browser full suite exit 0（port 8951）。
- Tracker：**L10 → VERIFIED**；P0 52 V／2 pending／77 partial／69 NR；overall 98／22／120／239／9；UI/UX 42。

## 2026-12-16 · L09 自訂日期範圍／跨年匯出 → VERIFIED（最新）

- Commit `8372e13735c0aaaab7bf16e7ec8a2a3133c4e2b3`：core 加 cross-year boundary 及日期格式 unit；browser 設 2020-12-31..2021-01-01 空 range，主報表 label／empty、channel dialog 空且無 export button；analytics export 檔名 `analytics-2020-12-31_2021-01-01.csv`，CSV 有同一 range label 及實收 0。再設 2020-01-01..today 跨年有資料 range，channel export 檔名及 CSV 均有同一 range。
- `node test.cjs` 52 groups PASS；browser full suite exit 0（port 8950）。
- Tracker：**L09 → VERIFIED**；P0 51 V／2 pending／78 partial／69 NR；overall 97／22／121／239／9；UI/UX 42。

## 2026-12-16 · F24 訂單收據／A4 print acceptance → VERIFIED（最新）

- Commit `cbafc3b724ea53b65118c05a8d8e446effd4c18b`（test only）：paid order 產生「收款收據」＋已收；non-receipt order 唔係收據並有「此文件不代表已收齊款項」。Capture `.print-report`：HKD／HK$ 存在，但無內部備註／地址／時間線／客戶自助／按鈕／input；print media `display:block`、`.line break-inside:avoid`；Playwright `page.pdf({format:'A4'})` 成功；390px print 無 horizontal overflow。
- browser full suite exit 0（port 8949）；PWA 仍 v62。
- Tracker：**F24 → VERIFIED**；P0 50 V／2 pending／79 partial／69 NR；overall 96／22／122／239／9；UI/UX 42。

## 2026-12-16 · F17 內部備註私隱核查 → VERIFIED（最新）

- Commit `b9f3a862d069299c73a2f2218634af1aaa7fd1a3`（tests only）：browser privacy probe 確認 `<b>內部備註</b>` 唔出現於 publicOrders、所有可用 default replies、customers export（contact false／true）。VM 驗 default reply 冇 memo；`allowed('backup')` owner true／editor/viewer false；`transition(...,'erase')` 之後 `internalHistory` 完全移除。
- node test.cjs 52 groups PASS；merchant_ui PASS；browser full suite exit 0（port 8947）；PWA 仍 v62。
- Tracker：**F17 → VERIFIED**；P0 49 V／2 pending／80 partial／69 NR；overall 95／22／123／239／9；UI/UX 42。

## 2026-12-16 · F20 複製舊單草稿 reload／手機覆核 → VERIFIED（最新）

- Commit `4ad5a2644cff23bf3c3a5c323468dbd20ddf8265`：新增 sessionStorage checkout draft checkpoint（只存 cart item id→qty＋draftId，不存 customer／地址）；pagehide／操作時 stash，reload 經 `restoreCheckoutDraft()` 驗 current free、drop 下架或可售不足 item、回 tab0 並 toast 重新核對；登出／成功開單／clear 清 storage。PWA v62。
- Unit：storage payload 無 PII、restore qty=2＋draftId＋tab0、stock 1<qty2 drop＋清 key。Browser：tab1 複製舊單（現價 HK$125）→reload→恢復 toast→390px cart strip→basket dialog 無 overflow。
- Tracker：**F20 → VERIFIED**；P0 48 V／2 pending／81 partial／69 NR；overall 94／22／124／239／9；UI/UX 42。

## 2026-12-16 · F19 訂單時間線 reason／actor → VERIFIED（最新）

- Commit `6174dc7c521ecdbab1a6ed20e49ec2dd143fb8bb`：`orderEvents()` 的更改交收資料事件補上 `reason`（例如「客人要求更改」）＋ actor，唔再只顯示 actor；PWA v61。
- VM test 加 assert：真實 payment 顯示「收款 HK$50 · Owner A」、交付 move 顯示「交付 · A · -1 · Owner A」、HKT 時間、legacy order 只有「開單 · 未記錄」且冇 undefined／虛構 modifier；原有 address/hold/item actor test 保持 PASS。
- node test.cjs 52 groups PASS；merchant_ui PASS；browser full suite exit 0（port 8944）。Tracker：**F19 → VERIFIED**；P0 47 V／2 pending／82 partial／69 NR；overall 93／22／125／239／9；UI/UX 42。

## 2026-12-16 · E20 補貨建議 edge／不足歷史 UI → VERIFIED（最新）

- Commit `2b12c8337977cce12eb5412eb3e071ce77aaa565`（tests only）：test.cjs 新增短歷史（forecast null、confidence insufficient、suggested 4、cost null）、partial refund 仍 sold 1、full refund sold 0、return 後 sold 0；browser 開「智能補貨與銷售預測」見 E05-02「預測樣本不足／建議補貨／成本未確認」，forecast CSV 含 E05-02、樣本不足。
- node test.cjs 52 groups PASS；browser full suite exit 0（port 8943）；PWA 仍 v60。
- Tracker：**E20 → VERIFIED**；P0 46 V／2 pending／83 partial／69 NR；overall 92／22／126／239／9；UI/UX 42。

## 2026-12-16 · E19 供應商聯絡／CSV 權限 → VERIFIED（最新）

- Commit `78cb167360527f450f817f45bdd1bc1235354959`（tests only）：owner UI 建供應商「E19 供應商」＋聯絡 `e19@example.test` → 指派 E05-01 → groupManager 見到聯絡 → 下載 `suppliers-YYYY-MM-DD.csv` 含名稱／聯絡／E05-01；指派後 SKU 不變。`allowed('suppliersCsv')` owner true、editor/viewer false。
- Browser full suite exit 0 port 8942；merchant_ui PASS；原有 server test_specs 跨店／封存 validation 不變；PWA 仍 v60。
- Tracker：**E19 → VERIFIED**；P0 45 V／2 pending／84 partial／69 NR；overall 91／22／127／239／9；UI/UX 42。

## 2026-12-16 · E01 分類／標籤多選 browser acceptance → VERIFIED（最新）

- Commit `4f1383ae98c5b4674232ac63310958995569a821`（test only）：after reload UI 建分類「E01 分類」＋標籤「E01 標籤」→ 兩款 E05 item：A 有 category+tag、B 只有 category → 先選 category count 2 款 → 加 tag count 1 款（AND 交集）→ 兩個 filter aria-pressed=true → 390px 無 overflow。
- 現有 server `test_specs` 跨店參照／封存 validation 不變；無產品 code 改動；PWA 仍 v60。
- Tracker：**E01 → VERIFIED**；P0 44 V／2 pending／85 partial／69 NR；overall 90／22／128／239／9；UI/UX 42。

## 2026-12-16 · E06 批量改價／成本 browser acceptance → VERIFIED（最新）

- Commit `a606baf3c9d802c7b049062a30f3b2e153c9c79c`（test only）：以 source SKU 篩選單款 → 批量改價「固定差額 -10」＋成本 45 → 預覽「售價 HK$120 → HK$110」「成本 未確認 → HK$45」→ 390px dialog 無 overflow → 確認後 price 11000／cost 4500；舊 discount order lines／total 完全不變。
- 再做 concurrent 外部改價 12500 後 stale preview →「其他裝置更新／貨品已更新」拒絕，database 維持 remote 12500，零覆寫。PWA 仍 v60。
- Tracker：**E06 → VERIFIED**；P0 43 V／2 pending／86 partial／69 NR；overall 89／22／129／239／9；UI/UX 42。

## 2026-12-16 · E05 批量規格 browser acceptance → VERIFIED（最新）

- Commit `0c13bcb5276fb6c0426075fcaea521b55b11c9a4`（tests only）：browser flow 4 組合 preview → 改 price0／cost0 → 390px no overflow → close cancel zero-write → 外部 `/api/shop` PUT 改 source 後 stale submit 顯示「其他裝置更新」且零寫入 → reload 最新資料 → duplicate SKU atomic abort → 改正後成功 4 款、price0 18000／cost 5000。
- test.cjs 加 5×5×2 = 50 組合 SKU 唯一 assertion；node test.cjs 51 groups PASS；browser full exit 0（port 8937）。注意 success 後 shop 款式接近 plan 上限，所以 stale 測試已安排喺成功批次之前，避免 quota error 蓋過 stale path。
- Tracker：**E05 → VERIFIED**；P0 42 V／2 pending／87 partial／69 NR；overall 88／22／130／239／9；UI/UX 42。

## 2026-12-16 · E04 複製貨品 browser acceptance → VERIFIED（最新）

- Commit `718a68225658d5ddaa9fdf7f1086f4ee97501b81`（test only）：browser flow 由「折扣驗收貨品」→「複製貨品」→ 確認 SKU／stock／barcode 空白、名稱／價錢保留 → 填 required spec row「版本／複本」→ 填回原 SKU＋stock 2 提交 →「重複」錯誤 → 390px dialog 無 overflow → 改新 SKU／名稱提交成功；new id 不被舊訂單引用。PWA 仍 v60。
- 注意 copy variant 初始會自動加 required spec row；如果唔填，HTML constraint 會阻止 submit。E04 test 已照 UI prompt 填。
- Tracker：**E04 → VERIFIED**；P0 41 V／2 pending／88 partial／69 NR；overall 87／22／131／239／9；UI/UX 42。

## 2026-12-16 · CP-04 admin 建立前優惠碼預覽 → VERIFIED（最新）

- Commit `38ebac57353b8c9eb977b66bdcdeb3f5de602d53`：新增 server-side 只讀 `POST /api/admin/coupons/preview`（重用 `_coupon_values`、duplicate code 檢查、Pro／Max 原價／減免／應付、零元及固定價高於 plan price 警告）；admin coupon form 加「預覽（唔建立）」＋結果 panel，與建立共用 payload。PWA v60。
- Tests：`test_commercial_codes.py` 新增 preview test（no write、同 quote arithmetic 一致、duplicate 400、zero due warning、unauth）；commercial 11 tests OK；p2 admin preview PREVIEW15 Pro 29→24.65、Max 59→50.15、count 不變、清單冇新 code；p2 full exit 0（port 8921）。
- Tracker：**CP-04 → VERIFIED**；P0 40 V／2 pending／89 partial／69 NR；overall 86／22／132／239／9；UI/UX 42。

## 2026-12-16 · RD-04 admin 兌換碼 copy／搜尋／CSV → VERIFIED（最新）

- Commit `171751ec8baa6e3ae13c1c48a49f704c95674a77`：admin 兌換碼列表加搜尋（hint／方案／服務／狀態／指定店舖）、count、CSV（metadata only，無明碼）、一次性明碼「複製兌換碼」button（建立後先 enable）、logout 清 search／count／disable copy。PWA v59。
- p2 browser：clipboard stub copy 相等、search 1/N、CSV filename + content（含 browser-test-service、未含 redeemCode）；原有 RD-02 merchant preview／confirm／record 及 P2 full flow 全 PASS。
- Tracker：**RD-04 → VERIFIED**；P0 39 V／3 pending／89 partial／69 NR；overall 85／23／132／239／9；UI/UX 42。

## 2026-12-16 · RD-02 merchant 兌換 E2E → VERIFIED（最新）

- Commit `e074b33d36d1ab15a7ebd0731bedfd7180f9f60b`（tests only）：p2 browser 新增 admin UI 建一次性 service redemption code → merchant 設定「輸入兌換碼」→不折扣 copy→確認頁顯示「服務 browser-test-service × 3」且冇 HK$／應付／付款要求→「返回訂閱」→再輸入→確認兌換→「我的兌換及權益」見服務兌換及已用 0/3；之後原 P2 flow 繼續完成。
- 原有 merchant_ui plan_days preview test 再加 assert「目前 pro 至」「兌換後至」及冇 HK$。
- 修 test strict-mode：上一輪 CRM 空狀態 CTA 令 `[data-do=crmEdit]` 有兩個，p2 改 `.first()` 後 full p2 exit 0（port 8919）。沒有 product code change。
- Tracker：**RD-02 → VERIFIED**；P0 38 V／4 pending／89 partial／69 NR；overall 84／24／132／239／9；UI/UX 42。

## 2026-12-16 · UX-VIS-05 Icon stroke 統一（最新）

- Commit `19a0283408070f85ac7493997edc09d0e18fd59c`：可用 outline icons 統一 1.8（ui.js 本來 1.8；admin `.ico` 1.7→1.8；landing 五個 1.9→1.8），保留 aria-hidden；品牌 mark／插畫 artwork stroke 不變。PWA v58。
- Tests：merchant_ui static assertion（ui/admin/landing）PASS；node test.cjs 51 groups；merchant_ui／specs／landing PASS；browser full suite exit 0。
- Tracker：**UX-VIS-05 → VERIFIED**；UI/UX 42 V／0 pending／5 partial／45 NR；overall 83／25／132／239／9；P0 37／5／89／69。

## 2026-12-16 · UX-NAV-07 狀態用語統一（最新）

- Commit `cda6d7a30d15322b8ea16f305ab0cd001bd5082a`：paid 狀態統一用「已付款待交收」：`states.paid`、`orderStatus`（自取／寄件同一 label）、overview 分組加（寄件）／（自取／面交）qualifier、shipping stats／filters、stockChart 說明、CRM counts、封存提示及 landing demo；無待寄件／待交付／待自取。保留 CSV alias；PWA v57。
- Tests：merchant_ui VM test（orderStatus 兩個 ship 都係已付款待交收＋static scan）PASS；node test.cjs 51 groups；merchant_ui／specs／landing PASS；browser full suite exit 0。
- Tracker：**UX-NAV-07 → VERIFIED**；UI/UX 41 V／0 pending／5 partial／46 NR；overall 82／25／132／240／9；P0 37／5／89／69。

## 2026-12-16 · UX-VIS-04／06 視覺 review → VERIFIED（最新）

- 以 current 1366 browser screenshot（audit-1366-tab-5.png）＋ CSS 規則 review：`page.html` final `.panel,.tile,.stats .stat,.stock-row{box-shadow:none}`，大 shadow 只用 auth dialog 等；overview 先顯示每日工作台（密集 work-item list、min 46px、每行狀態金額）＋最近訂單 list，再 analytics/charts；browser 有 workbench top < analytics top assertion。
- 無 code change；用 current main baseline `7fb0a60` 作 evidence。Tracker：**UX-VIS-04、UX-VIS-06 → VERIFIED**；UI/UX 40／0／6／46；overall 81／25／133／240／9；P0 37／5／89／69。

## 2026-12-16 · PAGE-UX-11 商品大圖＋圖片 fallback（最新）

- Commit `3c4754dac8fdc562f87fd212dc3f7f0ba3561f00`：商品 detail hero／extraImages 變成可點擊 `photo:` button（data-index），開「商品大圖」modal 可返回詳情；viewer 亦 allowed；全部 `<img>` 加 data-fallback，error listener 隱藏爛圖並加 container `.img-broken` placeholder。PWA v56。
- Tests：browser detail→zoom→返回、404 img probe 確認 `.img-broken`＋img hidden；merchant_ui viewer/owner allowed photo；node test.cjs 51 groups；merchant_ui／specs PASS；browser full exit 0。
- Tracker：**PAGE-UX-11 → VERIFIED**；UI/UX 38 V／0 pending／6 partial／48 NR；overall 79／25／133／242／9；P0 37／5／89／69。

## 2026-12-16 · UX-FEED-08 role-aware empty-state CTAs（最新）

- Commit `b3ad5a236aa05169048970608bc3368e12a407e4`：`stockEmptyActions()` 加 stock list／grid 空狀態 CTA（filter 無結果→清除；無貨品→新增＋匯入，quick-sale→前往庫存；viewer 只有查看冇寫入）；shipping 空→選擇貨品開單、搜尋無結果→清除搜尋、其他 filter→查看待處理；CRM 無結果→清除搜尋、無客戶→新增客戶＋owner 匯入 CSV。PWA v55。
- Tests：merchant_ui 新 empty-state VM test（owner／viewer role gate）PASS；node test.cjs 51 groups；browser full suite exit 0（port 8910；8907 被 Windows reserved 拒絕 bind，屬環境）。
- Tracker：**UX-FEED-08 → VERIFIED**；UI/UX 37 V／0 pending／6 partial／49 NR；overall 78／25／133／243／9；P0 37／5／89／69。

## 2026-12-16 · PAGE-UX-21 手機圖表可讀性（最新）

- Commit `55ff452b3b4dda4d2885ffb00355056a4d59b841`：390px 以下 chart ticks／dates 由 10px 改 12px；tests/browser.cjs 390px report 頁加 computed font-size >=12 及標籤唔超出 viewport assertion。
- Existing `test.cjs` 已有 reportDateRange 首尾日、deposit 分月 recognition、跨月 receipt reversal 測試；月份 quick buttons（本月／上月）已於 commit 2ace0c1。
- Tracker：**PAGE-UX-21 → VERIFIED**；UI/UX 36 V／0 pending／6 partial／50 NR；P0 37／5／89／69；overall 77／25／133／244／9。PWA v54。

## 2026-12-16 · UX-FEED-05/06 offline state + last sync time（最新）

- Commit `d3bbce57673da90ed1ca241427ab2188a003029a`：server login／register／GET shop／PUT shop 回傳 `server_time`（ms）；UI `syncStatusText()`／`noteSynced()`，header `#syncState` 顯示「最後同步 YYYY-MM-DD HH:mm HKT」；offline 時 header 轉「離線 · 未同步」、main 顯示 `#offlineBanner` 說明目前不接受交易修改；online toast 提醒核對未確認提交。
- `update()` 離線時拒絕修改；30 秒 sync poll 離線時 pause；online/offline listeners 更新 session.offline＋render。PWA v53。
- Tests：merchant_ui sync status VM test PASS；tests/browser.cjs 加 setOffline(true)→banner／離線 header→online→最後同步 assertion，full exit 0；p2_browser full exit 0；server unittest test_email_delivery/test_specs 18 tests OK；node test.cjs 51 groups PASS。
- Tracker：**UX-FEED-05 及 UX-FEED-06 → VERIFIED**；UI/UX 35 V／0 pending／7 partial／50 NR；P0 37／5／89／69；overall 76／25／134／244／9。

## 2026-12-16 · UX-TBL-07 live bulk selection counts（最新）

- Commit `b29c46249dd4253e32d6437937b2a6a2bceb284b`：bulkDispatch／bulkListing／batchTags 加 live「已選 N／總數」、全選只限本表或本頁（copy 說明 filter／頁面改動後重新核對）；`change` listener 更新 count + select-all state；batchTags 加全選 checkbox。PWA v52。
- 舊 `tests/p2_browser.cjs` refund step 已跟 earlier change 先開「更多操作及歷史紀錄」；browser.cjs batch-tag step 改為選 `pick*` 而唔係 #tagAll。
- Tests：node test.cjs 51 groups PASS、merchant_ui／specs／landing PASS；tests/browser.cjs full exit 0；tests/p2_browser.cjs full exit 0。
- Tracker：**UX-TBL-07 → VERIFIED**；UI/UX 33 V／0 pending／7 partial／52 NR；P0 37／5／89／69；overall 74／25／134／246／9。

## 2026-12-16 · Account email change + order actors + remove teamMember UI（最新）

- Commit `d7163087cd607063a029a7e9504ce567283d44ce`：
  - **更改登入電郵**：設定 → 帳戶安全 → 「更改登入電郵」。要目前密碼 + 新電郵；`POST /api/auth/email/change/request` 寄 24 小時確認 link 去新地址；`/api/auth/verify/confirm` 識別 `email_change:` token，confirm 前舊 email 不變，成功後 update 新 email（email_changed toast）。Server restart 咗 8000 令 endpoint 生效（早前 not found 係舊 process 未載入）。
  - **PAGE-UX-17**：core.js 加 optional actor 到 holdExtensions／itemChanges／addressChanges；UI 傳 session actor；orderEvents 顯示（舊 record fallback「未記錄」）；managed_validation 接受 optional actor（拒 unknown field）。**PAGE-UX-17 → VERIFIED**。
  - **移除 unused `其他店舖帳號`／`授權其他店主` UI**：刪 workspaces modal section、teamMember dialog／dispatch／ownerOnly 字；保留 staff + switchShop／backend API。Browser test 改為直接 API grant 後再驗證切換。
- Tests：server unittest test_specs／test_email_delivery／test_order_address／test_order_amendment 25 tests OK；node test.cjs 51 groups；merchant_ui／specs／landing PASS；browser full suite exit 0（PWA v51 rebuild）。
- 最新 counts：**73 VERIFIED／25 pending／134 partial／247 NOT REVIEWED／9 deferred**；P0 37／5／89／69；UI/UX 32／0／7／53。
- Cleanup：已刪 9 個 empty temp dirs、__pycache__、.ruff_cache，之後經 owner「清」刪 browser-artifacts 826MB、.tallymint-local/release-browsers 1103.71MB、uv-cache 73.28MB（約 2.0GB）。Live `.tallymint-local/tallymint.sqlite3`、.venv、node_modules、source 保留；`.local-pilot` 舊 pilot DB/token 未刪。
- **Goal 狀態**：owner 要求 reset round counter；runtime 唔支援，嘗試 pause→create→edit 後 `roundsStarted` 仍 24，我已將 maxGoalRounds 改 60；goal 現時 paused，model 被拒 resume，需使用者喺 goal UI 按 Resume／resume goal，之後可繼續自動 rounds。

## 2026-12-16 · UI/UX 第二輪重審：11 項升 VERIFIED（最新）

- Read-only subagent `uiux-round2-auditor` 重審 main `b677187` 之後嘅 remaining UI/UX；code 之後只有 dev-origin 及 email-verification UI 改動（`d8bb22b`），fast suites 重跑 PASS，browser full suite exit 0。
- 新 VERIFIED（11）：UX-NAV-01、UX-NAV-05、UX-NAV-06、UX-BTN-07、UX-BTN-08、UX-FORM-03、UX-FORM-06、UX-TBL-03、UX-MOB-06、PAGE-UX-12、PAGE-UX-22（partial→verified）。逐項 evidence 已寫入 tracker rows。
- UIUX 現時 **31 VERIFIED／0 pending／8 partial／53 NOT REVIEWED**；P0 37／5／89／69；overall **72 VERIFIED／25 pending／135 partial／247 NOT REVIEWED／9 deferred**。
- Still partial: PAGE-UX-17（timeline actors）、PAGE-UX-21（mobile chart assertion）、PAGE-UX-25/26/01、UX-NAV-07、UX-VIS-10、UX-FEED-02。下一小 code wins：PAGE-UX-17 actor fields／render、UX-FEED-05+06 online+last sync、UX-TBL-07 live selected count。

## 2026-12-16 · 設定頁電郵驗證入口 + 移除 Stripe 字眼（最新）

- Commit `d8bb22b077b7a4c9e0215dfdb4c29cb12dc12586`：未驗證 owner 的店舖設定新增「帳戶電郵」section（未驗證 badge）；有「重新寄出驗證電郵」及「貼上驗證連結／代碼」。`verificationToken()` 接受 raw token、`?verify=`、`#verify=`；`verifyTokenDialog()` POST `/api/auth/verify/confirm`，成功 refresh `/api/entitlement`、apply、render、toast。`showEmailVerification()` modal 亦加 paste button。未驗證時隱藏 `/api/onboarding` 的「查看開店指引」按鈕避免 403。PWA v50。
- 刪除帳戶確認文案由「會取消仍有效的 Stripe 訂閱」改為「會停止仍有效的訂閱（如有）」（現時冇用 Stripe）。
- Tests: merchant_ui 新 VM test（settings 未驗證入口、popup/dialog、token parser、無 Stripe 字眼）；browser e2e 退款步驟改為先開「更多操作及歷史紀錄」再 click，full suite exit 0；node test.cjs 51 groups PASS；merchant_ui/specs PASS。
- Counts unchanged: UI/UX 20／0／9／63；P0 37／5／89／69；overall 61／25／136／257／9。

## 2026-12-16 · Dev-only plain-HTTP origin bypass（owner requested）

- 原因：port 8000 dev server 以 `--lan-ip 192.168.1.30 --plain-http` 啟動，ORIGIN 係 `http://192.168.1.30:8000`；用 `http://127.0.0.1:8000`／`http://localhost:8000` 開 app 時，POST 被 exact-origin guard 403「來源驗證失敗」。
- 修正（`server/app.py:728`，commit `5707b8a`）：只在 `INSECURE_HTTP`（由 `--plain-http` 設定，production `validate_production_config` 明確拒絕）時跳過 Origin 檢查；production 仍要 exact `TALLY_ORIGIN`。**冇加 CORS wildcard header**；錯誤係 origin guard，不是 CORS。
- Restart：舊 duplicate listener 已 kill，現時 `main.py --host 0.0.0.0 --lan-ip 192.168.1.30 --plain-http` → 0.0.0.0:8000（parent 27980 → child 27680）。Probe `POST /api/__origin_probe`：127.0.0.1、localhost、192.168.1.30、https://tallymint.shop 全部 401（過 guard），之前係 403。
- Tests：`server/test_app.py::test_plain_http_dev_allows_local_alias_origins_only_when_enabled` + existing production origin guard test PASS。Dev only；如要恢復，dev server 用返 HTTPS/移除 `--plain-http` 或 revert `server/app.py` 該 condition。

## 2026-12-16 · PAGE-UX-16 完成：排序／整列開啟／pagination／scroll memory（最新）

- Commit `bafeaeddc0ab46a5aecb0116cf44efa851f32c61`：每 tab 記住 scroll（`pageScroll`），tab dispatch 儲存並還原；reset 會清空；保留 tab 切換 render 後焦點。VM scroll test 確認 5→8→5 返回 111，calls [0,111]，memory {5:111,8:222}。PWA v49。
- 同輪補 pagination VM test：26 張 orders → page1 25 rows、page2 1 row、pager「第 1 / 2 頁」。連同 4 sort modes、whole-row link/click/Enter，PAGE-UX-16 **PARTIAL → VERIFIED**（owner CI waiver，full state×viewport browser matrix optional）。
- 最新：UI/UX 20 VERIFIED／0 pending／9 partial／63 NOT REVIEWED；P0 37／5／89／69；overall 61／25／136／257／9。

## 2026-12-16 · PAGE-UX-17 危險操作移入訂單次要區（最新，仍 PARTIAL）

- Commit `56900201641d60349737888410a66e4d7dc909d2`：取消留貨、取消訂單（含退款並取消）、全額退款 warn buttons 由 orderView 主操作列移入「更多操作及歷史紀錄」details；主要編號、pagination／時間線等保留。PWA v48。
- Tests: `tests/merchant_ui.cjs` 新 VM test 用 hold 單及 paid 單確認主區冇 `data-do="cancel:*"`／`refund:*`，details 內仍有，timeline 存在；node test.cjs 51 groups PASS；merchant_ui／specs PASS。
- PAGE-UX-17 remains PARTIAL：itemChanges／holdExtensions／addressChanges timeline 未有 actor、所有狀態逐頁視覺／鍵盤 acceptance 未完成。Counts unchanged UI/UX 19／0／10／63；P0 37／5／89／69；overall 60／25／137／257／9。

## 2026-12-16 · PAGE-UX-21 本月／上月 quick controls + current browser PASS（最新）

- Commit `2ace0c157ef5fb4725505b210da513a90882c438`：報表新增「本月」「上月」quick buttons；`shiftMonth(ym,delta)` 處理跨年；切換會 reset `reportRange`；原有月份 input／自訂日期保留。PWA v47。
- 同輪重跑現行 `tests/browser.cjs`：**exit 0**（9 merchant pages × 360/390/430/320、1366/1024/820/768；report 390 screenshot；core flows/discount/MFA/admin/mobile）。VM month boundary test PASS（2026-01→2025-12、2025-12→2026-01、2024-03→2024-02）。
- Tracker: PAGE-UX-21 NOT REVIEWED → **PARTIALLY IMPLEMENTED**（quick buttons 已做；mobile chart readability 未有獨立 assertion）。Counts: UI/UX 19 V／0 pending／10 partial／63 NR；P0 37／5／89／69；overall 60／25／137／257／9。

## 2026-12-16 · PAGE-UX-16 訂單排序及整列可點（最新，仍 PARTIAL）

- Commit `707629cb5f52139e8ec4e4796048d2d49c1867ee`：訂單清單加排序 select（最近開單優先／最早／金額高至低／金額低至高）；order row 加 `data-order-open`、`role=link`、`tabindex=0`，delegated click + Enter 開單，會忽略內層 button／input／select／label；清單 orderCount 顯示當前排序 label。PWA v46。
- Tests: `tests/merchant_ui.cjs` 新 VM order sort test（4 modes、sort control、row link semantics、click handler 存在）；node test.cjs 51 groups PASS；merchant_ui／specs PASS。
- PAGE-UX-16 仍 **PARTIALLY IMPLEMENTED**：未做 tab 切換 scroll 保留、pagination browser、跨 viewport／角色／鍵盤全狀態 acceptance。Counts unchanged: UI/UX 19／0／9／64；P0 37／5／89／69；overall 60／25／136／258／9。

## 2026-12-16 · PAGE-UX-13 掃描入口及常用／最近貨品（最新）

- Commit `499e849aba24970f81ecb387395050d7ad7c1957`：catalogue toolbar 新增「掃描條碼」入口（之前 `scan()`／`camera()` UI 無任何按鈕，屬 dead code）；新增 `shortcutItems()` 常用／最近貨品 chips（由已存訂單計常用次數、最近使用；只列 active 貨品；按 detail 後選規格）。PWA v45。
- Tests: `tests/merchant_ui.cjs` 新 VM test 確認 `data-do="scan"`、常用／最近 chips、detail action；`node test.cjs` 51 groups PASS；merchant_ui／specs PASS。
- Tracker: PAGE-UX-13 PARTIAL → **VERIFIED**（owner CI waiver；真實裝置相機權限屬 E16 separate）。UI/UX 19 VERIFIED／0 pending／9 partial／64 NOT REVIEWED；P0 37／5／89／69；overall 60／25／136／258／9。

## 2026-12-16 · current p2_browser PASS；PAGE-UX-18 CRM VERIFIED（最新）

- 重跑 `tests/p2_browser.cjs`（port 8898，current code）：**exit 0，2 個 PASS**。包括 partner campaign verified trial；CRM create/edit/search/archive/restore、customer picker existing/new clearing、legacy unlinked order→customer keepDistinct、customer CSV、批量交收、訂單修改／訂金／退款／模板／channel／analytics。
- 用 current evidence 將 **PAGE-UX-18 → VERIFIED**（owner CI waiver）：CRM 新客／舊客／散客、選客 autocomplete、客戶歷史訂單直接開原單、同名以 ID 分、舊單不強制連結、跨店限制。
- Latest: UI/UX 18 VERIFIED／0 pending／10 partial／64 NOT REVIEWED；P0 37／5／89／69；overall 59／25／137／258／9。

## 2026-12-16 · UX-TBL-01／02 搜尋清除及空狀態（最新）

- Commit `cb5969a12bf43fbf8c8690546863826392b03f2b`：客戶（CRM／非 CRM）及寄件交收搜尋新增「清除搜尋」button；render tab 6／7 將 handler 設為清空 query／input、重算 rows、focus 搜尋框。空狀態分開 no-data 同 search/filter no-match：CRM 無資料提示按新增客戶，非 CRM 提示建立客戶資料，shipping 無資料／filter 無結果提示切換或清除。
- Tests: `tests/merchant_ui.cjs` 新 search UI test 確認 customers()/shipping() 有 buttons、四種空狀態文案；node test.cjs 51 groups PASS；merchant_ui／specs PASS。PWA v44。
- Tracker: UX-TBL-01、UX-TBL-02 NOT REVIEWED → **VERIFIED**（owner CI waiver；clear-handler wiring code-reviewed）。UI/UX 17 VERIFIED／0 pending／10 partial／65 NOT REVIEWED；P0 37／5／89／69；overall 58／25／137／259／9。

## 2026-12-16 · PAGE-UX-15 成功頁「可售更新」（最新）

- Commit `546a9ab09829aaadc6b6912431885a67e047d6fe`：`orderQuickActions(o,created)` 在 `created=true` 時加「可售更新」panel，逐行顯示貨品×數量及最新 `free(d,item)` 可售數；只喺 server receipt 確認後 orderView 成功畫面出現。PWA v43。
- Tests: `tests/merchant_ui.cjs` 新 VM test 用 hold 單 qty2 from stock5 確認「可售更新」「可售 3」，created=false 唔顯示；node test.cjs 51 groups PASS；merchant_ui／specs PASS。
- Tracker: PAGE-UX-15 PARTIAL → **VERIFIED**（owner CI waiver）；UI/UX 15 VERIFIED／0 pending／10 partial／67 NOT REVIEWED；P0 37／5／89／69；overall 56／25／137／261／9。

## 2026-12-16 · PAGE-UX-23 優惠碼 quote UI 修正（最新）

- Commit `3d54feb1bf5393759f3d36275db6690b652b0fe1`：修好 quote closure 真正 bug（`attempt===quoteVersion`，之前誤寫未定義 `version`，令有效 quote 永遠被當 stale）；成功訊息加 `remaining_total`／`remaining_shop`；加獨立「移除優惠碼」button；無效碼保留目前方案應付摘要。PWA v42。
- Tests: `tests/merchant_ui.cjs` 新 coupon quote VM test（有效 quote 文字、remove、invalid code keeps summary）；node test.cjs 51 groups PASS；merchant_ui／specs PASS。
- Tracker：PAGE-UX-23 PARTIAL → **VERIFIED**（owner CI waiver）；UI/UX 14 VERIFIED／0 pending／11 partial／67 NOT REVIEWED；P0 37／5／89／69；overall 55／25／138／261／9。

## 2026-12-16 · PAGE-UX-24 兌換紀錄入口修正（最新）

- Commit `fe6f2b9a6955e82ce08e094fd003df7731e4e890`：之前 `commercialAccount` handler 存在但冇任何按鈕可去（dead code）。已加 settings 訂閱 row 及 billing modal 的「我的兌換及權益」button；redeem／授權碼成功後自動 dispatch 該 records view；redeem modal 加「兌換碼不是折扣碼／優惠碼，唔會改訂閱應付價」copy。PWA cache v41。
- Tests: `tests/merchant_ui.cjs` 新 VM test 驗證 billing 有 entry、redeem copy、確認兌換後 last modal 為「我的兌換及權益」且有服務兌換及生效日；`node test.cjs` 51 groups PASS；merchant_ui／specs PASS。
- Tracker: PAGE-UX-24 PARTIAL → **VERIFIED**（owner CI waiver）；UI/UX 13 VERIFIED／0 pending／12 partial／67 NOT REVIEWED；P0 37／5／89／69；overall 54／25／139／261／9。

## 2026-12-16 · UI/UX evidence audit：12 個 UI/UX IDs 升 VERIFIED（最新）

- `uiux-evidence-auditor` final read-only audit: browser full suite PASS recorded at 5bb9460；source unchanged for cited lines；fast suites re-passed at 778f0c3。
- Promoted under owner CI waiver: **UX-NAV-02、UX-NAV-03、UX-MOB-07、UX-TBL-09、UX-FEED-07、PAGE-UX-09、PAGE-UX-10、UX-VIS-08**（high-confidence）＋ **UX-BTN-04、UX-BTN-05、PAGE-UX-14、PAGE-UX-19**（code-review-backed；caveat 已寫入各 row：例如 rapid double-click 未有專用 test、部分 partial-payment/customer-switch 只在較舊 p2_browser PASS）。
- Latest: **UI/UX 12 VERIFIED／0 pending／13 partial／67 NOT REVIEWED**；P0 37／5／89／69；overall **53 VERIFIED／25 pending／140 partial／261 NOT REVIEWED／9 deferred**。
- Next recommended tiny UI fix from audit: redemption-history UI is unreachable (`commercialAccount` handler exists but no dispatcher button); add button to settings/billing, open records after redeem, add「兌換碼不是折扣碼」copy, add test (PAGE-UX-24). Other gaps: PAGE-UX-13 scan UI dead code, latest/clear/sort, admin audit pagination, privacy/terms still lang en-HK.

## 2026-12-16 · R04-39 庫存調整原因分類（最新）

- Commit `b16eed2a7b1385f63c7fffc54d64c8e729743ed5`：manual item edit 新增「庫存調整類別」select（盤點／補貨／損壞／遺失／退貨／其他）＋原因說明；`stockAdjustmentReason(reason,category)` 以 `類別：說明` 儲存，legacy `盤點調整`／`盤點調整：…` 保留；`upsert` 傳 category 到 movement。`server/managed_validation.valid_stock_adjustment_reason` 同步接受所有 categories。
- Tests: `test.cjs` 51 groups PASS（stock reason categories）；Python `test_specs` 11 tests OK（StockReasonTests）；merchant_ui／specs PASS。PWA v40。
- E10 remains PARTIAL（舊匯入及其他舊寫入途徑仍可能裸盤點調整／無操作人；匯入原因＆ batch linkage 未分流）。Counts unchanged P0 37／5／89／69；overall 41／25／144／269／9。

## 2026-12-16 · cycle_limit investigation：J07／J08 降回 PARTIAL（最新）

- `cycle-limit-investigator` read-only finding: `cycle_limit` means the maximum number of discounted subscription billing periods, not a usage-count quota. But quote/consume only gate `max_uses`／`per_shop_limit`／`max_shops`; no per-cycle counting or future-period entitlement exists. UI still says「最多 N 期」；one claim discounts one billing request.
- Therefore **J07、J08 → PARTIALLY IMPLEMENTED**（previous VERIFIED overclaimed）；**CP-02 stays IMPLEMENTED — TESTS PENDING**；CP-01 remains VERIFIED only for DB schema/version storage, not enforcement.
- **Owner clarification needed before code**: for `cycle_limit=N`, should one approved use (A) lock discounted price for the next N consecutive 31-day periods without re-entering code, or (B) allow at most N separate discounted billing requests, each manually initiated? If A, consecutive vs eligible-only periods; if B, confirm cap=min(per_shop_limit, cycle_limit) and max_uses counting. Do not implement until answered.
- Latest: P0 **37 VERIFIED／5 pending／89 partial／69 NOT REVIEWED**；overall **41／25／144／269／9**；UI/UX unchanged 0／0／17／75.

## 2026-12-16 · R04-16 複製貨品保留相片／art／分類（最新）

- Commit `584f888e8874a9901baae9aec38732f10bdb5c79`：`copyProduct()` 現在保留 `img`、`extraImages`、`art`、`groupIds`（及原本的 price/cost/low/supplier/leadDays/bufferDays/costKnown），仍不繼承 `sku`、`barcode`、`skuHistory`、stock、inbound／舊異動或成交；`edit(copyProduct(i),true,true)` 的 duplicate 分支不再刪 `extraImages`／`groupIds`／`art`／`img`（真正「新增同款規格」branch 維持清空）。
- Tests: `test.cjs` copy test 更新，assert 保留 img／extraImages／art／groupIds，且唔繼承 barcode／skuHistory／stock／inbound；node test.cjs 50 groups PASS、merchant_ui／specs PASS。PWA cache v39。
- E04 remains PARTIALLY IMPLEMENTED（剩手機建立、重複 SKU 防重 UI／browser acceptance）；counts unchanged P0 39／5／87／69；overall 43／25／142／269／9。
- 另外兩個 read-only subagents 正 running：`uiux-evidence-auditor`（92 UI/UX evidence）及 `cycle-limit-investigator`（cycle_limit semantics）。

## 2026-12-16 · P0 evidence audit batch：6 more VERIFIED；J13／J12 降回 PARTIAL（最新）

- `p0-evidence-auditor` local rerun: `test_billing` 11 OK、`test_commercial_codes` 10 OK、`test_policy_v2` 11 OK、`test_sales_channels` 5 OK、`node test.cjs` 50 groups PASS，**`tests/browser.cjs` full suite exit 0，全部 PASS**（incl. channelPicker、demo、signin、admin、mobile）。
- 按 owner CI waiver：**J10、BIL-03、L02、CP-06、DM-01、L01 → VERIFIED**（local tests＋code review；DM-01/L01 由 PARTIAL 升）。
- 按 audit 真缺口：**J13、J12 → PARTIALLY IMPLEMENTED**（J13：冇 approve/reject notification，manual_exception 終止冇 resolution path；J12：只驗 base64＋magic bytes＋8MB，未真正 decode 圖片，17-byte 假 PNG 也可接受，商戶上載 UI 未有 repo browser test）。
- **未 promote CP-02**：audit 提出 `cycle_limit` 有 stored/returned/displayed（UI「最多 N 期」）但 quote/consume 未見 enforcement；要 clarify owner 語義，CP-01/J07/J08 也可能受影響，暫不改其 status，記錄為 follow-up。
- 最新：**P0 39 VERIFIED／5 pending／87 PARTIAL／69 NOT REVIEWED（200）**；全部 **43 VERIFIED／25 pending／142 PARTIAL／269 NOT REVIEWED／9 deferred（488）**；UI/UX 0／0／17／75。

## 2026-12-16 · E15 SKU-history uniqueness integrity fix（最新）

- R04 gap audit found a real ambiguity: a newly renamed item could leave old SKU in `skuHistory`, then a new item could reuse that old SKU/barcode and make exact search match two items; server also accepted malformed `skuHistory`.
- Commit `acb8b119e12e84f5ae1df4a8f2d8e427d9d27fb3` fixes it: `core.js` normalises/validates `skuHistory` (array of non-empty ≤40-char codes, uppercase, no duplicates), enforces shop-wide code uniqueness across current SKU + barcode + history in `upsert` and `validateMergedShop`; `server/managed_validation.py` validates shape and global uniqueness; removed duplicated barcode-validation fragment.
- Added tests: `tests/merchant_ui.cjs` skuHistory blocks old-SKU/barcode reuse and remains exactly searchable; `server/test_specs.py` new `SkuHistoryTests` covers malformed/duplicate/history collision, valid rename transition and valid_transition rejection of SKU reuse. `test_specs` 10/10 OK; `test.cjs` 50 groups PASS; merchant_ui/specs PASS.
- PWA cache v38. Counts unchanged: P0 33 VERIFIED／11 pending／87 partial／69 NR; overall 37／31／142／269／9. E15 stays VERIFIED with stronger evidence. `[skip ci]`; owner waiver applies.

## 2026-12-16 · Owner CI waiver 第三批：CP-03／J14／J19／RD-01 VERIFIED（最新）

- 三個本地測試確認：`test_commercial_codes` 10/10 OK（coupon reservation quota release/idempotency、redemption race）；`test_billing` suite OK（concurrent admin approval only once、expired shop restore/restart）；code review checked TMRD only returns plaintext once and stores sha256 digest.
- 按 owner CI waiver，**CP-03、J14、J19、RD-01** 由 IMPLEMENTED — TESTS PENDING 升為 VERIFIED（tracker 記錄 `OWNER CI WAIVED 2026-12-16`，沒有虛報 CI）。
- 最新：**P0 33 VERIFIED／11 pending／87 partial／69 NOT REVIEWED（200）**；全部 **37 VERIFIED／31 pending／142 partial／269 NOT REVIEWED／9 deferred（488）**；UI/UX 0／0／17／75。
- 兩個 read-only subagent 已開始並行：`p0-evidence-auditor`（剩餘 P0 evidence）及 `r04-gap-auditor`（R04 catalogue gap）；等 report 再揀下一批。

## 2026-12-16 · Owner CI waiver 第二批：E12／F10／G01／G16 VERIFIED（最新）

- Commit `33b71e133d46e0ba91d04f56a85eb82288c23c2b`：新增 clipboard denial fallback VM test（navigator.clipboard reject → 手動複製 modal／textarea，唔假稱成功）。
- 按 owner CI waiver/local deep verification，四個 P0 由 IMPLEMENTED — TESTS PENDING 升為 **VERIFIED**：
  - **E12** CSV 錯誤行下載：test.cjs 覆蓋原行號、欄位／原因、短行、空行、引號換行、重複 SKU、公式注入、錯誤不套用；generic download helper code reviewed。
  - **F10** 未收款改單：Python `test_order_amendment` 4/4 PASS；test.cjs amendOrder 回歸；specs orderAmendmentBlockReason PASS；預覽 UI code reviewed。
  - **G01** CRM 完整歷史：merchant_ui crmDetail 同名不同 ID、26 張訂單分頁 25/page、排序／封存及角色權限 PASS。
  - **G16** 複製交收資料：merchant_ui crmShippingCopy（角色、封存、電話／店舖重核對、viewer deny）＋新 clipboard denial fallback PASS。
- 本機：test.cjs 50 groups PASS、merchant_ui PASS、specs exit 0、Python test_order_amendment 4/4 OK、validate_tracker PASS。
- 最新：**P0 29 VERIFIED／15 pending／87 partial／69 NOT REVIEWED（200）**；全部 **33 VERIFIED／35 pending／142 partial／269 NOT REVIEWED／9 deferred（488）**；UI/UX 0／0／17／75。冇新增 CI claim；tracker 記錄 `OWNER CI WAIVED 2026-12-16`。

## 2026-12-16 · ST-03 貨品詳情欄位及 PWA cache v37（最新）

- Commit `efef5166eeed566f57c83d2eb61d788393abaa29`：`detail()` 現在顯示獨立 barcode、上架狀態、低庫存提示線、成本（viewer 隱藏）、供應商、現貨／已預留／可售、最近庫存移動；`tests/merchant_ui.cjs` 新增 VM modal HTML 測試（owner 可見成本、viewer 不可見、barcode/history 有顯示）。
- 按 owner CI waiver，ST-03 由 NOT REVIEWED → **VERIFIED**（local test＋code review evidence；tracker 記錄 `OWNER CI WAIVED 2026-12-16`）。
- PWA cache bump `tmshop-cloud-v36` → **v37**（覆蓋自 wording 以來 catalogue UI 變更）。
- 最新數字：**P0 25 VERIFIED／19 pending／87 partial／69 NOT REVIEWED**；全部 **29 VERIFIED／39 pending／142 partial／269 NR／9 deferred**；UI/UX 不變 0／0／17／75。
- 驗證：node test.cjs 50 groups PASS、merchant_ui PASS（含 detail viewer redaction）、specs exit 0、validate_tracker PASS、link check 0 missing。

## 2026-12-16 · 獨立條碼、Owner CI waiver 及 4 個 P0 VERIFIED（最新）

- Commit `a23250eefb9ee0073fbdcb5f8c6bf837255cdf76`：貨品新增 optional `barcode` 欄位（與 SKU 分離、大寫 normalize、店內不可與任何 SKU／barcode 重複；client `upsert` + `server/managed_validation.validate` 同時驗證；列表／精確 search 優先；variants／duplicate 不複製 barcode 避免衝突）。`node test.cjs` 50 groups PASS、`merchant_ui` PASS（5000 SKU search + barcode exact/uniqueness）、`specs` exit 0、Python `test_specs` 9 tests OK。
- Commit `f536c899d518eb9d7d0a59f4e46532a659c706ab`：`validate_tracker.py` 支援明確 `OWNER CI WAIVED 2026-12-16` 標記；冇 waiver 時仍要求 exact-commit CI success；`--check-actions` 會跳過 waived rows。`tests/test_tracker.py` 7 tests OK（新增 waiver／冇 waiver 反例）。
- **Owner 2026-12-16 免除 exact-head CI 要求，接受 DeepSeek 深入本地驗證。** 已按本地 tests＋code review 把 **F14、PAY-04、CP-01、E15** 升為 VERIFIED，tracker GitHub Actions 欄如實記錄 `OWNER CI WAIVED 2026-12-16`（冇虛報 CI success）。
- 最新統計：**P0 24 VERIFIED／19 pending／87 partial／70 not reviewed（200）**；全部 **28 VERIFIED／39 pending／142 partial／270 not reviewed／9 deferred（488）**。UI/UX 0／0／17／75。E15 已加 barcode 證據；其餘未完成項目維持原狀態。
- 下一步跟 goal 繼續：R04 catalogue 剩餘（SKU／圖片／三庫存數字／CSV-XLSX）、ST-02／N19、F15 paid/preorder、reporting/CRM/shipping、UI/UX 92 項、backup/security。`[skip ci]` 仍生效，但 owner 已接受本地驗證作 VERIFIED evidence。

## 2026-12-16 · R04 批量改價：指定新價／固定差額／百分比（最新）

- Commit `ec3b3fb8de2a840c4bae78024ba3d60ad26dd0fe`：`core.js` 新增 `bulkPriceAfter()`（整數港仙；指定新價、固定差額可負、百分比可負；非法 input throws）；`ui.js` 批量改價 modal 加調整方式及幅度，預覽原→新價，並在批量改價後更新 `updatedAt`；build 重建 Tallymint.html／web/index.html。
- 本機：`node test.cjs` 50 groups PASS（新增 bulk price modes 測試）；`tests/merchant_ui.cjs`、`tests/specs.cjs` exit 0；`node --check` core/ui PASS；`validate_tracker.py` PASS。
- Tracker：E06 新增三種模式及測試證據，維持 PARTIALLY IMPLEMENTED；冇新增 VERIFIED。手機、成本改價 UI、改價對開單並行競爭、完整 browser／真機及 exact CI 未驗；browser 長 retry 仍按 owner 指示跳過。
- 下一批：R04 catalogue 剩餘（SKU／圖片／三庫存數字／CSV-XLSX）、ST-02／N19、F15 paid/preorder、UI tokens／a11y。`[skip ci]` 生效。

## 2026-12-16 · R04 貨品排序及 updatedAt（最新）

- Commit `e2eefd1b97f446a507569d86895cde57690e48d5`：`ui.js` 庫存列表新增排序 select（最近更新預設、名稱、庫存多至少、價格高至低、建立日期）；`core.js` upsert 新增/保留 `createdAt` 並在編輯時更新 `updatedAt`；`build_frontend.py` 重建生成檔。
- 本機：`node --check` core/ui/sw PASS；`node test.cjs` 49 groups PASS；`tests/merchant_ui.cjs` PASS（新增五種排序 mode 及 updatedAt stamp 測試）；`tests/specs.cjs` exit 0；server `managed_validation.validate` 接受 item `updatedAt`。
- Tracker：PAGE-UX-10 加入排序實作及測試證據，維持 PARTIALLY IMPLEMENTED；冇新增 VERIFIED。完整 viewport／角色／鍵盤／真機 browser 未跑（依 owner 指示跳過長 browser retry）。
- 下一批：R04 catalogue 剩餘（SKU／圖片／庫存／匯入匯出）、ST-02／N19 invariants、F15 paid/preorder、UI/UX tokens/a11y。`[skip ci]` 生效。

## 2026-12-16 · R04「貨品」用語統一（UI/UX，最新）

- Commit `827934659ec496e5e411a9fca1178eaeacbdc227`：`ui.js` 51、`web/admin.html` 5、`web/landing.html` 3、`core.js` 4 處正式介面文字統一由「商品」改為「貨品」；舊 CSV 匯入 alias「商品編號／商品名稱」保留向後相容；`build_frontend.py` 重建 `Tallymint.html`／`web/index.html`，PWA cache `tmshop-cloud-v36`。
- 驗證：`node --check` core/ui/sw PASS；`node test.cjs` 49 groups PASS；`tests/merchant_ui.cjs`、`tests/specs.cjs` exit 0；`tests/landing.cjs` 320／390／768／1024／1440 PASS；`validate_tracker.py` PASS。
- `tests/browser.cjs` 更新咗最新 UI 假設（tab:8 預設 list → test 先選 `stockView:grid`；訂單詳情「更多操作及歷史紀錄」details 要展開才有「內部備註及標籤」）。最後完整 run 行到 `PASS mobile hold extension...` 後喺舊 `內部備註` locator timeout；已加展開修正，但按 owner 指示停止再等長 retry，**browser.cjs 未完整驗證**。
- Tracker：UX-NAV-07、UX-VIS-10 由 NOT REVIEWED → PARTIALLY IMPLEMENTED。UI/UX：0 verified／0 pending／17 partial／75 not reviewed；全部 24／43／142／270／9（488）。P0 不變（20／23／87／70）；冇新 VERIFIED。
- 下一批：跳過 stale browser retry；繼續高價值 P0／UIUX — R04 catalogue、ST-02／N19 invariants、F15 paid/preorder 剩餘、UI tokens／a11y 等。`[skip ci]` 生效。

## 2026-12-16 · F28／OR-01 最後一件 direct-vs-hold parity WSGI 測試（最新）

- Commit `d3adee4a91e27a5ef42418b1e1555f5b054de545`：新增 `server/test_direct_hold_parity_api.py`（1 WSGI test，冇改產品程式）。
- 證實：stock 1 的貨品被 hold 佔用後，已 rebase 到最新 revision 的 direct unpaid 單仍回 400、revision 不變、訂單數仍 1；取消 hold（state cancelled）釋放可售後，同一 direct 單回 200。兩個入口共用同一庫存權威，沒有超賣。
- 本機：`test_direct_hold_parity_api` 1/1 PASS；`test_shop_commit` 7/7 PASS；相關 Python 33/33 PASS；`test.cjs` 49 groups PASS。
- F28／OR-01 仍 PARTIALLY IMPLEMENTED：批量衝突、其他 race 組合、orphan ledger 全面核對、完整角色／browser／真機及 exact-commit CI 未驗。下一步：N19／ST-02 不變量、R04 catalogue、UI/UX 92 項；持續做到全部完成。

## 2026-12-16 · F27 兩 session receipt fencing WSGI 測試（最新）

- Commit `a8af562bc7a7d4ec9d29694301582dc8c0b31514`：新增 `server/test_receipt_fencing_api.py`（1 WSGI test，冇改產品程式）。
- 兩個獨立 owner session cookie：同一 operation 並行同 payload → 兩次 200、同一 revision、只有一次真正 commit（其中一次 duplicate）；兩個 session `/api/shop/reconcile` 都返 committed 同一 revision；同一 op 改 payload → 409 且 state 不變；stale revision 新 op → 409 回最新 revision；第二 session 新 op → 200 rev+2，第一 session 見到更新。
- 本機：`test_receipt_fencing_api` 1/1 PASS；`test_shop_commit` 7/7 PASS；相關 Python 33/33 PASS；`test.cjs` 49 groups PASS。
- F27 仍 PARTIALLY IMPLEMENTED：真正多進程 worker、跨裝置網絡斷線／重試及 exact-commit CI 未驗。下一步：F28／OR-01 直接單 vs 留貨 allocation parity，再做 ST-02/N19 及 R04 catalogue；持續做到全部 P0 + UI/UX 完成。

## 2026-12-16 · F15／OR-06 expiry race WSGI 測試（最新）

- Commit `2443068d87f15132de036af61ced6b0bdd43da3e`：`server/test_partial_cancel_api.py` 加第三個 WSGI test（測試以 patch server clock 模擬過期，冇改產品程式）。
- 證實：hold 到期後以舊 revision 提交 partial cancel → **409**，伺服器先原子過期（state=`expired`、revision +1）；原本 lines 數量不變、冇 `itemChanges`、stock 5 不變；再用新 revision 重試 partial cancel → **400**。
- 本機：`test_partial_cancel_api` 3/3 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS；`validate_tracker.py` PASS。
- F15／OR-06 仍 PARTIALLY IMPLEMENTED：paid partial cancellation／independent refund、preorder allocation、完整 browser／真機及 exact-commit CI 未驗。下一步：paid／preorder 及 F27/F28/OR-01 並行、R04 catalogue；持續做到全部 P0 + UI/UX 完成（Owner 澄清：冇固定期限）。

## 2026-12-16 · F15／OR-06 並行 partial-cancel 測試及持續完成計劃（最新）

- Commit `458b41063fe2944539dd44393cc53e60156d14d2`：`server/test_partial_cancel_api.py` 加第二個 WSGI test（冇改產品程式）：兩個並行 hold partial cancel（qty 3→2 與 3→1）同 revision、不同 operation；只有一個 200、另一個 409；最終 revision +1、只有一個 itemChanges、state 仍 hold、total 與 winning qty 一致、stock 5 不變。
- 本機：`test_partial_cancel_api` 2/2 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS；`validate_tracker.py` PASS。
- F15／OR-06 仍 PARTIALLY IMPLEMENTED：paid 部分取消／獨立退款、preorder allocation、expiry race、完整 browser／真機及 exact-commit CI 未驗。
- **Owner 2026-12-16 澄清：之前「兩日」係筆誤；工作會持續直到全部 P0 同 92 個 UI/UX（64 微項 + 28 PAGE-UX）完成，冇固定日期。** Timeline 加咗 `uiux-system-language`、`uiux-screens-mobile-a11y` 及完成路線圖；按實際測試記錄進度，`[skip ci]` 期間唔會虛報 CI/P0 完成。下一批：F15 remaining、F27/F28/OR-01、ST-02/N19、R04 catalogue；之後 catalogue／圖片／庫存／匯入匯出／報表／CRM、UI/UX、backup/security、full regression。

## 2026-12-16 · F15／OR-06 部分取消 WSGI 測試（最新）

- Commit `01e4b77b7a782b60aa7d004e6dd0247c7ad0826b`：新增 `server/test_partial_cancel_api.py`（1 WSGI test），冇改產品程式。
- 證實 hold 單可經 `/api/shop` PUT 做 quantity-only 部分取消：`itemChanges` 保留原 lines／fee／total 及原因「部分取消」；line qty 2→1、total 2000→1000、state 仍 hold；現貨 stock 不變（交付才扣）；新 revision、原 request 同 operation replay 回 duplicate、舊 revision 新 operation 回 409；增加數量被拒；已收款單（paymentVersion=1／paid）被拒。
- 本機：`test_partial_cancel_api` 1/1 PASS；`test_order_amendment` 4/4 PASS；`test.cjs` 49 groups PASS。
- Tracker F15／OR-06 更新本地證據，**維持 PARTIALLY IMPLEMENTED**：paid 部分取消／獨立退款、preorder allocation、expiry race／並行、完整 browser／真機及 exact-commit CI 未驗。
- 下一批 P0：paid／preorder／expiry race；F27／F28／OR-01／ST-02／N19；再按 R04 做貨品／SKU／庫存／匯入。`[skip ci]` 仍然生效。

## 2026-12-16 · F14／PAY-04 收款沖銷 API、並行及跨月報表測試（最新）

- Commit `a8016ab20222c985e2f9c7122aed71db2874fb99`：新增 `server/test_payment_reversal_api.py`（2 個 WSGI tests）及 `test.cjs` 跨月 reversal report test（49 groups）。**冇改產品程式**；驗證既有 `5627e48` 實作。
- 證實：owner 可經 `/api/shop` PUT 沖銷 linked receipt（append-only reversal，原 payment 不變，伺服器加 `merchantActorV1`）；editor 或 wrong actor 被拒；原款金額修改被拒；同一 operation replay 回原結果且 revision 不變；新 operation 重複沖銷同一原款被拒；兩個並行、不同 operation 的沖銷只有一個 200、另一個 409，帳簿只有一筆 reversal；跨月報表原款及沖銷都由 `effectiveMoney` 排除，重新收款才計入。
- 本機：`test_payment_reversal_api` 2/2 PASS；`test_payment_ledger`＋`test_order_amendment`＋`test_dispatch_cash`＋`test_ledger` 33/33 PASS；`test.cjs` 49 groups PASS；`node --check test.cjs` PASS。
- Tracker：F14、PAY-04 由 PARTIALLY IMPLEMENTED 轉 **IMPLEMENTED — TESTS PENDING**；P0 變 20 VERIFIED／23 pending／87 partial／70 not reviewed（全部 24／43／140／272／9；488 IDs）。仍未有新 VERIFIED；exact-commit CI NOT RUN（`[skip ci]`）。
- 下一批 P0：**F15／OR-06** 部分取消及 expiry race；之後 F27／F28／OR-01／ST-02／N19。完整 reversal UI browser／真機／PostgreSQL 仍未驗。

## 2026-12-16 · v3.1 §0.1 文件治理（最新）

- 依 v3.1 指示先完成文件盤點及整合：收入 owner 原文 `Tallymint_Full_Product_Refinement_Master_Prompt_v3.1.md`、`Tallymint_Product_Owner_Decisions_R01–R04.md`（169 項方向；R04 五項覆蓋 R03 衝突；非實作／驗收證據），加 `docs/WORKING_STATUS.html` 狀態快照。
- 重寫 [docs/PROJECT_CONSOLIDATED_SUMMARY.md](docs/PROJECT_CONSOLIDATED_SUMMARY.md) 做唯一快速總覽（新 counts、現行 vs 歷史、決策、下一步）；[docs/README.md](docs/README.md) 成完整索引；README、DEEPSEEK_HANDOFF 去重及加最新入口；Master Plan／P0 report／workflow audit／UI audit 標明歷史；補 `staff_profiles`／`merchantActorV1` 到 architecture／migration／merchant guide。
- Tracker 修正過時 gap：F19（新 orders/money/moves 有 actor，改單／延期／地址變更未具名）；F05（留貨文案已修，剩 API／角色／真機／通知）；F11（待政策批准，只覆蓋未收款改單）；ST-02 按已執行測試由 NOT REVIEWED 改為 PARTIALLY IMPLEMENTED。`validate_tracker.py --write-summary` 後 P0：20 VERIFIED／21 pending／89 partial／70 not reviewed（全部 24／41／142／272／9；488 IDs）。**無新增 VERIFIED**。
- 文件檢查：40 個文件、165 個相對連結（3 fragments）0 missing；`python validate_tracker.py` PASS；`git diff --check` PASS。此批只改文件／Tracker，冇改產品程式、政策、部署或 CI 設定。
- 下一步（owner 2026-12-16：本輪不以經手人閉環為焦點）：先 push 本文件 commit，之後做 **F14／PAY-04 → F15／OR-06 → F27／F28／OR-01／ST-02／N19**；F11 只記錄政策門檻，不實作；P0 未完成前唔做 P1／P2／P3。`[skip ci]` 額度限制仍生效，exact-head Actions 未跑。

## 2026-12-16 · Coupon 版本修訂、latest-main 回歸修正及本地驗證（最新）

- Code commit `7e2dc674c69b08f12cdab619d43ece501fa58ee0`（base `dc3ddce73775422f8ed1823496fba9fca983cd98`）：`server/commercial_codes.py` 加 `coupon_versions`（每版條款、原因、操作人及時間）、`coupon_campaigns.version` 及舊 DB migration 回填；`revise_coupon` 建立新版本；`list_coupon_versions` 查歷史；報價及預留快照加 `coupon_version`。`server/app.py` 加 admin `/api/admin/coupons/revise`、`/api/admin/coupons/versions`；`web/admin.html` 加修訂表單及版本紀錄對話框。已封存不可修訂；`max_uses`／`max_shops` 不可低於已用＋預留；舊報價及已核銷紀錄保留原 snapshot。
- 測試：`test_commercial_codes` 10/10 PASS；完整 Python suite `Ran 376 tests ... OK (skipped=61)`；`node test.cjs` 48 groups PASS；`merchant_ui.cjs`、`specs.cjs`、`workbook.cjs` exit 0；`node --check` core/ui/test/sw PASS；`build_frontend.py` 無 generated diff（admin 不入 SW cache）。Chromium `TALLY_TEST_PORT=8899 node tests/p2_browser.cjs` 兩條 flow PASS，包括 admin 修訂→v2→版本紀錄→CSV。
- 只因最新 main 產品行為改變而更新過時測試（無放寬 coupon assertion）：P2 登入改用 `/app` 重新載入避免 `#login` 同文件雙重 auth race；預設散客值為「散客」；相似客戶需勾 `keepDistinct`；`test_sales_channels` 比較前移除／核對伺服器 `merchantActorV1`；`test_shop_commit` 明確關閉 SQLite 連線（Windows cleanup）。
- Tracker：五個 malformed multi-SHA evidence cells 由 `；` 正規化為 ` / `；CP-01／CP-04／K12 更新本地證據；**無新 VERIFIED**（P0 20/200 不變），production NO-GO。
- CI：依現有 quota 限制以 `[skip ci]` 提交；exact-head Actions NOT RUN。下一步：v3.1 §0.1 文件整理（doc-auditor 唯讀報告已完成），之後按 owner 指示做 P0（優先 F14／PAY-04、F15／OR-06、核心交易安全；經手人閉環不是本輪重點）。

## 2026-12-16 · Merchant Workflow Refinement — 經手人及日結首批實作

- 基準 8102cc5。候選 c08f8fc：SQLite staff_profiles（穩定隨機 ID、可修改顯示名稱、舊登入名預設、刪除後重建不同身份）；受鎖 managed PUT 通過原驗證後寫入新訂單、收款/退款/手動收支及庫存異動的 merchantActorV1；拒前端偽造、保存舊快照、舊客戶端省略欄位仍可操作；舊無資料不推測；legacy migration 清除不可信快照。原回執、revision、金額、庫存、權限與公開投影保留。
- 候選 00ed3e8 及本批：前端接收伺服器快照（保留原凍結提交 payload），員工中英文顯示名及登入名稱分開；訂單搜尋/清單/詳情、時間線、CSV 顯示經手人；首頁/報表日結、香港日期、穩定 ID 聚合、同名分開、開單歸屬與收款歸屬分開、金額 BigInt；直接單預設散客（轉新客清除）、無付款留貨文案、庫存清單三數字合計及訂單摘要優先，次要操作摺疊。PWA v35。
- 真實證據：Python 3.13.5 隔離 8/8 PASS、py_compile PASS；source/test exact Git blobs 2d6b9b3ad8422388ff1cbb66bf354ecc6e972f48 / e0af2f332404d6c4f281baf5cefc46b3da6bd02d。Node v22 隔離 JS helper PASS（依賴 stub）；完整候選 core.js 於 V8 以 deterministic crypto/TextEncoder/structuredClone 測試替身跑即場銷售、無付款留貨取消、同名及分次收款、歷史成交價、未知經手人與手動支出 5/5 PASS；core/ui/test 完整 JS 語法 parse PASS。新增 test.cjs 兩組 regression，完整 Node harness NOT RUN。現行 canonical build_frontend.py 的 HTML 生成算法於 connector 重建，基準兩 HTML 逐字相同，更新 source + 兩 HTML + SW 同批提交；Python canonical build 命令及其他資產完整 diff NOT RUN（GitHub DNS 阻止 clone）。
- F19/F05/F01/F04/ST-02/PAGE-UX-16/21 記錄局部證據，488 IDs / 優先級 / 狀態不變，P0 20/200 VERIFIED。未將本批視作全面修復。尚欠完整 WSGI API 及 staff route、PostgreSQL 真 DB（既有 staff path 僅 SQLite）、備份/restore、新舊客戶端/replay/concurrency、瀏覽器及真機；舊資料不補造。非金流/庫存的訂單修改、延期、取消/交收無 movement 的事件尚未完整具名，日結跨期沖銷按現行 effectiveMoney 口徑，未擅改會計政策。待完成真實商戶任務測試，保留 [skip ci]、production NO-GO。
- 補上 staff/API attribution regression、既有 API 等值斷言保留原業務欄位並驗證新增可信快照、Chromium 員工姓名 fixture；新增整合測試尚未執行。
- 下一批 F19/OR-01/ST-02/N19：以完整 worktree 跑 canonical build、全 API/SQLite/PG/staff/role 及既有 browser suite；驗新單、付款、交付、跨店/重試/併發、姓名變更、同名、CSV/日結及 rollback，修正所有回歸；再補其餘事件具名與流程驗收。不以提交數或局部測試升 VERIFIED。

## 2026-12-16 · 店主日常營運體驗審查

- Kyle 認同應以完整商戶工作流程及真正驗收為主，不以功能或 Commit 數量代替完成度。見 [MERCHANT_WORKFLOW_AUDIT.md](docs/MERCHANT_WORKFLOW_AUDIT.md)（基準 bec4f4a，審查文件 f8303d9）。確認新單無開單人、普通收款/交付缺 actor、員工名稱與登入 ID 未適當分離、列表/報表/CSV 無完整經手人維度、留貨文案矛盾。
- F19/F05 既有缺口已修正描述，未改 488 IDs、優先級或狀態。維持 P0 20/200 VERIFIED。僅文件變更，未跑新 unit/API/browser/CI，不計完成。
- 下一批在原 P0 safety guard 優先下，F19 經手人閉環（先核對 staff/workspaces/owner 身份及資料 schema，服務端可信 actor，歷史未知不推測），配合 F05/OR-01、ST-02 等開單/留貨驗收；同一工作流程內處理 UI、報表和匯出。保留原先付款沖銷/並行/備份未完成項及政策 gate。不得為追求易用而移除安全保護。無正式部署。

## 2026-12-16 · Remote continuation and backup status correction

- Starting exact main `8d92cf2a0ae66f3c68866e405b129032c907c0b4` (10:13:37 HKT). Reviewed payment reversal `5627e48`, partial cancellation/scanner/restock `683da68`, private operations overview `8d92cf2`. Codex Cloud task attribution not independently available. Open PR #17, release/pre-launch-trial, was diverged (ahead 2, behind 148 at tracker commit) and not mergeable; do not merge wholesale.
- `b85c84b`: backup status requires a bounded, structurally valid .last-success marker for the exact archive in the latest completed job; absent/previous/malformed marker no longer yields recent. Archive size/mtime, missing/changed/stale checks preserved. No backup key added to app; worker's authenticated health check remains authoritative. This is not a cryptographic verification or restore result. No generated assets or schema changed.
- `cf06843`: eight isolated regression tests, Python 3.13.5 baseline 5/8, fixed 8/8 PASS; py_compile PASS. Verified exact local and remote source/test blob SHAs (5babe8dfa8548294ef1fd3bf255d3bff0aad7f71 / 9752617bdb1cd19f8dfc01bdc97cf3c546dde2aa). Complete repository clone unavailable (GitHub DNS failure). Full Python/API/JS/browser, actual backup/restore, S3 and staging NOT RUN.
- `2ea737f`: reconciled E16 E20 F14 F15 N05 N06 N10 OR-06 PAY-04 OPS-02 to PARTIALLY IMPLEMENTED with individual gaps. Independent register check found 488 matching unique IDs, priorities and nonempty fields, regenerated counts; canonical Python validator NOT RUN. P0 20 verified / 21 pending / 88 partial / 71 not reviewed. All 488: 24 verified / 41 pending / 141 partial / 273 not reviewed / 9 deferred. No new VERIFIED. [skip ci] quota restriction maintained, production NO-GO.
- Next executable P0: F14/PAY-04 API owner/staff, replay and cross-month reversal reconciliation; F15/OR-06 unpaid cancellation stock/expiry race tests; ST-02 inventory parity, N19 concurrent checkout; then N05/N06/N07 integrated backup and isolated restore. F11 paid-order amendment remains policy-gated. Continue P0 before P1/P2. Use the complete worktree for builds and broader tests.

## 2026-12-16 · 商品、客戶及報表

6eadbf0 已包括 Excel、客戶、報表及多圖。詳見 docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md。下一批 F14 付款更正及 F15 部分取消。F11 已付款改單政策未批。保持 NO-GO。

## 2026-12-16 · 訂單與庫存

84a9a45 至 5ea7ff0 已推送。已加入留貨延長、內部紀錄、複製訂單、商品批量操作、盤點、分類及供應商。下一項 E13。詳見 docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md。仍有 180 項 P0 未正式驗收。

## 2026-12-16 · P0

基線 6a88905，渠道 81896b4、商品 97e10f4、CRM af8bab5 已推送。見 docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md。P0 20/200 VERIFIED。下一項 F07，先核對到期與取消競爭。未跑新 CI，維持 NO-GO。

## 2026-12-16 — 產品負責人調整 P0 商戶核心範圍

Kyle 指定商品及庫存（分類、多圖、複製、規格批量生成、批量改價/補貨、盤點、Excel、條碼、供應商、補貨建議）、訂單管理（延期、已付款改單、訂金尾數及分次付款、部分取消/退款、標籤、時間線、複製、PDF 收據）、CRM、營運報表為 P0 核心，而非可延後的 P1/P2。將直接相關依賴（圖片處理、盤點差異、匯入錯誤、搜尋、庫存歷史、普通改單、折扣、款項更正、備註、渠道、日期範圍、毛利/退款口徑及匯出等）一併升級。原有安全、私隱、交易及正式收費放行門檻仍為 P0，安全阻礙優先；未批准的政策/跨方案/實際收款仍不可自行開放。依賴順序先驗現有核心交易與資料可靠性，再商品庫存、訂單/款項、CRM、報表；P3 不變。所有既有驗收狀態、證據、ID 及具體要求保留；調整優先級不是完成實作。

升級原始 ID（58）：E01 E02 E03 E04 E05 E06 E08 E09 E10 E12 E13 E15 E16 E19 E20 E21；F07 F10 F11 F12 F13 F14 F15 F16 F17 F18 F19 F20 F24；G01 G02 G03 G04 G05 G06 G07 G08 G09 G10 G12 G13 G16；L01–L16。補充技術 ID（20）：ST-03 ST-04 ST-05 ST-06 ST-08 ST-09 ST-10；OR-05 OR-06 OR-07 OR-09；CRM-01 CRM-02 CRM-04；PAY-03 PAY-04；FIN-01 FIN-02 FIN-03 FIN-04。共 78 個由 P1/P2 改為 P0，沒有新增需求 ID。Excel 不再屬可延後項目；P3 手工合併客戶、自動收款及架構重寫仍暫緩。

- Base `b44063feaeccdf22fcd0a9d399a746e766e83cf4`. P0 now 200 IDs (previously 122); P1 129, P2 58, UI 92, P3 9. Refer to Tracker summary for each status. No functional code changed and no new VERIFIED. The updated validator passed on the available older local snapshot; exact latest remote plan/tracker were independently checked for 488 unique IDs, priorities, counts and preservation of evidence/status. No new functional or browser tests run. [skip ci] respects owner quota restriction.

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

## HTTP upstream default (2026-12-16)

- Owner requested Python HTTP upstream with Nginx terminating external HTTPS. Bare local `python main.py` now defaults to HTTP on loopback port 8000 and external origin `https://tallymint.shop`; .env / process environment and explicit transport flags remain supported. Explicit direct HTTP is development-only. Codespaces automatic forwarding and opt-in local TLS remain available; no production security flags weakened.
- Added launcher settings regression coverage. Isolated Python 3.13 settings checks: 10/10 PASS; full launcher/WSGI/browser/Tracker Validator not run (no complete local checkout). No frontend changes. N03/N01/SEC-01 remain unverified at their existing Tracker statuses; no production deployment.
- Commit uses [skip ci] at owner's current Actions quota restriction; no workflow or billing settings modified. Existing CI does not verify this new commit. Continue P0 safety acceptance first.

## P1 implementation milestone: 30/162 (2026-12-16)

- Owner requested coding first, no manual tests; preserve automatic CI. Two code commits: `bf407d571ddcd0d5b2552349f796347ec6a13e05` and `81cab0bee1ebe17917a27c34bb9f53d101a6c3fe`.
- C04/C05/C06/C08: duplicate-name error code and form guidance; managed registration/login/reset password visibility, autocomplete; verification email status, client cooldown, server Retry-After based on existing limiter. Existing delivery failure token handling preserved.
- E15/E18: NFKC multi-token search, exact current/historical SKU priority, distinguish zero on-hand and zero available in sold-out filter. H06: tracking copy in shipping list/order detail with stable ID/state guard. L02: three recent active sales channels from saved order history; no automatic assignment.
- I01/I02/I03/I04/I07/I08/MSG-01: receipt-confirmed reply entry, state and cash evidence guards, explicit no-template/clipboard-failure feedback, preserve edited text for manual copy; shipment/self-pickup replies use verified order-linked movement evidence for recorded delivery time, HKT, or explicitly unknown. Existing flags and transaction rules retained; no new schema or live payments.
- Updated 15 P1 rows to IMPLEMENTED — TESTS PENDING after implementation/source review, not VERIFIED. P1 now 4 verified + 26 pending tests = 30/162 implementation milestone; 36 partial, 96 not reviewed. Some rows share a common implementation; this is a requirement count, not 15 independent features. Full browser/security/role/physical device acceptance remains open, particularly legacy auth, real autofill, simultaneous registrations and clipboard. Earlier approved commercial gates remain unchanged.
- Rebuilt HTML bundles using the canonical HTML substitutions via Connector, baseline regeneration matched tracked assets; cache v20. No manual unit, browser, syntax, canonical Python build/validator or load tests in this batch. The 488-row summary was recomputed structurally. Exact-head CI must be checked; previous code commit security success does not establish new-head CI success. No production deployment. Next implementation: F09/G06, inventory recent products, order timeline, dashboard and other remaining P1 rows; fix any CI regression before release acceptance.

## P1 CSV and CRM implementation batch (2026-12-16)

- Owner requested coding only, no manual tests in this batch. Existing GitHub Actions retained and will run on pushes; no new VERIFIED status. No deployment.
- `b0fa9bf1b8a50012962223a0d0e6df00d914a6cd`: E12/C14/ST-06 CSV import rejected-row report, source physical start-line tracking including blank and quoted multiline rows, original fields and reasons exported through existing formula-safe CSV writer. G16 customer shipping copy preview, latest profile/workspace guard, existing clipboard manual fallback. No transaction or schema changes.
- `d711fd9bfbd9f61d43291c9a699da4046d95f38a`: G01/G02 customer order history sorted newest first, 25 records per page, stable ID navigation with current group membership check and return to original page. Subsequent order mutation dialogs may not retain return context yet. Existing CRM scope and permissions preserved.
- Rebuilt Tallymint.html and web/index.html using the canonical build_frontend.py HTML substitution rules via Connector (baseline generation matched tracked assets). PWA cache v18. No manual tests or full canonical Python build/validator executed. Code is unverified; browser, responsive, keyboard and physical-device checks remain outstanding. No changes to security, production data, billing or feature flags.
- Tracker updated E12/G16/G01 to IMPLEMENTED — TESTS PENDING; G02/C14/ST-06 PARTIALLY IMPLEMENTED. All 162 P1 IDs remain the overall scope, not all completed. Next implementation: C08 verification resend feedback, F03/F10 merchant checkout and order refinement, E14/E15 inventory shortcuts; P0 safety invariants retained.

## P1 onboarding reliability batch (2026-12-16)

- Code commit `53176ca6e82d4342ac868db16e7d825f8b51125d`: revalidate managed account document after reauthentication under SQLite write lock; changed legacy-format document returns 409 with rollback rather than attempting to access managed data. Defensive synthetic scenario, not confirmed production incident.
- New `server/test_onboarding_unit.py`: six isolated SQLite tests covering replay/reopen, revision conflict, owner and tenant guard, reauthentication format change, invalid action/revision, zero-stock and unpaid reservation checklist. Before fix 5 PASS / 1 ERROR; after fix 6/6 PASS; py_compile PASS. Local Git blob hashes matched committed source/test. HTTP app auth is stubbed in this suite; not a replacement for full WSGI/CI/browser tests.
- C12/C13 remain IMPLEMENTED — TESTS PENDING; ON-02/ON-03 PARTIALLY IMPLEMENTED after source review. Full 488-ID structural summary recomputed; canonical Python tracker validation and exact-commit CI pending. No UI edits, frontend rebuild, real device tests, production deployment or payment. Isolated environment cannot resolve github.com for clone; Connector reads/writes used.
- Owner scope: all 162 P1 IDs (114 original, 48 supplementary); 4 VERIFIED at start. Not completed in this batch. Continue P1 onboarding C11/C14, E12, F01/F03/F04/F10/F19/F22, G/H/I/L groups, then remaining P1 and corresponding UX; keep P0 safety invariants and unresolved dependency gates.

## New-order quote catalogue guard (2026-12-16)

- Code commit `61e65e8baa3388634aa353073aa9241ee8ac9104`: new-order gated quote preview rejects archived catalogue items, consistent with existing new-order save validation. Relisting restores quote eligibility; no changes to historical orders, stock, payments, permissions or feature flags.
- Source and test blobs matched local Git hashes. Two new regression cases failed on original source; after the fix all six `test_quote_cart` cases and Python syntax checks passed. No full checkout, UI/browser, physical-device, or integration tests in this session: private Git clone unavailable in the isolated environment; remote files read via Connector. No frontend assets changed. Exact-commit CI must be checked.
- E07/F12 remain PARTIALLY IMPLEMENTED; summary recomputed against all 488 master-plan IDs via structural check, canonical Python validator still pending CI. C14 remains unverified: prior zero-stock import CI 49669928793 and Security 49669928726 succeeded, but mapping/error/retry acceptance remains. Admin coupon search/filter/export commit ffc458c CI 49670354456 and Security 49670354739 succeeded; CP-04 versioning and other acceptance remain.
- Next executable: F05/F08 unpaid reservation and expiry stock authority; then C12/C13 onboarding restart/first-order browser coverage. Continue P0 safety before cosmetics. No production deployment or real payments.

## Owner-approved UI/UX standard (2026-12-16)

- Mandatory reference: [docs/UI_UX_DESIGN_STANDARD.md](docs/UI_UX_DESIGN_STANDARD.md), covering modern, readable icon-first (with labels), zh-HK, human-centred onboarding, all merchant/admin/public workflows and measurable acceptance. Linked from AGENTS, DeepSeek handoff and docs index. Apply incrementally to existing UX/PAGE-UX and P0–P2 rows; prioritize P0 safety and core workflows.
- Documentation only; no product code, generated assets, database, commercial policy, tracker status or production changes. No new local functional tests or physical-device verification. Exact-commit CI to be checked; existing functional handoff below remains current for implementation priorities.

## Wave 0 F25 verification + admin coupon tools (2026-12-15, latest)

- `7b07410` CI 49669269393 + Security 49669269558 **SUCCESS**; tracker `F25` promoted to **VERIFIED** (copy order number success + clipboard-denied manual fallback browser assertions).
- Commit `d0b9276` — zero-stock CSV import browser coverage; local `tests/browser.cjs` pass; Tallymint CI 49669928793 was in progress at check, Security 49669928726 success.
- Commit `ffc458c` — `feat: add admin coupon search, status filter and CSV export`: admin coupon list now has search, status filter, result count, CSV export (formula-safe, UTF-8 BOM), and clears filter/search on logout; `tests/p2_browser.cjs` verifies IGSHOP50 search, count, CSV download and content. Local p2 Chromium pass; CI pending.
- `9101039` docs commit Security 49670009631 success, Tallymint CI 49670009514 was in progress.
- Next: verify CI for `d0b9276` and `ffc458c`; promote `C14` / update `CP-04` status when green; continue remaining Wave 0 and Wave 1 (coupon version revision, backup/restore, legal pages).


## Wave 0 copy/import verification batch (2026-12-15, latest)

- `45eb120` CI 49668829518 + Security 49668829441 **SUCCESS**; tracker `F26` promoted to **VERIFIED** (dm reply preview/editing, custom templates, clipboard-denied manual copy fallback).
- Commit `7b07410` — `test: cover copy order number success and manual fallback`: p2 browser verifies copyOrderNumber writes exact order number, then with clipboard rejected opens 「請手動複製」 containing order number; local p2 Chromium pass; CI 49669269393 in progress / Security 49669269558 success.
- Commit `d0b9276` — `test: cover zero-stock product import for new merchants`: browser CSV import adds ZERO-1 with stock 0 and confirms stored stock=0; local full browser Chromium pass; CI pending.
- `2f3267f` CI 49668876514 + Security 49668876148 success. `b0f096f` Tallymint CI was still in progress at check despite Security success.
- Next: verify `7b07410`/`d0b9276` CI then promote `F25` and `C14` if fully accepted; continue Wave 0 remaining and Wave 1–4.


## Clipboard fallback E2E batch (2026-12-15, latest)

- Commit `45eb120` — `test: cover clipboard-denied manual copy fallback for order replies`: `tests/p2_browser.cjs` stubs `navigator.clipboard.writeText` to reject, clicks the order reply copy CTA, verifies the 「請手動複製」 dialog and that the textarea contains the rendered P2 Batch reply; local Chromium p2 browser flow passes.
- CI status at handoff: `c37409b` Tallymint CI 49667883166 + Security 49667883322 SUCCESS; `b0f096f` Security 49667803950 success, Tallymint CI 49667803909 still in progress (flaky launcher retry fix commit); `45eb120` Tallymint CI 49668829518 + Security 49668829441 queued.
- Next: verify `45eb120` CI and update F26 tracker to VERIFIED if green; then continue Wave 0 remaining (F01/F03/F04/F19/F22/F25/F27/F28/C11–C14/J12/PAGE-UX-08,13–17), Wave 1 backup/restore/coupon/legal gaps, Wave 2–4 UI/UX.


## Wave 0 F02 verification + CI flake fix (2026-12-15, latest)

- `6f69eee` Tallymint CI rerun **SUCCESS** (49666064671) after transient Windows `tests/local_smoke.py` WinError 10053 in the first run; Security 49666064620 success; test job was green throughout. Tracker `F02` promoted to **VERIFIED** citing `6f69eee`.
- Commit `b0f096f` — `test: retry transient launcher connection errors in smoke checks`: `tests/local_smoke.py` now retries transient connection/URLError for health/signup/demo GETs and admin login (HTTPError never retried); local `tests/local_smoke.py` all 6 checks pass. CI for `b0f096f` was in progress at handoff (CI 49667803909, Security 49667803950).
- Latest tracker validation passes; next continue Wave 0 remaining IDs (F01/F03/F04/F19/F22/F25–F28/C11–C14/J12/PAGE-UX-08,13–17) and Wave 1–4.


## Wave 0 quick-quantity verification batch (2026-12-15, latest)

- External/user confirmation plus GitHub check: `11984e8`, `8697e3d`, `7c355de` exact-commit Tallymint CI + Static Security Checks all SUCCESS (runs 49587624748/49587624800, 49587689456/49587689538, 49587748057/49587748160).
- Commit `6f69eee` — `test: assert negative and fractional cart quantities are rejected`: adds `tests/browser.cjs` assertions for `rangeUnderflow` (-1) and `stepMismatch` (1.5) in the 320px cart quantity dialog, alongside existing overstock/zero-removal assertions. Local Chromium `tests/browser.cjs` passed; `6f69eee` Static Security 49666064620 success and Tallymint CI 49666064671 was in progress at handoff.
- Next immediate action: verify `6f69eee` Tallymint CI success; if green promote tracker `F02` to VERIFIED citing `6f69eee` + CI, then continue Wave 0 items (F01/F03/F04/F19/F22/F25–F28/C11–C14/J12/PAGE-UX-08,13–17) and Wave 1 gaps.


## Admin settings split and CRM verification batch (2026-12-15, latest)

- Commit `c7588c9` — `test: cover customer archive and restore in browser flow; verify CRM-01`: `tests/p2_browser.cjs` now exercises CRM archive/restore dialogs; tracker `CRM-01` promoted to VERIFIED with exact-commit CI `1d9491a` (Tallymint CI 49585149354 success + Security 49585149365 success); tracker validator passes.
- Commit `11984e8` — `feat: split admin policy, payment and retention settings with scoped saves`: `web/admin.html` adds separate 政策設定／收款設定／資料保留 views and nav; each save validates and posts only its own policy section (no hidden-field overwrite); `locked()` clears policy/payment inputs and QR state; review subagent findings addressed; `tests/p2_browser.cjs` verifies retention save (90→95), navigation and isolation of the payments page.
- Local verification: `tests/p2_browser.cjs` Chromium pass (including CRM archive/restore and admin settings split); `tests/browser.cjs` earlier pass; JS `tests/specs.cjs` + `node test.cjs` 39 groups pass; Python full suite 268 OK (61 skipped); `validate_tracker.py` passes.
- CI snapshot: `de2af85`, `4b49e95`, `1d9491a`, `1d620ec`, `c95fd6a`/`0d11614` relevant runs succeeded on code commits; verify latest `11984e8` exact-commit CI + Security before promoting admin-setting IDs.
- Next executable work: check `11984e8` CI; continue remaining Wave 0 IDs and Wave 1 gaps (backup/restore admin UI, remaining policy/coupon versioning/quote gaps, terms/privacy Chinese localization needs approved wording), then Wave 2–4 from `task_queue.py`.


## Customer archive/restore batch (2026-12-15)

- Commit `1d9491a` — `feat: add explicit customer archive and restore with pending-order guard`: `core.js` adds `setCustomerArchived()` blocking archive when customer has hold/unpaid/paid orders; `ui.js crmDetail()` exposes explicit 封存客戶／恢復使用 actions with pending-order warning and safe dialogs; `server/customer_records.py` rejects archiving a customer linked to pending orders while allowing restore and terminal-history archive; PWA cache v15.
- Local verification: `node tests/specs.cjs` (customer archive/restore + stock reason + merge tests), `node test.cjs` 39 groups, `server` tests `test_customer_records test_app` 56 OK; `build_frontend.py` rebuilt.
- CI at time of writing: `4b49e95` Tallymint CI + Static Security **success**; `de2af85` Security success and Tallymint CI in progress; `1d9491a` Security success and Tallymint CI in progress. Check exact-commit CI before promoting any row.
- Next: verify `de2af85`/`1d9491a` CI; then either add order correction reason tests/UI evidence for F10/PAGE-UX-17, or pick next P0/P1 from `python task_queue.py`; remaining key gaps include admin policy/payment/retention split verification, backup/restore UI, terms/privacy Chinese localization, E10 actor/batch movement metadata, E21 order-linked movement/export detail.


## Latest autonomous batch (2026-12-15, continued)

- New commits on `main`:
  - `4b49e95` — `feat: require stock adjustment reasons and show movement history`: `core.js` `upsert(d,i,pro,stockReason)` now writes `盤點調整：<reason>` (legacy blank falls back to `盤點調整`); `ui.js edit()` requires a reason when existing stock changes, shows before→after/delta preview, and `detail()` shows the last 10 stock movements; `server/managed_validation.py` accepts exact `盤點調整` or `盤點調整：<1-80 chars>` and rejects arbitrary/control reasons; PWA cache bumped to v13.
  - `de2af85` — `feat: explain blocked order edits and preview amendment impact`: `core.js` adds `orderAmendmentBlockReason()`; `canAmendOrder()` delegates to it; `ui.js orderView()` shows specific blocked-edit reason/next step; amend dialog shows original→new total, difference and reserved-stock impact; PWA cache bumped to v14.
- Local verification for these commits: `node --check core.js`/`ui.js`, `node tests/specs.cjs` (includes new stock reason and order block assertions), `node test.cjs` (39 groups), Python `test_ledger` 12 tests OK; full `tests/browser.cjs` Chromium passed (desktop/tablet/mobile incl. 320px); `build_frontend.py` rebuilt bundles.
- CI snapshot: `4b49e95` Static Security success; Tallymint CI was still in progress; `de2af85` CI was not yet checked. `d17cac5`/`c99d48e` CI status was transitioning; verify latest exact-commit Actions before promoting tracker rows to VERIFIED.
- Next executable work: verify CI for `de2af85` and latest docs; then continue with Customer archive/restore explicit UI + pending-order guard evidence, admin policy/payment/retention split verification, admin backup/restore UI, legal terms/privacy Chinese localization, then Wave 0/2–4 tracker items chosen via `python task_queue.py`. Do not promote rows without exact-commit green CI.


> CI snapshot at handoff: `1599ec0` and `e02c8c1` both workflows succeeded; `aa20434` Tallymint CI failed because client merge validation still blocked terminal SKU edits (fixed in `f86e068`); `f86e068` Tallymint CI was still running and its Security check succeeded; `d17cac5` Security succeeded and Tallymint CI was still running. Next session must verify exact-commit CI for `f86e068`/latest main before promoting any row to VERIFIED.

## Continued merchant flexibility fixes (2026-12-15)

- `ca0fcfd` relaxed product edit rules so name corrections stay possible while reserved and terminal-order SKU revisions keep old order snapshots; `aa20434` updated `tests/specs.cjs`; `f86e068` removed the client merge guard that still blocked SKU edits on terminal orders while keeping pending-order variant locks.
- Local verification after `f86e068`: `node --check core.js`, `node tests/specs.cjs`, `node test.cjs` (39 groups) passed; `build_frontend.py` regenerated bundles. Verify exact-commit CI for `f86e068` next; earlier `1599ec0` and `e02c8c1` CI + Security passed.
- Next executable task: product stock adjustment reason + before/after preview; product movement history; order correction block reasons and amend impact preview; admin settings split.


## Ongoing Wave 0/1 merchant flexibility update (2026-12-15)

- Newest commit `1599ec0` (on top of `7d91333`): payment requests now store the payment-method snapshot at creation/confirm (old requests keep original payee even after admin changes); admin policy form has FPS/AlipayHK enable toggles and Trial product-limit field; landing shows plan product caps; Ultra shows a contact action; coupon quote async responses cannot overwrite a newly selected plan; product name edits are allowed even when reserved, SKU edits are allowed unless locked by an active hold/cart (old SKU retained in skuHistory for search), and terminal-order SKU history is no longer rejected by managed validation.
- PostgreSQL CI parity: experimental schema now includes/backs up shop_entitlement_snapshots, legal_consents, account_deletions and trial_records; entitlement/policy lookups fall back to DEFAULT_POLICY in PostgreSQL mode. Earlier `61e79a3` and `7d91333` Tallymint CI failed on PostgreSQL runtime/backup; fixes are in `1599ec0`.
- Tracker rows updated for J11, BIL-01, BIL-02, BIL-04, J01, J03, J05, J06, J07, J08, J16, K05, N27, G14, J21, C09, A11 (mostly IMPLEMENTED — TESTS PENDING pending exact-commit CI; N27/G14/C09/A11/BIL-02/J21 partial with residual gaps). Run `python validate_tracker.py` before editing.
- Verification on `1599ec0`: Python targeted suites passed; full local suite last run 268 OK (61 skipped); JS 39 groups; Chromium and P2 browser passed before final UI/admin edits; `build_frontend.py` done; `web/sw.js` v12. Exact-commit CI must be checked after push; do not mark VERIFIED until both workflows pass for the final SHA.
- Remaining gaps: admin policy/payment/retention split pages, admin backup/restore UI, Chinese terms/privacy, order correction workflows for paid/sent orders, stock adjustment reason field, Wave 0 remaining IDs, Wave 2-4, and Merchant Flexibility/UIUX audit classification.

## Wave 0/1 commercial policy and P0 acceptance update (2026-12-15)

- Branch/HEAD: main includes commits `04eca52` (mobile cart strip total + isolated browser fixture port), `61e79a3` (approved commercial policy, plans, payment settings, retention/backups and P0 acceptance), and `7d91333` (IGSHOP50 seed, versioned legal consents, append-only billing adjustments, PostgreSQL schema parity for new tables).
- Approved policy now stored versioned in DB: 14-day trial from registration with read-only/export after expiry; plans Pro HK$29 / 300 products, Max HK$59 / 500 products, Ultra contact-sales/unlimited; 31-day billing period; 90-day account-deletion retention with hourly/daily purge worker; 30-day encrypted backup retention; pricing_approved true; admin-editable plans, prices, retention and FPS/AlipayHK payment settings (number/URL/QR). Starter removed from new flows while legacy plan data and deadlines remain intact.
- P0 acceptance added: `-1` unlimited sentinel respected in server document checks and `core.js`; per-shop `shop_entitlement_snapshots` preserve legacy merchants (old Pro 2000 stays 2000 across later policy changes); account deletion is soft-delete + 90-day purge of shop, image and proof files; backups prune at 30 days; billing requests reject disabled/unconfigured payment methods lacking ref/QR; coupon campaigns separate `max_shops`, `max_uses`, `per_shop_limit` and `cycle_limit`; old quotes/receipts/grants keep immutable snapshots after admin price changes; browser fixtures require their own spawned server's ready-file handshake; IGSHOP50 (50% off, 50 shops, 50 uses, 3 cycles) seeded for admin release.
- Local verification: 268 Python tests passed (61 skipped PostgreSQL-only locally); `node test.cjs` 39 groups; `merchant_ui`, `specs`, `landing`, `track`, `browser` Chromium and `p2_browser` passed with `.venv` Python, Git OpenSSL and `TALLY_TEST_PORT=8899`. `build_frontend.py` regenerated `Tallymint.html`/`web/index.html`; PWA cache version `tmshop-cloud-v12`.
- Known CI note: exact commit `61e79a3` Tallymint CI failed in PostgreSQL runtime tests because new tables were absent from the experimental PostgreSQL schema; `7d91333` adds them. Exact-commit CI for `7d91333` must be verified before marking those rows VERIFIED. Production remains NO-GO; real SMTP, physical devices and staging remain unverified.
- Next work: Wave 0 remaining (F01-F04, F19, F22, F25-F28, C11-C14, J12, PAGE-UX-08/13-17), Wave 1B admin backup/restore UI, Wave 2 A-G, Wave 3 I/L/O/N, Wave 4 UI/UX 92, then Tracker/TEST_REPORT/HANDOFF updates.


## Continuous development — billing proof input guard (2026-12-15)

- Starting exact main `2c42f8bd5bfb5be24a55b5426d57e4261945a72c`: [Tallymint CI 49563658374](https://github.com/Kylekk29/Tallymint/actions/runs/49563658374) and [Static Security 49563658503](https://github.com/Kylekk29/Tallymint/actions/runs/49563658503) completed successfully.
- J12 / BIL-04: reject malformed/non-string payment request IDs before decoding proof or querying SQLite. Added WSGI regression for malformed JSON IDs, unknown/cross-shop IDs, unchanged proof/request and valid retry. Isolated Python/SQLite guard reproduction: 4 tests PASS; full WSGI and browser tests NOT RUN locally; exact new commit CI required. Both IDs remain TESTS PENDING. No frontend sources/assets changed.
- Linux tool sandbox has no checkout, no access to the Windows F: drive, and direct GitHub DNS resolution fails. Existing local F03/app/demo changes remain untouched and must be inspected before merging local work. Next: J12 real image decoding/retention and merchant browser retry acceptance; resume F03 on the actual local checkout. No policy, database or production changes. Production NO-GO.

## Agent execution update (2026-12-15)

- Repository-level [AGENTS.md](AGENTS.md) and expanded [DEEPSEEK_HANDOFF.md](docs/archive/DEEPSEEK_HANDOFF.md) define incremental execution of the existing plan (all 270 original P0–P2 and relevant technical/UI rows; P3 excluded). No duplicate tracker or product rewrite.
- `python task_queue.py --ids F03 F01 F02 F04 F19 F22 C12 J12` prints precise rows; `python task_queue.py --group original --priority P0 --limit 12` selects bounded work from the canonical register. Continue P1/P2 and technical/micro/page groups. The queue is read-only and does not infer dependencies or verify functionality.
- Previous local agent report (not independently inspected): ui.js has a small uncommitted F03 change; server/app.py and server/demo.py have unrelated dirty edits. Check current local diff, preserve them, and do not stage unrelated work. Missing Chromium needs environment setup using the CI-pinned Playwright version, not abandonment of all tasks.
- Checked remote baseline `7186b24dc279ef595595a668c9cad2163e8c3974`: CI 49558341872 and Security 49558341669 both succeeded. Tracker: 4/270 original VERIFIED, 12 pending, 50 partial, 203 not reviewed, 1 blocked. F27/F28 remain partial at that baseline despite successful individual scenarios.
- New queue helper syntax and sample filtering were exercised locally using synthetic validator fixtures; repository-integrated tests added to tests/test_tracker.py await exact-commit CI. No merchant application code changed, no local Windows files accessed, and no task statuses promoted. Production NO-GO.

## Latest handoff — merchant checkout, orders and owner guide

- Product baseline `d2a92722ce063cf8dbb5f0af09f4184593f1a26d` on `main`. Workbench opens original records directly; narrow checkout exposes both the basket and direct checkout; confirmed orders offer order number, reply preview and next sale. Order filters are inclusive Hong Kong dates with 25 rows per page.
- SQLite `onboarding_progress` is created on app start. Owner tutorial actions are revision-checked. Checklist uses committed shop records. No trial activation or billing data is changed by the guide. Existing SQLite data and old backups need no conversion.
- Settings subscription has three entries (pay/renew, redeem, history). Private proof, receipts and review remain under their linked records. The admin list pages the existing response capped at 1,000 shops. Public pricing is still unapproved.
- Chromium demonstrated that a lost HK$1 sale response, including reload, can be reconciled to the original order, with one payment only. Owner skip/reload/resume and Windows/Linux Launcher were exercised. Chromium/WebKit simulated layouts are not physical mobile or Safari verification.
- Use `python validate_tracker.py` for 488 IDs, or `--check-actions` to check historical VERIFIED run references. Key follow-up IDs: `F01` real devices, `F22` large order lists/date filters, `C12` onboarding restore and cross-device UI, `J12` merchant-browser upload/retry. Retain per-ID acceptance in the tracker. Production remains NO-GO.

## Continuous development — Batch A (2026-12-15)

- Starting remote main `3b3816435269d49dde54177ae40cac284661e762`: Tallymint CI [49551752346](https://github.com/Kylekk29/Tallymint/actions/runs/49551752346) failed on the Linux cookie assertion and a missing Settings action. Windows launcher was cancelled by the matrix.
- Launcher smoke now parses attributes and checks local TLS, HTTP upstream with an external HTTPS Origin, explicit plain LAN HTTP, simulated private Codespaces forwarding, and production refusal of development HTTP. These cases passed on the local Windows checkout. No live Nginx staging or live Codespace was used.
- Restored the Settings entry for cloud image usage. The prior browser run reached that missing entry after passing sign-up, verification and email preferences.
- Production release remains NO-GO.

## Start here

- [Documentation index](docs/README.md) groups merchant, operations, engineering and test references. [DeepSeek handoff](docs/archive/DEEPSEEK_HANDOFF.md) gives the full scope, acceptance criteria, and do-not-rebuild list.
- [Master plan](Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) defines requirements. [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md) records per-ID status and evidence. [Release acceptance](docs/V1_RELEASE_ACCEPTANCE.md) controls release.
- `python main.py --temporary` runs an isolated local HTTPS test server. The Windows virtual environment entry point is `.venv\Scripts\python.exe`. Use only fictional records. See [deployment and local configuration](docs/VPS.md) for explicit development LAN/proxy modes.
- Edit `page.html`, `core.js`, and `ui.js` as needed. Run `python build_frontend.py`. Merchant navigation is in `ui.js`, admin is in `web/admin.html`, and public landing is in `web/landing.html`.
- Keep hosted commercial policy, Coupon, Service Redemption, billing and Demo flows on their current code paths. Current public trials run 14 days from registration; verification gates use. Older saved deadlines stay in place. Experimental PostgreSQL remains outside production scope. Approved payment facts and release gates are in the [operator runbook](docs/VPS.md).
- Historical handoffs and earlier estimates are available through the repository history for `HANDOFF.md`. Current release and testing evidence is in [CHANGELOG](docs/CHANGELOG.md) and [TEST_REPORT](docs/TEST_REPORT.md).

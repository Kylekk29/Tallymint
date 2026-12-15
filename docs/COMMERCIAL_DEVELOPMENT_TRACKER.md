# Tallymint — Commercial Development Tracker (v2.1, P0–P2)

此表逐項列出規格文件全部 **488** 個 ID（270 個 P0–P2 原始 ID、7 個 P3 暫緩 ID、119 個補充技術 ID、64 個 UI/UX 微項、28 組逐頁 UI/UX 要求）。
狀態只基於實際修改、測試及證據；未逐項核對者保持 `NOT REVIEWED`，唔會因為功能大致存在而標完成。

- 原始 P0–P2：270（P0 = 65, P1 = 114, P2 = 91）
- 補充技術：119（另 BIL-09、OPS-05 按規格列 P3 暫緩）
- UI/UX 微項：64；逐頁要求：28
- P3 暫緩（原始）：7

## 狀態統計（本輪結束）

| 狀態 | 數量 |
|---|---|
| NOT REVIEWED | 453 |
| PARTIALLY IMPLEMENTED | 17 |
| IMPLEMENTED — TESTS PENDING | 9 |
| DEFERRED P3 | 7 |
| VERIFIED | 2 |

## 本輪已修改／已驗證 IDs

A06, C16, J01, J02, J03, J04, J05, J06, J07, J08, J20, J21, J22, K12, CP-01, CP-02, CP-03, CP-04, CP-05, CP-06, RD-01, RD-02, RD-03, RD-04, RD-05, RD-06, PAGE-UX-23, PAGE-UX-24

## 核對後 commit 及 CI 證據（2026-12-15）

- Code commit: `fb64011` (feat: add versioned commercial policy, coupon and redemption codes)
- Tallymint CI: [49540485679](https://github.com/Kylekk29/Tallymint/actions/runs/49540485679) — completed / success（exact commit `fb64011`）
- Static Security Checks: [49540485651](https://github.com/Kylekk29/Tallymint/actions/runs/49540485651) — completed / success（exact commit `fb64011`）
- 本機測試證據見 `docs/TEST_REPORT.md`。此後只更新文件嘅 commit 唔會改動上述程式碼；最新 main 的 CI 狀態須另行核對。
- 進度如實統計（原始 270 項 P0–P2）：**VERIFIED 1（J02）、IMPLEMENTED — TESTS PENDING 1（K12，後端測試及 exact-commit CI 已過，admin UI 未做新瀏覽器驗收）、PARTIALLY IMPLEMENTED 12（A06, C16, J01, J03–J08, J20–J22）、NOT REVIEWED 256**。P0 65 項中 11 項有本輪證據，P1 114 項中 3 項有本輪證據，P2 91 項未開始逐項核對。

## Engineering Register

| Task ID | Priority | Requirement | Current implementation | Actual gap | Dependencies | Modified files | Database changes | Security considerations | Test cases | Test results | Commit SHA | GitHub Actions | Remaining issues | Acceptance status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A01 | P1 | 統一 Logo、Favicon、PWA Icon、Windows Icon — 建立獲批准品牌資產及各尺寸版本，由 canonical generator 管理；核對桌面、瀏覽器標籤、PWA 安裝、Windows 捷徑及高 DPI 圖示一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A02 | P1 | 改善 Landing Page 視覺層次及留白 — 保留現有配色，按定位、痛點、工作流程、Demo、定價、FAQ、聯絡重排；320px、768px、1366px 無擠壓、橫向溢出或多個競爭主按鈕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A03 | P1 | 首屏直接展示真實產品介面 — 使用同版本真介面假資料截圖，標示示範、提供 alt 及響應式尺寸；不得以未實作 mockup 作上線宣傳。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A04 | P1 | 清楚介紹適合邊類商戶 — 文案明確香港 IG、WhatsApp、市集共用現貨小店及非建站平台；訪談店主可正確復述定位。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A05 | P1 | 加入 IG／WhatsApp／市集營運情境 — 展示最後一件、直接開單、獨立留貨及複製回覆；不得暗示讀取私訊或自動同步外部訂單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A06 | P0 | 獨立 Pricing 區域及優惠條款 — 正式價格、試用、期限、續費及限制從 server policy 讀取；未批准顯示待定，測 14 日、新舊政策及 API 失敗 fallback。 | commercial_policy.py、/api/signup/options、web/landing.html | Admin/email/docs 及已批准價格政策未完成 | — | server/commercial_policy.py; server/app.py; web/landing.html; ui.js | 新增 commercial_policy_versions/state；政策版本 2026-12-15.1 | 只影響新註冊；價格標示為未批准測試價；API 失敗用預設值 | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | Admin/email/docs 及已批准價格政策未完成 | PARTIALLY IMPLEMENTED |
| A07 | P1 | 突出免費試玩及申請試用按鈕 — 手機首屏主要 CTA 至 Demo、次要試用及登入；SMTP 未就緒或註冊關閉時顯示合理替代，無死鏈。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A08 | P1 | 完善 FAQ — 覆蓋適用商戶、付款非代收、留貨、到期、資料匯出、私隱、客服及退款政策；未批准條款不可承諾。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A09 | P0 | 加入正式客服及聯絡資料 — 由 Kyle 提供真實電郵、支援時段及聯絡方式；驗證連結及實際收件；不得虛構地址或公開私人資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A10 | P1 | 加入 Instagram、社交媒體及文件連結 — 只加入已批准有效 URL，外連安全屬性及可辨識文字；未有資料隱藏而非空連結。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A11 | P0 | 完善繁體中文私隱政策及使用條款 — 列營運者、用途、保留、匯出、刪除、收款與試用規則；版本化同意記錄入 DB；由 Kyle 審批，不當成法律合規認證。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A12 | P1 | Open Graph 社交分享圖片 — 加入真介面假資料分享圖、title、description、canonical URL；檢查手機分享裁切及無私人資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A13 | P2 | SEO title、description、sitemap — 公開頁設定 zh-Hant-HK、canonical、sitemap 及 robots；admin、私頁、demo session noindex；檢查公開 URL 與 404。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A14 | P1 | 404、500、503 專用錯誤頁 — 維持正確 HTTP status，提供返回首頁／重試／支援；不得顯示 stack trace、secret 或未知交易成功提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A15 | P2 | 網站服務狀態頁 — 從健康檢查及 DB 持久事件提供可用、維護、事故狀態；不曝露內部 IP、版本漏洞及客戶資料；假故障演練。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A16 | P2 | 產品更新紀錄 Changelog — 版本、日期及實際發佈功能清楚區分計劃；由已驗收 release 產生，連結有效且可手機閱讀。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A17 | P2 | 已獲同意嘅真實商戶案例 — 資料庫記錄同意版本及撤回；內容、Logo、節省時間以實測及批准為準；無案例先隱藏區域。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| A18 | P1 | 手機版導覽及頁尾排版改善 — 觸控區、safe area、長文字、政策連結、登入及 CTA 可達；真機 iPhone/Android/iPad 驗收。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B01 | P1 | 所有 Demo 頁面顯示示範模式標記 — 共用 layout 固定示範提示及退出；所有路由包括詳情和設定均顯示，截圖及分享不誤認正式店。 | 示範模式 banner 固定顯示「示範店｜請勿輸入真實客戶資料」、重設/申請試用/退出；所有視圖屬同一 SPA 共用 render；伺服器 demo cookie 隔離 | 本機測試通過；逐頁截圖/真機未驗 | — | ui.js; server/demo.py; server/app.py | demo_sessions/demo_operations/demo_events | 示範 banner 及退出；demo cookie 不能存取正式 API | server/test_demo.py; browser demo 回歸待跑 | 本機測試通過；逐頁截圖/真機未驗 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機測試通過；逐頁截圖/真機未驗 | PARTIALLY IMPLEMENTED |
| B02 | P1 | 明確提示不得輸入真實客戶資料 — 初次進入及敏感欄位提示只用假資料；限制輸入與保留時間，測清除與到期，不收集真付款資料。 | 示範 banner 明確提示請勿輸入真實客戶資料；server 只存虛構 demo DB、TTL 24h、額度/大小限制；不收集真付款資料 | 本機通過；欄位級 PII warning 與清除提示待加強 | — | ui.js; server/demo.py | demo_sessions | demo DB 與正式 DB 分離；無公開 URL | test_quota_limits_and_no_external_side_effects; test_session_persists... | 本機通過；欄位級 PII warning 與清除提示待加強 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；欄位級 PII warning 與清除提示待加強 | PARTIALLY IMPLEMENTED |
| B03 | P1 | 部分 SVG 商品插畫換成真實感商品圖片 — 使用有使用權或自製假商品圖，持久化儲存、壓縮、alt、縮圖及錯誤替代；無熱連結依賴或真客戶圖。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B04 | P2 | 不同商戶常見營運情境 — 版本化 seed：服飾規格、手作限量、市集共用貨、待交付；每個 seed 有獨立 DB session，能 reset 並測試。 | 版本化 seed demo-v1：47 個商品規格、14 張假訂單（留貨/待付款/已付款待寄/已寄出/退款/取消/過期）、下架及零庫存、最後一件 DEMO-LAST-1、假客戶分組 | 本機通過；多 seed 情境切換未做 | — | server/demo.py; ui.js | demo_sessions.seed_version | 全部虛構資料；不引用真商戶 | test_session_persists...; test_concurrent_updates... | 本機通過；多 seed 情境切換未做 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；多 seed 情境切換未做 | PARTIALLY IMPLEMENTED |
| B05 | P1 | 60 秒互動導覽 — 引導查貨、開單、留貨、複製回覆；可跳過重播、進度入 DB；真機不遮擋操作，60 秒只是示範目標。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B06 | P1 | 一鍵重設示範店資料 — 鎖內只重設當前 demo session，核對 seed 版本、清理舊 receipts，重試冪等；其他訪客及正式店不受影響。 | 一鍵重設只重設當前 demo session：交易內換新 seed、revision+1、清空 operations/events、extends TTL；其他訪客不受影響 | 本機通過；瀏覽器 reset UI 回歸待跑 | — | server/demo.py; server/app.py; ui.js | demo_operations/demo_events 清除 | owner cookie 綁定；rate limit；transaction | test_reset_only_current_session_events_and_expiry_cleanup | 本機通過；瀏覽器 reset UI 回歸待跑 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；瀏覽器 reset UI 回歸待跑 | IMPLEMENTED — TESTS PENDING |
| B07 | P1 | 示範直接開單及獨立留貨 — 兩路使用相同核心驗證，留貨無需付款；最後一件可售歸零，取消/轉單後數量正確。 | 直接開單/留貨沿用正式 UI + client validateMergedShop；server PUT 以 managed_validation.validate 驗證及 revision/operation 冪等；DEMO-LAST-1 最後一件可售歸零 | 本機通過；瀏覽器完整下單流程待跑 | — | ui.js; server/demo.py; server/app.py | demo_sessions.revision; demo_operations | writer lock、stale conflict、同名/庫存驗證 | test_concurrent_updates_and_last_unit_hold_stays_consistent | 本機通過；瀏覽器完整下單流程待跑 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；瀏覽器完整下單流程待跑 | PARTIALLY IMPLEMENTED |
| B08 | P1 | 示範商品匯入及客戶歷史 — 提供假 CSV 與假客戶，驗證 mapping、預覽及直接開原單；不得接觸真商戶 CRM。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B09 | P2 | 示範訂單修改、折扣及退款 — 只展示已驗收旗標功能；驗證假成交快照、調整、退款與退貨互相獨立，無真金流。 | seed 含已付款待寄/已寄出/退款假訂單；示範沿用已驗證的折扣/退款/退貨核心驗證；無真金流 | 未逐項以 demo 走折扣/退款 UI 驗收 | — | server/demo.py; ui.js | — | 只展示已驗收旗標功能；demo DB 隔離 | seed validated by managed_validation; browser not yet | 未逐項以 demo 走折扣/退款 UI 驗收 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 未逐項以 demo 走折扣/退款 UI 驗收 | PARTIALLY IMPLEMENTED |
| B10 | P1 | 示範完成後自然引導申請試用 — 成功頁提供註冊及自願聯絡 CTA，明示 Demo 資料不搬入正式店；Demo 完成事件持久化去重。 | 示範 banner 提供「申請試用」CTA；demo events API 記錄 start/completed 去重；明示不搬入正式店舖 | 完成事件自動觸發及 CTA 完成後引導待完善 | — | ui.js; server/demo.py; server/app.py | demo_events | 匿名 event 不含 PII/跨站 fingerprint | test_reset_only... events dedupe | 完成事件自動觸發及 CTA 完成後引導待完善 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 完成事件自動觸發及 CTA 完成後引導待完善 | PARTIALLY IMPLEMENTED |
| B11 | P0 | Demo 無法發送真實訊息或觸發收款 — server demo identity 禁 SMTP、實收、物流、正式查單、外部寫入；直接 API 攻擊亦被拒，測負面案例。 | server demo identity 只操作獨立 demo.sqlite3；無 SMTP/付款/物流/公開查單/外部寫入程式路徑；demo cookie 對 /api/shop、/api/entitlement、/api/billing、/api/admin 均被拒 | 本機通過；exact-commit CI 待核對 | — | server/demo.py; server/app.py | 獨立 demo DB | demo cookie 獨立；無外部副作用 | test_session_persists...; test_quota...mail.assert_not_called + main tables 0 | 本機通過；exact-commit CI 待核對 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；exact-commit CI 待核對 | VERIFIED |
| B12 | P2 | 記錄匿名 Demo 使用及完成事件 — DB event_id、session、step、timestamp、去重及保留政策；不可收訊息內容、聯絡資料或跨站 fingerprint。 | demo_events(session_hash, step UNIQUE) 持久匿名事件；API 限 allowlist step，同 session 每 step 去重；UI 記錄 start/copy_reply/order | 本機通過；保留政策清理隨 session TTL；UI 事件未全部接入 | — | server/demo.py; server/app.py; ui.js | demo_events | 不收集訊息內容/聯絡資料/跨站 fingerprint | test_reset_only... | 本機通過；保留政策清理隨 session TTL；UI 事件未全部接入 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；保留政策清理隨 session TTL；UI 事件未全部接入 | PARTIALLY IMPLEMENTED |
| B13 | P2 | 聯盟專屬 Demo 連結 — 同意後提供 campaign link 到同一 Demo，來源獨立於碼；隔離與匿名統計，無授權或優惠副作用。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B14 | P2 | 獨立 Demo 子域名 — 如獲批准，DNS/TLS、精確 origin、獨立 cookie scope 與 DB；先 staging，未批准保持 /demo，不宣稱已上線。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| B15 | P0 | Demo 與正式店舖資料完全隔離 — 專用 DB、schema/seed、session quota/TTL、獨立資產；重啟保持未到期資料、跨 session/tenant 請求拒絕、過期清理。 | 專用 DATA/demo/demo.sqlite3、獨立 __Host-tallymint-demo cookie、每訪客 session、seed version、revision/operation 冪等、TTL 24h、容量 200、有效期限/清理、reset 隔離、重啟保留 | 本機通過；exact-commit CI 及瀏覽器待跑 | — | server/demo.py; server/app.py; server/expiry.py | demo_sessions/demo_operations/demo_events 獨立 DB | 正式 DB 零 demo 表；跨 session 寫入僅靠 cookie；transaction lock | server/test_demo.py 4 tests | 本機通過；exact-commit CI 及瀏覽器待跑 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；exact-commit CI 及瀏覽器待跑 | VERIFIED |
| C01 | P1 | 縮短註冊表格 — 核心必填店名、電郵、密碼及條款；其他按需要後置；驗證失敗保留非敏感欄位，測新手獨立完成。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C02 | P1 | 支援中文及英文店舖名稱 — 沿用 NFKC/casefold/空白規則與唯一 URL，Unicode 顯示、舊同名不合併；並行同名及改名測試。 | NFKC/casefold 名稱唯一沿用；店舖 URL 支援 2-40 字元拉丁名（例：「kk」→ /shop/kk；同名拒絕、同名不同 slug 後綴）；舊店 URL 不變 | 本機通過；中文店名仍用隨機識別碼（規格允許） | — | server/app.py; server/test_shop_slug.py; server/backup.py; server/commercial_codes.py; ui.js; web/admin.html | — | 名稱正規化唯一；保留舊 URL | test_shop_slug.py 全部；新增 kk/kk! 測試 | 本機通過；中文店名仍用隨機識別碼（規格允許） | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；中文店名仍用隨機識別碼（規格允許） | PARTIALLY IMPLEMENTED |
| C03 | P2 | 手機號碼及 IG Link 選填 — 最少收集、格式與安全 URL 驗證、目的說明；留空可註冊，編輯及匯出受權限控制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C04 | P1 | 改善重複店名錯誤提示 — 顯示可更改店名的下一步；不透露其他店資料；並行競爭 server 拒絕後保留表單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C05 | P1 | 密碼顯示／隱藏按鈕 — 可鍵盤操作、有 aria-label、預設隱藏、不將密碼寫 log 或 DB 明文；測 iOS/Android。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C06 | P1 | 密碼管理器及 Autofill 相容性 — 設正確 autocomplete、input type、標籤及 Enter 行為；註冊/登入/重設均測，不妨礙貼上。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C07 | P1 | 電郵打錯後安全更正 — 未驗證帳戶經授權更正，撤銷舊 token、重新送信、重新核對 trial claim；已驗證更改需重驗身分及新信箱。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C08 | P1 | 驗證電郵重寄倒數及狀態 — server 限流、過期和失敗提示，SMTP 失敗不使舊有效 link 作廢；倒數 UI 不作權威。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C09 | P0 | 登記條款自然香港繁中 — 本地化 Terms/Privacy 同意，DB 記錄版本/時間；同意服務條款不等於推廣同意，測兩者獨立。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C10 | P0 | 推廣電郵同必要帳戶通知分開 — 沿用獨立 opt-in，預設 off，可撤回，必要驗證及重設不受影響；DB preference、測取消與還原。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C11 | P1 | 初次使用 Spotlight Tutorial — 聚焦真按鈕，遮罩不阻鍵盤、縮放、手機 safe area；練習不寫正式帳簿，測每一步。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C12 | P1 | 教學可跳過、恢復及重新播放 — DB 保存版本、完成步驟及跳過狀態；跨裝置恢復，重新播放不重複建立商品或訂單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C13 | P1 | 店舖設定完成進度 — 用 DB 實際設定/操作計算，顯示下一步；不可將完成教學當付費或正式 trial 激活。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C14 | P1 | 新店主專用 CSV 匯入引導 — 提供範本、欄位 mapping、零庫存、預覽及錯誤行；同一次提交不得重複加貨。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C15 | P2 | 練習訂單模式 — 隔離 practice DB/session，清楚練習標記及重設；真店帳簿、庫存及 KPI 不受影響。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C16 | P0 | 完成設定後正式啟動試用 — 待 Kyle 確認 activation 規則/截止；DB policy、start/end 一次性，14×24h 或批准定義，舊 60 日不縮短。 | 新註冊於電郵驗證後以 14 日 policy 計算 until；保留舊 60 日 | activation 規則及截止日待 Kyle 確認 | — | server/app.py; server/trials.py; server/commercial_policy.py | trial_records(user, started, until, policy_version, source) | 啟用條件仍為電郵驗證；待批准 activation deadline 政策 | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | activation 規則及截止日待 Kyle 確認 | PARTIALLY IMPLEMENTED |
| C17 | P1 | 創辦人開店支援入口 — 設定頁提供已批准支援方式，自願聯絡及 case DB；不要求密碼、不自動代登入，記錄設定工時。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| C18 | P2 | Passkey 登入 — 先驗 TOTP，按 WebAuthn RP ID/origin/challenge 持久化、counter、復原及撤銷設計；測 replay 與多裝置，不降低現有 MFA。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D01 | P1 | 待付款訂單集中顯示 — 由已保存應收及實收計算、按到期/建立時間排序；點入原單，付款後跨裝置同步移除。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D02 | P1 | 即將到期留貨 — 使用 server deadline 及 HKT 顯示，門檻可配置；到期 worker/reload/取消後一致，無重覆回補。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D03 | P1 | 已付款待交付 — 只列合法待寄件/自取、預訂配齊規則；狀態轉移後移除，金流不受交付重試影響。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D04 | P2 | 今日交收安排 — 持久化交收時段、地點及 HKT 日期，僅有權限者看詳細資料；過期未完成清楚標示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D05 | P1 | 低庫存及缺貨提醒 — 按 SKU 可售/實物與低庫存門檻清楚定義；下架不當補貨提醒，零庫存可篩選。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D06 | P2 | 訂金尾數待收 — 沿用付款 events，列累計已收及欠款；部分退款/取消後重算，不與全額待付款重複計數。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D07 | P2 | 延遲到貨預訂 — 基於既有預訂批次 ETA 及實收分配；顯示延期/未到齊，不能當現貨。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D08 | P1 | 每項提醒直接開啟相關訂單 — 使用穩定 order ID、權限檢查、返回保留 filter/scroll；封存或已不存在安全提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D09 | P1 | 重要程度及到期時間排序 — 逾期/即將到期優先、同時間穩定排序；時區及空 deadline 邊界測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D10 | P2 | 今日、未來七日、全部待辦篩選 — HKT 首尾界線、無日期分類、結果數；畫面與原單狀態一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D11 | P1 | 快速開單及查貨入口 — 首頁主要按鈕直達既有流程，唯讀只見查貨；返回不丟失合法草稿。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D12 | P0 | 異常交易及同步失敗提醒 — 由持久 receipts/jobs 判斷未知結果；先查原提交而非重開單，錯誤恢復後移除；不顯示假成功。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D13 | P1 | 店主同員工顯示不同工作內容 — 由 server role projection 決定資料；唯讀無金流/客戶敏感資料，跨店切換清除舊畫面。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| D14 | P2 | 全部工作完成後空狀態 — 顯示已處理晒及下一步，與載入/網絡失敗分開；零計數真實，不以空白代表完成。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E01 | P2 | 商品分類及自訂標籤 — 持久 shop-scoped category/tag ID、改名/封存及多選篩選；不改歷史 SKU，跨店拒絕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E02 | P2 | 商品主圖及多張圖片 — DB 管理圖片關聯、排序與主圖；依核准 blob 政策持久化，權限、容量、刪除/還原一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E03 | P2 | 相片排序、裁剪及壓縮 — 上載前預覽、方向、裁剪、壓縮，保存合法格式與 hash；測取消、超限、失敗、手機 HEIC 可理解備案。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E04 | P1 | 複製商品並建立新 SKU — 複製可選欄位，不複製庫存異動、舊成交或唯一 SKU；預設新現貨需確認，server 防重。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E05 | P2 | 商品規格批量生成 — 組合規格預覽、SKU 唯一、數量限制、價格/成本可分別調整；原子提交且可取消未確認預覽。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E06 | P2 | 批量修改售價及成本 — 核對已有批量改價；預覽原新值、所選範圍、權限、整數分，歷史成交/成本快照保持不變。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E07 | P1 | 批量上下架 — 驗收已有搜尋結果批量操作；下架禁止新單、保留原單及庫存，重上架不重建 SKU。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E08 | P2 | 批量增加庫存及到貨 — 指定批次及原因、增量/覆蓋分開，writer lock 與每 SKU movement；重試不重複入庫。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E09 | P2 | 獨立盤點模式 — DB 盤點 session、預期/實數、差異、草稿/確認；並行交易後需重新核對，允許 0。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E10 | P2 | 盤點差異及調整原因 — 原子記錄 before/after/delta、actor、reason、batch；不可將已預留量靜默降至非法，歷史可追查。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E11 | P0 | 防止 CSV 批次誤重複入庫 — 同 operation 冪等，跨裝置相同 hash/批次發警告並要求確認真正新批次；並行、response loss、再次上載測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E12 | P1 | 商品 CSV 錯誤行下載 — 列原行號、欄位、原因及可修正值；CSV formula injection 防護，不含其他店資料，錯誤不套用。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E13 | P2 | Excel .xlsx 直接匯入 — 安全解析大小、列欄、壓縮比、公式快取及資料類型；不執行巨集，沿用 CSV mapping/preview 及原子提交。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E14 | P1 | 常用商品及最近使用商品 — 按店/使用者持久化偏好及已確認操作，去除下架；不根據 RAM-only 歷史，權限及跨裝置驗收。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E15 | P1 | SKU、條碼、規格及名稱綜合搜尋 — 核對已有搜尋，多詞、中文、大小寫及精確 SKU；清除、結果數、空狀態與大量資料效能。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E16 | P2 | 掃描條碼兼容 iPhone Safari — 能力偵測、相機授權與停止、可用的安全解碼 fallback 或手輸；真機測拒絕/無相機。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E17 | P2 | 商品排序：庫存、售價、更新日期 — 穩定排序、缺值明確、篩選相容，按 DB/持久文件真值；手機保留排序狀態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E18 | P1 | 缺貨商品快速篩選 — 以可售零明確定義，區分下架及實物零；顯示結果數與重設，不容許缺貨開新單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E19 | P2 | 供應商資料管理 — 店舖隔離供應商 ID、聯絡與貨品關聯、封存、CSV 權限；不將舊歷史重寫。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E20 | P2 | 簡易補貨建議 — 依可售、低庫存及可驗證銷量，說明計算期及未知資料；不自動採購或虛構預測。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E21 | P1 | 商品庫存異動歷史 — 按 SKU 顯示 immutable movement、時間、原因、結餘、原單；對帳與匯出一致，成本受角色限制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F01 | P1 | 快速開單所需步驟最少化 — 測搜尋→選規格→結帳→保存的點擊及時間；合併重複步驟，保留必要收款/風險確認。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F02 | P1 | 商品數量直接輸入及快速增減 — 驗收已有 +/- 與數字鍵盤；可從超限逐步減回、0 移除需明確，非法小數/負數拒絕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F03 | P1 | 購物籃持續顯示總金額及數量 — 跨頁顯示數量及整數分合計，運費/折扣明細；server quote 為準，失效 SKU 提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F04 | P1 | 清楚分開直接開單及留貨 — 兩種 CTA 與說明一致；直接單無需先留貨，兩路使用同一庫存權威與保存回執。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F05 | P0 | 留貨毋須付款 — 測未付款建立留貨，實物不減、可售減、金流不變；角色和直接 API 均守規則。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F06 | P1 | 留貨日期及時間自訂 — HKT 日期時間選擇、server UTC 驗證未來期限及核准上限；顯示確切到期、跨日測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F07 | P2 | 延長留貨期限 — 僅合法未到期狀態、理由與新期限、權限、原子 revision；與 expiry/取消競爭測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F08 | P0 | 留貨到期後重新確認有貨 — 到期原子釋放；重新留貨須按最新可售建立，不能復活已售 SKU，並行拒超賣。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F09 | P1 | 留貨轉正式訂單毋須重新輸入 — 保原 ID/明細/歷史，付款狀態按實際確認，分配不重扣；重試及到期競爭測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F10 | P1 | 訂單數量、規格及運費修改 — 核對已有未收款改單，顯示差額與庫存影響，原價歷史與 revision；已收款等未驗路線拒絕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F11 | P2 | 已付款訂單差額調整及對帳 — 以追加修訂及補款/退款 events 處理，不覆寫原帳；限額、原因、對帳與退貨獨立，待政策核准。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F12 | P2 | 固定金額及百分比折扣 — 沿用整數分及 basis points、最大餘數分攤、server quote、快照及權限；測邊界、退款、舊單及 flag。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F13 | P2 | 訂金、尾數及分次付款 — 沿用 gated payment events，實收/欠款、reference 防重、禁止超收或未收清交付，跨月報表和還原。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F14 | P2 | 付款記錄沖銷及更正 — 新增補償 event 連原款、具名 actor/原因、原金額不改；拒重複沖銷、核對現金與權限。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F15 | P2 | 部分取消 — 按行/數量修訂、釋放未交付分配，已收款需獨立退款；預訂批次、已交付限制及重試測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F16 | P2 | 部分退款及部分退貨整合 — 逐行分攤退款上限及實際可售退貨數上限，錢和貨獨立 events；多次及並行不可超退。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F17 | P1 | 訂單備註 — DB 保存純文字、長度與 XSS 防護、內部備註不進公開查單或預設回覆；編輯有時間線。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F18 | P2 | 自訂訂單標籤 — 店舖隔離 tag 關聯、批量套用及篩選；標籤不代替付款/交收狀態，封存不改歷史。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F19 | P1 | 訂單事件時間線 — 顯示真實追加事件、HKT、actor、修改原因和關聯付款/庫存；舊單無事件不虛構。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F20 | P2 | 複製舊訂單為新草稿 — 新 draft ID，保可選商品與客戶但重算現價、可售、付款未確認；不複製舊交易、地址需覆核。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F21 | P2 | 安全刪除未確認草稿 — DB 草稿僅 owner/有權員工刪除，無庫存/金流副作用；正式單只能取消/void，未知提交先查 receipt。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F22 | P1 | 自訂篩選及搜尋 — 訂單號、SKU、暱稱、渠道、日期/狀態；結果數、清除、返回維持，server 權限與大型列表測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F23 | P1 | 批量操作及操作前預覽 — 明確範圍、數量及逐單合法性，敏感操作避免盲批；atomic 或明確逐筆結果、重試不重覆。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F24 | P2 | 訂單 PDF／打印收據 — 以保存快照輸出 HKD、訂單及付款狀態，區分收據/未付款單，私隱欄最少化；測 A4/手機列印。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F25 | P1 | 一鍵複製訂單編號 — 詳情/成功頁提供 clipboard、成功/失敗提示及手選備案；不複製未確認單號。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F26 | P1 | 一鍵複製客戶回覆 — 沿用 dm() 覆核；保存成功後立即入口、狀態正確、可編輯、不得自動發訊息。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F27 | P0 | 斷網及回應遺失後核對原提交 — DB operation receipt、payload fingerprint、fencing；同 operation 重試回原結果，重整/跨 worker/多裝置測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| F28 | P0 | 同一貨品並行訂單防止超賣 — 兩獨立登入同 SKU 最後一件、直接單/留貨/批量衝突；只一張有效分配、失敗方無孤兒付款/異動。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G01 | P1 | 客戶檔案直接顯示所有歷史訂單 — 沿用穩定 customer ID，分頁、排序、封存及歷史狀態；不以同名自動關聯。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G02 | P1 | 點擊歷史訂單直接進入原單 — 按 order ID 導覽、權限及返回位置；刪除/去識別後安全處理。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G03 | P2 | 最後購買日期 — 定義有效購買日期及取消/退款處理，按 HKT 真實歷史計算；無記錄顯示未有購買。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G04 | P2 | 累計消費及訂單數量 — 分開實收、退款後淨額與單數；按穩定 ID 計算，未連結舊單不猜測，與報表對帳。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G05 | P2 | 待付款金額 — 按有效訂單餘額、訂金/取消/退款重算，點入明細；不能將不同幣別或不同店混合。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G06 | P1 | 客戶常用交收資料 — 驗收既有常用收件人/電話/地址，明確選用，切換客人不殘留；原單快照不自動更新。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G07 | P1 | IG 名稱及 WhatsApp 聯絡欄位 — 選填、純文字/電話驗證、權限、匯出與清理；不連外部帳戶或抓取私訊。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G08 | P2 | 客戶備註及標籤 — 持久化純文字及店舖 tag，長度與 XSS、防私隱洩露；不預設進買家回覆。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G09 | P2 | 回頭客識別 — 按穩定 ID 及有效購買次數、日期區間，未知身份排除；測退款、同名及歷史連結。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G10 | P2 | 疑似重複客戶提示 — 只顯示同店可核對相似聯絡或名稱，不自動合併；避免對未授權員工披露電話。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G12 | P2 | 客戶資料 CSV 匯入 — mapping、預覽、重複提示、穩定 ID、明確同意與錯誤行；全批原子或明確逐筆結果。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G13 | P1 | 客戶 CSV 匯出 — 核對已有店主匯出，欄位最少化、formula 防護、權限與審計；唯讀及跨店拒絕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G14 | P0 | 個人資料刪除及保留政策 — 按已批准期限、未完成訂單保護、去識別與備份到期處理；保留必要交易/法定紀錄，不自動刪除真資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G15 | P0 | 員工客戶私隱權限 — server projection 及各 API/匯出/圖片/搜尋均核角色，role revoke 即生效；兩店三角色測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| G16 | P1 | 一鍵複製常用交收資料 — 只在合法店務頁按需複製、顯示收件人覆核、clipboard fallback；不記錄完整私隱到 log。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H01 | P1 | 順豐送貨／自取 — 驗收既有方式、相應必要欄位及交付守衛；自取不強制運單，未收清/未配齊拒交付。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H02 | P2 | 智能櫃及便利店交收選項 — 自訂取件點/編號、物流類型與欄位驗證；只人工登記，不承諾第三方即時服務。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H03 | P2 | 香港郵政及其他自訂物流 — DB 保存渠道名稱快照及運單，停用不改歷史；外部查件 URL 需 allowlist。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H04 | P1 | 自訂面交地點 — 可選用店舖常用地點，原單快照及權限；公開查單不曝露非必要地址。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H05 | P1 | 面交日期及時間 — HKT 選擇、UTC 保存、改期理由及今日待辦，過期未交收清楚提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H06 | P1 | 運單號碼快速複製 — 詳情及寄件清單一鍵複製，失敗 fallback、空運單禁用；核對正確訂單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H07 | P2 | 根據物流商提供正確查件連結 — 使用已核實官方 HTTPS 規則，encode 運單、未知物流手動複製，不把地址或姓名放 URL。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H08 | P1 | 批量標記已寄件 — 驗收已有最多 100 張，選取範圍、逐筆運單及同 SKU movement 結餘；失敗不重複扣貨。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H09 | P2 | 執貨清單按 SKU 合併 — 對有效待交付分配聚合，原單可追溯，部分交付及下架歷史 SKU 正確；不含私隱。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H10 | P2 | 每日交收清單 — 按 HKT 日期/方式排序、未完成與逾期，角色最少披露；畫面與原單對得上。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H11 | P2 | 打印寄件及執貨資料 — 分開私有寄件單與無私隱執貨單，列印樣式、頁碼及選取範圍；權限/審計。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H12 | P1 | 更正收件地址後顯示操作紀錄 — 沿用既有更正原因/時間/actor，避免保存不必要舊地址；不改付款、貨品及 CRM。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| H13 | P1 | 買家公開查單頁改善 — token 限流/撤銷、最少披露、付款與交收正確、手機可讀；測無 token、過期、跨店、預訂。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I01 | P1 | 成功開單後直接提供複製回覆 — 只於 server receipt 確認後顯示覆核入口，選正確情境，不重開單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I02 | P1 | 預設選擇適合當前狀態嘅範本 — 由已保存訂單狀態、付款/交收事件選擇；無合法模板明確提示，不推已收款語句。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I03 | P1 | 明確顯示複製成功或失敗 — 等待 clipboard promise 回傳、aria-live，不預先顯示成功；真機 Safari/Android 測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I04 | P1 | 複製失敗提供手動選取備案 — 保留可選取純文字、提示長按/全選，不清空客戶已編輯內容。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I05 | P2 | 留貨到期提醒 — 期限、時間區域及未付款狀態取自 server，已到期改合適文案，僅供覆核複製。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I06 | P2 | 未付款及尾數提醒 — 按真應收餘額、折扣、訂金、退款，已收清不提供催款模板；不自動發送。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I07 | P1 | 已收款確認訊息 — 只由店主實際登記已收款事件生成，預訂未到齊不誤稱可交付；可覆核修改。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I08 | P1 | 寄件及面交通知 — 運單、方法、時間及已確認交收資料正確，缺值清楚；避免預設完整地址。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I09 | P2 | 店舖自訂語氣及簽名 — 沿用純文字模板 DB、變數 allowlist、長度、預覽/重設、角色限制；不允許 HTML 或執行碼。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I10 | P2 | 繁體中文及英文範本 — 以同一真實狀態和欄位產生兩語，HKT/HKD 一致；店主可選，未翻譯有安全 fallback。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I11 | P0 | 訊息預設不包含完整地址及內部備註 — 逐模板驗證私隱欄位 allowlist，避免電話、付款證明及內部成本；測自訂變數拒絕。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| I12 | P0 | 防止未付款訂單生成已付款通知 — 狀態 guard 前後一致，重整、取消、部分付款及 stale revision 均不能生成錯誤預設文案。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| J01 | P0 | 新試用由 60 日調整為 14 日 — 新增版本化 14 日 policy，核准啟用條件後才啟用；server 測新舊帳戶及時間邊界。 | 新 public signup 用版本化 14 日 policy；舊帳戶 until 不變 | 啟用條件待批准；文件同步進行中 | — | server/commercial_policy.py; server/trials.py; server/app.py | commercial_policy_versions/state; trial_records | 不覆寫既有 until；policy 只影響新註冊 | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved; test_admin_policy_activation_creates_new_version_and_audit | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 啟用條件待批准；文件同步進行中 | PARTIALLY IMPLEMENTED |
| J02 | P0 | 保留已發出嘅舊試用期限 — migration 對帳舊 60 日、付費、邀請及人工授權；不覆寫 until；備份前後逐店核對。 | init/migration 不覆寫舊 shops.until；重複 init 安全 | 見備註 | — | server/commercial_policy.py; server/app.py | 新增表不改 shops 舊欄位 | 測試保留 legacy 60 日 shop until | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 生產資料備份對帳仍待 staging | VERIFIED |
| J03 | P0 | 試用政策由伺服器統一管理 — DB policy/version/source，API 回應權威期限與限制；不信任 client 或 RAM counter。 | DB commercial_policy_versions/state + admin policy activate；API 回傳政策版本 | plan limits/month 定義待批准 | — | server/commercial_policy.py; server/app.py; web/admin.html | commercial_policy_versions; commercial_policy_state; trial_records | admin policy 變更有 audit；無 secret | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved; test_admin_policy_activation_creates_new_version_and_audit | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | plan limits/month 定義待批准 | PARTIALLY IMPLEMENTED |
| J04 | P0 | 首頁及註冊頁動態讀取試用政策 — 消除 hardcoded 60 日，首頁、註冊、admin、email、PWA cache、文件同一 policy；API 失敗不亂報。 | Landing/註冊讀取 server policy trial_days；不再硬編碼 60 日；註冊表單顯示 dynamic 日數 | email 範本、admin、README/PILOT 最終一致性未全驗 | — | web/landing.html; ui.js; server/app.py | 無新增 | API 失敗時 fallback 14 日，不顯示假價格 | browser landing 測試待跑；test_new_public_trial_policy... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | email 範本、admin、README/PILOT 最終一致性未全驗 | PARTIALLY IMPLEMENTED |
| J05 | P0 | 啟用時間及最遲啟用期限 — pending/active/expired 狀態，最遲啟用待批；重複驗證、啟用、重啟不重計期限。 | 沿用 email_verification 作為 trial 開始；until 於註冊寫入一次 | pending_activation/activation deadline 待批准 | — | server/app.py; server/commercial_policy.py | trial_records | 重複 verify 不改 until（trials.confirm 只處理重複 claim） | test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | pending_activation/activation deadline 待批准 | PARTIALLY IMPLEMENTED |
| J06 | P0 | HK$68 標準月費方案 — HKD 6800 分、版本化方案及價格快照，月定義/plan limits 待批准；不自動啟用正式收費。 | 標準月費 6800 分 HKD 存於 versioned policy，pricing_approved=false | 方案限制及月定義待批准；無正式收費 | — | server/commercial_policy.py; web/landing.html; web/admin.html | policy payload | 未批准前只顯示測試價；不開通收款 | test_coupon_creation_quote_roles_limits_and_no_side_effects | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 方案限制及月定義待批准；無正式收費 | PARTIALLY IMPLEMENTED |
| J07 | P0 | 創始商戶限期價格 — 用通用 Coupon 實現固定價/減額、週期及限額；HK$48 首三月僅提案，未批不發碼。 | 通用 Coupon 支援 percent/amount/fixed_price、有效期、名額、每店上限、eligible plan、cycle_limit | HK$48 首三月政策未批准，未發行任何正式碼；billing 未接 | — | server/commercial_codes.py; web/admin.html | coupon_campaigns; coupon_claims | admin auth + audit；零元被拒；明碼不入 log | test_coupon_creation_quote_roles_limits_and_no_side_effects | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | HK$48 首三月政策未批准，未發行任何正式碼；billing 未接 | PARTIALLY IMPLEMENTED |
| J08 | P0 | 顯示優惠結束後正常價格 — server quote 顯示原價、折扣、應付、合資格週期及下次正常價；價格變更不改舊單。 | coupon quote 回傳 original/discount/payable/normal price/valid_until/cycle_limit | 付款 request 持久化及到期正常價流程未接 | — | server/commercial_codes.py; server/app.py; ui.js | 無（preview 不寫 DB） | server 計價；不接受 client 折扣；quote 無副作用 | test_coupon_creation_quote_roles_limits_and_no_side_effects | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 付款 request 持久化及到期正常價流程未接 | PARTIALLY IMPLEMENTED |
| J09 | P1 | 訂閱到期提醒 — DB outbox/通知去重、HKT 到期、續期入口；付費後取消舊提醒，測 worker crash。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| J10 | P0 | FPS 人工付款流程 — 唯一 billing request、已批准收款資料、實際到帳獨立核實；付款截圖不等於付款，未批准僅合成測試。 | FPS/BANK manual billing request、quote TTL、proof 上載、管理員審核、原子批准；收款資料由 policy payment_instructions 提供（預設空，不虛構戶口） | 本機測試通過；exact-commit CI 待核對 | — | server/billing.py; server/app.py; ui.js; web/admin.html | billing_requests/billing_proofs/billing_receipts/billing_events | owner-only、rate limit、audit、proof 私人路徑 | server/test_billing.py 9 tests | 本機測試通過；exact-commit CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機測試通過；exact-commit CI 待核對 | IMPLEMENTED — TESTS PENDING |
| J11 | P2 | AlipayHK 付款選項 — 待 Kyle 提供核准收款方式後同一 billing state machine；不接未授權 API、不展示虛構帳號。 | 未實作 AlipayHK；伺服器 method allowlist 只有 FPS/BANK，其他方式拒絕 | 待 Kyle 提供核准收款方式 | — | — | — | — | test_server_priced_request_coupon_reserve_and_expiry 驗證 ALIPAYHK 被拒 | 待 Kyle 提供核准收款方式 | afd95a5 | CI 49546147372 + Security 49546147374 success | 待 Kyle 提供核准收款方式 | BLOCKED |
| J12 | P0 | 私人付款證明上載 — 私有持久化 DB/核准附件機制、MIME/解碼/大小/hash、租戶及 admin 權限、保留政策；無公開 URL。 | 私人付款證明上載：JPG/PNG/WebP data URL、magic bytes、最多 8MB、sha256、私有 DATA/billing_proofs/<shop>/<request>.bin；無公開 URL；admin-only 下載；刪除帳戶清除 | 本機通過；CI 待核對 | — | server/billing.py; server/app.py; server/restore.py; server/backup.py | billing_proofs metadata | admin_ok 保護、Cache-Control private no-store、路徑白名單 | test_private_proof_review...; test_backup_archive...; test_account_deletion_removes_private_billing_proof | 本機通過；CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；CI 待核對 | IMPLEMENTED — TESTS PENDING |
| J13 | P0 | 付款審核狀態及拒絕原因 — pending/submitted/approved/rejected/exception 明確轉移、原因與通知；多管理員競爭及過期報價測試。 | 狀態機 quoted/awaiting_payment/submitted/reviewing/approved/rejected/expired/manual_exception/cancelled；拒絕原因必填；過期自動 release coupon；金額不符/過期轉 manual_exception | 本機通過；CI 待核對 | — | server/billing.py; server/app.py; web/admin.html | billing_events append-only | admin audit；兩管理員並行批准只成功一次 | test_rejection...; test_quote_expired...; test_concurrent_admin_approval... | 本機通過；CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；CI 待核對 | IMPLEMENTED — TESTS PENDING |
| J14 | P0 | 管理員確認付款後開通 — 具名 MFA、實收金額/參考/期限覆核；付款、coupon consume、grant、receipt 同一 transaction。 | 管理員批准在單一 BEGIN IMMEDIATE 交易內：核對參考/金額、consume coupon、UPDATE shops.until、寫 billing_receipts、entitlement_grants、billing_events、audit | 本機通過；具名 MFA admin 由現有 admin_identity 提供；CI 待核對 | — | server/billing.py; server/app.py | billing_receipts; entitlement_grants(source_type=payment) | admin_ok；對金額/參考/狀態全核對；失敗 rollback | test_private_proof...; test_concurrent_admin_approval... | 本機通過；具名 MFA admin 由現有 admin_identity 提供；CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；具名 MFA admin 由現有 admin_identity 提供；CI 待核對 | IMPLEMENTED — TESTS PENDING |
| J15 | P0 | 防止同一付款重複續期 — 唯一 verified reference/source ID、operation receipt，雙擊/重試/兩管理員/備份恢復不可多延。 | UNIQUE(operation/request) + billing_receipts UNIQUE(method,verified_reference) + status check；重試/並行/重啟不重複延長 | 本機通過；commit fb64011 後續 CI 待核對 | — | server/app.py; server/billing.py | billing_requests partial unique index; billing_receipts UNIQUE | transaction lock；重複參考/重複批准拒絕 | test_concurrent_admin_approval_extends_only_once; test_expired_shop...restart; test_private_proof...duplicate_rules | 本機通過；commit fb64011 後續 CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；commit fb64011 後續 CI 待核對 | VERIFIED |
| J16 | P0 | 訂閱付款歷史 — immutable billing/payment/grant event、原價折扣實收日期及期限；與商戶買家 cashbook 完全隔離。 | billing_receipts immutable + billing_events append-only；商戶買家 cashbook 獨立不受影響；admin / billing history 可查 | 本機通過；退款/調整歷史待政策 | — | server/billing.py; web/admin.html; ui.js | billing_receipts; billing_events | 付款與商戶貨款分離；無重寫歷史 | test_private_proof...; test_rejection... | 本機通過；退款/調整歷史待政策 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；退款/調整歷史待政策 | IMPLEMENTED — TESTS PENDING |
| J17 | P1 | 付款收據 — 僅 approved payment 生成唯一收據、HKD/日期/參考/服務期限；可重取、不可重發 grant，非付款授權不算實收。 | 每個 approved 付款唯一 receipt_no（TMRYYYYMMDD-XXXXXXXX），可重取；重批不重發 grant；merchant UI 查看收據 | 本機通過；PDF 收據未做 | — | server/billing.py; server/app.py; ui.js | billing_receipts UNIQUE(request_id) | 只能由 approved event 生成；不當付款授權 | test_private_proof...; test_expired_shop...restart | 本機通過；PDF 收據未做 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；PDF 收據未做 | IMPLEMENTED — TESTS PENDING |
| J18 | P0 | 到期後唯讀及匯出 — API server gate 阻新寫入，既有記錄及授權匯出保留；owner/editor/viewer 及直接 API、到期邊界測試。 | 到期商戶 PUT /api/shop 402 唯讀；仍可建立付款要求及上載證明；批准後恢復寫入 | 本機通過；owner/editor/viewer 全角色及匯出/瀏覽器未逐項驗 | — | server/app.py; server/billing.py | — | 現有 entitlement gate 不變 | test_expired_shop_can_pay_restore_access_and_state_survives_restart | 本機通過；owner/editor/viewer 全角色及匯出/瀏覽器未逐項驗 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；owner/editor/viewer 全角色及匯出/瀏覽器未逐項驗 | PARTIALLY IMPLEMENTED |
| J19 | P0 | 續費後恢復正常營運 — 按已批准授權合併規則原子恢復，不縮短原期限；refresh、跨裝置及歷史一致。 | 批准付款更新 until=max(old,now)+period_days、plan=starter、status=active；授權保留剩餘日（trial 或已付）；refresh/重啟後有效 | 本機通過；跨裝置瀏覽器未驗 | — | server/billing.py; server/app.py | entitlement_grants | 不縮短原期限；原子交易 | test_expired_shop...; test_private_proof... | 本機通過；跨裝置瀏覽器未驗 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；跨裝置瀏覽器未驗 | IMPLEMENTED — TESTS PENDING |
| J20 | P1 | 優惠碼管理及兌換紀錄 — 拆通用 Coupon 價格優惠及 Service Redemption 服務權益兩個獨立頁/API/DB；來源另存；參照 CP/RD。 | 獨立 coupon_campaigns/coupon_claims 與 redemption_codes/redemption_events/entitlement_grants；admin UI 及 merchant UI；partner attribution 保留 | billing 歷史頁及管理員 coupon 分析未完成 | — | server/commercial_codes.py; server/app.py; web/admin.html; ui.js | coupon_campaigns; coupon_claims; redemption_codes; redemption_events; entitlement_grants; service_usage | 租戶 role owner-only；admin audit；不自動轉換 partner code | test_coupon_...; test_redemption_...; test_cross_plan... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | billing 歷史頁及管理員 coupon 分析未完成 | PARTIALLY IMPLEMENTED |
| J21 | P0 | 試用及優惠濫用防護 — mailbox fingerprint、驗證、DB quota、限流、digest、重放/最後名額競爭；保留正當客服例外審計。 | coupon/redemption rate limit 20/15min；redemption operation_id 唯一；admin rate limit；trial mailbox fingerprint 沿用 | 客服例外審計流程未完成 | — | server/app.py; server/commercial_codes.py | UNIQUE operation_id; redemption_events; coupon_claims | 最後名額 race 測試只成功一次；重試 idempotent | test_two_shops_race_for_last_redemption_slot_only_one_wins; test_redemption_plan_days_atomic_replay_quota_and_restart | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 客服例外審計流程未完成 | PARTIALLY IMPLEMENTED |
| J22 | P1 | 不同優惠不可重複疊加 — 每 billing request 單 Coupon，server enforce，過期/取消 release；服務碼非折扣，跨權益規則 fail closed。 | billing request 單一 coupon reservation（operation_id=request_id），coupon claim 與付款要求一對一；不可疊加；服務碼跨方案 fail closed | 本機通過；CI 待核對 | — | server/billing.py; server/app.py; server/commercial_codes.py | coupon_claims.operation_id | server 重算；過期/取消/拒絕 release；批准 consume | test_server_priced_request_coupon_reserve_and_expiry; test_rejection... | 本機通過；CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；CI 待核對 | IMPLEMENTED — TESTS PENDING |
| J23 | P1 | 清楚顯示商品及儲存容量限制 — server entitlement limits、已用量、未知與不限有明確文案；超額阻止合法範圍外新增但可匯出。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K01 | P1 | 全部商戶、試用中、已付費及已到期分類 — 按 verified、trial、paid、gifted、admin grant、expired 區分；付款證據決定付費，不以有效權益推斷。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K02 | P1 | 真實 MRR 及實際收入 — 按核准付款/訂閱期間定義，退款另列，試用/贈送排除；顯示不適用與未知，不假裝全是 recurring。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K03 | P1 | 即將到期商戶 — 以 server HKT/UTC deadline、7 日等可配置範圍，排序及可點詳情；續費後即時更新。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K04 | P0 | 付款證明審核佇列 — 私有 proof、付款 request、實收核對、拒絕/exception/approved，雙審競爭防重及具名審計。 | admin /api/admin/billing/requests、review/approve/reject、私人 proof 下載；admin.html 新增「付款審核」分頁佇列/歷史/表單 | 本機 Python 通過；admin UI 新流程未做瀏覽器專項回歸 | — | server/app.py; web/admin.html; server/billing.py | billing_requests; billing_proofs; billing_receipts; billing_events | admin auth + audit；proof no-store；拒絕原因；重複批准 409 | server/test_billing.py; admin JS syntax | 本機 Python 通過；admin UI 新流程未做瀏覽器專項回歸 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機 Python 通過；admin UI 新流程未做瀏覽器專項回歸 | IMPLEMENTED — TESTS PENDING |
| K05 | P0 | 續期及退款紀錄 — append-only payment/grant/adjustment、原付款關聯、actor/理由；退款政策待批，不直接刪歷史。 | 付款批准/拒絕/收據/授權紀錄 append-only 可查；admin UI 最近付款歷史；未實作退款/調整（政策待批） | 本機通過；退款/調整政策待批 | — | server/billing.py; web/admin.html | billing_receipts; billing_events; entitlement_grants | 不可刪除歷史；退款須另行補償 event | test_rejection...; admin history API | 本機通過；退款/調整政策待批 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；退款/調整政策待批 | PARTIALLY IMPLEMENTED |
| K06 | P1 | 商戶試點進度 — 持久化自願參加、設定、首單、重複使用、回訪及實付，獨立於帳戶狀態，允許有權修改並審計。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K07 | P1 | 首次使用日期 — 從首個核實正式業務事件計算，不以 demo/練習/登入代替；歷史缺資料標未知。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K08 | P2 | 商戶最近活躍時間 — 記錄最少必要 DB 事件及定義，按保留政策清理；不收訊息、商品內容，區分登入與操作。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K09 | P2 | 首次開單完成率 — 分母為符合條件真試點帳戶、分子已保存正式首單，明列期間及缺失；demo 排除。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K10 | P1 | 商戶來源及合作碼 — 保留原來源追蹤與舊記錄，合作優惠改通用 Coupon；來源不自動授權/減價。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K11 | P2 | 合作碼使用及付費轉化 — 分開 attribution、coupon reserve/consume、redemption、verified payment；聚合報表不曝露店主資料予伙伴。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K12 | P1 | 管理員建立優惠活動 — 獨立 coupon admin，價格、有效期、總/每店額度、適用 plan、cycle、版本、預覽及具名審計。 | 管理員建立/暫停/封存 coupon、查名額及 claims，具名 audit | 見備註 | — | server/app.py; web/admin.html; server/commercial_codes.py | coupon_campaigns; coupon_claims | admin_ok + admin_audit；cshema 輸入驗證；已封存不可重啟 | test_coupon_creation_quote_roles_limits_and_no_side_effects | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | exact-commit CI 未跑；auditor 不可建立（由 admin_identity 阻擋） | IMPLEMENTED — TESTS PENDING |
| K13 | P1 | 個別商戶授權優惠 — 可用指定店 Coupon 或 Service Redemption/非付款 manual grant，清楚來源與理由、不得重複授權。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K14 | P2 | 每店 Feature Flag — server 持久化 allowlist、依賴及權限、審計、停用兼容已存在記錄；未驗收功能不開。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K15 | P2 | 客戶支援紀錄 — DB case ID、商戶、同意、狀態、非敏感摘要及處理人；不存密碼/真私訊、設定保留期。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K16 | P0 | 伺服器健康及資料庫狀態 — readiness/heartbeat、磁碟、SQLite busy、延遲、錯誤及告警；無 PII/secret，模擬故障。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K17 | P0 | 最近成功備份時間 — 顯示 DB job 真成功時間、hash/驗證、異地狀態及 age 告警；不能以檔案存在當還原成功。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K18 | P0 | 管理員操作審計 — 具名 actor、action、target、時間、reason、前後安全摘要及 operation ID；不可由一般管理頁刪改。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K19 | P0 | 管理員權限及 MFA — 驗收首次配置、恢復、撤銷、敏感操作重驗、具名登入與限流；不可降級成共享 token。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| K20 | P2 | 商戶搜尋、分頁及排序 — server 分頁、查詢及穩定排序，明確總數/截斷、角色與最少欄位；測超過現有 1000 筆限制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L01 | P1 | 自訂銷售渠道 — 驗收既有 gated channels，IG/WhatsApp/市集初始建議、改名停用保快照、舊單未指定不猜測。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L02 | P1 | 最近使用渠道快速選擇 — 按店/使用者 DB 已保存訂單或偏好，停用不新選；不和付款方式混淆。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L03 | P2 | 各渠道訂單及營業額 — 按成交快照、期間及有效單定義聚合；區分營業額與實收，CSV/原單核對。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L04 | P2 | 各渠道實收及退款 — 以 payment event 日期、渠道快照及淨收計算，跨月與部分退款測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L05 | P2 | 各渠道毛利 — 按實際成本與已分攤折扣/退款，未知成本不報假毛利；對帳及分攤不足提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L06 | P2 | 暢銷及滯銷商品 — 明確期間、銷售件數/收入及取消退款規則；零銷量不等於有庫存，提供原 SKU 明細。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L07 | P2 | 商品規格銷量排名 — 按穩定 SKU/規格快照、退貨與取消定義，並列同名；報表、CSV 一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L08 | P2 | 回購客戶統計 — 沿用穩定 customer ID，分母與回購定義、期間、未知歷史；只聚合有權店舖資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L09 | P1 | 自訂日期範圍 — 驗收已有首尾日包含及 HKT，跨月/跨年、無效範圍、空結果；渠道及匯出一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L10 | P2 | 本月與上月比較 — 定義完整月或同期比較，HKT、零分母顯示不適用，實收/營業額各自比較。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L11 | P2 | 年度營運總結 — 由同一報表引擎聚合月份與全年、退款及支出，未知毛利明確，無虛構預測。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L12 | P2 | PDF 營運報告 — 篩選期間與畫面一致，生成時間/口徑、HKD、分頁，敏感資料按權限控制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L13 | P1 | 真實零成本及未知成本區分 — 新 schema 明確 cost_known 或 null，舊零值不猜測；migration 不改歷史快照，報表測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L14 | P2 | 折扣及退款分攤驗收 — 整數分、最大餘數、逐件上限、部分退款與未知分攤；畫面/CSV/帳簿對帳。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L15 | P2 | 支出分類及固定營運成本 — DB shop category、日期、金額、原因與可選 recurring template；不自動生成未確認支出，歷史保留。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| L16 | P2 | 庫存成本價值統計 — 以實物數量及核實成本定義估值、未知成本列缺口；與已預留區分，不當成現金。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M01 | P1 | 品牌化電郵驗證範本 — 香港繁中、清楚期限、真 HTTPS link、純文字 fallback；測 SMTP 送達及無敏感 token log。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M02 | P0 | 密碼重設電郵 — 一次性 token digest/TTL、撤銷舊 session、managed 資料保留、legacy 清楚限制；真 SMTP 與 replay 測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M03 | P1 | 歡迎及新手引導電郵 — 必要服務通知與 marketing 分離，DB outbox 去重、失敗 retry；提供真實文件及教學 link。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M04 | P1 | 試用即將到期通知 — 按 DB 期限及批准提前日，去重、續期取消舊工作、顯示試用/價格政策版本。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M05 | P0 | 訂閱付款審核結果 — 只由已提交 review event 發送，拒絕原因最少披露，無 proof 或完整帳號；retry 不重發權益。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M06 | P1 | 訂閱續期及到期通知 — 由實際 grant/expiry 計算、HKT 日期，非付款授權用正確文案，outbox 持久化去重。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M07 | P2 | 站內通知中心 — DB notification、read_at、owner/actor scope、深連結及保留策略；重啟/多裝置一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M08 | P2 | 商戶自訂通知偏好 — 每類別設定入 DB、必要安全通知不可誤關、預設最少；測跨裝置及撤回。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M09 | P2 | 產品更新通知及取消訂閱 — 只有 opt-in，退訂可安全完成且不影響帳戶郵件；DB consent 版本及 outbox 去重，未批准不發 campaign。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M10 | P1 | Help Centre — 以已驗收功能建立搜尋/分類及香港用語，版本化 docs；無假連結，手機可用。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M11 | P1 | 常見問題及教學短片 — 用合成店錄核心流程，字幕、替代文字與版本，未驗功能標概念；不含真商戶資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M12 | P1 | 一鍵複製支援編號 — 驗收既有 support ID，clipboard fallback；僅不敏感識別碼，不複製 session、密碼。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M13 | P2 | Bug Report 表格 — 自願描述、分類、附件限制及 consent，DB case/狀態；禁止預設上載真客戶資料或 token。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M14 | P2 | 回報時附加非敏感版本資訊 — 讓用戶預覽 build/browser/錯誤碼等 allowlist；redact URL、cookies、payload 及客戶內容。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| M15 | P1 | 系統故障及維護公告 — DB incident/notice、開始/結束及受影響功能，管理員審計、過期隱藏；未知交易指示先核對。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N01 | P0 | 正式與開發環境完全分離 — 獨立 DB/volume、keys、SMTP、domain、demo；開發 launcher 不用真資料或 production secrets，測 config fail closed。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N02 | P0 | .env 設定啟動前驗證 — 白名單、型別、必需 secret、origin、path/port；缺 MFA/backup key 明確拒啟動，log 不顯示值。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N03 | P0 | 正式 HTTPS 及 Nginx 驗收 — 外部 HTTPS、私有 HTTP upstream、exact origin/CSRF、Secure cookies、proxy header 信任；staging 實測，不自動部署。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N04 | P0 | SMTP 真實電郵送達驗收 — 核准寄件帳號、TLS 憑證、SPF/DKIM/DMARC 實況、驗證與重設到測試信箱；不聯絡第三方商戶。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N05 | P0 | 自動加密備份 — 核對現有 job、加密及 key 分離、DB/附件一致、hash、保留/清理；模擬失敗，備份不等於還原。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N06 | P0 | 異地備份 — 加密傳至獲准獨立位置、最小權限與保留期、下載驗證及告警；不擅傳真資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N07 | P0 | 實際災難還原演練 — 隔離還原 DB、圖片、付款、coupon/redemption、grants、receipts/jobs；對帳並實測 RPO/RTO，原庫不覆蓋。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N08 | P0 | 版本升級及資料庫回退 — pin image/schema、preflight/backup、相容性檢查、staging 回退；不可用舊備份直接抹掉新交易，需對帳/forward fix。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N09 | P0 | 資料庫遷移相容性 — versioned migration、重跑、FK/check、舊 JSON/legacy/60 日授權，並行及失敗 rollback；合成舊 DB 測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N10 | P0 | 磁碟容量監控 — 監控 DB/WAL/附件/備份及空間門檻，接近滿容量告警、拒危險寫入；測 disk-full recovery。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N11 | P1 | CPU、RAM 及 API 延遲監控 — 記 p50/p95、資源、吞吐與錯誤率，分路由而無 PII；設定測得基線與告警門檻。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N12 | P1 | SQLite Writer Lock 等待監控 — 量度 busy、transaction latency、WAL/checkpoint；短交易及索引以實測決定，測併發與恢復。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N13 | P0 | 錯誤率及服務不可用告警 — health/readiness、5xx、worker heartbeat、SMTP/backup age，實際測試告警送達；不漏報服務不可用。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N14 | P0 | 敏感資訊 Log Redaction — allowlist request ID、錯誤碼；清除密碼/token/碼/proof/地址/電話/secret，測各路由及異常 trace。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N15 | P0 | Rate Limiting 及登入防濫用驗收 — 持久化/多 worker 一致限流，login/signup/reset/code/demo/track；測正常重試、攻擊、重啟及安全提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N16 | P0 | 圖片上載安全及容量限制 — MIME 與解碼、尺寸/bytes/zip bomb/路徑、配額及權限、hash；缺檔/孤兒與備份還原測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N17 | P0 | 跨店資料隔離全路徑測試 — 兩店三角色、直接 API、圖片、CSV、proof、coupon、redemption、demo、support、public token；讀寫皆拒。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N18 | P0 | 員工角色及權限測試 — owner/editor/viewer server enforcement，角色撤銷及會話、帳戶/付款/匯出；唯讀不能靠隱藏按鈕保護。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N19 | P0 | 真實並行交易壓力測試 — 兩設備最後一件、重試、取消/expiry、退款及最後碼額度；測 3/30/100 店合成負載與資料對帳，無容量承諾。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N20 | P1 | 大量商品及訂單載入測試 — 5,000 SKU、10,000 單合成數據，搜尋/分頁/圖片/報表及 p95、RAM；方案額度仍依批准限制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N21 | P1 | PWA 更新及 Cache 版本相容性 — service worker cache version、API/schema 相容、登入/登出清理敏感 cache、舊價格不殘留；離線未知交易安全提示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N22 | P0 | 依賴漏洞掃描 — exact-commit dependency audit、靜態安全及鎖版本；記錄漏洞/例外/跳過，不關掃描求通過。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N23 | P1 | Safari/WebKit 自動回歸 — 新增 WebKit 核心流程、clipboard、表單及 responsive；真 iPhone/iPad 與 Android 實機另驗。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N24 | P0 | CSV Formula Injection 防護審查 — 所有 CSV 匯出危險前綴及控制字元安全處理，保留原資料不覆寫；Excel/Sheets 合成惡意欄位測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N25 | P0 | 資料匯出及帳戶恢復測試 — 到期、owner/員工、legacy/managed、密碼重設，核對完整資料與圖片限制、私隱；不可清除原帳戶。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N26 | P0 | Session 撤銷及密碼重設後驗收 — server 持久化 session/revocation，跨 worker/裝置立即拒舊 token，CSRF、MFA 恢復與 idle timeout。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N27 | P0 | 帳戶刪除與備份保留政策 — 批准後版本化規則、確認、依法保留必要交易、附件與備份到期清理；只合成刪除測試，不動真資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N28 | P2 | WebAuthn／Passkey — 與 C18 同一實作但獨立安全驗收：RP/origin、challenge TTL/一次性、credential/revocation DB、fallback/recovery、抗 replay。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| N29 | P1 | 可重複執行嘅部署及 Rollback Script — preflight、版本固定、backup、health、migration、dry-run、失敗停止及對帳；staging 演練，不自動 production。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O01 | P1 | 專屬合作連結 — 獲同意才配置 campaign ID/link，來源只追蹤不授權；URL 不帶服務碼、PII 或 secret。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O02 | P1 | UTM 來源記錄 — allowlist source/medium/campaign、長度與同意，持久化 first touch 及保留期；不收整個 referer 的敏感值。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O03 | P1 | 註冊時自動帶入合作碼 — 修訂：自動帶入來源 campaign，不強迫填碼；通用 Coupon 只在報價/付款明確套用，不默認扣價或授權。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O04 | P1 | 免費試用登記轉化 — DB event 唯一、verified/activated 分離、排除 demo/重複；漏斗口徑及隱私明示。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O05 | P2 | Demo 開始及完成數據 — 持久匿名 session event、去重、TTL、明確開始/完成定義；不記私人訂單內容。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O06 | P2 | 來源至首單完成率 — 來源已驗證試點分母、真正式首單分子，期間與未知來源分開；不計練習。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O07 | P2 | 來源至付費轉化 — 只核准實收 payment event，coupon 折扣、贈送、redemption、manual grant 分開，退款另列。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O08 | P2 | 免費 Excel／CSV 資源下載頁 — 用與 import schema 一致嘅假資料模板，下載可用、清楚操作指引；無未經同意強制留電郵。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O09 | P2 | 商戶成功案例頁 — 同 A17 共享 consent/內容流程，但獨立驗收案例頁、分享、撤回及無假數據。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O10 | P2 | 推薦朋友及轉介優惠 — 來源獨立，優惠由 Coupon 配置，服務獎勵由 Redemption；防自薦濫用及超額，未批准不推出。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O11 | P2 | 聯盟專屬優惠頁 — 獲聯盟批准品牌使用與條款後才發佈，server quote/有效期/正常價一致；無合作承諾前隱藏。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O12 | P2 | 不含商戶私隱嘅合作成效統計 — 只授權聚合，設最少樣本或抑制小組，無姓名/營業額/客戶/付款證明；對帳來源與轉化。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| O13 | P1 | 商戶意見及產品需求收集 — 自願 feedback DB、分類、優先級、狀態及 consent；不收敏感資料，不直接承諾開發。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| E22 | P3 | 多倉庫及市集庫存分配 — 暫緩；不實作多倉 schema、調撥或分倉承諾。待真實需求及容量證據另立規格。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| G11 | P3 | 安全人工合併重複客戶 — 暫緩；不合併既有客戶或重寫交易身份，將來獨立審計及可追溯規格。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| H14 | P3 | 買家自行填寫寄件資料嘅受限連結 — 暫緩；不發公開寫入 token，將來先設一次性授權、TTL、私隱及防濫用。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| J24 | P3 | 季度及年度訂閱 — 暫緩；不建立多週期正式收費，先驗證月費。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| J25 | P3 | 自動收款及 Stripe — 暫緩；保留現有程式但旗標關閉，未批准不得呼叫真收款或 webhook 啟用。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| N30 | P3 | PostgreSQL 擴容遷移預案 — 暫緩實際遷移；保留 SQLite 單 VPS，量測瓶頸後另提兼容、切換及回退方案。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| O14 | P3 | 推廣活動成效 Dashboard — 暫緩完整 campaign manager；P2 聚合報表已足夠，之後按真實轉化需求再決定。 | — | 本期不執行 | — | — | — | — | — | 未執行 | — | — | P3 暫緩 | DEFERRED P3 |
| DB-01 | P0 | 資料持久化盤點 — 找出 RAM、localStorage、sessionStorage、程序 cache、臨時檔中的權威資料；遷入 DB；重啟及多 worker 之後已提交紀錄一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DB-02 | P0 | Schema 及 migration — 版本化、dry run、備份、重跑、舊 60 日授權及 legacy 資料核對；失敗不改原有資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DB-03 | P0 | 交易鎖與 operation ID — 庫存、付款、核銷、grant 持久化原子提交；兩裝置最後一件及重複 response-loss 測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DB-04 | P0 | 隔離 Demo DB — 每訪客獨立持久化 seed/session；重啟保留；reset 不影響別人；到期清理、無正式資料及外部副作用。 | 獨立 Demo DB、每訪客持久 session、重啟保留未到期狀態、reset 只影響自己、TTL 清理、無正式資料/外部副作用；run expiry worker 亦清 expired demo | 本機通過；容量負載測試未做 | — | server/demo.py; server/app.py; server/expiry.py | demo_sessions; demo_operations; demo_events | 獨立 SQLite 檔；cookie hash 儲存；no external writes | test_demo.py 全部 | 本機通過；容量負載測試未做 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過；容量負載測試未做 | VERIFIED |
| DB-05 | P0 | 背景任務與 outbox — 留貨到期、試用到期、通知、coupon reserve expiry、Demo 清理均保存狀態及 retry；worker crash 後續做。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DB-06 | P1 | 查詢與索引 — 以實際 EXPLAIN/負載核對到期、shop、code、reference、時間查詢；避免 N+1、長 writer lock。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DB-07 | P0 | 圖片及證明一致備份 — 私有 durable 存儲、DB metadata、hash、缺檔告警、restore 對帳；是否圖片 bytes 入 DB 待定。 | 圖片及 billing proof 私有持久化；backup 加入 billing-proofs、驗證路徑/大小/image magic；restore 驗證 proof sha256/size 並還原目錄；帳戶刪除清除 proof | 本機通過；隔離還原完整 drill 未做 | — | server/backup.py; server/restore.py; server/app.py; server/billing.py | billing_proofs metadata | 無公開 URL；backup 加密；路徑白名單 | test_backup_archive_includes_private_payment_proofs; test_account_deletion_removes_private_billing_proof; existing backup tests | 本機通過；隔離還原完整 drill 未做 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；隔離還原完整 drill 未做 | PARTIALLY IMPLEMENTED |
| TR-01 | P0 | 試用政策單一來源 — 60→14 只影響新 policy；API、Landing、註冊、管理員、電郵及文件一致；舊試用不縮短。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TR-02 | P0 | 啟用狀態 — 明確 pending/active/expired；啟用起點待批；驗證一次性、重試不重設期限、UTC/HKT 邊界。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TR-03 | P0 | 到期及唯讀 — 前後端同時阻止新交易；保留舊單查閱、匯出及支援；驗收 owner/editor/viewer、直接 API、復權。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TR-04 | P1 | 到期提醒 — 剩餘日數、到期日期、D12 提醒、續期入口；不重複通知；可查到期未付名單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TR-05 | P1 | 試用資格 — 沿用 mailbox fingerprint；先驗證電郵；處理同名、別名、重複註冊及客服人工例外；保留已批准授權。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| BIL-01 | P0 | 方案與價格模型 — 版本化 HKD 整數分；建議單方案 HK$68；歷史價格快照；期限／plan limits 待批准。 | policy 加 billing_period_days=30、billing_quote_ttl_seconds=900、plan_prices starter=6800；quote snapshot 存入 billing_requests | 月定義/方案限制待批准 | — | server/commercial_policy.py; server/billing.py | billing_requests snapshot columns | pricing_approved=false；不自動收費 | server/test_billing.py | 月定義/方案限制待批准 | afd95a5 | CI 49546147372 + Security 49546147374 success | 月定義/方案限制待批准 | PARTIALLY IMPLEMENTED |
| BIL-02 | P0 | 訂閱頁 — 顯示試用、付費、贈送、到期、計劃限制及付款/兌換分開入口；價格只由 server quote。 | merchant settings 訂閱及續期加入申請月費付款、我的付款記錄/上載證明/查看收據；顯示測試價標示 | 完整訂閱頁/權益分開展示未逐項驗 | — | ui.js; server/app.py | — | owner-only | JS syntax; Python API tests | 完整訂閱頁/權益分開展示未逐項驗 | afd95a5 | CI 49546147372 + Security 49546147374 success | 完整訂閱頁/權益分開展示未逐項驗 | PARTIALLY IMPLEMENTED |
| BIL-03 | P0 | 付款要求 — request ID、amount、reference、報價截止、coupon reservation；待付款可取消；核准前唔改 entitlement。 | billing request ID(uuid)、amount snapshot、method、quote deadline、coupon reservation；可取消；批准前不改 entitlement | 本機通過 | — | server/billing.py; server/app.py | billing_requests | quote expiry release coupon；owner-only | test_server_priced_request_coupon_reserve_and_expiry | 本機通過 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過 | IMPLEMENTED — TESTS PENDING |
| BIL-04 | P0 | 人工核款 — FPS/銀行實際到帳核對；證明上傳限制；審批 queue、拒絕原因、異常款項處理；不以截圖直接激活。 | 人工 FPS/BANK、證明上載限制、審批 queue、拒絕原因、金額不符/過期轉 manual_exception；截圖不激活 | 本機通過；收款戶口文字待 Kyle 批准 | — | server/billing.py; server/app.py; web/admin.html; ui.js | billing_requests; billing_proofs; billing_events | 截圖≠到帳；admin 批准才 grant | server/test_billing.py | 本機通過；收款戶口文字待 Kyle 批准 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；收款戶口文字待 Kyle 批准 | IMPLEMENTED — TESTS PENDING |
| BIL-05 | P0 | 付款與授權原子性 — 付款核准、收據、coupon consume、grant 同 transaction；唯一 reference/operation；連按與兩管理員不可重複續期。 | 付款批准、receipt、coupon consume、entitlement grant 同一 transaction；unique reference/operation；並行兩管理員只一次 | 本機通過；exact-commit CI 待核對 | — | server/billing.py; server/app.py | billing_receipts UNIQUE; entitlement_grants UNIQUE source | BEGIN IMMEDIATE；重試/重啟安全 | test_concurrent_admin_approval_extends_only_once; test_expired_shop...restart | 本機通過；exact-commit CI 待核對 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；exact-commit CI 待核對 | VERIFIED |
| BIL-06 | P0 | 手動授權區分 — 舊 grant 保留為非付款來源；具名 MFA、理由、舊新到期時間；管理員雙擊不得延兩次。 | 原有 admin manual grant 保留；新 billing 來源分開為 payment；manual grant 尚未加入 reason/舊新 until 審計 | 未知 | — | server/app.py | — | 既有 admin MFA/audit 不變 | existing tests | 未知 | afd95a5 | CI 49546147372 + Security 49546147374 success | 未知 | PARTIALLY IMPLEMENTED |
| BIL-07 | P1 | 歷史及收據 — 按單列金額、折扣、付款日、審批及期限；下載收據；未核准唔顯示已付款。 | 付款歷史 API/清單及收據詳情；金額/折扣/日期/審批/期限；未批不顯示已付款；收據可重取不重發 grant | 本機通過；PDF 未做 | — | server/billing.py; server/app.py; ui.js; web/admin.html | billing_receipts; billing_events | immutable；不重發授權 | test_private_proof...; test_rejection... | 本機通過；PDF 未做 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過；PDF 未做 | IMPLEMENTED — TESTS PENDING |
| BIL-08 | P1 | 付款異常工作台 — 過期報價、少付／多付、重複參考、退款／撤銷另行標記；禁止靜默刪除付款紀錄。 | 過期/金額不符 -> manual_exception；重複參考拒絕；拒絕原因；未做退款/撤銷專用工作台 | 退款/撤銷政策待批 | — | server/billing.py; server/app.py | billing_requests.status/events | 不靜默刪付款紀錄 | server/test_billing.py | 退款/撤銷政策待批 | afd95a5 | CI 49546147372 + Security 49546147374 success | 退款/撤銷政策待批 | PARTIALLY IMPLEMENTED |
| BIL-09 | P3 | 自動續費候選 — 待有付費需求與授權先研究 Stripe；保持關閉；唔觸發實收費。 本輪不研究實作自動收款、不啟用 Stripe；與 J25 一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| CP-01 | P0 | Universal Coupon DB — campaign、版本、折扣型態、適用 plan、有效日、總/每店使用上限、週期；不綁聯盟。 | coupon_campaigns schema 含 kind/amount/bps/fixed_price/currency/valid_from/to/max_uses/per_shop_limit/eligible_plan/eligible_first_payment/cycle_limit/created_by/policy_version | 見備註 | — | server/commercial_codes.py | coupon_campaigns | CHECK constraints；code normalize uppercase；TM- 前綴拒絕 | test_coupon_creation_... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 版本化修改 coupon 值（新版本而非改舊）未實作 | IMPLEMENTED — TESTS PENDING |
| CP-02 | P0 | 優惠碼 quote — 原價、減免、應付、續期正常價； server 驗資格、整數分、不可疊加，預覽無副作用。 | server quote_coupon 計算原價/折扣/應付/正常價；整數分、percent bps 四捨五入；preview 不寫入 | 見備註 | — | server/commercial_codes.py; server/app.py; ui.js | 無 | server-only pricing；不接受 client 金額 | test_coupon_creation_... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 未接 billing/quote 到期流程 | IMPLEMENTED — TESTS PENDING |
| CP-03 | P0 | 名額原子預留 — billing request 綁 reservation；expired/rejected release；approve consume；最後名額並行測試。 | billing request 綁定 coupon reservation；expired/cancelled/rejected release；approve consume；最後名額 race 及操作冪等 | 本機通過 | — | server/billing.py; server/commercial_codes.py | coupon_claims; billing_requests | 同一 writer lock、payment 對應一個 claim | test_server_priced_request_coupon_reserve_and_expiry; test_rejection... | 本機通過 | afd95a5 | CI 49546147372 + Security 49546147374 success | 本機通過 | IMPLEMENTED — TESTS PENDING |
| CP-04 | P0 | Coupon 管理頁 — 建立、預覽、啟停、封存、搜尋、名額、歷史；已使用版本不可改；具名 MFA audit。 | admin coupons GET/POST/status + admin.html 優惠碼頁：建立、列表、暫停/啟用/封存、政策顯示 | 見備註 | — | server/app.py; web/admin.html; server/commercial_codes.py | coupon_campaigns; coupon_claims | admin auth + audit；不提供刪除已用活動 | test_coupon_creation_... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | admin UI 搜尋/filter/CSV 及版本修改未做 | IMPLEMENTED — TESTS PENDING |
| CP-05 | P1 | Coupon 分析 — 分開 issued/claimed/paid、原價及實收、來源；匿名 aggregate，不顯示個別商戶交易給聯盟。 | admin list 提供 consumed/reserved 名額；未提供轉化分析 | issued/claimed/paid 分析及匿名 aggregate 未完成 | — | server/commercial_codes.py; server/app.py | — | 不公開個別商戶交易給伙伴 | test_coupon_creation_... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | issued/claimed/paid 分析及匿名 aggregate 未完成 | PARTIALLY IMPLEMENTED |
| CP-06 | P0 | 安全與優惠限制 — 格式、大小寫、到期、限流、資格、零元邊界、禁止折扣負數；無完整可用碼日誌。 | 格式/大小寫/有效期/名額/每店/plan/零元邊界驗證；rate limit | 見備註 | — | server/commercial_codes.py; server/app.py | CHECK constraints | 不記完整可用碼；generic error | test_coupon_creation_...; test_coupon_reservation_... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 暴力猜碼長期告警未做 | IMPLEMENTED — TESTS PENDING |
| RD-01 | P0 | Service Redemption DB — 高熵碼 digest、服務類型、方案、日數/units、redeem deadline、指定店舖及上限；同 coupon 分表。 | redemption_codes schema：digest、hint、benefit_type、plan/service_key、duration/units、max/per shop、redeem_from/to、allowed_shop_id、status、revoked_at | 見備註 | — | server/commercial_codes.py | redemption_codes | 高熵 TMRD- 碼只存 sha256 digest；明碼只回傳一次 | test_redemption_plan_days_atomic_replay_quota_and_restart; test_validation_and_alert_on_bad_inputs | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 無 | IMPLEMENTED — TESTS PENDING |
| RD-02 | P0 | 兌換服務頁 — 輸入→預覽權益與期限→確認→記錄；不顯示應付折扣、不需要先建立付款要求。 | merchant settings → 兌換服務碼：輸入→預覽權益/期限/跨方案衝突→確認→核銷；獨立於 coupon | 見備註 | — | ui.js; server/app.py; server/commercial_codes.py | redemption_events; entitlement_grants | owner-only；cross-plan fail closed；不顯示應付折扣 | test_redemption_...; test_cross_plan_conflict... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 實機/WebKit UI 驗收未做 | IMPLEMENTED — TESTS PENDING |
| RD-03 | P0 | Atomic redemption grant — 核銷+權益一次提交；operation ID；重試、兩店爭最後名額、過期及已用；重啟／備份還原一致。 | redeem_redemption 於 BEGIN IMMEDIATE 內完成核銷+grant+shop update；operation_id UNIQUE 冪等；重啟/兩個並行測試 | 見備註 | — | server/commercial_codes.py; server/app.py | redemption_events; entitlement_grants; UNIQUE(operation_id) | last slot 兩店競爭只一成功；重試 duplicate 不重複 grant | test_two_shops_race_for_last_redemption_slot_only_one_wins; test_redemption_plan_days_atomic_replay_quota_and_restart | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 備份還原後對帳演練未做 | VERIFIED |
| RD-04 | P0 | 兌換管理頁 — 建立、一次性顯示明碼、複製、停用、封存、查歷史、限制；不把已核銷碼作現金收入。 | admin redemptions GET/POST/status + admin.html 服務兌換碼頁：建立一次性顯示明碼、pause/revoke/archive、歷史 | 見備註 | — | server/app.py; web/admin.html; server/commercial_codes.py | redemption_codes; redemption_events | admin auth + audit；撤銷/封存終態；明碼不存 log | test_redemption_...; test_cross_plan_conflict... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | admin copy 密碼明碼 UX 及搜尋/CSV 未完成 | IMPLEMENTED — TESTS PENDING |
| RD-05 | P1 | 服務使用記錄 — 權益有效期與服務 units；例如一次匯入服務由管理員記履行；防超額及未履行誤報。 | service_usage 表及 admin POST /api/admin/service-usage；超額拒絕；grant used_units 查詢 | 缺 admin UI 標記履行及 case 管理 | — | server/commercial_codes.py; server/app.py | service_usage | admin auth + audit；units 上限檢查 | test_cross_plan_conflict_paused_revoked_and_service_usage | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 缺 admin UI 標記履行及 case 管理 | PARTIALLY IMPLEMENTED |
| RD-06 | P0 | 授權疊加規則 — 同方案可延長；跨方案衝突 fail closed；退款、撤銷採補償 event；不可覆寫有效付費期限。 | 同方案延長 max(until, now)+days；跨方案預設 fail closed（policy allow_cross_plan_redeem=false 可配置）；記錄 immutable event/grant | 見備註 | — | server/commercial_codes.py; server/commercial_policy.py | entitlement_grants; redemption_events | 不覆寫有效付費期限（同方案延長）；不刪歷史 | test_redemption_...; test_cross_plan_conflict... | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 跨方案/升降級/退款撤銷補償政策待批准 | IMPLEMENTED — TESTS PENDING |
| RF-01 | P1 | 來源追蹤獨立化 — 保留原 partner campaign / conversions；source 與 coupon 可關聯但互不依賴；舊資料不得自動送折扣。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| RF-02 | P1 | 專屬 link — 同意後建立聯盟或活動 link，UTM/匿名 campaign ID；公開註冊不須合作碼；自願填來源。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| RF-03 | P2 | 渠道轉化報表 — Demo → 自願聯絡 → verified → first order → repeat → paid；不把兌換或管理 grant 視為付費。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-01 | P0 | 註冊及電郵驗證 — 個人電郵可用；重寄失敗不廢舊 link；輸入驗證、清晰重試、真 SMTP；無邀請碼正常註冊。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-02 | P0 | 帳戶恢復 — 忘記密碼、一次性過期 link、session 撤銷、managed 資料不靠密碼加密；legacy 另處理。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-03 | P0 | 管理員具名 MFA — 首次配置、恢復碼、撤銷、登入限流、敏感操作重新驗證；失敗不降級安全。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-04 | P0 | 兩店角色隔離 — 店主、編輯、唯讀、平台 admin；讀寫/圖片/匯出/付款/碼/草稿/查單逐 endpoint 驗。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-05 | P1 | 個人 identity 及店舖 membership — 規劃獨立 identity 與店舖角色；現有資料兼容；避免同 email 或同店名自動合併。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| AUTH-06 | P2 | Passkey — 現有 TOTP 先驗；WebAuthn 設計與恢復待需要；不阻已安全嘅試點。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ON-01 | P0 | 真機註冊路徑 — 手機、平板、電腦；驗證錯誤留住非敏感輸入、清楚重寄、密碼管理器支援。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ON-02 | P1 | 新手任務清單 — 建立首款、核對庫存、第一單、留貨、付款、交收；進度 DB 保存；可略過/重播。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ON-03 | P1 | 引導模式 — 聚焦實際按鈕、鍵盤操作、無遮擋；不使教學操作寫真交易；空狀態可直接開始。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ON-04 | P1 | Founder 支援 — 店主自行控制資料；CSV 模板、60 分鐘設定目標、20–30 分鐘教學、支援入口、記錄問題。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| DM-01 | P0 | Demo 真介面 — 正式頁面及核心邏輯；假商品/規格/訂單；店主可實際操作；清楚假資料 banner。 | 沿用正式商戶介面及核心；/demo 由 server 載入獨立持久化示範店資料；banner 清楚標示虛構資料 | 瀏覽器 E2E 未在本地重跑 | — | ui.js; server/demo.py; server/app.py | demo_sessions | demo identity 與正式帳戶完全分開 | JS 39 groups; Python 254 tests; browser demo 待跑 | 瀏覽器 E2E 未在本地重跑 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 瀏覽器 E2E 未在本地重跑 | PARTIALLY IMPLEMENTED |
| DM-02 | P0 | Demo 安全 — 阻郵件、真付款、發貨、公網追蹤、外部寫入；限流、quota、私有 session、TTL。 | 阻郵件/真付款/發貨/公網追蹤/外部寫入；私有 session cookie；rate limit；quota 600KB/120 items/400 orders/500 ops；TTL 24h；MAX_SESSIONS 200 | 本機通過 | — | server/demo.py; server/app.py | demo_sessions | cookie HttpOnly/Secure/SameSite=Strict；無真資料 | test_quota_limits_and_no_external_side_effects; test_session_persists... | 本機通過 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 本機通過 | VERIFIED |
| DM-03 | P1 | Demo 情景 — 最後一件、直接開單/留貨、可售更新、複製回覆；CRM／折扣只有驗證後展示。 | 最後一件 DEMO-LAST-1、直接開單/留貨 UI、可售更新、複製回覆、假 CRM 分組；server seed 及 API 已就緒 | 完整 60 秒導覽及瀏覽器流程未驗 | — | server/demo.py; ui.js | demo_operations | 同一 writer lock/validation | test_concurrent...; JS tests | 完整 60 秒導覽及瀏覽器流程未驗 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 完整 60 秒導覽及瀏覽器流程未驗 | PARTIALLY IMPLEMENTED |
| DM-04 | P1 | Demo 分享及 CTA — 公開 Demo 未好用私人示範；短片與 landing link；聯盟入口需同意；匿名事件入 DB。 | Landing /demo CTA 已存在；示範 banner 有申請試用 CTA；匿名 demo events 入 DB；未做短片及聯盟專屬 demo link | 短片/聯盟入口/轉化報表未做 | — | web/landing.html; ui.js; server/demo.py | demo_events | 同意/匿名統計 | test_reset_only... events | 短片/聯盟入口/轉化報表未做 | 8128b40 / 73396b1 | 77396b1 前一次 8128b40 CI 失敗已由 73396b1 修正；73396b1 CI 49548065280 + Security 49548063639 success | 短片/聯盟入口/轉化報表未做 | PARTIALLY IMPLEMENTED |
| ST-01 | P0 | 最後一件競爭 — 已有 regression； staging 兩個不同登入裝置競爭同 SKU，只容許一張有效分配。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-02 | P0 | 庫存三數字 — 實物、已預留、可售分開；預訂未到貨不可當現貨；交付扣實物，取消釋放已預留。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-03 | P1 | 商品詳情 — 圖、名稱、SKU/條碼、規格、成本（角色限制）、售價、庫存、上架、低庫存、歷史變動。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-04 | P1 | 商品批量管理 — 搜尋/篩選後選取、上下架、批量價格、庫存調整預覽；選擇範圍清楚；舊成交價不變。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-05 | P1 | 規格管理 — 新增/複製規格、可見第五款以後、同名不同 SKU、零庫存、下架/重新上架；不破壞歷史。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-06 | P1 | CSV 匯入強化 — 已有 mapping/preview；BOM、編碼、錯誤行、重複 SKU、零 stock、覆蓋/加貨、過期 revision。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-07 | P0 | 匯入重試／業務去重 — 同次 operation 冪等；不同批次相同檔案需明確提示或批次識別；不無聲重加庫存。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-08 | P2 | Excel 直接匯入 — 先驗 CSV 支援成本；XLSX 解析限制、公式值、預覽、安全及錯誤匯出；不必阻試點。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-09 | P1 | 圖片管理 — 壓縮、進度、取消、重試、替代圖、方向、圖片權限、容量；孤立檔案清理及 backup。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ST-10 | P2 | 盤點與補貨 — 盤點差異、原因、批次調整、低庫存及缺貨列表；在途與現貨獨立；保留逐筆證據。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-01 | P0 | 直接開單 vs 留貨 — 兩個清楚入口；直接單可待付款；留貨無須先畀錢，deadline；兩路分配庫存一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-02 | P0 | 轉單及到期 — 留貨轉正式單保 ID，無重入；伺服器到期，取消/延期 race；唔重複釋放。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-03 | P0 | 不確定提交恢復 — 凍結操作，查 receipt 再 retry；重整、斷網、雙擊、多裝置；不叫店主盲目再開單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-04 | P1 | 快速購物籃 — 數量可直接輸入、+/-、移除、清晰已預留/可售；超限合理錯誤；保留草稿必要欄位。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-05 | P1 | 改單 — 核對已有普通未收款修訂；增加/減少/替換規格、運費、原因；未驗證折扣/預訂/已付款路線不開放。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-06 | P1 | 取消、延期、作廢 — 草稿可刪；確認單採取消/void；日期可改範圍、庫存、付款及歷史影響預覽；不得靜默刪舊單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-07 | P1 | 訂單詳情 — 狀態、渠道、客人、付款、運費、貨品、交收、時間線及修改紀錄；直接跳相關頁。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-08 | P1 | 訂單搜尋 — 客人暱稱、訂單號、SKU、渠道、付款/交收狀態、日期；保留 filter、空狀態及快速清除。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-09 | P1 | 單筆折扣 — 沿用 gated pricing，固定/百分比/自訂單價、原因、整數分、server quote；歷史價不重寫。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OR-10 | P2 | 預訂批次 — 沿用 gated preorder；部分到貨、分配、延期、減量取消、退款、報表/查單；與現貨留貨區分。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| CRM-01 | P1 | 客戶檔案 — 沿用既有 ID、搜尋、修改、封存、歷史；直接打開原單；不自動合併同名/舊單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| CRM-02 | P1 | 快速選客/建立 — 搜尋暱稱、電話（具權限）、IG；防殘留地址；散客/新客切換正確。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| CRM-03 | P0 | 私隱與清理 — 資料最少化、去識別、未完成單保護、匯出/刪除政策；保留必要交易記錄。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| CRM-04 | P2 | 回購分析 — 穩定 customer ID、未確認身份不計；按期間及來源分析，不向合作方共享個人資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAY-01 | P0 | 商戶買家收款 — 與平台 SaaS billing 分離；人工核實 FPS/現金等，顯示已收及應收，禁止當銀行自動確認。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAY-02 | P0 | 退款與退貨 — 錢退款不等於商品入庫；已交付可分次確認可售退貨、上限；現金及庫存歷史對帳。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAY-03 | P1 | 訂金/尾數 — 既有 gated payment events；查核參考重複、部分收款、尾款、不可超收；部分退款及更正規則待驗。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAY-04 | P1 | 款項更正 — immutable adjustment/reversal，理由、權限、原款參考；不改已確認歷史交易。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FUL-01 | P1 | 寄件及交收 — 順豐、郵寄、面交、自取；各自合理欄位、收件資料核對、運單號可複製。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FUL-02 | P1 | 批量交付 — 已有最多 100 張；多單同 SKU、逐單預覽、不可混入未付款/未分配；一次提交結果。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FUL-03 | P1 | 待執貨清單 — 以 SKU 聚合及原單連結、列印/CSV；不含多餘客人資料，清楚未交付數量。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FUL-04 | P2 | 物流整合 — 先測人工運單；未批准不連接順豐／第三方物流、不自動落寄件單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| MSG-01 | P1 | 一鍵複製回覆 — 既有 dm() 覆核 modal；成功後提供情境按鈕、已保存資料生成、剪貼板失敗可手選複製。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| MSG-02 | P0 | 訊息真實性 — 留貨未付款、截止日期、付款狀態、數量、金額、交收；不預先宣稱已到帳；避免全地址及內部備註。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| MSG-03 | P1 | 範本管理 — 已有 gated 自訂純文字；可預覽、重設、變數提示、狀態守衛；拒 HTML/惡意輸入。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| MSG-04 | P2 | 分享查單 — 現有公開查單 token、撤銷、最少披露；不洩露店戶或成本；不自動發 DM。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TOD-01 | P1 | 今日要跟進 — 在現有工作台整合待付款、留貨快到期、已付款待寄件/交收三組；按數目/時間排序，直接開原單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TOD-02 | P1 | 跟進狀態 — 香港日期、到期時間、已完成自動移除、逾期提示、空狀態；刷新與跨裝置一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| TOD-03 | P2 | 補貨及異常 — 低庫存、待核款、同步異常作第二層；唔將所有數字塞首頁。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FIN-01 | P1 | 收支及報表 — 核對自訂日期、跨月退款、訂金、實收與營業額分開；手動收支與商品收入區分。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FIN-02 | P1 | 成本與毛利 — 未知成本不可當零；原成本快照、折扣/退款分攤；資料不足顯示未能計算。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FIN-03 | P1 | 渠道分析 — IG、WhatsApp、市集、自訂；成交渠道快照；未指定不猜測；渠道與付款方式分開。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| FIN-04 | P2 | 匯出及列印 — 報表期間/篩選一致、HKD、CSV 公式注入防護、資料分類；大檔分頁或串流。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ADM-01 | P0 | 管理後台 IA — 總覽、商戶、訂閱付款、優惠碼、服務兌換碼、來源、操作紀錄、安全、健康監控獨立。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ADM-02 | P0 | 商戶狀態 — verified/pending/trial/paid/expired/赠送分開；名稱、ID、期限、方案、搜尋及分頁；不能把有效權益當營收。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ADM-03 | P0 | 敏感操作審計 — 具名 actor、target、action、before/after 安全摘要、reason、operation_id；不記密碼或完整 proof。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ADM-04 | P1 | 管理表格 — 空狀態、載入、錯誤重試、filter、sort、分頁、批量匯出最少資料；手機卡片布局。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| ADM-05 | P1 | 支援記錄 — 店舖 ID、同意、問題、狀態、解決方式；不要求店主交出密碼；無默認 impersonation。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| LAND-01 | P1 | Landing Page IA — 定位、痛點、真介面、核心工作流、Demo、價格、FAQ、文件、客服、政策；不捏造地址或商戶評語。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| LAND-02 | P1 | 品牌一致 — 現有風格保持；待批准 icon、favicon、PWA icon、OG 分享圖、字體、顏色、spacing 一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| LAND-03 | P1 | 註冊及 Demo CTA — 手機首屏主要 CTA、次要登入；SMTP/試用政策 API 驅動、失敗 fallback，不硬寫 60 日。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| LAND-04 | P2 | SEO/內容 — 語言 zh-Hant-HK、title/meta、canonical、sitemap、robots（demo/admin/私頁 noindex）、分享預覽及效能。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| LAND-05 | P2 | 推廣活動 landing — 同意後建立渠道專頁及 coupon 活動；不放未批准 logo；來源統計無私隱洩漏。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-01 | P0 | TLS/CSRF/session — HTTPS 外部、Nginx HTTP upstream 私有、exact Origin、Secure cookies、CSRF、session 旋轉；不可停安全解 bug。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-02 | P0 | 備份及還原 — 異地加密、備份年齡、實際隔離還原、核對資料/圖片/碼/授權/付款，測 RPO/RTO。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-03 | P0 | 部署回退 — pin image/version、備份、health/readiness、schema compatibility、rollback rehearsal；不可用舊 DB 覆蓋新交易而不對帳。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-04 | P0 | 環境秘密 — Git-ignored .env、secret rotate、log redact、MFA/backup keys 分開，無真實資料 commit。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-05 | P0 | 營運政策 — 私隱、條款、資料保留、匯出及刪除、營運者身份、客服、試用及退款規則由 Kyle 批准。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| SEC-06 | P0 | 限流及輸入安全 — 註冊、登入、碼、proof、圖片、Demo、查單；大小限制、XSS/SQLi、CSRF、路徑檢查、拒跨店。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OPS-01 | P0 | 正式 staging — Linux Compose/Gunicorn/Nginx，實際 HTTPS、SMTP、獨立 DB、MFA、健康檢查；非開發 launcher。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OPS-02 | P0 | 監控告警 — 5xx、延遲、SQLite busy、磁碟、RAM、backup age、worker heartbeat、郵件失敗；試一次告警送達。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OPS-03 | P0 | 容量測試 — 模擬多裝置、SKU/訂單/圖片、同時 checkout/核銷/expiry；記 p50/p95、錯誤、資源及鎖；無實測唔承諾容量。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OPS-04 | P1 | 日常運維手冊 — 部署、重啟、備份、還原、故障、SMTP、客戶事故通報；列真實 command 和驗證。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| OPS-05 | P3 | 擴容／改架構 — 先垂直擴容與索引；只有實測瓶頸先評 PostgreSQL、多 worker、object store；不重寫 Vue/FastAPI。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| QA-01 | P0 | Exact-commit CI — canonical generator、JS、Python、Chromium、Windows/Linux launcher、Compose、Caddy、Docker、依賴及安全掃描；核對成功/跳過/失敗。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| QA-02 | P0 | 真機及跨瀏覽器 — iPhone Safari/PWA、Android Chrome、iPad、桌面；WebKit 自動化補充；錄實際操作、鍵盤、觸控、剪貼板。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| QA-03 | P0 | 整合 end-to-end — 新店→設定→首單→留貨→改單→款→交收→取消/退款/退貨→匯出→到期/續期/兌換；三角色及兩店。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| QA-04 | P1 | 可用性驗收 — 計時、點擊、錯誤、求助、回復；新店主、熟手店主、唯讀員工；用真介面假資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| QA-05 | P1 | 文件同步 — README、HANDOFF、PILOT、V1 tracker、TEST_REPORT、CHANGELOG、MIGRATION、ROLLBACK、MERCHANT-GUIDE；實際證據與未驗證分開。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-01 | UI | 統一每頁標題位置及返回按鈕 — 同層頁面 heading 對齊，返回原來源頁及焦點。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-02 | UI | 明確顯示目前所在分頁 — active label + aria-current，不僅靠顏色。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-03 | UI | 手機底部導覽保留主要功能 — 常用查貨、開單、訂單及工作台一觸可達，safe area。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-04 | UI | 電腦 Sidebar 可收合 — 收合後保留 tooltip/鍵盤及當前頁，偏好跨裝置如需保留則落 DB。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-05 | UI | 返回列表時保留搜尋、篩選及捲動位置 — 返回原列表不跳頂；換店/登出清除舊店狀態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-06 | UI | 避免開啟不必要嘅多層彈窗 — 單一 modal/drawer 流程，Escape 返回正確層，敏感確認不省略。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-07 | UI | 同一功能避免使用不同名稱 — 全站一致用開單、留貨、可售、已付款待交收；查找舊文案。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-NAV-08 | UI | 新增快捷鍵及快速搜尋 — 可發現且不覆蓋瀏覽器/輸入快捷鍵，鍵盤及讀屏驗收。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-01 | UI | 統一主要、次要及危險按鈕樣式 — 用語義樣式及一致高度，刪除使用明確文字而非只紅色。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-02 | UI | 主要操作一眼可見 — 每個工作區明確主 CTA，優先低點擊核心流程。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-03 | UI | 手機常用按鈕有足夠觸控範圍 — 目標 44×44 CSS px，真機避免誤觸。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-04 | UI | 操作期間防止重複提交 — UI lock + server operation ID；快速連按、Enter、兩裝置測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-05 | UI | 按鈕顯示儲存中狀態 — 等待 server receipt，aria-busy，不先顯示已完成。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-06 | UI | 不可用按鈕解釋原因 — 缺貨、到期、權限、未付款各有可理解提示，server 仍拒非法操作。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-07 | UI | Icon-only 按鈕有文字提示 — aria-label、tooltip 或可見文字，讀屏與觸控均可理解。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-BTN-08 | UI | 刪除及取消操作有清楚影響說明 — 預覽庫存/付款/歷史影響；正式單不靜默刪除。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-01 | UI | 必填與選填清晰區分 — label、required 及 server 驗證一致，非必要欄可空。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-02 | UI | 欄位錯誤就近顯示 — 錯誤連 aria-describedby，focus 首錯而非只 toast。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-03 | UI | 驗證失敗保留已輸入資料 — 保留安全輸入，密碼與付款確認按安全規則重驗。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-04 | UI | 手機使用合適數字及電郵鍵盤 — inputmode/type/autocomplete，測軟鍵盤及負數/小數限制。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-05 | UI | 電話、HK$、數量使用一致格式 — 香港電話、HKD 整數分、數量整數，0 庫存合法。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-06 | UI | 輸入框支援自動填寫 — password manager/autofill，選客不殘留舊客地址。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-07 | UI | 有未儲存修改時提醒 — 離開有明確保留/放棄，未知提交先核對 receipt。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-08 | UI | 可安全撤銷非破壞性修改 — 未確認草稿可 undo；已確認業務用補償 event。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-09 | UI | 避免過多必填欄位 — 只要求業務必要資料，散客與留貨可少填。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FORM-10 | UI | 長表格合理分組 — 分段、首錯可達、固定 CTA 不遮鍵盤。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-01 | UI | 搜尋支援清除按鈕 — 一鍵清 query 並重算結果，鍵盤可用。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-02 | UI | 冇搜尋結果時提供下一步 — 區分沒有資料及 filter 無結果，提供清除或新增。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-03 | UI | 顯示篩選後結果數量 — 同 server 查詢/分頁一致，載入中不顯示假 0。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-04 | UI | 表格欄位寬度合理 — 重要 SKU、數量、金額及按鈕可見，手機轉卡片。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-05 | UI | 數字及金額右對齊 — tabular nums、HKD 格式，未知不當零。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-06 | UI | 長商品名不擠壓操作按鈕 — 換行/截斷有完整查看方法，長中英文測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-07 | UI | 批量選取顯示已選數量 — 全選範圍清楚，跨頁選擇及 filter 變動需覆核。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-08 | UI | 表頭適當固定 — 不遮第一筆及手機工具列，鍵盤/滾動仍可操作。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-09 | UI | 清楚區分零庫存同已下架 — 全部款式包含下架，零可售與實物分開。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-TBL-10 | UI | 分頁及大型列表效能改善 — 穩定排序、分頁、索引及 p95 實測，不遺漏重複列。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-01 | UI | 統一 Toast 位置及樣式 — 不遮重要按鈕、aria-live、非唯一錯誤來源。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-02 | UI | 成功提示講清楚實際完成咗乜 — 顯示真 ID、操作結果及下一步，等待 receipt。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-03 | UI | 失敗提示提供可行下一步 — 按 401/403/409/429/500 指示登入、核對、重試、支援。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-04 | UI | Loading Skeleton 避免畫面跳動 — 合理 placeholder、超時、空狀態分開，reduce motion。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-05 | UI | 顯示最後成功同步時間 — 由已確認 server revision/time，斷網不誤稱已同步。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-06 | UI | 斷網顯示清楚狀態 — 不承諾離線安全交易，重新連線先核對原提交。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-07 | UI | 未確認交易不可誤顯示成功 — 持久 receipt/fence，雙擊與遺失回應測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-FEED-08 | UI | 空狀態提供直接新增入口 — 按角色提供新增、匯入或清 filter，唯讀不見寫入入口。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-01 | UI | 320px 窄屏幕無橫向溢出 — 全頁及 modal 自動回歸，長文字與 200% zoom 另測。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-02 | UI | iPhone Safari 真機驗收 — 開單/留貨/剪貼板/鍵盤/相機/PWA，記型號及版本。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-03 | UI | Android Chrome 真機驗收 — 同核心路徑、觸控及斷網，記型號及版本。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-04 | UI | iPad 橫屏及直屏驗收 — 列表、modal、分屏、旋轉、軟鍵盤及返回。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-05 | UI | 軟鍵盤唔遮住確認按鈕 — focus scroll/visual viewport/safe area，實機表單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-06 | UI | 支援手機安全區域 Safe Area — 底部導覽、toast、CTA 不被 home indicator 遮。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-07 | UI | 保留雙指縮放及輔助功能 — 保留 pinch zoom，已有 touch-action 修正再驗，不禁 accessibility zoom。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-08 | UI | VoiceOver 及鍵盤操作 — 合理 reading order、focus trap/restore、label、status announcement。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-09 | UI | 色彩唔係唯一狀態提示 — 文字/圖示配色、對比測試及高對比模式。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-MOB-10 | UI | 字體放大後仍可完成開單 — 200% reflow、操作不被截斷，手機與桌面測試。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-01 | UI | 統一品牌色及語義色彩 — 保留現有專業風格，成功/警告/錯誤/焦點有一致 token。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-02 | UI | 統一字體大小及行距 — 主次層級、繁中 fallback、數字清楚，避免太小字。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-03 | UI | 統一卡片圓角及邊框 — 共用 CSS token，勿為每頁創造不同樣式。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-04 | UI | 減少不必要陰影 — 利用留白及分隔線，減輕視覺噪音。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-05 | UI | 統一 Icon 線條粗幼 — 同尺寸/筆畫、aria，裝飾 icon 不被讀屏重覆。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-06 | UI | 避免所有資訊都做成大型卡片 — 密集資料用表格/清單，核心任務置前。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-07 | UI | 圖片固定合理比例 — object-fit、縮圖、載入及破圖 fallback，無 layout shift。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-08 | UI | Dashboard 重點數據清晰 — 今日待辦優先，收款與營業額區分，數字非假資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-09 | UI | 統一登入、商戶端及管理後台品牌 — icon、色彩、字體及錯誤狀態一致，不改已驗安全流程。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| UX-VIS-10 | UI | 檢查所有繁體中文翻譯及用詞 — 香港繁中、HK$、HKT、開單/留貨/寄件等詞統一，必要英文保留。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-01 | UI | 全站視覺：統一 8px spacing、按鈕高度、圓角、字重、分隔線、icon stroke；金額數字 tabular；清楚主次操作，避免全頁同時多粒 primary。 — 不同頁同一行為有一致標籤；320px 無橫溢；長中英店名可換行。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-02 | UI | 全站文字：香港繁中：「開單」「留貨」「待付款」「已付款待交收」「可售」「現貨」「下架」；HK$、HKT；Privacy Policy/Terms 提供易明繁中版本。 — 不混簡體、不用生硬翻譯；預訂/留貨、付費/授權、實物/可售定義清楚。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-03 | UI | 導覽：手機底部導覽常用頁、桌面 sidebar 既有風格；當前頁高亮、返回鍵正確、保持頁內搜尋及 scroll；清晰未提交購物籃提示。 — 切頁不丟失應保留狀態；切換店舖及登出必須清理舊店暫態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-04 | UI | 觸控及鍵盤：常用觸控區建議 44×44 CSS px；不再雙擊 zoom（已有修正），保留 pinch zoom；底部 safe-area；軟鍵盤不遮主要 CTA；numeric/decimal/email inputmode。 — iPhone/Android/iPad 真機驗收，不阻無障礙縮放；Tab、Enter、Escape 行為一致。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-05 | UI | Modal / drawer：長表單用可捲動 body、固定但不遮擋 footer、首錯 focus、返回保留非敏感值；成功關閉回到正確記錄；避免多層 modal。 — 網絡慢時按鈕 disabled + loading；無雙提交；失敗保留可安全重試狀態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-06 | UI | Loading/Empty/Error：骨架或明確載入、無商品/無訂單/無搜尋結果分開，對應 CTA；錯誤講原因及下一步；toast 不只靠顏色、不顯示 stack trace。 — 慢網、timeout、離線、401/403/409/429、500 都可理解；交易不確定提示先核對。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-07 | UI | 表單：必填/選填、例子、單位、欄位錯誤貼近輸入；金額小數限制、數量整數；取消有草稿確認；submit 後防重複。 — 0 庫存合法；負數、空白、非法金額等錯誤清楚；手機可快速輸入。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-08 | UI | 登入及註冊：短表單、顯示密碼、密碼管理器 autocomplete、錯字電郵提示、重寄倒數、驗證成功後返回原頁；服務條款與推廣 consent 分開。 — 使用個人電郵可註冊；可選電話/IG 不強迫；頁面不洩露帳戶存在。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-09 | UI | 工作台：今日要跟進先於圖表；三類任務卡片按數量與逾期、單張連結；今日零待辦顯示「今日已處理晒」；營收清楚係人工登記。 — 點一下直達正確原單；待付款、到期、待交付不重複分類或有清楚規則。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-10 | UI | 商品清單：縮圖、名稱、SKU、規格、售價、三庫存數值；網格／清單切換；上架、下架、缺貨、低庫存 filters；已下架仍屬全部款式。 — 不需要打開詳情先知有冇貨；唯讀只看允許資料；小屏仍看見主要資訊。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-11 | UI | 商品詳情／圖片：圖片比例統一、載入 placeholder、點開大圖；規格複製、第五款後仍顯示選中項；刪除改封存；成本未知有提示。 — 圖片無破裂或變形；長規格可換行；歷史訂單不受刪改影響。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-12 | UI | 庫存調整：顯示目前現貨與調整後，支持更正 0；增/減/覆蓋分明、原因、影響已預留提示；歷史異動直接可見。 — 已預留大於新庫存不可靜默超賣；拒絕時不改資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-13 | UI | 快速開單：突出搜尋框、貨號掃描、常用最近商品；選規格後加入；數量直接輸入＋加減，避免「兩個三個四個」一排；購物籃常駐合計。 — 熟手少點擊；不可超可售，數量可從超限逐步減回合法；唯讀無開單。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-14 | UI | Checkout：直接開單與留貨兩個清楚選項，預設不強逼先付款；顯示商品數、金額、運費、付款、交收；選客切換時清理舊客資料。 — 返回籃不丟失必要欄位；付款重新確認；留貨不要求已付款。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-15 | UI | 訂單成功頁：成功標題、訂單號、可售更新、查看訂單、一鍵覆核複製、繼續開單；失敗與未知結果分離。 — 只在 server receipt 確認後顯示成功；複製無自動發送。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-16 | UI | 訂單清單：狀態標籤文字+顏色；搜尋、日期及渠道；快速清 filter；數目、排序、分頁；保留 scroll、可點整列但避免誤觸。 — 未付款、留貨、待交付、已完成、取消等易辨識；空狀態合理。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-17 | UI | 訂單詳情：訂單摘要、商品、金流、交收、歷史時間線；按狀態顯示合法改單、延期、取消、付款、退款、退貨；危險按鈕放次要區。 — 不合法操作由 server 拒絕；更改前顯示影響，修改後刷新實際狀態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-18 | UI | CRM：新客、舊客、散客清楚；選客 autocomplete、無結果可新建；客戶頁歷史訂單直接開原單；同名以附加資訊識別但不暴露多餘私隱。 — 不需另搜尋原訂單；舊單不強制連結，跨店不洩漏。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-19 | UI | 付款／退款：應收、已收、欠款、退款分開，突出「請先核實到帳」；FPS 參考、收款日；部分款的累計、退款對帳。 — 無真到帳自動確認；退款不自動回補現貨；收款與 SaaS 訂閱文案分開。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-20 | UI | 寄件／交收：待寄件及待自取切換；運單號及地址按需顯示、複製；批量選取數、全選範圍、逐單錯誤；交收確認顯示正確客人。 — 未收清、未配齊不可錯誤交付；唯讀不見敏感地址。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-21 | UI | 報表：日期範圍、快速本月/上月、首尾日包含、空狀態、指標解釋；HK$ 對齊；未知毛利顯示原因；手機圖表可讀。 — 畫面、CSV、原交易對得上；跨月退款及尾數不混淆。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-22 | UI | 店舖設定：以店舖資料、員工、收款設定、安全、訂閱及用量、資料匯入匯出、私隱分類；常用優先、進階摺疊；清楚「給客人的收款」與「Tallymint 月費」。 — 新店主不用理解 API/DB 術語；角色見適合頁；敏感操作具確認。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-23 | UI | Coupon 介面：付款頁可貼上碼、移除、折扣明細、優惠價後正常價、到期、可用次數；無效碼不清除原報價。 — 優惠只改 server quote，不開通服務；刷新後仍是同一有效 DB request。 | Coupon 介面：settings → 套用優惠碼查價；顯示原價/折扣/應付/正常價/到期；不開通服務 | 付款請求頁未做 | — | ui.js; server/app.py; server/commercial_codes.py | — | 碼只影響 server quote；不寫入名額 | JS syntax; browser UI 尚待新測試 | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 付款請求頁未做 | PARTIALLY IMPLEMENTED |
| PAGE-UX-24 | UI | 兌換服務介面：獨立入口，清晰「此碼不是折扣」；預覽權益、期限、影響當前 plan；成功後可見兌換紀錄與生效日。 — 失敗不扣名額；成功無重複授權；無現金收入標記。 | 兌換服務介面：獨立入口、明示不是折扣、預覽→確認→成功、權益列表 | 真實瀏覽器操作回歸未加 | — | ui.js; server/app.py; server/commercial_codes.py | redemption_events; entitlement_grants | 明示錯誤不會扣名額；操作 idempotent | JS syntax; Python API tests pass | 見 docs/TEST_REPORT.md（本機：Python 241 項 OK／60 skip；JS 39 組＋merchant_ui＋specs PASS） | fb64011 | CI 49540485679 + Security 49540485651 success | 真實瀏覽器操作回歸未加 | PARTIALLY IMPLEMENTED |
| PAGE-UX-25 | UI | 管理員後台：頁籤、搜尋、分頁、統計定義、付款 queue、兩類碼分區；表格 mobile 卡片、時間 HKT、確認 dialog；不可批量盲目批准。 — 管理員能看清原值／新值、理由、實收與授權；出錯可重試不重複。 | admin 新增付款審核分頁（佇列、私人證明連結、批准/拒絕、歷史）；原 admin 頁保持 | admin 全頁手機/鍵盤/瀏覽器專項未驗 | — | web/admin.html | — | admin auth/audit；敏感操作確認 | admin JS syntax; server tests | admin 全頁手機/鍵盤/瀏覽器專項未驗 | afd95a5 | CI 49546147372 + Security 49546147374 success | admin 全頁手機/鍵盤/瀏覽器專項未驗 | PARTIALLY IMPLEMENTED |
| PAGE-UX-26 | UI | Landing / Demo：清晰品牌、真介面圖、行動 CTA、價格與政策一致；手機不擠成一屏；Demo banner、重設及退出；空社交連結不發布。 — 無未驗證功能、假評價或未批准收費；測分享預覽、慢網、無 SMTP 狀態。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-27 | UI | PWA / Windows：Icon、manifest、install 指引、更新提示、離線狀態、不誤稱離線可安全交易；登出清敏感 cache。 — 舊 service worker 不顯示舊價格；更新後 schema/API 相容；重啟不丟已提交資料。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |
| PAGE-UX-28 | UI | 無障礙：焦點顯示、aria-label、表單錯誤 live region、色彩對比、200% zoom、reduce motion、讀屏朗讀狀態；不只依賴顏色。 — VoiceOver/TalkBack/鍵盤實測；未做完整認證不聲稱 WCAG compliant。 | 未在本輪逐項審查／修改 | 未核對 | — | — | — | — | 未執行 | 未執行 | — | — | — | NOT REVIEWED |


## Handoff status (2026-12-15 evening)

- Latest code commits: `c6b2e60` (opt-in plain HTTP LAN dev mode + UI HTTP compatibility), `73396b1` (demo seed catalogue 122 variants/41 names + Bandit fix; CI 49548065280 & Security 49548063639 **success**), `8128b40` (persistent demo + 2-char shop URLs; earlier CI failure fixed by 73396b1), `afd95a5` (Manual Billing; CI 49546147372 & 49546147374 success), `fb64011` (policy/coupon/redemption; CI 49540485679 & 49540485651 success).
- Local running server: plain HTTP LAN mode at `http://192.168.1.30:8000` (command in HANDOFF). Default remains HTTPS localhost. Production rejects dev HTTP mode.
- Local DB repaired: shop display name `kk` now has user/shop URL `kk` at `/shop/kk`; email locally verified; password unchanged.
- Tests at handoff: Python 254 OK / 60 skipped; JS 39 groups + merchant_ui + specs PASS; Chromium/WebKit verified by CI for 73396b1; c6b2e60 CI to be checked.
- UI/UX feedback: user reports UI/UX still very poor; next active work is a visible UI/UX pass (not just backend) before deeper remaining P0–P2 verification.
- Progress remains 37 of 270 original IDs touched (see counts above); 233 NOT REVIEWED; 7 P3 deferred. Production NO-GO.

# Tallymint 最新接手 Prompt

你接手 Tallymint 商戶介面的下一輪改善。Tallymint 是供香港小店使用的店務工具。店主通常一邊跟客人傾，一邊用手機揀貨、收款、開單或留貨。所有介面決定以能否更快完成這些真實工作判斷。用香港繁體中文，保留 Tallymint 的綠色品牌、現有 HTML、CSS、Vanilla JavaScript 和 Python 架構。

## 基準與任務狀態

- 工作目錄 `F:\Kyle\Coding\Tallymint`，GitHub `Kylekk29/Tallymint`，canonical branch `main`。以你開始時新核對的 `origin/main` 和 exact-commit Actions 為準。已知 UI commit 為 `d2a92722ce063cf8dbb5f0af09f4184593f1a26d`，之前 Launcher 安全修正為 `721f20c71e0c797c3762230b6b57839840ad9e3c`。
- `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md` 定義規格，`docs/COMMERCIAL_DEVELOPMENT_TRACKER.md` 記錄每個 ID 的現況和證據，`HANDOFF.md` 說明最新交接。先跑 `python validate_tracker.py`，確認 488 個 ID，包括 270 個原始 P0–P2。做完修改用 `python validate_tracker.py --write-summary` 重新生成統計。保留每個 ID，P3 保持暫緩。
- `VERIFIED` 已達該卡驗收條件，除非新改動影響它，毋須重新實作。對 `IMPLEMENTED — TESTS PENDING` 補尚欠情境；`PARTIALLY IMPLEMENTED` 只做該列缺口；`NOT REVIEWED` 先找現有頁面、API 和測試，有實作就保留；`BLOCKED` 記低精確政策或環境依賴，繼續其他卡。完成數直接從 Tracker 讀，不能由「改過的檔案」反推。
- 原始卡中的 `J02`、`J15`、`B11`、`B15` 已列 VERIFIED，仍以最新 Tracker 為準。不要重寫已存在的 `commercial_policy.py`、`commercial_codes.py`、`billing.py`、`demo.py`、開單交易及 operation receipt。先做 `F01`、`F22`、`C12` 等下列薄弱環節。`F27` 已核對遺失回應及整頁重載後回到同一張原單、只記一筆收款；`F28` 已核對兩個獨立登入中舊購物籃不能搶佔已售最後一件。同步提交由 API 競爭測試覆蓋，批量等餘下驗收見 Tracker。
- 最近 Windows/Linux Launcher 與靜態安全檢查已有成功記錄。舊版失敗與修正後的 CI 分開記錄，最新 commit 需要自己的成功證據。看 `docs/TEST_REPORT.md` 的本輪段落，別將歷史綠燈當成最新結果。

## 開始前

1. 在 `Kylekk29/Tallymint` 的本機工作副本執行 `git status --short --branch`、`git rev-parse HEAD`、`git log -5 --oneline`，並讀 `AGENTS.md`（如有）、`HANDOFF.md` 及下列 Tracker 要求。保留一切不屬於你工作的改動。
2. 用 `python main.py --temporary` 啟動隔離站點。以 Desktop 1440px、手機 390px 及窄屏 320px 操作 `/demo`。用合成帳戶而非 Demo 驗證教學。不要登入真商戶、傳送真電郵、接觸真付款資料或改動正式設定。用改前及改後截圖記錄同一流程。
3. 修改來源 `ui.js`、`page.html`，有充分原因才修改相關測試。用 `python build_frontend.py` 重建 `Tallymint.html` 與 `web/index.html`。前端版本變更時同步更新 `web/sw.js` 的 cache 名。不要直接編輯生成檔。

## 第一項工作：開單（F01–F04、F25–F27、PAGE-UX-13–15）

- 用現有搜尋框找貨品、SKU、條碼、規格，選一款加到籃。熟手由已有貨品的購物籃直達「直接開單」。手機底部操作應保留目前件數和金額，也可直接進入結帳。要改數量才開籃。避免購物籃、底部導覽、鍵盤互相遮擋，保留 iPhone safe area 和正常雙指縮放。
- 用實際空間拍攝對比。至少驗證長商品名、同商品多規格、最後一件、下架、無圖、數量超限後減回。清單可以密集，點按區要足夠，主要動作用清楚文字。
- 結帳同一畫面清楚顯示商品、數量、應收、運費、交收和付款。預設允許待付款。只有所選交收方式需要收件人／地址時才顯示相關欄位。散客不被迫建立客戶。返回籃保留可安全保留的輸入，付款狀態重新確認。
- 一個主要動作完成一次工作。直接開單和留貨各有清楚結果。保存成功後先看單號和狀態，可從同處複製單號、預覽／複製給客人的文字、看原單或開下一張。不要自動發訊息。回應遺失時顯示核對原操作，使用現有 operation receipt/reconcile，絕不可再建一張單。

## 第二項工作：訂單（F19、F22、PAGE-UX-16–17）

- 使用現有狀態、搜尋、HKT 日期篩選及分頁。典型情境是用暱稱／貨號搜尋，再開原單核對。保持搜尋、日期、頁碼及返回焦點。切店或登出必須清掉店舖相關暫態。可改善排版，但保留穩定 order ID 和現有作用。
- 原單首屏先看單號、付款、交收、留貨和有效的下一步。商品、收支、交收、歷史各成清楚區塊。取消、退款、刪除客戶私隱、發佈公開查單連結等放次要位置並保留確認。已收款、未收款、已到期及已交收需要有可朗讀文字。用付款事件與保存快照計算，不靠視覺標籤決定業務狀態。

## 第三項工作：教學（C11–C14、PAGE-UX-08）

- 沿用 `/api/onboarding`、`onboarding_progress` 和 server revision。檢查「驗證電郵 → 店舖資料 → 加商品／匯入 → 開第一張單」每一步能直接到真實畫面。返回後顯示由 server 已保存業務資料計出的進度。按「下一步指引」只翻教學，不建立商品或交易。
- 已跳過可在設定恢復，完成後可重播，跨裝置仍讀到同一進度。遇到 409 顯示最新狀態，保留原步驟由用戶確認；不可自動再前進。教學角色只限店主。不要改試用由註冊日起計規則，練習只用獨立 Demo。

## 做完首三條流程後，按 Tracker 清理所有餘下 P0–P2

1. **工作台、商品、庫存、CRM**：逐項核對 D、E、G。優先正常店面會用到的預留與可售、零庫存、下架、搜尋、匯入預覽、補貨歷史及客戶原單。保留既有資料和不可變快照，同名客戶分開。
2. **寄件、收支、報表、設定與訂閱**：逐項核對 H、J、L 及相關技術列。確定運單、交收、出貨資格、帳簿、實收／欠款／退款、未知成本及匯出對得上原交易。付款證明必須用真實瀏覽器的 file input 測合成檔案、失敗重試、重新整理和私有存取。現有後台測過獨立管理員核對實收，補商戶送件路線。
3. **平台後台、公開首頁、Demo、Onboarding**：逐項核對 A、B、C、K。保持公共價格只顯示已批准政策；Demo 資料有獨立 DB、保存期限、每訪客隔離。後台目前以既有 API 回傳的首 1,000 商戶做分頁，需實際處理完整分頁才可宣稱可管理全平台。實收、有效授權、付費商戶和 MRR 要清楚定義，禁止以授權數充當收入。
4. **持久化、通知、監控、容量、還原與發佈**：逐項核對 M、N 及相關補充規格。沿用單 VPS、SQLite、WSGI/Gunicorn、Nginx、Docker Compose。通知 outbox 要持久、冪等、可重試，驗證用合成收件人或捕獲器。備份須隔離還原測試，容量要有可重現實測。環境未批准部署時，只能做本機／CI 驗收。
5. **綜合驗收**：逐行處理未核對的 64 個 UI 微項及 28 組逐頁要求。做依賴清點、dependency audit、可用嘅更新檢查及完整 UI/UX review。若 Kyle 指的 NCU 是 `npm-check-updates`，先列出實際依賴與候選版本；只在它適用於該依賴清單時使用，避免全域安裝或無關的 major upgrade。WebKit 測試不等於真機 Safari。Chrome／WebKit、Windows／Linux、PWA、實機、SMTP、異地備份與正式環境各自記錄實際結果。

## 商業政策與文件整理規則

- HK$68 只保留測試定價，HK$48 促銷及 AlipayHK 收款未批准。跨方案兌換與零元 Coupon 預設拒絕。保存期限和圖片 BLOB 政策未批准，Stripe 維持關閉。不要建立 P3 多倉、手動客戶合併、買家填地址連結、季度/年度訂閱、自動收款、正式 PostgreSQL 遷移或完整推廣 Dashboard。
- `README.md` 用作專案入口、`PILOT.md` 用作試用範圍、`docs/MERCHANT-GUIDE.md` 用作商戶操作、`CLOUD_ARCHITECTURE.md` 和 `docs/VPS.md` 用作技術和營運。保留權威的 `docs/MIGRATION.md`、`docs/ROLLBACK.md`、`docs/TEST_REPORT.md`、`docs/V1_RELEASE_ACCEPTANCE.md` 和 `docs/CHANGELOG.md`。`docs/README.md` 是文件索引。不要重建已移除的舊 V1 Tracker 或另開一份進度真相。
- 整理前用 `rg` 查引用。已替代的歷史草稿如只供考證，可引用 Git 歷史。保留仍被商戶或營運依賴的內容，有重複先合併再移走舊連結。禁止透露憑證或真客資料。除非 Kyle 清楚授權，不得刪除本機資料庫、帳戶、文件或其他個人檔案。
- 每批先檢查 working tree，之後落實改動、做適量驗證、重建前端、更新現行 Tracker/交接。提交與推送須沿用 Kyle 在當前會話中的授權；不得 force push、reset --hard、部署、收真錢或聯絡第三方。Production 直到正式放行仍為 **NO-GO**。

## 設計基準

付款是判斷介面清晰度的例子：Tallymint 訂閱只留「付款／續期」「輸入兌換碼」「付款記錄」三個入口。優惠碼在付款中輸入，證明在對應付款記錄提交，收據在已批准記錄查看。給客人的收款資料屬另一區。沿用這種取捨處理上面三條流程。主操作直接放在用戶當下所在的位置；合併重複確認頁、狀態文案和返回按鈕；一個常見操作避免來回兩層對話框。清楚的數字、對齊、焦點、對比、空狀態和錯誤訊息比裝飾重要。

## 不變的交易規則

庫存分為現貨、已預留、可售。留貨不收款，不能超賣。訂單原價及商品快照不可被改寫。付款確認代表店主已核實真實到帳，退款與退貨分開，運費和金額使用現有整數分算法。不要降低 tenant/role 檢查、Origin、安全 Cookie 或審計。不要接通 Stripe、上線收費、外部發送或觸碰 P3。需要改交易 invariants、實收政策、migration 或公開 API 時，先回報具體阻礙與證據，沿用目前安全預設。

## 交付和驗收

- 實際修改並重建前端，沿用既有 unit／browser fixture。至少跑一個用戶路徑：手機搜尋並加貨 → 直接開一張未付款單 → 查看同一張單及原始金額 → 回列表用條件找同一張單；獨立驗證留貨不寫收款。另外以店主驗證跳過 → reload／重新登入 → 恢復。用鍵盤從訂單詳情返回時要回到合理位置。
- 列出每個改動前／後的步驟數、哪些狀態有實際測試、哪些仍欠驗收。提供修改檔案、瀏覽器和 viewport、合成測試資料、截圖路徑及測試命令。不得用「已存在」代替驗證，不把未完整符合的 ID 標為 VERIFIED。
- 按 Tracker 分別記錄每個涉及的 ID。沒有額外指示時，保留改動在本機，交回 diff 及結果以便審核。不部署、不推送或改寫歷史。

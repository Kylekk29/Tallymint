# Tallymint 最新接手 Prompt — Complete P0–P2 execution

> **先讀最新交接：** 本文係代理執行入口，唔係狀態來源。先讀 [HANDOFF.md](HANDOFF.md) 最頂日期段落、[統一總覽](docs/PROJECT_CONSOLIDATED_SUMMARY.md) 同 [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md)；現行數字以 `python validate_tracker.py`／`task_queue.py` 輸出為準。以下舊日期小段、固定數字及舊 commit 屬**歷史紀錄**。
>
> **2026-12-16 最新權威：** [v3.1 全產品精修執行指示](Tallymint_Full_Product_Refinement_Master_Prompt_v3.1.md)（先完成 §0.1 文件治理）、[R01](Tallymint_Product_Owner_Decisions_R01.md)–[R04](Tallymint_Product_Owner_Decisions_R04.md)（R04 五項覆蓋衝突舊答案；169 項方向，非實作或驗收證據）、[UI/UX Standard](docs/UI_UX_DESIGN_STANDARD.md)。R04：只做單店；唯一店舖登入名稱同可重複公開店名分開；保留電郵驗證；唔自動建立第一張正式訂單；登入錯誤统一提示。全站正式介面統一用「貨品」。Owner 2026-12-16：本輪不以「經手人閉環」為焦點，先做其他可執行 P0。

## 2026-12-17 · V2 工作主線

以 [Product Experience V2 roadmap](docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md) 15 個工作包為新開發排序。先 TM-01–05，安全及資料 blocker 先處理 TM-10。保留舊 488 項歷史、驗收及政策，不用舊完成率判斷上線。以下舊隊列只作歷史參考。

## 歷史紀錄（以下日期小段已過時，只作來源）

## 2026-12-16 · 商品、客戶及報表

核對 6eadbf0 後的遠端更新。客戶額外欄位、圖片列表、零成本旗標已加入。未核對的新提交 CI 不可當通過。

## 2026-12-16 · 訂單與庫存

先核對最新 main 及 P0 報告，勿重寫已加入的訂單及盤點流程。E13 待處理。未批准正式部署。

## 2026-12-16 · P0

先 fetch main，參閱 docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md 的本機證據及缺口。F07 留貨延長待處理。維持 [skip ci]，不得以本機結果取代 Actions。

## 最新接續要求（先讀）

- 2026-12-16 Kyle 已將指定商品庫存、訂單管理、CRM、營運報表及直接依賴升為 P0；最新 Master Plan/Tracker 的 78 個優先級調整取代歷史 P1/P2 標籤。先完成已有實作的驗收與安全依賴，再按依賴順序完成上述商戶核心，P0 未完成不進入 P1/P2。

- Kyle 已同意 [商戶體驗與現代介面設計規範](docs/UI_UX_DESIGN_STANDARD.md)。所有 UI/UX、Onboarding、文案、Admin、Landing、PWA 批次必讀，依人性化、現代易讀、圖示優先但保留清楚文字、香港繁體中文、實際任務驗收執行；保留既有 Tracker 及安全規則，不因換皮重寫功能。具體細節及量化驗收見該文件。

- 先讀 [AGENTS.md](AGENTS.md)；以下詳細產品要求繼續有效。以當前 main、Tracker 每一列及實際測試為準。歷史基準 `7186b24dc279ef595595a668c9cad2163e8c3974` 的 CI 49558341872 及 Security 49558341669 均成功，唔代表後續提交自動通過。
- 該基準原始 270 項：4 VERIFIED、12 IMPLEMENTED — TESTS PENDING、50 PARTIALLY IMPLEMENTED、203 NOT REVIEWED、1 BLOCKED。全部 488 列：8 VERIFIED、24 pending、75 partial、371 not reviewed、1 blocked、9 deferred（7 原始 P3 + 2 補充 P3）。以執行 `python validate_tracker.py` 及 `python task_queue.py` 的當前結果為準。
- 上一次本機報告指出 ui.js 有未提交 F03 cart strip 文字修改，server/app.py 及 server/demo.py 有其他既有改動。這些未提交內容未必仍在；用 git status 和 git diff 核實，保留所有非本輪改動，不擅自 stage 或覆寫。先完成已開始的 F03，再做其他工作；如本機改動與 remote 衝突則分開處理。
- 先解決測試環境：Node Playwright 使用 CI 固定版本；缺 Chromium 時執行 `npx playwright install chromium`。不能安裝時明確記錄錯誤，照常跑單元/API/可執行測試，轉去其他不受影響的任務，而非停止整個開發。
- F27、F28 在上述基準的 **實際 Tracker 狀態仍為 PARTIALLY IMPLEMENTED**：已有個別成功交易競爭/回應遺失情景，但尚欠跨 worker、跨裝置 fencing、批量競爭及 orphan ledger 等驗收。保留既有實作、補測餘下缺口，不照搬舊交接的 VERIFIED 稱呼。
- 一輪的目標是交付可驗證的完整改動，而非重新閱讀全部文件或只改一句文字。先讀必要任務列：`python task_queue.py --ids F03 F01 F02 F04 F25 F26 F27 F28 F19 F22 C11 C12 C13 C14 J12 PAGE-UX-08 PAGE-UX-13 PAGE-UX-14 PAGE-UX-15 PAGE-UX-16 PAGE-UX-17`。之後每批用 `python task_queue.py --group original --priority P0 --limit 12`，再 P1、P2，另清 technical、micro、page。已完成列不重複開發；每個受影響 ID 都要驗收，狀態必須真實。
- 若工具支援子代理，可平行進行只讀審查或獨立檔案任務，不能讓多代理同時修改 ui.js、page.html、生成檔或 Tracker；由主代理合併、跑整合測試、驗收及提交。若不支援，直接順序實作，不因沒有子代理停工。

## 全範圍執行隊列（依賴及安全風險可調整）

| 批次 | 必核對原始 ID | 工作重點 |
|---|---|---|
| 0 | F03、F01–F04、F19、F22、F25–F28、C11–C14、J12 | 現有改動閉環、訂單核心、教學及付款證明瀏覽器驗收；實際安全 P0 先處理 |
| 1 | N01–N29、J01–J23、K04、K16–K19、B11、B15、G14–G15 | 所有剩餘 P0 安全、權限、持久化、付款與授權、並行、備份、回退、私隱；先驗收已存在功能 |
| 2 | D01–D14、E01–E21、F01–F28、G01–G10、G12–G16 | 工作台、庫存、訂單、CRM；只做未完成 P0–P2 |
| 3 | H01–H13、I01–I12、L01–L16 | 寄件、交收、回覆、對帳、營運報表 |
| 4 | J01–J23、K01–K20、C01–C18 | 訂閱、兩類碼、管理後台、註冊及新手引導 |
| 5 | A01–A18、B01–B15、M01–M15、O01–O13 | 公開網站、持久化 Demo、通知/支援、推廣及轉介；不作真實外發 |
| 6 | 全部未完 P0–P2；119 技術、64 UX、28 PAGE-UX | 跨模組驗收、測試、依賴安全、容量、文件及剩餘差距；9 個 P3 ID 繼續 DEFERRED P3 |

上述隊列可能重疊，並非要求重寫已完成的功能。Master Plan 每一列仍是完整功能規格；每次從 Tracker 取實際未完列，不可只按隊列標題宣稱整組完成。未批准政策或實機/正式環境阻礙須保留具體證據及 BLOCKED/未驗收狀態，並繼續下一獨立任務。

## 每批交付

1. 選擇一組可驗收的相關 ID，列出預期改動及測試（簡短即可），立即實作。
2. 重建前端（如有改動）並執行適用測試；錯誤先調查實際原因，避免只更改 assertion 以取得綠燈。
3. 更新每列 Current implementation、Actual gap、Dependencies、Modified files、Database changes、Security considerations、Test cases、Test results、Remaining issues。未有 exact-commit CI 證據之前保持適當 pending/partial；不能提前寫入不存在的 SHA。
4. `python validate_tracker.py --write-summary` 後再驗證。若當前 Kyle 已授權 push，只 stage 本輪檔案（含必要生成檔及測試），提交並 push 非破壞性 fast-forward；再查該 SHA 的 CI，後續用真實證據更新 Tracker。若未授權，完成本機測試及可審核 diff，不停在未驗證小改動。
5. 直接開始下一批，不反覆問是否繼續。只有真正需要商業政策批准、不可逆操作或無法安全合併時才提出具體阻礙。會話極限前保存可重現的進度、測試、未完 ID 和下一步。

目標係完成全部適用 P0–P2，而非一個會話內假裝完成所有項目。Production 仍 NO-GO；無真實付款、部署或商戶聯絡。

你接手 Tallymint 商戶介面的下一輪改善。Tallymint 是供香港小店使用的店務工具。店主通常一邊跟客人傾，一邊用手機揀貨、收款、開單或留貨。所有介面決定以能否更快完成這些真實工作判斷。用香港繁體中文，保留 Tallymint 的綠色品牌、現有 HTML、CSS、Vanilla JavaScript 和 Python 架構。

## 基準與任務狀態

- 工作目錄 `F:\Kyle\Coding\Tallymint`，GitHub `Kylekk29/Tallymint`，canonical branch `main`。以你開始時新核對的 `origin/main` 和 exact-commit Actions 為準。已知 UI commit 為 `d2a92722ce063cf8dbb5f0af09f4184593f1a26d`，之前 Launcher 安全修正為 `721f20c71e0c797c3762230b6b57839840ad9e3c`。
- `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md` 定義規格，`docs/COMMERCIAL_DEVELOPMENT_TRACKER.md` 記錄每個 ID 的現況和證據，`HANDOFF.md` 說明最新交接。先跑 `python validate_tracker.py`，確認 488 個 ID，包括 270 個原始 P0–P2。做完修改用 `python validate_tracker.py --write-summary` 重新生成統計。保留每個 ID，P3 保持暫緩。
- `VERIFIED` 已達該卡驗收條件，除非新改動影響它，毋須重新實作。對 `IMPLEMENTED — TESTS PENDING` 補尚欠情境；`PARTIALLY IMPLEMENTED` 只做該列缺口；`NOT REVIEWED` 先找現有頁面、API 和測試，有實作就保留；`BLOCKED` 記低精確政策或環境依賴，繼續其他卡。完成數直接從 Tracker 讀，不能由「改過的檔案」反推。
- 原始卡中的 `J02`、`J15`、`B11`、`B15` 已列 VERIFIED，仍以最新 Tracker 為準。不要重寫已存在的 `commercial_policy.py`、`commercial_codes.py`、`billing.py`、`demo.py`、開單交易及 operation receipt。先做 `F01`、`F22`、`C12` 等下列薄弱環節。最新 Tracker 的逐列狀態優先於下列歷史情景描述。`F27` 已核對遺失回應及整頁重載後回到同一張原單、只記一筆收款；`F28` 已核對兩個獨立登入中舊購物籃不能搶佔已售最後一件。同步提交由 API 競爭測試覆蓋，批量等餘下驗收見 Tracker。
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
- 按 Tracker 分別記錄每個涉及的 ID。沒有額外指示時，保留改動在本機，交回 diff 及結果以便審核；如 Kyle 在當前會話明確授權 commit/push，按 AGENTS.md 執行有範圍的非破壞性提交及推送。不部署或改寫歷史。

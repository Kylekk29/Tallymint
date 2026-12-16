# Tallymint — 統一專案總覽及改善優先級
更新：2026-12-16｜審查基準 [ef3d66c](https://github.com/Kylekk29/Tallymint/commit/ef3d66ca07f2462c9526255ab1091464b9a31d01)（11:14:38 HKT）
本文件整合文件索引、現行規格、交接及驗收證據，供產品負責人及開發代理快速接手。不是另一份 Tracker，不替代原有規格、測試證據或商業批准。不刪除或覆寫歷史資料。後續以最新 main 和逐項 Tracker 為準。

## 1. 核心結論
Tallymint 是香港 IG／WhatsApp 小店的營運工具，而非網店建站或大型 ERP。買家沿用原本渠道，店主用 Tallymint 找貨、開單／留貨、人工核款、寄件／交收、查數及對帳。重點由增加功能轉為完整工作流程、易用性及可信交易。
保留 Python WSGI + Gunicorn + SQLite + Vanilla JS、綠色品牌、自然 zh-HK、HKD/HKT。Windows launcher、網站、PWA 共用中央服務。PostgreSQL 僅實驗；不重寫 Vue/React/FastAPI，不進入 P3。

## 2. 現行狀態（不是功能完成率）
| 範圍 | VERIFIED | 等測試 | 部分實作 | 未審查 | 暫緩 | 合計 |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 20 | 21 | 88 | 71 | 0 | 200 |
| P1 | 3 | 20 | 33 | 73 | 0 | 129 |
| P2 | 1 | 0 | 5 | 52 | 0 | 58 |
| UI/UX | 0 | 0 | 15 | 77 | 0 | 92 |
| P3 | 0 | 0 | 0 | 0 | 9 | 9 |
| 合計 | 24 | 41 | 141 | 273 | 9 | 488 |
479 個適用 ID 中 24 正式驗收（5.0%），P0 20/200（10%）。ID 可交叉驗收，不能換算成工時、功能實作比例或發布完成率。78 個原 P1/P2 ID 已提升 P0；以最新優先級為準。
最新基準 commit 為 test: cover merchant actor compatibility and workflow integration [skip ci]。查 exact-head push Actions 返回空清單；不能用歷史綠燈代替。Production NO-GO。

## 3. 已有能力與驗收缺口
| 模組 | 文件記錄的現有能力／近期實作 | 優先補足 |
|---|---|---|
| 商品及庫存 | 商品/規格/分類、多圖、複製、批量改價及到貨、盤點、CSV/單頁純值 XLSX、供應商、異動歷史 | 同 SKU 並行、零庫存、可售三數一致、實機掃碼/HEIC、匯入大檔及錯誤、圖片引用/還原 |
| 開單及留貨 | 分開入口、購物籃、散客、無付款留貨、期限延長、部分未付款取消、重複提交核對 | OR-01/ST-02/F27/F28/N19；跨裝置/worker、到期競爭、失敗無孤兒帳簿、真正熟手時間 |
| 訂單及款項 | 歷史快照、標籤、備註、複製、付款分次/沖銷、退款及實物退回區分、列印 | F14/PAY-04 跨月沖銷；F15/OR-06 部分取消；F11 已付款改單政策待批准；所有金流與庫存逐筆核對 |
| 員工及日結 | 最新批次新增 staff_profiles、顯示名稱、服務端 merchantActorV1、訂單/金流/庫存經手人及日結 | F19 完整事件（修改/延期/交收等）、同名改名/移除重建、跨店/偽造、舊資料未知、備份還原、全 API/browser |
| CRM | 獨立客戶 ID、歷史訂單、標籤、匯入及店主受限匯出、封存 | 手機、私隱、舊單、未完成單、欠款和跨期對帳 |
| 工作台/報表 | 待付款/留貨/交收/庫存待辦；渠道快照、年度分析、庫存估值、日結、CSV | 原單與報表/匯出一致，未知成本不作零，開單人與收款人分開，HKT 跨日跨期 |
| 新手/公開 Demo | DB onboarding_progress、獨立持久化 Demo 24h、可重設、註冊驗證 | C12 跨裝置/還原、空店/真實任務、320px、唯讀、試用到期；不混入真商戶資料 |
| 訂閱/管理後台 | 14 日新試用、保留舊到期、人工付款證明/核款、優惠碼/服務兌換/推薦分開 | 真實測試信箱、MFA、證明私有存取、完整權限及分頁；正式價格/付款政策待批 |
| 營運安全 | tenant/role/entitlement/Origin、revision CAS、receipt、到期 worker、加密備份、私有營運狀態 | N05–N07 獨立異地取回與還原、告警、RPO/RTO、實際部署驗收 |
功能在程式或局部測試中存在不等於正式 VERIFIED。具體狀態以 Tracker 每列為準。

## 4. 最新測試與阻礙
- 歷史 6a88905–af8bab5：Python SQLite/實驗 PG 346 項（345 PASS、1 SKIP）；41 JS groups、Chromium 38 PASS、P2 Chromium 2 路、launcher/tracker 各 6；未跑該批 WebKit/實機/新 CI。
- 78bc2c2–6eadbf0：45 JS groups PASS、11 圖片/規格相關測試 PASS；未重跑全 browser/PG。
- 最新經手人批次：隔離 Python 8/8 PASS；V8 替身核心 5/5 PASS、語法解析及 helper PASS；非完整 Node/WSGI/PG/瀏覽器。新增 staff/API/browser regression 未執行。原交接記錄 DNS 阻止完整 clone。
- 新版 CI 無 push run；本報告不執行新測試，不提升任何狀態。
- F19 的 Actual gap 仍含新增可信快照之前的缺口，F05 仍含舊文案描述；ST-02 已有局部測試但保持 NOT REVIEWED；須先核實實作再更新現況/歷史欄，不憑文案提升 VERIFIED。
- Master Plan/Tracker 為逐項規格；HANDOFF/DEEPSEEK_HANDOFF 包含歷史計數和接續指示，不能把較早數字當成當前進度。最新正式放行文件為 NO-GO。

## 5. 建議執行批次（不新增需求 ID，不更改優先級）
1. 完整 worktree、canonical build、全 Node/Python/API/SQLite/PG（實驗）、Chromium/WebKit；先修最新整合回歸。與 owner 核對 CI quota 限制後再安排 exact-code CI。F19/OR-01/ST-02/N19/F27/F28。
2. 店主及兩名員工完整工作日：開單、無付款留貨、分次收款、交付、退款/退貨、盤點、日結及 CSV。驗證歷史 actor、同名、改名、跨店、斷線和最後一件。F14/PAY-04/F15/OR-06；F11 先確認政策。
3. 商品與客戶日常工作、工作台/報表；按角色驗收真實任務、匯入/匯出/搜尋、HKT、報表對帳。P0 剩餘項逐行處理。
4. UI/UX：同一工作流程內統一元件、圖示與文字、清晰單一主動作、手機底部操作、44px 觸控、320px/200% zoom、鍵盤、真機及新手/熟手/唯讀測試。以 UI_UX_DESIGN_STANDARD 的目標為準，未實測不得宣傳：首件商品至首單 3 分鐘內、熟手簡單單 20 秒內、商品搜尋 5 秒內。
5. 備份與放行：隔離 Compose、HTTPS/SMTP/MFA、異地加密還原、權限/交易對帳、告警實收及 RPO/RTO；完成政策及實機驗收後才由 owner 放行。然後按批准安排 3 間試點、2 間重複使用、1 間付費；現時未確認達標。
6. 清理 P1/P2、92 UI/UX 驗收；不無限擴張功能。逐 ID 保留證據。

## 6. 商業及安全邊界
新公開註冊由註冊日起計 14 日，既有到期日不改；HK$68 為未批准測試價，HK$48/AlipayHK/跨方案兌換/零元優惠等未批准，Stripe off。人工 FPS/銀行轉帳核實不等於代收款；客戶付款與平台費分開。保存期限/BLOB 等政策待批。P3、正式部署、真收費、外發訊息及商戶聯絡不在本輪。
保留 HTTPS、CSRF、server-side 權限、tenant 隔離、整數金額、不可變成交及帳簿快照、原子交易、revision/receipt/fencing；未知交易先核對原單；未知舊經手人不補造。SQLite 為目前正式儲存基準，私有附件保留持久儲存。不可用舊寫入端直接覆蓋新版欄位。

## 7. 文件整合索引（閱讀路徑）
| 文件 | 角色及摘要 |
|---|---|
| [README](../README.md) / [文件索引](README.md) | 專案入口、啟動、政策、操作及相關文件 |
| [AGENTS](../AGENTS.md) | 代理規則、ID 驗收、開發安全、build/commit |
| [HANDOFF](../HANDOFF.md) / [DEEPSEEK_HANDOFF](../DEEPSEEK_HANDOFF.md) | 最新交接與歷史進度；只取最新有效指示，不複製歷史數字 |
| [Master Plan](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) / [Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) | 規格與逐 ID 證據唯一依據，488 項完整保留 |
| [UI/UX Standard](UI_UX_DESIGN_STANDARD.md) / [UI Audit](UI_UX_AUDIT.md) / [Workflow Audit](MERCHANT_WORKFLOW_AUDIT.md) | 品牌、元件、逐頁、使用者及經手人營運閉環 |
| [P0 Acceptance](P0_COMMERCIAL_ACCEPTANCE_REPORT.md) / [Test Report](TEST_REPORT.md) / [Changelog](CHANGELOG.md) | 實作批次、測試、缺口與歷史版本 |
| [Merchant Guide](MERCHANT-GUIDE.md) / [Pilot](../PILOT.md) | 真實工作流程、虛構 Demo、試點成功條件 |
| [Architecture](../CLOUD_ARCHITECTURE.md) | WSGI、revisioned documents、API、SQLite、實驗 PG、交易及私隱 |
| [VPS](VPS.md) / [Deployment Checklist](DEPLOYMENT_CHECKLIST.md) / [Release Acceptance](V1_RELEASE_ACCEPTANCE.md) | 127.0.0.1:5555 upstream、Nginx HTTPS、部署/放行驗收 |
| [Migration](MIGRATION.md) / [Rollback](ROLLBACK.md) / [PG Recovery](POSTGRES_RECOVERY.md) | 保留舊單/歷史；隔離備份與復原；PG 非正式 |
| [Email Guide](EMAIL-GUIDE.html) | SMTP、自動驗證與重設、人工收件及回覆 |

## 8. 開發工作方式與文件改善
本摘要是快速入口，後續建議 README 或 docs/README 加入口；保留原始文件，不物理合併全部規格及歷史，避免丟失證據。所有進度由 Tracker 生成；HANDOFF 頂部只放當前狀態、阻礙、下一個 ID，歷史按日期保留。測試數字必附 commit、範圍、環境及 NOT RUN。現行文件中有過時歷史描述，先修語義及證據鏈再考慮重組。
原始碼審查入口：main.py、build_frontend.py、page.html、core.js、ui.js、server/app.py、server/managed_validation.py、server/staff.py、compose.yaml、.github/workflows/ci.yml。ui.js 約 2536 行、app.py 約 1609 行，建議按業務責任漸進拆分而非全面重構。生成 HTML 不直接修改。使用 task_queue.py 選擇小批 ID，validate_tracker.py 核對；完成後記錄真實測試、生成資產及 commit。
審查範圍為已讀的文件索引所列文件、交接、規格、Tracker 和主要來源檔摘要，不聲稱逐行審計全 repo、執行產品或全量測試；GitHub 連接器未提供完整 tree，本摘要不保證涵蓋未索引檔案。

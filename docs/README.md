# Tallymint 文件索引

**快速接手：** [統一專案總覽及改善優先級](PROJECT_CONSOLIDATED_SUMMARY.md) — 產品定位、現況數字、能力／缺口、架構、政策、文件導讀及下一步。[Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) 係逐 ID 狀態及證據嘅唯一權威；[Master Plan](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) 定義需求。`TEST_REPORT`、`P0_COMMERCIAL_ACCEPTANCE_REPORT`、workflow／UI audit、`CHANGELOG` 係歷史證據，唔代表現行狀態。

## 產品負責人決策及執行指示

- [v3.1 全產品精修執行指示](../Tallymint_Full_Product_Refinement_Master_Prompt_v3.1.md) — 最新工作方式、§0.1 文件治理、P0 疊代次序及安全界線。
- [R01 產品方向及核心 UI/UX](../Tallymint_Product_Owner_Decisions_R01.md) ・ [R02 資訊架構、設計系統及回饋](../Tallymint_Product_Owner_Decisions_R02.md) ・ [R03 帳戶、登入及 Onboarding](../Tallymint_Product_Owner_Decisions_R03.md) ・ [R04 最新修訂及貨品／庫存／匯入決策](../Tallymint_Product_Owner_Decisions_R04.md) — 169 項方向，R04 五項覆蓋衝突舊答案；**決策係方向，唔等於已實作或已驗收，亦唔新增 Tracker ID**。
- [商戶體驗與現代介面設計規範（UI/UX）](UI_UX_DESIGN_STANDARD.md) — owner 同意嘅長期設計方向；所有 UI/UX 工作必讀。
- [工作狀態快照](WORKING_STATUS.html) — 2026-12-16 21:22 HKT 嘅開發狀態頁；非驗收證明。

## 店主及試用

- [店主使用手冊](MERCHANT-GUIDE.md) — 註冊、開單、貨品／庫存、寄件、員工及訂閱付款。
- [試點指引](../PILOT.md) — 示範步驟、試用安排及商戶驗收。

## 部署及營運

- [系統架構](../CLOUD_ARCHITECTURE.md) — WSGI、revisioned documents、API、SQLite、實驗 PostgreSQL、交易及私隱。
- [VPS 上線手冊](VPS.md) — Nginx、Docker Compose、SQLite 及日常巡檢。
- [電郵操作指南](EMAIL-GUIDE.html) — SMTP、收件、驗證及重設密碼流程。
- [部署驗收清單](DEPLOYMENT_CHECKLIST.md) — 逐次部署演練。
- [正式放行條件](V1_RELEASE_ACCEPTANCE.md) — 真實商戶資料及收費嘅放行要求，目前 **NO-GO**。
- [遷移與資料相容](MIGRATION.md) 及 [回退與還原](ROLLBACK.md) — 版本升級、備份驗證及復原演練。
- [PostgreSQL 還原演練](POSTGRES_RECOVERY.md) — 只供隔離實驗；正式環境沿用 SQLite。

## 開發、驗收及歷史紀錄

- [AGENTS](../AGENTS.md) — 開發規則、ID 驗收、build／commit 及安全不變條件。
- [HANDOFF](../HANDOFF.md) — 最新交接（以頂部日期段落為準）；舊段落按日期保存為歷史。
- [DEEPSEEK_HANDOFF](../DEEPSEEK_HANDOFF.md) — 代理執行入口及歷史提示；狀態以 HANDOFF 頂部及 Tracker 為準。
- [商業開發追蹤（Tracker）](COMMERCIAL_DEVELOPMENT_TRACKER.md) — 488 個 ID 嘅逐項狀態同證據；功能要求見 [商業開發計劃（Master Plan）](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md)。
- [測試報告](TEST_REPORT.md) — 累積批次測試證據；[變更紀錄](CHANGELOG.md) — 版本歷史。
- [P0 商業驗收紀錄](P0_COMMERCIAL_ACCEPTANCE_REPORT.md) — **歷史快照（6a88905）**；靜態數字已過時，現況以 Tracker 為準。
- [店主日常營運體驗審查](MERCHANT_WORKFLOW_AUDIT.md) — **歷史快照（2026-12-16，bec4f4a）**；部分 gap 已被及後批次修正，唔係現行 gap 清單。
- [UI/UX 審查（2026-12-14）](UI_UX_AUDIT.md) — **歷史快照**；同 2026-12-16 workflow audit 係不同文件。

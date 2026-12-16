# Tallymint 文件索引

**快速接手：** [統一專案總覽及改善優先級](PROJECT_CONSOLIDATED_SUMMARY.md) — 整合目前產品、架構、驗收、商業限制、文件及下一階段工作；實際進度以最新 Tracker 為準。

## 店主及試用

- [店主使用手冊](MERCHANT-GUIDE.md)涵蓋註冊、開單、庫存、寄件及訂閱付款。
- [試點指引](../PILOT.md)提供示範步驟、試用安排及商戶驗收。

## 部署及營運

- [VPS 上線手冊](VPS.md)說明 Nginx、Docker Compose、SQLite 及日常巡檢。
- [電郵操作指南](EMAIL-GUIDE.html)涵蓋 SMTP、收件及驗證和重設密碼流程。
- [部署驗收清單](DEPLOYMENT_CHECKLIST.md)用於逐次部署演練。
- [正式放行條件](V1_RELEASE_ACCEPTANCE.md)記錄真實商戶資料及收費的放行要求，目前為 **NO-GO**。
- [遷移與資料相容](MIGRATION.md)及[回退與還原](ROLLBACK.md)用於版本升級、備份驗證和復原演練。

## 開發與歷史紀錄

- [商戶體驗與現代介面設計規範（UI/UX）](UI_UX_DESIGN_STANDARD.md)：產品負責人同意的長期設計方向，包括人性化新手引導、圖示優先、香港繁體中文、逐頁實作及驗收；所有後續介面工作必讀。

- [商業開發追蹤](COMMERCIAL_DEVELOPMENT_TRACKER.md)逐項記錄任務狀態和證據。功能要求見[商業開發計劃](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md)。
- [開發交接](../HANDOFF.md)和[系統架構](../CLOUD_ARCHITECTURE.md)說明當前開發基準及實作。
- [測試報告](TEST_REPORT.md)、[UI/UX 審查](UI_UX_AUDIT.md)及[變更紀錄](CHANGELOG.md)保留測試證據、審查結果及版本歷史。
- [PostgreSQL 還原演練](POSTGRES_RECOVERY.md)僅供隔離實驗。正式環境沿用 SQLite。

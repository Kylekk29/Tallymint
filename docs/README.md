# Tallymint 文件索引

由 [README.md](../README.md) 開始：入門、本機啟動、帳戶行為及安全標準。部署就睇 [DEPLOY.md](../DEPLOY.md) 及 [VPS.md](VPS.md)。

## 部署及營運

- [DEPLOY.md](../DEPLOY.md) — GitHub → Server 最短部署流程，環境變數、Nginx、首次管理員、SMTP 及更新。
- [FRESH_DOCKER_DEPLOY.md](FRESH_DOCKER_DEPLOY.md) — 全新空 database 的 Docker Compose 部署指南（包括全庫商戶目錄、管理員及商戶 MFA 操作）。
- [ADMIN_CLI.md](ADMIN_CLI.md) — 伺服器 operator 用商戶帳戶 CLI：列出、檢查、確認刪除、operator-CLI 刪除復原及操作紀錄。
- [VPS.md](VPS.md) — 完整 VPS／Docker Compose／Nginx／SQLite runbook、巡檢及故障排除。
- [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) — 每次部署及開放試點前逐項檢查。
- [ROLLBACK.md](ROLLBACK.md) — 備份、回退、還原步驟。
- [POSTGRES_RECOVERY.md](POSTGRES_RECOVERY.md) — 實驗性 PostgreSQL adapter 隔離還原演練；正式環境仍用 SQLite。
- [MIGRATION.md](MIGRATION.md) — 版本升級、資料相容及 schema 注意事項。
- [EMAIL-GUIDE.html](EMAIL-GUIDE.html) — SMTP、寄件、驗證／重設電郵及送達檢查。
- [V1_RELEASE_ACCEPTANCE.md](V1_RELEASE_ACCEPTANCE.md) — 正式放行條件；現時 **NO-GO**。

## 商戶及試點

- [MERCHANT-GUIDE.md](MERCHANT-GUIDE.md) — 店主由註冊到開單、庫存、付款、交收及訂閱。
- [V2_PILOT_GUIDE.md](V2_PILOT_GUIDE.md) — Product Experience V2 受控試點設定。
- [PILOT.md](PILOT.md) — 試點安排及虛構資料演練。

## 產品、設計及開發證據

- [PRODUCT_EXPERIENCE_V2_ROADMAP.md](PRODUCT_EXPERIENCE_V2_ROADMAP.md) — 現行 outcome-based 工作隊列（TM-01–TM-15）。
- [COMMERCIAL_DEVELOPMENT_TRACKER.md](COMMERCIAL_DEVELOPMENT_TRACKER.md) — 488 個 ID 的逐項狀態及驗收證據；需求見 [Master Plan](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md)。
- [UI_UX_DESIGN_STANDARD.md](UI_UX_DESIGN_STANDARD.md) — 商戶體驗及 UI/UX 實作／驗收標準。
- [TEST_REPORT.md](TEST_REPORT.md) — 累積測試證據；[CHANGELOG.md](CHANGELOG.md) — 版本歷史。
- [HANDOFF.md](../HANDOFF.md) — 最新交接（頂部日期段落為準）。
- [AGENTS.md](../AGENTS.md) — 開發、安全不變條件及 commit／push 規則。
- [CLOUD_ARCHITECTURE.md](CLOUD_ARCHITECTURE.md) — WSGI、revisioned documents、API、SQLite 及私隱設計。

## 產品負責人決策（方向，不等於已驗收）

- [R01](archive/Tallymint_Product_Owner_Decisions_R01.md) · [R02](archive/Tallymint_Product_Owner_Decisions_R02.md) · [R03](archive/Tallymint_Product_Owner_Decisions_R03.md) · [R04](archive/Tallymint_Product_Owner_Decisions_R04.md)。
- R04 的五項修訂覆蓋舊衝突方向；最新 owner 指示（例如獨立登入名稱與可重複公開店名、延後電郵驗證）以 HANDOFF 頂部及現行測試為準。

# Tallymint · 香港小店管家

Tallymint 係一個俾香港 Instagram／WhatsApp 小店用嘅營運系統：貨品、庫存、訂單、留貨、收款、交收、客戶、報表，以及自願 opt-in 嘅試用／付款管理。介面以香港繁體中文及 HKD／HKT 為先；技術棧係 Python WSGI + SQLite（另有實驗性 PostgreSQL adapter，未供正式使用）+ Vanilla JS PWA。

> **現況：Pilot-ready 開發／驗收中；Production 仍然 NO-GO。** 目前只可用虛構資料進行受控試點，唔可以當成已批准正式收款、正式部署或已通過實體手機／正式 SMTP 驗收。

## 最快開始（本機）

需要 Python 3.12+、Node.js 22+（只係測試／build 用）。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r server\requirements.txt
.\.venv\Scripts\python.exe main.py --temporary
```

開啟終端印出嘅網址（預設 **http://localhost:8000**）。`--temporary` 用即棄資料；想保留本機資料就省略 `--temporary`（資料放喺 Git-ignored `db/`）。本機持久 DB 每次啟動前會先備份一份 SQLite 副本到 `db/backups/<timestamp>/`（本機虛構資料用、未加密）。`main.py` 預設啟動 direct plain HTTP 開發 app；正式環境嘅 HTTPS 由 Nginx 終止，唔係由 Python 起 TLS。終端亦會印出臨時 `/admin` password。

- 示範店：`/demo`（虛構資料，與正式店舖分開）
- 註冊／登入：`/login`、`/register`
- 管理後台：`/admin`

### 本機 Email

- 如果 project root 有 Git-ignored `.env`，並填齊 `TALLY_SMTP_*`（例如 Resend），`main.py` 會用該 SMTP 真寄驗證／重設／改電郵確認郵件；啟動 log 會顯示 `Email delivery: SMTP configured in .env`。
- 未填 SMTP 時會用本地預覽：電郵內容只會印到 server 終端／log，標示 `[LOCAL EMAIL PREVIEW — NOT SENT]`，唔會真寄。
- **唔好 commit `.env`、API key、密碼、備份金鑰或商戶資料。** 本機亦只應用虛構資料。

## 帳戶、驗證與安全行為

- **獨立登入名稱（R04）**：每個新註冊必須有明確、唯一嘅 login name；公開店舖名稱可以重複，唔會用嚟辨識帳戶。舊有相容登入 Modal 及 legacy Tallymint-1 加密帳戶登入 UI 已按 owner 指示移除；舊資料唔會刪除，原有備份匯入流程仍保留。
- **延後電郵驗證**：未驗證嘅店主可以登入、入貨、落單、用 onboarding、改登入電郵同用設定；畫面會持續提醒驗證。完成驗證或更改電郵確認後，提示會消失。
- **Origin／CSRF**：`127.0.0.1`、`localhost`、`tallymint.shop` 嘅 HTTP 及 HTTPS Origin（任何有效 port）一律納入 trusted origin；其他來源只可經 `TALLY_ALLOWED_ORIGINS` 加入精確 HTTPS Origin。Wildcard、path、credentials 同錯誤 port 會被拒；所有寫入請求都用同一 server-side guard。
- **限流**：每個帳戶每個操作有獨立 rolling 15 分鐘 bucket，預設 10 次（`TALLY_ACCOUNT_ACTION_LIMIT` 可調）。登入／註冊分開計算；已登入 POST/PUT 以 method + normalized path 計算。原有 IP、登入、重設、驗證限制保留。
- **交易不變條件**：持久 SQLite 為準、租戶／角色／權限由 server 驗、整數分金額、庫存分現貨／已預留／可售、留貨唔當收款、退款與實物退貨分開、原單價格不可改寫。詳見 [雲端架構](docs/CLOUD_ARCHITECTURE.md) 及 [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md)。

## 上 Server／部署

完整部署步驟見 **[DEPLOY.md](DEPLOY.md)**；深入設定、Nginx、更新、備份、還原及故障排查見 [docs/VPS.md](docs/VPS.md)。部署只需要 repository 內已追蹤嘅程式、`compose.yaml`、`Dockerfile`、`.env.example`、`Caddyfile`／Nginx 設定及 ops runbooks；`node_modules/`、`.venv/`、`db/`、測試 artefacts 同 `.env` 都唔應上傳或 commit。

最短流程：

```bash
git clone https://github.com/Kylekk29/Tallymint.git /opt/tallymint
cd /opt/tallymint
umask 077
cp .env.example .env
# fill domain, admin token, MFA key, backup key, SMTP and optional backup storage
docker compose config --quiet
docker compose up -d --build
curl -fsS http://127.0.0.1:5555/api/health
```

正式部署仍要由 Kyle 完成 Nginx HTTPS、DNS／SMTP、MFA、加密異地備份、還原演練、實機測試及正式放行決定；**呢個 repo 唔會自動批准 production 或 live charging**。

## 文件導覽

| 目的 | 文件 |
| --- | --- |
| 部署（本機 → GitHub → Server） | [DEPLOY.md](DEPLOY.md) |
| 全新 Docker／fresh database 上線 | [docs/FRESH_DOCKER_DEPLOY.md](docs/FRESH_DOCKER_DEPLOY.md) |
| VPS／Nginx／Compose 全套 runbook | [docs/VPS.md](docs/VPS.md) |
| 上 Server 前逐項檢查 | [docs/DEPLOYMENT_CHECKLIST.md](docs/DEPLOYMENT_CHECKLIST.md) |
| 備份、回退、還原 | [docs/ROLLBACK.md](docs/ROLLBACK.md)、[docs/POSTGRES_RECOVERY.md](docs/POSTGRES_RECOVERY.md) |
| 商戶操作 | [docs/MERCHANT-GUIDE.md](docs/MERCHANT-GUIDE.md) |
| Email／SMTP／寄件 | [docs/EMAIL-GUIDE.html](docs/EMAIL-GUIDE.html) |
| 目前狀態、證據與風險 | [HANDOFF.md](HANDOFF.md)、[docs/TEST_REPORT.md](docs/TEST_REPORT.md)、[docs/V1_RELEASE_ACCEPTANCE.md](docs/V1_RELEASE_ACCEPTANCE.md) |
| 產品工作隊列 | [docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md](docs/PRODUCT_EXPERIENCE_V2_ROADMAP.md) |
| 逐 ID 需求／驗收 | [docs/COMMERCIAL_DEVELOPMENT_TRACKER.md](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md)、[Master Plan](Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) |
| 設計及開發規則 | [docs/UI_UX_DESIGN_STANDARD.md](docs/UI_UX_DESIGN_STANDARD.md)、[AGENTS.md](AGENTS.md) |

## 開發者驗收

```powershell
.\.venv\Scripts\python.exe build_frontend.py
node test.cjs
.\.venv\Scripts\python.exe local_acceptance.py --timeout 1200
```

首次做 browser tests 要安裝與 CI 對齊嘅依賴（見 [`.github/workflows/ci.yml`](.github/workflows/ci.yml)）：

```powershell
npm install --no-save --no-package-lock playwright@1.57.0 jsqr@1.4.0
npx playwright install chromium
```

`local_acceptance.py` 會用 committed snapshot 跑 build parity、Python tests、JS suites、landing/track/catalogue、真實 Chromium 認證頁、merchant browser 及 P2 browser。`tests/auth_pages.cjs` 覆蓋獨立登入／註冊、R04、延後驗證、改電郵、MFA／重設、邀請制及三步 onboarding。實體 iPhone／Android、真 SMTP 失敗情境、正式 staging 及異地還原仍然要另外做，唔可以當成本機 Chromium PASS。

## 專案結構

```text
server/                  Python WSGI API、SQLite migrations、billing、backup/restore
web/                     standalone public/auth/admin/legal pages + generated PWA app
ui.js / core.js / page.html   canonical merchant UI source
build_frontend.py        build Tallymint.html and web/index.html
compose.yaml / Dockerfile  production-shape deployment (Nginx terminates TLS)
tests/                   unit + real Chromium tests
docs/                    runbooks, product guide, acceptance evidence
```

`Tallymint.html`、`web/index.html` 係 generated assets；唔好直接改，改源碼後跑 `python build_frontend.py`。

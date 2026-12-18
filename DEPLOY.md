# Tallymint — GitHub → Server 部署指南

呢份係最短、可直接照做嘅部署 guide。目標係由乾淨 GitHub `main` 上到一部有 Nginx + Docker Compose 嘅 Linux VPS，行一個可用嘅受控試點環境。**正式 production 仍係 NO-GO**：完成 [V1 放行要求](docs/V1_RELEASE_ACCEPTANCE.md)、Kyle 實機／SMTP／備份／私隱驗收及獨立放行之前，只可用虛構資料。

如你由**全新空 database** 開始、想用 Docker Compose 為 server 做一次 fresh deployment，請跟 [全新 Docker／fresh database 上線指南](docs/FRESH_DOCKER_DEPLOY.md)。呢份檔案已包含新嘅全庫商戶搜尋、具名管理員 MFA 及商戶認證器更新操作；唔需要舊資料 migration。

想睇完整設定、Nginx log format、巡檢、回退、還原及故障排查，請睇 [docs/VPS.md](docs/VPS.md) 同 [docs/ROLLBACK.md](docs/ROLLBACK.md)。

## 0. 你需要準備

- 一部 Linux VPS（Docker Engine + Compose v2 已安裝）。
- 已指去 VPS IPv4 嘅網域，例如 `tallymint.shop`；主機已有有效 TLS 憑證及 Nginx。
- 防火牆只開 80／443；**唔好**將 5555 對外開放。
- 一個已驗證寄件地址及 SMTP 憑證（例如 Resend：`smtp.resend.com:587`, `TALLY_SMTP_USER=resend`）。
- 如要異地備份：一個私有 S3-compatible bucket 同連線資料。
- 三個獨立 secret：`TALLY_ADMIN_TOKEN`、`TALLY_MFA_KEY`、`TALLY_BACKUP_KEY`。用密碼管理器／VPS secret store 保存 `TALLY_MFA_KEY`；還原時要用返同一個。

## 1. 上傳程式碼

最簡單係直接由 GitHub clone；repository 已經係可部署源碼（`Dockerfile`、`compose.yaml`、`.env.example` 同 server 程式都在內）。

```bash
sudo mkdir -p /opt/tallymint
sudo chown "$USER":"$USER" /opt/tallymint
git clone https://github.com/Kylekk29/Tallymint.git /opt/tallymint
cd /opt/tallymint
```

> 如你 prefer 用壓縮包上傳，只需打包 tracked source（例如 `git archive --format=tar.gz -o /tmp/tallymint.tar.gz HEAD`），解壓去 `/opt/tallymint`。**唔好**上傳 `.env`、`.git`、`.venv/`、`node_modules/`、`db/`、`.local-pilot/`、`browser-artifacts/`、任何 `tallymint-dev-*`、`tally-acceptance-*`、臨時 DB、zip／log。Dockerfile 已經用 `.dockerignore` 隔離本地 artefacts。

## 2. 建立 `.env`

```bash
cd /opt/tallymint
umask 077
test -f .env || cp .env.example .env
chmod 600 .env
```

用私人編輯器填 `.env`，唔好貼出 secret、唔好 commit：

| 變數 | 用途 |
| --- | --- |
| `TALLY_DOMAIN` | 只填細寫網域，例如 `tallymint.shop`（不要 `https://` 或 path）。 |
| `TALLY_ADMIN_TOKEN` | `openssl rand -hex 32` 產生；首次 `/admin` 登入用。 |
| `TALLY_MFA_KEY` | `openssl rand -base64 32` 產生；與 backup key 及 admin token 不同；備份／還原時要保存原值。 |
| `TALLY_BACKUP_KEY` | 另一個 `openssl rand -base64 32`；只放密碼管理器及備份系統，唔好同資料放同一處。 |
| `TALLY_ACCOUNT_V2=1`, `TALLY_REQUIRE_EMAIL_VERIFICATION=1` | 啟用 managed accounts 及驗證郵件。`TALLY_OPEN_SIGNUP=1` 公開試用；設 `0` 就只在 `/admin` 發一次性邀請碼。 |
| `TALLY_SMTP_HOST`, `TALLY_SMTP_PORT`, `TALLY_SMTP_USER`, `TALLY_SMTP_PASSWORD`, `TALLY_SMTP_FROM`, `TALLY_SMTP_REPLY_TO`, `TALLY_SMTP_STARTTLS` | 真實驗證／重設／改電郵確認郵件。587 用 STARTTLS 或 465 用 TLS。`FROM` 要係已驗證寄件身份。 |
| `TALLY_ACCOUNT_ACTION_LIMIT` | 每帳戶每操作 rolling 15 分鐘限流，預設 `10`；只用整數 `1–100000`。 |
| `TALLY_ALLOWED_ORIGINS` | 選填。`127.0.0.1`、`localhost`、`tallymint.shop` 的 HTTP／HTTPS 已內建 trusted；其他來源要加精確 HTTPS origin（逗號分隔）。 |
| `TALLY_S3_*` / `TALLY_BACKUP_S3_BUCKET` | 私有圖片儲存及異地備份；異地備份唔可以只用 `TALLY_S3_BUCKET` 代替。 |
| `TALLY_ENABLE_STRIPE=0` | 保留 0；目前係手動 FPS／轉帳 Billing Centre，未接自動收費。 |

**提示：** 本機 `python main.py` 會讀 project root `.env` 入面以上 `TALLY_SMTP_*` 設定去真寄帳戶電郵；沒有完整 SMTP 就只喺 log 印 `[LOCAL EMAIL PREVIEW — NOT SENT]`。只喺本機 `.env` 放你嘅測試資料；唔好把 `.env` commit。

## 3. 啟動 app + expiry + backup

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:5555/api/health
```

`app` 健康後 `expiry` 及 `backup` 才會啟動。Docker Compose 預設只 bind `127.0.0.1:5555`；公開 HTTPS 只可以由 Nginx 入。

首次備份成功後檢查：

```bash
docker compose exec -T backup python server/backup.py --check
docker compose logs --tail 40 app backup expiry
```

## 4. Nginx HTTPS 反代

在現有 Nginx HTTPS server（有效憑證）加入以下設定；對外 HTTP 應轉 HTTPS。

```nginx
client_max_body_size 100m;
add_header Strict-Transport-Security "max-age=31536000" always;
location / {
    proxy_pass http://127.0.0.1:5555;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto https;
    proxy_read_timeout 125s;
    proxy_cache off;
}
```

**必須**由 Nginx 設定／覆寫 `X-Real-IP`，唔好信任客戶端自行提供的 header。若前面有 CDN，要先只信任指定 proxy 並還原真實 IP。設定好之後：

```bash
sudo nginx -t
sudo systemctl reload nginx
curl -fsS https://tallymint.shop/api/health
```

完整 Nginx log format、防火牆、巡檢同版本更新見 [docs/VPS.md](docs/VPS.md)。

## 5. 首次管理員設定

1. 只由受限制網絡／VPN 開 `https://tallymint.shop/admin`，用 `.env` 嘅 `TALLY_ADMIN_TOKEN` 登入。
2. 先設定自訂管理員密碼；重新登入並啟用個人管理員 + TOTP MFA。
3. 記低／保存一次性復原碼。確認初始 token 已失效。
4. 透過 `/api/admin` 或 `/admin` UI 管理店舖授權；唔好將後台或 token 公開。

## 6. 對外試點驗收（上線前必做）

用**虛構資料**及你控制嘅測試收件箱完成：

- 開 `https://tallymint.shop/register`，建立店舖；用 `login`／電郵登入，確認錯誤訊息、驗證信（如 SMTP 已配置）及改電郵流程。
- 未驗證店主可直接入店舖、加入貨品、落單；畫面會顯示非阻塞驗證提示。之後驗證，提示應消失。
- 用 `/demo` 測示範資料同真實店舖完全分開。
- 用員工／只讀角色測試 server-side 權限及 tenant 隔離。
- 測一張正式訂單、收款／退款／退貨；貨品現貨、預留、可售一致；唔可以超賣。
- 測備份：`docker compose exec -T backup python server/backup.py --check`，並按 [docs/ROLLBACK.md](docs/ROLLBACK.md) 在隔離環境做一次還原演練。
- 用真 iPhone／Android 做店主流程；Chromium PASS 唔代表 Safari／實機。
- 在公開網絡確認 5555 不可達；HTTPS 證書、HSTS、cookies、MFA、SMTP SPF/DKIM/DMARC 全部核對。

完整逐項表格：[docs/DEPLOYMENT_CHECKLIST.md](docs/DEPLOYMENT_CHECKLIST.md)。

## 7. 日常備份與更新

```bash
docker compose ps
docker compose exec -T backup python server/backup.py --check
docker compose exec -T backup df -P /db /tmp
docker compose logs --since 15m --no-log-prefix app
```

更新程式（保留實際 `.env`、資料卷、Compose project name）：

```bash
cd /opt/tallymint
git fetch origin
git pull --ff-only
docker compose up -d --build
curl -fsS http://127.0.0.1:5555/api/health
```

改過 `.env` 之後要用 `docker compose up -d --build` 重建 container；單做 `restart` 未必會套用新 environment。備份／還原、回退及密鑰處理見 [docs/ROLLBACK.md](docs/ROLLBACK.md)。

## 8. 疑難排解（先睇）

| 情況 | 先檢查 |
| --- | --- |
| 5555 沒回應 | `docker compose ps`、`docker compose logs --tail 80 app`；確認 app healthcheck 有過。 |
| 本機得、對外 HTTPS 失敗 | DNS、Nginx `server_name`、TLS 憑證、proxy_pass 及 `sudo nginx -t`。 |
| 收唔到驗證／重設 email | 先睇 `docker compose logs app` 有冇 `Email delivery failed`；確認 `.env` SMTP host/from/user/password、寄件域名 SPF/DKIM/DMARC、收件箱 spam；用 `docker compose exec app printenv TALLY_SMTP_HOST` 係遠端檢查設定名存在，唔好印密碼。 |
| 出現 429 | 該帳戶／操作短時間太多次；等 rolling 15 分鐘 window 或按需要調 `TALLY_ACCOUNT_ACTION_LIMIT`（唔好移除限流）。 |
| 登入／註冊 409 | 新版本會講明係登入名稱、登入電郵或邀請碼問題；按該欄位修改。 |
| 頁面舊版／未更新 | `docker compose up -d --build`；確認 reverse proxy 冇 cache；PWA cache 需要重新整理。 |

**安全底線：** 唔好 commit `.env`、密碼、SMTP／S3／Stripe key、備份金鑰或商戶資料；唔好將 SQLite DB 放公開網；唔好公開 admin 路徑；Production 放行前必須完成 [V1_RELEASE_ACCEPTANCE.md](docs/V1_RELEASE_ACCEPTANCE.md)。

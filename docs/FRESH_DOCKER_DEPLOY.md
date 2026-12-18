# Tallymint — 全新 Docker／fresh database 上線指南

呢份 guide 以 **全新環境、全新空 database** 為前提；唔需要匯入舊資料或做舊資料兼容。適用於單機 Linux VPS、Docker Compose v2、主機 Nginx 終止 HTTPS 及 SQLite。依家仍未係 production go-live 批准：下列步驟只供你控制嘅 staging／受控試點使用，實體手機、正式 SMTP、Nginx staging、異地備份還原等實測未完成前，**Production 維持 NO-GO**。

## 0. 你一定唔好做嘅事

- 唔好將 `.env`、`TALLY_ADMIN_TOKEN`、`TALLY_MFA_KEY`、`TALLY_BACKUP_KEY`、SMTP／S3 密碼、資料庫／備份檔放上 Git、Issue、聊天群或公開網站。
- 唔好開放 `127.0.0.1:5555` 或容器 port 8000 到公網；只可以由同機 Nginx 反代。
- 唔好刪除你唔確定來源嘅 volume／資料庫。呢份 guide 用新 project 名建立全新資料卷，唔會幫你刪舊 volume。
- 唔好為方便而關 HTTPS／Origin／CSRF／Secure cookie／rate limit／MFA。

## 1. 準備 server

需要：Linux VPS、Docker Engine、Docker Compose v2、Nginx（已有有效 TLS 憑證）、一個已設定 DNS 嘅網域、可收信嘅 SMTP 寄件身份。

```sh
sudo mkdir -p /opt/tallymint
sudo chown "$USER":"$USER" /opt/tallymint
git clone https://github.com/Kylekk29/Tallymint.git /opt/tallymint
cd /opt/tallymint
git rev-parse HEAD
```

記低輸出嘅 commit SHA。用同一份 source／image 做驗收；更新時只用 `git pull --ff-only`。

## 2. 產生獨立 secret 同 `.env`

```sh
umask 077
cp .env.example .env
chmod 600 .env
```

用私人編輯器填 `.env`。以下三個 secret **各自產生一次**，存入密碼管理器／secret store：

```sh
openssl rand -hex 32      # TALLY_ADMIN_TOKEN
openssl rand -base64 32   # TALLY_MFA_KEY
openssl rand -base64 32   # TALLY_BACKUP_KEY（要同上面兩個分開保管）
```

最小 fresh-deployment 設定：

| 變數 | 建議 | 說明 |
| --- | --- | --- |
| `TALLY_DOMAIN` | 你嘅 staging 網域，只填細寫 hostname | Compose 會組成 `https://$TALLY_DOMAIN`，唔好加 `https://`、path 或 port |
| `TALLY_ADMIN_TOKEN` | 上面產生嘅 64 位十六進位值 | 只供首次 `/admin` bootstrap；首次登入後設定管理員密碼及具名管理員，舊 shared token 會失效 |
| `TALLY_MFA_KEY` | 獨立 32-byte base64 | 用嚟加密封存 MFA secret；設定後唔可以隨便改，亦要同備份分開保管 |
| `TALLY_BACKUP_KEY` | 另一條獨立 32-byte base64 | 只供備份／還原；唔好同 MFA key 或資料庫放一齊 |
| `TALLY_ACCOUNT_V2=1` | 開啟新版帳戶 | 配合下面 invitation／驗證政策 |
| `TALLY_OPEN_SIGNUP=0` | 受控試點先用邀請碼 | 要公開試用才改 `1`，並先完成濫用／驗證／私隱檢查 |
| `TALLY_REQUIRE_EMAIL_VERIFICATION=1` | 必須 | 正式形狀環境要求；未驗證店主可按現行 defer 政策先用店舖，但驗證狀態照實顯示 |
| `TALLY_ACCOUNT_ACTION_LIMIT=10` | 保留 default 或調高但要記錄 | 每帳戶每操作 15 分鐘限流；IP／admin/MFA 等限流另有 bucket，唔好關閉 |
| `TALLY_ALLOWED_ORIGINS` | 如用其他 HTTPS 網域才填完整 origin | 逗號分隔；wildcard、path、credentials、錯誤 port 會被拒 |
| `TALLY_ENABLE_STRIPE=0` | 保持 0 | 未批准正式收費、未接 Stripe；admin Billing Centre 只用人工 FPS／轉帳審核 |
| `TALLY_SMTP_HOST`、`PORT`、`USER`、`PASSWORD`、`FROM`、`STARTTLS` | 用你嘅 staging 測試寄件身份 | 未設定完整 SMTP 時，正式形狀容器不會當作已寄出；日誌／畫面會顯示未寄出／失敗，不可寫假 PASS |
| `TALLY_BACKUP_S3_BUCKET` 及 `TALLY_S3_*` | 有異地備份桶才填 | 只填 `TALLY_S3_BUCKET` 係圖片儲存，不等於異地備份 |

`.env` 保持 `chmod 600`，唔好 `cat .env` 或貼上網。改 `.env` 後要 `docker compose up -d --build`／重建 container；單 `restart` 未必套用新環境變數。

## 3. 用新 Docker project 建立 fresh database

以下用 `-p tallymint-fresh` 做例子，建立全新 named volume `tallymint-fresh_tally_data`，唔會重用其他 project 嘅舊資料。你之後所有 compose 指令都要用同一個 `-p` 名稱。

```sh
docker compose -p tallymint-fresh config --quiet
docker compose -p tallymint-fresh up -d --build
docker compose -p tallymint-fresh ps
curl -fsS http://127.0.0.1:5555/api/health
```

第一次啟動 app 會自動建立 `/db/tallymint.sqlite3`、所有 table、索引及預設政策；**唔需要手動 import SQL，亦唔需要舊資料 migration**。app 健康後先會啟動 expiry 及 backup container。

檢查：

```sh
docker compose -p tallymint-fresh exec -T app \
  python -c "import sqlite3; c=sqlite3.connect('/db/tallymint.sqlite3'); print(c.execute('SELECT count(*) FROM shops').fetchone()[0])"
docker compose -p tallymint-fresh exec -T backup python server/backup.py --check
docker compose -p tallymint-fresh logs --tail 40 app backup expiry
```

第一行只應該顯示 `0`（fresh 空店）。如果 volume 已有資料，先停手，確認 project 名同 volume 是否符合你預期；唔好直接刪 volume。本機 `docker compose` volume 資料係正式形狀 SQLite 持久化位置。

## 4. Nginx HTTPS 反代（上游只綁 loopback）

Compose 已將 app 發佈到 `127.0.0.1:5555`，容器內 Gunicorn 聽 `8000`。唔好改為公開 5555。

在 Nginx HTTPS server 加：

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

必須由 Nginx 設定／覆寫 `X-Real-IP`；如果前面有 CDN，先只信任指定 proxy，否則登入限流及 audit IP 會失真。

```sh
sudo nginx -t
sudo systemctl reload nginx
curl -fsS https://你的網域/api/health
```

`/admin`、`/api/admin/` 同註冊入口最好只限 VPN／管理 IP 或受控測試者。公開前要另外完成 repo tracked files／Git history／secrets 審查。

## 5. 首次管理員設定（未設定完成前唔好開放）

1. 只由受限制網絡開 `https://你的網域/admin`。
2. 用 `.env` 裡 `TALLY_ADMIN_TOKEN` 登入。初始 mode 只可設定管理員；未能管理商戶。
3. 「安全設定」→ 設定自訂管理員密碼 → 重新登入。
4. 選「啟用個人管理員及雙重認證」：建立 **具名** 管理員帳號、獨立密碼，用認證器掃 QR，輸入 6 位雙重認證碼完成。
5. 確認初始 token／舊 shared 密碼唔再用得；以具名管理員、密碼及新 TOTP 登入。保存該管理員嘅一次性復原碼（只顯示一次，日後唔可以再查）。
6. 如要加 auditor／operator：owner 在「平台管理員」建立一小時有效邀請碼，透過安全渠道交對方；對方接受邀請及綁定自己的 TOTP。`auditor` 只可讀及使用全庫商戶查詢；不可授予授權、改政策、邀請或移除管理員。

管理員嘅 MFA 係獨立於商戶 MFA 嘅安全政策；新 merchant MFA 功能冇改動或簡化管理員 MFA。

## 6. 全庫商戶搜尋及管理（新功能）

- `/admin` 商戶清單改為 server-side 全資料庫查詢，**不再只載入首 1,000 間**。總數、全域授權統計、篩選後總數由 server 計算，分頁最多 20 間，server 每頁上限 100。
- 可搜尋：登入帳號／公開 URL slug、店名、店主名、**完整**登入電郵、方案、狀態、已驗證／未驗證、用量／限額標籤、建立／試用開始日期、到期日、最近登入日期、授權／權益字眼。完整電郵查詢以 POST body 傳送，咪入 URL；部分電郵故意不支援，避免變成帳號／電郵枚舉介面。
- 「狀態」「用量」可以獨立篩選（例如超額、未知）；排序有帳號、最早／最遲到期、建立、最近登入。所有排序都以帳號作最後 tie-break，分頁穩定。
- 列表電郵只顯示遮罩；API 不回傳密碼 hash、salt、MFA secret、復原碼 hash、token、文件內容、付款證明、銀行參考、客戶資料。未知資料顯示「未知」或未能讀取，唔會當 0。
- 「查看詳情」drawer 顯示安全授權／用量摘要、trial、最近授權紀錄及最近訂閱付款摘要（只含狀態、方案、金額、收據摘要）；支援鍵盤開關及焦點返回。
- 「管理授權」仍然帶到「訂閱及授權」頁建立人工 grant；所有實際授權變更沿用原有具名 admin 權限、確認、audit、Origin／CSRF 及 rate limit。
- 此完整目錄暫時只在 SQLite 模式支援；實驗性 PostgreSQL 模式會回 409，唔會用取樣冒充全庫。

## 7. 商戶雙重認證操作

### 首次登入

- `/login` 初始唔會顯示「雙重認證碼或復原碼」欄，亦唔會 `required`。密碼及登入身份通過後，server 才回傳 `mfa_required`；未啟用 MFA 嘅帳戶照常登入，唔會顯示該欄。
- 已啟用帳戶先會顯示及要求填寫；欄位標籤固定為「雙重認證碼或復原碼」。切換帳號、修改密碼、返回登入、錯誤後重試或登出再入，MFA UI 會重設，唔會沿用前一個帳戶 challenge。
- 舊 TOTP step 及已用復原碼不可重用。

### 啟用／更新認證器（唔需要先停用 MFA）

店主在「店舖設定 → 帳戶安全 → 雙重認證」：

1. 未啟用：設定密碼 → 顯示 QR → 用支援 TOTP 嘅認證器掃描 → 輸入新認證器 6 位碼確認 → 保存新復原碼（只顯示一次）。
2. 已啟用：選「更新認證器（保留現有雙重認證）」→ 再輸入登入密碼及現有「雙重認證碼或復原碼」。
3. server 只會喺最近 10 分鐘內嘅登入 session、密碼及舊 MFA 都通過後，先暫存新 secret／QR；有效 5 分鐘、受 rate limit、同現有 session 綁定。
4. 輸入驗證器上「新認證器驗證碼」成功後，先在同一個 SQLite transaction 原子切換 secret、重設舊復原碼及發出 8 個新復原碼；舊 TOTP 及舊復原碼即時失效，其他登入 session 登出，目前 session 保持。
5. 取消、QR 過期或新碼錯誤都唔會改動舊 secret；舊認證器仍然可用。舊 session 超過 10 分鐘會被要求重新登入再更新。
6. 「重新產生復原碼」仍然要密碼加現有 factor；舊碼即時全部失效，新 8 碼只顯示一次。停用 MFA 同樣要密碼及現有 factor。

秘密只會經已授權、已驗證請求嘅 response body 傳到該店主 UI，用嚟在本機畫 QR；唔會寫入 URL、應用 log、audit detail 或無權限回應。備份／還原沿用原有機制清除 pending factor、sessions 及 recovery codes；備份仍受 `TALLY_BACKUP_KEY` 加密保護。

## 8. 備份、還原、日常更新

```sh
docker compose -p tallymint-fresh exec -T backup python server/backup.py --check
docker compose -p tallymint-fresh ps
docker compose -p tallymint-fresh logs --tail 50 app backup expiry
```

在隔離環境，用同一個 `TALLY_BACKUP_KEY`／`TALLY_MFA_KEY`（需要還原嗰份備份時對應嘅 key）按 [ROLLBACK.md](ROLLBACK.md) 做唯讀驗證及完整還原演練。完成前唔可以當異地副本已驗證，亦唔可以當已具備 production RPO／RTO。

更新程式碼而保留 fresh volume 資料：

```sh
cd /opt/tallymint
git fetch origin
git pull --ff-only
docker compose -p tallymint-fresh up -d --build
curl -fsS http://127.0.0.1:5555/api/health
```

如果係全新環境重裝：用另一個新 `-p` project 名及新 volume；先確認你唔需要舊 volume，唔好直接用 `down -v` 刪 live 資料。

## 9. 上線前一定要實測／仍然未批准

- [ ] Exact-commit CI 結果（由 GitHub Actions 查；本文件唔代表 CI PASS）
- [ ] 真實體 iPhone、Android、桌面鍵盤、螢幕閱讀器；Chromium PASS 唔等於實機
- [ ] Staging Nginx HTTPS、HSTS、cookies、Origin／CSRF 及 5555 公網不可達
- [ ] 真實 SMTP 寄件、失敗、重試、退信及 resend 流程；第三方客戶電郵未經批准不可寄
- [ ] 異地加密備份、唯讀檢查、空卷完整還原、RPO／RTO 記錄
- [ ] 老闆／Kyle 審核營運條款、私隱、價格、退款、客服及資料保留；正式收費仍未批准
- [ ] 公開發佈 repo 前嘅 tracked files、Git 歷史、branches/tags、ignored secret 及 license 審查

以上任何一項未完成，Production 都係 **NO-GO**；唔係因為本機 Chromium PASS 或 Docker 起得到就自動放行。

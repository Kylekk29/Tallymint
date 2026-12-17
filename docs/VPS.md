# Tallymint VPS 上線手冊

適用於單台 Linux VPS、Docker Compose v2、同一主機上的 Nginx 及 SQLite。請先用測試網域及虛構資料驗收。容器內 Gunicorn 聽 8000，主機只發布 `127.0.0.1:5555`，外部顧客用 HTTPS 443。無須在防火牆開放 5555。若 Nginx 本身在另一個容器，該容器的 localhost 不會指向主機，需另用受限的共享網絡及 app:8000。

用[部署驗收清單](DEPLOYMENT_CHECKLIST.md)記錄各環境的實測結果。故障處理、加密檔唯讀驗證及復原點對帳見[回退與還原手冊](ROLLBACK.md)。

預設只使用主機 Nginx。保留 `compose.caddy.yaml` 和 `Caddyfile` 是供其他獨立部署環境選用的舊有替代代理，CI 仍會驗證。這台已有 Nginx 的 VPS 不應加上 Caddy overlay，避免同時搶佔 80/443。Caddy 配置通過不代表主機 Nginx 或正式 HTTPS 已通過驗收。

## HTTP upstream 與 HTTPS 終結

正式 Compose 已使用純 HTTP upstream `http://127.0.0.1:5555`，Nginx 負責對外 HTTPS，不需要在 Gunicorn 安裝憑證。不要將 upstream port 對外開放。若只在受限測試網域試用 Python 開發入口，可用 `python main.py --http --origin https://test.example.com --port 8000`，並將該測試 Nginx 代理到 `http://127.0.0.1:8000`。此入口仍是虛構資料及模擬郵件的開發模式，不可替代正式部署。

開發入口的 host／port／HTTP 模式／外部 HTTPS Origin 亦可寫入專案根目錄 `.env`：`TALLY_DEV_HOST`、`TALLY_DEV_PORT`、`TALLY_DEV_HTTP`（0／1）、`TALLY_DEV_ORIGIN`。設定後只需執行 `python main.py`；不會讀取正式憑證或改動 Compose。詳見 README。
寫入請求接受已配置的 `TALLY_ORIGIN`，以及 `127.0.0.1`、`localhost`、`tallymint.shop` 的 HTTP／HTTPS Origin（任何有效 port）。如要信任其他 HTTPS 網域，才在 `TALLY_ALLOWED_ORIGINS` 加入完整 Origin；wildcard、path、credentials 及錯誤 port 會被拒。此 Origin 標準在開發及正式環境一致，但仍保留 server-side auth、tenant/role、Secure cookie 及 CSRF 驗證。每個帳戶每個操作有獨立的 15 分鐘限流 bucket，預設 10 次，可由 `TALLY_ACCOUNT_ACTION_LIMIT` 調整；原有 IP／密碼重設限制保留。Staging 使用獨立網域、資料卷和憑證。

## 上線次序

1. 在本機用[店主手冊](MERCHANT-GUIDE.md)完成註冊、首單、匯出及續期演練。
2. 準備 DNS、正式憑證、SMTP 寄件地址及客服收件地址。參考[電郵操作指南](EMAIL-GUIDE.html)。
3. 安裝或確認 Docker Compose v2、保留對應資料卷，並以獨立網域或受限存取做 VPS 驗收。
4. 完成異地加密備份還原演練、營運條款及客服地址核對，再開放註冊。

## 1. 首次設定

將部署包解壓到固定目錄，例如 `/opt/tallymint`。日後在同一目錄更新，保留原有 .env 和 Compose 專案名稱，避免建立另一個空白資料卷。只在首次部署建立 .env。

```sh
umask 077
test -f .env || cp .env.example .env
chmod 600 .env
```

在私人終端編輯 .env，不要公開輸出或將其加入版本控制。請分別執行以下隨機產生指令，把結果存入密碼管理器及對應變數。

| 變數 | 設定 |
| --- | --- |
| TALLY_DOMAIN | tallymint.shop。只填小寫網域，省略協議、路徑和內部埠 |
| TALLY_ADMIN_TOKEN | `openssl rand -hex 32`，用作首次管理員登入和工作階段簽署 |
| TALLY_MFA_KEY | `openssl rand -base64 32`，獨立保存，還原後需要原值 |
| TALLY_BACKUP_KEY | 再執行一次 `openssl rand -base64 32`，與 MFA 金鑰分開異地保存 |
| TALLY_SMTP_HOST / PORT / USER / PASSWORD / FROM | 分別填寫 TALLY_SMTP_ 開頭的五個欄位。使用已驗證寄件地址、587 STARTTLS 或 465 TLS。含美元符號的密碼用單引號包住 |
| TALLY_ACCOUNT_V2 / TALLY_OPEN_SIGNUP | 範本兩者均為 1。現行伺服器政策給新公開帳戶 14 日試用，由註冊起計，並會寄出驗證電郵；按 2026-12-17 owner 指示，驗證係延後及非阻塞，未驗證店主仍可先用店舖。既有到期日保留。SQLite 每個已驗證信箱每 365 日可領取一次，Gmail 別名合併計算。首次驗證時保存以 MFA 金鑰計算的指紋，刪店後資格限制仍然有效。保留 TALLY_REQUIRE_EMAIL_VERIFICATION=1 和原 MFA 金鑰。驗收前用 Nginx 限制測試人員存取 |
| TALLY_SMTP_REPLY_TO | 選填。收件人按回覆時使用的地址。先確認該地址可以收信。寄件人仍用 TALLY_SMTP_FROM |
| TALLY_ENABLE_STRIPE | 保留 0。用虛構資料驗收 Billing Centre 報價、證明上載及 `/admin`「付款審核」。正式定價與收款資料待批 |
| TALLY_BACKUP_S3_BUCKET | 填寫專用私有異地備份桶及 TALLY_S3_ 連線設定。只填 TALLY_S3_BUCKET 是圖片儲存，不能代替異地備份 |

現有部署請核對 .env，尤其新版帳戶現在會遵守 TALLY_OPEN_SIGNUP=0，屆時需要在 /admin 產生一次性邀請碼，期限從發碼日計。更改 .env 後需重建容器設定。只用 restart 不會更新變數。

### 網域及電郵驗收

用瀏覽器開啟[電郵操作指南](EMAIL-GUIDE.html)，比較完整網域信箱與轉寄，查看 SMTP、IMAP、網頁及手機郵件收發方式。

- 在網域的 DNS 設定新增根網域 @ 的 A 記錄，指向 Tallymint VPS 的公開 IPv4。讓 Nginx 的 HTTPS server 使用 server_name tallymint.shop，並核對憑證有效。網站網域與郵件地址可分開設定。/privacy 和 /terms 目前列出 info@tallymint.store。若改用 info@tallymint.shop，先確認新信箱可收信，再更新對外文件。
- 依郵件服務商提供的值設定 SPF、DKIM 和 DMARC。用測試信箱確認驗證及重設密碼郵件能送達，連結使用正式 HTTPS 網域。SMTP 密碼只填入 VPS 的 .env。
- 推廣優惠和產品更新是兩項獨立選擇，預設關閉。用測試店主在「店舖設定」更改及撤回後重新登入核對。系統只儲存偏好，不會自動推送推廣或產品更新。備份還原後兩項均重設為關閉，以免恢復已撤回的同意。

如 Gmail 帳戶支援 App Password，可設定 TALLY_SMTP_HOST=smtp.gmail.com、TALLY_SMTP_PORT=587、TALLY_SMTP_STARTTLS=1。TALLY_SMTP_USER 填完整 Gmail 地址，TALLY_SMTP_PASSWORD 填 Google App Password，TALLY_SMTP_FROM 使用該 Gmail 地址。TALLY_SMTP_REPLY_TO 可設定為另一個已確認可收信的客服地址。Gmail 本身的寄件地址不會因此改變。

## 2. 啟動與代理

上線前確認 `docker compose version` 可執行。使用已準備的測試寄件憑證及收件箱，確保測試沒有用到正式商戶資料。為 `tallymint.shop` 配獨立的 Nginx HTTPS 網站與憑證。先測試設定，再平滑 reload。

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:5555/api/health
```

待 app 健康後才會啟動 expiry 和 backup。若啟動失敗，在私人終端查看 `docker compose logs --tail 60 app backup expiry`。首次備份成功後執行 `docker compose exec -T backup python server/backup.py --check`。不要分享含憑證或商戶資料的輸出。

將以下設定合併至已有有效憑證的 Nginx HTTPS server。HTTP 應轉往 HTTPS。確保覆寫客戶端提供的 X-Real-IP，因登入限流依賴此值。若前方有 CDN，先只信任指定代理來源並還原真實用戶 IP。避免在日誌保存網址參數。管理介面及 /api/admin/ 建議另限 VPN 或管理 IP。

在 Nginx `http` 設定加入下列格式。這個格式只記錄時間、狀態及處理時間，可計算包括反向代理在內的錯誤率。保護 Nginx 錯誤日誌的讀取權限，因為它可能包含完整請求資訊。

```nginx
log_format tallymint '$time_iso8601 status=$status duration=$request_time';
```

```nginx
access_log /var/log/nginx/tallymint-access.log tallymint;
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

先執行 `sudo nginx -t`，通過後才執行 `sudo systemctl reload nginx`。部署包使用 VPS 上現有的 Nginx 作為唯一反向代理。

## 3. 開放前驗收

- 從外部測試 HTTPS 的 /api/health 回傳 status ok，/api/signup/options 回傳 managed_accounts、open_signup、email_ready 均為 true。確認公網無法直接連入 5555。健康檢查不會實寄電郵。
- 首次從受限網絡開啟 `/admin`，以 `TALLY_ADMIN_TOKEN` 進入設定模式。模式內只可設定管理員，不可操作商戶授權。於「安全設定」設定自訂共用密碼，重新登入後選「啟用個人管理員及雙重驗證」。以獨立個人密碼和驗證器完成註冊後，再以個人帳號、密碼及新驗證碼登入。確認初始密鑰及舊共用密碼均已失效，再測試營運功能。商戶也應保存各自的一次性復原碼。
- 用兩個測試店舖及測試收件箱，核對以登入名稱建立的獨立網址、可重複公開店名、重複登入名稱／電郵的具體錯誤、收到驗證信、註冊起計 14 日、忘記密碼、兩店隔離、員工權限及撤銷。另核對舊店原到期日及網址，並在手機和桌面操作。
- 用虛構商品測試圖片、開單、收款、扣庫、退款、分次退貨、匯出、斷線重試、授權及到期。核對庫存及現金各只變動一次。
- 用虛構轉帳演練訂閱報價、優惠碼、證明上載及私人證明存取。在「付款審核 → 待審核付款」選「核對並批准」，輸入實際到帳金額及參考編號，再確認。另驗證「拒絕付款」及「付款異常」，核對重複批准及重複參考被拒，已批准付款只產生一張收據及一次授權。另行核對兌換碼的權益。
- 現有 /terms 和 /privacy 仍為試營運及虛構資料版本。收取真實商戶資料或費用前，確認實際營運者、對外聯絡方式、資料用途及保存、價格、續費、取消及退款安排與對外文件一致。
- 監控 HTTPS 錯誤、磁碟、記憶體、SQLite 鎖、容器重啟及備份健康。備份每 24 小時執行，失敗後 6 小時重試。超過 26 小時無成功記錄會報異常。上傳持續失敗可能累積本機副本。健康檢查只驗證本機檔案及成功記錄，不能證明異地檔案可以還原。

## 4. 日常巡檢與更新

```sh
docker compose ps
docker compose exec -T backup python server/backup.py --check
docker compose exec -T backup df -P /db /tmp
docker stats --no-stream $(docker compose ps -q)
docker compose logs --since 15m --no-log-prefix app \
  | awk '/^status=[0-9][0-9][0-9] duration_us=[0-9]+$/ {total++; if ($0 ~ /^status=5/) errors++} END {print "requests=" total+0, "5xx=" errors+0}'
curl -fsS http://127.0.0.1:5555/api/health
curl -fsS https://tallymint.shop/api/health
```

Gunicorn 的請求記錄只有 HTTP 狀態及耗時，容器日誌由 Compose 為每個服務輪替。主機的 Nginx 日誌也要加入現有的 logrotate 設定。健康檢查請求包含在 Gunicorn 計數內。對外錯誤率用 Nginx 狀態計數。透過 `docker compose logs --since 15m app | grep -E 'sqlite_busy|sqlite_locked'` 核對 API 的 SQLite 忙碌及鎖衝突。持續出現這些事件、503、留貨 worker 錯誤或備份不健康時，應由主機巡檢通知值班人員。設定後在隔離環境實測一次通知送達。

| 異常 | 排查方式 |
| --- | --- |
| 本機 5555 無法回應 | 查看 app 是否啟動、健康檢查是否通過及本機埠是否被佔用。先用 `docker compose logs --tail 60 app` 查看最近錯誤 |
| 本機正常，對外 HTTPS 失敗 | 核對公開 DNS、`server_name`、正式憑證及 Nginx 的代理目標。用 `sudo nginx -t` 檢查設定 |
| 註冊成功但收不到信 | 登入後重寄；用測試收件箱核對垃圾郵件及供應商的投遞紀錄。檢查 SMTP 帳號、寄件身份及網域驗證。健康檢查成功只表示設定已具備，實際送達須由收件箱確認 |
| 用戶撳回覆但找不到來信 | 用第二個信箱測試 From 和 Reply-To。核對所選收件地址的 MX 或轉寄規則 |
| 備份失敗或已過期 | 查看 backup 日誌、可用磁碟、到異地桶的權限及最新物件。保留最後可還原的備份，再排查失敗原因 |
| 付款後授權未生效 | 先到 /admin「付款審核」核對原付款要求、已核實到帳參考及收據，再核對店舖到期日及授權紀錄。通用及指定店舖的一次性授權碼都只能核銷一次 |

更新前記錄現行映像或部署包版本，並保留可還原的加密快照。只替換程式、公開資產與需要更新的設定範例。保留實際 `.env`、資料卷和 Compose 專案名稱。更新後先測本機，再測對外 HTTPS、註冊、寄信與備份。改過 SMTP 或寄件網域時，重新實測驗證、重設與客服回信。

## 5. 還原演練及回退

使用隔離主機、獨立空白資料卷及測試儲存桶，禁止演練指向正式圖片桶。從異地下載加密檔至 ./recovery/，確保容器 UID 10001 可讀取。使用原備份和 MFA 金鑰，換新管理員密鑰。把下列 ARCHIVE 換成實際檔名。

```sh
docker compose run --rm --no-deps -v "$PWD/recovery:/recovery:ro" backup python server/restore.py --verify-only /recovery/ARCHIVE
docker compose stop app expiry backup
docker compose run --rm --no-deps -v "$PWD/recovery:/recovery:ro" backup python server/restore.py /recovery/ARCHIVE
docker compose up -d
```

還原會清除工作階段、管理員憑證及待驗證連結。員工登入會暫停，推廣與產品更新偏好會重設為關閉。重新設定管理員和 MFA，核對訂單、圖片、付款要求、私人付款證明、收據、員工權限、刪除要求及已使用授權碼。演練通過及其他正式放行條件完成後才可接受真實資料。

更新前保存上一版本及可還原的快照。故障時先限制外部存取，停止三個寫入服務，保留故障現場副本。資料格式相容才以原專案名稱和原資料卷重建上一版本。還原舊快照會失去之後的交易，必須先對帳。不要執行 docker compose down -v。

# Tallymint 部署及營運手冊

適用：單一 Linux VPS、Docker Compose、Caddy HTTPS、Gunicorn、SQLite、Web/PWA。Windows launcher 使用同一網站。無需 Vue、FastAPI 或 PostgreSQL 正式服務。以下是由擁有人執行的操作指引，並非已實際部署。

## 1. 準備

- 安裝 Docker Engine、Compose v2、Git、OpenSSL；預留資料庫、圖片、備份空間。2 vCPU／4 GB RAM 可作初步規劃，並非實測容量。
- 域名 A/AAAA 指向 VPS；只設定可用 IPv6。防火牆開必需 SSH、TCP 80/443，不公開 8000 或 SQLite。
- 準備 SMTP、異地加密備份位置及密碼管理器。先以獨立 staging 域名、Compose project、volume、bucket 及假資料驗收。私人 repository 使用獲授權唯讀部署金鑰；不要在 URL 或 shell history 放 token。

## 2. 下載與設定

```bash
git clone git@github.com:Kylekk29/Tallymint.git
cd Tallymint
git switch main
git pull --ff-only
git rev-parse HEAD
umask 077
cp -n .env.example .env
chmod 600 .env
openssl rand -hex 32
openssl rand -base64 32
openssl rand -base64 32
```

三個獨立密鑰分別填入 TALLY_ADMIN_TOKEN、TALLY_BACKUP_KEY、TALLY_MFA_KEY。請私下安全保存，不提交、不分享；既有部署不重新生成金鑰或覆蓋 .env。

| 環境變數 | 設定 |
|---|---|
| TALLY_DOMAIN | 實際域名，不含 https:// |
| TALLY_ADMIN_TOKEN | 隨機 64 位 hex 初始管理密碼及 session secret |
| TALLY_BACKUP_KEY | 32 bytes 的 Base64 |
| TALLY_MFA_KEY | 另一個 32 bytes 的 Base64，獨立保管 |
| TALLY_ACCOUNT_V2 | 初始 0；staging 驗收可設 1；正式公開獲批准後才設 1 |
| TALLY_OPEN_SIGNUP | 0（舊版註冊開關；新版啟用後仍公開註冊） |
| TALLY_REQUIRE_EMAIL_VERIFICATION | 1 |
| TALLY_SMTP_HOST/PORT/USER/PASSWORD/FROM | 實際 SMTP，587 STARTTLS 或 465 TLS |
| TALLY_SMTP_STARTTLS | 1；拒絕明文 SMTP |
| TALLY_ENABLE_STRIPE | 0 |
| TALLY_S3_BUCKET | 首輪可留空，圖片在持久 volume |
| TALLY_BACKUP_S3_BUCKET | 獨立私有備份 bucket，或另行人工異地加密複製 |
| TALLY_S3_ENDPOINT/REGION/ACCESS_KEY/SECRET_KEY | 按實際供應商填寫，最小權限 |

SMTP 設定存在不代表成功寄信，必須實際驗證；不關閉憑證驗證。備份與圖片 bucket 應分開。

## 3. 啟動

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl --fail --silent --show-error https://YOUR_DOMAIN/api/health
```

將 YOUR_DOMAIN 換成真實域名。健康檢查應顯示 status=ok、database=sqlite。未取得有效 HTTPS 不公開服務。查看 docker compose logs --tail=100 app proxy expiry backup；日誌不公開。不要用 python main.py 對公網部署。

首次在 /admin 以初始密碼登入；安全設定中設獨立密碼，支援個人管理員及 TOTP。經過 staging 驗收及擁有人批准後才將 TALLY_ACCOUNT_V2=1，執行 docker compose up -d app。初始管理密碼不應再作日常登入。

## 4. 免費試用與收費

公開新版註冊毋須邀請碼或信用卡。新店必為 Trial：現有 90 日、500 個商品規格、開單受儲存額度限制；電郵驗證後才可讀取商業資料。到期後可查閱及匯出，商業資料寫入被拒；續期後恢復。Starter、Pro、Business 不可由商戶自行免費開通。

Stripe 預設關閉。負責人核實 FPS／銀行轉帳後，在 /admin → 訂閱及授權 選店舖、方案及日數，覆核確認，或發出綁定該店舖的一次性授權碼。授權不是收款紀錄。現有日數由 max(目前到期日, 現時) 起延長，提早升級會保留剩餘試用天數；先確認報價及期限政策。回應不明先查商戶到期日及操作紀錄，勿重複授權。邀請碼保留舊版用途。正式對外前設定真實客服／收款聯絡方法及私隱、續期退款條款；未批准價錢不作承諾。

## 5. 上線驗收（全部假資料）

- /demo、手機/iPad/電腦、商品圖片、CSV 匯入；公開註冊無邀請碼、新店為 Trial，真正收到驗證信；重設密碼不遺失資料。
- 獨立測試店到期後可讀取、匯出但寫入被拒；自行升級遭拒。管理員測試授權 Starter 後同一資料恢復可修改。
- 開單、留貨到期、付款、交收、退款及後續退貨；兩個瀏覽器同時競爭最後一件庫存；斷線核對原提交避免重複。核對庫存及收支。
- 員工唯讀、跨店隔離、撤銷權限、圖片授權；實體 Safari/iOS、Android PWA、Windows launcher（同目錄 Tallymint.ini 設 Server=https://YOUR_DOMAIN/app）。
- 完成加密異地備份及獨立還原演習，核對商戶、訂單、收支及圖片；完成私隱及安全驗收、確認服務條款及收費安排，才接收真實商戶。

## 6. 備份及復原

每日 AES-GCM 加密 archive，預設保留 14 日；失敗 5 分鐘後重試。每日核對檔案時間、大小、異地物件及成功紀錄；本機備份不等於異地備份。

```bash
docker compose exec -T backup python server/backup.py
docker compose exec -T backup ls -lh /data/backups
docker compose logs --tail=100 expiry backup
```

還原演練使用**全新獨立 Compose project、volume、bucket**，絕不能指向正式資料。準備獨立目錄及 .env，將加密 archive 安全放進獨立 volume，配置原備份及 MFA 金鑰。保持 app、expiry、backup 停止。

```bash
docker compose -p tallymint-restore stop app expiry backup
docker compose -p tallymint-restore run --rm --no-deps backup python server/restore.py /data/backups/ACTUAL_FILE.tar.gz.enc
```

只在已配置獨立還原環境使用，檔名換成真實 archive。若含雲端圖片會寫入設定的圖片 bucket，必須獨立。還原撤銷登入、驗證連結及平台管理員憑證，暫停員工；重新設定初始管理員、核對 MFA 和員工、備份後新增訂單、刪除及授權，才容許重新營運。不要直接覆蓋正式資料。

## 7. 監察及更新

監察磁碟、RAM、HTTP 5xx、DB 鎖等待、備份年齡、expiry 及 SMTP。SQLite 使用單節點，不水平擴展，按實際負載評估升級。公開註冊後監察濫用及郵件額度。跨店資料洩漏、資料不一致、備份失敗應暫停受影響操作並保留證據。

更新先記錄 commit、備份及 .env，確認新 CI 成功、staging 驗收。維護窗口停止 app、expiry，確保成功備份及無寫入，再 git pull --ff-only、docker compose up -d --build；重新驗收。程式回滾不等於資料回滾，先確認相容性及保存現狀。禁止 docker compose down -v、刪除 tally_data、強制重置或未核對的 live restore。

記錄部署版本、操作者、備份及還原結果、未解問題。CI 不代替實際主機驗收、安全審核及私隱合規。目標是第一批願意付費的商戶，不是新增框架。

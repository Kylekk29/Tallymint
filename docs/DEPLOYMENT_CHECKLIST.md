# V1.0 部署驗收清單

部署指令、環境變數及主機設定見 [VPS 上線手冊](VPS.md)。每次演練記錄 Git commit、映像識別碼、日期、環境、操作者與各項結果。測試截圖、日誌和復原檔案只存於受限位置。

## 程式及 CI

- [ ] 確認指定 commit 的靜態安全、依賴審查、瀏覽器、Windows/Linux launcher 及部署包測試全部完成。
- [ ] 確認基礎 Compose 及選用 Caddy 配置可驗證。正式拓撲使用主機 Nginx，Caddy 驗證不涵蓋主機代理。
- [ ] 確認相同 commit 可在獨立 Compose 專案啟動 Gunicorn、SQLite、留貨到期 worker 及備份 sidecar，健康檢查和新備份驗證成功。

## 隔離部署

- [ ] 使用專用主機或受限測試網域、獨立資料卷、虛構資料、測試圖片桶及異地備份桶。確認 `TALLY_ENABLE_STRIPE=0`，正式 DNS、SMTP 和資料庫維持原狀。
- [ ] 按 [VPS 手冊](VPS.md) 準備 `.env`。`TALLY_ADMIN_TOKEN`、`TALLY_MFA_KEY` 和 `TALLY_BACKUP_KEY` 各自產生。以不同故障域保管復原憑證。
- [ ] 先執行 `docker compose config --quiet`，再執行 `docker compose up -d --build`。核對本機與外部 `/api/health`、Nginx HTTPS 憑證及 port 5555 的 loopback 綁定。
- [ ] 以真實測試收件箱核對電郵驗證、重寄、密碼重設及回信。實測管理員 MFA、工作階段撤銷及兩間店舖的角色隔離。
- [ ] 走一次下單、收款、留貨到期、退款、退貨、匯出和續期，核對庫存、訂單、現金帳及歷史資料。
- [ ] 從異地取得最新加密檔，執行唯讀驗證，再在空白資料卷完整還原。按[回退與還原手冊](ROLLBACK.md) 記錄實測 RPO 和 RTO。
- [ ] 從另一主機監測外部 HTTPS。在主機監測磁碟及記憶體、容器重啟、SQLite 忙碌及 5xx 變化。用已配置的告警渠道確認測試警報有人收取。備份容器標記 unhealthy 只會改變 Docker 健康狀態，告警送達需要營運設定。

## 正式環境核准

- [ ] Kyle 確認正式 HTTPS、SMTP、管理員復原、金鑰保管、異地還原、告警和 iPhone／Android 真機操作。
- [ ] Kyle 審核營運者身份、客服地址、私隱及服務條款、資料保留、收款與商戶支援流程，記錄批准日期。
- [ ] 使用虛構資料先驗收。開放收集正式商戶資料須有明確批准。

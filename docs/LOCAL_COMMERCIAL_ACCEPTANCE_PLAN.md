# Tallymint — 2026-12-17 獨立本機商業驗收及試點計劃

Owner 最新指示：本輪不使用 GitHub Actions；以本機隔離快照、實際 unit/API/browser/integration/security/restore 證據為準。保留 CI workflow，不觸發、不虛報。以最新 main、Tracker、AGENTS、UI/UX Standard、R01–R04 及已批准政策為準。本文件是 execution queue，並非新 Tracker 或狀態升級。

## 0. 本機驗收入口
先 fetch main、檢查工作樹、保存非本輪修改，安裝 server/requirements.txt、Node 22、Python 3.12+、Git、OpenSSL；瀏覽器測試按現有 CI 版本安裝 playwright@1.57.0、jsqr@1.4.0、Chromium。不要引入正式憑證或生產資料庫。
```bash
python local_acceptance.py
# 如瀏覽器依賴暫不可用，明確記錄縮減範圍：
python local_acceptance.py --core-only
```
工具按 committed HEAD 建立獨立 git archive，不包含未提交檔案；隔離常見正式環境變數。保留逐步 log、summary.json、SHA、exit code 及未執行範圍。成功只代表已執行範圍；不能取代 PostgreSQL、Compose、SMTP、真機或異地還原證據，unit skips 須讀原始 log。此隔離不是 OS sandbox，只用於已審閱程式。每批修正後重跑針對測試及本機入口。

## 1. P0 — 交易、安全及同步
| 範圍 | 驗收（合成資料） | 不變量 |
| --- | --- | --- |
| F01–F04、F28、OR-01、ST-02 | 兩 session 爭同一 SKU 最後一件、direct vs hold、多 worker | 只一宗有效分配；失敗無孤兒 order/money/movement；現貨、預留、可售一致 |
| E08–E11、E16、N19 | 盤點零、有留貨、批量補貨、兩裝置同時開單 | CAS／writer lock、完整異動，拒非法負數及超賣 |
| F05、F07、F08、F15、OR-06 | 無付款留貨、到期及轉單競爭、部分取消、預訂到貨 | 交付才扣現貨、到期釋放預留、付款不冒充庫存操作 |
| F11、F14、PAY-04、F25–F26 | 多次部分付款／退款／沖銷、實物退貨、跨 HKT 月、歷史成交價 | 原款不改、只追加補償紀錄、報表與帳簿一致、操作冪等 |
| F27、D12、N19 | response lost、同 op 重試、不同 payload、兩裝置 fence、多 worker、離線回線 | 查原 receipt；未提交可安全重試；舊 revision 拒絕 |
| N01–N29、G15、SEC 相關 | owner/editor/viewer、撤權、跨店、CSRF、MFA、圖片及付款證明 | server-side 拒越權；正式 Origin 最小信任；分離開發與正式 allowlist，反代實測 |
以最新 task_queue 及逐 ID 規格為準；已 VERIFIED 項只做 regression。既有 test_receipt_fencing_api.py、test_direct_hold_parity_api.py、test_partial_cancel_api.py、test_payment_reversal_api.py、test_app.py、browser.cjs 為基礎，補多進程與 network fault。

## 2. P0 — CP-02 及 RD-06
### CP-02 優惠週期（待產品政策確認，不自行啟用）
現況：cycle_limit (1–12) 已保存及返回，但 quote 未用已消耗週期核算 eligibility 或折扣期截止。per_shop_limit、max_uses、max_shops 與 cycle_limit 不同；歷史付款及預留的 immutable snapshot 不可被修訂改寫。
推薦模式 A（待確認）：每次成功核實一個付費 billing period 消耗 1 個優惠週期；同店同活動限制、有效期、eligible plan、首付資格、總名額同時符合；不自動續費；預覽不消耗、預留暫佔、過期／拒絕釋放、核款原子消耗。未付款／服務兌換／退款不是新週期；退款是否恢復優惠待定。耗盡後下一張報價回正常價，不自動套碼。若選模式 B（起始日起連續 N 個月時間窗口，不論中途有無付款），另定起訖、間斷及續期規則；不可混用。
落地：確認 A/B、首付與多週期互斥規則、修訂及退款政策；先補 preview no-write、第二/最後/超限週期、同店兩裝置、過期預留、換方案、version 及舊 snapshot、server 價格測試，再實作 DB claim/snapshot、transaction、UI。未批准前維持 CP-02 現況，不改價或真收款。
### RD-06 授權疊加
沿用同方案有效期延長 max(until, now)+duration；跨方案預設拒絕、不可覆寫有效付費期限，service units 與 plan days 分開。已修正重試缺 grant_id/event_id；補 exact result/restart regression。下一步兩個不同同方案 code 並行延長、同 op 重試、不同 payload/shop/code 拒絕、兌換與付款 writer race、到期/暫停/撤銷、service units 不改 plan、補償與退款撤銷。不擅定未批准政策。

## 3. P0 — 私隱、帳戶及還原
先審閱 [香港繁體中文條款審閱稿](LEGAL_REVIEW_ZH_HK.md)；公開頁待 owner 審批實際內容及政策版本。核對 90 日排程刪除、30 日 backup rotation、365 日 fingerprint、180 日 audit/webhook 清理及還原後刪除狀態；服務商、主機地區、聯絡信箱、同意版本待核。獨立 backup key、假資料、另一隔離目錄／主機 restore，驗證 DB、圖片、付款證明、權限、session/opt-in reset、刪除狀態、RPO/RTO、故障及重試。N05–N07/A11/C09 等不因草稿升級。

## 4. P1 — 新手引導及 Demo
沿用 onboarding_progress revision、獨立 24h demo DB；入口「新增第一件貨品」「匯入現有貨品」「先試示範店」。試點只用虛構資料；首張正式單由商戶確認。驗收空店／有貨品／員工／唯讀／到期／CSV 錯誤／0 庫存／跨裝置恢復／跳過／重播／斷網。Demo 實際開單或無付款留貨、確認結果、剩餘可售及下一步，離開不帶真店資料。核對 C11–C14、ON-02／ON-03、DM-01 及相關 PAGE-UX。

## 5. P1 — Landing Page 與試點轉換
今輪首屏 CTA「免費試開一張單」、清楚虛構資料及免登入、API 未知／失敗時不顯示未確認註冊安排、邀請模式文案、政策驅動價格、footer zh-HK。下一批驗收 320/390/430/768/1024/1440px、鍵盤、200% zoom、真機、慢網、API 4xx/5xx/invalid JSON、登記／驗證→原入口、Demo 進入→實際完成一張單。只展示真實產品畫面，不虛構評價、數據、上線承諾；本輪不加追蹤器。人工試點回饋 CTA 理解、Demo 完成及卡住原因。正式安全私隱放行前只邀請虛構資料。目標 3 間試點、2 間重複使用、正式放行後 1 間付費，不視作已達成。

## 6. 每輪交付
逐 ID 補 evidence，記錄 SHA、測試 scope/count/skip、環境、結果、未完成及下一 exact ID，更新 HANDOFF；commit message 使用 [skip ci]。如 repo source／依賴／權限不可用，留下已完成的獨立修改及實際阻礙，不把 fixture 當全產品測試。不部署、不真收款、不接觸真商戶資料。Production 維持 NO-GO。

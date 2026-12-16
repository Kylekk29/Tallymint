# Tallymint — Commercial Development Master Plan v2.1

**Complete Engineering Register / P0–P2 only**  
版本：2026-12-15｜內部開發規格草案｜作者／產品負責人：Kyle｜語言：香港繁體中文

> **2026-12-16 接手註記：** 本文件開頭「P0 123／P1 97／P2 50」及舊基準 `859b356…` 係早期資料。期後 owner 已將 78 個相關 ID 升為 P0，現行 P0 共 200 項；優先級以本文「產品負責人調整 P0 商戶核心範圍」及最新 [Tracker](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md) 為準。最新 main、exact-head Actions 及本機證據要重新核實；此文件係需求權威，唔係實作或驗收證明。

> 本文件係 v2.0 HTML 嘅擴充及逐項重建版。保留原 A01–O14 每個 ID，唔再以合併任務代替原要求。今輪只安排 P0–P2；所有 P3 獨立列在暫緩索引，不實作。所有任務起始狀態為「待核對」，已存在功能先驗收，未完成先補齊。此文件不代表批准修改程式、部署、收費或聯絡第三方。

## 0. 執行原則及覆蓋核對

- 原始 A–N 263 項、O 14 項，共 277 個獨立 ID；今輪 270 項（P0 123、P1 97、P2 50），P3 暫緩 7 項。
- v2.0 的 119 個補充技術 ID 及 28 組頁面 UI/UX 要求完整保留，與原始 ID 係交叉驗收要求，**唔係重複實作或相加當成獨立開發量**。另外保留原先 64 個 UI/UX 微項 ID，逐條檢查。
- P0 定義為產品負責人指定的商戶核心功能及安全、交易、私隱或正式收費放行要求；唔代表公開示範前要完成所有正式 billing 功能。P1 優先試點；P2 在安全基礎完成後分批實作或按實際需要驗收。P3 只列範圍，禁止擅自開發。
- 以最新 GitHub main 為準；上次已核對基準 `859b3563bdb4fd739789547e66aa1bacc6d1aa30` CI 和 Static Security Checks 成功。此輪只重編規格，未重新核實 HEAD／未重跑測試；開始實作必須重新讀取最新 main、HANDOFF.md、README.md、PILOT.md、原始碼、migration、flags、Actions。
- 共同 Definition of Done：每個 ID 核對現有程式 → 記錄實際差距或 Already implemented → 最小安全修改 → 單元/API/瀏覽器/並行/重啟/還原等適用測試 → canonical frontend build → 具體實測證據及 commit → exact-commit CI → 更新 HANDOFF、tracker、文件。任何未驗證項目不可標 Done；同一變更可覆蓋多個 ID，但各 ID 須有獨立驗收結果。
- 共通安全：所有敏感操作 server 驗證 tenant/role/entitlement、CSRF、輸入、revision/idempotency；金額整數分、UTC 持久化/HKT 顯示；不關安全機制、不記秘密、不覆寫歷史、不刪真資料。
- 所有持久資料必須有 Database 權威來源，包括 Demo、草稿（如需保留）、job、通知、優惠、兌換、授權及支援事件；RAM 只作可重建暫態。附件 bytes 是否直接入 DB 需明確批准；以 DB BLOB 作「全部入 DB」的候選方案，評估容量/備份/安全後決定；不可偷偷以 RAM 或臨時檔作唯一來源。
- 合作碼原有來源追蹤保持獨立，通用 Coupon 只改 SaaS 應付價，Service Redemption 直接授予權益，商戶買家訂單折扣另行管理。唔將任何舊碼自動轉成優惠或授權。

## 2026-12-16 — 產品負責人調整 P0 商戶核心範圍

Kyle 指定商品及庫存（分類、多圖、複製、規格批量生成、批量改價/補貨、盤點、Excel、條碼、供應商、補貨建議）、訂單管理（延期、已付款改單、訂金尾數及分次付款、部分取消/退款、標籤、時間線、複製、PDF 收據）、CRM、營運報表為 P0 核心，而非可延後的 P1/P2。將直接相關依賴（圖片處理、盤點差異、匯入錯誤、搜尋、庫存歷史、普通改單、折扣、款項更正、備註、渠道、日期範圍、毛利/退款口徑及匯出等）一併升級。原有安全、私隱、交易及正式收費放行門檻仍為 P0，安全阻礙優先；未批准的政策/跨方案/實際收款仍不可自行開放。依賴順序先驗現有核心交易與資料可靠性，再商品庫存、訂單/款項、CRM、報表；P3 不變。所有既有驗收狀態、證據、ID 及具體要求保留；調整優先級不是完成實作。

升級原始 ID（58）：E01 E02 E03 E04 E05 E06 E08 E09 E10 E12 E13 E15 E16 E19 E20 E21；F07 F10 F11 F12 F13 F14 F15 F16 F17 F18 F19 F20 F24；G01 G02 G03 G04 G05 G06 G07 G08 G09 G10 G12 G13 G16；L01–L16。補充技術 ID（20）：ST-03 ST-04 ST-05 ST-06 ST-08 ST-09 ST-10；OR-05 OR-06 OR-07 OR-09；CRM-01 CRM-02 CRM-04；PAY-03 PAY-04；FIN-01 FIN-02 FIN-03 FIN-04。共 78 個由 P1/P2 改為 P0，沒有新增需求 ID。Excel 不再屬可延後項目；P3 手工合併客戶、自動收款及架構重寫仍暫緩。

## 1. 內容索引

| 章節 | 內容 |
|---|---|
| 2 | 商業、架構、碼、試用及 Demo 詳細規格（沿用 v2.0） |
| 3 | 原始 A01–O14 逐項工程要求（P0–P2） |
| 4 | P3 暫緩索引（不執行） |
| 5 | v2.0 119 項補充技術規格（逐 ID） |
| 6 | 64 個原始 UI/UX 微項 |
| 7 | 28 組逐頁 UI/UX 驗收 |
| 8 | 安全、測試、商業渠道、會面、KPI、批次、Codex 指令 |
| 9 | 交付記錄與驗證 |

## 2. 商業與架構規格（保留 v2.0）


01 / PRODUCT DECISIONS

## 商業定位及已定方向

Tallymint 唔係完整網店建站平台。買家繼續喺 IG、WhatsApp、市集等原有渠道落單；店主用 Tallymint 查貨、開單、獨立留貨、人工核款、寄件及交收。第一批鎖定同一批有限現貨喺多渠道銷售嘅香港小店。競爭對象首先係聊天軟件＋試算表＋人手記錄。

試用（初步選擇）**14 日**免費、無自動扣款建議

標準月費測試**HK$68**未對外正式公布

首批試點**3 間**2 間重複使用、1 間實付

聯盟介紹**1–2 間**自願參與、日後優惠

Kyle 已選擇免費試用＋限期優惠、親自協助設定及匯入。先前建議首三個付費月 HK$48、其後 HK$68、首三間，仍待批准；不可當成正式價格。建議手動續費，試用啟用方式、保留期、退款政策、付款渠道、名額、月費計算方式及適用方案待決定。第一批唔需要多級複雜套餐或終身買斷。

### 已核對嘅 GitHub 基準

[main · 859b3563bdb4fd739789547e66aa1bacc6d1aa30](https://github.com/Kylekk29/Tallymint/commit/859b3563bdb4fd739789547e66aa1bacc6d1aa30)（上一輪讀取）。Tallymint CI、Static Security Checks 均 completed / success。已讀 HANDOFF、README、PILOT、V1 tracker、UI/UX audit、.env.example、trials.py、app.py、ui.js、landing、admin、CI workflow 嘅相關部分。此輪係計劃整合，冇重新執行測試、未全面逐行審查，唔代表今日生產環境已驗收。

| 現況證據 | 商業落差／下一步 |
| --- | --- |
| `server/trials.py` TRIAL\_DAYS=60；README 註冊日起計；`web/landing.html` 60 日字句硬編碼；`/api/signup/options` 提供 pilot\_days。 | 14 日須 server policy 主導；首頁、註冊、管理員及文件同步；保留已授權舊期限。 |
| `web/admin.html` 已有人工續期；`server/app.py` grant 以 max(until,now)+days 延長。 | 現有授權並不等於付款；新付款審批須冪等、記錄金額與參考，避免重複延長；手動授權另行審計。 |
| 合作活動 API 有名額、註冊、驗證、試用及人工付費來源，旗標預設關閉；不改價格及授權。 | 保留來源追蹤，新增通用 Coupon、獨立 Redemption；歷史合作紀錄不能自動兌換。 |
| `ui.js` demoShop() 建立本機假資料；重新載入清空，訂單訊息已有覆核複製 modal。 | 改為獨立持久化 Demo DB session；保留覆核功能，加成功後快速回覆；唔讀／唔發 DM。 |
| 庫存、CRM、折扣、預訂、訂金、批量交付、任意日期報表等已有增量實作。 | 部分旗標預設 0；須先驗整合、權限、備份、真機，唔好重造已有功能或一鍵全部開啟。 |
| UI audit 記錄主要導覽、狀態、表單、焦點及 320–1366px Chromium 改善。 | 真 iPhone／Android／iPad、Safari、讀屏、PWA、細小按鈕、鍵盤及業務流程仍需驗收。 |
| 單 VPS SQLite、Python WSGI/Gunicorn、原生 HTML/CSS/JS、PWA/Windows launcher；Stripe 關閉。 | 保留架構。正式部署走 Compose/Nginx TLS；開發入口 python main.py，唔將開發伺服器當生產。 |

研究有 112 間商品商戶、28 個對照、33 個合作渠道、20 項競品或替代、13 間短名單及 237 條證據；只代表候選樣本，唔係活躍用戶、需求或付費證據。

02 / DURABLE ARCHITECTURE

## 持久化資料庫：所有重要狀態必須落 DB

按 Kyle 新要求，RAM、瀏覽器 localStorage、單一 worker 記憶體均不可作任何已提交業務紀錄嘅唯一來源。UI 暫態例如搜尋文字、尚未提交表單、渲染 cache 可以用 RAM；如需要跨裝置恢復草稿，必須有明確 DB draft、權限及清理政策，唔將敏感資料放入本機無保護儲存。密碼、session token 不儲存明文；任何快取都可重建。

```
Web / PWA / Windows launcher
       │ HTTPS (Nginx)
       ▼
Gunicorn WSGI API ── expiry / backup / outbox workers
       │ server authentication + tenant + entitlement
       ▼
SQLite persistent volume ── transactional business records
       ├─ merchant document / order ledger / audit
       ├─ trial policy / billing / coupon / redemption / attribution
       └─ durable jobs / operation receipts / image metadata
Separate demo DB + durable demo sessions + isolated fake images
Encrypted off-server backups → isolated restore → reconcile
```

現有 managed 商戶文件仍可保留；唔因為新功能一次過將所有 document JSON 拆成大量關聯表。新增授權、金流、碼及審計用具約束嘅 relational tables；legacy Tallymint-1 加密遷移保持相容。商戶商品圖片原有私有檔案儲存可保留持久化、權限、雜湊、DB metadata 及一致備份；如 Kyle 要求圖片 bytes 亦必須直接入 DB，先評估 SQLite BLOB、容量及備份影響再決定，唔自行改儲存方式。

| 資料類別 | 持久化建議／控制 |
| --- | --- |
| 帳戶／店舖／員工 | 沿用現有 shop / identity / sessions；角色、撤銷、MFA 資料加密；逐步獨立個人 identity 與店舖 membership，唔阻首批試點。 |
| 交易及庫存 | 現有 managed document revision + immutable stock/financial events；operation receipt、狀態轉移、writer transaction；任何修改不能改寫歷史成交。 |
| Trial / Subscription | policy version、activation deadline、start/end、entitlement grants、狀態及來源、歷史保留。 |
| Billing | billing requests、payment reviews、payment references、price snapshots、receipts、proof metadata、audit；與商戶自己向買家收款完全分開。 |
| Coupon / Redemption / Attribution | 各自 table、生命週期、FK、quota transaction、唯一限制、operation IDs、使用及撤銷紀錄；不靠 RAM counter。 |
| Demo | 隔離 DB、session ID、seed version、created/last activity/expires、shop data、operation receipts；明確 reset、重開瀏覽器仍可恢復有效 session。過期依政策刪除假資料。 |
| 工作及通知 | 持久化 job/outbox，due time、attempt、status、dedupe、last error；worker crash/restart 後可恢復。通知不自動發 IG/WhatsApp。 |
| 活動資料／支援 | 同意記錄、匿名產品使用事件、support case、來源代碼、回訪紀錄；最少收集，訂保留期，不傳訂單內容給第三方。 |

### 一致性與部署原則

- SQLite persistent volume、外鍵、合理 busy timeout、短 writer transaction；以現有 DB 設定為準，WAL 或新 index 必須量測及驗收後採用。禁止一個 worker 用 RAM cache 當權威。
- 每次寫入校驗 tenant、role、entitlement、revision/operation ID；原子扣配額、授權及付款狀態；失敗全 rollback。
- 以 UTC 儲存時間、Asia/Hong\_Kong 顯示與報表日界線；金額整數分，百分比 basis points。
- 每項 migration 要版本化、備份、可重複執行、舊資料核對、不可逆變更採 expand/contract。新 schema/資料出現後唔可盲目退舊版。
- 備份包括資料庫、一致嘅圖片／附件、必要密鑰及版本；加密異地保存及隔離還原，測 RPO/RTO。實際負載證明 SQLite 不夠先考慮 PostgreSQL。

03 / PROMOTION & ENTITLEMENT

## 三套獨立概念：Coupon、Service Redemption、Referral Attribution

| 概念 | Coupon Code 通用優惠碼 | Service Redemption Code 服務兌換碼 | Referral Attribution 來源追蹤 |
| --- | --- | --- | --- |
| 目的 | 改變 Tallymint 訂閱應付價（包括聯盟、IG、節日、創始商戶等活動）。 | 直接兌換指定服務或權益，例如 Starter 30 日、額外匯入支援；不一定涉及金錢。 | 知道商戶由邊個渠道而來，唔自動送優惠或改授權。 |
| 使用時機 | 商戶 Settings → 訂閱及續期 → 付款前套用。 | Settings → 兌換服務 → 先預覽 → 確認兌換。 | 登記／自願提交來源，專屬分享 link 或合作活動。 |
| 效果 | 報價減免；付款核實後才開通（零元訂單政策另決）。 | 有效碼原子核銷並產生 entitlement/service grant，記錄非付款收入。 | 只記渠道與轉化，不算作收款。 |
| 例子（未批准） | FOUNDING48：首三個符合資格付費月 HK$48；ALLIANCE20：首月減 HK$20。 | 30 日 Starter；一次商品匯入支援；指定服務 credits。 | alliance / market-organiser / instagram-organic。 |
| 限制 | 固定金額／百分比／固定優惠價、適用 plan、有效期、總及每店上限、首付限定、不可疊加。 | 單次／有限次、發碼／兌換截止、服務使用期、綁定店舖可選、eligibility、禁止越權或轉售。 | 有同意、來源值 allowlist、不披露店主或買家私人資料。 |

重要：商戶畀自己買家嘅「訂單折扣」係第四個概念，只影響該店成交金額及帳簿，絕不能使用 Tallymint SaaS Coupon／Redemption。原本合作碼轉化記錄保留，但唔自動變成折扣。

### 建議資料模型（概念 schema；實作先對照現有 DB）

| Table / Entity | 必要欄位及 constraint |
| --- | --- |
| `coupon_campaigns` | id, name, normalized\_code/hash, status, kind, amount\_minor/bps/fixed\_price, currency, valid\_from/to, max\_uses, per\_shop\_limit, eligible\_plan, eligible\_first\_payment, cycle\_limit, created\_by, policy\_version；固定價不得大於基礎價，折扣不得負數。 |
| `coupon_claims` | coupon\_id, shop\_id, billing\_request\_id, state (reserved/consumed/released), reserved\_until, price\_snapshot, operation\_id, timestamps；約束每張付款要求只能一個碼，並鎖內檢查名額及每店限制。 |
| `redemption_codes` | id, code\_digest, hint, benefit\_type, plan/service\_key, duration/units, max\_uses, per\_shop\_limit, redeem\_from/to, allowed\_shop\_id, status, created\_by, revoked\_at；高熵隨機服務碼只顯示一次，DB 保存 digest。 |
| `redemption_events` | code\_id, shop\_id, actor\_id, grant\_id, operation\_id, redeemed\_at, result；unique operation + atomic grant；不可因網絡重試再次兌換。 |
| `entitlement_grants` | shop\_id, source\_type (trial/payment/redemption/admin), source\_id, plan/benefit, effective\_start/end, units, state, snapshot, created\_by；唯一來源 ID，撤銷採補償紀錄。 |
| `service_usage` | grant\_id, consumed units, action/case\_id, actor, timestamp；非時限服務需實際履行/核銷紀錄。 |
| `referral_attribution` | shop\_id, source, campaign\_id, consent, first-touch timestamp；沿用或遷移既有 partner\_promos；來源同優惠互不依賴。 |

### 操作規則、介面及例外

1. Coupon 管理：建立 → 預覽 → 啟用 → 暫停／到期 → 封存；已使用活動唔可直接刪除或改舊報價。修改價值建立新版本。可見總名額、已預留、已用、釋放及付款轉化；搜尋、filter、CSV 不含敏感資料。
2. Coupon quote：server 重算 eligible plan + 優惠 + 金額 + deadline，client 唔可信；顯示原價、折扣、應付、優惠何時結束、之後正常價。只預覽不改授權；付款請求鎖內 reserve quota；逾期釋放；付款已核對後原子 consume。超時轉帳進人工 exception queue，唔默認接受過期價。
3. Service Redeem：輸入 → server preview → 顯示內容與起止 → 確認 → 單 transaction 核銷及 grant → 顯示成功收據／記錄。已付費期間要排隊延長同一方案，跨 plan 升降級規則未定時拒絕混用。不可用碼兌現、不得改過往付款。
4. 管理員權限分離：發碼、停碼、查統計、審付款、人工 grant 具名 MFA 及 audit；敏感操作重確認；唔將可兌換明碼寫 log/URL/analytics。
5. 碼輸入：支援貼上、去前後空白、清楚顯示大小寫規則；格式錯誤、已用、失效、不適用、額滿提供安全提示；rate limit 防猜碼；失敗唔透露其他店資料。
6. 備份恢復後不可再次兌換：核對 redemption event、grant、payment receipt、reservation；如還原到舊時間點需對帳外部付款及歷史碼，唔直接重開核銷。

### 最低測試矩陣

最後一個名額兩店同時使用；同店多裝置；重複提交／response loss；到期邊界；paused／revoked；優惠與兌換不疊加；折扣分／百分比捨入；重複參考付款；零元、過期、部分款及退款處理；舊合作碼仍只追蹤來源；服務碼成功後重啟仍有效；跨店越權、暴力猜碼、審計、還原對帳。全部須在合成環境驗收，未通過唔可正式開碼。

04 / COMMERCIAL LIFECYCLE

## 14 日試用、HK$68 訂閱、人工收款

建議新試點由完成基本設定、店主明確啟用起計 14×24 小時；待啟用期限（建議註冊後 7 日）要決定。啟用前可用練習／設定模式，須定義可否寫真資料，未安全放行時只用假資料。既有 60 日試用及既有付費授權不可縮短。防重複試用沿用已驗證信箱 fingerprint 與原有 policy，唔自動判定不同店係作弊。

```
registered → email_verified → pending_activation → trial_active
→ trial_expired / read_only → paid_active → expired / read_only
                           ↘ redemption_grant（獨立來源）
Billing request: quoted → awaiting_payment → submitted → reviewing
→ approved / rejected / expired / manual_exception
Approved: transaction creates receipt + entitlement grant + coupon consumption
```

| 商戶端 | 平台端與驗收 |
| --- | --- |
| 註冊顯示 14 日、開始條件、期限、可用功能、無自動扣款、客服及政策。 | 單一 versioned policy 出 API；前端、Landing、Email、Admin、README/PILOT/guide 一致；fallback 不亂顯示價。 |
| Settings → 訂閱及續期：現有方案、到期日、剩餘天數、價格、優惠、用量、付款紀錄、服務兌換入口。 | 試用、付費、贈送、管理員授權分開；不能將授權數視為付費數；所有金額/方案由 server 計算。 |
| 選方案 → Coupon → 確認金額 → FPS／銀行轉帳（AlipayHK 待確認）→ 上傳付款證明／參考 → 查審批。 | 實際到帳才批准；截圖不是到帳證據。proof 私有、限制尺寸及格式、去 EXIF、scan/decoder、審批員具名；不得公開收款戶口直至批准。 |
| 待核對、已批准、未能核實及清楚下一步；付款成功顯示新到期日及可下載收據。 | 唯一 payment reference（依實際渠道 scope）、operation ID、禁止雙審批、原子 grant；到期前續費保留剩餘日；拒絕不改授權；非正常金額人工處理。 |
| 到期前提醒（建議 D12），到期只讀、匯出、支援；不自動扣款。 | 持久化 outbox、重試及去重；到期不改舊訂單，核對所有角色／API 的寫入守衛、CSV、完整匯出及復權；資料保留建議 30 日，待批准及政策核對。 |

「每月」係 30 日定曆月、跨月開始日期、優惠連續三個月或首三張合資格付款、停用後重新訂閱如何計、退款及欠款處理，均待 Kyle 確認。第一版只做一個付費方案及手動核款，唔自動開 Stripe、唔代商戶收買家錢。真實收費須有批准同可核對對帳流程。

05 / DEMO & FIRST USE

## 真介面、假資料、持久化 Demo

保留現有 /demo 及正式 UI，將 local in-memory demo 改為獨立持久化 session。建議可用 demo.tallymint.shop（未驗證域名或部署）；每位訪客有獨立隨機 session，隔離 DB 或隔離實例，無正式商戶憑證。DB session 有 TTL（建議 24 小時，待定），明確重設只清自己假資料；服務重啟及頁面重載後仍可恢復未過期 session。所有試玩交易均為假，不觸發真郵件、付款、公開查單、寄件、外部 API。

示範預載有實物庫存、可售、已留貨、缺貨、下架、不同規格、待付款、已付款未交收、舊客、退款及供應商假資料；相片用有權使用或自製素材；圖片與產品對應。清楚「示範店｜請勿輸入真實客人資料」，有退出／重設及申請試點按鈕。限流、配額及清理工人持久化。

### 示範操作與私人備案

60 秒短片：搜尋 DEMO-LAST-1 → 查剩 1 件 → 留貨（未付款、24 小時）→ 可售變 0 → 覆核複製回覆。另用獨立商品示範直接開單、人工核款及交收；重設才重複最後一件。今日要跟進未驗證時只講概念。若公開 Demo 未好，用隔離測試環境由 Kyle 親自展示，再以已錄真介面短片備援；唔因網站未完成而停訪談。

### Onboarding 流程

店舖名稱、電郵、密碼、選填聯絡電話／店舖連結（用途待定）→ 電郵驗證／重寄 → 新店任務清單 → 選新增一款或匯入 CSV → 確認現貨 → 模擬首單／正式首單分開 → 首次留貨、付款、交收 → 開始試用（策略待批准）。引導可跳過、續做、重播，步驟完成由 DB 儲存；新店唔顯示未驗收付費功能。目標新店主十分鐘內無提示完成首項操作，實測而非口號。

## 3. 原始 Engineering Register — 270 個 P0–P2 項目

每一個 ID 都係獨立驗收單元。下列「工作及驗收」同共通 DoD 合併使用；模組路徑係定位建議，唔係尚未核實的實作斷言。

### A. 品牌及公開網站（18 項）

定位：`web/landing.html、page.html、build_frontend.py、web/app.webmanifest、web/sw.js`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| A01 | P1 | 統一 Logo、Favicon、PWA Icon、Windows Icon | 建立獲批准品牌資產及各尺寸版本，由 canonical generator 管理；核對桌面、瀏覽器標籤、PWA 安裝、Windows 捷徑及高 DPI 圖示一致。 | 待核對 / — |
| A02 | P1 | 改善 Landing Page 視覺層次及留白 | 保留現有配色，按定位、痛點、工作流程、Demo、定價、FAQ、聯絡重排；320px、768px、1366px 無擠壓、橫向溢出或多個競爭主按鈕。 | 待核對 / — |
| A03 | P1 | 首屏直接展示真實產品介面 | 使用同版本真介面假資料截圖，標示示範、提供 alt 及響應式尺寸；不得以未實作 mockup 作上線宣傳。 | 待核對 / — |
| A04 | P1 | 清楚介紹適合邊類商戶 | 文案明確香港 IG、WhatsApp、市集共用現貨小店及非建站平台；訪談店主可正確復述定位。 | 待核對 / — |
| A05 | P1 | 加入 IG／WhatsApp／市集營運情境 | 展示最後一件、直接開單、獨立留貨及複製回覆；不得暗示讀取私訊或自動同步外部訂單。 | 待核對 / — |
| A06 | P0 | 獨立 Pricing 區域及優惠條款 | 正式價格、試用、期限、續費及限制從 server policy 讀取；未批准顯示待定，測 14 日、新舊政策及 API 失敗 fallback。 | PARTIALLY IMPLEMENTED — server policy API、landing/註冊動態讀取；價格仍標示測試價。測試：server/test_commercial_codes.py；commit fb64011；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| A07 | P1 | 突出免費試玩及申請試用按鈕 | 手機首屏主要 CTA 至 Demo、次要試用及登入；SMTP 未就緒或註冊關閉時顯示合理替代，無死鏈。 | 待核對 / — |
| A08 | P1 | 完善 FAQ | 覆蓋適用商戶、付款非代收、留貨、到期、資料匯出、私隱、客服及退款政策；未批准條款不可承諾。 | 待核對 / — |
| A09 | P0 | 加入正式客服及聯絡資料 | 由 Kyle 提供真實電郵、支援時段及聯絡方式；驗證連結及實際收件；不得虛構地址或公開私人資料。 | 待核對 / — |
| A10 | P1 | 加入 Instagram、社交媒體及文件連結 | 只加入已批准有效 URL，外連安全屬性及可辨識文字；未有資料隱藏而非空連結。 | 待核對 / — |
| A11 | P0 | 完善繁體中文私隱政策及使用條款 | 列營運者、用途、保留、匯出、刪除、收款與試用規則；版本化同意記錄入 DB；由 Kyle 審批，不當成法律合規認證。 | 待核對 / — |
| A12 | P1 | Open Graph 社交分享圖片 | 加入真介面假資料分享圖、title、description、canonical URL；檢查手機分享裁切及無私人資料。 | 待核對 / — |
| A13 | P2 | SEO title、description、sitemap | 公開頁設定 zh-Hant-HK、canonical、sitemap 及 robots；admin、私頁、demo session noindex；檢查公開 URL 與 404。 | 待核對 / — |
| A14 | P1 | 404、500、503 專用錯誤頁 | 維持正確 HTTP status，提供返回首頁／重試／支援；不得顯示 stack trace、secret 或未知交易成功提示。 | 待核對 / — |
| A15 | P2 | 網站服務狀態頁 | 從健康檢查及 DB 持久事件提供可用、維護、事故狀態；不曝露內部 IP、版本漏洞及客戶資料；假故障演練。 | 待核對 / — |
| A16 | P2 | 產品更新紀錄 Changelog | 版本、日期及實際發佈功能清楚區分計劃；由已驗收 release 產生，連結有效且可手機閱讀。 | 待核對 / — |
| A17 | P2 | 已獲同意嘅真實商戶案例 | 資料庫記錄同意版本及撤回；內容、Logo、節省時間以實測及批准為準；無案例先隱藏區域。 | 待核對 / — |
| A18 | P1 | 手機版導覽及頁尾排版改善 | 觸控區、safe area、長文字、政策連結、登入及 CTA 可達；真機 iPhone/Android/iPad 驗收。 | 待核對 / — |

### B. 公開互動 Demo（15 項）

定位：`ui.js、core.js、server/app.py、獨立 Demo DB、tests/browser.cjs`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| B01 | P1 | 所有 Demo 頁面顯示示範模式標記 | 共用 layout 固定示範提示及退出；所有路由包括詳情和設定均顯示，截圖及分享不誤認正式店。 | PARTIALLY IMPLEMENTED — 示範模式 banner 固定顯示「示範店｜請勿輸入真實客戶資料」、重設/申請試用/退出；所有視圖屬同一 SPA 共用 render；伺服器 demo cookie 隔離；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B02 | P1 | 明確提示不得輸入真實客戶資料 | 初次進入及敏感欄位提示只用假資料；限制輸入與保留時間，測清除與到期，不收集真付款資料。 | PARTIALLY IMPLEMENTED — 示範 banner 明確提示請勿輸入真實客戶資料；server 只存虛構 demo DB、TTL 24h、額度/大小限制；不收集真付款資料；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B03 | P1 | 部分 SVG 商品插畫換成真實感商品圖片 | 使用有使用權或自製假商品圖，持久化儲存、壓縮、alt、縮圖及錯誤替代；無熱連結依賴或真客戶圖。 | 待核對 / — |
| B04 | P2 | 不同商戶常見營運情境 | 版本化 seed：服飾規格、手作限量、市集共用貨、待交付；每個 seed 有獨立 DB session，能 reset 並測試。 | PARTIALLY IMPLEMENTED — 版本化 seed demo-v1：47 個商品規格、14 張假訂單（留貨/待付款/已付款待寄/已寄出/退款/取消/過期）、下架及零庫存、最後一件 DEMO-LAST-1、假客戶分組；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B05 | P1 | 60 秒互動導覽 | 引導查貨、開單、留貨、複製回覆；可跳過重播、進度入 DB；真機不遮擋操作，60 秒只是示範目標。 | 待核對 / — |
| B06 | P1 | 一鍵重設示範店資料 | 鎖內只重設當前 demo session，核對 seed 版本、清理舊 receipts，重試冪等；其他訪客及正式店不受影響。 | IMPLEMENTED — TESTS PENDING — 一鍵重設只重設當前 demo session：交易內換新 seed、revision+1、清空 operations/events、extends TTL；其他訪客不受影響；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B07 | P1 | 示範直接開單及獨立留貨 | 兩路使用相同核心驗證，留貨無需付款；最後一件可售歸零，取消/轉單後數量正確。 | PARTIALLY IMPLEMENTED — 直接開單/留貨沿用正式 UI + client validateMergedShop；server PUT 以 managed_validation.validate 驗證及 revision/operation 冪等；DEMO-LAST-1 最後一件可售歸零；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B08 | P1 | 示範商品匯入及客戶歷史 | 提供假 CSV 與假客戶，驗證 mapping、預覽及直接開原單；不得接觸真商戶 CRM。 | 待核對 / — |
| B09 | P2 | 示範訂單修改、折扣及退款 | 只展示已驗收旗標功能；驗證假成交快照、調整、退款與退貨互相獨立，無真金流。 | PARTIALLY IMPLEMENTED — seed 含已付款待寄/已寄出/退款假訂單；示範沿用已驗證的折扣/退款/退貨核心驗證；無真金流；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B10 | P1 | 示範完成後自然引導申請試用 | 成功頁提供註冊及自願聯絡 CTA，明示 Demo 資料不搬入正式店；Demo 完成事件持久化去重。 | PARTIALLY IMPLEMENTED — 示範 banner 提供「申請試用」CTA；demo events API 記錄 start/completed 去重；明示不搬入正式店舖；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B11 | P0 | Demo 無法發送真實訊息或觸發收款 | server demo identity 禁 SMTP、實收、物流、正式查單、外部寫入；直接 API 攻擊亦被拒，測負面案例。 | VERIFIED — server demo identity 只操作獨立 demo.sqlite3；無 SMTP/付款/物流/公開查單/外部寫入程式路徑；demo cookie 對 /api/shop、/api/entitlement、/api/billing、/api/admi；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B12 | P2 | 記錄匿名 Demo 使用及完成事件 | DB event_id、session、step、timestamp、去重及保留政策；不可收訊息內容、聯絡資料或跨站 fingerprint。 | PARTIALLY IMPLEMENTED — demo_events(session_hash, step UNIQUE) 持久匿名事件；API 限 allowlist step，同 session 每 step 去重；UI 記錄 start/copy_reply/order；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| B13 | P2 | 聯盟專屬 Demo 連結 | 同意後提供 campaign link 到同一 Demo，來源獨立於碼；隔離與匿名統計，無授權或優惠副作用。 | 待核對 / — |
| B14 | P2 | 獨立 Demo 子域名 | 如獲批准，DNS/TLS、精確 origin、獨立 cookie scope 與 DB；先 staging，未批准保持 /demo，不宣稱已上線。 | 待核對 / — |
| B15 | P0 | Demo 與正式店舖資料完全隔離 | 專用 DB、schema/seed、session quota/TTL、獨立資產；重啟保持未到期資料、跨 session/tenant 請求拒絕、過期清理。 | VERIFIED — 專用 DATA/demo/demo.sqlite3、獨立 __Host-tallymint-demo cookie、每訪客 session、seed version、revision/operation 冪等、TTL 24h、容量 200、有效期限/清理、re；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |

### C. 帳戶及 Onboarding（18 項）

定位：`ui.js、server/trials.py、server/app.py、server/admin_identity.py、SMTP`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| C01 | P1 | 縮短註冊表格 | 核心必填店名、電郵、密碼及條款；其他按需要後置；驗證失敗保留非敏感欄位，測新手獨立完成。 | 待核對 / — |
| C02 | P1 | 支援中文及英文店舖名稱 | 沿用 NFKC/casefold/空白規則與唯一 URL，Unicode 顯示、舊同名不合併；並行同名及改名測試。 | PARTIALLY IMPLEMENTED — NFKC/casefold 名稱唯一沿用；店舖 URL 支援 2-40 字元拉丁名（例：「kk」→ /shop/kk；同名拒絕、同名不同 slug 後綴）；舊店 URL 不變；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| C03 | P2 | 手機號碼及 IG Link 選填 | 最少收集、格式與安全 URL 驗證、目的說明；留空可註冊，編輯及匯出受權限控制。 | 待核對 / — |
| C04 | P1 | 改善重複店名錯誤提示 | 顯示可更改店名的下一步；不透露其他店資料；並行競爭 server 拒絕後保留表單。 | 待核對 / — |
| C05 | P1 | 密碼顯示／隱藏按鈕 | 可鍵盤操作、有 aria-label、預設隱藏、不將密碼寫 log 或 DB 明文；測 iOS/Android。 | 待核對 / — |
| C06 | P1 | 密碼管理器及 Autofill 相容性 | 設正確 autocomplete、input type、標籤及 Enter 行為；註冊/登入/重設均測，不妨礙貼上。 | 待核對 / — |
| C07 | P1 | 電郵打錯後安全更正 | 未驗證帳戶經授權更正，撤銷舊 token、重新送信、重新核對 trial claim；已驗證更改需重驗身分及新信箱。 | 待核對 / — |
| C08 | P1 | 驗證電郵重寄倒數及狀態 | server 限流、過期和失敗提示，SMTP 失敗不使舊有效 link 作廢；倒數 UI 不作權威。 | 待核對 / — |
| C09 | P0 | 登記條款自然香港繁中 | 本地化 Terms/Privacy 同意，DB 記錄版本/時間；同意服務條款不等於推廣同意，測兩者獨立。 | 待核對 / — |
| C10 | P0 | 推廣電郵同必要帳戶通知分開 | 沿用獨立 opt-in，預設 off，可撤回，必要驗證及重設不受影響；DB preference、測取消與還原。 | 待核對 / — |
| C11 | P1 | 初次使用 Spotlight Tutorial | 聚焦真按鈕，遮罩不阻鍵盤、縮放、手機 safe area；練習不寫正式帳簿，測每一步。 | 待核對 / — |
| C12 | P1 | 教學可跳過、恢復及重新播放 | DB 保存版本、完成步驟及跳過狀態；跨裝置恢復，重新播放不重複建立商品或訂單。 | 待核對 / — |
| C13 | P1 | 店舖設定完成進度 | 用 DB 實際設定/操作計算，顯示下一步；不可將完成教學當付費或正式 trial 激活。 | 待核對 / — |
| C14 | P1 | 新店主專用 CSV 匯入引導 | 提供範本、欄位 mapping、零庫存、預覽及錯誤行；同一次提交不得重複加貨。 | 待核對 / — |
| C15 | P2 | 練習訂單模式 | 隔離 practice DB/session，清楚練習標記及重設；真店帳簿、庫存及 KPI 不受影響。 | 待核對 / — |
| C16 | P0 | 完成設定後正式啟動試用 | 待 Kyle 確認 activation 規則/截止；DB policy、start/end 一次性，14×24h 或批准定義，舊 60 日不縮短。 | PARTIALLY IMPLEMENTED — 新註冊電郵驗證後 14 日 policy；舊 until 保留；activation 規則待批。測試：server/test_commercial_codes.py；commit fb64011 |
| C17 | P1 | 創辦人開店支援入口 | 設定頁提供已批准支援方式，自願聯絡及 case DB；不要求密碼、不自動代登入，記錄設定工時。 | 待核對 / — |
| C18 | P2 | Passkey 登入 | 先驗 TOTP，按 WebAuthn RP ID/origin/challenge 持久化、counter、復原及撤銷設計；測 replay 與多裝置，不降低現有 MFA。 | 待核對 / — |

### D. 每日工作台（14 項）

定位：`ui.js、core.js、server/app.py、managed document`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| D01 | P1 | 待付款訂單集中顯示 | 由已保存應收及實收計算、按到期/建立時間排序；點入原單，付款後跨裝置同步移除。 | 待核對 / — |
| D02 | P1 | 即將到期留貨 | 使用 server deadline 及 HKT 顯示，門檻可配置；到期 worker/reload/取消後一致，無重覆回補。 | 待核對 / — |
| D03 | P1 | 已付款待交付 | 只列合法待寄件/自取、預訂配齊規則；狀態轉移後移除，金流不受交付重試影響。 | 待核對 / — |
| D04 | P2 | 今日交收安排 | 持久化交收時段、地點及 HKT 日期，僅有權限者看詳細資料；過期未完成清楚標示。 | 待核對 / — |
| D05 | P1 | 低庫存及缺貨提醒 | 按 SKU 可售/實物與低庫存門檻清楚定義；下架不當補貨提醒，零庫存可篩選。 | 待核對 / — |
| D06 | P2 | 訂金尾數待收 | 沿用付款 events，列累計已收及欠款；部分退款/取消後重算，不與全額待付款重複計數。 | 待核對 / — |
| D07 | P2 | 延遲到貨預訂 | 基於既有預訂批次 ETA 及實收分配；顯示延期/未到齊，不能當現貨。 | 待核對 / — |
| D08 | P1 | 每項提醒直接開啟相關訂單 | 使用穩定 order ID、權限檢查、返回保留 filter/scroll；封存或已不存在安全提示。 | 待核對 / — |
| D09 | P1 | 重要程度及到期時間排序 | 逾期/即將到期優先、同時間穩定排序；時區及空 deadline 邊界測試。 | 待核對 / — |
| D10 | P2 | 今日、未來七日、全部待辦篩選 | HKT 首尾界線、無日期分類、結果數；畫面與原單狀態一致。 | 待核對 / — |
| D11 | P1 | 快速開單及查貨入口 | 首頁主要按鈕直達既有流程，唯讀只見查貨；返回不丟失合法草稿。 | 待核對 / — |
| D12 | P0 | 異常交易及同步失敗提醒 | 由持久 receipts/jobs 判斷未知結果；先查原提交而非重開單，錯誤恢復後移除；不顯示假成功。 | 待核對 / — |
| D13 | P1 | 店主同員工顯示不同工作內容 | 由 server role projection 決定資料；唯讀無金流/客戶敏感資料，跨店切換清除舊畫面。 | 待核對 / — |
| D14 | P2 | 全部工作完成後空狀態 | 顯示已處理晒及下一步，與載入/網絡失敗分開；零計數真實，不以空白代表完成。 | 待核對 / — |

### E. 商品及庫存（21 項）

定位：`core.js、ui.js、server/managed_validation.py、image storage、CSV`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| E01 | P0 | 商品分類及自訂標籤 | 持久 shop-scoped category/tag ID、改名/封存及多選篩選；不改歷史 SKU，跨店拒絕。 | 待核對 / — |
| E02 | P0 | 商品主圖及多張圖片 | DB 管理圖片關聯、排序與主圖；依核准 blob 政策持久化，權限、容量、刪除/還原一致。 | 待核對 / — |
| E03 | P0 | 相片排序、裁剪及壓縮 | 上載前預覽、方向、裁剪、壓縮，保存合法格式與 hash；測取消、超限、失敗、手機 HEIC 可理解備案。 | 待核對 / — |
| E04 | P0 | 複製商品並建立新 SKU | 複製可選欄位，不複製庫存異動、舊成交或唯一 SKU；預設新現貨需確認，server 防重。 | 待核對 / — |
| E05 | P0 | 商品規格批量生成 | 組合規格預覽、SKU 唯一、數量限制、價格/成本可分別調整；原子提交且可取消未確認預覽。 | 待核對 / — |
| E06 | P0 | 批量修改售價及成本 | 核對已有批量改價；預覽原新值、所選範圍、權限、整數分，歷史成交/成本快照保持不變。 | 待核對 / — |
| E07 | P1 | 批量上下架 | 驗收已有搜尋結果批量操作；下架禁止新單、保留原單及庫存，重上架不重建 SKU。 | 待核對 / — |
| E08 | P0 | 批量增加庫存及到貨 | 指定批次及原因、增量/覆蓋分開，writer lock 與每 SKU movement；重試不重複入庫。 | 待核對 / — |
| E09 | P0 | 獨立盤點模式 | DB 盤點 session、預期/實數、差異、草稿/確認；並行交易後需重新核對，允許 0。 | 待核對 / — |
| E10 | P0 | 盤點差異及調整原因 | 原子記錄 before/after/delta、actor、reason、batch；不可將已預留量靜默降至非法，歷史可追查。 | 待核對 / — |
| E11 | P0 | 防止 CSV 批次誤重複入庫 | 同 operation 冪等，跨裝置相同 hash/批次發警告並要求確認真正新批次；並行、response loss、再次上載測試。 | 待核對 / — |
| E12 | P0 | 商品 CSV 錯誤行下載 | 列原行號、欄位、原因及可修正值；CSV formula injection 防護，不含其他店資料，錯誤不套用。 | 待核對 / — |
| E13 | P0 | Excel .xlsx 直接匯入 | 安全解析大小、列欄、壓縮比、公式快取及資料類型；不執行巨集，沿用 CSV mapping/preview 及原子提交。 | 待核對 / — |
| E14 | P1 | 常用商品及最近使用商品 | 按店/使用者持久化偏好及已確認操作，去除下架；不根據 RAM-only 歷史，權限及跨裝置驗收。 | 待核對 / — |
| E15 | P0 | SKU、條碼、規格及名稱綜合搜尋 | 核對已有搜尋，多詞、中文、大小寫及精確 SKU；清除、結果數、空狀態與大量資料效能。 | 待核對 / — |
| E16 | P0 | 掃描條碼兼容 iPhone Safari | 能力偵測、相機授權與停止、可用的安全解碼 fallback 或手輸；真機測拒絕/無相機。 | 待核對 / — |
| E17 | P2 | 商品排序：庫存、售價、更新日期 | 穩定排序、缺值明確、篩選相容，按 DB/持久文件真值；手機保留排序狀態。 | 待核對 / — |
| E18 | P1 | 缺貨商品快速篩選 | 以可售零明確定義，區分下架及實物零；顯示結果數與重設，不容許缺貨開新單。 | 待核對 / — |
| E19 | P0 | 供應商資料管理 | 店舖隔離供應商 ID、聯絡與貨品關聯、封存、CSV 權限；不將舊歷史重寫。 | 待核對 / — |
| E20 | P0 | 簡易補貨建議 | 依可售、低庫存及可驗證銷量，說明計算期及未知資料；不自動採購或虛構預測。 | 待核對 / — |
| E21 | P0 | 商品庫存異動歷史 | 按 SKU 顯示 immutable movement、時間、原因、結餘、原單；對帳與匯出一致，成本受角色限制。 | 待核對 / — |

### F. 開單、訂單及留貨（28 項）

定位：`core.js、ui.js、server/managed_validation.py、server/order_pricing.py`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| F01 | P1 | 快速開單所需步驟最少化 | 測搜尋→選規格→結帳→保存的點擊及時間；合併重複步驟，保留必要收款/風險確認。 | 待核對 / — |
| F02 | P1 | 商品數量直接輸入及快速增減 | 驗收已有 +/- 與數字鍵盤；可從超限逐步減回、0 移除需明確，非法小數/負數拒絕。 | 待核對 / — |
| F03 | P1 | 購物籃持續顯示總金額及數量 | 跨頁顯示數量及整數分合計，運費/折扣明細；server quote 為準，失效 SKU 提示。 | 待核對 / — |
| F04 | P1 | 清楚分開直接開單及留貨 | 兩種 CTA 與說明一致；直接單無需先留貨，兩路使用同一庫存權威與保存回執。 | 待核對 / — |
| F05 | P0 | 留貨毋須付款 | 測未付款建立留貨，實物不減、可售減、金流不變；角色和直接 API 均守規則。 | 待核對 / — |
| F06 | P1 | 留貨日期及時間自訂 | HKT 日期時間選擇、server UTC 驗證未來期限及核准上限；顯示確切到期、跨日測試。 | 待核對 / — |
| F07 | P0 | 延長留貨期限 | 僅合法未到期狀態、理由與新期限、權限、原子 revision；與 expiry/取消競爭測試。 | 待核對 / — |
| F08 | P0 | 留貨到期後重新確認有貨 | 到期原子釋放；重新留貨須按最新可售建立，不能復活已售 SKU，並行拒超賣。 | 待核對 / — |
| F09 | P1 | 留貨轉正式訂單毋須重新輸入 | 保原 ID/明細/歷史，付款狀態按實際確認，分配不重扣；重試及到期競爭測試。 | 待核對 / — |
| F10 | P0 | 訂單數量、規格及運費修改 | 核對已有未收款改單，顯示差額與庫存影響，原價歷史與 revision；已收款等未驗路線拒絕。 | 待核對 / — |
| F11 | P0 | 已付款訂單差額調整及對帳 | 以追加修訂及補款/退款 events 處理，不覆寫原帳；限額、原因、對帳與退貨獨立，待政策核准。 | 待核對 / — |
| F12 | P0 | 固定金額及百分比折扣 | 沿用整數分及 basis points、最大餘數分攤、server quote、快照及權限；測邊界、退款、舊單及 flag。 | 待核對 / — |
| F13 | P0 | 訂金、尾數及分次付款 | 沿用 gated payment events，實收/欠款、reference 防重、禁止超收或未收清交付，跨月報表和還原。 | 待核對 / — |
| F14 | P0 | 付款記錄沖銷及更正 | 新增補償 event 連原款、具名 actor/原因、原金額不改；拒重複沖銷、核對現金與權限。 | 待核對 / — |
| F15 | P0 | 部分取消 | 按行/數量修訂、釋放未交付分配，已收款需獨立退款；預訂批次、已交付限制及重試測試。 | 待核對 / — |
| F16 | P0 | 部分退款及部分退貨整合 | 逐行分攤退款上限及實際可售退貨數上限，錢和貨獨立 events；多次及並行不可超退。 | 待核對 / — |
| F17 | P0 | 訂單備註 | DB 保存純文字、長度與 XSS 防護、內部備註不進公開查單或預設回覆；編輯有時間線。 | 待核對 / — |
| F18 | P0 | 自訂訂單標籤 | 店舖隔離 tag 關聯、批量套用及篩選；標籤不代替付款/交收狀態，封存不改歷史。 | 待核對 / — |
| F19 | P0 | 訂單事件時間線 | 顯示真實追加事件、HKT、actor、修改原因和關聯付款/庫存；舊單無事件不虛構。 | 待核對 / — |
| F20 | P0 | 複製舊訂單為新草稿 | 新 draft ID，保可選商品與客戶但重算現價、可售、付款未確認；不複製舊交易、地址需覆核。 | 待核對 / — |
| F21 | P2 | 安全刪除未確認草稿 | DB 草稿僅 owner/有權員工刪除，無庫存/金流副作用；正式單只能取消/void，未知提交先查 receipt。 | 待核對 / — |
| F22 | P1 | 自訂篩選及搜尋 | 訂單號、SKU、暱稱、渠道、日期/狀態；結果數、清除、返回維持，server 權限與大型列表測試。 | 待核對 / — |
| F23 | P1 | 批量操作及操作前預覽 | 明確範圍、數量及逐單合法性，敏感操作避免盲批；atomic 或明確逐筆結果、重試不重覆。 | 待核對 / — |
| F24 | P0 | 訂單 PDF／打印收據 | 以保存快照輸出 HKD、訂單及付款狀態，區分收據/未付款單，私隱欄最少化；測 A4/手機列印。 | 待核對 / — |
| F25 | P1 | 一鍵複製訂單編號 | 詳情/成功頁提供 clipboard、成功/失敗提示及手選備案；不複製未確認單號。 | 待核對 / — |
| F26 | P1 | 一鍵複製客戶回覆 | 沿用 dm() 覆核；保存成功後立即入口、狀態正確、可編輯、不得自動發訊息。 | 待核對 / — |
| F27 | P0 | 斷網及回應遺失後核對原提交 | DB operation receipt、payload fingerprint、fencing；同 operation 重試回原結果，重整/跨 worker/多裝置測試。 | 待核對 / — |
| F28 | P0 | 同一貨品並行訂單防止超賣 | 兩獨立登入同 SKU 最後一件、直接單/留貨/批量衝突；只一張有效分配、失敗方無孤兒付款/異動。 | 待核對 / — |

### G. 客戶管理 CRM（15 項）

定位：`ui.js、core.js、server/managed_validation.py、customer export`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| G01 | P0 | 客戶檔案直接顯示所有歷史訂單 | 沿用穩定 customer ID，分頁、排序、封存及歷史狀態；不以同名自動關聯。 | 待核對 / — |
| G02 | P0 | 點擊歷史訂單直接進入原單 | 按 order ID 導覽、權限及返回位置；刪除/去識別後安全處理。 | 待核對 / — |
| G03 | P0 | 最後購買日期 | 定義有效購買日期及取消/退款處理，按 HKT 真實歷史計算；無記錄顯示未有購買。 | 待核對 / — |
| G04 | P0 | 累計消費及訂單數量 | 分開實收、退款後淨額與單數；按穩定 ID 計算，未連結舊單不猜測，與報表對帳。 | 待核對 / — |
| G05 | P0 | 待付款金額 | 按有效訂單餘額、訂金/取消/退款重算，點入明細；不能將不同幣別或不同店混合。 | 待核對 / — |
| G06 | P0 | 客戶常用交收資料 | 驗收既有常用收件人/電話/地址，明確選用，切換客人不殘留；原單快照不自動更新。 | 待核對 / — |
| G07 | P0 | IG 名稱及 WhatsApp 聯絡欄位 | 選填、純文字/電話驗證、權限、匯出與清理；不連外部帳戶或抓取私訊。 | 待核對 / — |
| G08 | P0 | 客戶備註及標籤 | 持久化純文字及店舖 tag，長度與 XSS、防私隱洩露；不預設進買家回覆。 | 待核對 / — |
| G09 | P0 | 回頭客識別 | 按穩定 ID 及有效購買次數、日期區間，未知身份排除；測退款、同名及歷史連結。 | 待核對 / — |
| G10 | P0 | 疑似重複客戶提示 | 只顯示同店可核對相似聯絡或名稱，不自動合併；避免對未授權員工披露電話。 | 待核對 / — |
| G12 | P0 | 客戶資料 CSV 匯入 | mapping、預覽、重複提示、穩定 ID、明確同意與錯誤行；全批原子或明確逐筆結果。 | 待核對 / — |
| G13 | P0 | 客戶 CSV 匯出 | 核對已有店主匯出，欄位最少化、formula 防護、權限與審計；唯讀及跨店拒絕。 | 待核對 / — |
| G14 | P0 | 個人資料刪除及保留政策 | 按已批准期限、未完成訂單保護、去識別與備份到期處理；保留必要交易/法定紀錄，不自動刪除真資料。 | 待核對 / — |
| G15 | P0 | 員工客戶私隱權限 | server projection 及各 API/匯出/圖片/搜尋均核角色，role revoke 即生效；兩店三角色測試。 | 待核對 / — |
| G16 | P0 | 一鍵複製常用交收資料 | 只在合法店務頁按需複製、顯示收件人覆核、clipboard fallback；不記錄完整私隱到 log。 | 待核對 / — |

### H. 寄件及交收（13 項）

定位：`ui.js、core.js、server/managed_validation.py、web/track.html`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| H01 | P1 | 順豐送貨／自取 | 驗收既有方式、相應必要欄位及交付守衛；自取不強制運單，未收清/未配齊拒交付。 | 待核對 / — |
| H02 | P2 | 智能櫃及便利店交收選項 | 自訂取件點/編號、物流類型與欄位驗證；只人工登記，不承諾第三方即時服務。 | 待核對 / — |
| H03 | P2 | 香港郵政及其他自訂物流 | DB 保存渠道名稱快照及運單，停用不改歷史；外部查件 URL 需 allowlist。 | 待核對 / — |
| H04 | P1 | 自訂面交地點 | 可選用店舖常用地點，原單快照及權限；公開查單不曝露非必要地址。 | 待核對 / — |
| H05 | P1 | 面交日期及時間 | HKT 選擇、UTC 保存、改期理由及今日待辦，過期未交收清楚提示。 | 待核對 / — |
| H06 | P1 | 運單號碼快速複製 | 詳情及寄件清單一鍵複製，失敗 fallback、空運單禁用；核對正確訂單。 | 待核對 / — |
| H07 | P2 | 根據物流商提供正確查件連結 | 使用已核實官方 HTTPS 規則，encode 運單、未知物流手動複製，不把地址或姓名放 URL。 | 待核對 / — |
| H08 | P1 | 批量標記已寄件 | 驗收已有最多 100 張，選取範圍、逐筆運單及同 SKU movement 結餘；失敗不重複扣貨。 | 待核對 / — |
| H09 | P2 | 執貨清單按 SKU 合併 | 對有效待交付分配聚合，原單可追溯，部分交付及下架歷史 SKU 正確；不含私隱。 | 待核對 / — |
| H10 | P2 | 每日交收清單 | 按 HKT 日期/方式排序、未完成與逾期，角色最少披露；畫面與原單對得上。 | 待核對 / — |
| H11 | P2 | 打印寄件及執貨資料 | 分開私有寄件單與無私隱執貨單，列印樣式、頁碼及選取範圍；權限/審計。 | 待核對 / — |
| H12 | P1 | 更正收件地址後顯示操作紀錄 | 沿用既有更正原因/時間/actor，避免保存不必要舊地址；不改付款、貨品及 CRM。 | 待核對 / — |
| H13 | P1 | 買家公開查單頁改善 | token 限流/撤銷、最少披露、付款與交收正確、手機可讀；測無 token、過期、跨店、預訂。 | 待核對 / — |

### I. 訊息範本及回覆（12 項）

定位：`ui.js、server/test_order_templates.py、core.js`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| I01 | P1 | 成功開單後直接提供複製回覆 | 只於 server receipt 確認後顯示覆核入口，選正確情境，不重開單。 | 待核對 / — |
| I02 | P1 | 預設選擇適合當前狀態嘅範本 | 由已保存訂單狀態、付款/交收事件選擇；無合法模板明確提示，不推已收款語句。 | 待核對 / — |
| I03 | P1 | 明確顯示複製成功或失敗 | 等待 clipboard promise 回傳、aria-live，不預先顯示成功；真機 Safari/Android 測試。 | 待核對 / — |
| I04 | P1 | 複製失敗提供手動選取備案 | 保留可選取純文字、提示長按/全選，不清空客戶已編輯內容。 | 待核對 / — |
| I05 | P2 | 留貨到期提醒 | 期限、時間區域及未付款狀態取自 server，已到期改合適文案，僅供覆核複製。 | 待核對 / — |
| I06 | P2 | 未付款及尾數提醒 | 按真應收餘額、折扣、訂金、退款，已收清不提供催款模板；不自動發送。 | 待核對 / — |
| I07 | P1 | 已收款確認訊息 | 只由店主實際登記已收款事件生成，預訂未到齊不誤稱可交付；可覆核修改。 | 待核對 / — |
| I08 | P1 | 寄件及面交通知 | 運單、方法、時間及已確認交收資料正確，缺值清楚；避免預設完整地址。 | 待核對 / — |
| I09 | P2 | 店舖自訂語氣及簽名 | 沿用純文字模板 DB、變數 allowlist、長度、預覽/重設、角色限制；不允許 HTML 或執行碼。 | 待核對 / — |
| I10 | P2 | 繁體中文及英文範本 | 以同一真實狀態和欄位產生兩語，HKT/HKD 一致；店主可選，未翻譯有安全 fallback。 | 待核對 / — |
| I11 | P0 | 訊息預設不包含完整地址及內部備註 | 逐模板驗證私隱欄位 allowlist，避免電話、付款證明及內部成本；測自訂變數拒絕。 | 待核對 / — |
| I12 | P0 | 防止未付款訂單生成已付款通知 | 狀態 guard 前後一致，重整、取消、部分付款及 stale revision 均不能生成錯誤預設文案。 | 待核對 / — |

### J. 訂閱、付款及優惠碼（23 項）

定位：`server/trials.py、server/app.py、web/admin.html、ui.js、billing/coupon/redemption DB`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| J01 | P0 | 新試用由 60 日調整為 14 日 | 新增版本化 14 日 policy，核准啟用條件後才啟用；server 測新舊帳戶及時間邊界。 | PARTIALLY IMPLEMENTED — 新公開註冊 14 日；舊 60 日不變；啟用條件待批。測試：test_new_public_trial_policy...；commit fb64011 |
| J02 | P0 | 保留已發出嘅舊試用期限 | migration 對帳舊 60 日、付費、邀請及人工授權；不覆寫 until；備份前後逐店核對。 | VERIFIED — migration/init 不覆寫舊 until（legacy 60 日測試）；commit fb64011；CI 49540485679／49540485651 success |
| J03 | P0 | 試用政策由伺服器統一管理 | DB policy/version/source，API 回應權威期限與限制；不信任 client 或 RAM counter。 | PARTIALLY IMPLEMENTED — DB commercial_policy_versions/state、admin activate API、audit；plan limits 待批。測試：test_admin_policy_activation...；commit fb64011 |
| J04 | P0 | 首頁及註冊頁動態讀取試用政策 | 消除 hardcoded 60 日，首頁、註冊、admin、email、PWA cache、文件同一 policy；API 失敗不亂報。 | PARTIALLY IMPLEMENTED — landing/註冊讀取 server trial_days；admin/email/docs 最終一致性待完成。測試：test_new_public_trial_policy...；commit fb64011 |
| J05 | P0 | 啟用時間及最遲啟用期限 | pending/active/expired 狀態，最遲啟用待批；重複驗證、啟用、重啟不重計期限。 | PARTIALLY IMPLEMENTED — 沿用電郵驗證作 trial 起點；activation deadline 待批。測試：test_new_public_trial_policy...；commit fb64011 |
| J06 | P0 | HK$68 標準月費方案 | HKD 6800 分、版本化方案及價格快照，月定義/plan limits 待批准；不自動啟用正式收費。 | PARTIALLY IMPLEMENTED — HKD 6800 分版本化 policy，pricing_approved=false；方案限制/月定義待批。測試：test_coupon_creation...；commit fb64011 |
| J07 | P0 | 創始商戶限期價格 | 用通用 Coupon 實現固定價/減額、週期及限額；HK$48 首三月僅提案，未批不發碼。 | PARTIALLY IMPLEMENTED — 通用 Coupon 支援 percent/amount/fixed_price、有效期、名額、每店上限、plan、cycle；HK$48 政策未批。測試：test_coupon_creation...；commit fb64011 |
| J08 | P0 | 顯示優惠結束後正常價格 | server quote 顯示原價、折扣、應付、合資格週期及下次正常價；價格變更不改舊單。 | PARTIALLY IMPLEMENTED — coupon quote 回傳原價/折扣/應付/正常價/有效期；billing 未接。測試：test_coupon_creation...；commit fb64011 |
| J09 | P1 | 訂閱到期提醒 | DB outbox/通知去重、HKT 到期、續期入口；付費後取消舊提醒，測 worker crash。 | 待核對 / — |
| J10 | P0 | FPS 人工付款流程 | 唯一 billing request、已批准收款資料、實際到帳獨立核實；付款截圖不等於付款，未批准僅合成測試。 | IMPLEMENTED — TESTS PENDING — FPS/BANK manual billing request、quote TTL、proof 上載、管理員審核、原子批准；收款資料由 policy payment_instructions 提供（預設空，不虛構戶口）；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J11 | P2 | AlipayHK 付款選項 | 待 Kyle 提供核准收款方式後同一 billing state machine；不接未授權 API、不展示虛構帳號。 | BLOCKED — 未實作 AlipayHK；伺服器 method allowlist 只有 FPS/BANK，其他方式拒絕；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J12 | P0 | 私人付款證明上載 | 私有持久化 DB/核准附件機制、MIME/解碼/大小/hash、租戶及 admin 權限、保留政策；無公開 URL。 | IMPLEMENTED — TESTS PENDING — 私人付款證明上載：JPG/PNG/WebP data URL、magic bytes、最多 8MB、sha256、私有 DATA/billing_proofs/<shop>/<request>.bin；無公開 URL；admin-only ；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J13 | P0 | 付款審核狀態及拒絕原因 | pending/submitted/approved/rejected/exception 明確轉移、原因與通知；多管理員競爭及過期報價測試。 | IMPLEMENTED — TESTS PENDING — 狀態機 quoted/awaiting_payment/submitted/reviewing/approved/rejected/expired/manual_exception/cancelled；拒絕原因必填；過期自動 release；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J14 | P0 | 管理員確認付款後開通 | 具名 MFA、實收金額/參考/期限覆核；付款、coupon consume、grant、receipt 同一 transaction。 | IMPLEMENTED — TESTS PENDING — 管理員批准在單一 BEGIN IMMEDIATE 交易內：核對參考/金額、consume coupon、UPDATE shops.until、寫 billing_receipts、entitlement_grants、billing_eve；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J15 | P0 | 防止同一付款重複續期 | 唯一 verified reference/source ID、operation receipt，雙擊/重試/兩管理員/備份恢復不可多延。 | VERIFIED — UNIQUE(operation/request) + billing_receipts UNIQUE(method,verified_reference) + status check；重試/並行/重啟不重複延長；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J16 | P0 | 訂閱付款歷史 | immutable billing/payment/grant event、原價折扣實收日期及期限；與商戶買家 cashbook 完全隔離。 | IMPLEMENTED — TESTS PENDING — billing_receipts immutable + billing_events append-only；商戶買家 cashbook 獨立不受影響；admin / billing history 可查；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J17 | P1 | 付款收據 | 僅 approved payment 生成唯一收據、HKD/日期/參考/服務期限；可重取、不可重發 grant，非付款授權不算實收。 | IMPLEMENTED — TESTS PENDING — 每個 approved 付款唯一 receipt_no（TMRYYYYMMDD-XXXXXXXX），可重取；重批不重發 grant；merchant UI 查看收據；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J18 | P0 | 到期後唯讀及匯出 | API server gate 阻新寫入，既有記錄及授權匯出保留；owner/editor/viewer 及直接 API、到期邊界測試。 | PARTIALLY IMPLEMENTED — 到期商戶 PUT /api/shop 402 唯讀；仍可建立付款要求及上載證明；批准後恢復寫入；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J19 | P0 | 續費後恢復正常營運 | 按已批准授權合併規則原子恢復，不縮短原期限；refresh、跨裝置及歷史一致。 | IMPLEMENTED — TESTS PENDING — 批准付款更新 until=max(old,now)+period_days、plan=starter、status=active；授權保留剩餘日（trial 或已付）；refresh/重啟後有效；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J20 | P1 | 優惠碼管理及兌換紀錄 | 拆通用 Coupon 價格優惠及 Service Redemption 服務權益兩個獨立頁/API/DB；來源另存；參照 CP/RD。 | PARTIALLY IMPLEMENTED — Coupon 與 Redemption 獨立 DB/API/admin/merchant UI；來源追蹤保留；billing 歷史頁未完成。測試：test_redemption...；commit fb64011 |
| J21 | P0 | 試用及優惠濫用防護 | mailbox fingerprint、驗證、DB quota、限流、digest、重放/最後名額競爭；保留正當客服例外審計。 | PARTIALLY IMPLEMENTED — rate limit、operation_id 唯一、最後名額 race、mailbox fingerprint 沿用。測試：test_two_shops_race...；commit fb64011 |
| J22 | P1 | 不同優惠不可重複疊加 | 每 billing request 單 Coupon，server enforce，過期/取消 release；服務碼非折扣，跨權益規則 fail closed。 | IMPLEMENTED — TESTS PENDING — billing request 單一 coupon reservation（operation_id=request_id），coupon claim 與付款要求一對一；不可疊加；服務碼跨方案 fail closed；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| J23 | P1 | 清楚顯示商品及儲存容量限制 | server entitlement limits、已用量、未知與不限有明確文案；超額阻止合法範圍外新增但可匯出。 | 待核對 / — |

### K. 平台管理後台（20 項）

定位：`web/admin.html、server/admin_identity.py、server/app.py、DB billing/audit`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| K01 | P1 | 全部商戶、試用中、已付費及已到期分類 | 按 verified、trial、paid、gifted、admin grant、expired 區分；付款證據決定付費，不以有效權益推斷。 | 待核對 / — |
| K02 | P1 | 真實 MRR 及實際收入 | 按核准付款/訂閱期間定義，退款另列，試用/贈送排除；顯示不適用與未知，不假裝全是 recurring。 | 待核對 / — |
| K03 | P1 | 即將到期商戶 | 以 server HKT/UTC deadline、7 日等可配置範圍，排序及可點詳情；續費後即時更新。 | 待核對 / — |
| K04 | P0 | 付款證明審核佇列 | 私有 proof、付款 request、實收核對、拒絕/exception/approved，雙審競爭防重及具名審計。 | IMPLEMENTED — TESTS PENDING — admin /api/admin/billing/requests、review/approve/reject、私人 proof 下載；admin.html 新增「付款審核」分頁佇列/歷史/表單；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| K05 | P0 | 續期及退款紀錄 | append-only payment/grant/adjustment、原付款關聯、actor/理由；退款政策待批，不直接刪歷史。 | PARTIALLY IMPLEMENTED — 付款批准/拒絕/收據/授權紀錄 append-only 可查；admin UI 最近付款歷史；未實作退款/調整（政策待批）；測試見 server/test_billing.py；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| K06 | P1 | 商戶試點進度 | 持久化自願參加、設定、首單、重複使用、回訪及實付，獨立於帳戶狀態，允許有權修改並審計。 | 待核對 / — |
| K07 | P1 | 首次使用日期 | 從首個核實正式業務事件計算，不以 demo/練習/登入代替；歷史缺資料標未知。 | 待核對 / — |
| K08 | P2 | 商戶最近活躍時間 | 記錄最少必要 DB 事件及定義，按保留政策清理；不收訊息、商品內容，區分登入與操作。 | 待核對 / — |
| K09 | P2 | 首次開單完成率 | 分母為符合條件真試點帳戶、分子已保存正式首單，明列期間及缺失；demo 排除。 | 待核對 / — |
| K10 | P1 | 商戶來源及合作碼 | 保留原來源追蹤與舊記錄，合作優惠改通用 Coupon；來源不自動授權/減價。 | 待核對 / — |
| K11 | P2 | 合作碼使用及付費轉化 | 分開 attribution、coupon reserve/consume、redemption、verified payment；聚合報表不曝露店主資料予伙伴。 | 待核對 / — |
| K12 | P1 | 管理員建立優惠活動 | 獨立 coupon admin，價格、有效期、總/每店額度、適用 plan、cycle、版本、預覽及具名審計。 | IMPLEMENTED — TESTS PENDING — admin coupon 建立/列表/暫停/封存/名額及 audit；server/test_commercial_codes.py 通過、CI success；admin UI 新流程未做瀏覽器專項驗收。commit fb64011 |
| K13 | P1 | 個別商戶授權優惠 | 可用指定店 Coupon 或 Service Redemption/非付款 manual grant，清楚來源與理由、不得重複授權。 | 待核對 / — |
| K14 | P2 | 每店 Feature Flag | server 持久化 allowlist、依賴及權限、審計、停用兼容已存在記錄；未驗收功能不開。 | 待核對 / — |
| K15 | P2 | 客戶支援紀錄 | DB case ID、商戶、同意、狀態、非敏感摘要及處理人；不存密碼/真私訊、設定保留期。 | 待核對 / — |
| K16 | P0 | 伺服器健康及資料庫狀態 | readiness/heartbeat、磁碟、SQLite busy、延遲、錯誤及告警；無 PII/secret，模擬故障。 | 待核對 / — |
| K17 | P0 | 最近成功備份時間 | 顯示 DB job 真成功時間、hash/驗證、異地狀態及 age 告警；不能以檔案存在當還原成功。 | 待核對 / — |
| K18 | P0 | 管理員操作審計 | 具名 actor、action、target、時間、reason、前後安全摘要及 operation ID；不可由一般管理頁刪改。 | 待核對 / — |
| K19 | P0 | 管理員權限及 MFA | 驗收首次配置、恢復、撤銷、敏感操作重驗、具名登入與限流；不可降級成共享 token。 | 待核對 / — |
| K20 | P2 | 商戶搜尋、分頁及排序 | server 分頁、查詢及穩定排序，明確總數/截斷、角色與最少欄位；測超過現有 1000 筆限制。 | 待核對 / — |

### L. 銷售渠道及報表（16 項）

定位：`ui.js、core.js、server/managed_validation.py、CSV`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| L01 | P0 | 自訂銷售渠道 | 驗收既有 gated channels，IG/WhatsApp/市集初始建議、改名停用保快照、舊單未指定不猜測。 | 待核對 / — |
| L02 | P0 | 最近使用渠道快速選擇 | 按店/使用者 DB 已保存訂單或偏好，停用不新選；不和付款方式混淆。 | 待核對 / — |
| L03 | P0 | 各渠道訂單及營業額 | 按成交快照、期間及有效單定義聚合；區分營業額與實收，CSV/原單核對。 | 待核對 / — |
| L04 | P0 | 各渠道實收及退款 | 以 payment event 日期、渠道快照及淨收計算，跨月與部分退款測試。 | 待核對 / — |
| L05 | P0 | 各渠道毛利 | 按實際成本與已分攤折扣/退款，未知成本不報假毛利；對帳及分攤不足提示。 | 待核對 / — |
| L06 | P0 | 暢銷及滯銷商品 | 明確期間、銷售件數/收入及取消退款規則；零銷量不等於有庫存，提供原 SKU 明細。 | 待核對 / — |
| L07 | P0 | 商品規格銷量排名 | 按穩定 SKU/規格快照、退貨與取消定義，並列同名；報表、CSV 一致。 | 待核對 / — |
| L08 | P0 | 回購客戶統計 | 沿用穩定 customer ID，分母與回購定義、期間、未知歷史；只聚合有權店舖資料。 | 待核對 / — |
| L09 | P0 | 自訂日期範圍 | 驗收已有首尾日包含及 HKT，跨月/跨年、無效範圍、空結果；渠道及匯出一致。 | 待核對 / — |
| L10 | P0 | 本月與上月比較 | 定義完整月或同期比較，HKT、零分母顯示不適用，實收/營業額各自比較。 | 待核對 / — |
| L11 | P0 | 年度營運總結 | 由同一報表引擎聚合月份與全年、退款及支出，未知毛利明確，無虛構預測。 | 待核對 / — |
| L12 | P0 | PDF 營運報告 | 篩選期間與畫面一致，生成時間/口徑、HKD、分頁，敏感資料按權限控制。 | 待核對 / — |
| L13 | P0 | 真實零成本及未知成本區分 | 新 schema 明確 cost_known 或 null，舊零值不猜測；migration 不改歷史快照，報表測試。 | 待核對 / — |
| L14 | P0 | 折扣及退款分攤驗收 | 整數分、最大餘數、逐件上限、部分退款與未知分攤；畫面/CSV/帳簿對帳。 | 待核對 / — |
| L15 | P0 | 支出分類及固定營運成本 | DB shop category、日期、金額、原因與可選 recurring template；不自動生成未確認支出，歷史保留。 | 待核對 / — |
| L16 | P0 | 庫存成本價值統計 | 以實物數量及核實成本定義估值、未知成本列缺口；與已預留區分，不當成現金。 | 待核對 / — |

### M. 電郵、通知及客戶支援（15 項）

定位：`server mail、outbox、ui.js、web/landing.html、docs`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| M01 | P1 | 品牌化電郵驗證範本 | 香港繁中、清楚期限、真 HTTPS link、純文字 fallback；測 SMTP 送達及無敏感 token log。 | 待核對 / — |
| M02 | P0 | 密碼重設電郵 | 一次性 token digest/TTL、撤銷舊 session、managed 資料保留、legacy 清楚限制；真 SMTP 與 replay 測試。 | 待核對 / — |
| M03 | P1 | 歡迎及新手引導電郵 | 必要服務通知與 marketing 分離，DB outbox 去重、失敗 retry；提供真實文件及教學 link。 | 待核對 / — |
| M04 | P1 | 試用即將到期通知 | 按 DB 期限及批准提前日，去重、續期取消舊工作、顯示試用/價格政策版本。 | 待核對 / — |
| M05 | P0 | 訂閱付款審核結果 | 只由已提交 review event 發送，拒絕原因最少披露，無 proof 或完整帳號；retry 不重發權益。 | 待核對 / — |
| M06 | P1 | 訂閱續期及到期通知 | 由實際 grant/expiry 計算、HKT 日期，非付款授權用正確文案，outbox 持久化去重。 | 待核對 / — |
| M07 | P2 | 站內通知中心 | DB notification、read_at、owner/actor scope、深連結及保留策略；重啟/多裝置一致。 | 待核對 / — |
| M08 | P2 | 商戶自訂通知偏好 | 每類別設定入 DB、必要安全通知不可誤關、預設最少；測跨裝置及撤回。 | 待核對 / — |
| M09 | P2 | 產品更新通知及取消訂閱 | 只有 opt-in，退訂可安全完成且不影響帳戶郵件；DB consent 版本及 outbox 去重，未批准不發 campaign。 | 待核對 / — |
| M10 | P1 | Help Centre | 以已驗收功能建立搜尋/分類及香港用語，版本化 docs；無假連結，手機可用。 | 待核對 / — |
| M11 | P1 | 常見問題及教學短片 | 用合成店錄核心流程，字幕、替代文字與版本，未驗功能標概念；不含真商戶資料。 | 待核對 / — |
| M12 | P1 | 一鍵複製支援編號 | 驗收既有 support ID，clipboard fallback；僅不敏感識別碼，不複製 session、密碼。 | 待核對 / — |
| M13 | P2 | Bug Report 表格 | 自願描述、分類、附件限制及 consent，DB case/狀態；禁止預設上載真客戶資料或 token。 | 待核對 / — |
| M14 | P2 | 回報時附加非敏感版本資訊 | 讓用戶預覽 build/browser/錯誤碼等 allowlist；redact URL、cookies、payload 及客戶內容。 | 待核對 / — |
| M15 | P1 | 系統故障及維護公告 | DB incident/notice、開始/結束及受影響功能，管理員審計、過期隱藏；未知交易指示先核對。 | 待核對 / — |

### N. 安全、部署及 Scalability（29 項）

定位：`server、compose.yaml、Dockerfile、Nginx、CI、docs/VPS.md`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| N01 | P0 | 正式與開發環境完全分離 | 獨立 DB/volume、keys、SMTP、domain、demo；開發 launcher 不用真資料或 production secrets，測 config fail closed。 | 待核對 / — |
| N02 | P0 | .env 設定啟動前驗證 | 白名單、型別、必需 secret、origin、path/port；缺 MFA/backup key 明確拒啟動，log 不顯示值。 | 待核對 / — |
| N03 | P0 | 正式 HTTPS 及 Nginx 驗收 | 外部 HTTPS、私有 HTTP upstream、exact origin/CSRF、Secure cookies、proxy header 信任；staging 實測，不自動部署。 | 待核對 / — |
| N04 | P0 | SMTP 真實電郵送達驗收 | 核准寄件帳號、TLS 憑證、SPF/DKIM/DMARC 實況、驗證與重設到測試信箱；不聯絡第三方商戶。 | 待核對 / — |
| N05 | P0 | 自動加密備份 | 核對現有 job、加密及 key 分離、DB/附件一致、hash、保留/清理；模擬失敗，備份不等於還原。 | 待核對 / — |
| N06 | P0 | 異地備份 | 加密傳至獲准獨立位置、最小權限與保留期、下載驗證及告警；不擅傳真資料。 | 待核對 / — |
| N07 | P0 | 實際災難還原演練 | 隔離還原 DB、圖片、付款、coupon/redemption、grants、receipts/jobs；對帳並實測 RPO/RTO，原庫不覆蓋。 | 待核對 / — |
| N08 | P0 | 版本升級及資料庫回退 | pin image/schema、preflight/backup、相容性檢查、staging 回退；不可用舊備份直接抹掉新交易，需對帳/forward fix。 | 待核對 / — |
| N09 | P0 | 資料庫遷移相容性 | versioned migration、重跑、FK/check、舊 JSON/legacy/60 日授權，並行及失敗 rollback；合成舊 DB 測試。 | 待核對 / — |
| N10 | P0 | 磁碟容量監控 | 監控 DB/WAL/附件/備份及空間門檻，接近滿容量告警、拒危險寫入；測 disk-full recovery。 | 待核對 / — |
| N11 | P1 | CPU、RAM 及 API 延遲監控 | 記 p50/p95、資源、吞吐與錯誤率，分路由而無 PII；設定測得基線與告警門檻。 | 待核對 / — |
| N12 | P1 | SQLite Writer Lock 等待監控 | 量度 busy、transaction latency、WAL/checkpoint；短交易及索引以實測決定，測併發與恢復。 | 待核對 / — |
| N13 | P0 | 錯誤率及服務不可用告警 | health/readiness、5xx、worker heartbeat、SMTP/backup age，實際測試告警送達；不漏報服務不可用。 | 待核對 / — |
| N14 | P0 | 敏感資訊 Log Redaction | allowlist request ID、錯誤碼；清除密碼/token/碼/proof/地址/電話/secret，測各路由及異常 trace。 | 待核對 / — |
| N15 | P0 | Rate Limiting 及登入防濫用驗收 | 持久化/多 worker 一致限流，login/signup/reset/code/demo/track；測正常重試、攻擊、重啟及安全提示。 | 待核對 / — |
| N16 | P0 | 圖片上載安全及容量限制 | MIME 與解碼、尺寸/bytes/zip bomb/路徑、配額及權限、hash；缺檔/孤兒與備份還原測試。 | 待核對 / — |
| N17 | P0 | 跨店資料隔離全路徑測試 | 兩店三角色、直接 API、圖片、CSV、proof、coupon、redemption、demo、support、public token；讀寫皆拒。 | 待核對 / — |
| N18 | P0 | 員工角色及權限測試 | owner/editor/viewer server enforcement，角色撤銷及會話、帳戶/付款/匯出；唯讀不能靠隱藏按鈕保護。 | 待核對 / — |
| N19 | P0 | 真實並行交易壓力測試 | 兩設備最後一件、重試、取消/expiry、退款及最後碼額度；測 3/30/100 店合成負載與資料對帳，無容量承諾。 | 待核對 / — |
| N20 | P1 | 大量商品及訂單載入測試 | 5,000 SKU、10,000 單合成數據，搜尋/分頁/圖片/報表及 p95、RAM；方案額度仍依批准限制。 | 待核對 / — |
| N21 | P1 | PWA 更新及 Cache 版本相容性 | service worker cache version、API/schema 相容、登入/登出清理敏感 cache、舊價格不殘留；離線未知交易安全提示。 | 待核對 / — |
| N22 | P0 | 依賴漏洞掃描 | exact-commit dependency audit、靜態安全及鎖版本；記錄漏洞/例外/跳過，不關掃描求通過。 | 待核對 / — |
| N23 | P1 | Safari/WebKit 自動回歸 | 新增 WebKit 核心流程、clipboard、表單及 responsive；真 iPhone/iPad 與 Android 實機另驗。 | 待核對 / — |
| N24 | P0 | CSV Formula Injection 防護審查 | 所有 CSV 匯出危險前綴及控制字元安全處理，保留原資料不覆寫；Excel/Sheets 合成惡意欄位測試。 | 待核對 / — |
| N25 | P0 | 資料匯出及帳戶恢復測試 | 到期、owner/員工、legacy/managed、密碼重設，核對完整資料與圖片限制、私隱；不可清除原帳戶。 | 待核對 / — |
| N26 | P0 | Session 撤銷及密碼重設後驗收 | server 持久化 session/revocation，跨 worker/裝置立即拒舊 token，CSRF、MFA 恢復與 idle timeout。 | 待核對 / — |
| N27 | P0 | 帳戶刪除與備份保留政策 | 批准後版本化規則、確認、依法保留必要交易、附件與備份到期清理；只合成刪除測試，不動真資料。 | 待核對 / — |
| N28 | P2 | WebAuthn／Passkey | 與 C18 同一實作但獨立安全驗收：RP/origin、challenge TTL/一次性、credential/revocation DB、fallback/recovery、抗 replay。 | 待核對 / — |
| N29 | P1 | 可重複執行嘅部署及 Rollback Script | preflight、版本固定、backup、health、migration、dry-run、失敗停止及對帳；staging 演練，不自動 production。 | 待核對 / — |

### O. 推廣相關程式功能（13 項）

定位：`web/landing.html、server/partner_promos.py、DB attribution/analytics`。

| ID | 優先級 | 原始要求 | 具體工作及獨立驗收條件 | 狀態 / 證據 |
|---|---|---|---|---|
| O01 | P1 | 專屬合作連結 | 獲同意才配置 campaign ID/link，來源只追蹤不授權；URL 不帶服務碼、PII 或 secret。 | 待核對 / — |
| O02 | P1 | UTM 來源記錄 | allowlist source/medium/campaign、長度與同意，持久化 first touch 及保留期；不收整個 referer 的敏感值。 | 待核對 / — |
| O03 | P1 | 註冊時自動帶入合作碼 | 修訂：自動帶入來源 campaign，不強迫填碼；通用 Coupon 只在報價/付款明確套用，不默認扣價或授權。 | 待核對 / — |
| O04 | P1 | 免費試用登記轉化 | DB event 唯一、verified/activated 分離、排除 demo/重複；漏斗口徑及隱私明示。 | 待核對 / — |
| O05 | P2 | Demo 開始及完成數據 | 持久匿名 session event、去重、TTL、明確開始/完成定義；不記私人訂單內容。 | 待核對 / — |
| O06 | P2 | 來源至首單完成率 | 來源已驗證試點分母、真正式首單分子，期間與未知來源分開；不計練習。 | 待核對 / — |
| O07 | P2 | 來源至付費轉化 | 只核准實收 payment event，coupon 折扣、贈送、redemption、manual grant 分開，退款另列。 | 待核對 / — |
| O08 | P2 | 免費 Excel／CSV 資源下載頁 | 用與 import schema 一致嘅假資料模板，下載可用、清楚操作指引；無未經同意強制留電郵。 | 待核對 / — |
| O09 | P2 | 商戶成功案例頁 | 同 A17 共享 consent/內容流程，但獨立驗收案例頁、分享、撤回及無假數據。 | 待核對 / — |
| O10 | P2 | 推薦朋友及轉介優惠 | 來源獨立，優惠由 Coupon 配置，服務獎勵由 Redemption；防自薦濫用及超額，未批准不推出。 | 待核對 / — |
| O11 | P2 | 聯盟專屬優惠頁 | 獲聯盟批准品牌使用與條款後才發佈，server quote/有效期/正常價一致；無合作承諾前隱藏。 | 待核對 / — |
| O12 | P2 | 不含商戶私隱嘅合作成效統計 | 只授權聚合，設最少樣本或抑制小組，無姓名/營業額/客戶/付款證明；對帳來源與轉化。 | 待核對 / — |
| O13 | P1 | 商戶意見及產品需求收集 | 自願 feedback DB、分類、優先級、狀態及 consent；不收敏感資料，不直接承諾開發。 | 待核對 / — |

## 4. P3 暫緩索引 — 7 項（不執行）

| ID | 原始要求 | 範圍邊界 |
|---|---|---|
| E22 | 多倉庫及市集庫存分配 | 暫緩；不實作多倉 schema、調撥或分倉承諾。待真實需求及容量證據另立規格。 |
| G11 | 安全人工合併重複客戶 | 暫緩；不合併既有客戶或重寫交易身份，將來獨立審計及可追溯規格。 |
| H14 | 買家自行填寫寄件資料嘅受限連結 | 暫緩；不發公開寫入 token，將來先設一次性授權、TTL、私隱及防濫用。 |
| J24 | 季度及年度訂閱 | 暫緩；不建立多週期正式收費，先驗證月費。 |
| J25 | 自動收款及 Stripe | 暫緩；保留現有程式但旗標關閉，未批准不得呼叫真收款或 webhook 啟用。 |
| N30 | PostgreSQL 擴容遷移預案 | 暫緩實際遷移；保留 SQLite 單 VPS，量測瓶頸後另提兼容、切換及回退方案。 |
| O14 | 推廣活動成效 Dashboard | 暫緩完整 campaign manager；P2 聚合報表已足夠，之後按真實轉化需求再決定。 |

## 5. v2.0 補充技術規格 — 119 個原有 ID

此表保留 v2.0 原 ID 及細節；與第 3 章係交叉要求，避免重複實作。按模組關聯 A–O 核對，另以本表每 ID 證據記錄。BIL-09 原為 P2 研究候選，依今輪只至 P2 及 J25 暫緩政策，將自動收款／續費功能列為暫緩，不實作。OPS-05 保留但不實作。

| 技術 ID | 優先 | 原要求 | 具體工作／驗收 | 關聯原分類 | 狀態 |
|---|---|---|---|---|---|
| DB-01 | P0 | 資料持久化盤點 | 找出 RAM、localStorage、sessionStorage、程序 cache、臨時檔中的權威資料；遷入 DB；重啟及多 worker 之後已提交紀錄一致。 | B,C,J,N | 待核對 / — |
| DB-02 | P0 | Schema 及 migration | 版本化、dry run、備份、重跑、舊 60 日授權及 legacy 資料核對；失敗不改原有資料。 | B,C,J,N | 待核對 / — |
| DB-03 | P0 | 交易鎖與 operation ID | 庫存、付款、核銷、grant 持久化原子提交；兩裝置最後一件及重複 response-loss 測試。 | B,C,J,N | 待核對 / — |
| DB-04 | P0 | 隔離 Demo DB | 每訪客獨立持久化 seed/session；重啟保留；reset 不影響別人；到期清理、無正式資料及外部副作用。 | B,C,J,N | VERIFIED — 獨立 Demo DB、每訪客持久 session、重啟保留未到期狀態、reset 只影響自己、TTL 清理、無正式資料/外部副作用；run expiry worker 亦清 expired demo；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| DB-05 | P0 | 背景任務與 outbox | 留貨到期、試用到期、通知、coupon reserve expiry、Demo 清理均保存狀態及 retry；worker crash 後續做。 | B,C,J,N | 待核對 / — |
| DB-06 | P1 | 查詢與索引 | 以實際 EXPLAIN/負載核對到期、shop、code、reference、時間查詢；避免 N+1、長 writer lock。 | B,C,J,N | 待核對 / — |
| DB-07 | P0 | 圖片及證明一致備份 | 私有 durable 存儲、DB metadata、hash、缺檔告警、restore 對帳；是否圖片 bytes 入 DB 待定。 | B,C,J,N | PARTIALLY IMPLEMENTED — 圖片及 billing proof 私有持久化；backup 加入 billing-proofs、驗證路徑/大小/image magic；restore 驗證 proof sha256/size 並還原目錄；帳戶刪除清除 proof；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| TR-01 | P0 | 試用政策單一來源 | 60→14 只影響新 policy；API、Landing、註冊、管理員、電郵及文件一致；舊試用不縮短。 | C,J | 待核對 / — |
| TR-02 | P0 | 啟用狀態 | 明確 pending/active/expired；啟用起點待批；驗證一次性、重試不重設期限、UTC/HKT 邊界。 | C,J | 待核對 / — |
| TR-03 | P0 | 到期及唯讀 | 前後端同時阻止新交易；保留舊單查閱、匯出及支援；驗收 owner/editor/viewer、直接 API、復權。 | C,J | 待核對 / — |
| TR-04 | P1 | 到期提醒 | 剩餘日數、到期日期、D12 提醒、續期入口；不重複通知；可查到期未付名單。 | C,J | 待核對 / — |
| TR-05 | P1 | 試用資格 | 沿用 mailbox fingerprint；先驗證電郵；處理同名、別名、重複註冊及客服人工例外；保留已批准授權。 | C,J | 待核對 / — |
| BIL-01 | P0 | 方案與價格模型 | 版本化 HKD 整數分；建議單方案 HK$68；歷史價格快照；期限／plan limits 待批准。 | J,K | PARTIALLY IMPLEMENTED — policy 加 billing_period_days=30、billing_quote_ttl_seconds=900、plan_prices starter=6800；quote snapshot 存入 billing_request；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-02 | P0 | 訂閱頁 | 顯示試用、付費、贈送、到期、計劃限制及付款/兌換分開入口；價格只由 server quote。 | J,K | PARTIALLY IMPLEMENTED — merchant settings 訂閱及續期加入申請月費付款、我的付款記錄/上載證明/查看收據；顯示測試價標示；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-03 | P0 | 付款要求 | request ID、amount、reference、報價截止、coupon reservation；待付款可取消；核准前唔改 entitlement。 | J,K | IMPLEMENTED — TESTS PENDING — billing request ID(uuid)、amount snapshot、method、quote deadline、coupon reservation；可取消；批准前不改 entitlement；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-04 | P0 | 人工核款 | FPS/銀行實際到帳核對；證明上傳限制；審批 queue、拒絕原因、異常款項處理；不以截圖直接激活。 | J,K | IMPLEMENTED — TESTS PENDING — 人工 FPS/BANK、證明上載限制、審批 queue、拒絕原因、金額不符/過期轉 manual_exception；截圖不激活；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-05 | P0 | 付款與授權原子性 | 付款核准、收據、coupon consume、grant 同 transaction；唯一 reference/operation；連按與兩管理員不可重複續期。 | J,K | VERIFIED — 付款批准、receipt、coupon consume、entitlement grant 同一 transaction；unique reference/operation；並行兩管理員只一次；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-06 | P0 | 手動授權區分 | 舊 grant 保留為非付款來源；具名 MFA、理由、舊新到期時間；管理員雙擊不得延兩次。 | J,K | PARTIALLY IMPLEMENTED — 原有 admin manual grant 保留；新 billing 來源分開為 payment；manual grant 尚未加入 reason/舊新 until 審計；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-07 | P1 | 歷史及收據 | 按單列金額、折扣、付款日、審批及期限；下載收據；未核准唔顯示已付款。 | J,K | IMPLEMENTED — TESTS PENDING — 付款歷史 API/清單及收據詳情；金額/折扣/日期/審批/期限；未批不顯示已付款；收據可重取不重發 grant；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-08 | P1 | 付款異常工作台 | 過期報價、少付／多付、重複參考、退款／撤銷另行標記；禁止靜默刪除付款紀錄。 | J,K | PARTIALLY IMPLEMENTED — 過期/金額不符 -> manual_exception；重複參考拒絕；拒絕原因；未做退款/撤銷專用工作台；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| BIL-09 | P3（暫緩；原 P2 研究） | 自動續費候選 | 待有付費需求與授權先研究 Stripe；保持關閉；唔觸發實收費。 本輪不研究實作自動收款、不啟用 Stripe；與 J25 一致。 | J,K | 暫緩 |
| CP-01 | P0 | Universal Coupon DB | campaign、版本、折扣型態、適用 plan、有效日、總/每店使用上限、週期；不綁聯盟。 | J,K,O | IMPLEMENTED — TESTS PENDING — coupon_campaigns 完整 schema/constraints；commit fb64011 |
| CP-02 | P0 | 優惠碼 quote | 原價、減免、應付、續期正常價； server 驗資格、整數分、不可疊加，預覽無副作用。 | J,K,O | IMPLEMENTED — TESTS PENDING — quote_coupon 整數分/bps server 計算、preview 無寫入；commit fb64011 |
| CP-03 | P0 | 名額原子預留 | billing request 綁 reservation；expired/rejected release；approve consume；最後名額並行測試。 | J,K,O | IMPLEMENTED — TESTS PENDING — billing request 綁定 coupon reservation；expired/cancelled/rejected release；approve consume；最後名額 race 及操作冪等；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| CP-04 | P0 | Coupon 管理頁 | 建立、預覽、啟停、封存、搜尋、名額、歷史；已使用版本不可改；具名 MFA audit。 | J,K,O | IMPLEMENTED — TESTS PENDING — admin coupons API + admin.html 優惠碼頁、audit；搜尋/版本修改未做；commit fb64011 |
| CP-05 | P1 | Coupon 分析 | 分開 issued/claimed/paid、原價及實收、來源；匿名 aggregate，不顯示個別商戶交易給聯盟。 | J,K,O | PARTIALLY IMPLEMENTED — 已用量/預留統計；issued/claimed/paid 分析未做；commit fb64011 |
| CP-06 | P0 | 安全與優惠限制 | 格式、大小寫、到期、限流、資格、零元邊界、禁止折扣負數；無完整可用碼日誌。 | J,K,O | IMPLEMENTED — TESTS PENDING — 格式/大小寫/有效期/名額/零元拒絕/rate limit；commit fb64011 |
| RD-01 | P0 | Service Redemption DB | 高熵碼 digest、服務類型、方案、日數/units、redeem deadline、指定店舖及上限；同 coupon 分表。 | J,K | IMPLEMENTED — TESTS PENDING — redemption_codes digest/hint/benefit/limits/allowed_shop/status；明碼只顯示一次；commit fb64011 |
| RD-02 | P0 | 兌換服務頁 | 輸入→預覽權益與期限→確認→記錄；不顯示應付折扣、不需要先建立付款要求。 | J,K | IMPLEMENTED — TESTS PENDING — merchant settings 兌換服務碼預覽/確認/核銷 UI+API；實機未驗；commit fb64011 |
| RD-03 | P0 | Atomic redemption grant | 核銷+權益一次提交；operation ID；重試、兩店爭最後名額、過期及已用；重啟／備份還原一致。 | J,K | VERIFIED — atomic redeem+grant、operation_id 唯一、重試/重啟/最後名額 race；commit fb64011；CI 49540485679／49540485651 success |
| RD-04 | P0 | 兌換管理頁 | 建立、一次性顯示明碼、複製、停用、封存、查歷史、限制；不把已核銷碼作現金收入。 | J,K | IMPLEMENTED — TESTS PENDING — admin redemptions API + admin.html 頁、一次性明碼、pause/revoke/archive、audit；commit fb64011 |
| RD-05 | P1 | 服務使用記錄 | 權益有效期與服務 units；例如一次匯入服務由管理員記履行；防超額及未履行誤報。 | J,K | PARTIALLY IMPLEMENTED — service_usage 表、admin usage API、超額拒絕；缺 admin UI；commit fb64011 |
| RD-06 | P0 | 授權疊加規則 | 同方案可延長；跨方案衝突 fail closed；退款、撤銷採補償 event；不可覆寫有效付費期限。 | J,K | IMPLEMENTED — TESTS PENDING — 同方案延長、跨方案 fail closed（policy flag）、grant/event immutable；commit fb64011 |
| RF-01 | P1 | 來源追蹤獨立化 | 保留原 partner campaign / conversions；source 與 coupon 可關聯但互不依賴；舊資料不得自動送折扣。 | K,O | 待核對 / — |
| RF-02 | P1 | 專屬 link | 同意後建立聯盟或活動 link，UTM/匿名 campaign ID；公開註冊不須合作碼；自願填來源。 | K,O | 待核對 / — |
| RF-03 | P2 | 渠道轉化報表 | Demo → 自願聯絡 → verified → first order → repeat → paid；不把兌換或管理 grant 視為付費。 | K,O | 待核對 / — |
| AUTH-01 | P0 | 註冊及電郵驗證 | 個人電郵可用；重寄失敗不廢舊 link；輸入驗證、清晰重試、真 SMTP；無邀請碼正常註冊。 | C,K,N | 待核對 / — |
| AUTH-02 | P0 | 帳戶恢復 | 忘記密碼、一次性過期 link、session 撤銷、managed 資料不靠密碼加密；legacy 另處理。 | C,K,N | 待核對 / — |
| AUTH-03 | P0 | 管理員具名 MFA | 首次配置、恢復碼、撤銷、登入限流、敏感操作重新驗證；失敗不降級安全。 | C,K,N | 待核對 / — |
| AUTH-04 | P0 | 兩店角色隔離 | 店主、編輯、唯讀、平台 admin；讀寫/圖片/匯出/付款/碼/草稿/查單逐 endpoint 驗。 | C,K,N | 待核對 / — |
| AUTH-05 | P1 | 個人 identity 及店舖 membership | 規劃獨立 identity 與店舖角色；現有資料兼容；避免同 email 或同店名自動合併。 | C,K,N | 待核對 / — |
| AUTH-06 | P2 | Passkey | 現有 TOTP 先驗；WebAuthn 設計與恢復待需要；不阻已安全嘅試點。 | C,K,N | 待核對 / — |
| ON-01 | P0 | 真機註冊路徑 | 手機、平板、電腦；驗證錯誤留住非敏感輸入、清楚重寄、密碼管理器支援。 | C,E | 待核對 / — |
| ON-02 | P1 | 新手任務清單 | 建立首款、核對庫存、第一單、留貨、付款、交收；進度 DB 保存；可略過/重播。 | C,E | 待核對 / — |
| ON-03 | P1 | 引導模式 | 聚焦實際按鈕、鍵盤操作、無遮擋；不使教學操作寫真交易；空狀態可直接開始。 | C,E | 待核對 / — |
| ON-04 | P1 | Founder 支援 | 店主自行控制資料；CSV 模板、60 分鐘設定目標、20–30 分鐘教學、支援入口、記錄問題。 | C,E | 待核對 / — |
| DM-01 | P0 | Demo 真介面 | 正式頁面及核心邏輯；假商品/規格/訂單；店主可實際操作；清楚假資料 banner。 | B | PARTIALLY IMPLEMENTED — 沿用正式商戶介面及核心；/demo 由 server 載入獨立持久化示範店資料；banner 清楚標示虛構資料；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| DM-02 | P0 | Demo 安全 | 阻郵件、真付款、發貨、公網追蹤、外部寫入；限流、quota、私有 session、TTL。 | B | VERIFIED — 阻郵件/真付款/發貨/公網追蹤/外部寫入；私有 session cookie；rate limit；quota 600KB/120 items/400 orders/500 ops；TTL 24h；MAX_SESSIONS 200；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| DM-03 | P1 | Demo 情景 | 最後一件、直接開單/留貨、可售更新、複製回覆；CRM／折扣只有驗證後展示。 | B | PARTIALLY IMPLEMENTED — 最後一件 DEMO-LAST-1、直接開單/留貨 UI、可售更新、複製回覆、假 CRM 分組；server seed 及 API 已就緒；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| DM-04 | P1 | Demo 分享及 CTA | 公開 Demo 未好用私人示範；短片與 landing link；聯盟入口需同意；匿名事件入 DB。 | B | PARTIALLY IMPLEMENTED — Landing /demo CTA 已存在；示範 banner 有申請試用 CTA；匿名 demo events 入 DB；未做短片及聯盟專屬 demo link；詳情見 docs/COMMERCIAL_DEVELOPMENT_TRACKER.md |
| ST-01 | P0 | 最後一件競爭 | 已有 regression； staging 兩個不同登入裝置競爭同 SKU，只容許一張有效分配。 | E,F | 待核對 / — |
| ST-02 | P0 | 庫存三數字 | 實物、已預留、可售分開；預訂未到貨不可當現貨；交付扣實物，取消釋放已預留。 | E,F | 待核對 / — |
| ST-03 | P0 | 商品詳情 | 圖、名稱、SKU/條碼、規格、成本（角色限制）、售價、庫存、上架、低庫存、歷史變動。 | E,F | 待核對 / — |
| ST-04 | P0 | 商品批量管理 | 搜尋/篩選後選取、上下架、批量價格、庫存調整預覽；選擇範圍清楚；舊成交價不變。 | E,F | 待核對 / — |
| ST-05 | P0 | 規格管理 | 新增/複製規格、可見第五款以後、同名不同 SKU、零庫存、下架/重新上架；不破壞歷史。 | E,F | 待核對 / — |
| ST-06 | P0 | CSV 匯入強化 | 已有 mapping/preview；BOM、編碼、錯誤行、重複 SKU、零 stock、覆蓋/加貨、過期 revision。 | E,F | 待核對 / — |
| ST-07 | P0 | 匯入重試／業務去重 | 同次 operation 冪等；不同批次相同檔案需明確提示或批次識別；不無聲重加庫存。 | E,F | 待核對 / — |
| ST-08 | P0 | Excel 直接匯入 | 先驗 CSV 支援成本；XLSX 解析限制、公式值、預覽、安全及錯誤匯出；按 P0 核心要求驗收。 | E,F | 待核對 / — |
| ST-09 | P0 | 圖片管理 | 壓縮、進度、取消、重試、替代圖、方向、圖片權限、容量；孤立檔案清理及 backup。 | E,F | 待核對 / — |
| ST-10 | P0 | 盤點與補貨 | 盤點差異、原因、批次調整、低庫存及缺貨列表；在途與現貨獨立；保留逐筆證據。 | E,F | 待核對 / — |
| OR-01 | P0 | 直接開單 vs 留貨 | 兩個清楚入口；直接單可待付款；留貨無須先畀錢，deadline；兩路分配庫存一致。 | F | 待核對 / — |
| OR-02 | P0 | 轉單及到期 | 留貨轉正式單保 ID，無重入；伺服器到期，取消/延期 race；唔重複釋放。 | F | 待核對 / — |
| OR-03 | P0 | 不確定提交恢復 | 凍結操作，查 receipt 再 retry；重整、斷網、雙擊、多裝置；不叫店主盲目再開單。 | F | 待核對 / — |
| OR-04 | P1 | 快速購物籃 | 數量可直接輸入、+/-、移除、清晰已預留/可售；超限合理錯誤；保留草稿必要欄位。 | F | 待核對 / — |
| OR-05 | P0 | 改單 | 核對已有普通未收款修訂；增加/減少/替換規格、運費、原因；未驗證折扣/預訂/已付款路線不開放。 | F | 待核對 / — |
| OR-06 | P0 | 取消、延期、作廢 | 草稿可刪；確認單採取消/void；日期可改範圍、庫存、付款及歷史影響預覽；不得靜默刪舊單。 | F | 待核對 / — |
| OR-07 | P0 | 訂單詳情 | 狀態、渠道、客人、付款、運費、貨品、交收、時間線及修改紀錄；直接跳相關頁。 | F | 待核對 / — |
| OR-08 | P1 | 訂單搜尋 | 客人暱稱、訂單號、SKU、渠道、付款/交收狀態、日期；保留 filter、空狀態及快速清除。 | F | 待核對 / — |
| OR-09 | P0 | 單筆折扣 | 沿用 gated pricing，固定/百分比/自訂單價、原因、整數分、server quote；歷史價不重寫。 | F | 待核對 / — |
| OR-10 | P2 | 預訂批次 | 沿用 gated preorder；部分到貨、分配、延期、減量取消、退款、報表/查單；與現貨留貨區分。 | F | 待核對 / — |
| CRM-01 | P0 | 客戶檔案 | 沿用既有 ID、搜尋、修改、封存、歷史；直接打開原單；不自動合併同名/舊單。 | G | 待核對 / — |
| CRM-02 | P0 | 快速選客/建立 | 搜尋暱稱、電話（具權限）、IG；防殘留地址；散客/新客切換正確。 | G | 待核對 / — |
| CRM-03 | P0 | 私隱與清理 | 資料最少化、去識別、未完成單保護、匯出/刪除政策；保留必要交易記錄。 | G | 待核對 / — |
| CRM-04 | P0 | 回購分析 | 穩定 customer ID、未確認身份不計；按期間及來源分析，不向合作方共享個人資料。 | G | 待核對 / — |
| PAY-01 | P0 | 商戶買家收款 | 與平台 SaaS billing 分離；人工核實 FPS/現金等，顯示已收及應收，禁止當銀行自動確認。 | F,L | 待核對 / — |
| PAY-02 | P0 | 退款與退貨 | 錢退款不等於商品入庫；已交付可分次確認可售退貨、上限；現金及庫存歷史對帳。 | F,L | 待核對 / — |
| PAY-03 | P0 | 訂金/尾數 | 既有 gated payment events；查核參考重複、部分收款、尾款、不可超收；部分退款及更正規則待驗。 | F,L | 待核對 / — |
| PAY-04 | P0 | 款項更正 | immutable adjustment/reversal，理由、權限、原款參考；不改已確認歷史交易。 | F,L | 待核對 / — |
| FUL-01 | P1 | 寄件及交收 | 順豐、郵寄、面交、自取；各自合理欄位、收件資料核對、運單號可複製。 | H | 待核對 / — |
| FUL-02 | P1 | 批量交付 | 已有最多 100 張；多單同 SKU、逐單預覽、不可混入未付款/未分配；一次提交結果。 | H | 待核對 / — |
| FUL-03 | P1 | 待執貨清單 | 以 SKU 聚合及原單連結、列印/CSV；不含多餘客人資料，清楚未交付數量。 | H | 待核對 / — |
| FUL-04 | P2 | 物流整合 | 先測人工運單；未批准不連接順豐／第三方物流、不自動落寄件單。 | H | 待核對 / — |
| MSG-01 | P1 | 一鍵複製回覆 | 既有 dm() 覆核 modal；成功後提供情境按鈕、已保存資料生成、剪貼板失敗可手選複製。 | F,I | 待核對 / — |
| MSG-02 | P0 | 訊息真實性 | 留貨未付款、截止日期、付款狀態、數量、金額、交收；不預先宣稱已到帳；避免全地址及內部備註。 | F,I | 待核對 / — |
| MSG-03 | P1 | 範本管理 | 已有 gated 自訂純文字；可預覽、重設、變數提示、狀態守衛；拒 HTML/惡意輸入。 | F,I | 待核對 / — |
| MSG-04 | P2 | 分享查單 | 現有公開查單 token、撤銷、最少披露；不洩露店戶或成本；不自動發 DM。 | F,I | 待核對 / — |
| TOD-01 | P1 | 今日要跟進 | 在現有工作台整合待付款、留貨快到期、已付款待寄件/交收三組；按數目/時間排序，直接開原單。 | D | 待核對 / — |
| TOD-02 | P1 | 跟進狀態 | 香港日期、到期時間、已完成自動移除、逾期提示、空狀態；刷新與跨裝置一致。 | D | 待核對 / — |
| TOD-03 | P2 | 補貨及異常 | 低庫存、待核款、同步異常作第二層；唔將所有數字塞首頁。 | D | 待核對 / — |
| FIN-01 | P0 | 收支及報表 | 核對自訂日期、跨月退款、訂金、實收與營業額分開；手動收支與商品收入區分。 | L | 待核對 / — |
| FIN-02 | P0 | 成本與毛利 | 未知成本不可當零；原成本快照、折扣/退款分攤；資料不足顯示未能計算。 | L | 待核對 / — |
| FIN-03 | P0 | 渠道分析 | IG、WhatsApp、市集、自訂；成交渠道快照；未指定不猜測；渠道與付款方式分開。 | L | 待核對 / — |
| FIN-04 | P0 | 匯出及列印 | 報表期間/篩選一致、HKD、CSV 公式注入防護、資料分類；大檔分頁或串流。 | L | 待核對 / — |
| ADM-01 | P0 | 管理後台 IA | 總覽、商戶、訂閱付款、優惠碼、服務兌換碼、來源、操作紀錄、安全、健康監控獨立。 | K | 待核對 / — |
| ADM-02 | P0 | 商戶狀態 | verified/pending/trial/paid/expired/赠送分開；名稱、ID、期限、方案、搜尋及分頁；不能把有效權益當營收。 | K | 待核對 / — |
| ADM-03 | P0 | 敏感操作審計 | 具名 actor、target、action、before/after 安全摘要、reason、operation_id；不記密碼或完整 proof。 | K | 待核對 / — |
| ADM-04 | P1 | 管理表格 | 空狀態、載入、錯誤重試、filter、sort、分頁、批量匯出最少資料；手機卡片布局。 | K | 待核對 / — |
| ADM-05 | P1 | 支援記錄 | 店舖 ID、同意、問題、狀態、解決方式；不要求店主交出密碼；無默認 impersonation。 | K | 待核對 / — |
| LAND-01 | P1 | Landing Page IA | 定位、痛點、真介面、核心工作流、Demo、價格、FAQ、文件、客服、政策；不捏造地址或商戶評語。 | A,O | 待核對 / — |
| LAND-02 | P1 | 品牌一致 | 現有風格保持；待批准 icon、favicon、PWA icon、OG 分享圖、字體、顏色、spacing 一致。 | A,O | 待核對 / — |
| LAND-03 | P1 | 註冊及 Demo CTA | 手機首屏主要 CTA、次要登入；SMTP/試用政策 API 驅動、失敗 fallback，不硬寫 60 日。 | A,O | 待核對 / — |
| LAND-04 | P2 | SEO/內容 | 語言 zh-Hant-HK、title/meta、canonical、sitemap、robots（demo/admin/私頁 noindex）、分享預覽及效能。 | A,O | 待核對 / — |
| LAND-05 | P2 | 推廣活動 landing | 同意後建立渠道專頁及 coupon 活動；不放未批准 logo；來源統計無私隱洩漏。 | A,O | 待核對 / — |
| SEC-01 | P0 | TLS/CSRF/session | HTTPS 外部、Nginx HTTP upstream 私有、exact Origin、Secure cookies、CSRF、session 旋轉；不可停安全解 bug。 | N | 待核對 / — |
| SEC-02 | P0 | 備份及還原 | 異地加密、備份年齡、實際隔離還原、核對資料/圖片/碼/授權/付款，測 RPO/RTO。 | N | 待核對 / — |
| SEC-03 | P0 | 部署回退 | pin image/version、備份、health/readiness、schema compatibility、rollback rehearsal；不可用舊 DB 覆蓋新交易而不對帳。 | N | 待核對 / — |
| SEC-04 | P0 | 環境秘密 | Git-ignored .env、secret rotate、log redact、MFA/backup keys 分開，無真實資料 commit。 | N | 待核對 / — |
| SEC-05 | P0 | 營運政策 | 私隱、條款、資料保留、匯出及刪除、營運者身份、客服、試用及退款規則由 Kyle 批准。 | N | 待核對 / — |
| SEC-06 | P0 | 限流及輸入安全 | 註冊、登入、碼、proof、圖片、Demo、查單；大小限制、XSS/SQLi、CSRF、路徑檢查、拒跨店。 | N | 待核對 / — |
| OPS-01 | P0 | 正式 staging | Linux Compose/Gunicorn/Nginx，實際 HTTPS、SMTP、獨立 DB、MFA、健康檢查；非開發 launcher。 | N | 待核對 / — |
| OPS-02 | P0 | 監控告警 | 5xx、延遲、SQLite busy、磁碟、RAM、backup age、worker heartbeat、郵件失敗；試一次告警送達。 | N | 待核對 / — |
| OPS-03 | P0 | 容量測試 | 模擬多裝置、SKU/訂單/圖片、同時 checkout/核銷/expiry；記 p50/p95、錯誤、資源及鎖；無實測唔承諾容量。 | N | 待核對 / — |
| OPS-04 | P1 | 日常運維手冊 | 部署、重啟、備份、還原、故障、SMTP、客戶事故通報；列真實 command 和驗證。 | N | 待核對 / — |
| OPS-05 | P3（暫緩） | 擴容／改架構 | 先垂直擴容與索引；只有實測瓶頸先評 PostgreSQL、多 worker、object store；不重寫 Vue/FastAPI。 | N | 暫緩 |
| QA-01 | P0 | Exact-commit CI | canonical generator、JS、Python、Chromium、Windows/Linux launcher、Compose、Caddy、Docker、依賴及安全掃描；核對成功/跳過/失敗。 | A–O | 待核對 / — |
| QA-02 | P0 | 真機及跨瀏覽器 | iPhone Safari/PWA、Android Chrome、iPad、桌面；WebKit 自動化補充；錄實際操作、鍵盤、觸控、剪貼板。 | A–O | 待核對 / — |
| QA-03 | P0 | 整合 end-to-end | 新店→設定→首單→留貨→改單→款→交收→取消/退款/退貨→匯出→到期/續期/兌換；三角色及兩店。 | A–O | 待核對 / — |
| QA-04 | P1 | 可用性驗收 | 計時、點擊、錯誤、求助、回復；新店主、熟手店主、唯讀員工；用真介面假資料。 | A–O | 待核對 / — |
| QA-05 | P1 | 文件同步 | README、HANDOFF、PILOT、V1 tracker、TEST_REPORT、CHANGELOG、MIGRATION、ROLLBACK、MERCHANT-GUIDE；實際證據與未驗證分開。 | A–O | 待核對 / — |

## 6. 原始 UI/UX 微項 — 逐條獨立驗收

全部為 P1/P2 介面巡查或微改；安全相關發現按 P0 升級。唔聲稱每項都有現存 bug。優先現有樣式和核心流程，勿重寫前端。

### Navigation 導覽

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-NAV-01 | 統一每頁標題位置及返回按鈕 | 同層頁面 heading 對齊，返回原來源頁及焦點。 |
| UX-NAV-02 | 明確顯示目前所在分頁 | active label + aria-current，不僅靠顏色。 |
| UX-NAV-03 | 手機底部導覽保留主要功能 | 常用查貨、開單、訂單及工作台一觸可達，safe area。 |
| UX-NAV-04 | 電腦 Sidebar 可收合 | 收合後保留 tooltip/鍵盤及當前頁，偏好跨裝置如需保留則落 DB。 |
| UX-NAV-05 | 返回列表時保留搜尋、篩選及捲動位置 | 返回原列表不跳頂；換店/登出清除舊店狀態。 |
| UX-NAV-06 | 避免開啟不必要嘅多層彈窗 | 單一 modal/drawer 流程，Escape 返回正確層，敏感確認不省略。 |
| UX-NAV-07 | 同一功能避免使用不同名稱 | 全站一致用開單、留貨、可售、已付款待交收；查找舊文案。 |
| UX-NAV-08 | 新增快捷鍵及快速搜尋 | 可發現且不覆蓋瀏覽器/輸入快捷鍵，鍵盤及讀屏驗收。 |

### Buttons 按鈕

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-BTN-01 | 統一主要、次要及危險按鈕樣式 | 用語義樣式及一致高度，刪除使用明確文字而非只紅色。 |
| UX-BTN-02 | 主要操作一眼可見 | 每個工作區明確主 CTA，優先低點擊核心流程。 |
| UX-BTN-03 | 手機常用按鈕有足夠觸控範圍 | 目標 44×44 CSS px，真機避免誤觸。 |
| UX-BTN-04 | 操作期間防止重複提交 | UI lock + server operation ID；快速連按、Enter、兩裝置測試。 |
| UX-BTN-05 | 按鈕顯示儲存中狀態 | 等待 server receipt，aria-busy，不先顯示已完成。 |
| UX-BTN-06 | 不可用按鈕解釋原因 | 缺貨、到期、權限、未付款各有可理解提示，server 仍拒非法操作。 |
| UX-BTN-07 | Icon-only 按鈕有文字提示 | aria-label、tooltip 或可見文字，讀屏與觸控均可理解。 |
| UX-BTN-08 | 刪除及取消操作有清楚影響說明 | 預覽庫存/付款/歷史影響；正式單不靜默刪除。 |

### Forms 表格

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-FORM-01 | 必填與選填清晰區分 | label、required 及 server 驗證一致，非必要欄可空。 |
| UX-FORM-02 | 欄位錯誤就近顯示 | 錯誤連 aria-describedby，focus 首錯而非只 toast。 |
| UX-FORM-03 | 驗證失敗保留已輸入資料 | 保留安全輸入，密碼與付款確認按安全規則重驗。 |
| UX-FORM-04 | 手機使用合適數字及電郵鍵盤 | inputmode/type/autocomplete，測軟鍵盤及負數/小數限制。 |
| UX-FORM-05 | 電話、HK$、數量使用一致格式 | 香港電話、HKD 整數分、數量整數，0 庫存合法。 |
| UX-FORM-06 | 輸入框支援自動填寫 | password manager/autofill，選客不殘留舊客地址。 |
| UX-FORM-07 | 有未儲存修改時提醒 | 離開有明確保留/放棄，未知提交先核對 receipt。 |
| UX-FORM-08 | 可安全撤銷非破壞性修改 | 未確認草稿可 undo；已確認業務用補償 event。 |
| UX-FORM-09 | 避免過多必填欄位 | 只要求業務必要資料，散客與留貨可少填。 |
| UX-FORM-10 | 長表格合理分組 | 分段、首錯可達、固定 CTA 不遮鍵盤。 |

### Search & Tables 搜尋及表格

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-TBL-01 | 搜尋支援清除按鈕 | 一鍵清 query 並重算結果，鍵盤可用。 |
| UX-TBL-02 | 冇搜尋結果時提供下一步 | 區分沒有資料及 filter 無結果，提供清除或新增。 |
| UX-TBL-03 | 顯示篩選後結果數量 | 同 server 查詢/分頁一致，載入中不顯示假 0。 |
| UX-TBL-04 | 表格欄位寬度合理 | 重要 SKU、數量、金額及按鈕可見，手機轉卡片。 |
| UX-TBL-05 | 數字及金額右對齊 | tabular nums、HKD 格式，未知不當零。 |
| UX-TBL-06 | 長商品名不擠壓操作按鈕 | 換行/截斷有完整查看方法，長中英文測試。 |
| UX-TBL-07 | 批量選取顯示已選數量 | 全選範圍清楚，跨頁選擇及 filter 變動需覆核。 |
| UX-TBL-08 | 表頭適當固定 | 不遮第一筆及手機工具列，鍵盤/滾動仍可操作。 |
| UX-TBL-09 | 清楚區分零庫存同已下架 | 全部款式包含下架，零可售與實物分開。 |
| UX-TBL-10 | 分頁及大型列表效能改善 | 穩定排序、分頁、索引及 p95 實測，不遺漏重複列。 |

### Feedback 操作回饋

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-FEED-01 | 統一 Toast 位置及樣式 | 不遮重要按鈕、aria-live、非唯一錯誤來源。 |
| UX-FEED-02 | 成功提示講清楚實際完成咗乜 | 顯示真 ID、操作結果及下一步，等待 receipt。 |
| UX-FEED-03 | 失敗提示提供可行下一步 | 按 401/403/409/429/500 指示登入、核對、重試、支援。 |
| UX-FEED-04 | Loading Skeleton 避免畫面跳動 | 合理 placeholder、超時、空狀態分開，reduce motion。 |
| UX-FEED-05 | 顯示最後成功同步時間 | 由已確認 server revision/time，斷網不誤稱已同步。 |
| UX-FEED-06 | 斷網顯示清楚狀態 | 不承諾離線安全交易，重新連線先核對原提交。 |
| UX-FEED-07 | 未確認交易不可誤顯示成功 | 持久 receipt/fence，雙擊與遺失回應測試。 |
| UX-FEED-08 | 空狀態提供直接新增入口 | 按角色提供新增、匯入或清 filter，唯讀不見寫入入口。 |

### Mobile & Accessibility

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-MOB-01 | 320px 窄屏幕無橫向溢出 | 全頁及 modal 自動回歸，長文字與 200% zoom 另測。 |
| UX-MOB-02 | iPhone Safari 真機驗收 | 開單/留貨/剪貼板/鍵盤/相機/PWA，記型號及版本。 |
| UX-MOB-03 | Android Chrome 真機驗收 | 同核心路徑、觸控及斷網，記型號及版本。 |
| UX-MOB-04 | iPad 橫屏及直屏驗收 | 列表、modal、分屏、旋轉、軟鍵盤及返回。 |
| UX-MOB-05 | 軟鍵盤唔遮住確認按鈕 | focus scroll/visual viewport/safe area，實機表單。 |
| UX-MOB-06 | 支援手機安全區域 Safe Area | 底部導覽、toast、CTA 不被 home indicator 遮。 |
| UX-MOB-07 | 保留雙指縮放及輔助功能 | 保留 pinch zoom，已有 touch-action 修正再驗，不禁 accessibility zoom。 |
| UX-MOB-08 | VoiceOver 及鍵盤操作 | 合理 reading order、focus trap/restore、label、status announcement。 |
| UX-MOB-09 | 色彩唔係唯一狀態提示 | 文字/圖示配色、對比測試及高對比模式。 |
| UX-MOB-10 | 字體放大後仍可完成開單 | 200% reflow、操作不被截斷，手機與桌面測試。 |

### Visual Design 視覺設計

| ID | 原始要求 | 驗收條件 |
|---|---|---|
| UX-VIS-01 | 統一品牌色及語義色彩 | 保留現有專業風格，成功/警告/錯誤/焦點有一致 token。 |
| UX-VIS-02 | 統一字體大小及行距 | 主次層級、繁中 fallback、數字清楚，避免太小字。 |
| UX-VIS-03 | 統一卡片圓角及邊框 | 共用 CSS token，勿為每頁創造不同樣式。 |
| UX-VIS-04 | 減少不必要陰影 | 利用留白及分隔線，減輕視覺噪音。 |
| UX-VIS-05 | 統一 Icon 線條粗幼 | 同尺寸/筆畫、aria，裝飾 icon 不被讀屏重覆。 |
| UX-VIS-06 | 避免所有資訊都做成大型卡片 | 密集資料用表格/清單，核心任務置前。 |
| UX-VIS-07 | 圖片固定合理比例 | object-fit、縮圖、載入及破圖 fallback，無 layout shift。 |
| UX-VIS-08 | Dashboard 重點數據清晰 | 今日待辦優先，收款與營業額區分，數字非假資料。 |
| UX-VIS-09 | 統一登入、商戶端及管理後台品牌 | icon、色彩、字體及錯誤狀態一致，不改已驗安全流程。 |
| UX-VIS-10 | 檢查所有繁體中文翻譯及用詞 | 香港繁中、HK$、HKT、開單/留貨/寄件等詞統一，必要英文保留。 |

## 7. 逐頁 UI/UX 驗收 — 28 組（v2.0 保留）

| ID | 頁面／元件 | 逐項改善 | 驗收標準 |
|---|---|---|---|
| PAGE-UX-01 | 全站視覺 | 統一 8px spacing、按鈕高度、圓角、字重、分隔線、icon stroke；金額數字 tabular；清楚主次操作，避免全頁同時多粒 primary。 | 不同頁同一行為有一致標籤；320px 無橫溢；長中英店名可換行。 |
| PAGE-UX-02 | 全站文字 | 香港繁中：「開單」「留貨」「待付款」「已付款待交收」「可售」「現貨」「下架」；HK$、HKT；Privacy Policy/Terms 提供易明繁中版本。 | 不混簡體、不用生硬翻譯；預訂/留貨、付費/授權、實物/可售定義清楚。 |
| PAGE-UX-03 | 導覽 | 手機底部導覽常用頁、桌面 sidebar 既有風格；當前頁高亮、返回鍵正確、保持頁內搜尋及 scroll；清晰未提交購物籃提示。 | 切頁不丟失應保留狀態；切換店舖及登出必須清理舊店暫態。 |
| PAGE-UX-04 | 觸控及鍵盤 | 常用觸控區建議 44×44 CSS px；不再雙擊 zoom（已有修正），保留 pinch zoom；底部 safe-area；軟鍵盤不遮主要 CTA；numeric/decimal/email inputmode。 | iPhone/Android/iPad 真機驗收，不阻無障礙縮放；Tab、Enter、Escape 行為一致。 |
| PAGE-UX-05 | Modal / drawer | 長表單用可捲動 body、固定但不遮擋 footer、首錯 focus、返回保留非敏感值；成功關閉回到正確記錄；避免多層 modal。 | 網絡慢時按鈕 disabled + loading；無雙提交；失敗保留可安全重試狀態。 |
| PAGE-UX-06 | Loading/Empty/Error | 骨架或明確載入、無商品/無訂單/無搜尋結果分開，對應 CTA；錯誤講原因及下一步；toast 不只靠顏色、不顯示 stack trace。 | 慢網、timeout、離線、401/403/409/429、500 都可理解；交易不確定提示先核對。 |
| PAGE-UX-07 | 表單 | 必填/選填、例子、單位、欄位錯誤貼近輸入；金額小數限制、數量整數；取消有草稿確認；submit 後防重複。 | 0 庫存合法；負數、空白、非法金額等錯誤清楚；手機可快速輸入。 |
| PAGE-UX-08 | 登入及註冊 | 短表單、顯示密碼、密碼管理器 autocomplete、錯字電郵提示、重寄倒數、驗證成功後返回原頁；服務條款與推廣 consent 分開。 | 使用個人電郵可註冊；可選電話/IG 不強迫；頁面不洩露帳戶存在。 |
| PAGE-UX-09 | 工作台 | 今日要跟進先於圖表；三類任務卡片按數量與逾期、單張連結；今日零待辦顯示「今日已處理晒」；營收清楚係人工登記。 | 點一下直達正確原單；待付款、到期、待交付不重複分類或有清楚規則。 |
| PAGE-UX-10 | 商品清單 | 縮圖、名稱、SKU、規格、售價、三庫存數值；網格／清單切換；上架、下架、缺貨、低庫存 filters；已下架仍屬全部款式。 | 不需要打開詳情先知有冇貨；唯讀只看允許資料；小屏仍看見主要資訊。 |
| PAGE-UX-11 | 商品詳情／圖片 | 圖片比例統一、載入 placeholder、點開大圖；規格複製、第五款後仍顯示選中項；刪除改封存；成本未知有提示。 | 圖片無破裂或變形；長規格可換行；歷史訂單不受刪改影響。 |
| PAGE-UX-12 | 庫存調整 | 顯示目前現貨與調整後，支持更正 0；增/減/覆蓋分明、原因、影響已預留提示；歷史異動直接可見。 | 已預留大於新庫存不可靜默超賣；拒絕時不改資料。 |
| PAGE-UX-13 | 快速開單 | 突出搜尋框、貨號掃描、常用最近商品；選規格後加入；數量直接輸入＋加減，避免「兩個三個四個」一排；購物籃常駐合計。 | 熟手少點擊；不可超可售，數量可從超限逐步減回合法；唯讀無開單。 |
| PAGE-UX-14 | Checkout | 直接開單與留貨兩個清楚選項，預設不強逼先付款；顯示商品數、金額、運費、付款、交收；選客切換時清理舊客資料。 | 返回籃不丟失必要欄位；付款重新確認；留貨不要求已付款。 |
| PAGE-UX-15 | 訂單成功頁 | 成功標題、訂單號、可售更新、查看訂單、一鍵覆核複製、繼續開單；失敗與未知結果分離。 | 只在 server receipt 確認後顯示成功；複製無自動發送。 |
| PAGE-UX-16 | 訂單清單 | 狀態標籤文字+顏色；搜尋、日期及渠道；快速清 filter；數目、排序、分頁；保留 scroll、可點整列但避免誤觸。 | 未付款、留貨、待交付、已完成、取消等易辨識；空狀態合理。 |
| PAGE-UX-17 | 訂單詳情 | 訂單摘要、商品、金流、交收、歷史時間線；按狀態顯示合法改單、延期、取消、付款、退款、退貨；危險按鈕放次要區。 | 不合法操作由 server 拒絕；更改前顯示影響，修改後刷新實際狀態。 |
| PAGE-UX-18 | CRM | 新客、舊客、散客清楚；選客 autocomplete、無結果可新建；客戶頁歷史訂單直接開原單；同名以附加資訊識別但不暴露多餘私隱。 | 不需另搜尋原訂單；舊單不強制連結，跨店不洩漏。 |
| PAGE-UX-19 | 付款／退款 | 應收、已收、欠款、退款分開，突出「請先核實到帳」；FPS 參考、收款日；部分款的累計、退款對帳。 | 無真到帳自動確認；退款不自動回補現貨；收款與 SaaS 訂閱文案分開。 |
| PAGE-UX-20 | 寄件／交收 | 待寄件及待自取切換；運單號及地址按需顯示、複製；批量選取數、全選範圍、逐單錯誤；交收確認顯示正確客人。 | 未收清、未配齊不可錯誤交付；唯讀不見敏感地址。 |
| PAGE-UX-21 | 報表 | 日期範圍、快速本月/上月、首尾日包含、空狀態、指標解釋；HK$ 對齊；未知毛利顯示原因；手機圖表可讀。 | 畫面、CSV、原交易對得上；跨月退款及尾數不混淆。 |
| PAGE-UX-22 | 店舖設定 | 以店舖資料、員工、收款設定、安全、訂閱及用量、資料匯入匯出、私隱分類；常用優先、進階摺疊；清楚「給客人的收款」與「Tallymint 月費」。 | 新店主不用理解 API/DB 術語；角色見適合頁；敏感操作具確認。 |
| PAGE-UX-23 | Coupon 介面 | 付款頁可貼上碼、移除、折扣明細、優惠價後正常價、到期、可用次數；無效碼不清除原報價。 | 優惠只改 server quote，不開通服務；刷新後仍是同一有效 DB request。 |
| PAGE-UX-24 | 兌換服務介面 | 獨立入口，清晰「此碼不是折扣」；預覽權益、期限、影響當前 plan；成功後可見兌換紀錄與生效日。 | 失敗不扣名額；成功無重複授權；無現金收入標記。 |
| PAGE-UX-25 | 管理員後台 | 頁籤、搜尋、分頁、統計定義、付款 queue、兩類碼分區；表格 mobile 卡片、時間 HKT、確認 dialog；不可批量盲目批准。 | 管理員能看清原值／新值、理由、實收與授權；出錯可重試不重複。 |
| PAGE-UX-26 | Landing / Demo | 清晰品牌、真介面圖、行動 CTA、價格與政策一致；手機不擠成一屏；Demo banner、重設及退出；空社交連結不發布。 | 無未驗證功能、假評價或未批准收費；測分享預覽、慢網、無 SMTP 狀態。 |
| PAGE-UX-27 | PWA / Windows | Icon、manifest、install 指引、更新提示、離線狀態、不誤稱離線可安全交易；登出清敏感 cache。 | 舊 service worker 不顯示舊價格；更新後 schema/API 相容；重啟不丟已提交資料。 |
| PAGE-UX-28 | 無障礙 | 焦點顯示、aria-label、表單錯誤 live region、色彩對比、200% zoom、reduce motion、讀屏朗讀狀態；不只依賴顏色。 | VoiceOver/TalkBack/鍵盤實測；未做完整認證不聲稱 WCAG compliant。 |

## 8. 放行、推廣及實作交接（保留 v2.0）

08 / RELEASE ACCEPTANCE

## 安全、測試、部署與放行

現有 exact-commit CI 成功係上一輪核對結果，唔代表最新功能已完成或實際 VPS 可用。所有真實商戶資料前必須通過 Gate A；任何實收費用前再通過 Gate B。公開 Demo 必須通過獨立 Gate D。

| Gate | 最低驗收證據 | 失敗處理 |
| --- | --- | --- |
| D · Demo | 假資料隔離、session DB 持久化、重啟/重載、reset、配額/TTL、無外部副作用、基本手機操作、60 秒腳本。 | 只私人示範已驗證流程；概念功能明確標記。 |
| A · 真資料試點 | 最後一件並行、retry、到期/取消、改單、收款/退款/退貨、兩店三角色、CSV、真 HTTPS/SMTP/MFA、實機、異地還原、rollback、監控與容量。 | NO-GO，繼續假資料；不以截止日豁免。 |
| B · 收費 | 已批准 HKD 價格、期限、退款/保留、付款渠道；實收核對、coupon/兌換、冪等 grant、receipt、到期/復權、audit、異常付款；營運者批准。 | 不收款；測試採虛構付款；不將贈送權益算付費。 |
| C · 擴大推廣 | 3 試點、2 重複使用、1 實付；已知支援工時、故障率、容量、資料安全、客服及可持續成本。 | 修正主要痛點、唔急住投廣告或擴名額。 |

### 測試執行清單

```
python build_frontend.py
node --check core.js
node --check ui.js
node test.cjs
node tests/merchant_ui.cjs
node tests/specs.cjs
python -m unittest discover -s server -p 'test_*.py'
# Follow the exact CI setup for PostgreSQL disposable integration, Playwright
# Chromium / landing / tracking / p2_browser, launcher and Compose tests.
# Verify generated assets, security scans, dependency audit, image/backup restore.
```

每一輪記錄 exact SHA、命令、環境、通過數、失敗數、跳過數及原因；測試未跑就寫未跑。針對新碼功能加入 unit tests、API integration、parallel writer、restart、rollback、restore、Chromium/real-device cases。使用 disposable DB，絕不使用真商戶資料作 CI fixture。

### 單 VPS 實測指標（建議起始）

先測 1、3、10、30 個活躍測試店及合理並行請求，配合 100／1,000／10,000 張假訂單等不同資料量；記 p50/p95 response、CPU、RAM、磁碟、SQLite busy/timeout、錯誤率、worker delay、備份年齡。實際負載模型由試點觀察修訂；不能把模擬店數當實際支援容量。RPO/RTO 及告警閾值需批准及實測。開發 .env 的 host/port/http/origin 只適用開發，生產用 Nginx TLS + Compose/Gunicorn 私有 upstream。

09 / CUSTOMER ACQUISITION

## 推廣渠道及合作策略

以下新增渠道係待驗證方向，並非已確認合作、群組可加入或現時廣告成本。唔會代你接觸第三方。先用研究短名單同已定聯盟會面取得真人需求；第二批再擴展。所有 DM 需個人化、尊重拒絕、不爬私人資料、不群發或自動發訊息。

| 渠道 | 對象／具體內容 | 測試及優先 |
| --- | --- | --- |
| 香港 IG 商戶大聯盟 | 請介紹 1–2 間自願店主，15–20 分鐘訪談＋Demo；有成效再傾會員專屬 Coupon。 | P0：記自願介紹、訪談及首單；不先談分成或群發。 |
| 研究商戶短名單 | 優先現貨、有限款式、同時 IG/WhatsApp/市集、已有訂單但人手記錄店主。 | P0：13 間候選先人工篩選；獲批准才逐一接觸。 |
| IG 自家內容 | 15–60 秒短片：最後一件、留貨唔使先付款、查單、交收；一個痛點一條片，CTA 試玩。 | P1：匿名 demo starts、有效訪談、first order；唔只計 views。 |
| IG 個人化私訊 | 針對公開營運資訊，先請教流程；不假裝買家；提供可拒絕選項；只在批准後手動發送。 | P1：小批次測試，記回覆、拒絕、不再聯絡；不買名單。 |
| WhatsApp 商戶交流 | 經店主或群管理員同意介紹；分享教學、Demo link；不讀群內私訊、不加入陌生群群發。 | P1：只計自願 follow-up，尊重管理員規則。 |
| 本地市集主辦方 | 攤位共用 IG/現場庫存，試點「最後一件」情景；先請主辦方引介願意交流攤主。 | P1：每次活動測少量訪談，日後可設獨立來源 link。 |
| 市集攤主轉介 | 真實用戶覺得有幫助後，邀請分享可公開 Demo，朋友自願參與。 | P1：不強制宣傳換支援，不給未批准永久免費。 |
| 本地 Facebook 商戶群 | 先查群規，經 admin 同意發實用庫存教學或自願試點邀請。 | P2：不重複發文；量度有效商戶詢問。 |
| Threads 創業交流 | 真實分享開發及試點學習，問店主實際流程，不誇大效率。 | P2：記對話及 Demo 使用，而非單純追蹤者。 |
| Carousell／二手及選物商戶 | 探索同時喺其他渠道賣現貨嘅賣家；遵從平台規則，唔用交易訊息洗廣告。 | P2：先確認係真正多渠道商品商戶。 |
| 手作／文創／選物圈 | 款式多、小批量、寄賣與市集；現貨查詢＋預留演示。 | P1–P2：細分訪談，避免一開始服務所有行業。 |
| 服飾、飾物、精品店 | 顏色尺碼、限量、同款跨渠道；演示 SKU、規格、圖片及下架。 | P1：優先有實際營運活動嘅小店。 |
| 網店代營運／IG 設計工作室 | 佢哋接觸新商戶，提供可選營運工具介紹；唔要求更換現有網店。 | P2：先確認互補定位及客戶自願。 |
| 物流／包裝用品供應商 | 有小店客群，聯合提供寄件與庫存教學；不交換收件人或訂單資料。 | P2：合作及 logo 使用須批准。 |
| 小型會計／簿記服務 | 以清楚收支匯出、人工實收及交易歷史為互補價值，不宣稱法定會計系統。 | P2：先測 CSV 是否實際可用。 |
| 創業社群／學生創業活動 | 新商戶 setup 支援、短 workshop；用假資料練習第一張訂單。 | P2：有活動同意才參與；不能把學生群當已付費需求。 |
| 小店教學內容及搜尋 | 「IG Shop 點管理庫存」「留貨同開單有咩分別」「Excel 庫存匯入」等實用頁。 | P2：自然搜尋、Demo CTA、實測 conversion；不大量低質 AI 內容。 |
| 客戶口碑／案例 | 有真實重複使用後，經書面同意分享匿名或具名案例及已量度效果。 | P2：不得捏造評語、商戶 logo 或節省時間百分比。 |
| 平台專屬優惠 | Coupon 可用於 IG、聯盟、活動；來源另存 DB；服務兌換碼可用於特定贈送服務。 | P2：先通過收費 gate；優惠不疊加，來源與權益分離。 |
| 付費廣告／Affiliate | 等有付費及續費證據後才研究小額廣告、合作佣金及 ROI。 | P3：不先買廣告、簽分成、承諾大量推廣。 |

### 推廣入口工程

Landing / Demo / 自願試點表單 → database lead（最少必要資料、同意）→ 來源 attribution → 訪談預約及回訪紀錄 → 註冊 → first order → repeat → paid。活動 link 不載電郵/店主 ID；非必要追蹤需同意；不將付款證明、營業額或買家資料交畀聯盟。推廣內容用真界面、假資料；商戶見證及 logo 只在許可後發布。

10 / PILOT PLAYBOOK

## 會面前／會面當日／會面後七日

| 階段 | 必做 | 可以等／待 Kyle 決定 |
| --- | --- | --- |
| 會面前 | 核心 Demo 排練、假資料、手機桌面、私人備案及錄影、產品一頁及訪談記錄。 | 完整網站、額外功能可等；確定可提供支援時間、試點資格。 |
| 會面當日 | 30 分鐘：3 分鐘開場、7 分鐘聽需求、5 分鐘 Demo、10 分鐘交流、5 分鐘邀請 1–2 間自願店。 | 不當場承諾佣金、價格、正式部署；優惠形式待決。 |
| Day 1 | 整理結果及跟進草稿，確認同意後由 Kyle 發送。 | 不自動聯絡第三方。 |
| Day 2–3 | 店主訪談、相同假訂單比較現有方法與 Tallymint。 | 非核心功能記入 backlog，唔立即加。 |
| Day 3–5 | 分類阻塞、核對 Gate A；安排支援及實機驗收。 | 新功能、正式價格及服務條款由 Kyle 批准。 |
| Day 5–7 | 安全通過才試點；未通過只假資料。第七日檢討及記錄重複使用。 | 唔為達目標而跳過安全；今日要跟進優先作下一個留存功能。 |

### 廣東話開場（建議）

「Hello，你好，我係 Kyle，Tallymint 嘅開發者。我而家整緊一個專門畀香港 IG Shop 同小店用嘅營運管理工具，主要幫店主查貨、開單、留貨、收款同交收。我留意到有啲店會喺 IG、WhatsApp 同市集同時接單，但其實都係賣緊同一批貨。我唔係想取代 Instagram，亦唔係想叫店主重新整網店，係想令佢哋原本做緊嘅嘢簡單啲。今次主要想聽吓你哋嘅實際睇法，同埋示範一下目前嘅方向。」

### 三條店主問題

1. 「可唔可以講吓你上一張訂單點樣處理？由客人問有冇貨到最後收錢交收，中間做啲咩？」
2. 「同一件貨同時有 IG 客同 WhatsApp 客想買，你點確認仲有貨？最近有冇留錯、超賣或者唔記得跟進？」
3. 「如果有工具處理呢啲嘢，要做到咩你先願意每日用？又有咩原因會令你唔想轉用？」

### 試點邀請（建議）

「如果你哋有一兩間平時用 IG、WhatsApp 或市集接單嘅店，有冇興趣介紹佢哋同我交流？初步只要 15–20 分鐘，我會親自示範同了解佢哋嘅流程。如果適合，等必要安全驗收完成先安排試用，親自協助設定。現階段唔需要承諾推廣或正式合作。如果有成效，之後可以再傾聯盟商戶專屬優惠。」

11 / MEASUREMENT

## 商戶成效、營運成本及付費證據

| 量度 | 定義／方法 | 目標（非成果） |
| --- | --- | --- |
| 參與試點 | 明確同意及完成設定、不是僅註冊。 | 3 間 |
| 首次成功操作 | 自己完成首款及首單，server receipt；練習與真單分開。 | 3 間 |
| 重複使用 | 不同香港日子主動完成營運操作；唔用 login 代替。 | 至少 2 間 |
| 實際付費 | 真正到帳並審核，排除免費兌換/管理員贈送；折扣價與 HK$68 分開。 | 至少 1 間；續費再驗 |
| 效率 | 同一假訂單 compare 兩方法；秒數、切 app、錯誤、求助；順序可能影響結果。 | 先實測，唔承諾減幅 |
| 安全及支援 | 資料事故、失敗寫入、支援工時、設定時間。 | 嚴重資料事故 0；設定目標 60 分鐘 |

建議試用 D0 設定、D1 開始、D3 回訪、D7 中期、D12 到期提醒、D14 決定付費、之後建議 30 日唯讀匯出期（政策待定）。支援建議初次免費一次、標準 CSV、店主確認庫存、20–30 分鐘教學、總時數目標 60 分鐘；不承諾無限人工輸入、24h 即時或免費客製。

### 收入情景

HK$68×3／10／30／50／100／200 店＝HK$204／680／2,040／3,400／6,800／13,600 月收入（假設全以標準價付費，非預測）。首三月 HK$48 方案若批准，每戶合共節省 HK$60（29.4%）。

例：30 間 × HK$68 = HK$2,040；假設 VPS HK$150、其他 HK$50、每戶每月 15 分鐘、時間價 HK$60/小時，估算支援 HK$450，營運盈餘 HK$1,390。未計初次設定、研發、稅項、付款費用、故障。真實成本需要記錄，唔當以上假設係實績。

12 / DELIVERY ORDER

## 開發批次與待決事項

按依賴而非功能數量安排。每批次只做可驗收嘅細改，保持 main 穩定，嚴重問題直接修正但須先獲本計劃開發批准。時間唔係承諾。

| 批次 | 工作 | Exit criteria |
| --- | --- | --- |
| 0 · Rebaseline | 重新讀 main/HANDOFF/README/Actions、原始碼、現有 DB schema、feature flags；列真正缺口、待定 policy。 | 不重做已存在功能；建立版本化 migration 及測試計劃。 |
| 1 · Data + Demo + core safety | DB 持久化、Demo isolation、transaction/recovery、備份、基本真機、複製回覆。 | Gate D 通過；可私人示範。實際真資料 Gate A 仍須獨立。 |
| 2 · Trial & merchant UX | 14 日政策、啟用/到期、註冊/設定/匯出、今日跟進、快速開單及 UI 細節。 | 新店主可獨立首單，既有授權不縮短；Gate A 通過才真人試用。 |
| 3 · Coupon + Redemption + Billing | 資料庫 schema、server quote/claim/grant、管理及商戶 UI、人工核款、收據、異常與 audit。 | 核銷及付款重試原子性、備份、真機驗收；Gate B + Kyle 明確批准才收費。 |
| 4 · Pilot refinement | CRM、改單、折扣、尾款、批量交付、報表旗標逐項驗收；按店主真實痛點修正。 | 3 試點、2 重複、1 實付目標，記實際證據。 |
| 5 · Growth | Landing/SEO、來源、同意後聯盟優惠、案例及新渠道；自助 Onboarding 降支援成本。 | Gate C 通過先擴第二批；暫不重寫架構或大型廣告。 |

### Kyle 需要決定（未獲批准不能當作定案）

- HK$48 首三個付費月／其他優惠額、連續或合資格週期、名額、有效期、正式 plan 名稱及功能限制。
- 14 日試用由註冊或啟用起計、待啟用期限、到期唯讀與 30 日資料保留；資料保留及刪除政策。
- 每月定義（30 日／曆月）、手動續費、實際 FPS／銀行／AlipayHK 收款方式、收據及退款規則。
- 服務兌換碼支援哪些服務種類、能否延長已付費 plan、跨方案優先、是否可兌換多次；零元 Coupon 如何處理。
- 圖片與附件是否必須 DB BLOB，或接受原有持久化檔案配 DB metadata；Demo TTL、資料配額、重設方式。
- 品牌 icon、營運者聯絡及地址、客服時段、政策、聯盟專屬優惠及合作權限；正式部署及真實收費批准。

暫緩：完整電商建站、Meta 自動讀發私訊、物流自動下單、大型 CRM marketing、積分、微服務、Kubernetes、全面 Vue/React/FastAPI 重寫、多級收費、買廣告、正式 Affiliate 分成。

13 / IMPLEMENTATION HANDOFF

## 可交畀 Codex 嘅執行指令及參考

```
你係 Tallymint 首席工程師、QA、安全及 UI/UX 工程師。以 Kylekk29/Tallymint main 為唯一 canonical branch。先讀取最新 HEAD、HANDOFF.md、README.md、PILOT.md、docs/COMMERCIAL_DEVELOPMENT_TRACKER.md、相關程式及 exact-commit Actions；本 HTML 係 backlog 及商業方向，不是當前實作證明。只執行獲 Kyle 批准嘅批次。

保留現有架構、舊資料、交易歷史、功能旗標及安全控制。不得大規模重寫。已提交業務資料、trial、coupon、redemption、billing、grant、audit、operation receipt、jobs、Demo session 必須有持久化 DB；RAM 只可作可重建暫態。優惠碼只用於 SaaS 價格，服務兌換碼直接授予指定權益，來源追蹤另存，商戶買家折扣及付款另行處理。不可自動轉換既有合作碼為金錢或權益。保留舊 60 日及已授權期限，14 日 policy 只在具體規則獲准後用於新試用。所有敏感操作 server 校驗、原子 transaction、idempotency、具名 audit；任何失敗不得損壞資料。

每批：列實際 gap → 做最小完整修改 → 加 unit/API/browser/concurrency/restart/restore tests → python build_frontend.py 重新生成 canonical assets → 跑測試 → 如獲准 commit/push main → 核對 Actions → 更新 HANDOFF、測試報告、release tracker、文件。測試與生產狀態必須如實列明。未獲正式授權不部署、不啟用真收費、不聯絡第三方、不改生產資料。不要為通過測試關閉 HTTPS/CSRF/權限或使用真實秘密。若 migration 不相容先停止並提出安全方案。
```

### 來源及狀態

[GitHub 基準 main 859b356](https://github.com/Kylekk29/Tallymint/commit/859b3563bdb4fd739789547e66aa1bacc6d1aa30)；[HANDOFF](https://github.com/Kylekk29/Tallymint/blob/859b3563bdb4fd739789547e66aa1bacc6d1aa30/HANDOFF.md)；[PILOT](https://github.com/Kylekk29/Tallymint/blob/859b3563bdb4fd739789547e66aa1bacc6d1aa30/PILOT.md)；[Release Tracker](https://github.com/Kylekk29/Tallymint/blob/859b3563bdb4fd739789547e66aa1bacc6d1aa30/docs/V1_RELEASE_TRACKER.md)；[UI/UX Audit](https://github.com/Kylekk29/Tallymint/blob/859b3563bdb4fd739789547e66aa1bacc6d1aa30/docs/UI_UX_AUDIT.md)。

[市場研究一頁重點（已讀）](https://docs.google.com/document/d/1sZJJU-MzB7GsHBIPo9QXgANKZXQMdRJvGFPPznvqRaw/edit)；[Product & Partner Demo Working Notes（已讀）](https://docs.google.com/document/d/1pbO5C3rzwaoHlhWCGp5djy9KXcgNFy3R2z9sM_P4U1I/edit)；[Market Research 資料夾](https://drive.google.com/drive/folders/1ca3avszlgSSS0-G3-GflgmYdS98IdjX8)；[原有 Codex 指令（此輪未讀取，不聲稱已整合原文）](https://drive.google.com/open?id=1GCn1YRE3a5S_SrhtZEoh3M0RJaUomD_Z)。

本次交付只建立規劃文件。無程式修改、無新 Commit、無部署、無真實收費、無第三方聯絡、無新執行應用測試。新 schema、優惠規則、TTL、保留期、價格、支援範圍及渠道係提案；以 Kyle 後續批准為準。前一輪未完成列出嘅工程細節已整合入本清單；不代表已逐項驗收或已實作。

## 9. 交付記錄及逐項證據模板

本輪只重編 Markdown 計劃；原 HTML 保留不覆蓋。未重新執行應用測試、未修改程式、無 Commit、無部署、無收費及無聯絡第三方。

每個原 ID、補充 ID 及 UI ID 必須逐一填寫：

| ID | 實際狀態（待核對／已有待驗／開發中／已驗收／阻塞／暫緩） | 現有證據／差距 | 實際修改檔案 | 測試命令及結果（含 skip/fail） | Commit SHA／Actions URL | 未完成與放行限制 |
|---|---|---|---|---|---|---|
| 示例（非實際結果） | 待核對 | — | — | 未執行 | — | 不可當作上線 |

開始任何批次前，對照最新 repo 及實際程式、檢查本清單 ID 對應；不能因一個 ID 被另一個實作涵蓋就跳過其驗收。完成 P0/P1/P2 必須有真實證據；P3 及待批准商業政策保持暫緩，不擅自執行。


## 10. 最新執行狀態及交接（2026-12-15，供下一輪接續）

- Canonical branch `main`；最後已驗證程式碼 commit `fb64011`（CI 49540485679 / Static Security 49540485651 success）。最新文件 commit 見 `git log -1`。
- 完整逐 ID 追蹤表：`docs/COMMERCIAL_DEVELOPMENT_TRACKER.md`（488 個 ID；狀態只基於實際證據）。本節只標記原始及技術表中本輪有證據嘅項目。
- 本輪已完成：版本化 server commercial policy（新公開註冊 14 日、舊 60 日 until 保留、HK$68 為未批准測試價）；通用 Coupon 系統（schema/quote/reserve-consume-release/idempotency/admin API+UI/merchant quote UI/audit）；獨立 Service Redemption 系統（digest-only 碼、原子核銷+grant、operation_id 唯一、service usage、跨方案 fail closed、admin/merchant UI、last-slot race 測試）。
- 本輪進度（原始 270 P0–P2）：VERIFIED 1（J02）；IMPLEMENTED — TESTS PENDING 1（K12）；PARTIALLY IMPLEMENTED 12（A06, C16, J01, J03–J08, J20–J22）；NOT REVIEWED 256（P0 餘 54、P1 餘 111、P2 全部 91 未開始逐項核對）。補充技術 119：12 有證據、107 NOT REVIEWED；UI PAGE-UX-23、24 PARTIAL；P3 7 項保持 DEFERRED P3。
- 測試：本機 Python 241 OK／60 skip（PostgreSQL disposable）；`node test.cjs` 39 組、`tests/merchant_ui.cjs`、`tests/specs.cjs` PASS；新增 `server/test_commercial_codes.py` 8 tests 全過。Chromium/WebKit 等由 exact-commit CI 驗證，本機未重跑。
- 下一個待執行 Task ID：**J10**（接續 BIL-03、BIL-04、K04）：Manual Billing Centre — billing_requests / payment proof 私密持久上載 / 付款審核佇列 / 拒絕原因 / 原子 approve + coupon consume + receipt + entitlement grant / 防重複續期 / 付款歷史及收據。可重用 `commercial_codes.reserve_coupon/consume_coupon/release_coupon` 及 `commercial_policy` 價格與 trial 設定；proof 切勿公開 URL，沿用私密檔案＋DB metadata/權限模式。其後接 **B01–B15／DB-04／DM-01–04** 持久化隔離 Demo DB。
- 未批准政策（保持安全預設／BLOCKED，不得自行定案）：14 日試用由註冊或啟用起計、activation 截止日、資料保留期、HK$48 首三個月或其他優惠、月費定義（30 日／曆月）、跨方案兌換、零元 Coupon、圖片是否入 DB BLOB、正式部署及真實收費。
- 禁止：正式部署、真實收費、開啟 Stripe、聯絡第三方、使用真實商戶資料測試、關閉 HTTPS/CSRF/權限/租戶隔離、刪除或改寫歷史交易、force push。PostgreSQL 仍屬實驗性；商業碼新表目前只在 SQLite 建立，PostgreSQL 模式 API 回 409。

### Manual Billing Centre (2026-12-15)

- 新增 `server/billing.py`（billing_requests / billing_proofs / billing_receipts / billing_events）及／api/billing/*、／api/admin/billing/*；商戶可用 FPS/BANK 建立伺服器報價付款要求、上載私人付款證明；管理員審核後以單一 writer transaction 原子批准（receipt + coupon consume + entitlement grant + shop until + audit），拒絕會釋放 coupon，金額不符／過期轉 manual_exception。
- 已更新原始表：J10、J11(Blocked)、J12–J19、K04、K05、J22；技術表：BIL-01..08、CP-03、DB-07；UI：PAGE-UX-25。
- 本機測試：`server/test_billing.py` 9 tests（含並行雙管理員批准、重試／重啟、重複參考、私人證明權限、備份包含證明、帳戶刪除清除證明）；全套 Python 250 tests OK、60 skipped；JS 39 groups + merchant_ui + specs PASS。Chromium/WebKit 及 exact-commit CI 待核對。
- 仍未完成：AlipayHK（J11 BLOCKED 待批准）、PDF 收據、退款／調整政策、管理員 manual grant reason/old-new until、admin/merchant 新 UI 瀏覽器回歸，以及其餘 NOT REVIEWED 的原始任務。

### Persistent public demo (2026-12-15)

- 新增 `server/demo.py`：獨立 `DATA/demo/demo.sqlite3`，`demo_sessions`/`demo_operations`/`demo_events`；每訪客獨立 `__Host-tallymint-demo` cookie、seed `demo-v1`（47 規格、14 張假訂單、DEMO-LAST-1 最後一件）、revision + operation_id 冪等、TTL 24h、容量 200 sessions、資料及操作限額、reset 只清自己、expiry worker 清理、無正式 DB/SMTP/付款/追蹤副作用。
- `/api/demo/session` GET/PUT/reset、`/api/demo/events`；frontend /demo 由 server 載入/保存，更新以 server 為權威，file:// fallback 保留靜態離線示範；示範 banner 顯示重設/申請試用/退出。
- 已更新原始表 B01、B02、B04、B06、B07、B09–B12、B15、C02；技術表 DB-04；UI/架構 DM-01..04。
- 本機測試：`server/test_demo.py` 4 tests（持久化/重啟/隔離、reset/events/expiry、quota/無副作用、並行更新與最後一件）；新增店舖 URL 兩字元測試（「kk」→ `/shop/kk`）。全套 Python 254 tests OK／60 skipped；JS 39 groups + merchant_ui + specs PASS。exact-commit CI 待核對。
- 仍未完成：真機/實體裝置、瀏覽器 E2E 重跑、60 秒互動導覽（B05）、示範真商品圖（B03）、聯盟專屬 Demo link（B13）、子域名（B14）、其他 270 項未核對任務。

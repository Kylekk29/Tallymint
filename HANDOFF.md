# Tallymint — commercial development handoff

## Continuous development — Batch A (2026-12-15)

- Starting remote main `3b3816435269d49dde54177ae40cac284661e762`: Tallymint CI [49551752346](https://github.com/Kylekk29/Tallymint/actions/runs/49551752346) failed on the Linux cookie assertion and a missing Settings action. Windows launcher was cancelled by the matrix.
- Launcher smoke now parses attributes and checks local TLS, HTTP upstream with an external HTTPS Origin, explicit plain LAN HTTP, simulated private Codespaces forwarding, and production refusal of development HTTP. These cases passed on the local Windows checkout. No live Nginx staging or live Codespace was used.
- Restored the Settings entry for cloud image usage. The prior browser run reached that missing entry after passing sign-up, verification and email preferences.
- Development continues with `D01` and `PAGE-UX-09` (merchant workbench). Production release remains NO-GO.

## NEXT SESSION — START HERE (2026-12-15, HANDOFF)

**Repo / branch:** `https://github.com/Kylekk29/Tallymint`, canonical `main`; HEAD at handoff `c6b2e60` (docs follow-up on top; verify with `git rev-parse HEAD` / `gh run list --branch main`).

**Verified CI evidence:**
- `73396b1` (demo seed 122 variants/41 names + Bandit fix): Tallymint CI 49548065280 success, Static Security 49548063639 success.
- `afd95a5` (Manual Billing Centre): Tallymint CI 49546147372 success, Static Security 49546147374 success.
- `fb64011` (policy/coupon/redemption): CI 49540485679 success, Security 49540485651 success.
- `8128b40` and `c650001` initially failed CI (demo tiles <40 + Bandit B608 in test) — fixed by `73396b1`; do not report old failed runs as passing.
- `c6b2e60` (plain HTTP dev mode + UI HTTP compatibility) requires checking its own exact-commit Actions run.

**Source of truth:** `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md` (488 IDs, inline statuses + section 10), `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md` (full register + Handoff status), `docs/TEST_REPORT.md`, `docs/CHANGELOG.md`.

**Running local server (plain HTTP LAN mode requested by Kyle):**
```
.\.venv\Scripts\python.exe main.py --host 0.0.0.0 --lan-ip 192.168.1.30 --plain-http
```
- Open exactly `http://192.168.1.30:8000` (port **:8000** required; typing bare IP gave ERR_EMPTY_RESPONSE).
- Admin: `http://192.168.1.30:8000/admin`. Use your locally configured admin password; never include credentials in a handoff, source file, or commit.
- Security follow-up: a local development admin credential was exposed in an earlier revision of this document. Treat it as compromised; rotate it locally (see README password-reset procedure), revoke existing admin sessions, and do not reuse it. Removing it from the current file does not remove it from Git history. No production deployment or history rewrite is authorized.
- Local DB: `.tallymint-local/tallymint.sqlite3` (preserved; shop display name `kk` was repaired to shop user `kk` → `/shop/kk`, email marked verified locally; password unchanged).
- `--plain-http` is development-only: it sets `TALLY_DEV_INSECURE_HTTP=1`, uses dev cookie names without `Secure` (`tallymint-dev`, `tallymint-admin-dev`, `tallymint-demo-dev`), keeps HttpOnly/SameSite=Strict and exact Origin CSRF checks. Production startup rejects this env var. Default `python main.py` remains localhost HTTPS with Secure `__Host-` cookies; never use `--plain-http` on untrusted networks or production.
- UI HTTP compatibility: `isHttp()` enables hosted app/API/demo over http(s); managed login works without Web Crypto `crypto.subtle` (image cache simply disabled when unavailable); action IDs use `newOpId()` fallback when `crypto.randomUUID` is unavailable.

**Progress in original 270 P0–P2:** 37 touched — VERIFIED 4 (J02, J15, B11, B15), IMPLEMENTED — TESTS PENDING 11 (J10, J12–J14, J16, J17, J19, K04, K12, J22, B06), PARTIALLY IMPLEMENTED 21 (A06, C16, C02, J01, J03–J08, J18, J20, J21, K05, B01, B02, B04, B07, B09, B10, B12), BLOCKED 1 (J11 AlipayHK), **NOT REVIEWED 233** (P2 majority). Tech IDs: ~22 touched; UI PAGE-UX-23/24/25 partial; P3 7 deferred. Update counts by re-running the tracker extraction after edits.

**Implemented increments:**
1. Versioned commercial policy (14-day new public trial; legacy 60-day/shared `until` untouched; HK$68 flagged unapproved test price) + admin policy API + landing/registration dynamic.
2. Universal Coupon Code and independent Service Redemption Code systems (SQLite DB tables, atomic/idempotent APIs, admin/merchant UI, audit, concurrency/restart tests).
3. Manual Billing Centre (`server/billing.py`): server quote + coupon reservation, private payment proof (JPG/PNG/WebP, 8 MB, hashed, no public URL), admin review queue, atomic approve = receipt + coupon consume + entitlement grant + shop deadline + audit; reject releases coupon; expired/mismatch → manual_exception; backup/restore includes/verifies proofs; account deletion removes proofs.
4. Persistent isolated public demo (`server/demo.py`): separate `DATA/demo/demo.sqlite3`, seed `demo-v1` (122 variants/41 active names/14 orders/DEMO-LAST-1), session cookie, revision + operation_id idempotency, TTL 24h, quotas, reset, expiry cleanup, no merchant DB/SMTP/billing/tracking side effects; `/demo` loads/saves server-side with banner/reset/apply/exit.
5. Two-character Latin shop URLs: `kk` → `/shop/kk`; duplicate names still rejected; existing URLs never auto-renamed (local test shop repaired manually).
6. Docs cleanup: removed obsolete GUIDE.txt/PRODUCT_REDESIGN.md/docs/COMMERCIAL_PRODUCT.md/docs/MERCHANT_WORKFLOW_AUDIT.md(merged)/docs/V1_RELEASE_TRACKER.md; updated links/copy.

**Next work (in order):**
1. **UI/UX pass (user says UI/UX still very bad):** audit actual pages at 320–1366 px and desktop; improve visible merchant workflow/landing/demo/admin polish, navigation hierarchy, forms/errors/empty/loading states, mobile touch/spacing, and the UX micro-item register; do not claim completion without Chromium (and ideally WebKit/real device) evidence.
2. Remaining P0–P2 verification: Onboarding (C01–C18, ON-01..04), notifications/outbox (M/J09), monitoring/health (K16/K17/N10–N13), device/real-phone acceptance, session/security tests; P2 batches E–O.
3. Blocked/Kyle decisions unchanged: AlipayHK/payment instructions, activation deadline, retention, HK$48 offer, month definition, cross-plan redemption, zero-due coupons, image BLOB policy, formal deployment/charging.
4. P3 stays unimplemented: E22, G11, H14, J24, J25, N30, O14, BIL-09, OPS-05.
5. Production remains **NO-GO**; no deployment/real charging/Stripe/third-party contact.

**Local commands:** `.venv\Scripts\python.exe build_frontend.py`; `.venv\Scripts\python.exe -m unittest discover -s server -p "test_*.py"` (254 tests OK / 60 PostgreSQL skipped at handoff); `node test.cjs`; `node tests/merchant_ui.cjs`; `node tests/specs.cjs`; after push check `gh run list --branch main` for exact commit CI + Static Security.

## V1.0 商業候選開發

- 手機操作：商戶工作台、首頁、管理後台及公開查單頁使用 CSS touch-action: manipulation，避免快速雙擊放大，保留雙指縮放及正常滑動。已更新生成 HTML 及 PWA 快取版本，JS 語法通過，新增 Chromium CSS 回歸；未做實體 iPhone／Android 驗收。

- 開發入口四個參數可由專案根目錄 `.env` 設定（TALLY_DEV_HOST/PORT/HTTP/ORIGIN）；命令列 > process env > .env，只讀白名單、不引入正式憑證或改動 Compose。保留預設 loopback HTTPS、獨立資料及驗證機制。新增設定及雙平台 HTTP launcher 回歸，CI 待確認。

- Nginx TLS termination：開發入口新增 `--http --origin https://...`，HTTP upstream 不生成憑證；預設 localhost HTTPS 不變。對外 origin 明確驗證，保留 Secure cookies、CSRF、模擬郵件及本機資料；正式 Compose/Gunicorn 原本已採 HTTP 127.0.0.1:5555，不改其部署。新增雙平台 HTTP upstream smoke（安全 cookie、跨來源拒絕）及參數回歸，完整 CI 待確認。未部署。

- 修正店舖名稱政策：原先允許同名、只保證網址唯一；新 managed 註冊及改名現於資料庫 writer lock 內核對名稱（NFKC、casefold、空白正規化），不同名稱的網址碰撞仍可分配後綴。現有同名店舖保留原資料與網址，不自動合併或改名，舊加密資料遷移保留相容。新增 SQLite／PostgreSQL 同名競爭、改名及既有同名回歸；試用電郵規則不變。上輪 LAN 靜態安全掃描因兩個無 socket bind 的測試常數 B104 失敗，已針對測試加原因標註；本輪 CI 待確認。

- LAN 真機測試：開發入口新增 `--host 0.0.0.0` 和可選 `--lan-ip`（RFC1918 IPv4），保留預設 loopback、HTTPS、精確 Origin、原本持久／臨時資料模式及 Codespaces 私有預覽。已補憑證 SAN、參數及雙綁定 launcher 測試，待 CI；正式 Compose 設定不變。基準 cb69dfb 的完整 CI 49320184381 及安全檢查 49320184395 已通過。

- Merchant Experience Refinement 第四批：批量登記已寄件／交收（最多100張），搜尋、勾選、運單輸入、預覽及一次修訂；伺服器專用交付修訂驗證每張訂單每款貨品的異動及逐筆結餘，支援同 SKU 多單、不改帳簿、拒混合操作。JS 合成測試與語法通過；新增 Python／Chromium 回歸待 CI。未完成 Passkey、所有角色真機及正式放行；不部署。

- 第一批 4c84863 完整 CI 49317906177 及安全掃描 49317906402 已通過；第二批 53a4214 CI 49318586600 的 Python 221 項已執行，Chromium 於 MFA 設定入口失敗（設定重構多餘一元 + 導致按鈕消失），本輪已修正並增加舊表單覆寫防護。完整新提交仍待 CI，不將先前失敗標為成功。

- Merchant Experience Refinement 第三批：普通未收款訂單可修改數量、加入／更換規格及運費；保留原貨品成交價、新貨品以鎖內商品價計算，伺服器驗證原始快照、只增修訂紀錄、可售及金流閘門。已收款、折扣、預訂及逾期單禁止使用此路徑。JS 合成測試與語法通過，新增 Python 和 Chromium 回歸待 exact-commit CI；不改正式環境、收費或旗標。

- Merchant Experience Refinement 第二批：收支及營運報表支援自訂日期範圍（包含首尾日、香港日期），渠道／進階分析及 CSV 同步；批量改價保留成交快照；客戶檔案可在無未完成訂單時明確清除及封存，原單及備份另行清理。設定分拆帳戶安全及訂閱用量；寄件確認顯示本單地址。前端合成測試及語法通過，完整 CI 待核對。仍欠數量／規格改單、批量交付、完整 Passkey、實機及正式放行；不變更收費或部署。

- 基準 d089578：安全掃描通過，CI 49316494430 的 Python 217 項已執行，Chromium 因新測試 filter:all 同時匹配統計卡及篩選按鈕而失敗；本輪限定 .filters 選擇器並重跑，未將測試失敗標為成功。更早 ca5ee8c 完整 CI 49315243499 已通過。

- Merchant Experience Refinement 第一批：待交付訂單可獨立更正收件人／電話／地址，伺服器鎖內核對原因、欄位及只增紀錄，不重寫金額、貨品、帳簿或客戶檔案；不保留舊私隱值。新增搜尋結果批量上下架、店主客戶 CSV、購物籃下架／缺貨提示與提交閘門、較清晰衝突提示。JS 獨立合成測試及語法通過，完整 CI 待核對。未完成改單數量／規格／運費、批量寄件、任意日期報表、CRM 清理、設定重整、Passkey 和真機；不部署、不變更旗標。

- 商戶試用回饋：庫存「全部款式」含已下架，另設上架中／已下架；快速開單只顯示上架。客戶清單直接修改；未連結舊訂單可明確建立一個新客戶檔案並連結原單，禁止自動合併、改寫交易快照或重新指派既有客戶。示範店支援 CRM（只限記憶體），正式旗標仍保留；如未開啟需由部署者設定 TALLY_CUSTOMERS=1。新增回歸，完整 CI 待核對；不部署。

- 店務審查接續：`c86ce56` Static Security Checks 49314351310 已通過，完整 CI 49314352226 仍待完成。修正開單由新客戶切換散客／其他客戶時殘留名稱、地址及新客資料的風險；自動帶入值會隨新客資料更新，但已獨立修改的寄件欄不強制覆寫。商品 CSV 增加可選上架狀態，預覽顯示上下架變更，舊格式及不對應欄位保留原狀。新增回歸；本次完整 CI 待確認。Passkey 尚未實作，正式功能旗標及帳戶安全不變。

- 店務流程回歸接續：`f319f3f` 安全掃描通過、完整 CI 在 Chromium 失敗（結帳表單 querySelector 誤用）；`10fc403` 安全掃描通過、34 組核心 JS 通過，商戶 UI 測試仍按舊商品分頁尋找新增貨品而失敗。本次修正實際結帳錯誤及分頁回歸，補完整客戶修改、新客戶開單、上下架及帳戶電郵權限測試。本機開發啟用 CRM，不改正式旗標；店舖帳戶密碼、MFA、重設與工作空間明確綁定，員工仍各自登入。Passkey 仍未實作。完整 CI 待新 commit 確認。

- 店務流程審查增量：快速開單及庫存管理分頁（沿用同一庫存、購物籃和權限）；下架保留歷史和實物庫存，禁止新單及新預訂批次；商品搜尋涵蓋貨號／條碼，寄件搜尋加入收件人及電話；備貨清單改自然用語；新註冊單一店舖帳戶電郵，安全設定集中現有 MFA、改密碼及電郵重設。既有公開聯絡資料不刪除、不複製成登入電郵；員工權限及多店身分模型不改，Passkey 尚未實作，須另做 WebAuthn 安全驗收。新增回歸及完整 Actions 待確認。

- CRM 完整檔案增量：基準 `52ee3c7` CI 49308990583 成功（214 Python、1 跳過；全 P2 Chromium 及隔離加密還原通過），Bandit 49308989556 因測試固定表名 SQL 字串拼接失敗；本次改固定查詢，不停用掃描。CRM 加入相容舊資料的常用收件人、地址、搜尋下拉選客、開單同時建立及寄件資料帶入；歷史快照、店舖隔離及旗標不變。新增測試待 exact-commit CI；不部署。

- 已核對 `4d65986` 完整 CI 49298333163、安全 49298333074 成功；Python 214（213 通過、1 PostgreSQL 跳過 SQLite-only 遷移）、JS 33 組及商戶／規格測試、Chromium、雙平台 launcher、Compose/Caddy/Docker、隔離備份及 dependency audit 均成功。新增獨立 all-P2 loopback Chromium、公開查單新狀態及跨功能加密備份實際還原，待此提交 Actions；不改正式旗標或部署。

- P2 整合：公開查單加入預訂分配數及預計到貨日（不披露批次或客戶 ID）。新增合成 SQLite WSGI 跨功能回歸，涵蓋 CRM、折扣、預訂、訂金尾數、拒重複參考、到貨分配、唯讀隔離、交付、部分退款、全退及退貨；測試已提交，待 exact-commit CI。

- 修正 CI 合作碼測試匯入路徑；檢查訊息類別時修正前次提交的集合替換錯誤，訂單狀態集合保持原七種，新增類別僅屬訊息範本。完整新 SHA CI 待確認。

- P2-10：訂金、尾數、部分退款、預訂確認、已分配齊全／等待到貨加入自訂純文字範本及狀態閘門；新增實收、退款、待收、分配、預計到貨及批次變數。已收清但未到齊預訂不發自取通知，仍只覆核複製、不自動發送。JS 語法通過，待完整 CI 及專項流程驗收。

- P2-08／09：進階分析及 CSV，實收、退款、淨收、手動收支、貨品收入、減免、已知成本、待收尾數、穩定客戶 ID 月內回購、SKU 銷量及批次累計；渠道增加尾數、淨收、減免、預訂。未分攤部分退款或未知成本不顯示虛假毛利。語法通過、測試待 CI；未提供任意日期範圍或退款分攤。

- P2-07 前端：公開註冊選填合作碼、平台試用邀請頁的活動建立／停用／名額／轉化及人工核對付費；全程不變更權益。JS 語法檢查通過，完整 API／瀏覽器驗收待 CI。

- P2-07 後端：獨立 SQLite 合作活動、原子名額、有效期、註冊／驗證／試用／人工付費轉化及審計；僅公開註冊且無任何授權或價格優惠。刪店移除明細但保留匿名累計名額。旗標預設關閉；測試待 CI，管理及註冊介面下一提交。

- P2-04 第二增量：批次工作台建立、開單（單 SKU）、香港時間截單、部分到貨、分配、延期及完成；現貨只隨實際到貨增減，待分配不可售，未分配齊全不可交付。預訂單沿用折扣、CRM、渠道、訂金及尾數；缺貨可在原單全退／取消，未支援單內減量取消。獨立 JS 合成分配及語法 PASS，新增回歸待 CI。旗標預設關閉；公開查單專項預訂狀態、整合報表、部分取消及備份驗收尚欠。

- P2-04 第一增量：單 SKU 預訂批次及正式預訂單模型，伺服器截單時間、容量、實際收貨、分配、到貨待分配保留及交付閘門。未到貨數不加入現貨；到貨增加現貨須鎖內有相符庫存異動；未完成分配不可交付。沿用付款、折扣及 CRM 驗證。TALLY_PREORDERS=0，尚欠商戶 UI、取消不足量及報表、專項 API／備份回歸；新增單元測試待 CI。

- P2-01 CRM 第二增量：商戶可新增、修改、搜尋、封存、開單選客或快速建立新客，查看歷史訂單、實收及待交付；同名不合併，舊單身份未確認，訂單去識別移除連結。獨立 JS 同名情景及語法 PASS；新增回歸待 CI。TALLY_CUSTOMERS=0，客戶專項匯出、私隱清理、回購分析及真機驗收尚欠。

- P2-01 CRM 第一增量：新增店舖文件可選 customers，獨立穩定 ID、店舖 ID、名稱、IG、電話、電郵、備註、時間及封存。新訂單鎖內核對身份；同名不合併，歷史身份不回填。唯讀仍只獲商品投影；店主及編輯可操作。TALLY_CUSTOMERS=0；未完成前端及專項 API 驗收，新增 Python 測試待 CI。

- P2-03 第二增量：待付款單可登記訂金／尾數、交付後部分退款及全退，交付前只可全退；付款事件不自動入庫。新增付款歷史、參考編號、交易日期、工作台尾數、公開查單、現金 CSV、尾數提醒及跨月渠道／營運報表。未分攤部分退款的毛利標示未知；現金跟隨各事件日期，商品收入暫按最後收款日期。新訊息暫用系統範本。保留現有全額付款路線；首次事件只能無關聯款項待付款單。獨立 JS 合成流程及語法 PASS，完整 CI、付款更正、部分退貨及遷移／還原驗收尚欠。旗標預設關閉。

- P2-03 第一增量：沿用不可修改的關聯 cashbook rows，新增 paymentVersion=1 及 paymentEvent/reference。只准無歷史收款的待付款單首次加入，鎖內驗證每次最多一筆事件、不同付款方式、總收款上限、重複參考編號、尾數收清才交付、交付後部分退款及未收清全退取消。舊紀錄不合成或重寫。TALLY_ORDER_PAYMENTS 預設關閉；尚欠商戶 UI、付款更正、部分退貨、報表及備份還原；未可啟用。新增純函數測試尚未在本地執行，待 exact-commit CI。
- 基準 `b95cce4` 的 CI 49293294374 及 Static Security 49293294391 均已核對成功，包含折扣專項 Chromium 七個寬度。折扣快照專項還原及真機未驗收。

- P2-02 專項 Chromium：只於 loopback 合成環境開折扣旗標；新增實際開單百分比及指定單價、缺原因拒絕、七種 viewport 無橫向溢出、成交快照、實收及全額退款對帳。已做測試腳本語法檢查，完整 Chromium 尚待 exact-commit CI，不表示已通過。

- P2-02 第三增量：商戶開單加入預設關閉的折扣／指定成交單價及原因、即時計算、訂單成交明細、CSV 與月報原價減免。JS 使用 BigInt 與 Python 同捨入／分攤規則；原價及成本仍由伺服器鎖內驗證。全額收款／退款沿用成交總額。新增 JS 回歸；獨立 V8 三個計算情景與完整 JS 語法檢查 PASS，未在本機執行完整 repo 或手機驗收。兩份生成 HTML 先與舊版逐字核對後按 generator 重建。旗標保持 0，待 exact-commit CI、折扣開單瀏覽器與備份還原驗收，不可正式啟用。

- P2-02 第二增量：版本 1 `pricing` 快照保留原價、指定單價、分攤、運費、原因及總額；鎖內以舊 revision 商品原價與成本驗證新單，拒絕同批改價偽造原價及改寫歷史。`TALLY_ORDER_DISCOUNTS=0` 預設關閉新折扣單；已有折扣單可繼續既有全額付款／退款。公開查單只顯示價格及運費，不公開成本或原因。新增 2 組獨立快照測試（提取函數 PASS）及 WSGI 回歸（CI 待驗）。商戶開單 UI、CSV 及前端同算法未接入，禁止在正式環境啟用旗標；有新快照的資料不可假定舊版能讀寫。部分付款仍未完成。

- P2-02 接續（基準 `390268f07eed2efd831e690adf3b0d8a3bd6aec0`）：已核對基準 CI 49285884760、安全 49285884698 均成功。加入預設關閉的 `TALLY_ORDER_PRICING_PREVIEW` 及 `POST /api/shop/order-quote`，從當前登入店舖的商品原價重算，不接受客戶端原價或總額；核對資料版本、已驗證帳戶、角色及有效授權。預覽不寫訂單、庫存或帳簿，不保證庫存。新增 4 個獨立合成 Python 測試，本地以提取的定價函數及新 helper 通過；完整 API/CI 未在本地執行，待 exact-commit Actions 核對。市場研究 06、07、12 已讀取。下一步：鎖內成交快照、原因、JS BigInt 同規則及前端／公開查單／CSV／財務整合；其後部分付款。維持 NO-GO；不啟用新旗標、不改正式定價。

- 先看 [商業開發追蹤](docs/COMMERCIAL_DEVELOPMENT_TRACKER.md)、[測試證據](docs/TEST_REPORT.md) 及 [放行條件](docs/V1_RELEASE_ACCEPTANCE.md)。本輪從已核對 GitHub `main` 的 `569a959` 開始。固定 60 日試用範本、現行授權、人工續期、Stripe 關閉及 SQLite 架構。
- 本輪處理正式管理員具名 MFA 閘門、API 錯誤最少披露、受鎖定的全額退款實收核對、退貨入庫證據、隔離備份驗證、Compose 啟動檢查、手機購物籃數量及訊息預覽。歷史單保留，現有文件格式不變。詳見 [遷移](docs/MIGRATION.md) 及 [回退](docs/ROLLBACK.md)。
- 第二批加入 CSV 庫存覆蓋／加貨、兩店權限回歸、成本未知提示及自訂訂單範本。自訂範本依 `TALLY_CUSTOM_ORDER_MESSAGES` 控制，預設關閉。合成測試可開啟，待營運驗收才可供正式商戶使用。
- 渠道程式支援開單、歷史快照、搜尋、月報和 CSV，依 `TALLY_SALES_CHANNELS` 控制並預設關閉。啟用前核對不同角色及舊單；部分付款推出時重新核對渠道月報的營業額、實收及退款。
- 交易完整性接續：由已 Push 的渠道提交 `8cfa232` 開始。現行全額付款模式拒絕為已有任何關聯款項的舊待付款／留貨訂單再加全額收入（即使舊收入與退款淨額為零）；已有退款的舊單也不得再走全額退款流程，即使餘額恰好等於應收。原帳簿及無關修改不受影響。新增 ledger 回歸；僅合成 guard 邏輯 7 個情景於本機獨立驗證，完整 Repository 測試待本次 exact-commit Actions；未完成訂金／部分退款或資料遷移。渠道功能旗標仍關閉。
- 收款／退款前端接續：商戶在看到「請先自行收款／退款」指示之前，如舊單已有關聯收支或曾退款，先顯示帳簿核對提示；核心交易亦拒絕，不修改訂單、款項或庫存。兩份 HTML 按 canonical generator 的文字替換重建，修改前逐字核對基準生成結果。新增 JS 核心及介面回歸；已執行精確提取的前端 guard 8 個合成情景，完整 JS/Chromium/Python 測試待本次 Actions。尚未推出部分付款功能。
- 折扣數學基礎：新增 `server/order_pricing.py` 純函數，整數分、百分比 basis points、固定折扣、自訂單價、運費分開、最大餘數分攤及累計件數退款分攤。Linux Python 獨立套件 8 個測試通過，含遍歷細額分攤及退款。測試初次高額 fixture 超原價總上限，修正測試金額後重跑全部通過；未改上限。此函數尚未接入 API 或商戶介面，不代表折扣、部分退款功能已完成。下一輪將同一算法接入 JS、以 gated 訂單快照驗證及保存原因，再驗收公開查單、CSV、歷史毛利及部分付款整合。舊資料無須遷移、無新正式配置。
- **NO-GO。** 新 CRM、歷史折扣分攤、部分付款事件、預訂批次、來源及渠道等仍待完整實作。下一輪先收束兩店權限與歷史帳簿測試，以舊版合成 SQLite 建立相容付款事件及折扣快照驗收，再串連預訂和報表。正式環境、真機及商戶驗收由 Kyle 核准。

Updated 2026-12-14. Canonical branch: main. Repository: Kylekk29/Tallymint.
This launcher naming update started from main at 4081327aa110b86231d655defd818d08a1907cb4. Always fetch current main and current Actions results; this snapshot is not a substitute for live verification.

## Market-validated commercial release — 2026-12-14

- Baseline main `fcbc9d9d26f4b9a70d8a5b5c760ed568957b7ef1`; market research: [decision summary](https://drive.google.com/file/d/1A6V8hwzYBns5PeMhNFgVnJIKvQ4ibhtV/view). No confirmed pilot or paying merchant. Target 3 participating shops, 2 repeat users, 1 paid shop. Prioritize shared limited-stock IG/WhatsApp/market sellers, not a new storefront.
- Original CI [49228032135](https://github.com/Kylekk29/Tallymint/actions/runs/49228032135): 22 JS groups passed, 170 Python tests (169 passed, 1 skipped), Chromium and Windows launcher build passed, both local launcher platforms passed. Compose failed because its CI fixture omitted TALLY_MFA_KEY; Caddy, image build, dependency audit and release packaging were skipped. Static security [49228032095](https://github.com/Kylekk29/Tallymint/actions/runs/49228032095) passed.
- CI fix `37aa48b5f6d2e2d3fd9f4a3917c93d3c21025c45`: generate independent ephemeral 32-byte base64 MFA and backup fixtures and a random admin token only in CI; validate base and optional Caddy Compose configurations; explicitly assert missing MFA fails. Production mandatory MFA and validation untouched. [CI 49262049031](https://github.com/Kylekk29/Tallymint/actions/runs/49262049031) was in progress at this record; static security [49262048929](https://github.com/Kylekk29/Tallymint/actions/runs/49262048929) passed.
- Merchant UI `721e31d39dd88f7194ed68100534b720f483226b`: label grouping no longer implies verified customer identity; order search also matches existing recipient name and phone; no new PII fields, customer merge or schema changes. /demo adds a reproducible last-unit SKU and paid pending-shipment example. Regenerated embedded client assets with the existing generator's substitutions, verified exact baseline output before edits; CI must verify generated assets and new JS regression. [CI 49262455934](https://github.com/Kylekk29/Tallymint/actions/runs/49262455934) and [security 49262455647](https://github.com/Kylekk29/Tallymint/actions/runs/49262455647) were in progress at this record. Do not infer success before checking the exact latest main runs.
- [PILOT.md](PILOT.md) now includes the 60-second synthetic demo, target metrics and release gates. Existing API, JS and Chromium coverage includes concurrent last-unit allocation, response loss/reload, server-time expiry, returns, account and tenant isolation, role controls and encrypted backup/restore. This is code-level evidence, not staging, real-phone or independent off-site recovery acceptance.
- Freeze architecture and billing: HTML/CSS/JS, WSGI/Gunicorn, SQLite, Compose + host Nginx, Web/PWA, Windows launcher and python main.py. Preserve 60-day template, existing entitlements and manual renewals; Stripe remains disabled. 14-day trial and prices remain unapproved. No deployment, DNS, outreach, charging or advertising performed.
- **NO-GO for real merchant data** until Kyle confirms live HTTPS, real SMTP delivery/verification/reset, admin MFA, scoped access and transaction acceptance, encrypted off-site backup plus isolated restore, export, iPhone/Android merchant acceptance, monitoring/alerts and privacy/terms/support details. Follow docs/VPS.md; preserve .env, original keys, data volume and project name. Never use down -v; reconcile any transactions after a rollback snapshot before restoring it.

- Follow-up: [CI 49262049031](https://github.com/Kylekk29/Tallymint/actions/runs/49262049031) completed: JS/Python/Chromium/Windows build and both local launchers passed, including both Compose configurations and the missing-MFA negative check. Caddy failed before validation because baseline removed the tracked Caddyfile while optional compose.caddy.yaml still mounted it; image/audit/packaging skipped. Restore the previous tracked Caddyfile unchanged, explicitly check that it exists before a read-only bind mount. Default VPS remains host Nginx, not Caddy. New run must be verified; this fix is not deployment. At the time of this note, [UI CI 49262455934](https://github.com/Kylekk29/Tallymint/actions/runs/49262455934) had passed generated-bundle checks, JS (including new demo/search tests), Python and both local launchers; Chromium and later steps not yet completed. UI static security passed.

## Inventory UX follow-up — 2026-12-14

- Verified release evidence for code commit `5a8a32f8310e7437218e401c91bf8224b19ef29e`: [CI 49265368201](https://github.com/Kylekk29/Tallymint/actions/runs/49265368201) and [static security 49265368124](https://github.com/Kylekk29/Tallymint/actions/runs/49265368124) completed successfully. All named build, JS/Python, Chromium, both launcher, Compose (including missing-MFA rejection), Caddy, Docker image, dependency audit and source/launcher packaging steps succeeded. This verification is of completed GitHub job/step results, not a fresh local test run; individual test skips are not inferred from job success. The subsequent handoff-only change requires its own CI status check. No change to application code, price, entitlement, secrets or deployment. Real merchant data remains NO-GO pending the staging and operational gates in PILOT.md and docs/VPS.md.

- Baseline main `6bb867aaa54e38a44c227a036e865561a93a098a`: full CI 49262844639 and static security 49262844633 passed. No deployment performed.
- Inventory list shows thumbnail, variant and sale price beside available/reserved/physical quantities; narrow mobile layout stacks the counts. The existing private image access path is reused. Photo grid keeps a selected fifth or later variant visible and offers an explicit all-variants button. Search matches variant labels and values, and a reset control is available to owners and viewers. Viewer mutation controls remain hidden and permission checks unchanged.
- Allow decrementing an oversized draft even when available stock is already lower; additions remain bounded by current availability and order validation remains authoritative. No schema, billing, security or deployment changes. Added merchant UI regression cases and regenerated the two client HTML bundles using the canonical substitutions after byte-for-byte baseline comparison. Follow-up fixes the new test price expectation to match the existing HK$128 formatter and adds a real Chromium 320px stock list/search/reset and overflow check. Check exact-commit CI before declaring tests passed; no physical device, staging or live merchant acceptance performed in this increment.

## VPS release update — 2026-12-14

The current local release targets `tallymint.shop` and a single Linux VPS. Host Nginx terminates HTTPS and forwards to Compose on `127.0.0.1:5555`. The template enables public managed registration and a 60-day trial. The shop name generates a unique URL under the database writer lock. Matching display names are allowed. Non-Latin or otherwise unsuitable URL names receive a generated identifier. Existing URLs and deadlines remain stable. Stripe is disabled in the template.

- [Merchant guide](docs/MERCHANT-GUIDE.md), [email guide](docs/EMAIL-GUIDE.html) and [VPS runbook](docs/VPS.md) are the current operator and onboarding references.
- Registration returns the account even when SMTP fails after creation, with a delivery flag for the retry UI. Verification and password reset use one-time links. A failed resend preserves a previously working link. The UI handles links opened in the current tab. SMTP uses certificate validation and supports an optional Reply-To address. Promotional and product-update preferences are saved independently and default to off.
- Latest local Python run completed 170 tests with 115 passing and 55 skipped, including SQLite concurrent allocation. PostgreSQL integration requires a disposable database. The latest browser observation confirmed registration without a URL field, redirect to `/shop/browser-shop` and email verification. The previous full browser run passed 35 checks before automatic URL allocation. Local SMTP handoff and encrypted backup and restore were exercised separately.
- Production status at handoff. The app was not deployed to the VPS. The last public DNS lookup returned NXDOMAIN for `tallymint.shop`. The VPS inspection found Nginx and Docker but no Docker Compose v2. The mail provider and plan, real delivery, public HTTPS and isolated off-site recovery still need acceptance. Public terms and privacy pages remain pilot drafts. Confirm the support address before publishing a replacement.
- Older dated sections below record individual increments. They should not be used to infer current feature defaults, test counts or deployed state.

## Current product decision — sales-first MVP (2026-12-14)

- Product owner prioritizes first customers and revenue over endless technical modernization. This section supersedes older speculative architecture roadmaps and feature wishlists. Keep the existing HTML/CSS/JavaScript client, Python WSGI/Gunicorn, single-node SQLite, hosted web/PWA and Windows launcher. No Vue/React, FastAPI migration, native app rewrite, microservices, or PostgreSQL production migration merely for modernization. PR #16 is deferred and closed without merge; preserve its branch and history. Independently justified security fixes can be reviewed separately.
- Focus the initial pilot on independent Hong Kong Instagram shops. First recruit/demo with fictional records; measure onboarding success, actual merchant task completion, repeated use, willingness to pay and conversion. Offer manual payment/entitlement management only when owner authorizes real billing and deployment. Avoid promises of prices, capabilities, savings or availability not yet validated.
- Before accepting real merchant data: verify an isolated deployment and HTTPS/SMTP, encrypted off-server backups and a witnessed restoration drill, access controls/tenant isolation, critical order/payment/stock recovery flows, export and account recovery, and practical capacity limits. Resolve launch-blocking P0s and material privacy/security defects; don't treat passing CI as a security certification. Keep pre-release access limited during acceptance. The template enables public signup for the launch and keeps Stripe disabled.
- For initial SQLite pilot use one app deployment with persistent storage, bounded workload and monitored DB lock latency, error rates, disk usage and backup age. Reassess PostgreSQL only when measured concurrency, capacity, recovery or business requirements justify migration. Preserve all merchant data and historical transactions.
- Prioritize fixes only if they unblock a merchant sale, prevent material operational/security/data loss, or are evidenced by pilot feedback. Suggested business targets (not achieved): 10 interested merchants, 3 active pilot shops and 1 paying shop. Next: synthetic demo, onboarding checklist, small-shop feedback and verified deployment readiness. No actual outreach, deployment or payments performed in this update.

## Development entry point cleanup — 2026-12-14

- Main 4081327 passed full CI 49208555516 and static security 49208555544 (P0/P1 final merge). Rename canonical asset generator to build_frontend.py and development runtime to server/development.py. main.py calls named functions directly, no runpy or working-directory mutation. Normal launch regenerates assets from repository-relative paths; help, invalid arguments and password reset do not build. Retain old build.py and server/preview.py as compatibility shims. Production Dockerfile builds assets then runs the existing Gunicorn WSGI API behind Caddy; no API, schema, billing or security-policy changes.
- Tests: updated development origin/TLS, compatibility imports, no build for help/invalid port, browser harness import and local launch from a different working directory. CI verifies canonical and compatibility generators produce tracked identical artifacts. Exact PR #15 head 7e5746a passed full CI 49214789652 and static security 49214789503; merged into main e8eff3b.
- Prior final branch 7075008 passed full CI 49208187724 and static security 49208187702; 22 JS groups and 140 Python tests, including SQLite/PostgreSQL expiry/returns and actual Chromium response loss. PR #14 merged into 4081327. No production deployment; PostgreSQL still experimental, broader recovery and commercial acceptance remain open.

## P1 independent linked returns — 2026-12-14
- Refund and later physical return are separate operations. After full refund, the order detail shows per-SKU returned and remaining quantities, and permits a later partial or complete return of sellable goods. Each return is an immutable stock movement linked to the original order ID; it does not alter cashbook, payment or refund. Preserve existing immediate refund/restock path.
- Both client and locked server validate original delivery evidence and historical return quantities. Cumulative returned quantity cannot exceed original delivered quantity; a repeated or concurrent stale return cannot create extra stock. Unshipped or unverifiable legacy orders fail closed, require manual review. No schema migration or rewriting old orders. Not a physical-unit serial tracker: merchant confirms goods actually received.
- Added JS lifecycle, Python ledger, two-session concurrent return API case (also PostgreSQL), and Chromium refund then later receipt test. Initial CI 49207655503 failed only at cross-VM array prototype comparison in new JS test; use existing structural equality helper to assert every cashbook field unchanged. Corrected CI 49207863230 passed. Expiry-only commit e7b68b8 passed full CI 49207428716 and static security 49207428606. Compose expiry worker health check disabled because it is not an HTTP server.
- P0 exact c426cf6 full CI 49207044381 and security 49207044344 passed; PR #13 merged as d6e0766. Logs confirm HK$1 real response-drop/reload and SQLite/PostgreSQL barrier concurrency.

## P1 reservation deadline authority — 2026-12-14
- Managed reservation expiry now uses server time under the existing write transaction. GET/login, public tracking and PUT normalize overdue holds, increment revision once when necessary, update existing public projections without recreating revoked links, never change cash or physical inventory. Expired PUT returns a canonical conflict; new reservations cannot be created already overdue. Legacy encrypted shops remain client-expired only.
- Dedicated Compose expiry service scans shop slugs in bounded batches, rechecks each due shop under the writer lock, repeats every 30 seconds; on-demand API checks remain authoritative if worker is delayed or stopped. No schema changes. Full-document scans need scale testing before production; offline browsers can still display stale data until sync. Local launcher does not run the separate worker, but API enforces expiry.
- Added time-controlled API tests for public-only expiry, idle sweep, repeated sweep and stale conversion; inherited by PostgreSQL CI. Exact expiry CI 49207428716 passed; independent returns subsequently implemented and verified.

## P0 uncertain write recovery — 2026-12-14
- Baseline main 2201b2c after PR #12 exact 2a047f9 passed CI 49198736824 and static security 49198736802. User reproduced duplicate order and income after response loss. Freeze each snapshot PUT and UUID; same form can resume its own intent, not run the mutation again. Reconcile receipt first, resend exact body only if unknown, reload latest snapshot after receipt recovery. Other edits must resolve pending operation. Only opaque ID/time/new order ID retained in sessionStorage; request/customer data stay in memory. On reload, explicit reconciliation can atomically fence an uncommitted ID; committed receipt is never cancelled. 24h automatic recovery window within existing 30d receipt retention. Closing/clearing the tab's storage or using a different device is not globally deduplicated. Legacy encrypted format retained.
- New authenticated shop reconcile endpoint uses existing writer transaction and receipt table, rejects unauthorized access, supports editor workspace and direct staff access. No schema change. Tests include committed receipt, fenced delayed request and frontend loss after commit. Initial CI 49206794410 failed the mock GET default in the new client test (static security passed). Corrected the mock and protect acknowledged commits when subsequent reads fail. Added HTTPS Chromium response-drop after actual HK$1 commit, same-form retry and reload recovery, plus barrier-synchronized direct-paid vs hold API test inherited by real PostgreSQL suite. Exact revised CI 49207044381 passed; PR #13 merged. Server expiry and independent returns subsequently implemented and verified.
- No live data, billing or deployment.

## UI/UX audit increment — 2026-12-14

- PR #11 merged at c5bc4d8 after exact head c8dfc73 passed full CI 49195243211 and static security 49195243131. Audit reviewed 14 synthetic browser screenshots from that run, plus current source of all eight merchant pages, admin, landing and public tracking.
- Fix task-first overview hierarchy, responsive cash tiles, full-row actionable tasks, consistent order badges, search/filter retention and counts, visible unfinished cart, in-memory checkout back-navigation (payment must be reconfirmed), viewer-only navigation and corrected role descriptions, modal focus/error and single submission guard, admin navigation focus/errors, current landing direct-order wording and removal of speculative public prices.
- Add browser audit for all eight merchant views at 320, 390, 820 and 1366 CSS px, screenshots at 390/1366, search/filter and checkout back tests, viewer and admin navigation checks. Local baseline 21 JS groups, merchant UI and specs passed from verified CI artifact before edits. First audit commit c24308b passed full CI 49197984029 and static security 49197984013. Chromium all 32 page/viewport checks passed; reviewed eight updated mobile screenshots. Follow-up strengthens focus outline contrast and adds computed-style assertions; Initial contrast follow-up CI 49198499841 failed because test focused from pointer modality; corrected to keyboard Tab and explicit :focus-visible/outline assertions. Corrected follow-up CI 49198736824 passed; PR #12 merged.
- Detailed evidence and remaining risks in docs/UI_UX_AUDIT.md. No production deployment or pricing change. Outstanding server expiry, independent return, recovery, full WCAG testing, Safari/physical devices and real merchant acceptance remain open.

## P1 CSV import increment — 2026-12-14

- PR #9 viewer privacy merged at b973310; PR #10 direct orders merged at 1cca80b. Exact direct-sales head a5aa7d7 passed full CI (49194180831) and static security (49194180785).
- Existing CSV import supports custom column mapping, row-level new/update/duplicate/error preview and before/after values. No mutation before confirmation; any duplicate/error blocks the whole import. Preserve existing photos and unmapped optional fields. Revision conflicts reject rather than automatically rebase.
- Added 20-row JS and Chromium fixtures. New branch CI pending; do not claim pass until verified. Updated pilot and privacy wording. No live deployment.
- Workbench now links today’s income, expenses, net cash and new orders to detail lists; urgent and overdue holds open matching queues. Added Chromium drill-down assertions. Mapping requires complete variant pairs; mapped variant groups replace existing variants after preview, while completely unmapped variant fields remain intact.
- Remaining: expiry release without online editor, independent post-refund return, full role/device acceptance and recovery drill.

## P0 direct sales increment — 2026-12-14

- Add explicit direct-order origin and unpaid formal-order lifecycle; existing orders are not rewritten. New direct orders do not require reservation expiry. An existing hold can convert to unpaid under the same ID/serial; confirming payment also converts it. New paid-and-collected direct pickup records income and stock movement in the same validated snapshot. Server validates line prices, allocations, cash deltas, movement history and allowed state transitions against locked previous revision. Hold and unpaid each allocate stock only once; delivery deducts physical stock; cancellation releases allocation; a refund without return does not add stock.
- UI separates direct checkout and reservation checkout, shows payment and delivery labels, and supports workbench payment follow-up. Public tracking understands unpaid orders. Existing state values and exports remain compatible; new unpaid state is additive. Legacy encrypted clients remain outside server inspection.
- Added direct lifecycle JS and Python ledger tests plus Chromium direct-vs-hold final unit and workbench payment/pickup test. CI pending; do not claim verified until exact head checks complete.
- Remaining P0: expiry release while no owner is online (currently conservative, expires on next editor sync with server deadline check), independent post-refund return, broader full mobile/desktop workflow and recovery drill. P1 CSV mapping and workbench improvements follow.

## P0 viewer privacy increment — 2026-12-14

- PR #8 merged as 464f79f after exact branch commit 2e47688 passed both CI runs. This increment uses that main HEAD.
- Viewer role now receives only an allowlisted inventory projection from both staff login and shop GET (including cross-workspace viewers), with server-computed reserved counts. No costs, suppliers, contact details, orders, payment instructions or cash movements. Private image GET limited to currently referenced product photos; image usage denied. Owner and editor documents unchanged. Viewer UI starts at inventory, permits stock search and own account settings, blocks reports/exports; role changes replace the document even at unchanged revision and discard in-memory pending data. Previously downloaded data cannot be recalled. Editor remains a trusted broad operational role.
- Added direct staff and workspace API assertions, UI dispatch guards and mobile Chromium viewer projection checks. New CI pending; no physical device or production verification claimed. Direct orders/reservation conversion, expiry and stock contention remain the next P0; P1 import and workbench follow.
- No schema migration, production settings, billing, credentials or merchant records changed.

## P0 verification increment — 2026-12-14 (HKT)

- Baseline inspected: main 48743085930d9437374d9b5f3ac226eb3f170bfe. Actions 49135549289 passed build, API, Chromium and launcher checks; security lint 49135549269 failed B608 in migrate_postgres.py. The flagged table names were fixed constants, not request data.
- Reproduced with the actual client update/rebase function and a mocked 409 response: second device's draft TM-00001 was committed as TM-00002, but checkout/arrival-waitlist confirmation displayed the draft number. Fix 4194149 resolves the committed order by stable ID. Both generated bundles match locally built blob hashes. Existing 19 JS groups, merchant UI (including new regression) and specs passed locally. Added desktop/mobile two-context browser case for concurrent hold serials and the last available unit. PR #8: exact commit 06b186b CI 49140034635 passed build, JS and Python API (including PostgreSQL) and both launcher jobs; static security 49140034671 passed. Chromium reached both committed serial assertions and then timed out on the mobile shop-name reload selector. ba941ea replaces that wait with the existing visible overview heading. Full browser run on the revised commit remains pending; do not merge until green.
- Replaced the migration guard's interpolated SQL with fixed statements, preserving refusal to migrate nonempty unsupported identity, admin and staff tables. New regression checks all three empty/nonempty cases. Local migration tests: 4 passed, 1 PostgreSQL test skipped. Existing ledger tests: 5 passed. Local SQLite tests used a test-only fail-closed import adapter for unavailable psycopg; no PostgreSQL connection was simulated or claimed. No dependency changes or adapter committed.
- Local full Chromium flow was attempted; loopback health returned 200 but browser navigation was blocked by environment administrator policy. No physical-device tests, full CSV-to-report walkthrough, click counts, or new CI pass claimed. No production data, domain, billing or DM changes.
- Additional disposable SQLite WSGI API exercise (two independent owner sessions, staff, other shop): concurrent holds for all remaining units returned 200/409, retry exceeding stock 400; duplicate payment operation returned original success without a second income row; pickup reduced stock to zero; refund without return kept stock zero. New direct-paid order rejected 400. Viewer write and cross-shop access rejected 401; viewer GET returned full cost, customer and cash history, confirming the privacy blocker. This is an ad hoc API exercise, not a full browser walkthrough. Local staff suite also passed 5 tests.
- Open P0: direct orders still require hold; implement explicit direct unpaid/paid and independent reservation conversion, separate payment/delivery, atomic last-unit contention, cancellation/refund/expiry rules on locked server state, with old snapshot compatibility. Viewer responses still expose costs, customers and payment instructions; implement least-privilege server projections and consistent UI/export gates. Do not claim safe merchant onboarding. Next: check exact branch CI and merge only if successful and main has not diverged. Then implement direct-order domain increment; test both SQLite and PostgreSQL where supported, concurrent browser workflows and legacy history. P1 CSV column mapping/preview and daily workbench follow.

## 2026-12-14 handoff

These notes supersede older progress entries below. The target is a general small-shop app. Keep everyday screens simple, use the illustrated storefront style and show identifiers only when useful. The customer-facing app uses Hong Kong Traditional Chinese. Legal pages use formal English.

- A product needs no preset colour or size. Up to six labelled values describe one variant. Preserve existing colour and size fields for historical orders and CSV compatibility. Advanced settings retain editable merchant codes and reorder controls. Automatic codes remain in exports.
- Payments, refunds and shipping are recorded by the merchant after the real action. Tallymint does not move funds, verify bank deposits or book deliveries. Retain the distinction between dispatched and collected orders. Public tracking links are bearer links.
- SQLite staff access lives in server/staff.py. A verified owner creates a username and password under 設定 → 新增員工. The full login combines the stable shop slug, underscore and suffix. Login ignores case. No separate shop or email is needed. Viewer is the default. Both roles can read costs, customer data and payment instructions. Editor can update operational records. Pausing, removing and resetting revoke sessions. Restored staff start paused. Separate cross-shop access remains in server/workspaces.py.
- Merchant owners and named platform administrators can enrol with an authenticator QR code generated locally in web/totp.js or use manual entry. Direct staff accounts do not yet have MFA. Admin recovery removes all named administrators and invitations. Protect the separate MFA key and rehearse recovery before any deployment.
- English /privacy and /terms name Kyle Huang and info@tallymint.store. The signup notice links both documents before submission. Treat them as Hong Kong pilot drafts pending review. No external email delivery was tested. The local python main.py launcher uses simulated mail and self-signed HTTPS. Keep local logs, keys and databases private.
- Run python build_frontend.py after source changes. It regenerates both app bundles and embeds artwork from web/landing.html. Keep the browser QR scripts in the static allowlist. The WSGI backend requires a restart for Python changes. Production rollout remains separate.
- Local verification included 80 passing Python tests with 48 skips, the launcher smoke test, 19 JS groups, merchant UI and specs tests, responsive landing and tracking checks and Chromium registration, product, employee, administrator and MFA flows. Both QR payloads were decoded locally with jsQR. Physical phone scanning, PostgreSQL, production SMTP, Docker and Linux deployment were not verified locally. Check CI for the pushed SHA.
- Before live use, review narrower staff permissions for costs and customer records, test recovery with real deployment configuration and verify production mail and privacy arrangements. Preserve the existing migration block for unsupported SQLite identities.

## Product direction and approved decisions

- Hong Kong Instagram and small independent merchants; Traditional Chinese (zh-HK) with natural local wording, HKD and Hong Kong order/fulfillment conventions. Responsive web/PWA and Windows launcher share a central API and database in production.
- Preserve Tallymint branding. Build a practical merchant workspace: inventory and variant images, reservations/orders, customers, dispatch/pickup, payment records, cashbook, reports, settings and platform administration. Demo uses fictional data only.
- Owner login passwords authenticate; new managed shop documents are not encrypted with the login password. Password reset must preserve business data. Keep private login email separate from public shop contact. New signup without invitation in the managed mode; verified email required. Do not silently reintroduce password-dependent data encryption or claim zero-knowledge.
- Product direction: independent personal identity, shop workspace and membership model; SQLite keeps one original shop per owner login. Owners can create shop-scoped employees or grant cross-shop membership to verified owners. Ownership transfer is not implemented.
- Managed trial: 90 days, 500 variants, unlimited orders subject to 4 MiB document limit. Proposed pricing HK$39 Starter, HK$79 Pro, HK$149 Business; not approved public prices or actual charges. Manual subscription/license grants first, Stripe off by default.

## Source of truth and branch policy

Work from current main only. The old commercial-hardening, PostgreSQL foundation/runtime/recovery, HK product redesign and inventory UX histories are incorporated in main. PR #6 (dev/merchant-workflows) was closed unmerged and its final two commits diverge from main. Inspect its implementation for reusable concepts (supplier purchasing, deposits, partial refunds, staff permissions, operational ledger, recovery, modularization); selectively port compatible improvements after review. Do not merge wholesale or overwrite main with its conflicting password-encrypted model. No branch deletion or force-push. Use short-lived branches only if required for isolated risky changes; return validated work to main.

## Run on Windows, Linux, macOS and Codespaces

```
git pull origin main
python -m pip install -r server/requirements.txt
python main.py
```

main.py builds the frontend then starts the full isolated development API. Local: https://localhost:8000; /admin and /demo are available. Self-signed loopback certificate may cause browser warning; verify exact localhost and do not disable browser security globally. Local records survive restarts in ignored .tallymint-local/. Initial admin secret rotates each launch until a custom password is set in /admin → 安全設定. Persistent local custom password survives restart; stop the app and use python main.py --reset-admin-password for interactive recovery. Temporary preview data still resets. Test email links print in terminal, not sent. `python main.py --temporary` uses disposable records; `--port 8443` changes port. Codespaces detects private forwarded HTTPS URL, uses temporary SQLite and limited same-origin proxy normalization. Keep forwarded port private. Production remains Docker Compose/Caddy with real HTTPS, secrets, SMTP, backups and persistent data; do not deploy main.py as public production server.

## Implementation map

- main.py, server/development.py: local development launcher and test mail; tests/local_smoke.py and server/test_development.py test launch/origin/TLS.
- page.html, core.js, ui.js, public.json, build_frontend.py: source and generator; Tallymint.html and web/index.html generated. Edit source then regenerate, do not independently edit generated bundles. web/landing.html, web/admin.html, web/sw.js: landing/admin/PWA.
- server/app.py, server/managed_validation.py: WSGI API, account/session, schema validation, revision/idempotency, image privacy, license/admin and reset/migration.
- server/postgres_schema.py, server/postgres_runtime.py, server/migrate_postgres.py, server/postgres_backup.py, server/backup.py, server/restore.py: database and backup/recovery. SQLite default, PostgreSQL experimental and requires staging verification.
- PILOT.md, CLOUD_ARCHITECTURE.md, README.md, docs/POSTGRES_RECOVERY.md: history and operational context. Removed during 2026-12-15 cleanup (content superseded or merged): GUIDE.txt, PRODUCT_REDESIGN.md, docs/COMMERCIAL_PRODUCT.md, docs/MERCHANT_WORKFLOW_AUDIT.md (merged into docs/UI_UX_AUDIT.md), docs/V1_RELEASE_TRACKER.md (superseded by docs/COMMERCIAL_DEVELOPMENT_TRACKER.md). Current direction lives in the master plan, tracker and this handoff.

## Verified status at baseline

GitHub Actions run 49098512453: Windows and Ubuntu local HTTPS launcher/admin smoke jobs passed; main CI client tests, Python API tests, Chromium integration, Windows launcher build, Compose/Caddy and Docker build passed; dependency audit/package steps were still running at last inspection. Static security run 49098512438 passed. macOS is designed to work but no macOS smoke run observed. No production deployment or production DB/SMTP test has been performed. Earlier failure causes: Ubuntu 26.04 Playwright incompatibility (runner pinned 24.04), managed write attempted legacy iv (fixed), hash-only login test navigation and transient toast assertions (fixed). Do not describe launch readiness as proven.

## 2026-12-13 P0 security increment

- Inspected the canonical main commit and tracked file tree, API validation/authentication and redemption paths, launcher and selected UI sources. Baseline Actions 49098798929 (CI) and 49098798933 (static security) both completed successfully. CI steps including Chromium, Windows/Linux smoke, Docker/Caddy, dependency audit and packaging succeeded.
- JSON request boundary now rejects duplicate keys (including nested objects), non-finite numbers, incomplete bodies and nesting beyond 64 levels; parser recursion becomes a controlled bad request. License redemption rechecks the authenticated session and verification state within its write transaction before consuming the code.
- Added API regression tests for malformed JSON and a simulated session revocation before license redemption. A second review strengthened the malformed JSON cases by adding invalid fields to otherwise valid sync requests and checking that the revision never advances, avoiding false positives from missing required fields. Seven isolated Python tests of the exact replacement JSON parser passed locally; the full repository suite must be verified in Actions for this commit. The local execution environment cannot clone the private repository (DNS unavailable). No frontend source changed and no local bundle rebuild was necessary. README now distinguishes legacy encryption and managed account recovery/quotas.
- Remaining P0: inspect all other mutating endpoints for stale authentication and external-effect races (account deletion, image upload, email verification, admin writes); investigate rate-limit cleanup, storage abuse, stronger accounting invariants and recovery. UI source review is partial; visually verify accessibility/dialog naming and desktop/mobile workflows. Do not mark P0 complete or enable production signup. P1/P2 remain gated.

## 2026-12-13 P0 transaction authorization increment

- Confirmed baseline b35981204d47c89992b165cbf1c4170a06cba013: CI 49099229587 and static security 49099229604 both completed successfully, including Windows/Linux smoke, browser, API/PostgreSQL, Docker and dependency audit.
- Admin invite creation, license issuance and grants now recheck authorization inside the writer transaction. Invite and audit writes are atomic. Admin durations reject booleans, strings and fractional numbers; grant paths must match exactly.
- Email verification resend rechecks the session and verification state under the writer lock, replaces tokens atomically and sends mail only after commit.
- Account deletion and image upload recheck current session state inside the writer transaction and share the existing SQLite/PostgreSQL writer lock to prevent stale requests and racing uploads from recreating images after deletion. Deletion also rechecks the password verifier; upload rechecks entitlement and verification. Stripe cancellation and object storage remain non-transactional external effects. Holding the global writer lock across external I/O is a correctness-first interim trade-off, not a scalable production design; implement a durable deletion state/outbox and per-tenant locking before commercial launch.
- Added four regression methods for revocation, invite/audit rollback, and invalid admin durations. No frontend source changes; complete new tests are pending Actions confirmation. No live data, Stripe calls or deployment.
- P0 still open: per-shop image quotas and image decoding, durable account deletion/reconciliation, session checks on remaining Stripe paths, rate-counter cleanup, managed accounting transitions, full restore and UI/accessibility review. Stripe remains disabled by default.

## 2026-12-13 P0 storage control and commercial UX increment

- Baseline 7335bdfd: CI 49099571451 and static security 49099571486 succeeded. Implemented per-tenant byte/object limits for local and S3 images, based on actual stored objects, including existing data. Duplicate content and non-growing repairs remain permitted after downgrade; storage errors fail closed. Atomic local writes preserve the previous file on a failed replacement. S3 deletion checks per-object errors and verifies the prefix is empty; local deletion no longer ignores failures.
- Added authenticated image usage API and settings dialog, accessible dialog naming, provisional plan limits documented in README. Rebuilt both generated client bundles using the exact textual build.py transformation (baseline output compared byte-for-byte before change). Added four Python regression methods including mocked paginated S3 and local failure handling, plus Chromium settings regression. New commit CI still needs confirmation; no production calls.
- Storage scans and global writer locks are interim; replace with a transactionally reserved quota ledger, bounded per-tenant locking and orphan reconciliation before scale. Full image decoding/pixel limits, S3 versioned deletion, safe backup consistency, merchant-controlled image reclamation and durable deletion workflow remain open. No actual cloud storage or real merchant pilot validated.
- Commercial direction recorded in Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md; hypotheses and pilot targets are not public promises. Prioritize everyday merchant outcomes over feature count. No actual pricing, marketing campaign, payment or production activation authorized.

## 2026-12-13 daily merchant value increment

- Verified previous commit 8dac2b9: CI 49100060739 and static security 49100060664 completed successfully. Implemented today desk using HK dates and actual recorded cash, active/expiring hold follow-up, shipping and pickup queues, first-order guidance, combined paid-only pick list with private fields omitted from CSV, and read-only order-to-ledger exception check. No stored schema changes or invented bank reconciliation. Corrected misleading document export text: cloud images are references, and unsynced drafts are separate.
- Added two deterministic client tests and expanded Chromium desktop/mobile workflow regression. Both generated bundles rebuilt via the exact build.py textual transformation and checked against the pre-change baseline. Latest CI pending. No live customer metrics, deployment or actual billing.
- The read-only ledger check detects inconsistencies but does not enforce historical immutability, event transitions or bank settlement. P0 is still open; do not activate production. Next: enforce server-side historical integrity without blocking legacy correction/privacy erasure, strengthen stock and payment events, verify backups including images, and design independent identity/shop memberships. Pilot measure actual task times, accuracy and renewal intent; no claims of actual customer savings until evidence.

## 2026-12-13 platform admin console increment

- Baseline 8deada3 CI 49100725233 and static security 49100725225 both succeeded. Redesigned admin into responsive navigation, overview metrics and merchant filtering, manual billing confirmation, invite, audit and security pages. Active paid-plan entitlement is not revenue; list is bounded to 1,000 merchants and truncation is explicit. Removed unnecessary Stripe identifiers from the list.
- Persistent salted scrypt admin password (SQLite and experimental PostgreSQL singleton credential table); authenticated cookie session plus current password required, CSRF and rate checks remain in place, password update/audit and revocation atomic. First custom password disables bootstrap login and legacy bearer API; environment secret still signs sessions. Local interactive offline recovery is available with the server stopped. Credential hashes excluded from recovery/migration archives; use a fresh deployment bootstrap after restoring. No actual deployment or credential change performed.
- Added API regression covering restart, bootstrap rejection, revocation, merchant isolation, CSRF and offline recovery, plus browser password change and login. Admin is maintained directly as web/admin.html, no merchant bundle changes. Added encrypted SQLite backup/restore credential-stripping assertions and desktop merchant filter/grant confirmation plus mobile admin browser regression. Latest CI pending. Named administrator roles, MFA, production recovery runbook validation, full pagination and security audit remain outstanding.

## Local P0/P1 increment after a8ceb28

- Managed writes compare the locked prior document against order, cash and stock deltas. Historical discrepancies remain visible. Tracking projections are derived on the server. Image backup and restore validate content hashes and managed references. No bank reconciliation or live billing.
- SQLite adds identity, workspace and membership records at startup. Existing verified managed accounts can join other shops as editors or viewers. Each can read the full document. Named platform roles use TOTP. Merchant TOTP requires TALLY_MFA_KEY (preview creates a local key). Follow README.md before restoring or resetting administrator access. PostgreSQL migration rejects SQLite identity records.
- Merchant login shows a second factor only on challenge. Empty shops start with product creation or CSV import. Merchant cash and inventory charts and administrator trial and expiry charts derive from actual loaded records. No new runtime JS dependencies. Include `node tests/merchant_ui.cjs` in local regression.
- Pilot only. No production changes. Before launch verify a real staging restore with key escrow, reconcile membership and MFA changes, review image storage and remote object recovery, conduct independent access-control review, and test on physical devices. Historical priorities below are the original roadmap, not an assertion that all items remain open.

## Original roadmap (prioritized)

P0: check latest CI/logs, reproduce reported failures, improve test coverage; security audit of account isolation, recovery/session expiry and revocation, administrator access, rate limits, input/financial/inventory invariants, concurrency, data export and backup restore. Verify real Windows/Linux launch and browser UX. Never relax CSRF/HTTPS to fix development bugs.

P1: personal identity/workspace/membership schema with migration, clear roles, separate named admin identities and MFA; safe legacy conversion; preserve history and old records, use transactional migration and rollback rehearsal. Strengthen product/order forms, onboarding, mobile/iPad/desktop, stock list/photo views, fulfillment queues, privacy and accessibility. Review useful unmerged merchant workflows against current model; avoid duplicate sources of truth. Server-authoritative commercial operations and accounting invariants before real customer use.

P2: real SMTP and production deployment rehearsal, encrypted storage/backup restore, operational monitoring, license/renewal workflows, customer pilot with consent and fictional records initially, measurable business validation. No claims of paying customers or real revenue without evidence.

## Engineering workflow

1. Read current repository, commits and Actions; reproduce before claiming a bug fixed. Inspect related source and docs. Use GitHub connector or Codex/local repo when available.
2. Make coherent changes in source, regenerate bundles, add tests and inspect diffs. Commands: `python build_frontend.py`; `node test.cjs` (Node 22+); `python -m unittest discover -s server -p "test_*.py"`; `python tests/local_smoke.py`; Chromium `node tests/browser.cjs` after installing Playwright 1.57.0 and chromium. CI covers additional PostgreSQL, deployment/build and security checks. Never fabricate a test result.
3. Commit actual changes with clear messages, push validated work to main using a checked expected head. Preserve history; no destructive operations, secrets or live data without explicit authorization. Keep managed signup production flag off until gates pass.
4. Recheck Actions, fix failures, update this handoff when architecture, implementation or test status changes. Final report in Traditional Chinese: changes, actual test outcomes, commit/link, unresolved risks and next priority. Do not repeatedly ask for permission for routine approved development; ask only for genuinely necessary external credentials or destructive/production actions. No background promises.

Recovery follow-up: an uncertain submission must not suppress staff permission checks. A downgrade replaces the private document with the viewer projection and clears the in-memory intent. Basket changes and new checkout actions are blocked while the original result is unresolved. Added merchant UI regression checks.

## Commercial Master Plan v2.1 — Batch 0/2/3 increment (2026-12-15)

- Baseline `859b3563bdb4fd739789547e66aa1bacc6d1aa30`; spec read in full from `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md` (488 IDs: 270 original P0–P2, 7 P3, 119 technical, 64 UX micro, 28 page UX). New per-ID register: `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md`.
- Server-side versioned commercial policy: `server/commercial_policy.py` adds `commercial_policy_versions`, `commercial_policy_state`, `trial_records`. Active version `2026-12-15.1`: new public signups get a 14-day trial; HK$68 is exposed as HKD 6800 minor units with `pricing_approved=false` (test price, not publicly approved). Existing shops' `until` is never rewritten; legacy 60-day entitlements remain intact.
- `/api/signup/options` returns policy + trial days; landing page and registration form read trial days from server; admin can activate a new versioned policy (audited).
- Universal Coupon Code system: `server/commercial_codes.py` adds `coupon_campaigns`/`coupon_claims`; admin create/list/pause/activate/archive, quote-only server pricing (`amount`/`percent`/`fixed_price`), single-use reservation/consume/release helpers with idempotent operation IDs; zero-due refused; pricing only, never auto-activates service. Admin UI tab 優惠碼 + merchant Settings 優惠碼查價.
- Independent Service Redemption Code system: `redemption_codes` (digest only, plaintext shown once), `redemption_events` (unique operation ID), `entitlement_grants`, `service_usage`. Merchant preview → confirm → atomic redeem; plan_days extends same-plan from max(until, now); cross-plan fails closed unless policy flag `allow_cross_plan_redeem` is enabled; service grants track units with admin usage recording + over-use rejection. Admin UI tab 服務兌換碼; merchant Settings 兌換服務碼 / 我的兌換及權益.
- Admin GET/POST `/api/admin/policy`, `/api/admin/coupons*`, `/api/admin/redemptions*`, `/api/admin/service-usage`; merchant `/api/commercial/coupon/quote`, `/api/commercial/redemption/preview|redeem`, `/api/commercial/account`. All mutations audited; owner-only merchant access; rate limited; SQLite writer transaction; Postgres experimental returns 409 for new code tables.
- Tests: new `server/test_commercial_codes.py` (8 tests): legacy until preserved, 14-day new trial, policy activation/audit, coupon validation/quote/no side effects/partner-code non-conversion, reservation quota/release/idempotency, redemption replay/quota/restart/tenant isolation, cross-plan fail closed/service usage, two-shop race for last slot, bad input validation. Local: Python 241 tests OK (60 PostgreSQL skipped); JS 39 groups + merchant_ui + specs PASS. Chromium not run locally in this increment; exact-commit CI pending.
- Verified exact-commit `fb64011`: Tallymint CI [49540485679](https://github.com/Kylekk29/Tallymint/actions/runs/49540485679) success and Static Security [49540485651](https://github.com/Kylekk29/Tallymint/actions/runs/49540485651) success. Progress in original P0–P2 270 IDs: 1 VERIFIED (J02), 1 IMPLEMENTED — TESTS PENDING (K12), 12 PARTIALLY IMPLEMENTED (A06, C16, J01, J03–J08, J20–J22), 256 NOT REVIEWED. Next batch: manual billing request/review/receipt centre, billing-bound coupon reserve/consume, persistent demo DB sessions.
- Not done yet: manual billing request/review/receipt centre, billing-bound coupon reserve/consume, payment proof upload, persistent demo DB, onboarding checklist, remaining P0–P2 items. Tracker keeps those NOT REVIEWED / PARTIALLY IMPLEMENTED. No production deployment, no real charging, no third-party contact, Stripe remains off.

# Tallymint 變更紀錄

## 2026-12-17 · SKU immutable business key + merchant custom code

- SKU (`貨號`) is now immutable after creation on both client and server validation; the merchant edit dialog marks it read-only. Existing legacy `skuHistory` remains readable and collision-checked. Barcode remains independently editable, and a new optional `customCode` (`店舖自訂代碼`) field is editable/searchable for the shop's own reference without becoming an identity or uniqueness key. PWA cache v79; targeted tests PASS; full local acceptance not rerun for this delta.

## 2026-12-17 · Standalone auth, R04 identity, onboarding and account action limits

- `/login` and `/register` are now the only normal sign-in and registration entry points. `/app#login` and `/app#register` redirect to the standalone pages; the old auth modal and the legacy Tallymint-1 encrypted-account compatibility login UI were removed by owner direction.
- R04 is applied end to end: registration requires an explicit, unique login name; public shop display names may repeat; public names are never used to auto-generate or identify the login account. Existing legacy data is not deleted.
- Onboarding now uses the reference-aligned "完成店舖基本設定" card with a clear `n / 3` count, progress bar and task steps. Real Chromium covers registration, verification return, sign-in, product creation, isolated practice, skip/resume across reload and another device, and MFA/reset paths.
- Trusted origins accept `127.0.0.1`, `localhost` and `tallymint.shop` over HTTP or HTTPS on any valid port; extra `TALLY_ALLOWED_ORIGINS` entries remain exact HTTPS origins. CSRF/auth cookies and tenant checks remain enforced.
- Each account now has a separate rolling 15-minute action bucket. Login and registration are separate actions; authenticated POST/PUT endpoints use method + normalized path. Default limit is 10 attempts per account per action and can be set with `TALLY_ACCOUNT_ACTION_LIMIT`. Existing IP, reset and verification limits remain.
- Test harness: browser servers accept `TALLY_TEST_*` mode overrides; the acceptance runner locates Git OpenSSL on Windows and gives child Chromium/Node processes a snapshot-local temp directory. New `tests/auth_pages.cjs` is included in local acceptance and CI.
- Local `python main.py` now defaults to direct plain HTTP when no transport, environment, Codespaces or `.env` preference is configured; `--http --origin ...`, `--https` and environment overrides remain available. Production TLS stays terminated by Nginx. Fixed `server/password_reset.py` to try its package-relative import first so `from server import app` and the launcher load cleanly.
- Owner-directed deferred verification: unverified managed owners can log in, enter the shop, add products, create direct orders and change their login email; server gates that used to return 403 were removed while the verification email, reminder banner, resend and email-change confirmation still work. The public `/register` trial-length sentence was removed. Real Chromium covers unverified product creation, a direct order, and changing the login email with confirmation.
- Local development email delivery: `development.py` reads only explicit SMTP keys from the Git-ignored project `.env`; `python main.py` uses Resend/SMTP when complete settings exist, otherwise prints local preview. A non-secret startup line states which mode is active. Verified SMTP STARTTLS/login/NOOP; no credential is committed.
- Registration conflicts are now specific and safe: 409 returns `login_name_taken` (login-name field), `email_taken` (email field) or `invite_invalid` (invite field) with a clear zh-HK message; `/register` marks and focuses the relevant field. This replaces the single ambiguous "登入名稱或登入電郵已被使用，或邀請碼無效/已過期" message.
- Storage/deploy cleanup: default SQLite/data root is now `db/` (`db/tallymint.sqlite3`); persistent local startup writes an integrity-checked SQLite backup copy in `db/backups/<timestamp>/` before opening the app; Compose mounts the persistent volume at `/db` and passes `TALLY_ACCOUNT_ACTION_LIMIT`; Dockerfile creates `/db`. Added `DEPLOY.md`, concise root `README.md`, refreshed docs index, removed obsolete historical snapshot docs and local temporary test artefacts. Local raw snapshots are unencrypted and only for fictional local data; deployment keeps encrypted backup/restore.
- Local verification: `tests/auth_pages.cjs` PASS (open/invite/blocked signup, verification, reset, conditional MFA and MFA-aware reset, isolated onboarding); updated `tests/browser.cjs` PASS on port 8799; updated `tests/p2_browser.cjs` PASS on port 8801; targeted origin/rate/config tests PASS. Exact-head GitHub Actions is NOT RUN (`[skip ci]` used at owner's request after CI quota was exhausted). Production remains NO-GO.

## 2026-12-17 · Production exact origin allowlist

- Server 新增 exact allowlist：`TALLY_ORIGIN` plus `https://tallymint.shop` and localhost/127.0.0.1 on 5555/8000；可經 `TALLY_ALLOWED_ORIGINS` 加 extra exact origins。Production validation 拒 wildcard/path/credentials/:443。Compose/env/docs updated。
- `test_app` 52 tests、`test_production_config`、`test_development` PASS；修正 volatile server_time test comparisons。

## 2026-12-17 · G15 員工客戶私隱權限驗收

- Review 並執行既有 staff／workspaces／access guard suites（25 tests OK）；無產品程式或測試改動。

## 2026-12-17 · N24 CSV formula-injection 防護驗收

- 加惡意 prefix／控制 whitespace／quote round-trip 測試及全部 CSV download 經 csv() 的 source review。無產品程式變更。

## 2026-12-17 · G07 IG／WhatsApp 聯絡欄位驗收

- 加選填 validation、contact export、clear 及 viewer 權限 tests。無產品程式變更。

## 2026-12-17 · G06 客戶常用交收資料切換驗收

- 加 browser picker A→B→blank 的 receiver／tel／where 切換無殘留 acceptance；移除 F20 flaky toast wait。無產品程式變更。

## 2026-12-17 · I12 未付款訊息狀態 guard 驗收

- 加 unpaid／partial／cancelled 唔出收款通知及 dm stale messageType 拒絕 assertions。無產品程式變更。

## 2026-12-17 · I11 訊息模板私隱驗收

- 加全部 18 個預設回覆 template 的私隱欄位 allowlist／custom variable 拒絕 assertions。無產品程式變更。

## 2026-12-17 · G12 客戶 CSV 匯入 UI 驗收

- 加 browser 上傳／mapping／consent／二次重複提示／owner-only 驗收；browser test server 多了 TALLY_TEST_CUSTOMERS=1 opt-in（default 不變）。無產品程式改動。

## 2026-12-17 · G02 CRM 訂單返回 origin 持久化

- 修改後 re-render 保留 CRM return key/page；direct reopen／reset 清空；加入 stale/deidentified/viewer VM assertions。PWA v65。

## 2026-12-17 · G13 客戶匯出 UI／審計驗收

- 加 customer export server audit assert 及 browser 3/6 欄下載 acceptance。無產品程式變更。

## 2026-12-17 · L03 渠道 CSV snapshot 驗收／G10 evidence correction

- L03 加改名後 CSV 逐欄對 stats 的 browser acceptance；更正 G10 browser assertions（18e332c）並重跑 port8961／8963 取得真正 evidence；F20 reload toast wait 次序穩定化。

## 2026-12-16 · L04 多次部分退款／渠道快照驗收

- 加跨月三筆部分退款 per-event aggregation、snapshot channel name 及累計對帳 tests。無產品程式變更。

## 2026-12-16 · G05 待付款金額更正／退款規則驗收

- 加 deposit／reverse receipt／partial/full refund／cancel／other-shop isolation due 規則測試。無產品程式變更。

## 2026-12-16 · G10 新開單相似客戶提示

- 新開單 new-customer entry 顯示相似姓名 warning、keepDistinct required confirmation、提交前 recheck；唔自動合併、不顯示電話。PWA v64。

## 2026-12-16 · L13 CSV 成本已核實標記

- productCSV 加 optional「成本已核實」是／否欄，previewImport/loadCSV/importMapping 支援 round-trip、舊 CSV fallback 及非法旗標驗證；PWA v63。

## 2026-12-16 · L08 回購客戶統計／匯出比對驗收

- 加 stable-ID period boundary unit 及 browser analytics CSV 對帳。無產品程式變更。

## 2026-12-16 · L16 庫存估值預留／CSV 驗收

- 加 preorder reservation valuation fixture 及 browser valuation CSV 逐行 reconciliation assertions。無產品程式變更。

## 2026-12-16 · L12 多頁營運報告 PDF 驗收

- 加 filtered analytics report print acceptance：同 range label、HKD、無敏感欄、A4 多頁 page.pdf、break-inside avoid。無產品程式變更。

## 2026-12-16 · G04 CRM 累計消費／跨期核數驗收

- 加跨期 CRM totals 對年度 advancedStats、part/full refund、stable ID 分組及 legacy 不合併 assertions。無產品程式變更。

## 2026-12-16 · L11 年度總結／歷史退款驗收

- 加全年 12 月 totals 對 advancedStats、跨年退款 year split 及 annual CSV reconciliation assertions。無產品程式變更。

## 2026-12-16 · G03 legacy 最後購買日期驗收

- 加 legacy 無收款日期、HKT 跨年收款及全退 handling CRM assertions；UI 未有購買 label。無產品程式變更。

## 2026-12-16 · L10 月比較零分母／HKT 跨年驗收

- 加 day(UTC) HKT boundary unit；browser 月比較零分母及跨年 current/prior month labels。無產品程式變更。

## 2026-12-16 · L09 跨年自訂日期／匯出驗收

- 新增 cross-year boundary unit 及 browser 空期間／analytics／channel export 同 range acceptance。無產品程式變更。

## 2026-12-16 · F24 收據／A4 print browser 驗收

- 新增 browser print acceptance：收款收據 vs non-receipt、HKD、私隱 minimal DOM、break-inside:avoid、A4 page.pdf 同 390px print layout。無產品程式變更。

## 2026-12-16 · F17 內部備註私隱驗收

- 加 public query／default reply／customer export no-memo assertions；erase 清 internalHistory；backup owner-only 權限驗證。無產品程式變更。

## 2026-12-16 · F20 reload 草稿保留及手機購物籃覆核

- 複製舊單草稿只將 cart／draftId 存 sessionStorage，reload 後重驗可售再恢復；登出清 storage。PWA cache v62。

## 2026-12-16 · F19 訂單時間線補交收更改原因

- 更改交收資料事件時間線加入 reason 同 actor；VM 補真實收款／交付 move／HKT／舊單不虛構 assertions。PWA cache v61。

## 2026-12-16 · E20 補貨建議 edge 及不足歷史 UI 驗收

- 新增短歷史、partial／full refund、return 的 unit assertions；browser 驗智能補貨顯示不足樣本／成本未確認及 forecast CSV。無產品程式變更。

## 2026-12-16 · E19 供應商聯絡／CSV 權限驗收

- 新增 browser flow：owner 建供應商及聯絡、指派貨品、groupManager 顯示聯絡、下載 suppliers CSV；VM role matrix 驗證 owner-only，editor/viewer 拒絕。無產品程式變更。

## 2026-12-16 · E01 分類／標籤多選 browser 驗收

- 新增 browser flow：以 UI 建分類及標籤、指派兩款貨品，category filter 2 款後加 tag 收窄至 1 款交集，390px 無 overflow。無產品程式變更。

## 2026-12-16 · E06 批量改價／成本 browser 驗收

- 新增 browser flow：篩選範圍、固定差額、成本改價、預覽原新值、390px、歷史訂單快照不變及並行 stale 拒絕。無產品程式變更。

## 2026-12-16 · E05 批量規格 browser 驗收

- 新增 browser flow：4 組合預覽、逐款改價／成本、手機 390px、取消零寫入、stale concurrent 零寫入、重複 SKU 整批原子拒絕、成功 4 款；50 組合 SKU 唯一 unit assertion。無產品程式變更。

## 2026-12-16 · E04 複製貨品 browser 驗收

- 新增 browser flow：複製貨品唔繼承 SKU／stock／barcode，重複 SKU 有提示，390px dialog 可操作，新 SKU 建立成功。無產品程式變更。

## 2026-12-16 · Admin 優惠碼建立前預覽

- 新增只讀 `/api/admin/coupons/preview` 及 admin「預覽（唔建立）」panel：顯示 Pro／Max 原價、整數減免、應付，警告零元／固定價不可用及重複 code；不扣名額。PWA cache v60。

## 2026-12-16 · Admin 兌換碼管理：複製、搜尋及 CSV

- 服務兌換碼可一次性複製明碼，列表可搜尋／顯示 count，並匯出 metadata CSV（不包含明碼）；登出會清空。PWA cache v59。

## 2026-12-16 · RD-02 兌換服務 browser acceptance

- 新增 admin 建碼 → merchant 兌換輸入／預覽／返回／確認／記錄 E2E；plan_days 確認頁 assert 目前及新到期日。P0 RD-02 升 VERIFIED。

## 2026-12-16 · Icon 線條粗幼統一

- Merchant／admin／landing 可用 outline icons 統一 1.8 stroke，裝飾 icon 保留 aria-hidden。PWA cache v58。

## 2026-12-16 · 統一「已付款待交收」狀態用語

- 全站 paid 狀態統一用「已付款待交收」；需要區分時加（寄件）／（自取／面交）；移除待寄件／待交付／待自取字眼。PWA cache v57。

## 2026-12-16 · 視覺 review：降低陰影、任務優先密度

- 以 current overview screenshot 及 CSS review 確認主要 surface 無陰影、工作台先於 charts；tracker UX-VIS-04 及 UX-VIS-06 升 VERIFIED（no code change）。

## 2026-12-16 · 商品大圖及圖片載入失敗 fallback

- 商品詳情主圖／額外圖片可點開大圖，返回詳情；圖片載入失敗會隱藏爛圖並顯示「圖片未能載入」。PWA cache v56。

## 2026-12-16 · 空狀態直接操作入口

- 庫存空清單／篩選無結果、寄件及 CRM 空狀態加按角色 CTA（新增、匯入、清除搜尋）；唯讀用戶唔會見到寫入入口。PWA cache v55。

## 2026-12-16 · 手機圖表細字可讀性

- 500px 以下 report chart ticks／dates 由 10px 調至 12px，避免手機預覽太細；PWA cache v54。

## 2026-12-16 · 離線狀態及最後同步時間

- Header 顯示由 server_time 確認的最後同步時間；離線時顯示離線 banner、header「未同步」、暫停修改及 sync poll，重新連線提示核對未確認提交。PWA cache v53。

## 2026-12-16 · 批量選取即時數量

- 批量交收、批量上下架、批量加標籤而家即時顯示「已選 N／總數」，全選只限本表或本頁；標籤 modal 新增全選 checkbox。PWA cache v52。

## 2026-12-16 · 更改登入電郵、訂單 actor、移除未用 teamMember UI

- 帳戶安全新增「更改登入電郵」（目前密碼＋新地址 24 小時確認連結；confirm 前舊電郵有效）。
- 訂單 timeline 顯示 extendHold／amendOrder／address change actor；移除「其他店舖帳號／授權其他店主」未用 UI；PWA cache v51。

## 2026-12-16 · UI/UX 重審 11 項 VERIFIED

- 第二輪代碼／測試重審後，UX-NAV-01／05／06、UX-BTN-07／08、UX-FORM-03／06、UX-TBL-03、UX-MOB-06、PAGE-UX-12、PAGE-UX-22 升 VERIFIED；UI/UX 31。

## 2026-12-16 · 設定頁電郵驗證入口及文案修正

- 未驗證店主的設定頁新增「帳戶電郵」區塊，可重寄電郵、查看 dev 指示，或貼上驗證連結／代碼完成驗證；刪除帳戶文案唔再提 Stripe，改為「停止仍有效的訂閱（如有）」。PWA cache v50。

## 2026-12-16 · Dev plain-HTTP origin bypass

- 只限 `--plain-http` dev：避免 localhost／127.0.0.1 同 configured LAN origin 不一致造成「來源驗證失敗」。Production 仍然 exact-origin 檢查；唔係 CORS wildcard。

## 2026-12-16 · 每頁 scroll 記憶

- 切換主要頁面 tab 時記住上一頁的 scroll 位置，返回時還原；重建登入或 reset 會清空記憶。PWA cache v49。

## 2026-12-16 · 訂單危險操作移入次要區

- 取消留貨、取消訂單及退款按鈕收埋至「更多操作及歷史紀錄」，避免同主要操作混在一起；PWA cache v48。

## 2026-12-16 · 報表本月／上月快速切換

- 營運報表新增「本月」「上月」快速按鈕，跨年月份正確；切換會清除自訂日期範圍。PWA cache v47。

## 2026-12-16 · 訂單清單排序及整列開啟

- 訂單清單可選最近開單／最早開單／金額高至低／金額低至高；點整行或按 Enter 可開原單，內層按鈕／輸入唔會被誤觸。PWA cache v46。

## 2026-12-16 · 快速開單掃描入口及常用／最近貨品

- 庫存／快速開單工具列新增「掃描條碼」入口（可手動輸入貨號或相機掃描）；加入常用及最近貨品快捷 chips，減少熟手開單 click 次數。PWA cache v45。

## 2026-12-16 · 客戶及寄件搜尋清除與空狀態

- 客戶及寄件交收搜尋欄新增「清除搜尋」按鈕，一按清空並重算結果；沒有資料與搜尋／篩選無結果會分開提示下一步。PWA cache v44。

## 2026-12-16 · 訂單成功頁顯示可售更新

- 成功建立訂單／留貨單後，成功畫面逐行顯示最新可售數量，方便即時核對庫存影響；PWA cache v43。

## 2026-12-16 · 優惠碼報價介面修正

- 修正優惠碼報價結果被誤判為過期而唔顯示嘅問題；成功報價顯示可用次數及本店剩餘次數；新增獨立「移除優惠碼」按鈕；輸入無效碼仍保留目前方案應付摘要。PWA cache v42。

## 2026-12-16 · 兌換紀錄入口

- 設定及訂閱頁新增「我的兌換及權益」入口；成功兌換服務碼／授權碼後自動顯示兌換紀錄及生效日。
- 兌換碼輸入畫面明確說明兌換碼不是折扣碼／優惠碼，唔會更改訂閱應付價；PWA cache v41。

## 2026-12-16 · 庫存調整原因分類

- 修改貨品庫存時可選「盤點／補貨／損壞／遺失／退貨／其他」類別並填說明，庫存異動紀錄保留分類標籤；舊「盤點調整」原因仍可讀。
- server 同步驗證新分類；PWA cache v40。

## 2026-12-16 · 複製貨品保留相片

- 複製貨品會保留主圖、額外圖片、illustration art 及分類；仍然不會複製 SKU、條碼、舊 SKU 紀錄、庫存或舊交易。修正 duplicate flow 誤清除相片嘅問題；PWA cache v39。

## 2026-12-16 · 修正舊 SKU 重用歧義

- 舊貨號紀錄（skuHistory）必須是有效、唔重複嘅貨號；唔可以同任何現有 SKU／條碼／舊貨號重複。已改名嘅舊 SKU 不可被另一貨品重用，避免精確搜尋同時中兩件貨品。
- client 及 server 同時驗證；新增 SkuHistoryTests；PWA cache v38。

## 2026-12-16 · 貨品詳情資料更完整

- 貨品詳情顯示獨立條碼、上架狀態、低庫存提示線、成本（viewer 不顯示）、供應商及最近庫存移動；PWA cache 更新至 `tmshop-cloud-v37`。
- 依 2026-12-16 owner CI waiver，ST-03 按本地測試及 code review 標記 VERIFIED；未有虛報 CI。

## 2026-12-16 · 貨品條碼欄位

- 每個貨品可填選填條碼；條碼與 SKU 分離，店內必須唯一（不可與任何 SKU／條碼重複），並可用精確條碼搜尋。複製貨品／新增規格不會複製舊條碼。
- 依產品負責人 2026-12-16 指示，接受本地深入驗證作為 VERIFIED evidence；tracker 明確標示 owner CI waiver，不虛報 CI。

## 2026-12-16 · 正式介面統一用語「貨品」

- 全站正式介面（店主工作台、管理後台、公開頁、錯誤訊息及匯出欄位）統一由「商品」改為「貨品」，符合產品負責人 R04 決定；舊 CSV 匯入別名繼續相容。
- 重建前端 assets，PWA cache 更新至 `tmshop-cloud-v36`。交易、權限及庫存邏輯不變。

## 2026-12-16 · 優惠碼版本修訂

- 管理員修改優惠碼會建立新版本，保留舊條款、原因、操作人及時間；舊報價、預留及核銷紀錄維持原本價格快照。
- 優惠碼清單及版本紀錄對話框可查看各版本；已封存優惠碼不可修訂，名額不可低於已用及預留。
- 修正最新 main 的過時測試假設及 Windows 測試清理；未改變商戶交易行為。

## 2026-12-16 · 商品、客戶及報表

新增單頁 XLSX、重複匯入提醒、CRM 客戶匯入及受限匯出、庫存估值、年度分析、列印及商品附圖。

## 2026-12-16 · 訂單與庫存

新增留貨延長、內部備註、批量標籤、事件時間線、複製開單、複製商品、組合規格、批量成本及到貨、共用盤點草稿、分類及供應商、異動分頁和 CSV。

## 2026-12-16 · P0

按開單時自訂渠道名稱分列報表及 CSV。商品 CSV 數值格式錯誤列出原欄號。新增搜尋、同名客戶分頁及複製交收資料的權限回歸測試。

## 2026-12-16 — P0 提交憑證及交付帳簿

- 修訂版更新失敗時回滾，禁止產生虛假 committed receipt。
- 舊版已收款訂單交付前必須核對已關聯收款金額及退款歷史；批次任一不符即拒絕整批。保留歷史資料及獨立修改能力。


## 2026-12-16 — P0 帳戶保留期及寫入權限

- 排程刪除店舖時即時撤銷店主及員工 session、驗證 token 與公開查單；保留商業文件與其他店舖資料。
- 同步、提交核對及上載圖片在交易鎖內重新核對店舖及寫入角色；到期唯讀規則保持不變。


## 2026-12-16 — P0 留貨及公開查單安全

- 新留貨以伺服器驗證最多720小時及裝置時間偏差；保留短期 API 留貨及歷史訂單。
- 活躍查單連結不能改綁其他訂單；保留正常狀態更新及撤銷。歷史 token 永久防重用及完整整合驗收仍待處理。

## 2026-12-15 — Plain HTTP LAN development mode and HTTP UI compatibility

### Added
- `python main.py --plain-http` opt-in direct HTTP development mode for loopback/LAN (`--host 0.0.0.0 --lan-ip <private-ip>`); warning printed; production rejects `TALLY_DEV_INSECURE_HTTP=1`.
- Development-only cookie names without `Secure` for HTTP mode (`tallymint-dev`, `tallymint-admin-dev`, `tallymint-demo-dev`) while preserving HttpOnly/SameSite=Strict and exact Origin CSRF checks.
- UI hosted-mode compatibility over HTTP (`isHttp()`), managed login without Web Crypto `crypto.subtle` (image cache disabled when unavailable), `newOpId()` fallback for `crypto.randomUUID`.
- Tests for invalid plain-HTTP option combinations.

### Fixed
- Chromium demo regression: expanded persistent demo seed to 40 product names/122 variants so quick-order tiles >= 40.
- Bandit B608 in `server/test_demo.py` replaced with literal SQL checks.

## 2026-12-15 — Persistent public demo and two-character shop URLs

### Added
- `server/demo.py`: isolated SQLite demo database (`DATA/demo/demo.sqlite3`) with session/operation/event tables, versioned seed `demo-v1`, revision/idempotency, TTL 24h, session/operation/data quotas, reset and expiry cleanup.
- Demo endpoints `/api/demo/session` (GET/PUT/reset) and `/api/demo/events`; demo cookie separate from merchant/admin auth; no email/payment/shipping/tracking side effects.
- Frontend `/demo` now loads and saves via the server with banner/reset/apply/exit controls; `file://` preview keeps local fallback.
- Two-character Latin shop names now generate clean URLs (e.g. `kk` → `/shop/kk`) with duplicate-name rejection; existing URLs remain stable.
- `server/test_demo.py` (4 tests) and `kk` shop slug coverage.

## 2026-12-15 — Manual billing centre (unreleased increment)

### Added
- `server/billing.py`: manual billing request state machine, private payment proof storage/validation, append-only events, immutable receipts, atomic approval (receipt + coupon consume + entitlement grant + shop deadline update + audit), rejection releasing coupons, quote expiry/manual exception handling, duplicate reference and concurrent approval guards.
- Merchant endpoints `/api/billing/requests`, `/api/billing/requests/confirm|cancel|proof`, `/api/billing/receipts`, `/api/billing/requests/<id>`; admin endpoints `/api/admin/billing/requests`, `/review|approve|reject`, `/api/admin/billing/proofs/<id>`.
- Merchant Settings billing UI (申請月費付款 / 我的付款記錄及上載證明 / 查看收據); Admin `付款審核` queue and history tab.
- Backup/restore includes `billing-proofs` with path/size/magic validation and sha256/size verification on restore; account deletion removes private proofs.
- `server/test_billing.py` (9 tests incl. concurrency, restart persistence, duplicate references, private proof permissions, backup archive and deletion cleanup).

### Changed
- `commercial_policy.py` adds configurable `billing_period_days` (default 30, unapproved), `billing_quote_ttl_seconds` (900) and `payment_instructions` (empty by default).
- Expiry worker now also expires overdue billing requests and releases coupon reservations.

## 2026-12-15 — Repository documentation cleanup

### Removed
- `GUIDE.txt`: obsolete v0.9 quickstart (superseded by `README.md` and `docs/MERCHANT-GUIDE.md`).
- `PRODUCT_REDESIGN.md` and `docs/COMMERCIAL_PRODUCT.md`: historical design/strategy snapshots superseded by `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md`.
- `docs/V1_RELEASE_TRACKER.md`: superseded by `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md` (updated links in README/HANDOFF/CHANGELOG).
- `docs/KEY_RECOVERY.md`: superseded database and key-envelope proposal retained in Git history. The current account recovery model is documented in [README](../README.md#security-and-limits) and [Cloud architecture](../CLOUD_ARCHITECTURE.md#recovery-security).

### Merged
- `docs/MERCHANT_WORKFLOW_AUDIT.md` appended to `docs/UI_UX_AUDIT.md`.

### Updated
- README documentation table and trial-policy description; PILOT status note; HANDOFF references.

## V1.0 開發候選

基準 `569a959` 之後的更新。程式變更及發佈提交以本分支的 `git log --oneline 569a959..HEAD` 為準。

- 正式管理後台的共用登入僅供首次 MFA 設定。具名帳戶須經 MFA 才可操作商戶與授權。伺服器故障回應移除內部詳細資料。
- 全額退款以可核對的關聯帳簿餘額為準。退貨入庫須由交付紀錄證明。提示先行核對異常，歷史單號以文字顯示。
- 加密備份可唯讀驗證。還原空圖片快照會清除舊本地圖片。CI 增加隔離 Compose 啟動及備份驗證。
- 購物籃可手動調整數量。主流程增加窄畫面回歸。月報改用收款訂單索引。
- 商戶訊息可選適用於現有交易狀態的範本。留貨確認只說明期限與確認方法。收款帳號只隨明確選取的付款通知帶入。
- CSV 匯入現有 SKU 時可覆蓋現貨或在原數量加貨，預覽顯示前後值。重新確認另一筆匯入仍視作新的入庫。
- 加入兩店權限及私人圖片與備份隔離回歸。已開啟旗標的隔離店舖可由店主編輯訊息範本。模板變數採明確清單並以純文字代入。
- 財務月報遇到未確認的歷史成交成本，顯示已知成本及相應件數，暫不顯示整月毛利。現貨成本亦標示未確認的數量。
- 加入預設關閉的銷售渠道。提供七個預設渠道、自訂渠道、開單快照、訂單搜尋、月報及 CSV。舊單保留「未指定」，店主改名或封存渠道後，歷史訂單保留原名稱。

完整功能狀態見 [商業開發追蹤](COMMERCIAL_DEVELOPMENT_TRACKER.md)。

- P2-02：預設關閉的唯讀折扣報價 API；拒絕客戶端提供商品原價或合計，使用店舖現行價及 revision。尚未提供商戶折扣開單或保存折扣。

- P2-02：新增鎖內版本化折扣成交快照、原因、原價與成本核對及公開查單淨額；新單預設禁用，尚未接入商戶開單介面與 CSV。

- P2-02：加入 gated 折扣開單 UI、BigInt 定價、成交明細、CSV 及月報減免；待驗收，預設關閉。

- P2-03：新增預設關閉的付款事件鎖內驗證基礎，尚未開放商戶操作。

- P2-03：付款事件商戶介面、跨月收入與尾數通知增量，預設關閉。

- P2-01：店舖獨立客戶資料及歷史關聯驗證基礎（預設關閉）。

- P2-01：接入客戶工作台及開單選客，預設關閉。

- P2-04：預訂批次與實際到貨／分配驗證（預設關閉）。

- P2-04：預訂批次工作台、部分到貨及分配流程（預設關閉）。

## 2026-12-15 — Commercial policy, coupon, redemption codes (unreleased increment)

### Added
- Versioned server commercial policy (14-day new trial policy, legacy trial preserved, HK$68 flagged as unapproved test price) with `/api/admin/policy` and policy-driven landing/registration.
- Universal Coupon Code backend/admin/merchant quote UI (amount/percent/fixed price, validity, quotas, per-shop limit, plan eligibility, idempotent claim helpers, audit).
- Independent Service Redemption Code system (digest-only codes shown once, atomic redeem + entitlement grant, unique operation IDs, service usage tracking, configurable cross-plan fail-closed rule, admin/merchant UI).
- Full 488-ID engineering register at `docs/COMMERCIAL_DEVELOPMENT_TRACKER.md`.
- `server/test_commercial_codes.py` (8 integration/concurrency/idempotency tests).

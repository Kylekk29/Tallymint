# Tallymint — 統一專案總覽及改善優先級

更新：2026-12-16｜code baseline `7e2dc67`（coupon revision + latest-main regression repairs）；後續測試 commit `a8016ab`（F14／PAY-04 reversal）｜本文件係快速總覽，**不是**需求或狀態 register。
權威次序：Kyle 最新指示及 [AGENTS](../AGENTS.md) → [Master Plan](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) 需求 → [Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) 逐 ID 證據 → [HANDOFF](../HANDOFF.md) 最新交接 → 本摘要及歷史文件。完整文件索引見 [docs/README.md](README.md)。

## 1. 產品定位

Tallymint 是香港 IG／WhatsApp 小店的商戶營運系統（Merchant Operating System），不是網店建站平台或大型 ERP。買家沿用原本渠道；店主用 Tallymint 查貨、開單／留貨、人工核款、寄件／交收、日結及對帳。目標：**Simple to use. Powerful underneath. Reliable for business.**

保留 Python WSGI + Gunicorn + SQLite + Vanilla JS、綠色品牌、自然 zh-HK、HKD/HKT。Windows launcher、網站、PWA 共用中央服務。PostgreSQL 只屬實驗；不引入 Vue／React／FastAPI，不開發 P3。**Production 仍 NO-GO。**

## 2. 現行狀態（由 `python validate_tracker.py --write-summary` 產生；不是功能完成率）

| 範圍 | VERIFIED | 等測試 | 部分實作 | 未審查 | 暫緩 | 合計 |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 72 | 2 | 63 | 63 | 0 | 200 |
| P1 | 3 | 20 | 33 | 73 | 0 | 129 |
| P2 | 1 | 0 | 5 | 52 | 0 | 58 |
| UI/UX | 42 | 0 | 5 | 45 | 0 | 92 |
| P3 | 0 | 0 | 0 | 0 | 9 | 9 |
| 合計 | 118 | 22 | 106 | 233 | 9 | 488 |

479 個適用 ID 中 118 正式驗收（24.6%）；P0 72/200（36.0%）。ID 可交叉驗收，不能換算成工時、功能完成率或發布批准。78 個原 P1/P2 ID 已由 owner 升為 P0，以最新 Tracker 為準。

2026-12-16 文件整理按實際測試把 ST-02 由 NOT REVIEWED 改為 PARTIALLY IMPLEMENTED，並修正 F19／F05／F11 的過時 gap 文字。之後 F14／PAY-04 嘅 WSGI 權限、重複沖銷、replay、並行及跨月報表測試 PASS。**Owner 2026-12-16 免除 exact-head CI 要求，接受 DeepSeek 深入本地驗證**；F14、PAY-04、CP-01、E15、ST-03、E12、F10、G01、G16、CP-03、J14、J19、RD-01、J10、BIL-03、L02、CP-06、DM-01、L01 按本地測試及 code review 升為 VERIFIED，tracker 記錄 `OWNER CI WAIVED 2026-12-16`，冇虛報 CI。

## 3. 已有能力及驗收缺口（以程式、實際測試及 Tracker 為據）

| 模組 | 現有能力／近期實作 | 優先補足 |
|---|---|---|
| 貨品及庫存 | 貨品／規格／分類／供應商、多圖、複製、批量改價及到貨、盤點、CSV／單頁純值 XLSX、異動歷史 | R04 決策落地：統一「貨品」、SKU 成本／條碼／舊 SKU、圖片排序、三庫存數字一致、零庫存、並行、匯入預覽及原子性 |
| 開單及留貨 | 分開入口、購物籃、預設散客、無付款留貨（文案已改為留貨期限並摺疊付款方式）、期限延長、部分未付款取消、重複提交核對 | OR-01／ST-02／F27／F28／N19：跨裝置／worker、到期競爭、最後一件並行、失敗無孤兒帳簿、真機及熟手時間 |
| 訂單及款項 | 歷史快照、標籤、備註、複製、分次付款、沖銷、退款及實物退回分開、列印 | F14／PAY-04 跨日／跨月沖銷；F15／OR-06 部分取消及 expiry race；F11 已付款改單**待政策批准**（現有覆蓋僅未收款改單）；逐筆金流對帳 |
| 員工及日結 | `staff_profiles`、可修改顯示名稱、伺服器 `merchantActorV1`（新 orders／money／moves）、CSV 經手人及日結 | **F19 剩餘**：`holdExtensions`、`itemChanges`、`addressChanges` 未有 actor，時間線未顯示經手人；舊資料未知。Owner 2026-12-16 指示本輪不以經手人閉環為焦點，但缺口保留 |
| CRM | 獨立客戶 ID、相似客戶提示（需確認保留獨立）、歷史訂單、標籤、匯入及店主受限匯出、封存 | 手機、私隱、舊單、未完成單、欠款和跨期對帳 |
| 工作台／報表 | 待付款／留貨／交收／庫存待辦、渠道快照、年度分析、庫存估值、日結、CSV | 原單與報表／匯出一致，未知成本不作零，開單人與收款人分開，HKT 跨日跨期 |
| 新手／公開 Demo | DB `onboarding_progress`、獨立持久化 Demo 24h、可重設、電郵驗證 | C12 跨裝置／還原、空店／真實任務、320px、唯讀、試用到期；Demo 不混入真商戶資料 |
| 訂閱／管理後台 | 14 日新試用、舊到期保留、人工付款證明／核款、優惠碼版本修訂及歷史、服務兌換／推薦分開 | 真實測試信箱、MFA、證明私有存取、完整權限／分頁；正式價格／付款政策待批 |
| 營運安全 | tenant／role／entitlement／Origin、revision CAS、receipt、到期 worker、加密備份、私有營運狀態、優惠碼版本歷史 | N05–N07 獨立異地取回與還原、告警、RPO/RTO、完整安全及 staging 驗收 |

## 4. 架構、安全及商業政策

- 中央伺服器及 SQLite 係持久權威；店舖文件（Tallymint-2 managed）+ 修訂版 CAS + operation receipt/fencing。金錢用整數港仙；成交價、付款、庫存及經手人快照不可被舊寫入端覆蓋歷史。私有附件留喺受權限保護嘅持久儲存；BLOB 政策未批。
- 保留 HTTPS、CSRF／Origin、server-side 權限及租戶隔離；唔為測試放寬。公開查單只投影必要資料，唔洩露內部員工身份。舊資料未知不補造。
- 新公開註冊 14 日由註冊日起計、保留舊到期；HK$68 係未批准測試價；HK$48、AlipayHK、零元 coupon、跨方案兌換未批准；Stripe off，無真收費。FPS／銀行轉帳人工核實不等於 Tallymint 代收款；平台訂閱費與商戶買家付款分開。
- R04 五項產品負責人修訂取代衝突舊答案：**只做單店**（唔做跨店 Workspace）；店舖**唯一登入名稱**同**可重複公開店名**分開；保留電郵驗證；**唔會自動建立第一張正式訂單**；登入失敗统一提示（唔公開帳戶存在性）。R01–R04 共 169 項係方向，不等於已實作／已驗收；唔新增 Tracker ID。

### 產品負責人決策 → 現有 Tracker 方向對照（非新增 ID、非逐項驗收）

| 決策 | 方向 | 相關現有 canonical 範圍 |
|---|---|---|
| R01-01–08 | 小店營運平台、POS 般簡單、手機／桌面、五個主要導覽 | PAGE-UX-01／09／10／13／16、UI/UX 64 微項、D01–D14 |
| R01-09–16 | 手機底部導覽、中央開單、全站搜尋、圖示＋文字、表格／Drawer | PAGE-UX-01／09／10／13／16、UX-*、E15、F22 |
| R01-17–25 | 漸進揭示、風險分級、離線安全草稿、今日待辦、低風險細節 | UX-FEED-*、UX-VIS-*、D01–D14、PAGE-UX-09／15 |
| R02-01–09 | 貨品合併庫存、開單／留貨、快遞入口、Sidebar 分組、分類搜尋 | E01–E21、F01–F28、ST-01–ST-10、OR-01–OR-09、PAGE-UX-10／13／14 |
| R02-10–16 | 淺色暖白＋綠色、圓角、SVG 圖示、狀態標籤、reduced motion | UI/UX 64 微項、PAGE-UX-01 |
| R02-17–21 | 首頁快捷開單／查貨、待辦、精簡財務數字、當前店舖身份 | D01–D14、PAGE-UX-09、UX-VIS-08 |
| R02-22–29 | 表格欄位、搜尋／分頁、返回位置、Drawer／手機全屏、錯誤及空狀態 | E15、F22、G01／G02、PAGE-UX-16、UX-FEED-* |
| R02-30–36 | 減號／輸入／加號、固定購物籃、收據結果、安全草稿、44px、處理中 | F01／F02／F03、PAGE-UX-13／14／15、UX-FEED-* |
| R03-01–08 | 一帳戶一店、店舖登入／公開名稱分開、員工獨立登入、所有權 | C01–C18、N01–N29、F19、ST-* |
| R03-09–18 | 註冊欄位、電郵驗證、條款／推廣分開、可重複公開名稱 | C01–C18、A11、C09 |
| R03-19–28 | 電郵／密碼登入、密碼管理、MFA、安全復原、工作階段 | C04–C08、N07–N18、SEC-*（相關 auth IDs） |
| R03-29–39 | 任務式可跳過 onboarding、完成由伺服器真實成果計算、舊商戶 | C11–C14、ON-02／ON-03、UI onboarding 相關 |
| R03-40–45 | 設定中心、帳戶刪除、試用提示、到期唯讀匯出、授權 | C15–C18、J01–J23、N27、BIL-* |
| R04-01–05 | 單店（取代 R03-02）、唯一登入名稱、保留驗證、無自動首單、统一登入錯誤 | C01–C18、N01–N29（auth／tenant／驗證）；F01／F04（首單） |
| R04-06–16 | 統一「貨品」、手機每款一列、桌面分組、三 tab、新增流程、必填／選填、標籤、複製草稿 | E01–E21、ST-01–ST-10、PAGE-UX-10 |
| R04-17–26 | 單一規格都有 SKU、顏色尺寸自訂、組合生成、SKU 成本庫存／售價、受控改 SKU、條碼 | ST-03–ST-10、E04–E10、E15 |
| R04-27–33 | 多圖上限、規格圖、手機選圖／重試、縮圖、排序、佔位圖、失敗保留表單 | E02、E03、UI 圖片相關微項 |
| R04-34–44 | 三庫存數字、留貨只減可售、補貨增量、盤點實數、更正零、異動原因、低庫存門檻、缺貨、預訂、並行盤點 | ST-01–ST-10、E16、E20、E21、F05、F07、F08、OR-01、N19 |
| R04-45–53 | 多欄搜尋及精確優先、所有狀態、排序、快速改價、批量選取／改價／補貨／上下架／分類、封存歷史 | E15、E04、E05、E19、E20、E21、OR-*、ST-* |
| R04-54–63 | CSV／現有 XLSX 模板、自動欄名、重複 SKU、庫存更新方式、預覽、原子提交、防重複、SKU 匯出 | E12、ST-03–ST-06、OR-05–OR-09、G 相關匯出、E15 |

以上只係主題對照，實際逐項要求及狀態睇對應 Tracker 列；決策唔會自動提升任何 ID。

## 5. 最新本機證據及阻礙

- 2026-12-16 Stage A（code `7e2dc67`）：`test_commercial_codes` 10/10 PASS；完整 Python suite 376 tests OK (skipped=61)；`node test.cjs` 48 groups PASS；`merchant_ui.cjs`、`specs.cjs`、`workbook.cjs` exit 0；`build_frontend.py` 無 generated diff。
- Chromium（Playwright、loopback HTTPS）：`tests/p2_browser.cjs` 兩條 flow PASS，包括 admin 優惠碼修訂→v2→版本紀錄→CSV。只因最新 main 行為更新過時測試假設（登入導覽 race、預設散客「散客」、相似客戶 keepDistinct、merchantActorV1 比較、Windows SQLite 連線清理），冇放寬 coupon assertions。
- 2026-12-16 F14／PAY-04：`server/test_payment_reversal_api.py` 2/2 PASS（owner 沖銷、editor 同 wrong actor 被拒、原款不可改、同 operation replay、第二個 operation 重複沖銷被拒、兩個並行沖銷只有一個 200）；相關 Python 33/33 PASS；`test.cjs` 49 groups PASS（加跨月沖銷報表：原款及沖銷都由 `effectiveMoney` 排除，重新收款才計入）。仍欠完整 UI dialog browser、真機及 exact-commit CI。
- 2026-12-16 F15／OR-06：`server/test_partial_cancel_api.py` 1/1 PASS（hold 單 quantity-only 部分取消、itemChanges snapshot、replay duplicate、stale 409、quantity increase／paid 400）；F15／OR-06 維持 PARTIALLY IMPLEMENTED，paid／preorder／expiry race、browser／真機未驗。
- 2026-12-16 F15／OR-06 並行：`test_partial_cancel_api` 2/2 PASS；兩個並行 partial cancel 同 revision 只有一個 200、一個 409，最終只有一個 itemChanges、stock 不變（commit `458b410`）；仍維持 PARTIALLY IMPLEMENTED。
- 2026-12-16 F15／OR-06 expiry race：`test_partial_cancel_api` 3/3 PASS；到期 hold 的舊 revision partial cancel 回 409、state=expired、revision+1、qty／同 stock 不變、冇 itemChanges；新 revision 重試 400（commit `2443068`）。仍欠 paid／preorder、browser／真機、CI。
- 2026-12-16 F27：新增 `server/test_receipt_fencing_api.py` 1/1 PASS：兩個獨立 owner session、同一 operation 並行同 payload → 200/200 同一 revision、只有一次 commit；reconcile 都係 committed；同 op 改 payload 409；stale revision 409；新 op 後另一 session 見到更新（commit `a8af562`）。F27 仍 PARTIAL，欠真正多進程 worker／斷網重試／CI。
- 2026-12-16 F28／OR-01：新增 `server/test_direct_hold_parity_api.py` 1/1 PASS：hold 佔用最後一件後，rebase 的 direct unpaid 回 400、revision 不變；取消 hold 釋放後同一 direct 單回 200（commit `d3adee4`）。仍 PARTIAL，欠批量衝突／其他 race／orphan ledger／真機。
- 2026-12-16 UI 用語：R04「貨品」統一（commit `8279346`）— ui.js 51、admin 5、landing 3、core 4 處正式文字改為貨品；舊 CSV alias「商品編號／商品名稱」保留相容；PWA cache v36。`test.cjs` 49 groups、merchant_ui、specs exit 0、landing 5 widths PASS；browser.cjs 因其他 stale locator 未完成（owner 指示跳過）。UX-NAV-07／UX-VIS-10 → PARTIALLY IMPLEMENTED；未新增 VERIFIED。
- 2026-12-16 R04 排序：`ui.js` 新增貨品排序（最近更新預設、名稱、庫存、價格、建立日期）；`core.js` upsert 新增 updatedAt 並保留 createdAt；`test.cjs` 49 groups、merchant_ui（五種 sort + updatedAt）PASS；PAGE-UX-10 更新證據（仍 PARTIAL）。commit `e2eefd1`。
- 2026-12-16 R04 批量改價：`core.js` `bulkPriceAfter()` + `ui.js` modal 新增指定新價／固定差額／百分比（可負）三種模式、整數港仙及預覽；`node test.cjs` 50 groups、merchant_ui、specs exit 0；E06 更新證據（仍 PARTIAL）。commit `ec3b3fb`。
- 2026-12-16 cycle_limit 調查：UI 顯示「最多 N 期」但 quote/consume 只受 max_uses／per_shop_limit／max_shops 限制，未計 per-cycle entitlement；owner A/B cycle model 未決。J07／J08 由 VERIFIED 降回 PARTIAL，CP-02 保持 pending，CP-01 只 claim DB schema。
- 2026-12-16 R04-39 庫存調整原因：manual edit 分類（盤點／補貨／損壞／遺失／退貨／其他）＋說明，client/server 驗證 legacy；test.cjs 51 groups、test_specs 11 OK；PWA v40；commit `b16eed2`；E10 still PARTIAL。
- 2026-12-17 G15：server role boundary／viewer projection／private docs images backups／revoke 測試 25 tests PASS（staff 9、workspaces 5、access_guards 11）；P0 72 VERIFIED。
- 2026-12-17 N24：CSV formula prefix／控制 whitespace quote 安全測試、source preserved、all CSV download 經 csv() review；commit `0a5a163`；P0 71 VERIFIED。
- 2026-12-17 G07：IG／WhatsApp 選填 validation、contact export、清除、viewer 權限 test PASS；commit `b004d77`；P0 70 VERIFIED。
- 2026-12-17 G06：客戶常用 shipping 明確選用、切換客人清空、原單 snapshot 不更新 browser PASS；commit `6bfb762`；P0 69 VERIFIED。
- 2026-12-17 I12：unpaid／partial／cancelled 唔出收款通知、dm stale 拒絕 test PASS；commit `cd877d6`；P0 68 VERIFIED。
- 2026-12-17 I11：全部 18 個回覆 template 無 address／phone／note／proof／cost leak，custom variables 拒絕 test PASS；commit `037b05a`；P0 67 VERIFIED。
- 2026-12-17 G12：customer CSV import UI 上傳／mapping／preview／consent／二次重複提示／owner-only browser PASS（CRM flag test server opt-in）；commit `007832b`；P0 66 VERIFIED。
- 2026-12-17 G02：CRM order origin persistent across changes、stale/deidentified 拒絕、viewer block VM PASS；commit `ddbf80a`；P0 65 VERIFIED；PWA v65。
- 2026-12-17 G13：客戶 CSV 匯出 UI 3/6 欄、contact opt-in、server audit basic／contacts test PASS；commit `8ea69ae`；P0 64 VERIFIED。
- 2026-12-17 L03：channel catalog 改名後 CSV 仍用 snapshot 名、全 11 欄對 stats browser PASS；commit `9e08009`；P0 63 VERIFIED。
- 2026-12-17 G10 correction：port 8959 run 遺失 G10 assertions，已於 `18e332c` 補回，port 8961／8963 PASS。
- 2026-12-16 L04：多次部分退款逐月、channel snapshot 原名、累計退款 600 test PASS；commit `c301ab2`；P0 62 VERIFIED。
- 2026-12-16 G05：deposit／reverse／partial＋full refund／cancel due recompute、other-shop isolation test PASS；commit `4a5da4e`；P0 61 VERIFIED。
- 2026-12-16 G10：新開單相似客戶 warning（只姓名、不 leak 電話）＋ keepDistinct confirm＋browser PASS；commit `5d3e79d`；P0 60 VERIFIED；PWA v64。
- 2026-12-16 L13：CSV「成本已核實」optional 欄雙向 roundtrip、舊 CSV fallback、mapping/loadCSV 實作＋browser PASS；commit `8cc9574`；P0 59 VERIFIED；PWA v63。
- 2026-12-16 L08：repeat-customer stable-ID period boundary 及 analytics CSV 對帳 browser PASS；commit `aadde8e`；P0 58 VERIFIED。
- 2026-12-16 L16：庫存估值 CSV 逐行對 currentValuation、預訂預留與未知成本 gap browser PASS；commit `8eb89fc`；P0 57 VERIFIED。
- 2026-12-16 L12：營運報告 A4 PDF 多頁、篩選 period label、HKD、無敏感欄 browser PASS；commit `c598816`；P0 56 VERIFIED。
- 2026-12-16 G04：CRM 跨期 totals 對 advancedStats、legacy 不合併同名、part refund／full refund PASS；commit `e97b074`；P0 55 VERIFIED。
- 2026-12-16 L11：年度 12 月總結、跨年退款、全年 CSV 對 advancedStats browser PASS；commit `505eb7d`；P0 54 VERIFIED。
- 2026-12-16 G03：legacy 無收款日期→null／未有購買、HKT 2027-01 收款、全退後 null CRM PASS；commit `5ede23b`；P0 53 VERIFIED。
- 2026-12-16 L10：比較報表零分母「未有可比較基數」、HKT New Year boundary 2027-01 vs 2026-12 browser PASS；commit `17594ac`；P0 52 VERIFIED。
- 2026-12-16 L09：跨年空期間、channel 空狀態、analytics/channel CSV range 一致 browser PASS；commit `8372e13`；P0 51 VERIFIED。
- 2026-12-16 F24：收據／未收款單 HKD/disclaimer、print DOM 私隱、break-inside、A4 page.pdf、390px print browser PASS；commit `cbafc3b`；P0 50 VERIFIED。
- 2026-12-16 F17：memo 私有內容不進 publicOrders／default replies／customers export，erase 清 internalHistory，backup owner-only；commit `b9f3a86`；P0 49 VERIFIED。
- 2026-12-16 F20：複製舊單草稿 reload 恢復（sessionStorage cart/draftId、可售重驗、登出清）＋390px browser；commit `4ad5a26`；P0 48 VERIFIED。
- 2026-12-16 F19：訂單時間線 address reason、payment/move/HKT/legacy actor assertions；browser 8944；commit `6174dc7`；P0 47 VERIFIED。
- 2026-12-16 E20：補貨 insight short history／partial-full refund／return unit＋不足樣本 UI/CSV browser PASS；commit `2b12c83`；P0 46 VERIFIED。
- 2026-12-16 E19：供應商聯絡／指派／owner-only CSV browser 同 role matrix PASS；commit `78cb167`；P0 45 VERIFIED。
- 2026-12-16 E01：category＋tag 多選 filter、UI 指派／手機 browser PASS；commit `4f1383a`；P0 44 VERIFIED。
- 2026-12-16 E06：bulk price/cost preview、mobile、歷史 order 不變、stale 拒絕 browser PASS；commit `a606baf`；P0 43 VERIFIED。
- 2026-12-16 E05：variant batch preview／price/cost／mobile／cancel／stale atomic＋50 組合；browser full exit 0；commit `0c13bcb`；P0 42 VERIFIED。
- 2026-12-16 E04：copy product duplicate SKU UI＋390px browser acceptance；browser full exit 0；commit `718a682`；P0 41 VERIFIED。
- 2026-12-16 CP-04：admin 建立前 server 只讀預覽（Pro/Max quote、零元 warn、duplicate 拒絕）；commercial tests 11 + p2 preview PASS；commit `38ebac5`；P0 40 VERIFIED。
- 2026-12-16 RD-04：admin 兌換碼 copy／搜尋／CSV、logout 清理；p2 browser exit 0；commit `171751e`；P0 39 VERIFIED。
- 2026-12-16 RD-02：admin 建 service code→merchant 兌換 input→preview（權益、期限）→返回→確認→記錄 E2E；p2 browser exit 0；commit `e074b33`；P0 38 VERIFIED。
- 2026-12-16 UX-VIS-05：可用 outline icon stroke 統一 1.8；static test PASS；commit `19a0283`；UI/UX 42 VERIFIED。
- 2026-12-16 UX-NAV-07：paid 狀態統一「已付款待交收」（states/orderStatus/overview/shipping/CRM/landing），加 VM/static test；commit `cda6d7a`；UI/UX 41 VERIFIED。
- 2026-12-16 UX-VIS-04／06：review current 1366 screenshot、box-shadow none 規則、workbench 先於 charts；visual/density acceptance PASS；commit baseline `7fb0a60`；UI/UX 40 VERIFIED。
- 2026-12-16 PAGE-UX-11：商品詳情圖片點開大圖（owner／viewer）及 img 失敗 fallback；browser zoom/fallback assertion PASS；commit `3c4754d`；UI/UX 38 VERIFIED。
- 2026-12-16 UX-FEED-08：stock list／shipping／CRM 空狀態加 role-aware CTA（新增／匯入／清 filter；viewer 無寫入）；VM test PASS；commit `b3ad5a2`；UI/UX 37 VERIFIED。
- 2026-12-16 PAGE-UX-21：手機圖表 tick/date 10→12px＋390px browser readability assertion；month quick buttons 及 cross-month tests；commit `55ff452`；UI/UX 36 VERIFIED。
- 2026-12-16 UX-FEED-05/06：server_time 確認 last sync、header 最後同步時間、offline banner 及修改阻擋；browser offline→online assertion PASS；commit `d3bbce5`；UI/UX 35 VERIFIED。
- 2026-12-16 UX-TBL-07：bulk dispatch／listing／tag 加 live selected count（範圍只限本表／本頁）；browser full + p2_browser exit 0；commit `b29c462`；UI/UX 33 VERIFIED。
- 2026-12-16 PAGE-UX-17：order change actor 欄位＋timeline 顯示；並加更改登入電郵流程（新地址確認前舊 email 仍有效）及移除 unused team-member UI；commit `d716308`；UI/UX 32 VERIFIED。
- 2026-12-16 UI/UX 重審 batch：UX-NAV-01／05／06、UX-BTN-07／08、UX-FORM-03／06、UX-TBL-03、UX-MOB-06、PAGE-UX-12、PAGE-UX-22 → VERIFIED；UI/UX 31 VERIFIED；total 72；fast suites + current browser full suite PASS。
- 2026-12-16 PAGE-UX-16：訂單清單加 4 種排序、整列 click/Enter、25/page pagination test、per-tab scroll memory；VM tests PASS；commit `bafeaed`；UI/UX 20 VERIFIED。
- 2026-12-16 PAGE-UX-13：catalogue toolbar 加「掃描條碼」入口（之前 scan UI dead code）及常用／最近貨品 chips；VM test PASS；commit `499e849`；UI/UX 19 VERIFIED。
- 2026-12-16 PAGE-UX-18：current `tests/p2_browser.cjs` full suite exit 0 PASS（CRM／autocomplete／legacy order／CSV）；PAGE-UX-18 升 VERIFIED；UI/UX 18。
- 2026-12-16 UX-TBL-01/02：customer／shipping search 加清除按鈕，空狀態分開 no-data vs no-match 並提示下一步；VM test PASS；commit `cb5969a`；UI/UX 17 VERIFIED。
- 2026-12-16 PAGE-UX-15：訂單成功頁加『可售更新』panel（每行 quantity／最新可售）；VM test hold qty2 from stock5→可售3，created=false 無 panel；commit `546a9ab`；UI/UX 15 VERIFIED。
- 2026-12-16 PAGE-UX-23：修好 coupon quote closure（attempt===quoteVersion），新增「移除優惠碼」及 remaining_total／remaining_shop 顯示；VM test PASS；commit `3d54feb`；UI/UX 14 VERIFIED。
- 2026-12-16 PAGE-UX-24：修好 `commercialAccount` dead entry（settings／billing 有「我的兌換及權益」）、redeem modal 加 not-a-discount copy、成功後自動開 records；VM test PASS；commit `fe6f2b9`；UI/UX 13 VERIFIED。
- 2026-12-16 UI/UX evidence audit：按 owner CI waiver 把 UX-NAV-02、UX-NAV-03、UX-MOB-07、UX-TBL-09、UX-FEED-07、PAGE-UX-09、PAGE-UX-10、UX-VIS-08、UX-BTN-04、UX-BTN-05、PAGE-UX-14、PAGE-UX-19 升為 VERIFIED（8 high-confidence + 4 code-review-backed）；UI/UX 由 0 到 12。其餘 partial/NR gaps 已記錄。
- 2026-12-16 本地驗證批次 4（p0 evidence audit）：J10、BIL-03、L02、CP-06 由 pending、DM-01、L01 由 partial 升為 VERIFIED；J13、J12 因 notification/manual_exception 及 image decode 真缺口降回 PARTIAL。browser.cjs full suite 本機 PASS。
- 2026-12-16 R04-16 複製貨品：copyProduct 保留相片／extraImages／art／groupIds，duplicate UI 不再清除相片；test.cjs 50 groups PASS；E04 remains PARTIAL；PWA v39；commit `584f888`。
- 2026-12-16 本地驗證批次 3：CP-03 名額原子預留、J14 管理員批准開通、J19 續費恢復、RD-01 Service Redemption DB 由 IMPLEMENTED — TESTS PENDING 升為 VERIFIED（test_commercial_codes 10/10、test_billing OK、code review）；冇新增 CI claim。
- 2026-12-16 E15 follow-up：修補舊 SKU 重用造成精確搜尋歧義 — `skuHistory` client/server shape validation + sku/barcode/history 全域唯一；新 `SkuHistoryTests` 及 merchant_ui test PASS；PWA v38；commit `acb8b11`。
- 2026-12-16 本地驗證批次：E12 CSV 錯誤下載、F10 未收款改單、G01 CRM 歷史訂單、G16 交收資料複製按本地測試及 code review 升為 VERIFIED；新增 clipboard denial fallback test（commit `33b71e1`）。
- 2026-12-16 貨品詳情：`ui.js` 詳情 modal 顯示 barcode、狀態、低庫存提示線、成本（viewer 隱藏）、供應商及最近移動；`merchant_ui` VM detail test PASS；ST-03 按 owner CI waiver 升為 VERIFIED；commit `efef516`。
- 2026-12-16 R04 獨立條碼：`core.js`／`ui.js` 新增 optional barcode 欄（大寫 normalize、與任何 SKU／barcode 不可重複、server validation、精確 barcode 搜尋優先）；`node test.cjs` 50 groups、merchant_ui、specs、Python test_specs 9 tests PASS；E15 按 owner CI waiver 驗證；commit `a23250e`。
- 文件治理：23 份 tracked Markdown + 1 HTML 指南已盤點；109 個相對連結 0 失效（唯讀 audit）。新加入 v3.1 prompt 及 R01–R04 原文。
- **NOT RUN**：WebKit、實體 iPhone/Android、PostgreSQL（實驗）、staging、真 SMTP、備份異地還原演練。`[skip ci]` 額度限制下新 commit 冇 exact-head Actions。
- F11 已付款改單、定價／退款／保留政策等項目需 Kyle 批准；P3、真部署、真收費、真商戶聯絡不做。

## 6. 下一步（依賴順序；P0 未完成前唔擅自做 P1/P2/P3）

**Owner 2026-12-16 澄清：冇固定日期；工作會持續直到全部 P0 及 92 個 UI/UX（64 微項 + 28 PAGE-UX）完成。** Timeline 已加 `uiux-system-language`、`uiux-screens-mobile-a11y` 及完成路線圖。按實際測試記錄進度；`[skip ci]` 期間唔會虛報 VERIFIED。次序：F15 remaining → F27/F28/OR-01 → ST-02/N19 → R04 catalogue／圖片／庫存／匯入匯出 → 報表／CRM → UI/UX 92 項 → backup/security → full regression。

1. 完成 v3.1 §0.1 文件治理（本摘要、docs/README 完整索引、HANDOFF／DEEPSEEK_HANDOFF 去重、歷史文件標示、R01–R04 → Tracker ID 對照）。
2. 依 owner 2026-12-16 指示（**經手人閉環不是本輪焦點**）：F14／PAY-04 本機測試已完成、待 browser／CI；F15／OR-06 已有 hold partial-cancel WSGI 證據，接續 **paid／preorder／expiry race**、並行 rollback 及逐筆對帳。F11 只記錄政策門檻，不實作。
3. 核心交易安全回歸：**F27、F28、OR-01、ST-02、N19**——跨裝置／worker、最後一件並行、重複提交、留貨到期競爭、無孤兒 ledger、庫存三數一致；`[skip ci]` 期間用本機實測，待 quota 恢復再要 exact-head CI。
4. 按 R04 落實貨品／SKU／圖片／庫存／搜尋／批量／匯入匯出（映射現有 P0 IDs）；再做工作台、CRM、寄件、日結報表、Onboarding。
5. 最後：N05–N07 備份還原、安全／效能／staging 及正式放行檢查。Kyle 未獨立批准前唔部署、唔收費。

## 7. 文件導讀（現行 vs 歷史）

| 文件 | 角色／狀態 |
|---|---|
| [README](../README.md) / [docs/README.md](README.md) | 專案入口；docs/README 係完整索引 |
| [AGENTS](../AGENTS.md) | 開發規則、ID 驗收、build／commit／安全 |
| [Master Plan](../Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md) / [Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) | 需求權威／唯一逐 ID 狀態及證據（488 項） |
| [HANDOFF](../HANDOFF.md) / [DEEPSEEK_HANDOFF](../DEEPSEEK_HANDOFF.md) | HANDOFF 頂部係最新交接；本文歷史按日期保留 |
| [v3.1 執行指示](../Tallymint_Full_Product_Refinement_Master_Prompt_v3.1.md) | 最新全產品精修／安全／批次指示 |
| [R01](../Tallymint_Product_Owner_Decisions_R01.md)／[R02](../Tallymint_Product_Owner_Decisions_R02.md)／[R03](../Tallymint_Product_Owner_Decisions_R03.md)／[R04](../Tallymint_Product_Owner_Decisions_R04.md) | 產品負責人決策；R04 五項覆蓋 R03 衝突；非驗收證據 |
| [UI/UX Standard](UI_UX_DESIGN_STANDARD.md) | Owner 批准設計方向；未代表功能完成 |
| [UI Audit（2026-12-14）](UI_UX_AUDIT.md)／[Workflow Audit（2026-12-16）](MERCHANT_WORKFLOW_AUDIT.md)／[P0 Acceptance（6a88905）](P0_COMMERCIAL_ACCEPTANCE_REPORT.md) | **歷史快照**；文字可能已被及後批次取代，現況以 Tracker 為準 |
| [Test Report](TEST_REPORT.md)／[Changelog](CHANGELOG.md) | 累積測試證據／版本歷史（歷史紀錄） |
| [Working Status](WORKING_STATUS.html) | 2026-12-16 HKT 開發狀態快照（非驗收證明） |
| [Merchant Guide](MERCHANT-GUIDE.md)／[Pilot](../PILOT.md)／[Email Guide](EMAIL-GUIDE.html) | 店主手冊、試點安排、電郵操作 |
| [Architecture](../CLOUD_ARCHITECTURE.md)／[Migration](MIGRATION.md)／[Rollback](ROLLBACK.md)／[PG Recovery](POSTGRES_RECOVERY.md) | 系統架構、資料相容、回退及實驗 PostgreSQL 演練 |
| [VPS](VPS.md)／[Deployment Checklist](DEPLOYMENT_CHECKLIST.md)／[V1 Release Acceptance](V1_RELEASE_ACCEPTANCE.md) | 上線手冊、部署演練／放行條件；目前 NO-GO |

## 8. 開發方式

文件整理唔取代功能驗收。每批：核實最新 main／dirty worktree → 用 `python task_queue.py` 取 bounded context → 修改 canonical source／server → 實際跑相關測試、browser、concurrency／restore → `python build_frontend.py`（不要直接改 `Tallymint.html`／`web/index.html`；前端改動同步 `web/sw.js` cache）→ 更新 Tracker 每列及 HANDOFF → `python validate_tracker.py` → scoped commit／push main → 核對 exact-head Actions。`[skip ci]` 期間如實記錄 NOT RUN，不假報 CI；未達 Definition of Done 不升 VERIFIED。

只改 `page.html`、`ui.js`、`core.js`、`web/admin.html`、`web/landing.html`、`server/` 等來源；測試用虛構資料；唔改正式 DB、唔真收費、唔對外商戶聯絡。

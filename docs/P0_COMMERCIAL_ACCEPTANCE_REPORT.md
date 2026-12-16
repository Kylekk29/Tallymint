# P0 商業驗收紀錄

> **歷史快照（6a88905，2026-12-16）**：本頁只保留當時批次嘅本機證據；其中靜態狀態／數字（例如未審查項目）已被及後批次取代。現行狀態只以 [Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) 為準；整理本頁冇新增任何 VERIFIED。Production 仍 NO-GO。

2026-12-16 · 基線 6a88905 · 渠道 81896b4 · 商品 97e10f4 · CRM af8bab5。正式上線暫緩。

本輪逐項結果見下表。其餘 ID 的狀態、證據及待辦以 [完整 Tracker](COMMERCIAL_DEVELOPMENT_TRACKER.md) 為準。未執行新提交 CI，未新增 VERIFIED。

| ID | 本機通過範圍 | 測試 | 仍需驗收 |
|---|---|---|---|
| E12 | 本機 PASS（限所列情境） CSV 錯誤下載列出原行、數值欄名及位置，隔離公式、空行、多行、重複及短行 | test.cjs + Chromium download | 尚待 WebKit 下載及角色測試 |
| E15 | 本機 PASS（限所列情境） 5000 SKU 搜尋涵蓋全形、精確優先、中文多詞、舊 SKU、空結果及重設 | merchant_ui.cjs stockRows | 實機渲染及掃描效能 |
| F05 | 本機 PASS（限所列情境） 無收款可建立留貨 | test_normal_unpaid_hold | 實機及到期通知 |
| F08 | 本機 PASS（限所列情境） 到期後拒絕重新啟用原留貨 | test_expiry_cannot_resurrect | 重新確認庫存的完整介面 |
| F10 | 本機 PASS（限所列情境） 保留未付款改單原價及歷史，限制已付款改單 | test_order_amendment | 並行及手機改單 |
| F12 | 本機 PASS（限所列情境） 定額、百分比、運費排除和分攤對帳 | test_order_pricing + Chromium | 多次退款及真機 |
| F13 | 本機 PASS（限所列情境） 訂金尾數、交付限制與重複檢查 | test_payment_ledger | 分次付款跨裝置及更正 |
| F16 | 本機 PASS（限所列情境） 退款與退貨獨立，限制累計退貨件數 | test_independent_return_api_receipt_and_quantity_cap + Chromium | 逐行部分退款分攤及實機 |
| G01 | 本機 PASS（限所列情境） 同名客戶按 ID 分隔，26 張訂單分兩頁 | merchant_ui.cjs crmDetail | 原單跳轉返回及手機 |
| G16 | 本機 PASS（限所列情境） 複製前重查店舖、權限、封存和電話變更 | merchant_ui.cjs crmShippingCopy | 真機剪貼簿及拒絕權限 |
| J10 | 本機 PASS（限所列情境） 伺服器定價和付款請求期限 | test_server_priced_request_coupon_reserve_and_expiry | 正式 FPS 資料須批准 |
| J12 | 本機 PASS（限所列情境） 私有證明審核、錯誤請求及備份 | test_billing | 實際儲存及保留政策 |
| J13 | 本機 PASS（限所列情境） 拒絕後釋放優惠及禁止重用 | test_rejection_releases_coupon_and_blocks_reuse_of_request | 拒絕原因介面及通知 |
| J14 | 本機 PASS（限所列情境） 兩管理員同時批准只延長一次 | test_concurrent_admin_approval_extends_only_once | 實機 MFA 審核流程 |
| J19 | 本機 PASS（限所列情境） 續期後重啟仍可操作 | test_expired_shop_can_pay_restore_access_and_state_survives_restart | 完整角色矩陣 |
| L01 | 本機 PASS（限所列情境） 自訂渠道改名封存保留快照及跨店限制 | test_sales_channels + Chromium | 不同裝置停用同步 |
| L02 | 本機 PASS（限所列情境） 雙裝置重新載入後最近渠道一致，預設未指定 | Chromium channelPicker | 最近三項排序及停用 |
| L03 | 本機 PASS（限所列情境） 報表及 CSV 按開單時自訂名稱分列，保留 ID | test.cjs channel rename + Chromium CSV | 改名後 CSV 原單核對 |
| L04 | 本機 PASS（限所列情境） 跨月部分退款歸原名，按事件日彙總 | test.cjs channel rename | 多次部分退款逐筆核數 |
| L05 | 本機 PASS（限所列情境） 未分攤退款及未知成本不顯示毛利 | test.cjs channel report + merchant_ui.cjs | 逐行部分退款成本分攤 |
| L09 | 本機 PASS（限所列情境） 香港跨年及同日首尾包含 | test.cjs reportDateRange | 跨年匯出、空期間介面 |
| BIL-03 | 本機 PASS（限所列情境） 報價過期拒絕直接批准 | test_quote_expired_before_approval_goes_to_manual_exception | 人工例外完整流程 |
| CP-01 | 本機 PASS（限所列情境） 優惠建立及權限 | test_coupon_creation_quote_roles_limits_and_no_side_effects | 歷史版本遷移 |
| CP-02 | 本機 PASS（限所列情境） 報價不應消耗名額 | test_coupon_creation_quote_roles_limits_and_no_side_effects | 續期原價顯示 |
| CP-03 | 本機 PASS（限所列情境） 預留、釋放及重放 | test_coupon_reservation_quota_release_and_idempotency | 跨裝置到期邊界 |
| CP-06 | 本機 PASS（限所列情境） 錯誤輸入及警報 | test_validation_and_alert_on_bad_inputs | 限流及資格矩陣 |
| RD-01 | 本機 PASS（限所列情境） 最後名額跨店競爭只成功一次 | test_two_shops_race_for_last_redemption_slot_only_one_wins | 明碼生命週期核查 |
| RD-02 | 本機 PASS（限所列情境） 兌換重放及重啟保留權益 | test_redemption_plan_days_atomic_replay_quota_and_restart | 預覽確認及返回 |
| RD-06 | 本機 PASS（限所列情境） 跨方案衝突及停用限制 | test_cross_plan_conflict_paused_revoked_and_service_usage | 正式疊加規則確認 |


## 新功能及驗收邊界

| ID | 實作 | 程式提交 | 相關證據 | 待驗收 |
|---|---|---|---|---|
| F07 | 未到期留貨延長、原因、舊期限及追加紀錄 | 84a9a45 | Chromium 手機延長、test_reservation_guard、取消競爭 PASS | 實機及自動 expiry worker 同時執行 |
| F17 | 內部備註及編輯歷史、刪除個資時移除 | 384abc7 | Chromium 儲存、actor 及公開投影測試 PASS | 備份及匯出私隱核查 |
| F18 | 批量加標籤、個別修改及搜尋 | 384abc7 | Chromium 加標籤及篩選 PASS | 標籤目錄封存及舊單保留 |
| F19 | 香港時間開單、修改、付款、庫存及備註時間線 | 384abc7 | JS build PASS，時間線逐項 NOT RUN | 舊紀錄缺操作人及時間，原始事件跳轉 |
| F20 | 按現價複製為暫存購物籃，重新確認客戶及付款 | 384abc7 | test.cjs 新 ID、價格及不足庫存 PASS | 重載草稿及手機覆核 |
| E04 | 複製商品重新輸入現貨及貨號 | 06a8afd | test.cjs 不繼承舊庫存和 SKU PASS | 手機建立、圖片選擇及重複 SKU |
| E05 | 最多三軸五十款組合，預覽可調個別價錢及成本 | 06a8afd | test.cjs 組合、限制及重複 PASS | 手機、大批並行及取消 |
| E06 | 售價及成本獨立預覽與同次提交 | 753d10c | JS build PASS，成本改價 UI NOT RUN | 手機及改價對開單競爭 |
| E08 | 批量到貨輸入增量與原因，檢查批次及操作者 | 753d10c | test_specs 重複批次與負數拒絕 PASS | 斷線、重試及在途數量核對 |
| E09 | 共用盤點草稿及差異確認，允許零庫存 | 753d10c | test_specs 草稿及過期數量驗證 PASS | 裝置競爭、重啟及無差異確認記錄 |
| E10 | 到貨及盤點異動保存批次、操作人及原因 | 753d10c | test_specs actor 及差異 PASS | 其他舊寫入途徑不一定具操作人 |
| E01 | 商品分類及標籤可改名封存及篩選 | 5ea7ff0 | test_specs 跨店無效參照及封存 PASS | 多選組合及手機實測 |
| E19 | 供應商聯絡、連結、封存及店主 CSV | 5ea7ff0 | test_staff 角色回歸 PASS，供應商匯出 NOT RUN | 匯出及聯絡權限核查 |
| E21 | 庫存異動分頁、原單及 CSV | 5ea7ff0 | JS build PASS，異動下載 NOT RUN | 舊資料缺口及大量異動對帳 |


## 新功能及驗收邊界

| ID | 實作 | 程式提交 | 相關證據 | 待驗收 |
|---|---|---|---|---|
| E02 | 主圖及五張附圖、排序、店舖 hash 校驗及備份引用 | 6eadbf0 | test_specs、test_backup、test_workspaces 圖片測試 PASS | 真機上載、配額及孤立檔清理 |
| E03 | 置中方裁、相片方向、JPEG 壓縮、HEIC 提示 | 6eadbf0 | 建置 PASS，裁剪真機 NOT RUN | 多機型方向、取消及手動選區 |
| E11 | 最近 500 批來源摘要、再次匯入確認及伺服器追加檢查 | 78bc2c2 | test_specs 重複確認 PASS | 兩裝置同時提交及 HTTP 無 Web Crypto 的後備 |
| E13 | 單頁 XLSX 本機解壓及共同商品預覽 | 78bc2c2 | workbook.cjs 壓縮、稀疏列、文字貨號、拒絕公式 PASS | 大型檔、Safari、完整入庫流程 |
| F24 | 以原單快照列印訂單或收款收據 | 2c9cb80 | 建置 PASS，實際列印 NOT RUN | 分頁、裝置及 PDF 內容核對 |
| G03 | 最後收齊款項日排除全退 | 0160fa2 | test.cjs CRM 日期 PASS | 舊單缺收款日期 |
| G04 | 已收齊單數、淨額及已交付消費 | 0160fa2 | test.cjs 淨額 PASS | 跨期核數 |
| G05 | 扣訂金待收及歷史明細入口 | 0160fa2 | test.cjs 訂金 PASS | 更正及退款規則 |
| G08 | 客戶標籤、搜尋及清除 | 0160fa2 | test.cjs 標籤 PASS | 批量管理及完整私隱核查 |
| G09 | 按獨立客戶 ID 標記多次購買 | 0160fa2 | test.cjs 已付款及退款 PASS | 自訂期間名單及實機 |
| G10 | 同店名稱及聯絡重複提示，不自動合併 | 0160fa2 | test.cjs 重複提示 PASS | 新開單入口及隱藏聯絡資料 |
| G12 | 對應欄位、錯誤行、相似提示及全批建立獨立 ID | 0160fa2 | test.cjs 預覽隔離 PASS | 完整 CSV UI、二次匯入及角色 |
| G13 | 店主匯出預設最少欄位、聯絡選填及審計 | 0160fa2 | test_sales_channels 客戶匯出、跨店、員工拒絕 PASS | 下載與審計實機核對 |
| L06 | 銷量排行、未售出有貨商品及 CSV | 2c9cb80 | test.cjs 未售出 PASS | 部分退貨淨件數及期間收入排名 |
| L07 | 按款式 ID、SKU 及規格快照排名 | 2c9cb80 | 建置 PASS，逐規格清單 NOT RUN | 退貨及規格變更驗收 |
| L08 | 已識別買家分母及期間回購率 | 2c9cb80 | test.cjs advanced analytics PASS | 邊界客戶及匯出比對 |
| L10 | 本月至今日與上月全月差額及比例 | 2c9cb80 | 建置 PASS，跨年介面 NOT RUN | 零分母及時區實機核對 |
| L11 | 按年列出各月收入、現金、支出及 CSV | 2c9cb80 | test.cjs 年度跨月訂金 PASS | 歷史退款及全年對帳 |
| L12 | 按畫面列印及系統另存 PDF | 2c9cb80 | 建置 PASS，PDF NOT RUN | 多頁內容及實體裝置 |
| L13 | 已確認零成本及未知成本分開，保留成交快照 | 2c9cb80 | test.cjs 已確認及未知零成本 PASS | CSV 雙向標記、舊客戶端相容 |
| L15 | 手動支出分類及期間彙總 | 2c9cb80 | test.cjs 支出分類 PASS | 固定支出與週期管理 |
| L16 | 按實物數量估值，包含下架品並分開未知成本 | 2c9cb80 | test.cjs 實物與未知件數 PASS | 預訂預留及 CSV 逐項核對 |

## 未驗收項目索引

### PARTIALLY IMPLEMENTED (78)

A06、A11、C09、C16、D12、E01、E02、E03、E04、E05、E06、E08、E09、E10、E11、E13、E19、E21、F05、F07、F08、F12、F13、F16、F17、F18、F19、F20、F24、F27、F28、G02、G03、G04、G05、G08、G09、G10、G12、G13、G14、J04、J18、J21、K04、L01、L03、L04、L05、L06、L07、L08、L09、L10、L11、L12、L13、L15、L16、N01、N02、N03、N17、N18、DB-03、DB-07、BIL-02、BIL-06、AUTH-04、DM-01、ST-01、ST-06、OR-01、OR-02、OR-03、PAY-01、SEC-01、SEC-06

### IMPLEMENTED — TESTS PENDING (21)

E12、E15、F10、G01、G16、J10、J12、J13、J14、J19、L02、BIL-03、CP-01、CP-02、CP-03、CP-04、CP-06、RD-01、RD-02、RD-04、RD-06

### NOT REVIEWED (81)

A09、C10、E16、E20、F11、F14、F15、G06、G07、G15、I11、I12、K16、K17、K18、K19、L14、M02、M05、N04、N05、N06、N07、N08、N09、N10、N13、N14、N15、N16、N19、N22、N24、N25、N26、DB-01、DB-02、DB-05、TR-01、TR-02、TR-03、AUTH-01、AUTH-02、AUTH-03、ON-01、ST-02、ST-03、ST-04、ST-05、ST-07、ST-08、ST-09、ST-10、OR-05、OR-06、OR-07、OR-09、CRM-02、CRM-03、CRM-04、PAY-02、PAY-03、PAY-04、MSG-02、FIN-01、FIN-02、FIN-03、FIN-04、ADM-01、ADM-02、ADM-03、SEC-02、SEC-03、SEC-04、SEC-05、OPS-01、OPS-02、OPS-03、QA-01、QA-02、QA-03

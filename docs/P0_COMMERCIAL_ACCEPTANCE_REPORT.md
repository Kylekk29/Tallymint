# P0 商業驗收紀錄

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

## 未驗收項目索引

### PARTIALLY IMPLEMENTED (44)

A06、A11、C09、C16、D12、E10、E21、F05、F08、F12、F13、F16、F27、F28、G02、G14、J04、J18、J21、K04、L01、L03、L04、L05、L09、N01、N02、N03、N17、N18、DB-03、DB-07、BIL-02、BIL-06、AUTH-04、DM-01、ST-01、ST-06、OR-01、OR-02、OR-03、PAY-01、SEC-01、SEC-06

### IMPLEMENTED — TESTS PENDING (21)

E12、E15、F10、G01、G16、J10、J12、J13、J14、J19、L02、BIL-03、CP-01、CP-02、CP-03、CP-04、CP-06、RD-01、RD-02、RD-04、RD-06

### NOT REVIEWED (115)

A09、C10、E01、E02、E03、E04、E05、E06、E08、E09、E11、E13、E16、E19、E20、F07、F11、F14、F15、F17、F18、F19、F20、F24、G03、G04、G05、G06、G07、G08、G09、G10、G12、G13、G15、I11、I12、K16、K17、K18、K19、L06、L07、L08、L10、L11、L12、L13、L14、L15、L16、M02、M05、N04、N05、N06、N07、N08、N09、N10、N13、N14、N15、N16、N19、N22、N24、N25、N26、DB-01、DB-02、DB-05、TR-01、TR-02、TR-03、AUTH-01、AUTH-02、AUTH-03、ON-01、ST-02、ST-03、ST-04、ST-05、ST-07、ST-08、ST-09、ST-10、OR-05、OR-06、OR-07、OR-09、CRM-02、CRM-03、CRM-04、PAY-02、PAY-03、PAY-04、MSG-02、FIN-01、FIN-02、FIN-03、FIN-04、ADM-01、ADM-02、ADM-03、SEC-02、SEC-03、SEC-04、SEC-05、OPS-01、OPS-02、OPS-03、QA-01、QA-02、QA-03

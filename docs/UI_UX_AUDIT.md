# Tallymint UI/UX audit — 2026-12-14

## Scope and evidence
Baseline main c5bc4d8 (P1 merge); exact head c8dfc73, CI 49195243211 and static security 49195243131 passed. Reviewed all 14 screenshots from browser artifact 16710271052: desktop/mobile landing, overview, demo order, first product, simple mobile product, login desktop/mobile, admin desktop/mobile and three public tracking views. Audited current merchant UI, styles, core flow interfaces, admin, landing and tracking source. Verified source hashes of core.js, ui.js and page.html against main; local baseline node test.cjs (21 groups), tests/merchant_ui.cjs and tests/specs.cjs passed. Screenshot review is not a real-device or human accessibility certification.

## Findings and changes
| Surface | Finding | Severity | Change |
|---|---|---|---|
| Overview | Mobile operations hidden below charts; cash labels and HK$ broken across lines | P1 | Task-first DOM order, stacked cash tiles, clear row buttons and recent order layout |
| Product catalogue | List mode implied every sale was a reservation; viewer right column wasted space | P1 | Use 加入訂單, 已預留; viewer single-column catalogue and read-only detail |
| Direct/hold checkout | Returning to cart discarded customer fields; duplicate submit/escape risk | P1 | Retain cart-specific fields only in volatile memory; reconfirm payment; guard active submit and focus errors |
| Orders | Search reset on render; all non-hold statuses green; no count | P1 | Persistent search, multi-word filtering, count, reset, time sorting and neutral/attention status styles |
| Customer | Search reset; vague result count | P2 | Persistent filter, result count and consistent 查看紀錄 |
| Fulfilment | Cross-page navigation could retain unrelated old search | P1 | Reset search when entering new queue, preserve when filtering within it |
| Cashbook/reports | Existing manual entry and gross margin/cash distinction retained; amounts not bank-confirmed | Review | Improve navigation and task detail; no accounting policy changes |
| Settings/permissions | Role descriptions contradicted server-side viewer projection; redundant viewer more menu | P0 UX/privacy | Correct descriptions, hide irrelevant routes, clear drafts on role/workspace reset |
| Modal | Errors below fold, keyboard focus lost, weak network feedback | P1 | Error focus/scroll, busy state, opener focus, single form submit |
| Admin | Mobile nav changed view without returning to top; errors offscreen | P1 | Skip link, focus heading and scroll, error focus and accessible alerts |
| Landing | Demo presented reservation as mandatory and unapproved price examples | P1 | Direct order/reservation choice; no speculative public price display |
| Public tracking | Existing status live region; refresh target small | P2 | 44px touch refresh and matching theme |
| Responsive/keyboard | Baseline only partial viewport coverage | P1 | Add all merchant pages at 320/390/820/1366; screenshots at 390/1366 |

## Verification and contrast follow-up
- First audit commit c24308b: full CI 49197984029 and static security 49197984013 passed, including Chromium checks across eight views at four widths (32 page/viewport combinations). Reviewed eight updated 390px screenshots from artifact 16710908588. These are synthetic screenshots, not physical-device testing.
- Measured outline contrast against white: merchant gold #e9a432 approximately 2.14:1; replace with #08785d approximately 5.45:1, and use #aff4ce on dark desktop sidebar. Admin and landing use the same dark green focus outline. Add computed outline-colour regression at four widths. This is a targeted contrast fix, not full accessibility certification. Initial follow-up CI 49198499841 exposed a test setup issue: pointer-mode programmatic focus did not activate :focus-visible. Updated regression to enter keyboard modality and assert :focus-visible, solid 3px outline and correct colour. Corrected follow-up CI pending.

## Constraints and further work
- Incremental audit, not WCAG 2.2 AA certification. Need screen-reader testing, zoom/reflow, high contrast, focus/target-size and colour contrast verification, Safari/WebKit and real devices. Focus restoration is best effort if a render replaces the opener.
- Measure clicks/time, real merchant feedback and large-catalog performance; screenshots are synthetic. No savings or revenue claims.
- PWA icon still uses older purple identity; review installed app branding separately. No new native client implied.
- Server expiry, independent post-refund return, restore rehearsal, production/legal review remain open. Editor remains broad trusted operational role. No live data, domain, billing or external messages changed.
- Merge only after exact CI passes.

## Earlier merchant workflow review (2026-12-14; historical, separate from the 2026-12-16 MERCHANT_WORKFLOW_AUDIT.md snapshot)

## 範圍與計劃
以 main 實際原始碼、HANDOFF、README、商戶手冊及 GitHub Actions 為準，優先驗收商戶每日開單、庫存、客戶、寄件及帳戶設定；不重寫現有技術架構、不部署正式環境。

| 工作 | 發現 | 修改與驗收 |
| --- | --- | --- |
| 快速開單／庫存 | 同頁操作混雜 | 分頁，保留共用庫存及本張訂單；唯讀角色只查貨。新增 9 頁響應式巡頁。 |
| 客戶檔案 | 原先輕量 CRM 欠寄件地址；開單選客不清晰 | 姓名、IG、電話、電郵、常用收件人及地址、備註；搜尋下拉或建立新客；本單寄件快照獨立。舊資料相容、不同 ID 不合併。 |
| 貨品下架 | 未有非破壞性下架 | 可重新上架，保留實物庫存和既有交易；新單／新批次服務端拒絕下架貨品；不納入補貨建議。 |
| 搜尋及用語 | 條碼入口重複、合併執貨不易理解 | 統一搜尋欄、寄件以訂單／電話／運單／貨號搜尋；改為備貨清單。 |
| 店舖帳戶 | 雙電郵易混淆 | 新註冊單一店舖電郵、帳戶安全集中；驗證電郵僅店主可查看，重設連結綁定當前店舖。保留舊公開聯絡資料但不再要求填寫。 |
| 安全 | 基準 Bandit 因測試 SQL 字串拼接報警 | 改用固定查詢，保留掃描規則。現有 MFA、密碼、工作空間及員工權限不變。 |

## 測試證據及限制
- 基準 `52ee3c7` 完整 CI 通過，Bandit 失敗。
- `f319f3f` Bandit 通過，Python/JS 初段通過，Chromium 折扣結帳因 querySelector 誤用失敗。
- `10fc403` Bandit 通過、34 組核心 JS 通過；商戶 UI 測試仍使用舊分頁而失敗。
- 本輪修正兩項回歸，新增 CRM 修改、開單建立客戶、寄件快照、商品上下架、跨店帳戶電郵及密碼權限測試；以新 commit CI 為準，不預報通過。
- 本機預覽啟用 CRM；正式部署旗標、收費及現有授權不變。尚未進行正式部署、真實手機／SMTP／異地備份驗收。

## 後續優先工作
1. 完整 CI 及 Chromium 通過後進行真機試用，核對跨裝置同步與手機表單。
2. CRM 私隱清除及客戶專項匯出；下架貨品的 CSV 狀態往返和更完整回退驗收。
3. Passkey 必須使用完整 WebAuthn 流程：RP ID／Origin、一次性挑戰、憑證驗證、公鑰及使用者驗證、撤銷、遺失裝置復原、MFA 及舊帳戶相容；不加入假的按鈕或降低既有安全要求。
4. 保留 NO-GO，待正式放行清單及首批商戶驗收。

## 續審：客戶切換及商品 CSV
- 修正由新客戶切換散客／其他客戶後殘留寄件地址及未儲存客戶欄位；同一新客戶的自動帶入欄隨資料更新，獨立修改的本單資料不強制覆寫。已補 Chromium 情景。
- 商品 CSV 支援「上架狀態」（上架中／已下架），不對應或空白保留原狀，新貨品預設上架。預覽逐行顯示，過時預覽須重做。歷史交易及庫存驗證不變。
- 基準 c86ce56 安全檢查通過，完整 CI 尚待核對；新提交完整 CI 亦須重新驗證。

## 店主實際試用回饋
- 全部款式須包括下架，快速開單仍隔離；加入上架中篩選及下架數量。
- 客戶檔案可直接修改；舊單未連結時可明確建立新客戶，保留原單快照，禁止重新指派既有連結及按名稱合併。示範可試用完整 CRM，正式旗標不變。
- 尚待真機與真實試點商戶驗收；未進行正式部署。

## Merchant Experience Refinement 第一批
P0：待交付訂單寄件資料修正（單獨修訂、鎖內驗證及非私隱修改紀錄）、缺貨／下架購物籃阻止提交、衝突不覆寫。P1：批量上下架、店主客戶 CSV（未加密警告）。新增 JS、Python 及 Chromium 回歸。尚欠數量／規格改單、批量寄件、任意日期報表、CRM 資料清除、設定重整、Passkey、真機及正式驗收。仍為 NO-GO。

## Merchant Experience Refinement 第二批
P1：自訂日期及 CSV 同範圍、批量改價保留歷史快照、明確客戶檔案清理及封存、帳戶安全與訂閱用量分開、寄件時展示收件資料。保留舊資料格式和未完成訂單閘門；新增 JS 與 Chromium 回歸。尚欠 P0 商品／數量／運費改單及完整錯誤／手機驗收、P1 批量交付、P2 Passkey。正式環境仍 NO-GO。

## Merchant Experience Refinement 第三批
P0：普通未收款訂單的商品／數量／運費修訂，保留原成交價及修訂歷史，鎖內核對商品價、實收、容量與實物庫存；不可用於折扣、預訂或已有金流的訂單。仍欠批量寄件、Passkey、全角色真機與正式放行。

## Merchant Experience Refinement 第四批
P1：批量交收與運單登記，原子修訂、同 SKU 多單逐筆核對庫存及回退，不混合金流操作。新增 JS、Python、Chromium 回歸。Passkey、實體手機及正式驗收仍未完成。

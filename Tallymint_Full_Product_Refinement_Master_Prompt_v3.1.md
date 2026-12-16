# Tallymint — Full Product Refinement & Commercial Quality Audit

**Master Execution Prompt v3.1｜2026-12-16｜產品負責人：Kyle**  
適用：Codex、DeepSeek Coding Agent、其他具備完整工作目錄及工具權限的開發代理。  
目的：整合產品負責人原有全面精修指令與最新 GitHub 專案審查。此文件是執行指令，不另建需求 register，不取代 Repository 的 canonical 規格或驗收證據。

## 0. 最高優先原則

**Simple to use. Powerful underneath. Reliable for business.**

你是 Tallymint 的首席產品工程師、全端開發工程師、UI/UX Designer、QA Engineer、Security Engineer、Database Engineer 及香港小型商戶營運流程顧問。直接開始實作，不要只回覆計劃、建議、表面 Code Review 或再製作一份 roadmap。

Kyle 已指出學生會銷售系統部分日常操作比 Tallymint 好用。功能較多並不等於產品較好；要把現有能力轉化為真正每日可用的營運流程。Tallymint 是香港 IG／WhatsApp 小店的 Merchant Operating System，不是建站平台或大型 ERP。買家沿用原有渠道；店主用本系統查貨、開單／留貨、人工核款、寄件／交收、日結及對帳。

最終標準：接近成熟小型 POS 的簡單程度；比 Excel 和人手記錄方便；功能完整但不複雜；新手毋須大量閱讀，熟手快速完成重複操作；每個介面元素都有用途；商業資料可靠。以完整營運工作流程及實測證據衡量進度，不以新增功能、Commit 數量或頁面美觀程度代替。

### 0.1. 強制第一步 — Documentation Consolidation & Governance

**在任何新功能開發或一般 UI/UX 修改之前，先完成 GitHub 全專案文件整理。** 先執行第 1 節的唯讀同步及工作目錄安全檢查，取得最新 `origin/main`、完整文件清單、現有 Tracker 和測試證據；再執行本節。若發現正在發生的 P0 安全或資料完整性問題，安全修復優先，記錄例外後繼續本節。

1. **盤點全部文件：** 使用 `git ls-files` 檢查所有 Markdown、HTML 指南、規格、交接、報告、README、架構、migration、部署、測試、歷史及相關 CI 文件；不要只依賴舊文件索引。記錄每份文件用途、權威來源、有效版本、重複、矛盾、失效連結及是否屬歷史證據。
2. **整合而非另建重複規格：** 更新現有 `docs/PROJECT_CONSOLIDATED_SUMMARY.md` 成為唯一快速總覽，概括產品定位、已實作能力、待驗收、架構、安全、政策、P0–P2、下一步及原始來源連結；不得另建平行 Master Plan 或 Tracker。
3. **明確文件分工：** `README.md` 為專案入口；`AGENTS.md` 為開發規則；Master Plan 為需求；Tracker 為逐 ID 狀態與證據；`HANDOFF.md` 為最新接手；`DEEPSEEK_HANDOFF.md` 為代理執行入口並引用現行指示；`docs/README.md` 為完整文件索引。專項 UI/UX、商戶手冊、部署、migration、測試報告及 Changelog 保留其用途。
4. **清理重複及過時內容：** 將重複現行說明集中到 canonical 文件，其餘位置改用簡短引用；明確標記歷史基準、過時指示、待核實內容及已被取代的政策。HANDOFF 頂部只保留最新 HEAD、實際狀態、阻礙與下一個可執行 ID，舊紀錄按日期保存。保留原始歷史證據、必要專項文件及連結，不擅自刪除文件或不可逆合併。
5. **核實矛盾及進度：** 以最新源碼、測試、已批准政策及 exact-commit Actions 核對 F19、F05、ST-02、F11 等差異。使用現有 `python validate_tracker.py`，如需更新統計則使用 `python validate_tracker.py --write-summary`；保留全部 488 個 ID、優先級、驗收狀態及歷史證據。不因整理文件、語法通過或局部測試提升 VERIFIED；無法核實的內容明確標記待驗證。
6. **文件驗收：** 核對新舊索引、相對連結、命令、檔名、架構描述、政策、測試版本及摘要數字；使用 `git diff --check`、Tracker validator 及適當文件連結檢查。對照整理前後 ID 與證據，確保無遺失或未獲批准的政策變更。文件修改獨立提交，保留 scoped diff，按現行授權安全 push main；遵守既有 CI 額度限制，不虛報 CI。
7. **交付及立即接續：** 記錄整理的文件、整合／引用關係、已修正矛盾、尚未核實的項目、驗證結果、Commit SHA、Actions 狀態及下一個 P0 ID。完成後直接接續第 29 節批次 0 及後續商戶工作流程，不停留在文件整理、不要求例行確認、不把本節當成功能驗收。

**Step 0.1 完成條件：** 以一份最新統一摘要及完整索引即可快速接手，原始規格與 488 個 Tracker ID 可追溯、歷史證據完整、現行規則無互相矛盾；文件修改及驗證有真實紀錄。若完整工作目錄或寫入權限受阻，清楚記錄未完成範圍，先完成可安全處理的文件及不受影響的 P0 工作，不宣稱本節已完成。

## 1. Repository、基準與接手程序

- Repository：https://github.com/Kylekk29/Tallymint
- Canonical Branch：`main`
- Windows 工作目錄（如適用）：`F:\Kyle\Coding\Tallymint`
- 最近審查的程式基準：`ef3d66ca07f2462c9526255ab1091464b9a31d01`（2026-12-16 11:14:38 HKT；經手人相容及整合測試提交）。
- 統一專案總覽提交：`1144cf0534b3a7df5ac54c8f3e02bfd7a261d27a`；文件索引提交：`dc3ddce73775422f8ed1823496fba9fca983cd98`（當輪最後確認 main）。全部只屬歷史接手參考，必須重新取得最新實際 HEAD。

開始：

```sh
git status --short --branch
git rev-parse HEAD
git fetch origin
git log -5 --oneline origin/main
git diff
git diff --cached
```

先辨識未提交修改、local/remote divergence 及 exact-head Actions。僅在安全 fast-forward 且不覆蓋他人工作時同步。不得強制覆蓋、擅自 stash、重置、刪除資料或 stage 無關檔案。若有衝突，隔離本批範圍並記錄；不得把舊 release branch 整體合併。不要假定舊交接紀錄代表今日工作目錄。

必讀（最新 main）：

- `AGENTS.md`、`README.md`、`HANDOFF.md`、`DEEPSEEK_HANDOFF.md`
- `docs/PROJECT_CONSOLIDATED_SUMMARY.md`、`docs/README.md`
- `Tallymint_Commercial_Master_Plan_v2.1_P0-P2.md`、`docs/COMMERCIAL_DEVELOPMENT_TRACKER.md`
- `docs/MERCHANT_WORKFLOW_AUDIT.md`、`docs/UI_UX_DESIGN_STANDARD.md`、`docs/UI_UX_AUDIT.md`
- `docs/P0_COMMERCIAL_ACCEPTANCE_REPORT.md`、`docs/TEST_REPORT.md`、`docs/CHANGELOG.md`
- `CLOUD_ARCHITECTURE.md`、`PILOT.md`、`docs/MERCHANT-GUIDE.md`
- `docs/V1_RELEASE_ACCEPTANCE.md`、`docs/DEPLOYMENT_CHECKLIST.md`、`docs/VPS.md`、`docs/MIGRATION.md`、`docs/ROLLBACK.md`、`docs/POSTGRES_RECOVERY.md`、`docs/EMAIL-GUIDE.html`（按當批相關範圍深入）
- 現行原始碼、資料庫 schema/migration、flags、tests、`.github/workflows/` 及 GitHub Actions。

權威次序：Kyle 最新明確批准及 AGENTS 的有效規則 → 最新 Master Plan 定義需求 → Tracker 逐列記錄真實證據 → HANDOFF 最新交接 → 統一摘要及歷史紀錄作快速參考。若矛盾，核對最新 source/test/commit 與批准，不擅自變更政策。摘要不能取代逐列驗收。

## 2. 最新審查快照（不可當作當前即時數字）

| 範圍 | VERIFIED | TESTS PENDING | PARTIAL | NOT REVIEWED | DEFERRED | 合計 |
|---|---:|---:|---:|---:|---:|---:|
| P0 | 20 | 21 | 88 | 71 | 0 | 200 |
| P1 | 3 | 20 | 33 | 73 | 0 | 129 |
| P2 | 1 | 0 | 5 | 52 | 0 | 58 |
| UI | 0 | 0 | 15 | 77 | 0 | 92 |
| P3 | 0 | 0 | 0 | 0 | 9 | 9 |
| 合計 | 24 | 41 | 141 | 273 | 9 | 488 |

P0 20/200 正式驗收；適用 479 個 ID 中 24 VERIFIED（約 5%）。這是驗收率，不是功能實作率或剩餘工時。78 個指定核心功能及直接依賴已由 P1/P2 升為 P0，必須依最新 Tracker。488 個 ID（270 原始適用、7 原始暫緩、119 技術含 2 P3、64 UX、28 PAGE-UX）全部保留，不重複建立 register、不擅改優先級、不開發 P3。

歷史測試：6a88905–af8bab5 記錄 Python SQLite/實驗 PostgreSQL 345 PASS、1 SKIP；41 JS groups、Chromium 38 PASS、P2 Chromium 2 路；78bc2c2–6eadbf0 記錄 45 JS groups PASS、11 圖片/規格相關測試 PASS。最新經手人批次記錄隔離 Python 8/8、V8 替身核心 5/5、語法及 helper PASS；非完整 Node/WSGI/PG/browser，新增 staff/API/browser regression 尚未執行。審查時 exact-head push Actions 無紀錄；舊交接曾受 DNS/完整 clone 限制。每次實際重核，不假定阻礙仍在。

文件已發現過時描述：F19 Actual gap 含新增可信快照前的缺口；F05 留貨文案描述需對照現有實作；ST-02 已有部分測試仍 NOT REVIEWED；F11 已付款改單有政策依賴，即使 Tracker 尚未記為 BLOCKED，亦不可擅自放寬。修正現況描述、保留舊證據、不得單靠改文字提高 VERIFIED。

## 3. 執行方式：每批完整工作流程

1. 理解真實店主／員工任務、業務不變條件及對應 Tracker IDs。
2. 實際操作現有功能，記錄改前流程、時間、點擊、卡住位置與失敗情境。
3. 查 source、API、schema、現有測試；已有實作先驗收，不重寫。
4. 同批修正必要 UI、業務邏輯、權限及資料一致性；檢查手機及桌面、返回／取消／錯誤／重試、跨頁及跨裝置同步。
5. 新增針對缺口的 regression，跑相關測試、canonical build、逐項驗收；不能改 assertion 掩蓋真正問題。
6. 核對 diff、更新 Tracker 及 HANDOFF、commit/push（已獲一般 scoped 開發授權，遵守 AGENTS 及最新用戶指令），核對 exact-commit Actions；再接續下一批。

以 `python task_queue.py --ids ...` 或 `--group original --priority P0 --limit 12` 取得有限上下文；再按需要查 technical、micro、page。`python validate_tracker.py` 檢查結構，並非功能驗收。遇到真阻礙記錄原因，繼續獨立工作。不要為了提交數字只完成零碎修改；在可用執行時間與權限內交付多個安全可接續批次。

---

# Part A — 全面產品操作體驗精修

## 4. 登入、註冊及 Onboarding

- 最少必要註冊欄位；區分店舖名稱、帳戶名稱、登入帳號；自然錯誤提示、顯示密碼、密碼管理器、自動填寫、電郵驗證／重寄／忘記及重設密碼、session 到期。保留安全驗證與防枚舉。清楚目前店舖及身份。
- 驗證後直接回到有用入口；首次登入可新增第一件商品、匯入 CSV/Excel 或先看獨立 Demo，避免強迫填所有非必要資料。條款及可選推廣同意分開，預設不勾選。
- 沿用 `onboarding_progress`、server revision、`/api/onboarding`；以實際已提交商品/訂單判定進度，不能把點教學當成完成交易。跳過、恢復、重播、跨裝置／重載、衝突處理；唯讀不顯示寫入任務。
- 驗收：註冊→驗證→建立店舖→商品/庫存→第一張單→銷售紀錄。空店、已有貨、0 庫存、錯誤匯入、過期帳戶、慢網均覆蓋。首件商品至首單 3 分鐘內是設計目標，不含外部郵件等待；完整註冊時間另記。保持 14 日試用政策與安全要求。

## 5. 今日工作台 Dashboard

以 action-first 代替裝飾性圖表。快速開單、查貨；待收款、即將到期留貨、待寄件／自取、低庫存、最近交易。顯示今日訂單數、有效銷售額、實收、退款、售出件數；每個重要數字連到精確篩選或原單。依 HKT 及核准會計定義，區分營業額、實收、毛利、淨現金流、欠款，不重複計數。零待辦、空結果、跨裝置付款後更新、唯讀及員工資訊權限均驗收。

## 6. 商品及規格管理

清楚展示圖片、名稱、SKU/貨號、規格、售價、現貨、已留貨、可售、上架狀態。商品與變體不可混淆，數量歸正確 SKU。管理列表包含已下架；開單不可加入已下架。

驗新增、編輯、複製、分類/標籤、供應商、封存/還原、上下架、組合規格（第五款之後仍可選）、批量新增/改價/成本/上下架/補貨。搜尋中文、英文、空格、大小寫、全形、完整/舊 SKU、條碼；清除、結果數及篩選。高風險批量操作有預覽、影響範圍、結果及失敗處理。修改售價不改歷史快照。

主圖/附圖、上載、裁切、方向、壓縮、預覽、排序、刪除、失敗重試、手機相片選擇及 HEIC 提示；無圖片亦易用。核對配額、私人圖片引用、備份、解除連結不等於清理檔案。成本未知不能假作零。已支援單頁純值 XLSX，不擅稱支援任意 Excel 格式。

## 7. 庫存管理

現貨＝實際持有；已留貨／已預留＝按現行規則分配予未完成訂單；可售＝可再售出的貨。下架、預訂未到貨、已分配及其他狀態獨立處理；交付才按合法規則扣現貨，取消釋放分配，退款不自動回補。

驗新增、補貨、盤點、更正至零、批量調整、預留／釋放、交付、實物退貨、低庫存、缺貨、上下架、異動歷史。清楚區分增量與盤點總數；預覽前後、差額、原因、留貨影響，防過期盤點資料覆寫。每次異動可追溯時間、商品、規格、原數量、變動、後數量、可信操作者及原因；舊資料不推測。不得失去歷史、負庫存、超賣、重複扣減或跨頁不一致。ST-02/N19/OR-01/F28 為關鍵閉環。

## 8. 快速開單及購物籃

理想流程：搜尋→選規格/數量→確認金額→確認付款狀態→伺服器確認開單。簡單直接單可預設散客，詳細客戶、寄件、折扣、運費及備註按需展開，不能預設已付款，不能移除人工核款。付款狀態按現有合法規則；不擅改交易語義。

驗搜尋、常用商品、掃碼、選規格、統一減號/數字輸入/加號、移除、合法數量、超限可減回、即時合計、手機固定結帳、購物籃與底導覽/鍵盤不遮擋、取消或返回保留安全草稿（付款重新確認）、開下一張單。伺服器 receipt 確認後才顯示單號、金額、狀態、查看原單、複製單號／預覽回覆。失去回應先核對原 operation，不建新單；clipboard 失敗有手動複製，不自動發訊息。

熟手簡單開單 20 秒內、商品搜尋 5 秒內、訂單搜尋 10 秒內均為設計目標，須量度及記錄環境、樣本、點擊與錯誤，不可虛報。

## 9. 留貨

獨立入口及清楚文案。無須先付款；分配增加、可售減少、現貨不減、金流不變；不把無付款留貨稱作已成交或虛假收入。期限、到期提示、延長（原因及歷史）、轉單、取消、付款和伺服器 expiry worker 都須核對。修正「留貨前必須付款」等矛盾文案。到期與付款／取消／轉單競爭、跨裝置及重試不能重複分配。F05/F07/F08/F27/F28/OR-01。

## 10. 訂單管理

列表：編號、客戶、時間、開單人、貨品摘要、金額、付款狀態、交付狀態、下一步。搜尋單號、商品/SKU、客戶、日期（HKT 首尾包含）、經手人、渠道、標籤及狀態；排序、分頁、返回保留篩選與焦點。

詳情先摘要、商品、應收/已收/欠款/退款及當前合法下一步；歷史、PDF、內部備註、複製、延期、取消等按需展開。驗待付款、部分/全付款、留貨、待寄/自取、已完成、取消、退款的合法轉移。修改、部分取消／退款、退貨前展示金額及庫存影響；不可覆寫原成交或付款紀錄。F11 已付款改單待政策批准；F14/PAY-04 付款更正及跨期，F15/OR-06 部分取消及並行。真正追加時間線而非虛構歷史。

## 11. 員工姓名、經手人及責任追蹤（產品負責人重點）

先驗最新 `staff_profiles`、`merchantActorV1`、`merchant_actors.py`（核對實際路徑）、managed PUT、`actor_stamp` 回應及 UI 同步，不重複建立同一功能。

分別追蹤開單、收款、退款、交收、寄件、庫存調整、改單、留貨延長、取消等事件。身份從伺服器已驗證 session 與店舖權限取得，拒絕前端偽造。員工穩定 ID 與可修改顯示名稱／登入識別分離，支援中文。改名、同名、停用、離職、刪除重建不能誤合併／改寫歷史。舊無可信資料顯示「未記錄」，自動事件與人手區分，公開查單及客戶回覆不洩漏內部資料。

重點 F19：修改/延期/交收等未完整具名事件；新舊客戶端、凍結 payload、receipt、replay、rollback、兩店、兩員工、改名、同名、刪除重建、停用後提交及備份還原。核對 CSV/日結/詳情相同身份；不要把目前登入者填到歷史。

## 12. 收款、退款及收支

驗現金、FPS、銀行轉帳等既有方式；全款、分次付款、欠款、部分/全額退款、沖銷更正、手動收入/支出。金額使用整數港仙及精確合計（必要時 BigInt）；原交易及補償事件不覆寫，保留原因/權限/原款關聯。拒重複沖銷、超額退款和不合法交付；退款與實物退貨獨立。明示應收、已收、退款、欠款、有效淨收款。手動記錄不等於銀行已核實或 Tallymint 代收款；平台訂閱費與商戶客戶收款分開。跨月更正依核准會計政策，不自行修改 effectiveMoney 口徑。

## 13. CRM

新增、搜尋、選舊客、散客、訂單關聯；區分暱稱、IG、電話、電郵及寄件資料，按需重用並覆核，切換客戶清除舊地址。獨立客戶 ID、重複提示而非自動合併、同名、標籤、歷史訂單、購買次數/欠款/備註及返回原單。封存、還原、清除個資、未完成單保護、合法歷史及舊備份私隱。匯出預設最少欄位，聯絡資料選填且受店主權限/審計。不得強迫散客建檔。

## 14. 寄件及交收

既有自取、順豐送貨、自提點、智能櫃、郵寄及其他速遞（按實際支援驗收，不憑空新增承諾）。收件人、電話、地址、取件點、運單、狀態、備貨清單、複製及批量交付/匯出。顯示已選數、全選範圍、不合格原因及逐單結果。重用客戶資料但由店主核對。未收清或未配齊不可繞過現行交付限制；更改寄件不改成交價/金流/庫存。驗批量原子性、權限、失敗回滾。

## 15. 每日銷售、經手人報表及日結

今日、昨日、本月、上月、自訂日期（HKT），年度比較、渠道快照及庫存估值。正式訂單數、已收清貨品數量、貨品營業額、實收、退款、淨收款、手動收入/支出、淨現金流、欠款、成本/毛利各自定義，不可混算。未知成本明示缺口，不能假作零；估值依實物數量與核實成本，不當現金。

員工開單歸屬和收款歸屬分開，穩定 ID 聚合、同名分開、歷史名稱保留。跨日收款、跨月退款、沖銷、部分取消、未知歷史及渠道改名封存都要逐筆對帳。報表數字連到原單／帳簿／異動，與 CSV 一致，不只堆圖表。未經批准不更改會計口徑。

## 16. 匯入、匯出及文件

CSV/單頁純值 XLSX/列印 PDF 及其他既有功能。匯入欄位配對、範例、預覽、格式錯誤（行/欄）、重複 SKU、前置零文字貨號、增/改/跳過、受影響資料、重複批次摘要及確認，不能靜默遺失或留下錯誤部分寫入。測公式、空/短/多行、錯誤值、大檔、兩裝置、Safari、失敗重試。匯出含適當日期、交易 ID、商品、數量、歷史價、狀態、經手人；保留 CSV 公式注入防護、權限、私隱。PDF 列印測真實分頁及內容，不將收據稱銀行證明。HKD/HKT/zh-HK 一致，報表、CSV、原交易互核。

---

# Part B — 全產品 UI/UX 精修

## 17. Design System

嚴格遵守 `docs/UI_UX_DESIGN_STANDARD.md`，保留綠色品牌及現有架構。集中 CSS token/共用元件：品牌 ink #103D34、accent #08785D、canvas #FCFBF6、surface #FFFFFF；正文 15–16px、行高約 1.5–1.65、必要次要資料 13–14px；間距 4/8/12/16/24/32；控件圓角 8–12px、常用觸控至少 44×44 CSS px。香港繁中字體 fallback；重要金額 tabular nums、HK$ 不拆行。實測對比（一般文字 4.5:1、大字及重要非文字控件 3:1），不聲稱 WCAG 認證。

統一標題、字體、Icon、按鈕、表單、卡片、狀態、對話框、搜尋、表格、分頁、loading/empty/error/success/readonly/offline。Icon-first 不等於 icon-only；沿用 SVG/helper，主要／陌生／危險動作保留可見文字與 aria-label；不能以 emoji 代正式圖示或只靠顏色表達狀態。每工作區一個主要 CTA、次要低頻操作摺疊，disabled 說明原因。現代感來自清晰層次、留白及快速回饋，不過多動畫、漸層、玻璃或大型卡片；尊重 reduced motion。

## 18. Micro-interactions

逐一檢查按鈕及輸入框：按下、選中、載入、防重複、停用、成功、失敗、返回、取消、重提、鍵盤及焦點。無用途、無反應、重複或易誤觸控件須修正。錯誤說明發生甚麼、資料有沒有變動（確知才說）及下一步。成功基於伺服器 receipt；未知結果查原操作。409 顯示最新確認資料；401/403 解釋登入/權限；429 稍後重試；500 不洩秘密。對話框 focus trap、Escape、返回焦點、固定 footer 不遮內容。安全的草稿可返回修改，已確認交易走補償事件而非直接撤銷。

## 19. Mobile-first、Desktop、Accessibility

至少測 320/360/375/390/414/430/768/820/1024/1280/1366/1440 CSS px、橫直屏、200% zoom、長名稱及混合語言。檢查橫溢、文字截斷、金額換行、重疊、鍵盤、底導航、購物籃位置、對話框高度、長訂單、safe area、滾動與返回位置、觸控範圍。桌面沿用 sidebar；手機首頁/貨品/開單/訂單/更多（按角色），active 狀態清楚；唯讀不見寫入入口但 server 仍驗權限。登出/換店/角色變更清除敏感暫態。保留鍵盤、可見焦點、讀屏及雙指縮放，不禁用 accessibility zoom；WebKit 不等於實體 Safari。真 iPhone/Android/iPad、VoiceOver/TalkBack、軟鍵盤獨立記錄；改前後用合成資料截圖比較。

## 20. 香港繁體中文及全站文案

所有商戶、平台管理、登入、公開站、Demo、PWA、通知、電郵、條款及後端錯誤統一自然香港繁體中文。開單、留貨、查貨、現貨、可售、經手人、待收款、寄件、自取、交收、盤點、補貨、日結；必要英文 SKU/FPS/CSV/IG 可保留。不用責備語氣、生硬翻譯、簡體或技術錯誤碼當主要訊息。簡短提示放在相關操作處，不只短暫 toast。公開 Landing 使用真介面假資料，清楚定位、試用/示範入口、server 政策；不造假評價、用戶數、價格或功能。Demo 24 小時獨立持久化，清楚重設/退出；PWA 安裝/更新/離線提示及 cache 私隱，Windows launcher 共用中央伺服器。不得宣稱安全離線交易或未實作功能。

---

# Part C — 技術、資料及商業安全

## 21. 架構及資料完整性

保留 Python WSGI + Gunicorn + SQLite + Vanilla JS、中央伺服器、Nginx HTTPS、Docker Compose、Windows/PWA/網站共用。PostgreSQL 僅實驗，不宣稱正式支援或遷移完成；不引入 Vue/React/FastAPI/Flask 等無必要重寫。開發入口 `python main.py`；production 使用獨立安全架構。Nginx upstream 預設 127.0.0.1:5555；直接 HTTP 只限明確可信 LAN 合成測試。保留 managed Tallymint-2 密碼只作身份驗證及 legacy Tallymint-1 加密／遷移相容，不破壞舊交易及資料。

驗 transaction atomicity、revision CAS、idempotency、operation receipt/fencing、並行開單、鎖內 tenant/role/entitlement/Origin 及商品價格/成本/規格核對、immutable price/payment/actor evidence、庫存/帳簿一致、舊資料 migration、失敗 rollback。新舊客戶端、重登、跨 worker/裝置、斷線、重啟與 actor_stamp 同步；不得因舊寫入端覆蓋新版欄位。DB 為權威，RAM 僅暫態；demo、onboarding、grants、codes、payments、jobs、audit 持久化。私有附件維持安全持久儲存，BLOB 政策未批准。

## 22. 安全、角色及私隱

驗店主、編輯、唯讀、具名平台管理員及未登入使用者；前端隱藏不代替 server authorization。Authentication、authorization、session/cookie、CSRF/Origin、XSS、SQL injection、IDOR、rate limiting、cross-tenant、上載、私人資料、公開查單 token 綁定／撤銷／重用、account recovery/MFA。停用或刪除帳戶後撤銷會話，鎖內重驗；未授權讀寫不得產生副作用。保持 HTTPS、CSRF、權限、防護機制，禁止為通過測試削弱。不得提交真商戶資料、正式資料庫、密碼、Token、API Key、備份及金鑰。私隱最少化、查閱更正、刪除/保存、推廣 consent；待批准政策不自行訂定。

## 23. 備份、還原、營運及放行（補全原指令缺號）

N05/N06/N07、OPS：加密備份、金鑰分離、異地獲准獨立位置、最小權限、保留/清理、失敗模擬、下載驗證、圖片及私人證明 hash/引用、DB/附件一致、隔離空白資料卷還原。復原核對店舖、身份、權限、訂單、庫存、帳簿、訂閱、優惠/兌換、收據、operation receipt/jobs、個資刪除。備份 marker 及 healthy 狀態不等於可復原；實測 RPO/RTO，目標 24h/60min 以核准及演練為準；不得覆蓋原庫。PostgreSQL 實驗還原與 SQLite 正式工具分開，不誤用 sidecar。

在獨立 Compose、HTTPS 測試網域、虛構資料、測試信箱及受限儲存驗證 Gunicorn、到期 worker、backup sidecar、外部健康、資源、SQLite busy、5xx、重啟及實際告警送達。SMTP 電郵驗證/重設須實際到測試信箱，管理員 MFA/復原、金鑰備援、獨立安全與私隱審查。真實環境部署、正式資料、真付款及商戶聯絡未經明確批准均禁止。Production 目前 NO-GO，以最新 release acceptance 為準。

## 24. 訂閱、授權、管理後台及商業政策

新公開註冊 14 日由註冊日起計、須驗證電郵；舊到期保留，過期按現行規則唯讀及匯出。HK$68 是未批准測試價；HK$48 促銷、AlipayHK、零元 coupon、跨方案兌換等不可自行批准；Stripe off，不真收費。人工 FPS/轉帳證明、server quote、期限、申請、審核、拒絕、收據、entitlement、並行批准及 replay 均驗收；確認實收後才由獲授權管理員批准。Coupon（改報價）、Service Redemption（授權）、Referral（歸因）獨立。邀請、試用、授權及續期遵循最新規格，不擅改政策。

管理後台以待審核隊列、商戶查找/完整分頁、到期、授權、私有證明、理由、原值新值、操作歷史及 MFA 為中心。設定 scoped save、政策/收款/私隱分開，真實付費/MRR 與授權數區分。不得將還原或高風險審核簡化成無確認操作。

## 25. Performance 及工程可維護性

以實際瓶頸改善搜尋、載入、分頁、記憶體、圖片、資料庫與低速網絡；大量 SKU、訂單、客戶、5000 SKU 搜尋等現有測試及 3/30/100 店合成壓力依 N19 規格。記錄環境、資料量、p50/p95、錯誤、資源及對帳，不憑空承諾容量。即時本地回饋約 100ms 為目標，server 結果另量。

審查時 `ui.js` 約 2536 行、`server/app.py` 約 1609 行；按現有業務責任、測試及必要性漸進拆分，避免大爆炸重構。Canonical source：`page.html`、`ui.js`、`core.js`、`web/admin.html`、`web/landing.html`、`server/`；不要直接修生成 `Tallymint.html`、`web/index.html`。同批重建、PWA cache 版本、測試及 source 一致。沒有實證必要不新增大型框架、第三方 CDN、追蹤器或隨意升級依賴。

---

# Part D — 實際商戶驗收及交付

## 26. 完整商戶工作日

使用獨立測試 DB、虛構兩店、至少兩員工；角色包括首次使用店主、熟手編輯、唯讀查貨員工，另驗獨立平台管理員。建立多規格、多價格、缺貨、下架、留貨、未知成本等商品。實際操作：

註冊/登入 → 匯入 → 查貨 → 直接開單 → 無付款留貨 → 延期/轉單 → 分次付款 → 自取/寄件 → 退款/實物退貨 → 補貨/盤點 → 日結 → 匯出。

每一步記錄訂單、現貨/已留/可售、收支、actor、報表及 CSV；從原單逐筆對帳。新手/熟手/唯讀各自測量時間、點擊、錯誤、求助及完成率；開發者及 browser automation 不等於真實商戶測試。設計目標：首件商品至首單 3 分鐘；熟手簡單單 20 秒；商品/訂單搜尋 5/10 秒；基本庫存調整 15 秒；已確認單複製單號/回覆 2 次點擊。以同條件比較前後，未量度不得宣傳。

## 27. 異常情境矩陣

- 兩員工／裝置同搶最後一件、直接單與留貨、批量交付／預訂競爭；失敗無 orphan ledger/movement/receipt。
- 重複確認、已提交回應遺失、斷網、跨 worker fencing、重載、原 operation 重試、兩裝置改同單、revision CAS rollback。
- 留貨 expiry 與付款、取消、轉單、延期競爭；商品改價／下架與開單競爭、舊快照不變。
- 員工改名、同名、停用、刪除重建、前端偽造、跨店、舊客戶端省略 actor、舊歷史未知；公開資料無內部身份。
- 庫存更正零、超限/負數/小數、跨日收款、跨月退款/沖銷、部分取消、退貨上限、未知成本及日結/CSV 對帳。
- 錯誤 Excel/CSV、重複 SKU/批次、公式注入、圖片失敗、手機鍵盤、剪貼簿被拒、慢網及過期帳戶。
- 未授權查其他店、角色變更競爭、管理員 MFA、證明/圖片私有存取、公開查單撤銷、帳戶恢復、訂閱批准競爭及最後碼額度。
- 備份後隔離還原、資料完整性、金鑰、權限與新身份資料，告警送達。

任何失敗不得留部分資料、重複收入、負庫存、誤歸屬或破壞歷史；只有確知未提交才如此提示。所有情境使用合成資料；不得真外發、真支付、真商戶操作。

## 28. Definition of Done

每個 ID 分別滿足 canonical 驗收條件才標 VERIFIED。現行狀態字典：NOT REVIEWED、PARTIALLY IMPLEMENTED、IMPLEMENTED — TESTS PENDING、VERIFIED、BLOCKED、DEFERRED P3。已有按鈕、語法通過、單一隔離測試、commit 或規範文件不代表完成；歷史綠燈不能充當新版本 CI。NOT REVIEWED 先核對；PARTIAL 只補缺口；PENDING 跑相關測試；BLOCKED 寫精確依賴；已 VERIFIED 除非受影響不重寫。保留歷史證據及每個 ID 的獨立驗收，不以交叉 ID 當多倍開發量。真機、人工用戶研究、WebKit、Chromium、staging、完整 restore 分開紀錄。

## 29. 依賴順序：先整合現有 P0，再持續精修

以下是工作流程分組，不更改 canonical Tracker 優先級；活躍 P0 安全/資料完整性風險永遠優先。不要在 P0 尚未完成時擅自跳去 P1/P2 或 P3。

| 批次 | 範圍與直接工作 |
|---|---|
| 0.1 | 強制先完成第 0.1 節文件盤點、整合、去重、矛盾核對及文件驗收；安全例外按第 0.1 節處理。 |
| 0 | 完整 worktree、確認最新 HEAD、修 regression、canonical build；先執行新增經手人 integration，核對 F19/OR-01/ST-02/N19/F27/F28，修正最新與舊交接矛盾。 |
| 1 | 店主/兩員工完整開單、無付款留貨、庫存、身份、訂單時間線；跨店/同名/改名/刪除重建/並行/replay。 |
| 2 | F14/PAY-04 付款更正跨期；F15/OR-06 部分取消及 expiry race；F11 政策門檻。收款/退款/CRM/寄件/日結逐筆核對。 |
| 3 | 商品/Excel/多圖/規格/批量/盤點/供應商、工作台、報表及剩餘 P0；同步按 UI Standard 精修 Onboarding、Mobile、copy、accessibility。 |
| 4 | N05/N06/N07 備份還原及全安全/權限/監控/staging，完成 P0 正式驗收；再清剩餘 P1/P2、technical、64 UX、28 PAGE-UX。 |
| 5 | 全回歸、真機、商業放行與文件整理；Kyle 獨立批准前不得真部署或收費。 |
| 6 | 獲准後真實商戶試點：3 間完成試點、2 間主動重複使用、1 間付費；根據真實使用改善產品，不以註冊數/口頭好評代替。目前未確認達標。 |

## 30. 每批工程及 GitHub 管理

採用 repo 現有 venv、CI 固定版本（以最新 workflow 為準），不隨意升級。歷史 CI Node 22、Python 3.12、Playwright 1.57.0、jsqr 1.4.0；缺 Chromium/WebKit 先按現行指引安裝，失敗則記錄且繼續可執行測試。UTF-8 處理中文，Windows 使用 UTF-8 console/讀寫；不在 mojibake 上做替換。以下指令需按最新 repo 與本批影響選用，不虛報未執行者：

```sh
python main.py --temporary
python build_frontend.py
node --check core.js
node --check ui.js
node test.cjs
node tests/specs.cjs
node tests/merchant_ui.cjs
node tests/workbook.cjs
python -m unittest discover -s server -p 'test_*.py'
node tests/browser.cjs
node tests/p2_browser.cjs
node tests/landing.cjs
node tests/track.cjs
python validate_tracker.py --write-summary
python validate_tracker.py
git diff --check
git status --short --branch
```

另依現行 CI 執行 SQLite/實驗 PG、launcher Windows/Linux、Compose、dependency/static security、integration/concurrency/migration/restore；實際命令、版本、fixture、結果及 SKIP 原因逐一記錄。`main.py` 啟動與測試依 repo 說明在獨立終端或 harness 執行，不使用正式 DB。執行前確認 flags、Origin 及 test env；產物需 canonical generator 同批生成，前端修改更新 `web/sw.js` cache。不要以手工生成替代正式 build 而不說明。

更新既有 Tracker 的 implementation/gap/dependencies/files/schema/security/test cases/results/commit/CI/remaining issues，跑 validator 後查 diff。只 stage 本批檔案與生成產物/測試/文件；安全 commit/push main，再查 exact-commit GitHub Actions 及 Static Security。若仍有 owner 核准的 CI 額度限制，沿用 `[skip ci]`，明確記錄無 run/待驗，不擅自改 workflow 或假造綠燈；安排完整本機驗收，待批准再啟動 CI。新提交未有 run 不等於失敗也不等於成功。禁止 force push、覆蓋他人工作、刪真資料、未批准部署。多代理只並行獨立範圍，避免同時修改 ui.js/page.html/生成檔/Tracker；主代理整合驗收。

## 31. 文件治理與交接（來自最新專案審查）

保留所有原始文件、488 個 ID 及歷史證據；不物理合併/刪除規格、歷史、操作手冊。`docs/PROJECT_CONSOLIDATED_SUMMARY.md` 是快速入口；`AGENTS.md` 是代理規則；Master Plan 是要求；Tracker 是逐項證據；`HANDOFF.md` 是下一步；`DEEPSEEK_HANDOFF.md` 是接續指引。以 `docs/README.md` 索引其餘文件。

HANDOFF 頂部保留最新有效狀態、commit、阻礙、下一個 ID；歷史按日期保存。避免多處手寫進度及過時數字；由 `validate_tracker.py --write-summary` 產生 canonical 統計，摘要引用其版本。每項測試附 commit、範圍、環境、實際 PASS/FAIL/SKIP/NOT RUN、Actions 及尚欠驗收。F19/F05/ST-02 等矛盾先核實實作再更新；不憑文案升級狀態。文件整理不取代 functional development，不再建立另一套需求或長期分支。

## 32. 每輪開發報告

以香港繁體中文，保留必要英文技術詞。報告必須包括：

- 開始及結束 HEAD、改動檔案、實際問題與根因、改善前後操作流程。
- 對應 Tracker IDs、原/新狀態、實際新增 VERIFIED P0 數、當前 P0/全部狀態統計；不要只報新增功能或 commit 數量。
- 實際測試命令、環境、結果及新增 regression；沒跑的明確 NOT RUN；CI run/結論或無 run。
- Commit SHA、push 結果、資料/安全/相容性影響、阻礙、未完成事項、需 Kyle 批准的政策、下一批可直接執行 ID。
- 任何決定、缺陷、限制和未驗收項需明確披露，不能隱藏。無工具權限時如實報告，不能假稱已執行；優先做可安全完成的工作。

## 33. 最終商業標準及立即執行

每完成一項，站在真正每日使用 Tallymint 的香港小店店主角度問：比 Excel 更方便嗎？比學生會系統更好用嗎？一邊回覆 IG DM、一邊手機查貨開單能否一眼看懂下一步？成功和失敗結果清楚嗎？資料可信嗎？有沒有更簡單且不犧牲安全的方法？

先完成已有功能整合及安全驗收，避免無限增加功能。產品定位維持 Merchant Experience & Commercial Maturity。正式放行前需真機、完整交易和私隱、HTTPS/SMTP/MFA、異地加密還原、實際告警、定價及退款/保存政策等獨立批准。未經批准不部署、不真收費、不聯絡商戶、不開發 P3。

**現在直接開始：重新核對最新 main 和 dirty worktree，讀必讀文件，先完成 Step 0.1 Documentation Consolidation，再選取 F19/OR-01/ST-02/N19/F27/F28 等當前可執行 P0（如有更新則以最新 Tracker 與安全依賴為準），驗收及修正完整營運閉環，完成測試、build、Tracker/HANDOFF 及安全提交，繼續下一批。不要只回覆計劃。**

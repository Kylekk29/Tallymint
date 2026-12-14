# Tallymint V1.0 開發追蹤

核對基準 `569a959d52a712fad380953603f0a381567d44ab`。在 GitHub 確認 [Tallymint CI](https://github.com/Kylekk29/Tallymint/actions/runs/49266957441) 及 [Static Security Checks](https://github.com/Kylekk29/Tallymint/actions/runs/49266957418) 成功。市場研究已核對 01、04、06、07，並與基準後台、收款及庫存流程比對。市場研究的價格及短試用建議仍屬研究選項。上輪已完成的差異包括合成示範、客人稱呼查單、庫存清單和規格搜尋、Compose 測試金鑰及 Caddy 配置。

證據及執行結果見 [測試報告](TEST_REPORT.md)，本輪變更與基準以 [變更紀錄](CHANGELOG.md) 追蹤。表內「本輪」指基準之後的實際交付。最終環境驗收見 [放行清單](V1_RELEASE_ACCEPTANCE.md)。

第一批實作提交為 `62b1261`（P0-01、P0-04、P1-10）、`17f7fd5`（P0-03、P0-06、P0-07）及 `407d2d3`（P0-02、P0-07、P1-01、P1-02、P1-03、P1-08、P1-13、P2-10）。第二批以 `eb93a20` 加入兩店隔離，`e07e529` 改善 P1-05、P1-08、P2-10。

| 編號 | 狀態 | 現況／本輪修改及證據 | 尚欠驗收或功能 |
| --- | --- | --- | --- |
| P0-01 安全 | Needs improvement | `server/app.py`、`server/admin_identity.py` 限制正式模式首次管理登入並清理 API 錯誤。SQLite 兩店測試用店主、編輯、唯讀及具名管理員核對私人文件、圖片、降級、撤銷和備份邊界。 | 全部匯出路徑、圖片完整解碼、員工 MFA、刪店外部儲存復原及獨立環境審查。 |
| P0-02 交易 | Needs improvement | `server/managed_validation.py`、`core.js`、`ui.js` 對帳後才可全額退款，可靠交付紀錄才可回補。Ledger API 測試確認被拒操作維持原狀。基準已有到期、最後一件及重試覆蓋。 | 訂金、多次付款、部分退款及預訂整合；本輪加強舊單已有關聯款項或退款時的全額付款／退款限制；介面在指示商戶自行收款／退款前提示核對，前端核心再次驗證。8 個精確提取的 guard 情景通過，完整回歸待 exact-commit CI。 |
| P0-03 備份 | Requires owner acceptance | `server/restore.py` 提供唯讀檔案驗證，修正空圖片備份還原；`server/test_backup_security.py` 使用虛構資料。 | 真實異地下載還原、通知、RPO／RTO，及新 P2 資料覆蓋。 |
| P0-04 帳戶 | Requires owner acceptance | 既有公開／邀請註冊、驗證重寄、重設密碼、店舖識別、服務端撤銷和商戶 TOTP。正式管理員須完成 MFA 才可操作商戶及授權。 | 真實 SMTP、管理員恢復演練、全角色 MFA 與會話核對。 |
| P0-05 訂閱 | Needs improvement | `server/trials.py`、`server/app.py`、`web/admin.html` 有 60 日範本、人工續期、帳戶碼及試用限制，基準 CI 已測相關模組。 | 到期及復權的兩店匯出驗收、人工轉化來源；既有期限須保留。 |
| P0-06 部署監控 | Needs improvement | Compose 既有重啟、健康、備份及 expiry worker。本輪 CI 加入隔離啟動及備份檔驗證。 | Staging 上線、資源及錯誤監控、SQLite 鎖告警、告警實送。 |
| P0-07 回歸 | In development | `ci.yml`、`tests/browser.cjs`、相應 Python 與 JS 回歸。本輪本機及 exact-commit CI 結果列於測試報告。 | 場景 A–I 尚未全覆蓋。 |
| P0-08 私隱 | Needs improvement | 現有店舖匯出、訂單去識別、刪店、獨立電郵偏好及試行條款。保留交易主體及現金記錄作為設計約束。 | 核准營運者、保留期及權利請求流程。CRM 尚無獨立刪除或保留政策。 |
| P1-01 UI/UX | Needs improvement | 基準 [UI/UX 審查](UI_UX_AUDIT.md) 已處理主要導航、焦點及空狀態。本輪修改數量控制與退款提示。 | 角色型端到端審查、讀屏及全部表單。 |
| P1-02 手機 | Needs improvement | Chromium 商戶巡頁擴至 320／360／390／430／768／820／1024／1366px，加入 320px 數量編輯。 | 實體 iPhone、Android、軟鍵盤、PWA 及 Safari。 |
| P1-03 快速開單 | In development | 已與庫存管理分頁，加入搜尋下拉選客及即時建立客戶。 `ui.js` 可直接輸入購物籃數量，驗證可售並支援移除。基準已有 SKU／規格搜尋、直接開單、留貨及原提交核對。 | CRM、折扣、部分款、渠道及安全草稿恢復。 |
| P1-04 商品庫存 | In development | 加入非破壞性上下架、禁止新單及重新上架。 基準有庫存清單、相片、規格、在途手填、庫存移動及低庫存；`tests/specs.cjs` 有規格回歸。 | 批量調整與部分到貨、封存及權限全流程。 |
| P1-05 CSV 匯入匯出 | Tested | `core.js`、`ui.js` 按 SKU 明確選擇覆蓋現貨或增加數量。逐行顯示預覽，擋重複 SKU、錯行及過期預覽。 | 另一次上載同一有效檔案並確認仍會再次增加。跨裝置業務批次去重仍待設計。 |
| P1-06 Onboarding | Needs improvement | 基準有註冊、引導、首單清單、空狀態及 /demo。 | 十分鐘目標以新店主實測，正式支援入口待確認。 |
| P1-07 工作台 | Needs improvement | 基準已有香港日界線、實收退款、逾期留貨、待執貨及對帳；`test.cjs` 有日界線回歸。 | 訂金尾數、預訂及異常整合。 |
| P1-08 財務 | Needs improvement | 現行整數分為金額單位並保存成交快照。全額退款新增實收核對。月報現會將歷史零成本標示為未確認，存在未知成本時省略整月毛利。 | 部分款、部分退款、明確區分實際零成本及缺失成本、日期範圍。 |
| P1-09 交收 | Needs improvement | 有寄件／自取佇列、運單和不含私隱的執貨 CSV，交付獨立記錄。 | 批量回報與實際面交選項的驗收。 |
| P1-10 平台後台 | Needs improvement | `web/admin.html` 有搜尋、續期、發碼、審計及 MFA 設定；本輪新增受限制首次設定。 | 合作碼、即時備份狀態、監控及操作權限覆核。 |
| P1-11 Landing | Needs improvement | `web/landing.html` 有定位、試用、示範、登入及政策。既有 Chromium 首頁測試。 | 確認客服、SEO 分享預覽及效能。 |
| P1-12 Demo | Needs improvement | `ui.js` 的本地虛構店已有最後一件貨、待出貨、多規格及 60 秒 [示範腳本](../PILOT.md)。 | 訂金、尾數和預訂功能開發後補合成場景。 |
| P1-13 效能 | Tested | `ui.js` 按月建立收款訂單索引，避免逐單掃描全帳簿。10,000 單、5,000 規格基準中位 410.72 ms，更新 18.61 ms，HTML 雜湊相同。 | 端到端載入／鎖競爭及圖片快取容量驗收。 |
| P1-14 文件及錯誤 | In development | 更新交接、追蹤、部署、回退及測試證據；API 回應移除內部錯誤詳細資料。 | 完成剩餘功能後補商戶操作及對帳文件。 |
| P2-01 CRM | In development | 加入完整客戶檔案及常用收件資料；本機開發已啟用。 獨立店舖客戶 ID、選客／建立、搜尋、封存、歷史訂單及實收統計；舊單身份未確認。 | 客戶私隱清理、專項 CSV、回購分析及 API／瀏覽器驗收。 |
| P2-02 折扣 | In development | 基準保存歷史成交單價及成本；新增純整數 `server/order_pricing.py`，支援固定／百分比折扣、自訂單價、運費分開、穩定分攤及逐件退款金額；獨立 Python 8 項測試通過。 | 已接入預設關閉的唯讀報價 API，伺服器從店舖商品價重算並核對版本；4 項獨立 helper 測試通過。加入鎖內版本化成交快照、原因、不可改歷史及公開查單分攤。新單依 `TALLY_ORDER_DISCOUNTS` 預設關閉。已加入 gated 商戶前端、CSV、月報減免及 JS 同規則；折扣專項 Chromium 及 exact-commit `b95cce4` CI、安全檢查 PASS；尚欠完整備份／回退與真機驗收。 |
| P2-03 訂金尾數 | Needs improvement | 新增 gated paymentVersion、不可改金流事件及鎖內限額驗證，沿用 Revision/operation ID。 | 已加入 gated 收款／退款 UI、尾數、查單及報表／訊息整合；尚欠沖銷更正、部分退貨、完整 API／瀏覽器及備份驗收。 |
| P2-04 預訂採購 | In development | 單 SKU 批次工作台、預訂單、伺服器截單、部分到貨、分配、延期、完成及交付閘門；接入既有付款、CRM、折扣及渠道。 | 缺貨單內減量取消、公開查單、報表及專項 API／瀏覽器／還原驗收。 |
| P2-07 合作碼 | In development | 獨立合作碼、期限、名額、驗證及人工付費轉化 API；不改價格或授權。 | 已接入管理及註冊 UI；專項 API／瀏覽器及還原驗收尚欠。 |
| P2-08 進階分析 | Needs improvement | 基準有補貨趨勢及月報，本輪改善現有月報運算規模。 | 已接入月度進階分析、穩定客戶 ID 回購、批次累計與 CSV；任意日期範圍、退款分攤及驗收尚欠。 |
| P2-09 渠道 | Requires owner acceptance | `TALLY_SALES_CHANNELS` 預設關閉。啟用後可管理自訂渠道，開單選擇渠道，搜尋當時及現時名稱，並匯出月報。舊單列未指定，渠道名稱快照與付款方式分開。JS、SQLite API 及 Chromium 核對。 | 已加入渠道淨收、減免、待收及預訂單指標；整合及實際店務驗收尚欠。 |
| P2-10 訊息 | Needs improvement | `ui.js` 可選現有狀態的範本及預覽，含取消、退款、寄件及運單。旗標關閉時保留預設模板，開啟後具權限店主可保存自訂純文字及容許的變數。`server/test_order_templates.py` 驗證權限、限額、原操作重試及修訂。 | 已接入訂金、尾數、部分退款及預訂到貨／等待到貨自訂範本與狀態守衛；專項驗收及實際店務確認尚欠。功能旗標須經驗收才可啟用。 |

下一輪先完成兩店安全及回歸證據，再以現有 `Tallymint-2` 訂單與帳簿建立可測試的部分付款、折扣與歷史遷移。預訂需要沿用相同付款對帳。CRM 及渠道採明確關聯，避免按舊名稱猜測。

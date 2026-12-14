# V1.0 測試證據

Git 基準 `569a959d52a712fad380953603f0a381567d44ab`。本機測試涵蓋程式提交 `407d2d3` 的工作樹。更新後 GitHub Actions 必須以相同 head SHA 的 push 結果核對。正式環境使用獨立的 [放行條件](V1_RELEASE_ACCEPTANCE.md)。

## GitHub 基準

| 測試 SHA | 執行 | 結果 |
| --- | --- | --- |
| `569a959d52a712fad380953603f0a381567d44ab` | [Tallymint CI](https://github.com/Kylekk29/Tallymint/actions/runs/49266957441) | PASS，基準工作流完成 |
| `569a959d52a712fad380953603f0a381567d44ab` | [Static Security Checks](https://github.com/Kylekk29/Tallymint/actions/runs/49266957418) | PASS，基準工作流完成 |

## 本輪 Windows 隔離測試

Windows、Python 3.12.9、Node 24.20.0、Playwright 1.57.0、Chromium 143。SQLite 使用獨立暫存路徑。瀏覽器使用 loopback HTTPS、自簽測試憑證及模擬郵件。

| 指令或驗收 | 結果 |
| --- | --- |
| `python build_frontend.py`、`node --check core.js`、`node --check ui.js`、`node --check web/sw.js` | PASS |
| `node test.cjs` | PASS 23 組 |
| `node tests/merchant_ui.cjs` | PASS 5 組，含訊息私隱與付款通知 |
| `node tests/specs.cjs` | PASS 1 組 |
| `python -m compileall -q server` | PASS |
| `python -m unittest discover -s server -p 'test_*.py'` | PASS，178 項中 121 通過、57 跳過、0 失敗，194.854 秒。跳過包含需隔離 PostgreSQL 的測試。首輪在安全回歸測試仍在整合時有 6 個失敗、1 個例外及 56 跳過，原因是新增測試遺留正式模式變數。已修正並重跑。 |
| `python -m unittest` 個別帳簿、權限、備份回歸 | PASS。帳簿 9 項、帳戶及權限 29 項、備份 11 項。測試有重疊，不能與完整套件相加。 |
| `node tests/landing.cjs`、`node tests/track.cjs`、`node tests/browser.cjs` | PASS。首頁及追蹤各驗 5 個寬度，商戶巡頁 8 個寬度及 64 個頁面組合。第二輪整合瀏覽器測試包含新訊息選項。 |
| `python tests/local_smoke.py` | PASS，本機 Windows HTTPS launcher 及初始管理登入。 |
| `bandit -r server -x server/test_app.py,server/test_backup.py -ll` | PASS，0 中／高嚴重度發現。 |
| `pip-audit -r server/requirements.txt` | PASS，執行時沒有已知漏洞。 |
| 390px Chromium 正式模式隔離 MFA 設定 | PASS，首次登入、密碼更改、TOTP 登記、登出及重新登入、管理 API 權限，無頁面例外。 |
| 隔離 CLI 備份、唯讀驗證、還原與核對 | PASS，一間虛構店舖的商品圖片、庫存移動、訂單、收款及授權保留，既有會話清除、SQLite integrity check 成功。加密檔 5,305 bytes，備份 1.45 秒，驗證、還原及核對 1.06 秒。網絡取檔及重開服務未包含在計時內。 |
| CI Bash 腳本與 Docker CMD 靜態語法 | PASS，`bash -n` |
| Docker Compose、Caddy、Docker build、隔離容器真實啟動、Windows EXE build、Linux launcher 及封包 | 本機 NOT RUN。Windows 無 Docker，這些工作由 GitHub Actions 執行。 |
| Firefox、WebKit、macOS 及實體 iPhone／Android | NOT RUN |
| 正式 SMTP、異地備份、Nginx、告警、RPO／RTO 及真實商戶 | NOT RUN，由獨立環境及負責人驗收。 |

## 月報效能

使用 Node VM 載入同一前端入口及固定虛構資料，包含一店 5,000 商品規格、10,000 單及 10,000 筆帳簿記錄，半數在查詢月份。預熱一次後各測七次。中位耗時由 410.72 ms 降至 18.61 ms，兩版本的月報 HTML SHA-256 均為 `44687fc7811b23088c76d4e8182936db27e76ed447ff776b0c0b64679be10b28`。測量涵蓋月報資料篩選及 HTML 組裝，瀏覽器繪製、同步、圖片載入及多店負載仍待量度。

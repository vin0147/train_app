# 台灣鐵路即時時刻查詢系統

本專案為台灣鐵路（台鐵）即時時刻查詢工具，提供 **命令列介面 (CLI)** 與 **Tkinter 圖形介面 (GUI)** 兩種使用方式，透過即時發送 HTTP POST 請求並解析網頁 HTML 取得列車班次資訊。

## 專案檔案結構

| 檔案 | 說明 |
| :--- | :--- |
| `train.py` | 核心爬蟲模組。負責從台鐵首頁探勘熱門車站代碼字典（含離線備援清單），以及發送查詢請求並支援表格與卡片兩種 HTML 版型解析。 |
| `app.py` | 命令列互動介面 (CLI)。呼叫 `train.py` 進行連續查詢，支援預設今日日期、預設全天時段與輸入 `-1` 離開系統。 |
| `gui_train.py` | Tkinter 桌面應用程式 (GUI)。採用純函式與多執行緒 (`threading`) 背景爬蟲架構，支援起訖站對調、時段選擇與 `Treeview` 表格呈現。 |

## 環境需求與安裝

- **Python 3**（須包含標準函式庫 `tkinter`）
- **第三方套件**：
  - `requests`
  - `beautifulsoup4`
  - `lxml`
  - `urllib3`（安裝 `requests` 時會自動安裝）

安裝相依套件：

```bash
pip install requests beautifulsoup4 lxml
```

## 使用方式

### 1. 啟動命令列查詢系統 (CLI)

```bash
python app.py
```

- 依序輸入出發站與到達站（中文站名，例如：`台北`、`台中`）。
- 乘車日期直接按 `Enter` 預設為當天（`YYYY/MM/DD`）。
- 查詢起始與終止時間直接按 `Enter` 預設為 `00:00` 至 `23:59`。
- 在出發站點提示輸入 `-1` 可離開程式。

### 2. 啟動桌面圖形介面 (GUI)

```bash
python gui_train.py
```

- 從下拉選單選擇出發站與抵達站（內建 27 個常用車站），可點擊 `⇄` 快速對調起訖站。
- 確認乘車日期（格式 `YYYY/MM/DD`，預設填入當天）與時段範圍後，點擊「🔍 查詢即時車次」。
- 查詢過程中按鈕會暫時停用並顯示狀態提示，完成後於表格列出「車次、車種、出發時間、抵達時間、行車時間、全票票價」。

### 3. 單獨測試核心模組

```bash
python train.py
```

會測試 `get_all_stations()` 是否能取得車站清單並印出載入數量與範例代碼。

## 程式實作說明與注意事項

- **資料來源端點**：`https://www.railway.gov.tw/tra-tip-web/tip/tip001/tip112/querybytime`
- **雙版型解析**：`train.py` 與 `gui_train.py` 皆支援解析台鐵回傳的傳統表格版型（`tr.trip-column`）與響應式卡片版型（`div.bk_3_list.columns`）。
- **車站清單差異**：
  - `train.py` 會優先從台鐵首頁 `#cityHot` 動態擷取熱門車站清單，若連線失敗則回傳內建 22 個站點的備援字典。
  - `gui_train.py` 使用程式內建的 `STATIONS_MAP`（共 27 個常用車站）。
- **連線與維護提醒**：
  - 程式碼請求目前設定 `verify=False` 以忽略 SSL 憑證驗證，並使用靜態 `_csrf` 表單欄位。
  - 本專案依賴台鐵官方網頁的 HTML 結構與查詢參數，若台鐵網站改版或調整 CSRF 驗證機制，可能會導致查詢失敗或回傳空結果。

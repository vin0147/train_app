# -*- coding: utf-8 -*-
"""
gui_train.py — 台灣鐵路即時時刻查詢系統 (Tkinter 動態爬蟲版)
=============================================================================
【教學定位】
  本範例為 Python 網頁爬蟲與 Tkinter 桌面應用的整合實戰。
  專為初學者設計：
    1. 零物件導向 (No Class / No OOP)：全篇採用純函式 (def) 與直譯流程，好讀好改。
    2. 即時動態爬取 (Live Scraping)：無須資料庫，每次查詢皆發送請求取得台鐵最新動態。
    3. 多執行緒防卡死 (Multi-threading)：網路請求置於背景執行緒，避免 GUI 視窗反白無回應。
    4. 介面防呆機制 (UI Defense)：查詢進行中自動停用按鈕，狀態 Label 即時給予回饋。
=============================================================================
"""

import time
import threading
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

import requests
from bs4 import BeautifulSoup
import urllib3

# 關閉 SSL 憑證警告 (避免終端雜訊干擾教學)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =============================================================================
# 一、全域常數與車站字典設定
# =============================================================================
API_URL = "https://www.railway.gov.tw/tra-tip-web/tip/tip001/tip112/querybytime"

# 常用台鐵車站名稱與官方代碼對照字典
STATIONS_MAP = {
    "基隆": "0900-基隆", "七堵": "0930-七堵", "南港": "0980-南港",
    "松山": "0990-松山", "台北": "1000-台北", "萬華": "1010-萬華",
    "板橋": "1020-板橋", "樹林": "1040-樹林", "桃園": "1080-桃園",
    "中壢": "1100-中壢", "新竹": "1210-新竹", "苗栗": "3160-苗栗",
    "豐原": "3230-豐原", "台中": "3300-台中", "彰化": "3360-彰化",
    "員林": "3390-員林", "嘉義": "4080-嘉義", "新營": "4120-新營",
    "台南": "4220-台南", "高雄": "4400-高雄", "屏東": "5000-屏東",
    "潮州": "5050-潮州", "台東": "6000-台東", "玉里": "6110-玉里",
    "花蓮": "7000-花蓮", "羅東": "7130-羅東", "宜蘭": "7160-宜蘭"
}


# =============================================================================
# 二、爬蟲核心函式 (純函式，負責向台鐵端點抓取並解析 HTML)
# =============================================================================
def fetch_trains_from_web(start_code, end_code, ride_date, start_time="00:00", end_time="23:59"):
    """
    發送 POST 請求爬取台鐵時刻，回傳車次字典串列
    """
    form_data = {
        "_csrf": "b888309c-cf44-489c-98de-92535bf7e881",
        "trainTypeList": "ALL",
        "transfer": "ONE",
        "startStation": start_code,
        "endStation": end_code,
        "rideDate": ride_date,
        "startOrEndTime": "true",
        "startTime": start_time,
        "endTime": end_time
    }

    resp = requests.post(API_URL, data=form_data, verify=False, timeout=12)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    results = []

    # 情況 A：標準表格版型 (table.trip-column)
    trs = soup.find_all("tr", class_="trip-column")
    if trs:
        for tr in trs:
            raw_title = tr.find("a").text.strip() if tr.find("a") else "台鐵列車"
            parts = raw_title.split()
            train_type = parts[0] if len(parts) >= 2 else "台鐵列車"
            train_no = parts[1] if len(parts) >= 2 else raw_title

            tds = [td.text.strip() for td in tr.find_all("td")]
            dep_time = tds[1] if len(tds) > 1 else ""
            arr_time = tds[2] if len(tds) > 2 else ""
            duration = tds[3] if len(tds) > 3 else ""
            price = tds[6] if len(tds) > 6 else ""

            results.append({
                "no": train_no,
                "type": train_type,
                "dep": dep_time,
                "arr": arr_time,
                "duration": duration,
                "price": price
            })
    else:
        # 情況 B：響應式卡片版型 (div.bk_3_list)
        cards = soup.find_all("div", class_="bk_3_list columns")
        for card in cards:
            raw_title = card.find("a").text.strip() if card.find("a") else "台鐵列車"
            parts = raw_title.split()
            train_type = parts[0] if len(parts) >= 2 else "台鐵列車"
            train_no = parts[1] if len(parts) >= 2 else raw_title

            spans = [span.text.strip() for span in card.find_all("div", class_="bk_3bg2")]
            dep_time = spans[1] if len(spans) > 1 else ""
            arr_time = spans[2] if len(spans) > 2 else ""
            duration = spans[3] if len(spans) > 3 else ""
            price = spans[5] if len(spans) > 5 else ""

            results.append({
                "no": train_no,
                "type": train_type,
                "dep": dep_time,
                "arr": arr_time,
                "duration": duration,
                "price": price
            })

    return results


# =============================================================================
# 三、多執行緒與事件控制函式 (UI 控制與防呆邏輯)
# =============================================================================
def swap_stations():
    """起訖站快速對調"""
    orig = combo_origin.get()
    dest = combo_dest.get()
    combo_origin.set(dest)
    combo_dest.set(orig)

def on_query_click():
    """
    【主執行緒】使用者按下「查詢車次」按鈕
    1. 驗證欄位
    2. 禁用按鈕 (防重複點擊)
    3. 更新狀態 Label
    4. 啟動背景執行緒 (Threading) 執行爬蟲，防視窗凍結
    """
    origin = combo_origin.get()
    dest = combo_dest.get()
    ride_date = entry_date.get().strip()
    start_t = combo_start_time.get()
    end_t = combo_end_time.get()

    if origin == dest:
        messagebox.showwarning("輸入錯誤", "出發站與抵達站不能相同！")
        return

    if not ride_date:
        messagebox.showwarning("輸入錯誤", "乘車日期不能為空！")
        return

    # 防呆第 1 步：關閉查詢按鈕，避免使用者重複瘋狂點擊
    btn_query.config(state="disabled", text="⏳ 正在查詢中...")

    # 防呆第 2 步：更新 Label 提示文字
    lbl_status.config(
        text=f"🔍 正在連線台鐵官方查詢 [{origin} ➔ {dest}] 最新班次，請稍候...",
        foreground="#d97706"
    )

    # 防呆第 3 步：啟動背景工作執行緒執行爬蟲 (daemon=True 隨主程式關閉)
    worker = threading.Thread(
        target=query_worker,
        args=(origin, dest, ride_date, start_t, end_t),
        daemon=True
    )
    worker.start()

def query_worker(origin, dest, ride_date, start_t, end_t):
    """
    【背景執行緒】專門處理耗時的網路連線與資料爬取
    完成後使用 root.after 回到主執行緒更新 GUI 畫面
    """
    start_code = STATIONS_MAP.get(origin, f"1000-{origin}")
    end_code = STATIONS_MAP.get(dest, f"3300-{dest}")

    t_start = time.time()
    try:
        # 發送網路請求爬取
        trains = fetch_trains_from_web(start_code, end_code, ride_date, start_t, end_t)
        elapsed = time.time() - t_start

        # 爬取完成，切回主執行緒渲染表格
        root.after(0, update_ui_success, trains, origin, dest, elapsed)

    except Exception as e:
        # 發生異常，切回主執行緒顯示錯誤
        root.after(0, update_ui_error, str(e))

def update_ui_success(trains, origin, dest, elapsed):
    """
    【主執行緒】查詢成功：渲染表格、更新狀態、恢復按鈕
    """
    # 1. 清空舊表格內容
    for row in tree.get_children():
        tree.delete(row)

    # 2. 逐筆插入新爬取到的資料 (斑馬紋底色)
    if trains:
        for idx, t in enumerate(trains):
            tag = "even" if idx % 2 == 0 else "odd"
            tree.insert("", "end", values=(
                t["no"],
                t["type"],
                t["dep"],
                t["arr"],
                t["duration"],
                t["price"]
            ), tags=(tag,))
        
        lbl_status.config(
            text=f"✅ 查詢成功！[{origin} ➔ {dest}] 共找到 {len(trains)} 班列車 ｜ 最新動態爬取耗時：{elapsed:.2f} 秒",
            foreground="#16a34a"
        )
    else:
        lbl_status.config(
            text=f"ℹ️ [{origin} ➔ {dest}] 於該時段內未查詢到任何班次，請確認日期是否超過預售限制。",
            foreground="#4b5563"
        )

    # 3. 恢復查詢按鈕狀態
    btn_query.config(state="normal", text="🔍 查詢即時車次")

def update_ui_error(error_message):
    """
    【主執行緒】查詢失敗：提示錯誤、恢復按鈕
    """
    lbl_status.config(text=f"❌ 查詢失敗：{error_message}", foreground="#dc2626")
    btn_query.config(state="normal", text="🔍 查詢即時車次")
    messagebox.showerror("連線異常", f"無法連線台鐵官方取得班次：\n{error_message}")


# =============================================================================
# 四、主程式視窗與介面佈局 (純 Procedural 排版，完全無 Class)
# =============================================================================
# 1. 建立主視窗
root = tk.Tk()
root.title("🚆 台灣鐵路即時時刻查詢系統 (Tkinter 動態爬蟲版)")
root.geometry("900x600")
root.minsize(800, 500)

# 2. 設定整體樣式風格
style = ttk.Style()
try:
    style.theme_use("clam")
except Exception:
    pass

style.configure("Title.TLabel", font=("Microsoft JhengHei UI", 16, "bold"), foreground="#1e3a8a")
style.configure("Sub.TLabel", font=("Microsoft JhengHei UI", 9), foreground="#64748b")
style.configure("Action.TButton", font=("Microsoft JhengHei UI", 10, "bold"), background="#2563eb", foreground="#ffffff")
style.configure("Treeview.Heading", font=("Microsoft JhengHei UI", 10, "bold"), background="#e2e8f0")
style.configure("Treeview", font=("Microsoft JhengHei UI", 9), rowheight=26)
style.map("Treeview", background=[("selected", "#bfdbfe")], foreground=[("selected", "#1e3a8a")])

# 3. 頂部標題區塊
frame_top = ttk.Frame(root, padding="15 10 15 5")
frame_top.pack(fill="x")

lbl_title = ttk.Label(frame_top, text="🚆 台鐵即時時刻動態查詢系統", style="Title.TLabel")
lbl_title.pack(anchor="w")

lbl_sub = ttk.Label(
    frame_top,
    text="教學實戰：純函式架構 ｜ 每次點擊即時爬蟲 ｜ 多執行緒 (Threading) 防卡死 ｜ 查詢中停用按鈕防呆",
    style="Sub.TLabel"
)
lbl_sub.pack(anchor="w", pady=(2, 0))

# 4. 查詢條件控制卡片 (LabelFrame)
frame_ctrl = ttk.LabelFrame(root, text=" 查詢條件設定 ", padding="12 10")
frame_ctrl.pack(fill="x", padx=15, pady=8)

# 第一列：出發站、對調、抵達站、乘車日期
row1 = ttk.Frame(frame_ctrl)
row1.pack(fill="x", pady=4)

station_list = list(STATIONS_MAP.keys())

ttk.Label(row1, text="出發站：", font=("Microsoft JhengHei UI", 10)).pack(side="left")
combo_origin = ttk.Combobox(row1, values=station_list, width=8, state="readonly")
combo_origin.set("台北")
combo_origin.pack(side="left", padx=(0, 6))

btn_swap = ttk.Button(row1, text="⇄", width=3, command=swap_stations)
btn_swap.pack(side="left", padx=(0, 6))

ttk.Label(row1, text="抵達站：", font=("Microsoft JhengHei UI", 10)).pack(side="left")
combo_dest = ttk.Combobox(row1, values=station_list, width=8, state="readonly")
combo_dest.set("台中")
combo_dest.pack(side="left", padx=(0, 15))

ttk.Label(row1, text="乘車日期 (YYYY/MM/DD)：", font=("Microsoft JhengHei UI", 10)).pack(side="left")
entry_date = ttk.Entry(row1, width=12)
entry_date.insert(0, datetime.now().strftime("%Y/%m/%d"))
entry_date.pack(side="left")

# 第二列：時段篩選、查詢按鈕
row2 = ttk.Frame(frame_ctrl)
row2.pack(fill="x", pady=(6, 2))

ttk.Label(row2, text="時段範圍：", font=("Microsoft JhengHei UI", 10)).pack(side="left")
time_slots = [f"{h:02d}:00" for h in range(24)] + ["23:59"]

combo_start_time = ttk.Combobox(row2, values=time_slots, width=6, state="readonly")
combo_start_time.set("00:00")
combo_start_time.pack(side="left", padx=(0, 4))

ttk.Label(row2, text="至", font=("Microsoft JhengHei UI", 10)).pack(side="left", padx=2)

combo_end_time = ttk.Combobox(row2, values=time_slots, width=6, state="readonly")
combo_end_time.set("23:59")
combo_end_time.pack(side="left", padx=(0, 20))

btn_query = ttk.Button(row2, text="🔍 查詢即時車次", command=on_query_click, style="Action.TButton")
btn_query.pack(side="left")

# 5. 結果呈現表格 (Treeview + 垂直滾動軸)
frame_table = ttk.Frame(root, padding="15 0 15 5")
frame_table.pack(fill="both", expand=True)

cols = ("no", "type", "dep", "arr", "duration", "price")
tree = ttk.Treeview(frame_table, columns=cols, show="headings", selectmode="browse")

tree.heading("no", text="車次")
tree.heading("type", text="車種")
tree.heading("dep", text="出發時間")
tree.heading("arr", text="抵達時間")
tree.heading("duration", text="行車時間")
tree.heading("price", text="全票票價")

tree.column("no", width=90, anchor="center")
tree.column("type", width=140, anchor="center")
tree.column("dep", width=100, anchor="center")
tree.column("arr", width=100, anchor="center")
tree.column("duration", width=120, anchor="center")
tree.column("price", width=100, anchor="center")

scrollbar = ttk.Scrollbar(frame_table, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)

tree.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# 斑馬紋交替行底色
tree.tag_configure("even", background="#ffffff")
tree.tag_configure("odd", background="#f8fafc")

# 6. 底部動態狀態列
frame_status = ttk.Frame(root, padding="15 6 15 8")
frame_status.pack(fill="x", side="bottom")

lbl_status = ttk.Label(
    frame_status,
    text="請選擇出發站、抵達站與日期後，點擊『查詢即時車次』開始爬取最新動態。",
    font=("Microsoft JhengHei UI", 9),
    foreground="#64748b"
)
lbl_status.pack(side="left")

# =============================================================================
# 五、視窗事件主迴圈啟動
# =============================================================================
if __name__ == "__main__":
    root.mainloop()

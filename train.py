# -*- coding: utf-8 -*-
"""
train.py — 台鐵即時時刻查詢核心模組 (Jerry 老師課堂真相源)
支援首頁熱門車站字典自動探勘 (cityHot) 與雙模解析 (表格 trip-column vs 卡片 bk_3_list)。
"""
import requests
from bs4 import BeautifulSoup
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

api_url = "https://www.railway.gov.tw/tra-tip-web/tip/tip001/tip112/querybytime"
url = "https://www.railway.gov.tw/tra-tip-web/tip"

# 模式一：解析傳統表格版型
def parse_table_format(soup):       
    trs = soup.find_all("tr", class_="trip-column")         
    print(f"📊 [表格版型] 查詢到 {len(trs)} 筆班次 ----------------------------------------")
    
    for tr in trs:
        train_no = tr.find("a").text.strip() if tr.find("a") else "未知"
        tds = [td.text.strip() for td in tr.find_all("td")]
        time_info = tds[1:4] if len(tds) >= 4 else ["", "", ""]
        price = tds[6] if len(tds) >= 7 else ""
        ticket = tds[9] if len(tds) >= 10 else ""
    
        print(f"車次:{train_no:<6} 出發:{time_info[0]} 抵達:{time_info[1]} 行程:{time_info[2]} 票價:{price:<5} 訂票:{ticket}")   

# 模式二：解析卡片區塊版型
def parse_card_format(soup):
    cards = soup.find_all("div", class_="bk_3_list columns")    
    print(f"📱 [卡片版型] 查詢到 {len(cards)} 筆班次 ----------------------------------------")     
    
    for card in cards:
        train_no = card.find("a").text.strip() if card.find("a") else "未知"
        spans = [span.text.strip() for span in card.find_all("div", class_="bk_3bg2")]
        
        start_t = spans[1] if len(spans) > 1 else ""
        end_t = spans[2] if len(spans) > 2 else ""
        dur = spans[3] if len(spans) > 3 else ""
        price = spans[5] if len(spans) > 5 else ""
        ticket = spans[7] if len(spans) > 7 else ""
    
        print(f"車次:{train_no:<6} 出發:{start_t} 抵達:{end_t} 行程:{dur} 票價:{price:<5} 訂票:{ticket}")  

def get_train_data(startStation, endStation, rideDate, startTime="00:00", endTime="23:59"):
    """
    發送 POST 請求至台鐵官方查詢端點
    """
    form_data = {
        "_csrf": "b888309c-cf44-489c-98de-92535bf7e881",
        "trainTypeList": "ALL",
        "transfer": "ONE",
        "startStation": startStation,
        "endStation": endStation,
        "rideDate": rideDate,
        "startOrEndTime": "true",
        "startTime": startTime,
        "endTime": endTime
    }
    
    try:
        resp = requests.post(api_url, data=form_data, verify=False, timeout=12)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            if soup.find("table", class_="itinerary-controls"):
                parse_table_format(soup)
            else:
                parse_card_format(soup)
        else:
            print(f"查詢失敗，狀態碼：{resp.status_code}")
    except Exception as e:
        print("連線發生異常：", e)

def get_all_stations():
    """
    從台鐵首頁熱門城市選單中自動探勘車站中文名稱與官方代碼映射
    """
    try:
        resp = requests.get(url, verify=False, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")   
            city_hot = soup.find(id="cityHot")
            if city_hot:
                lis = city_hot.find_all("li")
                stations = {}
                for li in lis:
                    name = li.text.strip()
                    btn = li.find("button")
                    if btn and btn.get("title"):
                        stations[name] = btn.get("title")
                if stations:
                    return stations
    except Exception:
        pass
        
    # 課堂備援字典 (若無網路連線或網站維護時之防呆)
    return {
        "基隆": "0900-基隆", "七堵": "0930-七堵", "南港": "0980-南港", 
        "松山": "0990-松山", "台北": "1000-台北", "萬華": "1010-萬華", 
        "板橋": "1020-板橋", "樹林": "1040-樹林", "桃園": "1080-桃園", 
        "內壢": "1090-內壢", "中壢": "1100-中壢", "新竹": "1210-新竹", 
        "苗栗": "3160-苗栗", "台中": "3300-台中", "彰化": "3360-彰化", 
        "嘉義": "4080-嘉義", "台南": "4220-台南", "高雄": "4400-高雄", 
        "屏東": "5000-屏東", "宜蘭": "7160-宜蘭", "花蓮": "7000-花蓮", 
        "台東": "6000-台東"
    }

if __name__ == "__main__":
    print("train.py 測試：探勘站點清單...")
    st = get_all_stations()
    print(f"共載入 {len(st)} 個站點。")
    print("測試板橋代碼：", st.get("板橋"))

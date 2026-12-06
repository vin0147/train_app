# -*- coding: utf-8 -*-
"""
app.py — 台鐵即時時刻命令列查詢系統 (CLI 終端應用)
整合 datetime 自動填入今日日期、支援 Enter 預設全天時段、連續查詢迴圈與優雅退出。
"""
from datetime import datetime
from train import get_all_stations, get_train_data

def run_app():
    stations = get_all_stations()
    
    print("=" * 60)
    print("🚆 歡迎使用台灣鐵路即時時刻命令列查詢系統 (Jerry 老師課堂版)")
    print("=" * 60)
    print("可查詢站點範例：", "、".join(list(stations.keys())[:10]), "...")
    print("-" * 60)

    while True:
        startStation = input("\n請輸入出發站點 (輸入 -1 離開系統)：").strip()
        if startStation == "-1":
            break
            
        endStation = input("請輸入到達站點：").strip()
        
        date_input = input("請輸入乘車日期 (直接按 Enter 預設今天)：").strip()
        if not date_input:
            rideDate = datetime.now().strftime("%Y/%m/%d")
        else:
            rideDate = date_input
            
        start_t = input("請輸入查詢起始時間 (預設 00:00)：").strip()
        startTime = start_t if start_t else "00:00"
        
        end_t = input("請輸入查詢終止時間 (預設 23:59)：").strip()
        endTime = end_t if end_t else "23:59"
        
        print(f"\n🔍 正在為您查詢：{startStation} ➔ {endStation} ｜ 日期：{rideDate} ｜ 時段：{startTime} ~ {endTime}")
        
        if startStation in stations and endStation in stations:
            get_train_data(stations[startStation], stations[endStation], rideDate, startTime, endTime)
        else:
            print("❌ 站點名稱輸入錯誤或不在支援清單中，請重新輸入！")
            
        choose = input("\n是否繼續查詢下一班列車？(Y/N，預設 Y)：").strip().upper()
        if choose == "N":
            break

    print("\n👋 感謝使用本系統，祝您旅途平安順心！")

if __name__ == "__main__":
    run_app()

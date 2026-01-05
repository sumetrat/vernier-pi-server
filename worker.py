import time
import json
import os
import sys
import requests 
import socket
import subprocess
from datetime import datetime
from gdx import gdx
import gspread
from google.oauth2.service_account import Credentials
import gc

# Timeouts
socket.setdefaulttimeout(60)
sys.stdout.reconfigure(line_buffering=True)

# ==========================================
# 🔔 LINE CONFIGURATION
# ==========================================
LINE_ACCESS_TOKEN = 'OYiVnR2eMQuwEy0ImV73I5nKs4PLizTZY1UXoIM6F+63Q/7pa2U6N0obhekMGCbx2wjlumYV4EvYsIiSrcMFSKsvz1h2Xwo3AxnZACAy406MWimj6Kp0GObFbG+OuPB4lDxBbel+V6ZGcD6Sh2+yJQdB04t89/1O/w1cDnyilFU='
LINE_USER_ID = 'Ua923d081e3c397eb1d61aaa7e61ade80'

def send_line_notify(message):
    try:
        url = 'https://api.line.me/v2/bot/message/push'
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {LINE_ACCESS_TOKEN}'
        }
        data = {'to': LINE_USER_ID, 'messages': [{'type': 'text', 'text': message}]}
        requests.post(url, headers=headers, json=data, timeout=10)
    except: pass

# ==========================================
# 📚 SENSOR LIBRARY
# ==========================================
SENSOR_PROFILES = {
    "GDX-TMP": { "ids": [1], "headers": ["Temperature"] },
    "GDX-LC":  { "ids": [1, 2, 5, 6, 7], "headers": ["Light (lux)", "UV", "Red", "Green", "Blue"] },
    "GDX-ACC": { 
        "ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], 
        "headers": ["X-Axis", "Y-Axis", "Z-Axis", "X-Axis-H", "Y-Axis-H", "Z-Axis-H", "X-Gyro", "Y-Gyro", "Z-Gyro", "Altitude", "Angle"] 
    },
    "DEFAULT": { "ids": [1], "headers": ["Value 1"] }
}

PROJECT_DIR = '/home/pi/vernier_project'
SHEET_ID = '18YqvkKdvhgVIR9m0G9j_Ai8TNosrADyip8GU0KKyGMI' 
SERVICE_ACCOUNT_FILE = os.path.join(PROJECT_DIR, 'credentials.json')
CONFIG_PATH = os.path.join(PROJECT_DIR, 'config.json')

def get_gspread_client():
    scope = ['https://www.googleapis.com/auth/spreadsheets', "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scope)
    return gspread.authorize(creds)

def create_new_worksheet_session(initial_header=None):
    print("📅 [DEBUG] เริ่มสร้าง Sheet ใหม่...")
    for attempt in range(1, 4):
        try:
            client = get_gspread_client()
            sh = client.open_by_key(SHEET_ID)
            sheet_name = datetime.now().strftime("%d %b %H.%M.%S")
            try:
                ws = sh.add_worksheet(title=sheet_name, rows=1000, cols=20)
                print(f"✅ สร้างสำเร็จ: '{sheet_name}'")
                if initial_header: ws.append_row(initial_header)
                return sheet_name
            except Exception as e:
                print(f"⚠️ สร้างไม่ได้ ({e}) -> ใช้ Sheet1")
                return "Sheet1"
        except Exception as e:
            time.sleep(5)
    return "Sheet1"

def send_data_row(row, target_sheet_name):
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            print(f"☁️ [Upload] กำลังส่ง (รอบที่ {attempt})...")
            client = get_gspread_client()
            sh = client.open_by_key(SHEET_ID)
            
            if target_sheet_name and target_sheet_name != "Sheet1":
                try: ws = sh.worksheet(target_sheet_name)
                except: ws = sh.sheet1
            else:
                ws = sh.sheet1
            
            ws.append_row(row)
            print(f"✅ [SUCCESS] ส่งสำเร็จ!")
            return True
        except Exception as e:
            print(f"❌ [Fail] {e}")
            if attempt < max_retries: time.sleep(5)
            else: return False

def system_reset_bluetooth():
    """ สั่งรีเซ็ต Bluetooth ระดับ OS (ใช้ตอนเริ่มโปรแกรมใหม่ๆ) """
    print("♻️ [System] Preparing Bluetooth stack...")
    try:
        subprocess.run(["sudo", "hciconfig", "hci0", "down"], check=False)
        time.sleep(1)
        subprocess.run(["sudo", "hciconfig", "hci0", "up"], check=False)
        time.sleep(3)
    except: pass

def run_worker():
    print("🚀 Worker V16.0 (Rebirth Edition)")
    send_line_notify("🟢 ระบบเริ่มทำงาน (Rebirth Mode)")

    # รีเซ็ต Bluetooth ทุกครั้งที่โปรแกรมเริ่มใหม่ (เหมือนเปิดเครื่องใหม่)
    system_reset_bluetooth()

    active_sheet_name = "Sheet1"
    current_profile_key = None 
    gdx_sensor = None 

    while True:
        try:
            # 1. Config
            config = {}
            try:
                with open(CONFIG_PATH, 'r', encoding='utf-8') as f: config = json.load(f)
            except: pass
            
            target_device = config.get('sensor_serial', 'GDX-TMP').strip()
            location = config.get('location', 'Unknown')

            # 2. Profile
            selected_profile = SENSOR_PROFILES["DEFAULT"]
            selected_key = "DEFAULT"
            for key, profile in SENSOR_PROFILES.items():
                if key in target_device.upper(): 
                    selected_profile = profile
                    selected_key = key
                    break
            
            # 3. Create Sheet
            if selected_key != current_profile_key:
                print(f"\n🔄 [Change] Sensor ใหม่: {selected_key}")
                header = ["Date", "Time", "Location", "Sensor ID"] + selected_profile["headers"]
                new_name = create_new_worksheet_session(header)
                if new_name: active_sheet_name = new_name
                current_profile_key = selected_key

            # 4. Connect
            print(f"\n🔍 [Scan] ค้นหา: {target_device}")
            
            if gdx_sensor:
                try: gdx_sensor.close() 
                except: pass
                gdx_sensor = None
                gc.collect()

            gdx_sensor = gdx.gdx()
            try:
                gdx_sensor.open_ble(target_device)
                print("⏳ [Connect] เจอแล้ว... เชื่อมต่อ...")
                time.sleep(5)
                gdx_sensor.select_sensors(selected_profile["ids"])
                print("✅ [Connect] สำเร็จ!")
            except Exception as e:
                print(f"⚠️ [Connect Fail] {e}")
                
                # ถ้าเจอ Error Zombie -> ฆ่าตัวตายเพื่อให้ Systemd ปลุกชีพใหม่
                error_msg = str(e)
                if "Service Discovery" in error_msg or "bool" in error_msg or "EOFError" in error_msg:
                    print("💀 Critical Bluetooth Error -> Restarting Process...")
                    sys.exit(1) # จบโปรแกรม Systemd จะ Restart ให้
                
                time.sleep(5)
                continue

            # 5. Read Loop
            fail_counter = 0
            while True:
                try:
                    # Hot-Swap Check
                    try:
                        with open(CONFIG_PATH, 'r') as f: 
                            current_conf = json.load(f)
                            new_target = current_conf.get('sensor_serial', '').strip()
                            interval_sec = float(current_conf.get('interval', 1)) * 60
                            
                            # ถ้าเจอคำสั่งเปลี่ยน Sensor -> ฆ่าตัวตายทันที
                            if new_target != target_device: 
                                print("👋 Hot-Swap Detected -> Restarting Process for Clean Slate...")
                                sys.exit(0) # จบโปรแกรมอย่างสงบ Systemd จะ Restart ให้
                                
                    except Exception as e:
                        # ถ้าเป็น SystemExit ให้ปล่อยผ่าน (เพื่อให้โปรแกรมดับจริง)
                        if isinstance(e, SystemExit): raise e
                        interval_sec = 60

                    gdx_sensor.start(1000)
                    time.sleep(2)
                    raw = gdx_sensor.read()
                    gdx_sensor.stop()

                    if raw:
                        fail_counter = 0 
                        clean = [round(float(v), 5) if v is not None else 0 for v in raw]
                        while len(clean) < len(selected_profile["headers"]): clean.append(0)

                        date_s = datetime.now().strftime("%Y-%m-%d")
                        time_s = datetime.now().strftime("%H:%M:%S")
                        row = [date_s, time_s, str(location), str(target_device)] + clean
                        
                        print(f"📊 [Data] {clean[0]}...")
                        send_data_row(row, active_sheet_name)
                        
                        print(f"💤 รอ {interval_sec} วินาที...")
                        time.sleep(interval_sec)
                    else:
                        fail_counter += 1
                        print(f"⚠️ [Read Fail] ครั้งที่ {fail_counter}/3")
                        if fail_counter >= 3:
                            print("💀 Sensor หลุด -> Restarting Process...")
                            sys.exit(1) 
                        time.sleep(2)

                except Exception as e:
                    # ถ้าเป็นการสั่งปิดตัวเอง ให้ปิดเลย
                    if isinstance(e, SystemExit): raise e

                    print(f"🚨 [Error] {e}")
                    # ถ้า Bluetooth พังระหว่างทาง -> ปิดตัวเอง
                    if "Service Discovery" in str(e) or "bool" in str(e) or "EOFError" in str(e):
                         print("💀 Bluetooth Crashed -> Restarting Process...")
                         sys.exit(1)

                    break 

        except Exception as e:
            if isinstance(e, SystemExit): raise e
            print(f"❌ [Fatal] {e}")
            time.sleep(10)

if __name__ == "__main__":
    run_worker()

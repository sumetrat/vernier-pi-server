import time
import json
import os
import sys
import subprocess
import requests 
from datetime import datetime
from gdx import gdx
import gspread
from google.oauth2.service_account import Credentials
import gc # เพิ่ม Garbage Collector ช่วยเคลียร์แรม

# --- บังคับ Log แสดงทันที ---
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
        data = {
            'to': LINE_USER_ID,
            'messages': [{'type': 'text', 'text': message}]
        }
        requests.post(url, headers=headers, json=data, timeout=5)
    except Exception as e:
        print(f"❌ LINE Error (อาจไม่มีเน็ต): {e}")

# ==========================================
# 📚 SENSOR LIBRARY
# ==========================================
SENSOR_PROFILES = {
    "GDX-TMP": { "ids": [1], "headers": ["Temperature"] },
    "GDX-LC":  { "ids": [1, 2, 5, 6, 7], "headers": ["Light (lux)", "UV", "Red", "Green", "Blue"] },
    "GDX-ACC": { "ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], "headers": ["X-Axis", "Y-Axis", "Z-Axis", "X-Axis-H", "Y-Axis-H", "Z-Axis-H", "X-Gyro", "Y-Gyro", "Z-Gyro", "Altitude", "Angle"] },
    "DEFAULT": { "ids": [1], "headers": ["Value 1"] }
}

# --- CONFIGURATION ---
PROJECT_DIR = '/home/pi/vernier_project'
SHEET_ID = '18YqvkKdvhgVIR9m0G9j_Ai8TNosrADyip8GU0KKyGMI' 
SERVICE_ACCOUNT_FILE = os.path.join(PROJECT_DIR, 'credentials.json')
CONFIG_PATH = os.path.join(PROJECT_DIR, 'config.json')
BUFFER_PATH = os.path.join(PROJECT_DIR, 'buffer.json')

def get_gspread_client():
    scope = ['https://www.googleapis.com/auth/spreadsheets', "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scope)
    return gspread.authorize(creds)

def get_target_worksheet(client):
    target_name = 'Sheet1'
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            conf = json.load(f)
            target_name = conf.get('target_sheet_name', 'Sheet1')
    except: 
        pass
    try: 
        return client.open_by_key(SHEET_ID).worksheet(target_name)
    except: 
        return client.open_by_key(SHEET_ID).sheet1

def create_new_worksheet_session(initial_header=None):
    print("📅 กำลังเตรียมสร้าง Sheet ใหม่...")
    for i in range(1, 31):
        try:
            client = get_gspread_client()
            sh = client.open_by_key(SHEET_ID)
            
            # ใช้ . แทน :
            sheet_name = datetime.now().strftime("%d %b %H.%M")
            
            try: 
                ws = sh.add_worksheet(title=sheet_name, rows=1000, cols=20)
            except:
                sheet_name = datetime.now().strftime("%d %b %H.%M.%S")
                try: 
                    ws = sh.add_worksheet(title=sheet_name, rows=1000, cols=20)
                except: 
                    ws = sh.sheet1 
            
            print(f"✅ สร้าง Sheet ใหม่สำเร็จ: {sheet_name}")
            
            if initial_header:
                ws.append_row(initial_header)
                print("📝 ลงหัวตารางเรียบร้อย")

            try:
                with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                    conf = json.load(f)
                conf['target_sheet_name'] = sheet_name
                with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
                    json.dump(conf, f, ensure_ascii=False, indent=4)
            except: pass
            
            return sheet_name 
            
        except Exception as e:
            print(f"⏳ เน็ตยังไม่มา... รอแป๊บ ({i}/30) Error: {e}")
            time.sleep(5) 

    print("⚠️ หมดความอดทน: สร้าง Sheet ไม่ได้ (ใช้ Sheet เดิมแก้ขัด)")
    return None

def save_to_buffer(data_row):
    buffer_data = []
    if os.path.exists(BUFFER_PATH):
        try: 
            with open(BUFFER_PATH, 'r', encoding='utf-8') as f: buffer_data = json.load(f)
        except: pass
    if len(buffer_data) == 0: print("⚠️ เน็ตหลุด! เริ่มเก็บเข้า Buffer")
    buffer_data.append(data_row)
    with open(BUFFER_PATH, 'w', encoding='utf-8') as f: json.dump(buffer_data, f, ensure_ascii=False)

def flush_buffer():
    if not os.path.exists(BUFFER_PATH): return
    try:
        with open(BUFFER_PATH, 'r', encoding='utf-8') as f: buffer_data = json.load(f)
        if not buffer_data: return
        client = get_gspread_client()
        ws = get_target_worksheet(client)
        ws.append_rows(buffer_data)
        os.remove(BUFFER_PATH)
        print("✅ เคลียร์ Buffer แล้ว")
        send_line_notify(f"✅ อินเทอร์เน็ตกลับมาแล้ว! \nส่งข้อมูลย้อนหลัง {len(buffer_data)} รายการเรียบร้อย")
    except: pass

def send_data_row(row):
    try:
        client = get_gspread_client()
        ws = get_target_worksheet(client)
        flush_buffer()
        ws.append_row(row)
        print(f"☁️ ส่งสำเร็จ: {row[4]}...")
        return True
    except Exception as e:
        print(f"❌ ส่งไม่ผ่าน ({e}) -> Buffer")
        save_to_buffer(row)
        return False

def reset_bluetooth_system():
    print("♻️ Resetting Bluetooth System (Nuke Mode)...")
    try:
        # 1. Restart Service
        os.system("sudo systemctl restart bluetooth")
        time.sleep(2)
        
        # 2. ปิด-เปิด Adapter แบบ Hard Reset
        os.system("sudo hciconfig hci0 down")
        time.sleep(2)
        os.system("sudo hciconfig hci0 up")
        
        # 3. [สำคัญ] รอให้ Hardware ตื่นตัว (เพิ่มเวลาจากเดิม)
        print("⏳ Waiting for Bluetooth to initialize (15s)...")
        time.sleep(15) 
        
        print("✅ Bluetooth Reset Complete")
    except:
        print("❌ Reset Failed")

# --- MAIN WORKER ---
def run_worker():
    print("🚀 Smart Worker Pro (V2 Stable)")
    send_line_notify("🟢 ระบบเริ่มทำงานแล้ว!")
    
    config = {}
    try: 
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f: config = json.load(f)
    except: pass
    target_device = config.get('sensor_serial', 'GDX-TMP 0F1034Z9')
    
    selected_profile = SENSOR_PROFILES["DEFAULT"]
    for key, profile in SENSOR_PROFILES.items():
        if key in target_device: 
            selected_profile = profile
            break
    header_row = ["Date", "Time", "Location", "Sensor ID"] + selected_profile["headers"]

    try: create_new_worksheet_session(header_row)
    except: pass

    last_sensor_status = "DISCONNECTED" 
    gdx_sensor = None 

    while True:
        try: 
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f: config = json.load(f)
        except: pass
        target_device = config.get('sensor_serial', 'GDX-TMP 0F1034Z9')
        location = config.get('location', 'Unknown')
        
        print(f"\n🔍 กำลังค้นหา Sensor: {target_device}")
        connection_successful = False
        fail_count = 0 
        
        while not connection_successful:
            try:
                # เคลียร์ Memory ก่อนเริ่มรอบใหม่
                if gdx_sensor: 
                    try: gdx_sensor.close()
                    except: pass
                    del gdx_sensor
                    gc.collect() 
                
                gdx_sensor = gdx.gdx() 
                gdx_sensor.open_ble(target_device)
                
                print(f"⏳ เจอตัวแล้ว! กำลังเชื่อมต่อ... รอ 5 วินาที...")
                time.sleep(5) 
                
                selected_profile = SENSOR_PROFILES["DEFAULT"]
                for key, profile in SENSOR_PROFILES.items():
                    if key in target_device: 
                        selected_profile = profile
                        break
                
                gdx_sensor.select_sensors(selected_profile["ids"])
                connection_successful = True 
                fail_count = 0 
                
            except Exception as e:
                fail_count += 1
                print(f"⚠️ เชื่อมต่อไม่สำเร็จ (ครั้งที่ {fail_count}): {e}")
                
                if fail_count >= 5:
                    print("🔥 Bluetooth ค้างหนัก... ทำการ Reset!")
                    reset_bluetooth_system()
                    
                    # [ไม้ตาย] ถ้า Reset แล้วยังพังอีก ให้ Kill Process เลย (ให้ Service บูตใหม่)
                    # เพราะแสดงว่า Python Library มันคุยกับ Bluetooth Driver ไม่รู้เรื่องแล้ว
                    print("💀 บังคับ Restart โปรแกรมเพื่อให้ Driver จับคู่ใหม่...")
                    send_line_notify("⚠️ ระบบกำลัง Reboot ตัวเองเพื่อแก้ปัญหา Bluetooth...")
                    sys.exit(1) 
                else:
                    print(f"⏳ รอ 10 วินาที แล้วลองใหม่...")
                    time.sleep(10)

        print("✅ เชื่อมต่อสมบูรณ์! เริ่มอ่านค่า...")
        
        # --- 4. ลูปอ่านค่า ---
        while True:
            try:
                try:
                    with open(CONFIG_PATH, 'r') as f: 
                        new_conf = json.load(f)
                        interval_sec = float(new_conf.get('interval', 1)) * 60
                except: interval_sec = 60

                gdx_sensor.start(1000)
                time.sleep(2)
                raw_values = gdx_sensor.read()
                gdx_sensor.stop()

                if raw_values:
                    if last_sensor_status == "DISCONNECTED":
                        send_line_notify(f"🔌 พบ Sensor แล้ว!\nDevice: {target_device}\nค่าแรก: {raw_values[0]}")
                        last_sensor_status = "CONNECTED"

                    clean_values = []
                    for v in raw_values:
                        if v is None: clean_values.append(0)
                        else: clean_values.append(round(float(v), 5))
                    while len(clean_values) < len(selected_profile["headers"]):
                        clean_values.append(0)

                    date_now = datetime.now().strftime("%Y-%m-%d")
                    time_now = datetime.now().strftime("%H:%M:%S")
                    data_row = [date_now, time_now, str(location), str(target_device)] + clean_values
                    
                    print(f"📡 อ่านค่าได้: {clean_values}")
                    send_data_row(data_row)
                    
                    print(f"💤 รอ {interval_sec} วินาที...")
                    time.sleep(interval_sec)
                    
                else:
                    print("⚠️ อ่านค่าเป็น None")
                    raise Exception("Read Failed") 

            except Exception as e:
                print(f"🚨 หลุดจากการเชื่อมต่อ: {e}")
                break 

        if last_sensor_status == "CONNECTED":
            send_line_notify(f"⚠️ Sensor ขาดการเชื่อมต่อ!\nกำลังพยายามค้นหาใหม่...")
            last_sensor_status = "DISCONNECTED"
        
        print("🔄 กลับไปเริ่มค้นหาใหม่...")
        time.sleep(5)

if __name__ == "__main__":
    reset_bluetooth_system()
    run_worker()
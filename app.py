import sys
import os
import time
import json
import subprocess
import threading
from flask import Flask, render_template, request

# --- Import ระบบจัดการ WiFi ---
import wifi_manager 

app = Flask(__name__)

BASE_DIR = '/home/pi/vernier_project'
CONFIG_PATH = os.path.join(BASE_DIR, 'config.json')

def get_wifi_list():
    """สแกนหา WiFi"""
    try:
        os.system("sudo nmcli device wifi rescan")
        time.sleep(1)
        result = subprocess.check_output(["sudo", "nmcli", "-t", "-f", "SSID", "dev", "wifi"])
        ssids = result.decode("utf-8").strip().split("\n")
        return sorted(list(set([s for s in ssids if s])))
    except:
        return ["ไม่พบสัญญาณ WiFi"]

def get_sensor_list():
    """ เรียก scanner.py ให้ทำงานแยก เพื่อแก้ปัญหา Event Loop Error """
    print("📡 Calling External Scanner...")
    try:
        # สั่งรีเซ็ต Bluetooth ก่อน
        os.system("sudo hciconfig hci0 down && sudo hciconfig hci0 up")
        time.sleep(1)

        # เรียกไฟล์ scanner.py โดยใช้ Python ใน env
        # วิธีนี้ปลอดภัยที่สุดสำหรับ Flask + Bluetooth
        cmd = ["/home/pi/env/bin/python", "/home/pi/vernier_project/scanner.py"]
        result = subprocess.check_output(cmd, stderr=subprocess.STDOUT)
        
        output = result.decode("utf-8").strip()
        print(f"Scanner Output: {output}")

        if "Error" in output:
            return [f"System Error: {output}"]
        
        devices = output.split('\n')
        devices = [d.strip() for d in devices if d.strip() and "Not Found" not in d]
        
        if len(devices) > 0:
            return devices
        else:
            return ["ไม่พบเซนเซอร์ (กรุณากดสแกนใหม่)"]

    except subprocess.CalledProcessError as e:
        return [f"Scan Error: {e.output.decode()}"]
    except Exception as e:
        return [f"Unknown Error: {e}"]

@app.route('/')
def index():
    config = {"location": "โรงงาน 1", "interval": 1, "sensor_serial": "", "wifi_ssid": ""}
    
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                config.update(loaded_config)
        except: pass
    
    wifis = get_wifi_list()
    sensors = get_sensor_list()
    
    return render_template('index.html', config=config, wifis=wifis, sensors=sensors)

@app.route('/save', methods=['POST'])
def save():
    # รับค่าจากหน้าเว็บ
    wifi_ssid = request.form.get('wifi_ssid')
    wifi_pass = request.form.get('wifi_pass')
    sensor_serial = request.form.get('sensor_serial')
    
    # บันทึก Config
    data = {
        "wifi_ssid": wifi_ssid,
        "wifi_pass": wifi_pass, 
        "sensor_serial": sensor_serial,
        "location": request.form.get('location'),
        "interval": request.form.get('interval')
    }
    
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    
    # สั่งต่อ WiFi เบื้องหลัง
    threading.Thread(target=run_connect_sequence, args=(wifi_ssid, wifi_pass)).start()
    
    return """
    <div style="text-align:center; padding-top:50px; font-family:sans-serif;">
        <h1>✅ บันทึกสำเร็จ!</h1>
        <p>เครื่องกำลังเชื่อมต่อ WiFi: <b>{}</b> และเซนเซอร์: <b>{}</b></p>
        <p>กรุณารอประมาณ 30 วินาที...</p>
        <br>
        <a href="/" style="padding:10px 20px; background:#007bff; color:white; text-decoration:none; border-radius:5px;">กลับหน้าหลัก</a>
    </div>
    """.format(wifi_ssid, sensor_serial)

def run_connect_sequence(ssid, password):
    time.sleep(2)
    wifi_manager.connect_to_wifi(ssid, password)

if __name__ == '__main__':
    # Auto-Start Hotspot Manager
    wifi_thread = threading.Thread(target=wifi_manager.start_hotspot)
    wifi_thread.daemon = True 
    wifi_thread.start()

    app.run(host='0.0.0.0', port=5000, debug=False)

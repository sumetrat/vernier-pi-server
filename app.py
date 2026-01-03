from flask import Flask, render_template_string, request
import json
import os
import subprocess
import time
import re

app = Flask(__name__)

# --- CONFIGURATION ---
PROJECT_DIR = '/home/pi/vernier_project'
CONFIG_PATH = os.path.join(PROJECT_DIR, 'config.json')
SCANNER_SCRIPT = os.path.join(PROJECT_DIR, 'scanner.py')

# --- HTML TEMPLATE ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="th">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VernierThai Pro</title>
    <style>
        body { font-family: 'Sarabun', sans-serif; background-color: #f0f2f5; display: flex; justify-content: center; padding-top: 30px; }
        .container { background-color: white; padding: 30px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); width: 100%; max-width: 450px; }
        h2 { text-align: center; color: #2c3e50; margin-bottom: 20px; }
        .status-box { background-color: #e8f5e9; color: #2e7d32; padding: 10px; border-radius: 5px; text-align: center; margin-bottom: 20px; font-size: 0.9em; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; color: #555; font-weight: bold; }
        input[type="text"], input[type="password"], input[type="number"], select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 8px; box-sizing: border-box; font-size: 16px; }
        button { width: 100%; padding: 12px; background-color: #007bff; color: white; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; transition: 0.3s; margin-top: 10px; }
        button:hover { background-color: #0056b3; }
        .refresh-btn { background-color: #6c757d; margin-top: 10px; }
        .refresh-btn:hover { background-color: #545b62; }
        .note { font-size: 0.8em; color: #e74c3c; margin-top: 5px; }
        /* สไตล์ปุ่มดูรหัสผ่าน */
        .show-pass-wrapper { margin-top: 8px; display: flex; align-items: center; font-size: 0.9em; color: #666; }
        .show-pass-wrapper input { width: auto; margin-right: 8px; transform: scale(1.2); }
    </style>
</head>
<body>
    <div class="container">
        <h2>🔬 VernierThai Pro</h2>
        
        {% if success_msg %}
        <div class="status-box">✅ {{ success_msg }}</div>
        {% endif %}

        <form method="POST" action="/save">
            <div class="form-group">
                <label>1. เลือก WiFi (SSID)</label>
                <select name="wifi_ssid">
                    <option value="{{ config.wifi_ssid }}" selected>{{ config.wifi_ssid }} (เดิม)</option>
                    {% for net in wifi_list %}
                        {% if net != config.wifi_ssid %}
                        <option value="{{ net }}">{{ net }}</option>
                        {% endif %}
                    {% endfor %}
                </select>
            </div>
            
            <div class="form-group">
                <label>2. รหัสผ่าน WiFi</label>
                <input type="password" id="wifi_pass" name="wifi_pass" value="{{ config.wifi_pass }}" placeholder="********">
                <div class="show-pass-wrapper">
                    <input type="checkbox" onclick="togglePassword()"> แสดงรหัสผ่าน
                </div>
            </div>

            <div class="form-group">
                <label>3. เลือก Sensor</label>
                <select name="sensor_serial">
                    <option value="{{ config.sensor_serial }}" selected>{{ config.sensor_serial }} (ค่าปัจจุบัน)</option>
                    {% for device in devices %}
                        {% if device != config.sensor_serial %}
                        <option value="{{ device }}">{{ device }}</option>
                        {% endif %}
                    {% endfor %}
                </select>
                <div class="note">* หากไม่พบ ให้กดปุ่มสแกนด้านล่าง (ระบบจะใช้ Hunter Scan)</div>
            </div>

            <div class="form-group">
                <label>4. ชื่อสถานที่ติดตั้ง</label>
                <input type="text" name="location" value="{{ config.location }}" required>
            </div>

            <div class="form-group">
                <label>5. บันทึกทุกๆ (นาที)</label>
                <input type="number" step="0.1" min="0.1" name="interval" value="{{ config.interval }}" required>
            </div>

            <button type="submit">💾 บันทึกและเริ่มทำงาน</button>
        </form>
        
        <form method="GET" action="/">
            <button type="submit" class="refresh-btn">🔄 สแกนหา Sensor และ WiFi ใหม่</button>
        </form>
    </div>

    <script>
    function togglePassword() {
      var x = document.getElementById("wifi_pass");
      if (x.type === "password") {
        x.type = "text";
      } else {
        x.type = "password";
      }
    }
    </script>
</body>
</html>
"""

# --- HELPER FUNCTIONS ---
def stop_worker_and_reset_ble():
    print("🛑 Stopping worker...")
    subprocess.run(['sudo', 'systemctl', 'stop', 'vernier.service'], check=False)
    print("♻️ Resetting Bluetooth...")
    subprocess.run(['sudo', 'hciconfig', 'hci0', 'down'], check=False)
    subprocess.run(['sudo', 'hciconfig', 'hci0', 'up'], check=False)
    time.sleep(5) 

def restart_worker():
    print("🔄 Restarting worker to apply changes...")
    subprocess.run(['sudo', 'systemctl', 'restart', 'vernier.service'], check=False)

def scan_wifi_networks():
    try:
        result = subprocess.check_output("sudo iwlist wlan0 scan | grep ESSID", shell=True).decode('utf-8')
        ssid_list = re.findall(r'ESSID:"(.*?)"', result)
        return sorted(list(set([x for x in ssid_list if x])))
    except: return []

def scan_bluetooth_via_script():
    devices_list = []
    try:
        stop_worker_and_reset_ble()
        max_retries = 3
        print(f"📡 Calling Hunter Script (Max retries: {max_retries})...")
        for i in range(max_retries):
            print(f"   Attempt {i+1}...")
            result = subprocess.check_output(['sudo', 'python3', SCANNER_SCRIPT]).decode('utf-8')
            found = json.loads(result)
            if found:
                for dev in found:
                    if dev not in devices_list: devices_list.append(dev)
                print(f"   ✅ Hunter found: {devices_list}")
                break 
            else:
                print("   ❌ Hunter found nothing, retrying...")
                time.sleep(2)
    except Exception as e: print(f"Scanner Error: {e}")
    return devices_list

def load_config():
    default_config = { "wifi_ssid": "", "wifi_pass": "", "sensor_serial": "", "location": "โรงงาน 1", "interval": "1" }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r') as f: return json.load(f)
        except: pass
    return default_config

def save_config_file(data):
    current = load_config()
    current.update(data)
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(current, f, ensure_ascii=False, indent=4)

# --- WEB ROUTES ---
@app.route('/', methods=['GET'])
def index():
    bt_devices = scan_bluetooth_via_script()
    wifi_list = scan_wifi_networks()
    conf = load_config()
    return render_template_string(HTML_TEMPLATE, config=conf, devices=bt_devices, wifi_list=wifi_list)

@app.route('/save', methods=['POST'])
def save():
    new_conf = {
        "wifi_ssid": request.form['wifi_ssid'],
        "wifi_pass": request.form['wifi_pass'],
        "sensor_serial": request.form['sensor_serial'],
        "location": request.form['location'],
        "interval": request.form['interval']
    }
    save_config_file(new_conf)
    restart_worker()
    return render_template_string(HTML_TEMPLATE, config=new_conf, devices=[], wifi_list=[], success_msg="บันทึกเรียบร้อย! (ระบบสร้าง Sheet ใหม่ให้อัตโนมัติ)")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

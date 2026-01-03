import subprocess
import time
import os

# ชื่อ WiFi ที่เราต้องการให้ Pi เชื่อมต่อ (ตรวจสอบจากคำสั่ง nmcli con show)
TARGET_WIFI = "wasana2.4G" 
SETUP_HOTSPOT = "VernierThai"

def is_wifi_connected():
    """เช็คว่าตอนนี้เชื่อมต่ออินเทอร์เน็ตผ่าน WiFi ได้จริงหรือไม่"""
    try:
        # ลอง ping ไปที่ DNS ของ Google
        output = subprocess.check_output(["ping", "-c", "1", "8.8.8.8"], timeout=5)
        return True
    except:
        return False

def start_setup_mode():
    print("\n🌐 [โหมดตั้งค่า] ไม่สามารถเชื่อมต่อ WiFi ได้ กำลังเปิด Hotspot...")
    # 1. สั่งเปิด Hotspot
    os.system(f"sudo nmcli con up {SETUP_HOTSPOT}")
    # 2. รันหน้าเว็บ Flask (app.py)
    print("🖥️ หน้าเว็บตั้งค่าพร้อมใช้งานที่ http://10.42.0.1")
    os.system("sudo python3 /home/pi/vernier_project/app.py")

def start_worker_mode():
    print("\n🚀 [โหมดทำงาน] เชื่อมต่อ WiFi สำเร็จ! กำลังเริ่มบันทึกข้อมูล...")
    # รัน worker.py เป็น Background Process
    subprocess.Popen(["python3", "/home/pi/vernier_project/worker.py"])

if __name__ == "__main__":
    print("⏱️ กำลังตรวจสอบการเชื่อมต่อ (รอ 30 วินาที)...")
    
    # ให้เวลาเครื่องในการพยายามต่อ WiFi ปกติสักพัก
    connected = False
    for i in range(3): # ลองเช็ค 3 รอบ รอบละ 10 วินาที
        if is_wifi_connected():
            connected = True
            break
        print(f"   รอก่อนนะ... (ครั้งที่ {i+1})")
        time.sleep(10)

    if connected:
        start_worker_mode()
        # วนลูปค้างไว้เพื่อให้สคริปต์หลักไม่จบ (ป้องกันซอมบี้พรอเซส)
        while True:
            time.sleep(60)
    else:
        start_setup_mode()

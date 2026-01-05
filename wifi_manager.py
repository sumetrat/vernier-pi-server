import os
import time
import subprocess

def get_ip_address():
    """เช็คว่าตอนนี้มี IP Address หรือยัง"""
    try:
        # ใช้ hostname -I เพื่อดู IP
        ip = subprocess.check_output(['hostname', '-I']).decode('utf-8').strip()
        # กรองเอาเฉพาะ IP ที่ไม่ใช่ Localhost และไม่ใช่ Hotspot (10.42.x.x)
        ip_list = ip.split()
        for i in ip_list:
            if not i.startswith("10.42"):
                return i
        return None
    except:
        return None

def start_hotspot():
    print("⏳ รอ 20 วินาที เพื่อให้ระบบ Auto-Connect ทำงาน...")
    time.sleep(20)

    # --- เช็คครั้งที่ 1: ถ้ามีเน็ตแล้ว ก็จบงาน ---
    current_ip = get_ip_address()
    if current_ip:
        print(f"✅ เชื่อมต่อ WiFi สำเร็จแล้ว! IP: {current_ip}")
        # สั่งปิด Hotspot เก่า (เผื่อมันค้าง)
        os.system("sudo nmcli con down VernierThai > /dev/null 2>&1")
        return

    # --- ถ้ามาถึงตรงนี้ แปลว่าไม่มีเน็ต -> เปิด Hotspot ---
    print("🚀 หา WiFi ไม่เจอ -> กำลังเปิดโหมด Hotspot: VernierThai...")
    
    # 1. ลบ Connection ชื่อ VernierThai อันเก่าทิ้ง (ล้างค่า)
    os.system("sudo nmcli con delete VernierThai > /dev/null 2>&1")

    # 2. สร้าง Hotspot ใหม่ (SSID: VernierThai, Pass: Vernier888)
    # หมายเหตุ: ใช้โหมด ap (Access Point) และแชร์เน็ตแบบ ipv4.method shared
    cmd = (
        "sudo nmcli con add type wifi ifname wlan0 mode ap "
        "con-name VernierThai ssid VernierThai autoconnect yes "
        "wifi-sec.key-mgmt wpa-psk "
        "wifi-sec.psk Vernier888 "
        "ipv4.method shared"
    )
    os.system(cmd)

    # 3. สั่งเปิดใช้งาน
    os.system("sudo nmcli con up VernierThai")
    print("✅ Hotspot 'VernierThai' พร้อมใช้งานแล้ว!")

def connect_to_wifi(ssid, password):
    """ฟังก์ชันสำหรับรับค่าจากหน้าเว็บมาต่อ WiFi"""
    print(f"กำลังพยายามเชื่อมต่อกับ WiFi: {ssid}...")
    # ลบ Hotspot ชั่วคราวเพื่อให้ WiFi ทำงานได้สะดวก
    os.system("sudo nmcli con down VernierThai > /dev/null 2>&1")
    
    # สั่งเชื่อมต่อ
    cmd = f"sudo nmcli dev wifi connect '{ssid}' password '{password}'"
    result = os.system(cmd)
    
    if result == 0:
        return True
    else:
        # ถ้าต่อไม่ติด ให้เปิด Hotspot กลับมาเหมือนเดิม
        os.system("sudo nmcli con up VernierThai")
        return False

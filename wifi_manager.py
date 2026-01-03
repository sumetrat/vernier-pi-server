import os
import time

def start_hotspot():
    # --- [Step 1] กระตุ้นการค้นหา WiFi บ้าน ---
    print("📡 กำลังสแกนหา WiFi บ้าน...")
    try:
        # สั่งให้การ์ด WiFi ตื่นตัวและสแกนรอบๆ
        os.system("sudo nmcli device wifi rescan")
        # ถ้ามีโปรไฟล์ WiFi บ้านอยู่แล้ว สั่งให้มันพยายามเชื่อมต่อทันที
        os.system("sudo nmcli connection up Khamchompoo24G > /dev/null 2>&1")
    except:
        pass

    # --- [Step 2] รอวัดใจ 60 วินาที ---
    print("⏳ รอ 60 วินาที เพื่อให้โอกาสเกาะ WiFi บ้าน...")
    time.sleep(60) 

    # --- [Step 3] เช็คผลลัพธ์ ---
    try:
        check_ip = os.popen("hostname -I").read().strip()
        # ถ้าได้ IP (ที่ไม่ใช่ 10.42.x.x ของ hotspot)
        if check_ip and not check_ip.startswith("10.42"):
            print(f"✅ เชื่อมต่อ WiFi บ้านสำเร็จแล้ว! IP: {check_ip}")
            print("❌ ยกเลิกการสร้าง Hotspot (เพราะมีเน็ตแล้ว)")
            
            # [เสริม] เพื่อความชัวร์ สั่งปิด connection Hotspot เก่าถ้ามันค้างอยู่
            os.system("sudo nmcli con down VernierThai > /dev/null 2>&1")
            return 
    except:
        pass

    # ----------------------------------------
    # ถ้ามาถึงตรงนี้ แปลว่าหา WiFi บ้านไม่เจอ -> สร้าง Hotspot
    print("🚀 หา WiFi บ้านไม่เจอ -> กำลังเปิดโหมด Hotspot: VernierThai...")
    
    # ลบอันเก่าทิ้งก่อนเสมอ
    os.system("sudo nmcli con delete VernierThai > /dev/null 2>&1")
    
    # [จุดสำคัญ] แก้ autoconnect เป็น no เพื่อไม่ให้มันจำค่าตอนบูตเครื่องหน้า
    cmd = (
        "sudo nmcli con add type wifi ifname wlan0 mode ap "
        "con-name VernierThai ssid VernierThai autoconnect no "
        "802-11-wireless.band bg ipv4.method shared "
        "802-11-wireless-security.key-mgmt wpa-psk "
        "802-11-wireless-security.psk Vernier888"
    )
    os.system(cmd)
    os.system("sudo nmcli con up VernierThai")
    print("✅ Hotspot เปิดใช้งานแล้ว! (Vernier888)")

def connect_to_wifi(ssid, password):
    print(f"เชื่อมต่อกับ WiFi: {ssid}...")
    cmd = f"sudo nmcli dev wifi connect '{ssid}' password '{password}'"
    return os.system(cmd)

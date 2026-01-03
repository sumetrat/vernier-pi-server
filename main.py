from gpiozero import Button
from wifi_manager import start_hotspot
from signal import pause
import os

# ปุ่มอยู่ที่ GPIO 17
button = Button(17, hold_time=5)

def long_press():
    print("\n⚠️ ตรวจพบการกดค้าง! ระบบกำลังสลับไปโหมดตั้งค่า...")
    start_hotspot()
    # เมื่อเปิด Hotspot เสร็จ ให้รันหน้าเว็บ Flask รอไว้เลย
    os.system("python3 app.py &") 

button.when_held = long_press

print("--- ระบบ VernierThai พร้อมทำงาน ---")
print("สถานะ: โหมดปกติ (ส่งข้อมูลขึ้น Google Sheet)")
print("คำแนะนำ: หากต้องการเปลี่ยน WiFi หรือตั้งค่าใหม่ ให้กดปุ่มค้างไว้ 5 วินาที")

pause()

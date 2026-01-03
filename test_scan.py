from gdx import gdx
import time

print("--- เริ่มทดสอบการค้นหา (Scanner Test) ---")

# 1. สร้าง Object
my_gdx = gdx.gdx()

# 2. สั่งเปิด BLE โดยไม่ระบุชื่อ (เพื่อให้มัน Scan หาเอง)
print("📡 กำลังสแกน... (รอ 5-10 วินาที)")
try:
    # การเรียก open_ble() เปล่าๆ คือการสั่ง Scan
    my_gdx.open_ble() 

    # 3. ตรวจสอบผลลัพธ์
    found_devices = my_gdx.devices

    print("\n" + "="*30)
    if found_devices:
        print(f"✅ เจอแล้ว! จำนวน {len(found_devices)} ตัว:")
        for dev in found_devices:
            print(f"   👉 {dev}")
    else:
        print("❌ ไม่พบอุปกรณ์ GDX ใดๆ เลย")
    print("="*30 + "\n")

except Exception as e:
    print(f"⚠️ เกิดข้อผิดพลาด: {e}")

finally:
    my_gdx.close()
    print("--- จบการทดสอบ ---")

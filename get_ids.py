from gdx import gdx
import time

print("🔍 กำลังสแกนหา Sensor และ ID ช่องสัญญาณ...")
print("----------------------------------------")

my_gdx = gdx.gdx()
try:
    my_gdx.open_ble() # เปิดตัวแรกที่เจอ
    time.sleep(3) # รอให้มันตื่นเต็มที่

    if my_gdx.devices:
        device = my_gdx.devices[0]
        print(f"✅ พบอุปกรณ์: {device.name}")

        # ดึงข้อมูล Sensor
        sensors = device.sensors

        print("\n📋 รายชื่อ Channel (Copy เลขหน้าไปใช้ได้เลย):")
        print("============================================")

        if isinstance(sensors, dict):
            # กรณีเป็น Dictionary
            for id_num, info in sensors.items():
                print(f"   🔹 ID: {id_num}  ->  {info}")
            print("\n💡 โค้ดสำหรับใส่ใน worker.py:")
            print(f'   "{device.name[:6]}": {list(sensors.keys())}')

        else:
            # กรณีเป็น List
            ids = []
            for s in sensors:
                print(f"   🔹 ID: {s.id}  ->  {s.name} ({s.unit})")
                ids.append(s.id)
            print("\n💡 โค้ดสำหรับใส่ใน worker.py:")
            print(f'   "{device.name[:6]}": {ids}')

    else:
        print("❌ ไม่พบอุปกรณ์ (ลองกดเปิด Sensor หรือยังครับ?)")

except Exception as e:
    print(f"Error: {e}")

finally:
    my_gdx.close()
    print("----------------------------------------")

from gdx import gdx
import time

print("🔍 กำลังเริ่มปฏิบัติการนักสืบ...")
print("--------------------------------")

my_gdx = gdx.gdx()

# 1. เปิดการเชื่อมต่อแบบ Auto (จะเจอตัวที่เปิดอยู่)
my_gdx.open_ble() 

if not my_gdx.devices:
    print("❌ ไม่เจอ Sensor ครับ! (ช่วยเปิด Sensor ให้ไฟกะพริบสีแดงหน่อยครับ)")
else:
    device = my_gdx.devices[0]
    print(f"✅ เจอแล้ว: {device.name}")
    print(f"📦 ประเภทข้อมูลของ Sensors: {type(device.sensors)}")

    # 2. งัดแงะดู ID ทั้งหมดที่มี
    print("\n📋 รายชื่อ Channel ที่ค้นพบ:")
    try:
        # กรณีเป็น Dictionary (แบบใหม่)
        if isinstance(device.sensors, dict):
            for key, sensor in device.sensors.items():
                print(f"   🔹 ID {key}: {sensor}")
        # กรณีเป็น List (แบบเก่า)
        else:
            for sensor in device.sensors:
                print(f"   🔹 ID {sensor.id if hasattr(sensor, 'id') else '?'}: {sensor}")
    except Exception as e:
        print(f"⚠️ อ่านข้อมูลพลาด: {e}")

print("--------------------------------")
print("ภารกิจเสร็จสิ้น (กดส่งผลลัพธ์นี้ให้นายท่านได้เลยครับ)")
my_gdx.close()

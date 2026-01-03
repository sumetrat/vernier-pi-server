from gdx import gdx
import time

print("🔨 กำลังเริ่มปฏิบัติการ 'ทุบให้คายความลับ' (Force Scan)...")
print("-------------------------------------------------------")

my_gdx = gdx.gdx()
try:
    # 1. เชื่อมต่อ
    my_gdx.open_ble()
    time.sleep(3)

    if my_gdx.devices:
        device = my_gdx.devices[0]
        print(f"✅ จับตัวได้แล้ว: {device.name}")
        print("😈 กำลังแกล้งสั่งเปิด Channel 99 เพื่อดูว่ามันจะด่าว่าอะไร...")
        print("-------------------------------------------------------")
        print("👇 ดูบรรทัดข้างล่างนี้ให้ดีๆ (มองหาคำว่า 'Valid sensor values'):")
        print("-------------------------------------------------------")

        # 2. จงใจสั่งผิด! (Channel 99 ไม่มีจริง)
        try:
            my_gdx.select_sensors([99])
        except Exception as e:
            # ปกติ Library จะ print รายชื่อออกมาเองทางหน้าจอ
            print(f"\n(จับ Error ได้แล้ว: {e})")

    else:
        print("❌ ไม่พบอุปกรณ์")

except Exception as e:
    print(f"System Error: {e}")

finally:
    my_gdx.close()
    print("-------------------------------------------------------")
    print("ภารกิจเสร็จสิ้น! เอาเลขที่เห็นไปใส่ใน worker.py ได้เลยครับ")

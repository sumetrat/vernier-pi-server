from godirect import GoDirect
import json
import sys

# สคริปต์นี้ทำหน้าที่เหมือน test_scan.py แต่ส่งค่ากลับเป็น JSON
def scan_now():
    found_list = []
    try:
        # เริ่มระบบ GoDirect (เหมือนตอนเทสต์จอดำ)
        godirect = GoDirect(use_ble=True, use_usb=False)

        # สแกนหาอุปกรณ์ (Library จะใช้เวลาอัตโนมัติประมาณ 2-3 วิ)
        devices = godirect.list_devices()

        for dev in devices:
            if dev.name:
                found_list.append(dev.name)

        godirect.quit()
    except:
        pass # ถ้า Error ให้ส่ง List ว่างกลับไป

    # พิมพ์ผลลัพธ์เป็น JSON เพื่อให้ app.py อ่าน
    print(json.dumps(found_list))

if __name__ == "__main__":
    scan_now()

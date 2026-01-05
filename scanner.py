import sys
# เพิ่ม path ของ Library ใน env
sys.path.append('/home/pi/env/lib/python3.11/site-packages')

try:
    from godirect import GoDirect
    import logging
    
    # ปิด Log รกๆ
    logging.getLogger('godirect').setLevel(logging.CRITICAL)

    # เริ่มสแกน
    godirect = GoDirect(use_ble=True, use_usb=False)
    found_devices = godirect.list_devices()
    
    if found_devices:
        for device in found_devices:
            print(device.name)
    else:
        print("Not Found")
        
    godirect.quit()

except Exception as e:
    print(f"Error: {e}")

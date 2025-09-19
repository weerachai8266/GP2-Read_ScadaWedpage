# scada_client.py
import requests
import time
from datetime import datetime
from pathlib import Path

class ScadaClient:
    def __init__(self, server, port):
        self.base_url = f"http://{server}:{port}"
        self.session = requests.Session()
        self.session.verify = False

    def download_image(self, uuid, image_name, image_dir):
        """ดาวน์โหลดภาพจาก SCADA server"""
        if not uuid:
            print("[ERROR] ไม่สามารถดาวน์โหลดภาพได้: ไม่ได้กำหนด UUID")
            return None
        
        url = f"{self.base_url}/{uuid}/{image_name}?tag={int(time.time())}"
        
        try:
            # print(f"[INFO] กำลังดาวน์โหลดภาพจาก {url}")
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                # สร้าง Path object สำหรับโฟลเดอร์ image
                image_path = Path(image_dir)
                
                # สร้างชื่อไฟล์พร้อม timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                image_filename = image_path / f"{Path(image_name).stem}_{timestamp}.png"
                
                # เขียนไฟล์
                with open(image_filename, 'wb') as f:
                    f.write(response.content)
                
                # print(f"[OK] บันทึกภาพไปที่: {image_filename}")
                return str(image_filename) # คืนค่าเป็น string path
            else:
                print(f"[ERROR] ไม่สามารถดาวน์โหลดภาพได้: HTTP {response.status_code}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] เกิดข้อผิดพลาดในการเชื่อมต่อ: {e}")
            return None
        except Exception as e:
            print(f"[ERROR] เกิดข้อผิดพลาดที่ไม่คาดคิดในการดาวน์โหลดภาพ: {e}")
            return None
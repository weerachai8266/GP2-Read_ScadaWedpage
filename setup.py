# setup.py
import sys
from cx_Freeze import setup, Executable
import os

# --- การตั้งค่าพื้นฐาน ---
product_name = "SCADA_Data_Extractor"
version = "1.0.0"
description = "โปรแกรมดึงข้อมูลจาก SCADA และบันทึกลงฐานข้อมูล"

# --- ค้นหา Path ของ EasyOCR Model ---
# cx_Freeze ไม่รู้จักไฟล์ model ของ easyocr โดยอัตโนมัติ เราต้องหาและบอกมัน
# โดยปกติจะอยู่ใน user's home directory
easyocr_model_path = os.path.join(os.path.expanduser('~'), '.EasyOCR', 'model')

# ตรวจสอบว่า path นั้นมีอยู่จริงหรือไม่
if not os.path.isdir(easyocr_model_path):
    raise Exception("ไม่พบโฟลเดอร์โมเดลของ EasyOCR! กรุณารันโปรแกรมในโหมด EasyOCR อย่างน้อยหนึ่งครั้งเพื่อดาวน์โหลดโมเดลก่อน")

# --- ตัวเลือกสำหรับการ Build ---
# include_files: บอกให้ cx_Freeze นำไฟล์หรือโฟลเดอร์อื่นๆ ไปด้วย
# ในที่นี้คือโฟลเดอร์ model ทั้งหมดของ easyocr
build_exe_options = {
    "packages": ["os", "sys", "re", "json", "time", "datetime", "easyocr", "torch", "mysql.connector", "requests", "dotenv", "PIL", "numpy", "pyautogui"],
    "includes": ["cv2"], 
    "include_files": [
        (easyocr_model_path, os.path.join('lib', 'easyocr_model')) # (Source, Destination)
    ],
    "excludes": ["tkinter"] # ไม่ได้ใช้ เลยตัดออกเพื่อลดขนาด
}

# --- กำหนดค่าสำหรับ Executable ---
# base: ถ้าเป็น "Win32GUI" จะไม่แสดงหน้าต่าง Console สีดำ (เหมาะกับโปรแกรม GUI)
#       ถ้าเป็น None (ค่าเริ่มต้น) จะแสดงหน้าต่าง Console (เหมาะกับโปรแกรมเรา)
base = None
if sys.platform == "win32":
    base = "Win32GUI" if "gui" in description.lower() else None

# --- ส่วนหลักของการ Setup ---
setup(
    name=product_name,
    version=version,
    description=description,
    options={"build_exe": build_exe_options},
    executables=[Executable("main.py", base=base, target_name=f"{product_name}.exe")]
)
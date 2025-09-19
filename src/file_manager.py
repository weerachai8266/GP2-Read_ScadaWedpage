# src/file_manager.py
import os
import json
from pathlib import Path
from datetime import datetime

def initialize_directories(dir_list):
    """ตรวจสอบและสร้างโฟลเดอร์ตามลิสต์ที่ได้รับหากยังไม่มี"""
    for dir_path in dir_list:
        path = Path(dir_path)
        if not path.exists():
            # print(f"สร้างโฟลเดอร์: {path}")
            path.mkdir(parents=True, exist_ok=True)

def cleanup_old_images(directory, keep_count=5):
    """ลบไฟล์ที่เก่าที่สุดในโฟลเดอร์ที่ระบุ จนเหลือเท่ากับจำนวนที่ต้องการ"""
    try:
        # ค้นหาไฟล์ทั้งหมดใน directory (รองรับ .png, .json, etc.)
        p = Path(directory)
        files = sorted(
            [x for x in p.iterdir() if x.is_file()],
            key=os.path.getctime
        )
        
        files_to_delete_count = len(files) - keep_count
        if files_to_delete_count > 0:
            # print(f"[INFO] พบ {len(files)} ไฟล์ใน '{directory}', จะลบ {files_to_delete_count} ไฟล์ที่เก่าที่สุด...")
            for i in range(files_to_delete_count):
                file_to_delete = files[i]
                try:
                    file_to_delete.unlink()
                    # print(f"[OK] ลบไฟล์เก่า: {file_to_delete.name}")
                except Exception as e:
                    print(f"[ERROR] ไม่สามารถลบไฟล์ {file_to_delete.name} ได้: {e}")
        else:
            # print(f"[INFO] มี {len(files)} ไฟล์ใน '{directory}' (ไม่เกิน {keep_count} ไฟล์), ไม่ต้องลบ")
            pass
            
    except Exception as e:
        print(f"[ERROR] เกิดข้อผิดพลาดระหว่างการลบไฟล์เก่าใน '{directory}': {e}")

def save_log_to_json(data, log_dir):
    """บันทึกข้อมูลลงไฟล์ JSON ในโฟลเดอร์ที่ระบุ"""
    try:
        log_path = Path(log_dir)
        # สร้างชื่อไฟล์จาก timestamp ปัจจุบันเพื่อป้องกันชื่อซ้ำ
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filepath = log_path / f"log_{timestamp}.json"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        # print(f"[INFO] บันทึกข้อมูล log ไปที่: {filepath}")
    except Exception as e:
        print(f"[ERROR] ไม่สามารถบันทึกไฟล์ JSON ได้: {e}")

import os
import json
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

from src.scada_client import ScadaClient
from src.database_client import save_to_database
from src.file_manager import initialize_directories, cleanup_old_images, save_log_to_json
from src.gemini_client import extract_text_from_image, parse_gemini_data
from src.easyocr_client import extract_text_with_easyocr, parse_easyocr_data
from src.image_processor import crop_image
from src.mouse_controller import click_custom_position

# โหลดค่าจากไฟล์ .env
load_dotenv()

# โหลดการตั้งค่าจาก config.json
def load_config():
    """โหลดการตั้งค่าจากไฟล์ config.json"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: ไม่พบไฟล์ config.json")
        return None
    except json.JSONDecodeError:
        print("Error: รูปแบบไฟล์ config.json ไม่ถูกต้อง")
        return None

def run_process():
    config = load_config()
    if not config:
        return

    # กำหนดค่าจาก config
    db_config = config.get("DB_CONFIG")
    uuid = config.get("DEFAULT_UUID")
    server = config.get("DEFAULT_SERVER")
    port = config.get("DEFAULT_PORT")
    image_name = config.get("DEFAULT_IMAGE")
    image_dir = "images"
    log_dir = "logs"
    crop_config = config.get("CROP_CONFIG", {})

    # --- อ่านโหมดการทำงาน ---
    processing_mode = config.get("PROCESSING_MODE", "gemini").lower() # ค่าเริ่มต้นคือ gemini

    # ตรวจสอบและสร้างโฟลเดอร์ที่จำเป็น
    initialize_directories([image_dir, log_dir])

    # สร้าง instance ของ ScadaClient
    scada = ScadaClient(server, port)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] เริ่มกระบวนการ...")

    # ดาวน์โหลดรูปภาพ
    image_path = scada.download_image(uuid, image_name, image_dir)

    if image_path:
        image_to_process = image_path
        # ตัดภาพถ้ากำหนดค่า crop มา
        if processing_mode in crop_config.get("enabled_for", []):
            # print(f"[INFO] โหมด '{processing_mode}' อยู่ในรายการที่ต้อง Crop, กำลังตัดภาพ...")
            cropped_path = crop_image(image_path, crop_config, image_dir)
            if cropped_path:
                image_to_process = cropped_path # ถ้า Crop สำเร็จ ให้ใช้ภาพที่ตัดแล้ว
            else:
                print("[WARN] การ Crop ล้มเหลว, จะใช้ภาพต้นฉบับแทน")
        
        # print(f"ดาวน์โหลดรูปภาพสำเร็จ: {image_path}")
        extracted_text = None
        parsed_data = {}
        actual_mode_used = processing_mode  # เก็บโหมดที่ใช้จริง

        # --- ระบบ Smart Fallback: ลอง EasyOCR ก่อน หากล้มเหลวจึงใช้ Gemini ---
        if processing_mode == "easyocr":
            print("[INFO] ใช้โหมดประมวลผล: EasyOCR")
            extracted_text = extract_text_with_easyocr(image_to_process)
            if extracted_text:
                parsed_data = parse_easyocr_data(extracted_text, image_to_process)
                
                # ตรวจสอบว่า EasyOCR ล้มเหลวหรือไม่
                if parsed_data is None:
                    print("[WARN] EasyOCR ล้มเหลว, เปลี่ยนไปใช้ Gemini...")
                    gemini_api_key = os.getenv("GEMINI_API_KEY")
                    if gemini_api_key:
                        # ใช้ภาพต้นฉบับสำหรับ Gemini (ไม่ใช่ภาพที่ crop แล้วสำหรับ EasyOCR)
                        gemini_image = image_path
                        if "gemini" in crop_config.get("enabled_for", []):
                            # หาก Gemini ก็ต้อง crop ให้ crop ใหม่
                            gemini_cropped = crop_image(image_path, crop_config, image_dir)
                            if gemini_cropped:
                                gemini_image = gemini_cropped
                        
                        extracted_text = extract_text_from_image(gemini_image, gemini_api_key)
                        if extracted_text:
                            parsed_data = parse_gemini_data(extracted_text)
                            actual_mode_used = "gemini"  # อัปเดตโหมดที่ใช้จริง
                            print("[INFO] เปลี่ยนไปใช้ Gemini สำเร็จ")
                        else:
                            print("[ERROR] Gemini ก็ล้มเหลวเช่นกัน")
                            parsed_data = {}
                    else:
                        print("[ERROR] ไม่พบ GEMINI_API_KEY ในไฟล์ .env")
                        parsed_data = {}
                else:
                    # ตรวจสอบอีกครั้งว่าข้อมูลครบถ้วนหรือไม่ (เผื่อกรณี edge case)
                    gen_value = parsed_data.get("GEN")
                    export_value = parsed_data.get("EXPORT_TO_PEA")
                    
                    if gen_value is None or export_value is None:
                        print("[WARN] EasyOCR ได้ข้อมูลไม่ครบถ้วน, เปลี่ยนไปใช้ Gemini...")
                        gemini_api_key = os.getenv("GEMINI_API_KEY")
                        if gemini_api_key:
                            # ใช้ภาพต้นฉบับสำหรับ Gemini (ไม่ใช่ภาพที่ crop แล้วสำหรับ EasyOCR)
                            gemini_image = image_path
                            if "gemini" in crop_config.get("enabled_for", []):
                                # หาก Gemini ก็ต้อง crop ให้ crop ใหม่
                                gemini_cropped = crop_image(image_path, crop_config, image_dir)
                                if gemini_cropped:
                                    gemini_image = gemini_cropped
                            
                            extracted_text = extract_text_from_image(gemini_image, gemini_api_key)
                            if extracted_text:
                                parsed_data = parse_gemini_data(extracted_text)
                                actual_mode_used = "gemini"  # อัปเดตโหมดที่ใช้จริง
                                print("[INFO] เปลี่ยนไปใช้ Gemini สำเร็จ")
                            else:
                                print("[ERROR] Gemini ก็ล้มเหลวเช่นกัน")
                        else:
                            print("[ERROR] ไม่พบ GEMINI_API_KEY ในไฟล์ .env")

        elif processing_mode == "gemini":
            print("[INFO] ใช้โหมดประมวลผล: Gemini")
            gemini_api_key = os.getenv("GEMINI_API_KEY")
            if gemini_api_key:
                extracted_text = extract_text_from_image(image_to_process, gemini_api_key)
                if extracted_text:
                    parsed_data = parse_gemini_data(extracted_text)

        else:
            print(f"Error: ไม่รู้จัก PROCESSING_MODE '{processing_mode}' ใน config.json")

        
        # --- แสดงผลลัพธ์สุดท้าย (ยังไม่บันทึก DB) ---
        # print("\n--- ผลลัพธ์สุดท้ายจากการแยกข้อมูล ---")
        # print(json.dumps(parsed_data, indent=4, ensure_ascii=False))
        # print("-------------------------------------\n")


        if extracted_text:
            gen_value = parsed_data.get("GEN")
            export_value = parsed_data.get("EXPORT_TO_PEA")

            print(f"ข้อมูลที่ดึงได้: GEN = {gen_value}, EXPORT_TO_PEA = {export_value}")

            # บันทึกข้อมูลลงฐานข้อมูล
            if gen_value is not None and export_value is not None:
                save_to_database(gen_value, export_value, db_config)
                
                # คลิกเมาส์อัตโนมัติเพื่อรักษา session เว็บแอป
                click_custom_position()
                time.sleep(1)  # หน่วงเวลาเล็กน้อยหลังคลิก
                click_custom_position()
            else:
                print("ไม่สามารถบันทึกข้อมูลลงฐานข้อมูลได้ เนื่องจากข้อมูลไม่ครบถ้วน")
                print("[INFO] จะเริ่มกระบวนการใหม่ในอีก 30 วินาที...")
                time.sleep(30)
                print("[INFO] เริ่มกระบวนการใหม่...")
                return "retry"  # ส่งสัญญาณให้เริ่มใหม่

            # บันทึกผลลัพธ์ลงไฟล์ log
            log_data = {
                "timestamp": datetime.now().isoformat(),
                "image_path": image_path,
                "mode": actual_mode_used,  # ใช้โหมดที่ใช้จริง
                "original_mode": processing_mode,  # โหมดที่ตั้งค่าไว้เดิม
                "extracted_text": extracted_text,
                "parsed_data": parsed_data
            }
            save_log_to_json(log_data, log_dir)

        else:
            print("ไม่สามารถดึงข้อความจากรูปภาพได้")

        # ลบรูปภาพเก่าและไฟล์ log เก่า (ตามค่าที่กำหนดใน config)
        image_keep_count = config.get("CLEANUP_KEEP_IMAGES", 10)  # ค่าเริ่มต้น 10 รูป
        log_keep_count = config.get("CLEANUP_KEEP_LOGS", 5)       # ค่าเริ่มต้น 5 ไฟล์
        
        cleanup_old_images(image_dir, keep_count=image_keep_count)
        cleanup_old_images(log_dir, keep_count=log_keep_count)

    else:
        print("ไม่สามารถดาวน์โหลดรูปภาพได้")

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] กระบวนการเสร็จสิ้น")
    print("="*80)
    return "success"  # ส่งสัญญาณว่าสำเร็จ

def main():
    config = load_config()
    if not config:
        return
    
    # อ่านตารางเวลาจาก config, ถ้าไม่มีให้ใช้ค่าเริ่มต้นทุก 15 นาที
    schedule_minutes = sorted(config.get("SCHEDULE_MINUTES", [0, 15, 30, 45]))
    if not schedule_minutes:
        print("Error: 'SCHEDULE_MINUTES' ใน config.json ว่างเปล่า, ไม่สามารถทำงานได้")
        return
        
    print(f"โปรแกรมจะทำงานทุกๆ นาทีที่: {schedule_minutes}")

    while True:
        now = datetime.now()
        current_minute = now.minute
        
        # ค้นหานาทีเป้าหมายถัดไปจากในลิสต์
        target_minute = None
        for minute in schedule_minutes:
            if current_minute < minute:
                target_minute = minute
                break
        
        # ถ้าไม่เจอ (หมายความว่าเลยนาทีสุดท้ายในลิสต์ไปแล้ว) ให้ใช้ค่าแรกของชั่วโมงถัดไป
        if target_minute is None:
            target_minute = schedule_minutes[0]
            target_time = (now + timedelta(hours=1)).replace(minute=target_minute, second=0, microsecond=0)
        else:
            target_time = now.replace(minute=target_minute, second=0, microsecond=0)
            
        wait_seconds = (target_time - now).total_seconds()
        
        # ป้องกันการ sleep เป็นค่าติดลบกรณีที่ทำงานเสร็จพอดีเวลา
        if wait_seconds < 0:
            wait_seconds = 0

        print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] รอ {int(wait_seconds)} วินาที จนถึงเวลา {target_time.strftime('%H:%M:%S')}")
        time.sleep(wait_seconds)
        
        # เริ่มทำงาน พร้อม retry หากข้อมูลไม่ครบ
        max_retries = 5
        retry_count = 0
        
        while retry_count < max_retries:
            result = run_process()
            if result == "retry":
                retry_count += 1
                print(f"[INFO] ลองครั้งที่ {retry_count}/{max_retries}")
                continue
            else:
                break
        
        if retry_count >= max_retries:
            print(f"[WARN] ลองครบ {max_retries} ครั้งแล้ว รอไปรอบถัดไป")

if __name__ == "__main__":
    main()
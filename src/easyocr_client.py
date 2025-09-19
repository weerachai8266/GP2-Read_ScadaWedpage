# src/easyocr_client.py
import easyocr
import torch
import re
import time
import json

# สร้าง Reader object นอกฟังก์ชันเพื่อโหลดโมเดลแค่ครั้งเดียว
# ใช้ GPU ถ้ามี, มิฉะนั้นจะใช้ CPU อัตโนมัติ
# print("[INFO] กำลังโหลดโมเดล EasyOCR... (อาจใช้เวลาสักครู่ในครั้งแรก)")
reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
# print("[OK] โหลดโมเดล EasyOCR สำเร็จ")

def extract_text_with_easyocr(image_path):

    try:
        # อ่านข้อความจากภาพ ผลลัพธ์ที่ได้จะเป็น list ของ (bounding_box, text, confidence)
        result = reader.readtext(image_path)
        
        # นำเฉพาะส่วนที่เป็นข้อความ (text) มาต่อกัน
        text = ' '.join([item[1] for item in result])

        print("=== EasyOCR Raw Output ===")
        print(text)
        # print("-"*50)

        if text:
            # print("[OK] EasyOCR ดึงข้อความจากรูปภาพสำเร็จ")
            return text
        else:
            print("[WARN] EasyOCR ไม่พบข้อความในรูปภาพ")
            return ""

    except FileNotFoundError:
        print(f"[ERROR] ไม่พบไฟล์รูปภาพที่: {image_path}")
        return None
    except Exception as e:
        print(f"[ERROR] EasyOCR ล้มเหลว: {e}")
        return None

def _is_number_like(s):
    """ตรวจสอบว่าสตริงเป็นตัวเลขหรือสามารถเป็นตัวเลขได้หลังทำความสะอาด"""
    cleaned = s.replace(',', '.').replace('B', '8').replace('S', '5').replace('I', '1').replace('O', '0').replace('T', '7').replace('l', '1').replace('Z', '2')
    try:
        float(cleaned)
        return True
    except ValueError:
        return False

def _internal_parse_logic(text_list):
    """
    ฟังก์ชันภายในสำหรับวิเคราะห์ข้อความ 1 ครั้ง
    คืนค่าเป็น (parsed_data, is_valid)
    """
    if not text_list:
        return {}, True # ไม่มีข้อมูล ถือว่าถูกต้อง

    # ถ้า text_list เป็น string ให้แปลงเป็น list
    if isinstance(text_list, str):
        text_list = text_list.split()

    # --- ขั้นตอนการทำความสะอาด (Cleaning) ---
    cleaned_list = [
        item.replace(',', '.').replace('B', '8').replace('S', '5').replace('I', '1').replace('O', '0').replace('T', '7').replace('l', '1').replace('Z', '2')
        for item in text_list
    ]
    
    # รวมตัวเลขที่ถูกแยกส่วน
    i = 0
    merged_list = []
    while i < len(cleaned_list):
        # ตรวจจับรูปแบบ "ตัวเลข" + "." + "ตัวเลข"
        if (i + 2 < len(cleaned_list) and 
            _is_number_like(text_list[i]) and  # ใช้ข้อมูลต้นฉบับเพื่อตรวจสอบ
            cleaned_list[i+1] == '.' and 
            _is_number_like(text_list[i+2])):
            
            merged_list.append(f"{cleaned_list[i]}.{cleaned_list[i+2]}")
            i += 3
        else:
            merged_list.append(cleaned_list[i])
            i += 1

    full_text = ' '.join(merged_list)
    
    # ทำความสะอาดเพิ่มเติม: จัดการช่องว่างรอบจุดทศนิยม
    cleaned_text = re.sub(r'\s*\.\s*', '.', full_text)
    
    # print(f"=== Debug Info ===")
    # print(f"Original: {' '.join(text_list) if isinstance(text_list, list) else text_list}")
    # print(f"Cleaned: {cleaned_text}")
    
    mw_values_str = re.findall(r'(\d+(?:\.\d+)?)\s*MW', cleaned_text, re.IGNORECASE)
    print(f"Found MW values: {mw_values_str}")
    mw_values = [float(val) for val in mw_values_str if val]

    gen_mw, export_mw = None, None
    is_valid = True

    if len(mw_values) >= 2:
        val1, val2 = mw_values[0], mw_values[1]
        if val1 >= val2:
            gen_mw, export_mw = val1, val2
        else:
            is_valid = False # ค่าผิดกฎ
            gen_mw, export_mw = val1, val2 # ยังคงเก็บค่าที่ผิดไว้เพื่อแสดงผล
    elif len(mw_values) == 1:
        gen_mw = mw_values[0]
    
    # ตรวจสอบว่าข้อมูลครบถ้วนหรือไม่
    if gen_mw is None or export_mw is None:
        is_valid = False # ข้อมูลไม่ครบ ต้อง retry

    result = {}
    if gen_mw is not None: result["GEN"] = gen_mw
    if export_mw is not None: result["EXPORT_TO_PEA"] = export_mw
       
    return result, is_valid

def _clean_value(s):
    """ทำความสะอาดค่าที่อ่านได้จาก OCR"""
    return s.replace(',', '.').replace(' ', '').replace('B', '8').replace('S', '5').replace('I', '1').replace('O', '0').replace('T', '7').replace('l', '1').replace('Z', '2')

def _load_config():
    """โหลดการตั้งค่าจากไฟล์ config.json"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # ถ้าไม่พบไฟล์หรือไฟล์เสีย ให้ใช้ค่าเริ่มต้น
        return {}

def parse_easyocr_data(text_list, image_path):
    """วิเคราะห์ข้อมูล และทำการอ่านภาพใหม่หากข้อมูลไม่ถูกต้อง"""
    # อ่านการตั้งค่าจาก config
    config = _load_config()
    max_retries = config.get("EASYOCR_MAX_RETRIES", 3)  # ค่าเริ่มต้น 3
    retry_delay = config.get("EASYOCR_RETRY_DELAY_SECONDS", 3)  # ค่าเริ่มต้น 3 วินาที
    
    parsed_data, is_valid = _internal_parse_logic(text_list)

    if is_valid:
        return parsed_data # ถ้าข้อมูลถูกต้องตั้งแต่แรก คืนค่าเลย

    # --- ถ้าข้อมูลไม่ถูกต้อง ให้เริ่มกระบวนการลองใหม่ ---
    print(f"[WARN] ตรวจพบข้อมูลผิดพลาด (GEN < EXPORT หรือข้อมูลไม่ครบ). เริ่มกระบวนการอ่านภาพใหม่...")

    for attempt in range(max_retries):
        print(f"--- จะลองอ่านภาพใหม่อีกครั้งใน {retry_delay} วินาที... (ครั้งที่ {attempt + 1}/{max_retries}) ---")
        time.sleep(retry_delay)
        
        new_text_list = extract_text_with_easyocr(image_path)
        if new_text_list:
            new_parsed_data, new_is_valid = _internal_parse_logic(new_text_list)
            if new_is_valid:
                print("[INFO] การอ่านภาพครั้งใหม่ให้ผลลัพธ์ที่ถูกต้อง.")
                return new_parsed_data # คืนค่าที่ถูกต้อง
            else:
                parsed_data = new_parsed_data # อัปเดตค่าล่าสุดไว้ แม้จะยังผิด
    
    print(f"[ERROR] ลองอ่านภาพครบ {max_retries} ครั้งแล้ว แต่ยังได้ข้อมูลผิดพลาด. "
          f"EasyOCR ล้มเหลว จะให้ระบบใช้ Gemini แทน")
    return None  # ส่ง None เพื่อให้ระบบ fallback ไป Gemini
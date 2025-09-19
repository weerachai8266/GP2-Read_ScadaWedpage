# gemini_client.py
import os
import re
from PIL import Image
import google.generativeai as genai

def get_prompt():
    """สร้าง Prompt สำหรับส่งให้ AI"""
    return """Extract all labeled numerical data points from the entire SCADA image.
This includes the data in the bottom status bar.
Return the data as a list of key-value pairs in the format 'Key: Value Unit'.
Do not add any extra formatting or explanations."""

#     return """Analyze the provided SCADA image of 'POWER METER GROUP2'.
# Identify each power meter group (e.g., 'SA FAN MCC', 'INTERNAL POWER METER', 'EXPORT POWER METER').
# For each group, extract all labeled numerical data points.
# Return the data as a list, with each line in the format: 'Group Name - Key: Value Unit'.
# Do not add any extra formatting, explanations, or summary text."""

#     return """Extract all labeled numerical data points from the entire SCADA image.
# This includes the data in the bottom status bar.
# Return the data as a list of key-value pairs in the format 'Key: Value Unit'.
# Do not add any extra formatting or explanations."""

def extract_text_from_image(image_path, api_key):
    """ใช้ Google Gemini API อ่านข้อมูลจากภาพ"""
    if not api_key:
        print("[ERROR] ไม่ได้ตั้งค่า GEMINI_API_KEY ใน Environment Variables")
        return None
    try:
        genai.configure(api_key=api_key)    # กำหนดค่า API Key ให้กับ library โดยตรง
        img = Image.open(image_path)        # เปิดไฟล์รูปภาพ
        model = genai.GenerativeModel('gemini-1.5-flash-latest')    # สร้างโมเดล
        prompt = get_prompt()
        # print(f"[INFO] กำลังใช้ AI (Gemini Vision) อ่านข้อมูลจากภาพ...")
        response = model.generate_content([prompt, img], stream=True)
        response.resolve()
        return response.text
    except Exception as e:
        print(f"[ERROR] Gemini API ล้มเหลว: {e}")
        return None

def parse_gemini_data(text):
    """ค้นหาค่า 'GEN' และ 'EXPORT TO PEA' จากข้อความที่ได้จาก AI"""

    parsed_data = {'gen': None, 'export_pea': None}
    if not text:
        return parsed_data
    
    gen_match = re.search(r'GEN\s*:\s*([\d.]+)', text, re.IGNORECASE)
    if gen_match:
        try:
            value = float(gen_match.group(1).replace(',', ''))
            # นำค่าที่ได้ไปใส่ใน dict 'parsed_data'
            parsed_data["GEN"] = value
            print(f"[OK] พบค่า GEN: {value}")
        except (ValueError, IndexError):
            print(f"ไม่สามารถแปลงค่า GEN '{gen_match.group(1)}' เป็นตัวเลขได้")

    # ค้นหาค่า EXPORT TO PEA
    export_match = re.search(r'EXPORT TO PEA\s*:\s*([\d.]+)', text, re.IGNORECASE)
    if export_match:
        try:
            value = float(export_match.group(1).replace(',', ''))
            # นำค่าที่ได้ไปใส่ใน dict 'parsed_data'
            parsed_data["EXPORT_TO_PEA"] = value
            print(f"[OK] พบค่า EXPORT TO PEA: {value}")
        except (ValueError, IndexError):
            print(f"ไม่สามารถแปลงค่า EXPORT TO PEA '{export_match.group(1)}' เป็นตัวเลขได้")
    return parsed_data
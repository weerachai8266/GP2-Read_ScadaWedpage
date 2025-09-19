# src/image_processor.py
from PIL import Image
from pathlib import Path

def crop_image(original_image_path, crop_config, output_dir):
    """
    ตัดภาพตามพิกัดเปอร์เซ็นต์ที่กำหนดใน config
    """
    try:
        img = Image.open(original_image_path)
        width, height = img.size

        # คำนวณพิกัดเป็น pixel จากค่าเปอร์เซ็นต์
        left = int(width * crop_config.get("x_start_percent", 0))
        top = int(height * crop_config.get("y_start_percent", 0))
        right = int(width * crop_config.get("x_end_percent", 1))
        bottom = int(height * crop_config.get("y_end_percent", 1))

        # ทำการ Crop
        cropped_img = img.crop((left, top, right, bottom))

        # สร้างชื่อไฟล์ใหม่สำหรับภาพที่ถูก Crop
        original_path = Path(original_image_path)
        cropped_filename = f"{original_path.stem}_cropped.png"
        cropped_image_path = Path(output_dir) / cropped_filename
        
        # บันทึกภาพที่ Crop แล้ว
        cropped_img.save(cropped_image_path)
        
        # print(f"[INFO] ตัดภาพและบันทึกไปที่: {cropped_image_path}")
        return str(cropped_image_path)

    except Exception as e:
        print(f"[ERROR] เกิดข้อผิดพลาดระหว่างการ Crop ภาพ: {e}")
        return None
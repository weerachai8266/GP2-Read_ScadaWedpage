# src/mouse_controller.py
import json

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
    # ตั้งค่าความปลอดภัย: ป้องกันการคลิกเมื่อเมาส์อยู่ที่มุมจอ
    pyautogui.FAILSAFE = True
    # ลดความเร็วในการเคลื่อนไหวเมาส์เพื่อความปลอดภัย
    pyautogui.PAUSE = 0.1
except ImportError:
    PYAUTOGUI_AVAILABLE = False

def _load_config():
    """โหลดการตั้งค่าจากไฟล์ config.json"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def is_auto_click_enabled():
    """ตรวจสอบว่าฟีเจอร์คลิกเมาส์อัตโนมัติเปิดใช้งานหรือไม่"""
    config = _load_config()
    return config.get("AUTO_CLICK_ENABLED", True)

def click_center_screen():
    """คลิกเมาส์ที่กลางจอเพื่อรักษา session เว็บแอป"""
    if not PYAUTOGUI_AVAILABLE:
        print("[SKIP] ไม่สามารถคลิกเมาส์อัตโนมัติได้ เนื่องจาก pyautogui ไม่ได้ติดตั้ง")
        return False
    
    if not is_auto_click_enabled():
        print("[SKIP] ฟีเจอร์คลิกเมาส์อัตโนมัติถูกปิดใช้งานใน config")
        return False
    
    try:
        # รับขนาดหน้าจอ
        screen_width, screen_height = pyautogui.size()
        center_x = screen_width // 2
        center_y = screen_height // 2
        
        # คลิกที่กลางจอ
        pyautogui.click(center_x, center_y)
        # print(f"[INFO] คลิกเมาส์ที่กลางจอ ({center_x}, {center_y}) เพื่อรักษา session")
        return True
        
    except Exception as e:
        print(f"[ERROR] ไม่สามารถคลิกเมาส์อัตโนมัติได้: {e}")
        return False

def click_custom_position(x=None, y=None):
    """
    คลิกเมาส์ที่ตำแหน่งที่กำหนด
    ถ้าไม่ระบุ x, y จะอ่านจาก config หรือใช้กลางจอ
    """
    if not PYAUTOGUI_AVAILABLE:
        print("[SKIP] ไม่สามารถคลิกเมาส์อัตโนมัติได้ เนื่องจาก pyautogui ไม่ได้ติดตั้ง")
        return False
    
    if not is_auto_click_enabled():
        print("[SKIP] ฟีเจอร์คลิกเมาส์อัตโนมัติถูกปิดใช้งานใน config")
        return False
    
    # ถ้าไม่ได้ระบุตำแหน่ง ให้อ่านจาก config
    if x is None or y is None:
        config = _load_config()
        config_x = config.get("AUTO_CLICK_X")
        config_y = config.get("AUTO_CLICK_Y")
        
        # ใช้ค่าจาก config ถ้ามี
        if config_x is not None and config_y is not None:
            x, y = config_x, config_y
        else:
            # ถ้าไม่มีใน config ให้ใช้กลางจอ
            try:
                screen_width, screen_height = pyautogui.size()
                x = screen_width // 2
                y = screen_height // 2
                # print(f"[INFO] ไม่ได้กำหนดตำแหน่งใน config, ใช้กลางจอแทน ({x}, {y})")
            except Exception as e:
                print(f"[ERROR] ไม่สามารถหาตำแหน่งกลางจอได้: {e}")
                return False
    
    try:
        # ตรวจสอบว่าตำแหน่งอยู่ในพื้นที่ปลอดภัยหรือไม่
        screen_width, screen_height = pyautogui.size()
        
        # หลีกเลี่ยงมุมจอ (พื้นที่ 50 px จากขอบทุกด้าน)
        safe_margin = 50
        if (x < safe_margin or x > screen_width - safe_margin or 
            y < safe_margin or y > screen_height - safe_margin):
            
            print(f"[WARN] ตำแหน่ง ({x}, {y}) อยู่ใกล้ขอบจอ, เปลี่ยนเป็นกลางจอ")
            x = screen_width // 2
            y = screen_height // 2
        
        pyautogui.click(x, y)
        # print(f"[INFO] คลิกเมาส์ที่ตำแหน่ง ({x}, {y})")
        return True
    except pyautogui.FailSafeException:
        print("[ERROR] PyAutoGUI fail-safe ทำงาน: เมาส์อยู่ที่มุมจอ, ข้ามการคลิก")
        return False
    except Exception as e:
        print(f"[ERROR] ไม่สามารถคลิกเมาส์ที่ตำแหน่ง ({x}, {y}) ได้: {e}")
        return False

def get_screen_info():
    """รับข้อมูลเกี่ยวกับหน้าจอ"""
    if not PYAUTOGUI_AVAILABLE:
        return {"error": "pyautogui ไม่ได้ติดตั้ง"}
    
    try:
        width, height = pyautogui.size()
        current_x, current_y = pyautogui.position()
        
        return {
            "screen_width": width,
            "screen_height": height,
            "center_x": width // 2,
            "center_y": height // 2,
            "current_mouse_x": current_x,
            "current_mouse_y": current_y
        }
    except Exception as e:
        return {"error": str(e)}
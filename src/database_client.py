# database_client.py
import mysql.connector
from datetime import datetime

def save_to_database(gen_value, export_pea_value, db_config):
    """บันทึกข้อมูลลงฐานข้อมูล MySQL"""
    connection = None
    try:
        # print(f"[INFO] กำลังเชื่อมต่อฐานข้อมูล '{db_config['database']}' ที่ {db_config['host']}...")
        connection = mysql.connector.connect(**db_config)
        
        if connection.is_connected():
            cursor = connection.cursor()
            query = "INSERT INTO gp2_power_plant (gen, export_pea) VALUES (%s, %s)"
            values = (gen_value, export_pea_value)
            cursor.execute(query, values)
            connection.commit()
            print(f"[SUCCESS] บันทึกข้อมูลลงฐานข้อมูลสำเร็จ! (ID: {cursor.lastrowid})")
            
    except mysql.connector.Error as e:
        print(f"[ERROR] ไม่สามารถเชื่อมต่อหรือบันทึกข้อมูลลงฐานข้อมูลได้: {e}")
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()
            # print("[INFO] ปิดการเชื่อมต่อฐานข้อมูลแล้ว")
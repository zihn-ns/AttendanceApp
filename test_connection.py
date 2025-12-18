from db_connector import DBManager

# --- THÔNG TIN KẾT NỐI CỦA BẠN ---
# Nếu bạn đang dùng XAMPP mặc định:
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = '' # Mật khẩu trống
DB_NAME = 'AttendanceDB'

print(f"--- Đang kiểm tra kết nối tới CSDL '{DB_NAME}' ---")

# Khởi tạo DBManager
db = DBManager(DB_HOST, DB_USER, DB_PASSWORD, DB_NAME)

if db.connection and db.connection.is_connected():
    print("✅ Kết nối CSDL thành công!")
    
    try:
        # Thực hiện một truy vấn đơn giản để kiểm tra
        query = "SELECT 'Kết nối thành công' AS Status, NOW() AS CurrentTime"
        result = db.execute_query(query)
        
        if result:
            print("Thông tin từ Server:")
            print(f"  - Trạng thái: {result[0]['Status']}")
            print(f"  - Thời gian Server: {result[0]['CurrentTime']}")
            
        # Kiểm tra xem bảng SinhVien đã tồn tại chưa
        check_table_query = "SELECT * FROM SinhVien LIMIT 1"
        try:
            db.execute_query(check_table_query)
            print("  - Bảng 'SinhVien' đã tồn tại trong CSDL.")
        except Exception as e:
            print(f"  - LƯU Ý: Bảng 'SinhVien' chưa tồn tại hoặc gặp lỗi: {e}")

    except Exception as e:
        print(f"❌ Lỗi khi thực hiện truy vấn kiểm tra: {e}")
        
    db.close()
else:
    print("❌ Lỗi kết nối CSDL. Vui lòng kiểm tra lại:")
    print("  1. MySQL trên XAMPP đã chạy chưa.")
    print("  2. Thông tin DB_USER, DB_PASSWORD, DB_NAME trong code đã đúng chưa.")
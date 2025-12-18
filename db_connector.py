import mysql.connector
from mysql.connector import Error

class DBManager:
    """Quản lý kết nối và các thao tác cơ bản với MySQL."""
    def __init__(self, host, user, password, database):
        self.connection = None
        try:
            self.connection = mysql.connector.connect(
                host=host,
                user=user,
                password=password,
                database=database
            )
            if self.connection.is_connected():
                print("Kết nối CSDL thành công!")
            self.cursor = self.connection.cursor(dictionary=True) # Kết quả trả về là dictionary
        except Error as e:
            print(f"Lỗi khi kết nối CSDL: {e}")
            self.cursor = None

    def execute_query(self, query, params=None):
        """Thực thi câu truy vấn SQL."""
        if self.connection is None or not self.connection.is_connected():
            print("Lỗi: Không có kết nối CSDL.")
            return []
            
        try:
            self.cursor.execute(query, params)
            # Tự động commit cho các thao tác thay đổi dữ liệu
            if query.strip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')):
                self.connection.commit()
                return self.cursor.rowcount
            return self.cursor.fetchall()
        except Error as e:
            print(f"Lỗi truy vấn: {e}")
            return []

    def close(self):
        """Đóng kết nối CSDL."""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Đã đóng kết nối CSDL.")

# Ví dụ về thông tin kết nối XAMPP mặc định:
# db = DBManager('localhost', 'root', '', 'AttendanceDB')
# if db.connection:
#     print(db.execute_query("SELECT VERSION()"))
#     db.close()
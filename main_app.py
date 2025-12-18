import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
from pyzbar.pyzbar import decode
from datetime import datetime
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Import các module đã tạo
from db_connector import DBManager
from qr_generator import generate_qr_code

class AttendanceApp(tk.Tk):
    def __init__(self, db_manager):
        super().__init__()
        self.title("Hệ thống Quản lý Điểm danh QR Code")
        self.geometry("1100x750")
        self.db_manager = db_manager
        
        # Biến trạng thái
        self.cap = None
        self.current_subject_id = None
        self.current_subject_name = ""
        self.current_buoi_hoc_id = None
        self.last_scan_time = {}

        # Hiển thị màn hình chọn môn học đầu tiên
        self.show_subject_selection()
        
        # Đảm bảo đóng webcam khi thoát ứng dụng
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    # --- MÀN HÌNH CHỌN MÔN HỌC ---
    def show_subject_selection(self):
        """Tạo giao diện chọn hoặc thêm môn học mới."""
        self.selection_frame = ttk.Frame(self)
        self.selection_frame.pack(expand=True, fill="both")

        ttk.Label(self.selection_frame, text="CHỌN MÔN HỌC", font=('Arial', 18, 'bold')).pack(pady=20)

        # 1. Chọn môn học hiện có
        ttk.Label(self.selection_frame, text="Danh sách môn học:").pack()
        self.subject_combo = ttk.Combobox(self.selection_frame, state="readonly", width=40)
        self.subject_combo.pack(pady=10)
        self.refresh_subjects()

        ttk.Button(self.selection_frame, text="Vào giao diện quản lý", command=self.enter_main_app).pack(pady=5)

        ttk.Separator(self.selection_frame, orient='horizontal').pack(fill='x', padx=100, pady=20)

        # 2. Thêm môn học mới
        ttk.Label(self.selection_frame, text="Hoặc thêm môn học mới:").pack()
        self.new_sub_entry = ttk.Entry(self.selection_frame, width=30)
        self.new_sub_entry.pack(pady=5)
        ttk.Button(self.selection_frame, text="Tạo môn học", command=self.add_new_subject).pack(pady=5)

    def refresh_subjects(self):
        """Tải danh sách môn học từ DB vào Combobox."""
        try:
            subjects = self.db_manager.execute_query("SELECT MaMonHoc, TenMonHoc FROM MonHoc")
            # Định dạng: "ID - Tên Môn"
            self.subject_combo['values'] = [f"{s['MaMonHoc']} - {s['TenMonHoc']}" for s in subjects]
        except:
            self.subject_combo['values'] = []

    def add_new_subject(self):
        """Thêm môn học mới vào CSDL."""
        name = self.new_sub_entry.get().strip()
        if not name:
            messagebox.showwarning("Chú ý", "Vui lòng nhập tên môn học!")
            return
        
        query = "INSERT INTO MonHoc (TenMonHoc) VALUES (%s)"
        self.db_manager.execute_query(query, (name,))
        messagebox.showinfo("Thành công", f"Đã thêm môn: {name}")
        self.new_sub_entry.delete(0, tk.END)
        self.refresh_subjects()

    def enter_main_app(self):
        """Chuyển từ màn hình chọn sang giao diện chính."""
        selected = self.subject_combo.get()
        if not selected:
            messagebox.showwarning("Chú ý", "Vui lòng chọn một môn học!")
            return
        
        # Lưu thông tin môn học đang chọn
        parts = selected.split(" - ")
        self.current_subject_id = parts[0]
        self.current_subject_name = parts[1]

        # Xóa màn hình chọn và tạo Notebook
        self.selection_frame.destroy()
        
        # Thanh trạng thái hiển thị môn học
        status_bar = ttk.Label(self, text=f"📍 Đang quản lý: {self.current_subject_name}", font=('Arial', 10, 'bold'), relief=tk.SUNKEN)
        status_bar.pack(side=tk.TOP, fill=tk.X)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)
        
        self.create_data_management_tab()
        self.create_scanner_tab()
        self.create_dashboard_tab()

    # --- TAB 1: QUẢN LÝ DỮ LIỆU ---
    def create_data_management_tab(self):
        self.data_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.data_frame, text="📝 Quản lý Dữ liệu")
        
        # Thêm SV
        ttk.Label(self.data_frame, text=f"Thêm Sinh viên cho môn: {self.current_subject_name}", font=('Arial', 12, 'bold')).pack(pady=10)
        self.sv_entries = {}
        for field in ['MaSV', 'HoTen', 'LopHoc', 'Email']:
            row = ttk.Frame(self.data_frame)
            ttk.Label(row, text=f"{field}:", width=10).pack(side=tk.LEFT)
            entry = ttk.Entry(row, width=30)
            entry.pack(side=tk.LEFT, padx=5)
            row.pack(pady=5)
            self.sv_entries[field] = entry

        ttk.Button(self.data_frame, text="Lưu Sinh viên & Tạo QR", command=self.add_student).pack(pady=10)
        
        ttk.Separator(self.data_frame, orient='horizontal').pack(fill='x', pady=15)

        # Tạo Buổi học
        ttk.Label(self.data_frame, text="Tạo Buổi học mới", font=('Arial', 12, 'bold')).pack(pady=5)
        ttk.Button(self.data_frame, text="Bắt đầu Buổi học mới (Hôm nay)", command=self.create_buoi_hoc).pack(pady=5)

    def add_student(self):
        ma_sv = self.sv_entries['MaSV'].get().strip()
        ho_ten = self.sv_entries['HoTen'].get().strip()
        
        if not ma_sv or not ho_ten:
            messagebox.showerror("Lỗi", "Mã SV và Họ Tên là bắt buộc!")
            return

        # INSERT kèm theo MaMonHoc
        query = "INSERT INTO SinhVien (MaSV, HoTen, LopHoc, Email, MaMonHoc) VALUES (%s, %s, %s, %s, %s)"
        result = self.db_manager.execute_query(query, (ma_sv, ho_ten, self.sv_entries['LopHoc'].get(), self.sv_entries['Email'].get(), self.current_subject_id))

        if result > 0:
            qr_path = generate_qr_code(ma_sv)
            messagebox.showinfo("Thành công", f"Đã lưu {ho_ten}. QR tại: {qr_path}")
            for entry in self.sv_entries.values(): entry.delete(0, tk.END)
        else:
            messagebox.showerror("Lỗi", "Không thể thêm SV (có thể trùng MaSV).")

    def create_buoi_hoc(self):
        now = datetime.now()
        query = "INSERT INTO BuoiHoc (TenMonHoc, NgayHoc, ThoiGianBatDau, TrangThai, MaMonHoc) VALUES (%s, %s, %s, 'DangDienRa', %s)"
        self.db_manager.execute_query(query, (self.current_subject_name, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), self.current_subject_id))
        
        res = self.db_manager.execute_query("SELECT MaBuoiHoc FROM BuoiHoc WHERE MaMonHoc = %s ORDER BY MaBuoiHoc DESC LIMIT 1", (self.current_subject_id,))
        if res:
            self.current_buoi_hoc_id = res[0]['MaBuoiHoc']
            messagebox.showinfo("Thông báo", f"Đã tạo buổi học ID: {self.current_buoi_hoc_id}. Hãy sang tab Điểm danh.")

    # --- TAB 2: ĐIỂM DANH QUÉT QR ---
    def create_scanner_tab(self):
        self.scanner_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.scanner_frame, text="📸 Điểm danh")
        
        top_frame = ttk.Frame(self.scanner_frame)
        top_frame.pack(pady=10)
        
        self.start_btn = ttk.Button(top_frame, text="BẬT CAMERA", command=self.toggle_scanner)
        self.start_btn.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(top_frame, text="ID Buổi học:").pack(side=tk.LEFT)
        self.buoi_hoc_id_entry = ttk.Entry(top_frame, width=8)
        self.buoi_hoc_id_entry.pack(side=tk.LEFT, padx=5)

        self.video_label = tk.Label(self.scanner_frame, borderwidth=2, relief="ridge")
        self.video_label.pack(side=tk.LEFT, padx=10, pady=10)
        
        self.log_text = tk.Text(self.scanner_frame, width=40, height=30)
        self.log_text.pack(side=tk.RIGHT, padx=10, pady=10)

    def toggle_scanner(self):
        if self.cap is None:
            try:
                self.current_buoi_hoc_id = int(self.buoi_hoc_id_entry.get())
            except:
                messagebox.showerror("Lỗi", "ID Buổi học không hợp lệ!")
                return
            
            self.cap = cv2.VideoCapture(0)
            self.start_btn.config(text="TẮT CAMERA")
            self.update_frame()
        else:
            self.cap.release()
            self.cap = None
            self.start_btn.config(text="BẬT CAMERA")
            self.video_label.config(image='')

    def update_frame(self):
        if self.cap:
            ret, frame = self.cap.read()
            if ret:
                frame = self.process_qr_logic(frame)
                img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                imgtk = ImageTk.PhotoImage(image=img.resize((600, 450)))
                self.video_label.imgtk = imgtk
                self.video_label.configure(image=imgtk)
            self.after(10, self.update_frame)

    def process_qr_logic(self, frame):
        for barcode in decode(frame):
            student_id = barcode.data.decode('utf-8')
            now = datetime.now()
            
            if student_id not in self.last_scan_time or (now - self.last_scan_time[student_id]).total_seconds() > 3:
                # Kiểm tra SV có thuộc môn học này không
                student = self.db_manager.execute_query("SELECT HoTen FROM SinhVien WHERE MaSV = %s AND MaMonHoc = %s", (student_id, self.current_subject_id))
                
                if student:
                    ho_ten = student[0]['HoTen']
                    # Điểm danh
                    exists = self.db_manager.execute_query("SELECT * FROM DiemDanh WHERE MaSV = %s AND MaBuoiHoc = %s", (student_id, self.current_buoi_hoc_id))
                    if not exists:
                        self.db_manager.execute_query("INSERT INTO DiemDanh (MaSV, MaBuoiHoc, ThoiGianDiemDanh) VALUES (%s, %s, %s)", (student_id, self.current_buoi_hoc_id, now))
                        self.log_text.insert(tk.END, f"✅ {ho_ten} ({now.strftime('%H:%M')})\n")
                        self.log_text.see(tk.END)
                    self.last_scan_time[student_id] = now
                    cv2.putText(frame, "OK", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, "SV LA", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            (x, y, w, h) = barcode.rect
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        return frame

    # --- TAB 3: BÁO CÁO ---
    def create_dashboard_tab(self):
        self.dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_frame, text="📊 Báo cáo")
        ttk.Button(self.dashboard_frame, text="Cập nhật biểu đồ môn này", command=self.generate_report).pack(pady=10)
        self.chart_container = ttk.Frame(self.dashboard_frame)
        self.chart_container.pack(fill='both', expand=True)

    def generate_report(self):
        for w in self.chart_container.winfo_children(): w.destroy()
        
        query = """
            SELECT sv.HoTen, COUNT(dd.MaDiemDanh) AS Total
            FROM SinhVien sv
            LEFT JOIN DiemDanh dd ON sv.MaSV = dd.MaSV
            WHERE sv.MaMonHoc = %s
            GROUP BY sv.MaSV, sv.HoTen
        """
        data = self.db_manager.execute_query(query, (self.current_subject_id,))
        
        if not data:
            ttk.Label(self.chart_container, text="Chưa có dữ liệu sinh viên môn này.").pack()
            return

        df = pd.DataFrame(data)
        fig = Figure(figsize=(8, 4))
        ax = fig.add_subplot(111)
        df.plot(kind='bar', x='HoTen', y='Total', ax=ax, legend=False, color='skyblue')
        ax.set_title(f"Thống kê điểm danh: {self.current_subject_name}")
        fig.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def on_closing(self):
        if self.cap: self.cap.release()
        self.db_manager.close()
        self.destroy()

if __name__ == "__main__":
    db = DBManager(host='localhost', user='root', password='', database='AttendanceDB')
    if db.connection:
        app = AttendanceApp(db)
        app.mainloop()
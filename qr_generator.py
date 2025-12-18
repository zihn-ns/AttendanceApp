
import qrcode
import os
import sys

# Đảm bảo thư mục lưu QR tồn tại
QR_DIR = "qr_codes"
os.makedirs(QR_DIR, exist_ok=True)

def generate_qr_code(student_id):
    """
    Tạo mã QR code từ MaSV và lưu vào thư mục qr_codes.
    Trả về đường dẫn file đã lưu.
    """
    data = student_id 
    filename = os.path.join(QR_DIR, f"{student_id}.png")
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    img.save(filename)
    return filename
# ShareUp: Website quản lý chi tiêu nhóm

Bài tập lớn môn Kỹ thuật lập trình hướng đối tượng. Hệ thống giúp bạn cùng phòng, nhóm du lịch, câu lạc bộ
ghi lại khoản chi chung, tự động chia tiền, theo dõi công nợ và trả nợ bằng mã VietQR.

- Backend: Python 3.12, Django 4.2 (MVT, Class-Based Views)
- Frontend: Django Template, HTML/CSS/JavaScript, Bootstrap 5 (giao diện cho cả máy tính và điện thoại)
- CSDL: SQLite (mặc định) hoặc PostgreSQL
- Dịch vụ tích hợp: VietQR (tạo mã QR chuyển khoản)
- Công cụ: Visual Studio Code, uv

## 1. Chạy dự án

```powershell
cd shareup
uv sync                                       # cài thư viện
uv run python manage.py migrate               # tạo cơ sở dữ liệu
uv run python manage.py runserver
```

## 2. Chức năng theo Actor

Trưởng nhóm kế thừa toàn bộ chức năng của Thành viên nhóm. Trong code, quan hệ này được thể hiện bằng
lớp `TruongNhomView` kế thừa `NhomView`.

| Actor | Chức năng | View xử lý |
|---|---|---|
| Người dùng | Đăng ký, đăng nhập, đăng xuất (sai mật khẩu 5 lần liên tiếp thì khóa 15 phút) | `DangKyView`, `DangNhapView`, `DangXuatView` |
| | Cập nhật hồ sơ, tài khoản ngân hàng nhận tiền (xem trước mã QR của mình) | `HoSoView` |
| | Tạo nhóm, tham gia nhóm bằng mã nhóm hoặc link mời | `TaoNhomView`, `ThamGiaNhomView` |
| | Xem danh sách nhóm và số dư cá nhân trong từng nhóm | `TrangChuView` |
| | Xem thông báo (cập nhật tự động không cần tải lại trang) | `DanhSachThongBaoView`, `DemThongBaoView` |
| Thành viên nhóm | Thêm khoản chi: chia đều, theo số tiền, theo phần | `ThemKhoanChiView` |
| | Xem lịch sử chi tiêu, chi tiết, xóa khoản chi (người tạo hoặc trưởng nhóm) | `ChiTietNhomView`, `ChiTietKhoanChiView`, `XoaKhoanChiView` |
| | Xem số dư, gợi ý ai trả cho ai | `ChiTietNhomView` (tab Công nợ) |
| | Trả tiền bằng VietQR rồi báo "Tôi đã trả" | `TraTienView` |
| | Người nhận xác nhận đã nhận / chưa nhận được | `XacNhanThanhToanView`, `TuChoiThanhToanView` |
| | Nhắc nợ (tối đa 1 lần/giờ), thống kê, xuất Excel | `NhacNoView`, `XuatExcelView` |
| Trưởng nhóm | Thêm thành viên bằng tên đăng nhập | `ThemThanhVienView` |

Thông báo được tạo khi: thêm hoặc xóa khoản chi, báo đã trả, xác nhận hoặc từ chối thanh toán, có người vào nhóm, nhắc nợ.

## 3. Các xử lý chính

**Chia tiền và tiền lẻ.** Tiền lưu bằng số nguyên (đồng). Chia 100.000 đ cho 3 người được 33.333 đ và dư 1 đ;
`chia_not_tien_le()` cộng 1 đ cho người đầu tiên, nên tổng các phần luôn đúng bằng tổng tiền.

**Số dư.** Số dư của một người = tiền đã trả hộ nhóm − phần mình phải chịu + tiền đã trả nợ − tiền đã được trả.
Chỉ những thanh toán đã được người nhận xác nhận mới được tính.

**Gợi ý trả nợ (thuật toán tham lam).** Mỗi bước, người nợ nhiều nhất trả cho người được nhận nhiều nhất số tiền
nhỏ hơn trong hai số, rồi lặp lại đến khi hết nợ. Nhóm n người cần tối đa n − 1 lần chuyển khoản.
Ví dụ: Bình nợ An 100k, Chi nợ Bình 100k. Nếu trả riêng thì cần 2 lần chuyển, còn ShareUp gợi ý Chi chuyển thẳng 100k cho An (1 lần).

**Khóa đăng nhập.** `DangNhapView` kiểm tra theo 3 bước: tài khoản đang bị khóa thì từ chối (kể cả khi đúng mật khẩu);
đúng mật khẩu thì xóa bộ đếm; sai thì tăng bộ đếm, đủ 5 lần thì đặt `khoa_den = bây giờ + 15 phút`.

**Thông báo tức thời.** `static/js/thong_bao.js` cứ 15 giây gọi `/thong-bao/dem/` (trả về JSON). Có thông báo mới thì
cập nhật số trên chuông và hiện hộp thông báo ở góc màn hình, không cần tải lại trang.
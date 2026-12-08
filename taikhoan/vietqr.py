"""Lớp bao bọc dịch vụ tạo mã QR chuyển khoản VietQR (API bên ngoài)."""
import unicodedata
from urllib.parse import urlencode


class VietQR:
    """Tạo ảnh mã QR chuyển khoản theo chuẩn VietQR.
    """

    DIA_CHI_ANH = "https://img.vietqr.io/image/{ngan_hang}-{so_tai_khoan}-{mau}.png"

    def __init__(self, nguoi_nhan):
        """nguoi_nhan: người dùng sẽ nhận tiền (cần có mã ngân hàng và số tài khoản)."""
        self.nguoi_nhan = nguoi_nhan

    def tao_link_anh(self, so_tien=0, noi_dung="", mau="compact2"):
        """Ghép đường dẫn ảnh mã QR của người nhận.

        Có so_tien, noi_dung thì ứng dụng ngân hàng điền sẵn khi quét; mau là kiểu ảnh của vietqr.io.
        """
        dia_chi = self.DIA_CHI_ANH.format(
            ngan_hang=self.nguoi_nhan.ma_ngan_hang,
            so_tai_khoan=self.nguoi_nhan.so_tai_khoan,
            mau=mau,
        )
        tham_so = {"accountName": self.nguoi_nhan.ten_chu_tai_khoan}
        if so_tien:
            tham_so["amount"] = so_tien
        if noi_dung:
            tham_so["addInfo"] = self.bo_dau(noi_dung)
        return dia_chi + "?" + urlencode(tham_so)

    @staticmethod
    def bo_dau(chuoi):
        """Nội dung chuyển khoản nên viết không dấu: 'Trả nợ' -> 'Tra no'."""
        chuoi = chuoi.replace("đ", "d").replace("Đ", "D")
        chuoi = unicodedata.normalize("NFD", chuoi)
        return "".join(ky_tu for ky_tu in chuoi if unicodedata.category(ky_tu) != "Mn")

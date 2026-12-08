"""Tính công nợ của nhóm và gợi ý trả nợ với ít lần chuyển khoản nhất."""
from .models import ThanhToan


class GoiYThanhToan:
    """Một gợi ý: nguoi_tra cần chuyển so_tien cho nguoi_nhan."""

    def __init__(self, nguoi_tra, nguoi_nhan, so_tien):
        """Lưu người trả, người nhận và số tiền của một gợi ý."""
        self.nguoi_tra = nguoi_tra
        self.nguoi_nhan = nguoi_nhan
        self.so_tien = so_tien
        self.dang_cho_xac_nhan = False  # người trả đã báo chuyển, chờ người nhận xác nhận


class CongNoNhom:
    """Bảng công nợ của một nhóm.

    Số dư mỗi người = tiền đã trả hộ nhóm - phần mình phải chịu
                    + tiền đã trả nợ người khác - tiền được người khác trả.
        Số dư > 0: người này được nhận lại tiền.
        Số dư < 0: người này đang nợ.
    Tổng số dư của cả nhóm luôn bằng 0.
    """

    def __init__(self, nhom):
        """Lấy danh sách thành viên rồi tính ngay số dư của cả nhóm."""
        self.nhom = nhom
        self.cac_thanh_vien = list(nhom.thanh_vien.all())
        self.da_chi = {tv.pk: 0 for tv in self.cac_thanh_vien}
        self.phai_chiu = {tv.pk: 0 for tv in self.cac_thanh_vien}
        self.so_du = {tv.pk: 0 for tv in self.cac_thanh_vien}
        self.so_lan_neu_tra_rieng = 0  # số lần chuyển khoản nếu trả riêng từng khoản chi
        self.tinh_so_du()

    def tinh_so_du(self):
        """Cộng dồn các khoản chi và các lần trả nợ đã xác nhận vào số dư từng người."""
        for khoan in self.nhom.cac_khoan_chi.prefetch_related("cac_phan"):
            self.da_chi[khoan.nguoi_tra_id] += khoan.tong_tien
            self.so_du[khoan.nguoi_tra_id] += khoan.tong_tien
            for phan in khoan.cac_phan.all():
                self.phai_chiu[phan.nguoi_dung_id] += phan.so_tien
                self.so_du[phan.nguoi_dung_id] -= phan.so_tien
                if phan.nguoi_dung_id != khoan.nguoi_tra_id:
                    self.so_lan_neu_tra_rieng += 1

        # Chỉ tính những lần trả nợ đã được người nhận xác nhận
        da_xac_nhan = self.nhom.cac_thanh_toan.filter(trang_thai=ThanhToan.TrangThai.DA_XAC_NHAN)
        for thanh_toan in da_xac_nhan:
            self.so_du[thanh_toan.nguoi_tra_id] += thanh_toan.so_tien
            self.so_du[thanh_toan.nguoi_nhan_id] -= thanh_toan.so_tien

    def so_du_cua(self, nguoi_dung):
        """Số dư của một người (0 nếu người đó không ở trong nhóm)."""
        return self.so_du.get(nguoi_dung.pk, 0)

    def bang_so_du(self):
        """Mỗi thành viên một dòng: đã chi, phải chịu, số dư."""
        return [
            {
                "thanh_vien": tv,
                "da_chi": self.da_chi[tv.pk],
                "phai_chiu": self.phai_chiu[tv.pk],
                "so_du": self.so_du[tv.pk],
            }
            for tv in self.cac_thanh_vien
        ]

    def goi_y_thanh_toan(self):
        """Thuật toán tham lam: mỗi bước cho người nợ nhiều nhất trả cho người
        được nhận nhiều nhất, đến khi hết nợ. Nhóm n người cần tối đa n-1 lần chuyển."""
        theo_ma = {tv.pk: tv for tv in self.cac_thanh_vien}
        con_no = {ma: -so_du for ma, so_du in self.so_du.items() if so_du < 0}
        duoc_nhan = {ma: so_du for ma, so_du in self.so_du.items() if so_du > 0}

        cac_goi_y = []
        while con_no and duoc_nhan:
            nguoi_tra = max(con_no, key=con_no.get)
            nguoi_nhan = max(duoc_nhan, key=duoc_nhan.get)
            so_tien = min(con_no[nguoi_tra], duoc_nhan[nguoi_nhan])
            cac_goi_y.append(GoiYThanhToan(theo_ma[nguoi_tra], theo_ma[nguoi_nhan], so_tien))

            con_no[nguoi_tra] -= so_tien
            duoc_nhan[nguoi_nhan] -= so_tien
            if con_no[nguoi_tra] == 0:
                del con_no[nguoi_tra]
            if duoc_nhan[nguoi_nhan] == 0:
                del duoc_nhan[nguoi_nhan]

        self.danh_dau_dang_cho(cac_goi_y)
        return cac_goi_y

    def danh_dau_dang_cho(self, cac_goi_y):
        """Đánh dấu gợi ý nào người trả đã báo chuyển nhưng người nhận chưa xác nhận."""
        dang_cho = self.nhom.cac_thanh_toan.filter(trang_thai=ThanhToan.TrangThai.CHO_XAC_NHAN)
        cac_cap_dang_cho = set(dang_cho.values_list("nguoi_tra_id", "nguoi_nhan_id"))
        for goi_y in cac_goi_y:
            goi_y.dang_cho_xac_nhan = (goi_y.nguoi_tra.pk, goi_y.nguoi_nhan.pk) in cac_cap_dang_cho

    def tim_goi_y(self, nguoi_tra_id, nguoi_nhan_id):
        """Tìm gợi ý của đúng cặp người trả, người nhận; không có thì trả về None."""
        for goi_y in self.goi_y_thanh_toan():
            if goi_y.nguoi_tra.pk == nguoi_tra_id and goi_y.nguoi_nhan.pk == nguoi_nhan_id:
                return goi_y
        return None

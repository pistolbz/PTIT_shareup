"""Các cách chia một khoản chi cho những người tham gia.
"""
from abc import ABC, abstractmethod

from .models import KhoanChi
from .tien_te import dinh_dang_tien, doc_so_tien


class LoiChiaTien(Exception):
    """Dữ liệu chia tiền không hợp lệ (tổng không khớp, gõ sai số...)."""


class CachChia(ABC):
    """Lớp trừu tượng cho mọi cách chia tiền.

    Lớp con bắt buộc viết phương thức chia(); phần xử lý tiền lẻ dùng chung
    nằm ở chia_not_tien_le().
    """

    def __init__(self, tong_tien):
        """tong_tien: tổng số tiền của khoản chi (số nguyên, đơn vị đồng)."""
        self.tong_tien = tong_tien

    @abstractmethod
    def chia(self, du_lieu_nhap):
        """du_lieu_nhap: {người tham gia: chuỗi đã gõ vào ô của người đó}.
        Trả về: {người tham gia: số tiền phải chịu}."""

    def chia_not_tien_le(self, ket_qua):
        """Phần lẻ còn dư khi chia không hết thì cộng 1 đồng lần lượt cho từng người."""
        con_du = self.tong_tien - sum(ket_qua.values())
        for nguoi in ket_qua:
            if con_du == 0:
                break
            ket_qua[nguoi] += 1
            con_du -= 1
        return ket_qua


class ChiaDeu(CachChia):
    """Mọi người trả bằng nhau."""

    def chia(self, du_lieu_nhap):
        """Chia nguyên cho số người, phần dư chia nốt bằng chia_not_tien_le()."""
        moi_nguoi = self.tong_tien // len(du_lieu_nhap)
        ket_qua = {nguoi: moi_nguoi for nguoi in du_lieu_nhap}
        return self.chia_not_tien_le(ket_qua)


class ChiaTheoSoTien(CachChia):
    """Ghi rõ từng người trả bao nhiêu. Cộng lại phải đúng bằng tổng tiền."""

    def chia(self, du_lieu_nhap):
        """Đọc số tiền từng người đã gõ, báo lỗi nếu tổng không bằng tổng tiền."""
        ket_qua = {}
        for nguoi, chuoi in du_lieu_nhap.items():
            try:
                ket_qua[nguoi] = doc_so_tien(chuoi)
            except ValueError:
                raise LoiChiaTien(f"Số tiền của {nguoi} không hợp lệ.")

        tong_da_chia = sum(ket_qua.values())
        if tong_da_chia != self.tong_tien:
            raise LoiChiaTien(
                f"Các phần cộng lại được {dinh_dang_tien(tong_da_chia)}, "
                f"chưa bằng tổng tiền {dinh_dang_tien(self.tong_tien)}."
            )
        return ket_qua


class ChiaTheoPhan(CachChia):
    """Chia theo số phần (suất). Vd: người lớn 2 phần, trẻ em 1 phần."""

    def chia(self, du_lieu_nhap):
        """Tính tiền theo tỉ lệ số phần; người có 0 phần không phải trả."""
        so_phan = {}
        for nguoi, chuoi in du_lieu_nhap.items():
            if not chuoi.strip().isdigit():
                raise LoiChiaTien(f"Số phần của {nguoi} phải là số nguyên.")
            if int(chuoi) > 0:
                so_phan[nguoi] = int(chuoi)

        tong_so_phan = sum(so_phan.values())
        if tong_so_phan == 0:
            raise LoiChiaTien("Cần ít nhất một người có số phần lớn hơn 0.")

        ket_qua = {nguoi: self.tong_tien * phan // tong_so_phan for nguoi, phan in so_phan.items()}
        return self.chia_not_tien_le(ket_qua)


def tao_cach_chia(kieu_chia, tong_tien):
    """Tạo đối tượng chia tiền tương ứng với lựa chọn của người dùng."""
    if kieu_chia == KhoanChi.KieuChia.DEU:
        return ChiaDeu(tong_tien)
    if kieu_chia == KhoanChi.KieuChia.SO_TIEN:
        return ChiaTheoSoTien(tong_tien)
    if kieu_chia == KhoanChi.KieuChia.PHAN:
        return ChiaTheoPhan(tong_tien)
    raise LoiChiaTien("Cách chia không hợp lệ.")

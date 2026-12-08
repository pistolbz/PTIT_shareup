"""Model người dùng của ShareUp."""
import math
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from .ngan_hang import DANH_SACH_NGAN_HANG


class NguoiDung(AbstractUser):
    """Người dùng của hệ thống.

    Kế thừa AbstractUser của Django (đã có sẵn username, password, email...)
    và bổ sung họ tên, tài khoản ngân hàng, thông tin khóa đăng nhập.
    """

    SO_LAN_SAI_TOI_DA = 5
    THOI_GIAN_KHOA = timedelta(minutes=15)

    ho_ten = models.CharField("Họ và tên", max_length=100, blank=True)
    so_dien_thoai = models.CharField("Số điện thoại", max_length=15, blank=True)

    # Tài khoản nhận tiền: dùng để tạo mã VietQR khi người khác trả nợ
    ma_ngan_hang = models.CharField(
        "Ngân hàng", max_length=10, choices=DANH_SACH_NGAN_HANG, blank=True
    )
    so_tai_khoan = models.CharField("Số tài khoản", max_length=30, blank=True)
    ten_chu_tai_khoan = models.CharField("Tên chủ tài khoản", max_length=100, blank=True)

    # Phục vụ việc khóa tạm thời khi nhập sai mật khẩu nhiều lần
    so_lan_sai = models.PositiveSmallIntegerField(default=0)
    khoa_den = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "người dùng"
        verbose_name_plural = "người dùng"

    def __str__(self):
        """Hiển thị người dùng bằng họ tên (hoặc tên đăng nhập nếu chưa có họ tên)."""
        return self.ten_hien_thi

    @property
    def ten_hien_thi(self):
        """Họ tên, nếu chưa nhập thì dùng tên đăng nhập."""
        return self.ho_ten or self.username

    @property
    def chu_viet_tat(self):
        """Chữ cái đầu của tên, vd 'Nguyễn Văn An' -> 'A' (dùng làm ảnh đại diện)."""
        return self.ten_hien_thi.split()[-1][0].upper()

    @property
    def mau_dai_dien(self):
        """Mỗi người một màu ảnh đại diện (6 màu, chọn theo id)."""
        return self.pk % 6

    def co_tai_khoan_ngan_hang(self):
        """Đã khai báo đủ ngân hàng và số tài khoản để tạo mã VietQR chưa."""
        return bool(self.ma_ngan_hang and self.so_tai_khoan)

    # ----- Khóa tài khoản khi nhập sai mật khẩu nhiều lần -----

    def dang_bi_khoa(self):
        """Tài khoản có đang trong thời gian bị khóa không."""
        return self.khoa_den is not None and timezone.now() < self.khoa_den

    def so_phut_con_khoa(self):
        """Số phút còn lại cho tới khi hết khóa (làm tròn lên, ít nhất 1)."""
        so_giay = (self.khoa_den - timezone.now()).total_seconds()
        return max(1, math.ceil(so_giay / 60))

    def so_lan_thu_con_lai(self):
        """Còn được nhập sai bao nhiêu lần nữa trước khi bị khóa."""
        return self.SO_LAN_SAI_TOI_DA - self.so_lan_sai

    def ghi_nhan_dang_nhap_sai(self):
        """Tăng số lần sai. Sai đủ 5 lần liên tiếp thì khóa 15 phút."""
        self.so_lan_sai += 1
        if self.so_lan_sai >= self.SO_LAN_SAI_TOI_DA:
            self.khoa_den = timezone.now() + self.THOI_GIAN_KHOA
            self.so_lan_sai = 0
        self.save(update_fields=["so_lan_sai", "khoa_den"])

    def ghi_nhan_dang_nhap_dung(self):
        """Đăng nhập đúng: xóa bộ đếm số lần sai và bỏ khóa."""
        self.so_lan_sai = 0
        self.khoa_den = None
        self.save(update_fields=["so_lan_sai", "khoa_den"])

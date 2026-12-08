"""Khai báo trang quản trị (Django Admin) cho các model của app nhom."""
from django.contrib import admin

from .models import KhoanChi, Nhom, PhanChia, ThanhToan, ThanhVien


class ThanhVienInline(admin.TabularInline):
    """Hiện danh sách thành viên ngay trong trang sửa nhóm."""

    model = ThanhVien
    extra = 0


class PhanChiaInline(admin.TabularInline):
    """Hiện các phần chia ngay trong trang sửa khoản chi."""

    model = PhanChia
    extra = 0


@admin.register(Nhom)
class NhomAdmin(admin.ModelAdmin):
    """Trang quản trị nhóm: tìm theo tên hoặc mã nhóm."""

    list_display = ["ten", "ma_nhom", "truong_nhom", "ngay_tao"]
    search_fields = ["ten", "ma_nhom"]
    inlines = [ThanhVienInline]


@admin.register(KhoanChi)
class KhoanChiAdmin(admin.ModelAdmin):
    """Trang quản trị khoản chi: lọc theo danh mục và cách chia."""

    list_display = ["ten", "nhom", "tong_tien", "nguoi_tra", "kieu_chia", "ngay_chi"]
    list_filter = ["danh_muc", "kieu_chia"]
    inlines = [PhanChiaInline]


@admin.register(ThanhToan)
class ThanhToanAdmin(admin.ModelAdmin):
    """Trang quản trị thanh toán: lọc theo trạng thái."""

    list_display = ["nguoi_tra", "nguoi_nhan", "so_tien", "trang_thai", "nhom", "ngay_tao"]
    list_filter = ["trang_thai"]

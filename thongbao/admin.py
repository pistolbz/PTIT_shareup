"""Khai báo trang quản trị cho model ThongBao."""
from django.contrib import admin

from .models import ThongBao


@admin.register(ThongBao)
class ThongBaoAdmin(admin.ModelAdmin):
    """Trang quản trị thông báo: lọc theo loại và trạng thái đã đọc."""

    list_display = ["noi_dung", "nguoi_nhan", "loai", "da_doc", "ngay_tao"]
    list_filter = ["loai", "da_doc"]

"""Khai báo trang quản trị cho model NguoiDung."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import NguoiDung


@admin.register(NguoiDung)
class NguoiDungAdmin(UserAdmin):
    """Trang quản trị người dùng: thêm nhóm thông tin riêng của ShareUp vào form có sẵn."""

    list_display = ["username", "ho_ten", "email", "ma_ngan_hang", "khoa_den"]
    fieldsets = UserAdmin.fieldsets + (
        ("Thông tin ShareUp", {
            "fields": ["ho_ten", "so_dien_thoai", "ma_ngan_hang", "so_tai_khoan",
                       "ten_chu_tai_khoan", "so_lan_sai", "khoa_den"],
        }),
    )

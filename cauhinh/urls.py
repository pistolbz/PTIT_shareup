"""Bảng định tuyến gốc: trang chủ, trang quản trị và urls.py của ba app."""
from django.contrib import admin
from django.urls import include, path

from nhom.views import TrangChuView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", TrangChuView.as_view(), name="trang_chu"),
    path("tai-khoan/", include("taikhoan.urls")),
    path("nhom/", include("nhom.urls")),
    path("thong-bao/", include("thongbao.urls")),
]

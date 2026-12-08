"""Các địa chỉ URL của app taikhoan (tiền tố /tai-khoan/)."""
from django.urls import path

from . import views

urlpatterns = [
    path("dang-ky/", views.DangKyView.as_view(), name="dang_ky"),
    path("dang-nhap/", views.DangNhapView.as_view(), name="dang_nhap"),
    path("dang-xuat/", views.DangXuatView.as_view(), name="dang_xuat"),
    path("ho-so/", views.HoSoView.as_view(), name="ho_so"),
]

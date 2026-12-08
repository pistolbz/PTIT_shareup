"""Các địa chỉ URL của app nhom (tiền tố /nhom/)."""
from django.urls import path

from . import views

urlpatterns = [
    # Người dùng
    path("tao/", views.TaoNhomView.as_view(), name="tao_nhom"),
    path("tham-gia/", views.ThamGiaNhomView.as_view(), name="tham_gia_nhom"),
    path("tham-gia/<str:ma_nhom>/", views.ThamGiaNhomView.as_view(), name="link_moi"),

    # Thành viên nhóm
    path("<int:nhom_id>/", views.ChiTietNhomView.as_view(), name="chi_tiet_nhom"),
    path("<int:nhom_id>/khoan-chi/them/", views.ThemKhoanChiView.as_view(), name="them_khoan_chi"),
    path("<int:nhom_id>/khoan-chi/<int:khoan_chi_id>/", views.ChiTietKhoanChiView.as_view(), name="chi_tiet_khoan_chi"),
    path("<int:nhom_id>/khoan-chi/<int:khoan_chi_id>/xoa/", views.XoaKhoanChiView.as_view(), name="xoa_khoan_chi"),
    path("<int:nhom_id>/tra-tien/<int:nguoi_nhan_id>/", views.TraTienView.as_view(), name="tra_tien"),
    path("<int:nhom_id>/thanh-toan/<int:thanh_toan_id>/xac-nhan/", views.XacNhanThanhToanView.as_view(), name="xac_nhan_thanh_toan"),
    path("<int:nhom_id>/thanh-toan/<int:thanh_toan_id>/tu-choi/", views.TuChoiThanhToanView.as_view(), name="tu_choi_thanh_toan"),
    path("<int:nhom_id>/nhac-no/<int:nguoi_no_id>/", views.NhacNoView.as_view(), name="nhac_no"),
    path("<int:nhom_id>/xuat-excel/", views.XuatExcelView.as_view(), name="xuat_excel"),

    # Trưởng nhóm
    path("<int:nhom_id>/them-thanh-vien/", views.ThemThanhVienView.as_view(), name="them_thanh_vien"),
]

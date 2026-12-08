"""Các địa chỉ URL của app thongbao (tiền tố /thong-bao/)."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.DanhSachThongBaoView.as_view(), name="danh_sach_thong_bao"),
    path("<int:thong_bao_id>/", views.MoThongBaoView.as_view(), name="mo_thong_bao"),
    path("doc-het/", views.DocHetThongBaoView.as_view(), name="doc_het_thong_bao"),
    path("dem/", views.DemThongBaoView.as_view(), name="dem_thong_bao"),
]

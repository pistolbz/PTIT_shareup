"""Các view của app thongbao: danh sách, mở, đọc hết và API đếm thông báo."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from .models import ThongBao


class DanhSachThongBaoView(LoginRequiredMixin, View):
    """Danh sách 50 thông báo gần nhất của người đang đăng nhập."""

    def get(self, request):
        """Hiện trang danh sách thông báo."""
        cac_thong_bao = request.user.cac_thong_bao.select_related("nhom", "nguoi_gui")[:50]
        return render(request, "thongbao/danh_sach.html", {"cac_thong_bao": cac_thong_bao})


class MoThongBaoView(LoginRequiredMixin, View):
    """Đánh dấu thông báo là đã đọc rồi chuyển tới trang liên quan."""

    def get(self, request, thong_bao_id):
        """Chỉ mở được thông báo của chính mình (của người khác thì lỗi 404)."""
        thong_bao = get_object_or_404(ThongBao, pk=thong_bao_id, nguoi_nhan=request.user)
        thong_bao.da_doc = True
        thong_bao.save(update_fields=["da_doc"])
        return redirect(thong_bao.duong_dan or "danh_sach_thong_bao")


class DocHetThongBaoView(LoginRequiredMixin, View):
    """Đánh dấu mọi thông báo là đã đọc."""

    def post(self, request):
        """Cập nhật tất cả thông báo chưa đọc bằng một câu lệnh rồi quay lại danh sách."""
        request.user.cac_thong_bao.filter(da_doc=False).update(da_doc=True)
        return redirect("danh_sach_thong_bao")


class DemThongBaoView(LoginRequiredMixin, View):
    """Trả về JSON cho JavaScript: số thông báo chưa đọc và thông báo mới nhất.

    Trình duyệt gọi địa chỉ này vài giây một lần để cập nhật chuông thông báo
    mà không cần tải lại trang.
    """

    def get(self, request):
        """Trả về số thông báo chưa đọc và thông báo mới nhất dưới dạng JSON."""
        chua_doc = request.user.cac_thong_bao.filter(da_doc=False).select_related("nhom")
        moi_nhat = chua_doc.first()
        du_lieu = {"so_chua_doc": chua_doc.count(), "moi_nhat": None}
        if moi_nhat is not None:
            du_lieu["moi_nhat"] = {
                "id": moi_nhat.pk,
                "noi_dung": moi_nhat.noi_dung,
                "ten_nhom": str(moi_nhat.nhom or "ShareUp"),
                "duong_dan": reverse("mo_thong_bao", args=[moi_nhat.pk]),
            }
        return JsonResponse(du_lieu)

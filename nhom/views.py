"""Các view của app nhom, xếp theo tác nhân: người dùng, thành viên nhóm, trưởng nhóm."""
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from taikhoan.vietqr import VietQR
from thongbao.models import ThongBao

from .cong_no import CongNoNhom
from .forms import KhoanChiForm, NhomForm, ThamGiaNhomForm, ThemThanhVienForm
from .models import KhoanChi, Nhom, ThanhToan
from .tien_te import dinh_dang_tien
from .xuat_excel import tao_file_excel


# ======================================================================
# Chức năng của Người dùng (chưa cần ở trong nhóm nào)
# ======================================================================

class TrangChuView(View):
    """Chưa đăng nhập: trang giới thiệu. Đã đăng nhập: danh sách nhóm kèm số dư."""

    def get(self, request):
        """Hiện trang giới thiệu, hoặc danh sách nhóm kèm số dư của người đang đăng nhập."""
        if not request.user.is_authenticated:
            return render(request, "gioi_thieu.html")

        cac_nhom = list(request.user.cac_nhom.all())
        for nhom in cac_nhom:
            cong_no = CongNoNhom(nhom)
            nhom.so_du_cua_toi = cong_no.so_du_cua(request.user)
            nhom.cac_thanh_vien = cong_no.cac_thanh_vien
        return render(request, "nhom/danh_sach.html", {
            "cac_nhom": cac_nhom,
            "tong_duoc_nhan": sum(nhom.so_du_cua_toi for nhom in cac_nhom if nhom.so_du_cua_toi > 0),
            "tong_can_tra": -sum(nhom.so_du_cua_toi for nhom in cac_nhom if nhom.so_du_cua_toi < 0),
        })


class TaoNhomView(LoginRequiredMixin, View):
    """Tạo nhóm mới; người tạo trở thành trưởng nhóm."""

    def get(self, request):
        """Hiện form tạo nhóm."""
        return self.hien_thi(NhomForm())

    def post(self, request):
        """Lưu nhóm, đặt người tạo làm trưởng nhóm và là thành viên đầu tiên."""
        form = NhomForm(request.POST)
        if not form.is_valid():
            return self.hien_thi(form)
        nhom = form.save(commit=False)
        nhom.truong_nhom = request.user  # người tạo nhóm là trưởng nhóm
        nhom.save()
        nhom.them_thanh_vien(request.user)
        messages.success(request, f"Đã tạo nhóm. Gửi mã {nhom.ma_nhom} cho bạn bè để cùng tham gia.")
        return redirect(f"{nhom.get_absolute_url()}?tab=thanh-vien")

    def hien_thi(self, form):
        """Kết xuất trang form dùng chung với tiêu đề của trang tạo nhóm."""
        return render(self.request, "trang_form.html", {
            "form": form,
            "tieu_de": "Tạo nhóm mới",
            "mo_ta": "Bạn sẽ là trưởng nhóm và có thể mời bạn bè tham gia bằng mã nhóm.",
            "nut": "Tạo nhóm",
        })


class ThamGiaNhomView(LoginRequiredMixin, View):
    """Tham gia nhóm bằng mã nhóm (tự gõ mã, hoặc mở link mời đã điền sẵn mã)."""

    def get(self, request, ma_nhom=""):
        """Hiện form nhập mã nhóm (điền sẵn mã nếu vào bằng link mời)."""
        return self.hien_thi(ThamGiaNhomForm(initial={"ma_nhom": ma_nhom}))

    def post(self, request, ma_nhom=""):
        """Thêm người dùng vào nhóm và báo cho các thành viên khác."""
        form = ThamGiaNhomForm(request.POST)
        if not form.is_valid():
            return self.hien_thi(form)

        nhom = form.nhom
        if nhom.co_thanh_vien(request.user):
            messages.info(request, "Bạn đã ở trong nhóm này rồi.")
            return redirect(nhom)

        nhom.them_thanh_vien(request.user)
        ThongBao.gui(
            nhom.thanh_vien.all(), loai=ThongBao.Loai.THANH_VIEN,
            noi_dung=f"{request.user} đã tham gia nhóm.",
            nhom=nhom, nguoi_gui=request.user, duong_dan=f"{nhom.get_absolute_url()}?tab=thanh-vien",
        )
        messages.success(request, f"Chào mừng bạn đến với nhóm {nhom}!")
        return redirect(nhom)

    def hien_thi(self, form):
        """Kết xuất trang form dùng chung với tiêu đề của trang tham gia nhóm."""
        return render(self.request, "trang_form.html", {
            "form": form,
            "tieu_de": "Tham gia nhóm",
            "mo_ta": "Nhập mã nhóm gồm 6 ký tự mà trưởng nhóm gửi cho bạn.",
            "nut": "Tham gia",
        })


# ======================================================================
# Lớp cha cho các trang bên trong một nhóm
# ======================================================================

class NhomView(LoginRequiredMixin, View):
    """Mọi trang bên trong nhóm đều kế thừa lớp này.

    Trước khi chạy get()/post(), dispatch() sẽ lấy nhóm từ URL và kiểm tra quyền.
    Lớp con có thể viết lại co_quyen() để đổi điều kiện truy cập.
    """

    def dispatch(self, request, *args, **kwargs):
        """Chạy trước get()/post(): yêu cầu đăng nhập, lấy nhóm từ URL và kiểm tra quyền."""
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.nhom = get_object_or_404(Nhom, pk=kwargs["nhom_id"])
        if not self.co_quyen(request.user):
            raise PermissionDenied("Bạn không có quyền vào trang này.")
        return super().dispatch(request, *args, **kwargs)

    def co_quyen(self, nguoi_dung):
        """Thành viên nhóm được phép vào."""
        return self.nhom.co_thanh_vien(nguoi_dung)

    def link_nhom(self, tab="khoan-chi"):
        """Địa chỉ trang nhóm, mở sẵn tab được chỉ định."""
        return f"{self.nhom.get_absolute_url()}?tab={tab}"

    def ve_trang_nhom(self, tab="khoan-chi"):
        """Chuyển hướng về trang nhóm, mở sẵn tab được chỉ định."""
        return redirect(self.link_nhom(tab))


class TruongNhomView(NhomView):
    """Trang chỉ dành cho trưởng nhóm: chỉ cần viết lại co_quyen()."""

    def co_quyen(self, nguoi_dung):
        """Chỉ trưởng nhóm được phép vào."""
        return self.nhom.la_truong_nhom(nguoi_dung)


# ======================================================================
# Chức năng của Thành viên nhóm
# ======================================================================

class ChiTietNhomView(NhomView):
    """Trang chính của nhóm, gồm 4 tab: khoản chi, công nợ, thống kê, thành viên."""

    def get(self, request, nhom_id):
        """Chuẩn bị dữ liệu cho cả 4 tab rồi kết xuất trang nhóm."""
        cong_no = CongNoNhom(self.nhom)

        cac_khoan_chi = list(self.nhom.cac_khoan_chi.select_related("nguoi_tra").prefetch_related("cac_phan"))
        for khoan in cac_khoan_chi:
            khoan.phan_cua_toi = khoan.phan_cua(request.user)

        cac_thanh_toan = self.nhom.cac_thanh_toan.select_related("nguoi_tra", "nguoi_nhan")
        cho_toi_xac_nhan = cac_thanh_toan.filter(
            nguoi_nhan=request.user, trang_thai=ThanhToan.TrangThai.CHO_XAC_NHAN
        )

        return render(request, "nhom/chi_tiet.html", {
            "nhom": self.nhom,
            "tab": request.GET.get("tab", "khoan-chi"),
            "la_truong_nhom": self.nhom.la_truong_nhom(request.user),
            "so_du_cua_toi": cong_no.so_du_cua(request.user),
            "cac_thanh_vien": cong_no.cac_thanh_vien,
            # Tab khoản chi
            "cac_khoan_chi": cac_khoan_chi,
            # Tab công nợ
            "cac_goi_y": cong_no.goi_y_thanh_toan(),
            "so_lan_neu_tra_rieng": cong_no.so_lan_neu_tra_rieng,
            "bang_so_du": cong_no.bang_so_du(),
            "cho_toi_xac_nhan": cho_toi_xac_nhan,
            "lich_su_thanh_toan": cac_thanh_toan[:20],
            # Tab thống kê
            "thong_ke": self.nhom.thong_ke_theo_danh_muc(),
            "tong_chi_tieu": sum(khoan.tong_tien for khoan in cac_khoan_chi),
            # Tab thành viên
            "link_moi": request.build_absolute_uri(reverse("link_moi", args=[self.nhom.ma_nhom])),
        })


class ThemKhoanChiView(NhomView):
    """Thêm khoản chi và báo cho cả nhóm."""

    template_name = "nhom/them_khoan_chi.html"

    def get(self, request, nhom_id):
        """Hiện form thêm khoản chi."""
        form = KhoanChiForm(nhom=self.nhom, nguoi_tao=request.user)
        return render(request, self.template_name, {"nhom": self.nhom, "form": form})

    def post(self, request, nhom_id):
        """Kiểm tra form, lưu khoản chi cùng các phần chia, gửi thông báo."""
        form = KhoanChiForm(request.POST, nhom=self.nhom, nguoi_tao=request.user)
        if not form.is_valid():
            return render(request, self.template_name, {"nhom": self.nhom, "form": form})

        khoan_chi = form.save()
        ThongBao.gui(
            self.nhom.thanh_vien.all(), loai=ThongBao.Loai.KHOAN_CHI,
            noi_dung=f"{request.user} đã thêm \"{khoan_chi}\" {dinh_dang_tien(khoan_chi.tong_tien)}.",
            nhom=self.nhom, nguoi_gui=request.user,
            duong_dan=reverse("chi_tiet_khoan_chi", args=[self.nhom.pk, khoan_chi.pk]),
        )
        messages.success(request, "Đã thêm khoản chi và báo cho cả nhóm.")
        return self.ve_trang_nhom()


class ChiTietKhoanChiView(NhomView):
    """Xem chi tiết một khoản chi và phần của từng người."""

    def get(self, request, nhom_id, khoan_chi_id):
        """Hiện khoản chi; chỉ lấy khoản chi thuộc đúng nhóm này."""
        khoan_chi = get_object_or_404(
            KhoanChi.objects.select_related("nguoi_tra", "nguoi_tao"), pk=khoan_chi_id, nhom=self.nhom
        )
        return render(request, "nhom/chi_tiet_khoan_chi.html", {
            "nhom": self.nhom,
            "khoan_chi": khoan_chi,
            "cac_phan": khoan_chi.cac_phan.select_related("nguoi_dung"),
            "co_the_xoa": khoan_chi.co_the_xoa(request.user),
        })


class XoaKhoanChiView(NhomView):
    """Xóa khoản chi (người tạo hoặc trưởng nhóm) và báo cho cả nhóm."""

    def post(self, request, nhom_id, khoan_chi_id):
        """Kiểm tra quyền xóa, xóa khoản chi rồi gửi thông báo."""
        khoan_chi = get_object_or_404(KhoanChi, pk=khoan_chi_id, nhom=self.nhom)
        if not khoan_chi.co_the_xoa(request.user):
            raise PermissionDenied("Chỉ người tạo khoản chi hoặc trưởng nhóm được xóa.")

        noi_dung = f"{request.user} đã xóa khoản chi \"{khoan_chi}\" {dinh_dang_tien(khoan_chi.tong_tien)}."
        khoan_chi.delete()
        ThongBao.gui(
            self.nhom.thanh_vien.all(), loai=ThongBao.Loai.KHOAN_CHI, noi_dung=noi_dung,
            nhom=self.nhom, nguoi_gui=request.user, duong_dan=self.link_nhom(),
        )
        messages.success(request, "Đã xóa khoản chi.")
        return self.ve_trang_nhom()


class TraTienView(NhomView):
    """Người nợ xem mã VietQR của người nhận, chuyển khoản rồi bấm "Tôi đã trả"."""

    def get(self, request, nhom_id, nguoi_nhan_id):
        """Hiện số tiền cần trả và mã VietQR của người nhận (nếu họ đã khai báo ngân hàng)."""
        goi_y = CongNoNhom(self.nhom).tim_goi_y(request.user.pk, nguoi_nhan_id)
        if goi_y is None:
            messages.info(request, "Bạn không còn nợ người này.")
            return self.ve_trang_nhom("cong-no")

        nguoi_nhan = goi_y.nguoi_nhan
        noi_dung = VietQR.bo_dau(f"ShareUp {self.nhom.ma_nhom} {request.user.username} tra no")
        link_qr = None
        if nguoi_nhan.co_tai_khoan_ngan_hang():
            link_qr = VietQR(nguoi_nhan).tao_link_anh(goi_y.so_tien, noi_dung)
        return render(request, "nhom/tra_tien.html", {
            "nhom": self.nhom, "goi_y": goi_y, "noi_dung": noi_dung, "link_qr": link_qr,
        })

    def post(self, request, nhom_id, nguoi_nhan_id):
        """Ghi nhận việc bấm "Tôi đã trả": tạo thanh toán chờ xác nhận và báo cho người nhận."""
        goi_y = CongNoNhom(self.nhom).tim_goi_y(request.user.pk, nguoi_nhan_id)
        if goi_y is None or goi_y.dang_cho_xac_nhan:
            messages.warning(request, "Khoản này không cần trả nữa hoặc đang chờ xác nhận.")
            return self.ve_trang_nhom("cong-no")

        ThanhToan.objects.create(
            nhom=self.nhom, nguoi_tra=request.user, nguoi_nhan=goi_y.nguoi_nhan, so_tien=goi_y.so_tien
        )
        ThongBao.gui(
            [goi_y.nguoi_nhan], loai=ThongBao.Loai.THANH_TOAN,
            noi_dung=f"{request.user} báo đã trả bạn {dinh_dang_tien(goi_y.so_tien)}. Hãy kiểm tra và xác nhận.",
            nhom=self.nhom, nguoi_gui=request.user, duong_dan=self.link_nhom("cong-no"),
        )
        messages.success(request, f"Đã báo cho {goi_y.nguoi_nhan}. Khoản nợ được trừ khi {goi_y.nguoi_nhan} xác nhận.")
        return self.ve_trang_nhom("cong-no")


class XuLyThanhToanView(NhomView):
    """Lớp cha cho 2 hành động của người nhận tiền: xác nhận hoặc từ chối."""

    def lay_thanh_toan(self, thanh_toan_id):
        """Lấy thanh toán đang chờ mà người đang đăng nhập là người nhận (không có thì lỗi 404)."""
        return get_object_or_404(
            ThanhToan, pk=thanh_toan_id, nhom=self.nhom,
            nguoi_nhan=self.request.user, trang_thai=ThanhToan.TrangThai.CHO_XAC_NHAN,
        )

    def bao_cho_nguoi_tra(self, thanh_toan, noi_dung):
        """Gửi thông báo kết quả cho người đã báo trả tiền."""
        ThongBao.gui(
            [thanh_toan.nguoi_tra], loai=ThongBao.Loai.THANH_TOAN, noi_dung=noi_dung,
            nhom=self.nhom, nguoi_gui=self.request.user, duong_dan=self.link_nhom("cong-no"),
        )


class XacNhanThanhToanView(XuLyThanhToanView):
    """Người nhận xác nhận đã nhận được tiền."""

    def post(self, request, nhom_id, thanh_toan_id):
        """Xác nhận thanh toán và báo cho người trả; từ lúc này khoản trả được trừ vào nợ."""
        thanh_toan = self.lay_thanh_toan(thanh_toan_id)
        thanh_toan.xac_nhan()
        self.bao_cho_nguoi_tra(thanh_toan, f"{request.user} đã xác nhận nhận {dinh_dang_tien(thanh_toan.so_tien)} từ bạn.")
        messages.success(request, "Đã xác nhận. Công nợ đã được cập nhật.")
        return self.ve_trang_nhom("cong-no")


class TuChoiThanhToanView(XuLyThanhToanView):
    """Người nhận báo chưa nhận được tiền."""

    def post(self, request, nhom_id, thanh_toan_id):
        """Đánh dấu thanh toán bị từ chối và báo lại cho người trả."""
        thanh_toan = self.lay_thanh_toan(thanh_toan_id)
        thanh_toan.tu_choi()
        self.bao_cho_nguoi_tra(thanh_toan, f"{request.user} chưa nhận được {dinh_dang_tien(thanh_toan.so_tien)} bạn báo đã trả.")
        messages.info(request, "Đã báo lại cho người trả là bạn chưa nhận được tiền.")
        return self.ve_trang_nhom("cong-no")


class NhacNoView(NhomView):
    """Người được nhận tiền nhắc người đang nợ mình (tối đa 1 lần mỗi giờ)."""

    KHOANG_CACH_NHAC = timedelta(hours=1)

    def post(self, request, nhom_id, nguoi_no_id):
        """Gửi thông báo nhắc nợ nếu người kia còn nợ và chưa bị nhắc trong 1 giờ qua."""
        goi_y = CongNoNhom(self.nhom).tim_goi_y(nguoi_no_id, request.user.pk)
        if goi_y is None:
            messages.info(request, "Người này không còn nợ bạn.")
            return self.ve_trang_nhom("cong-no")

        vua_nhac = ThongBao.objects.filter(
            loai=ThongBao.Loai.NHAC_NO, nguoi_gui=request.user, nguoi_nhan=goi_y.nguoi_tra,
            ngay_tao__gte=timezone.now() - self.KHOANG_CACH_NHAC,
        ).exists()
        if vua_nhac:
            messages.warning(request, f"Bạn vừa nhắc {goi_y.nguoi_tra} rồi, hãy đợi 1 giờ nữa nhé.")
            return self.ve_trang_nhom("cong-no")

        ThongBao.gui(
            [goi_y.nguoi_tra], loai=ThongBao.Loai.NHAC_NO,
            noi_dung=f"{request.user} nhắc bạn trả {dinh_dang_tien(goi_y.so_tien)}. Bấm để mở mã QR.",
            nhom=self.nhom, nguoi_gui=request.user,
            duong_dan=reverse("tra_tien", args=[self.nhom.pk, request.user.pk]),
        )
        messages.success(request, f"Đã gửi lời nhắc tới {goi_y.nguoi_tra}.")
        return self.ve_trang_nhom("cong-no")


class XuatExcelView(NhomView):
    """Tải file Excel chi tiêu của nhóm."""

    def get(self, request, nhom_id):
        """Trả về file .xlsx dưới dạng tệp đính kèm để trình duyệt tải xuống."""
        phan_hoi = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        phan_hoi["Content-Disposition"] = f'attachment; filename="chi-tieu-{self.nhom.ma_nhom}.xlsx"'
        tao_file_excel(self.nhom).save(phan_hoi)
        return phan_hoi


# ======================================================================
# Chức năng riêng của Trưởng nhóm
# ======================================================================

class ThemThanhVienView(TruongNhomView):
    """Trưởng nhóm thêm thành viên bằng tên đăng nhập."""

    def get(self, request, nhom_id):
        """Hiện form nhập tên đăng nhập."""
        return self.hien_thi(ThemThanhVienForm(nhom=self.nhom))

    def post(self, request, nhom_id):
        """Thêm người vào nhóm và báo cho người đó."""
        form = ThemThanhVienForm(request.POST, nhom=self.nhom)
        if not form.is_valid():
            return self.hien_thi(form)

        nguoi_moi = form.nguoi_dung
        self.nhom.them_thanh_vien(nguoi_moi)
        ThongBao.gui(
            [nguoi_moi], loai=ThongBao.Loai.THANH_VIEN,
            noi_dung=f"{request.user} đã thêm bạn vào nhóm {self.nhom}.",
            nhom=self.nhom, nguoi_gui=request.user, duong_dan=self.link_nhom(),
        )
        messages.success(request, f"Đã thêm {nguoi_moi} vào nhóm.")
        return self.ve_trang_nhom("thanh-vien")

    def hien_thi(self, form):
        """Kết xuất trang form dùng chung với tiêu đề của trang thêm thành viên."""
        return render(self.request, "trang_form.html", {
            "form": form,
            "tieu_de": f"Thêm thành viên vào {self.nhom}",
            "mo_ta": "Người được thêm sẽ nhận được thông báo.",
            "nut": "Thêm vào nhóm",
            "quay_lai": self.link_nhom("thanh-vien"),
        })

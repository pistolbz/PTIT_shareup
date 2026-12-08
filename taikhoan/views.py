"""Các view của app taikhoan: đăng ký, đăng nhập, đăng xuất, hồ sơ."""
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from .forms import DangKyForm, DangNhapForm, HoSoForm
from .models import NguoiDung
from .vietqr import VietQR


class DangKyView(View):
    """Đăng ký tài khoản mới."""

    template_name = "taikhoan/dang_ky.html"

    def get(self, request):
        """Hiện form đăng ký."""
        return render(request, self.template_name, {"form": DangKyForm()})

    def post(self, request):
        """Tạo tài khoản, đăng nhập luôn rồi chuyển tới trang hồ sơ."""
        form = DangKyForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})
        nguoi_dung = form.save()
        login(request, nguoi_dung)
        messages.success(request, "Đăng ký thành công! Hãy thêm tài khoản ngân hàng để nhận tiền qua VietQR.")
        return redirect("ho_so")


class DangNhapView(View):
    """Đăng nhập. Sai mật khẩu 5 lần liên tiếp thì tài khoản bị khóa 15 phút."""

    template_name = "taikhoan/dang_nhap.html"

    def get(self, request):
        """Hiện form đăng nhập."""
        return render(request, self.template_name, {"form": DangNhapForm()})

    def post(self, request):
        """Kiểm tra đăng nhập; hợp lệ thì vào hệ thống, không thì hiện lại form kèm lỗi."""
        form = DangNhapForm(request.POST)
        if form.is_valid():
            nguoi_dung = self.kiem_tra(form)
            if nguoi_dung is not None:
                login(request, nguoi_dung)
                return redirect(self.trang_tiep_theo())
        return render(request, self.template_name, {"form": form})

    def kiem_tra(self, form):
        """Trả về người dùng nếu đăng nhập hợp lệ, ngược lại ghi lỗi vào form."""
        ten_dang_nhap = form.cleaned_data["ten_dang_nhap"]
        mat_khau = form.cleaned_data["mat_khau"]
        tai_khoan = NguoiDung.objects.filter(username=ten_dang_nhap).first()

        # 1. Tài khoản đang bị khóa thì không cho đăng nhập, kể cả khi đúng mật khẩu
        if tai_khoan is not None and tai_khoan.dang_bi_khoa():
            form.add_error(None, f"Tài khoản đang bị tạm khóa. Vui lòng thử lại sau {tai_khoan.so_phut_con_khoa()} phút.")
            return None

        # 2. Đúng mật khẩu: xóa bộ đếm số lần sai
        nguoi_dung = authenticate(self.request, username=ten_dang_nhap, password=mat_khau)
        if nguoi_dung is not None:
            nguoi_dung.ghi_nhan_dang_nhap_dung()
            return nguoi_dung

        # 3. Sai mật khẩu: tăng bộ đếm, đủ 5 lần thì khóa
        if tai_khoan is None:
            form.add_error(None, "Sai tên đăng nhập hoặc mật khẩu.")
            return None
        tai_khoan.ghi_nhan_dang_nhap_sai()
        if tai_khoan.dang_bi_khoa():
            form.add_error(None, f"Bạn đã nhập sai {NguoiDung.SO_LAN_SAI_TOI_DA} lần liên tiếp. Tài khoản bị khóa 15 phút.")
        else:
            form.add_error(None, f"Sai tên đăng nhập hoặc mật khẩu. Bạn còn {tai_khoan.so_lan_thu_con_lai()} lần thử.")
        return None

    def trang_tiep_theo(self):
        """Quay lại trang người dùng định vào trước khi bị yêu cầu đăng nhập."""
        dia_chi = self.request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(dia_chi, allowed_hosts={self.request.get_host()}):
            return dia_chi
        return "trang_chu"


class DangXuatView(View):
    """Đăng xuất (chỉ nhận POST)."""

    def post(self, request):
        """Đăng xuất rồi về trang chủ."""
        logout(request)
        return redirect("trang_chu")


class HoSoView(LoginRequiredMixin, View):
    """Xem và sửa hồ sơ cá nhân, tài khoản ngân hàng nhận tiền."""

    template_name = "taikhoan/ho_so.html"

    def get(self, request):
        """Hiện form hồ sơ kèm mã QR nhận tiền của chính mình."""
        form = HoSoForm(instance=request.user)
        return render(request, self.template_name, {"form": form, "link_qr": self.link_qr()})

    def post(self, request):
        """Lưu hồ sơ nếu dữ liệu hợp lệ."""
        form = HoSoForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Đã lưu hồ sơ.")
            return redirect("ho_so")
        return render(request, self.template_name, {"form": form, "link_qr": None})

    def link_qr(self):
        """Mã QR nhận tiền của chính mình (không kèm số tiền) để xem trước."""
        if not self.request.user.co_tai_khoan_ngan_hang():
            return None
        return VietQR(self.request.user).tao_link_anh()

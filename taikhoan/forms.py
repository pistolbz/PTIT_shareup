"""Các form của app taikhoan: đăng ký, đăng nhập, hồ sơ."""
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import NguoiDung


class DangKyForm(UserCreationForm):
    """Kế thừa form đăng ký có sẵn của Django (đã kiểm tra mật khẩu nhập lại)."""

    class Meta(UserCreationForm.Meta):
        model = NguoiDung
        fields = ["username", "ho_ten", "email"]

    def __init__(self, *args, **kwargs):
        """Bắt buộc nhập họ tên khi đăng ký."""
        super().__init__(*args, **kwargs)
        self.fields["ho_ten"].required = True


class DangNhapForm(forms.Form):
    """Form đăng nhập; việc kiểm tra mật khẩu do DangNhapView thực hiện."""

    ten_dang_nhap = forms.CharField(label="Tên đăng nhập", max_length=150)
    mat_khau = forms.CharField(label="Mật khẩu", widget=forms.PasswordInput)


class HoSoForm(forms.ModelForm):
    """Form sửa thông tin cá nhân và tài khoản ngân hàng nhận tiền."""

    class Meta:
        model = NguoiDung
        fields = [
            "ho_ten", "email", "so_dien_thoai",
            "ma_ngan_hang", "so_tai_khoan", "ten_chu_tai_khoan",
        ]

    def clean_so_tai_khoan(self):
        """Bỏ dấu cách; số tài khoản chỉ được gồm chữ và số."""
        so_tai_khoan = self.cleaned_data["so_tai_khoan"].replace(" ", "")
        if so_tai_khoan and not so_tai_khoan.isalnum():
            raise forms.ValidationError("Số tài khoản chỉ gồm chữ và số.")
        return so_tai_khoan

    def clean_ten_chu_tai_khoan(self):
        """Tên chủ tài khoản luôn lưu ở dạng chữ hoa."""
        return self.cleaned_data["ten_chu_tai_khoan"].upper()

    def clean(self):
        """Ngân hàng và số tài khoản phải được nhập cùng lúc (hoặc cùng bỏ trống)."""
        du_lieu = super().clean()
        co_ngan_hang = bool(du_lieu.get("ma_ngan_hang"))
        co_so_tai_khoan = bool(du_lieu.get("so_tai_khoan"))
        if co_ngan_hang != co_so_tai_khoan:
            raise forms.ValidationError("Cần chọn ngân hàng và nhập số tài khoản cùng lúc.")
        return du_lieu

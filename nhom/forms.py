"""Các form của app nhom: tạo nhóm, tham gia nhóm, thêm thành viên, thêm khoản chi."""
from django import forms
from django.db import transaction

from taikhoan.models import NguoiDung

from .chia_tien import LoiChiaTien, tao_cach_chia
from .models import KhoanChi, Nhom, PhanChia
from .tien_te import doc_so_tien


class TruongSoTien(forms.CharField):
    """Ô nhập tiền hiểu được cách gõ tắt: 50k, 1tr5, 1.200.000...

    Kế thừa CharField và viết lại to_python() để đổi chuỗi thành số nguyên.
    """

    def to_python(self, value):
        """Đổi chuỗi đã gõ thành số tiền (đồng); số tiền phải lớn hơn 0."""
        value = super().to_python(value)
        if value in self.empty_values:
            return None
        try:
            so_tien = doc_so_tien(value)
        except ValueError as loi:
            raise forms.ValidationError(str(loi))
        if so_tien <= 0:
            raise forms.ValidationError("Số tiền phải lớn hơn 0.")
        return so_tien


class NhomForm(forms.ModelForm):
    """Form tạo nhóm: chỉ cần tên và mô tả."""

    class Meta:
        model = Nhom
        fields = ["ten", "mo_ta"]


class ThamGiaNhomForm(forms.Form):
    """Form nhập mã nhóm để tham gia."""

    ma_nhom = forms.CharField(label="Mã nhóm", max_length=6)

    def clean_ma_nhom(self):
        """Tìm nhóm theo mã (không phân biệt hoa thường) và giữ lại ở self.nhom."""
        ma_nhom = self.cleaned_data["ma_nhom"].strip().upper()
        self.nhom = Nhom.objects.filter(ma_nhom=ma_nhom).first()
        if self.nhom is None:
            raise forms.ValidationError("Không tìm thấy nhóm có mã này.")
        return ma_nhom


class ThemThanhVienForm(forms.Form):
    """Form để trưởng nhóm thêm thành viên bằng tên đăng nhập."""

    ten_dang_nhap = forms.CharField(label="Tên đăng nhập của người cần thêm", max_length=150)

    def __init__(self, *args, nhom, **kwargs):
        """nhom: nhóm sẽ thêm người vào (dùng để kiểm tra đã là thành viên chưa)."""
        super().__init__(*args, **kwargs)
        self.nhom = nhom

    def clean_ten_dang_nhap(self):
        """Người được thêm phải tồn tại và chưa ở trong nhóm; giữ lại ở self.nguoi_dung."""
        ten_dang_nhap = self.cleaned_data["ten_dang_nhap"].strip()
        self.nguoi_dung = NguoiDung.objects.filter(username=ten_dang_nhap).first()
        if self.nguoi_dung is None:
            raise forms.ValidationError(f"Không có người dùng '{ten_dang_nhap}'.")
        if self.nhom.co_thanh_vien(self.nguoi_dung):
            raise forms.ValidationError(f"{self.nguoi_dung} đã ở trong nhóm.")
        return ten_dang_nhap


class KhoanChiForm(forms.ModelForm):
    """Form thêm khoản chi."""

    tong_tien = TruongSoTien(label="Tổng tiền", help_text="Gõ tắt được: 50k, 1tr5, 1.200.000")

    class Meta:
        model = KhoanChi
        fields = ["ten", "tong_tien", "ngay_chi", "nguoi_tra", "danh_muc", "kieu_chia"]
        widgets = {
            "ngay_chi": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "kieu_chia": forms.RadioSelect(attrs={"class": "btn-check"}),
        }

    def __init__(self, *args, nhom, nguoi_tao, **kwargs):
        """Giới hạn người trả trong nhóm và tạo 2 ô (chọn, giá trị) cho mỗi thành viên."""
        super().__init__(*args, **kwargs)
        self.nhom = nhom
        self.nguoi_tao = nguoi_tao
        self.cac_thanh_vien = list(nhom.thanh_vien.all())

        self.fields["nguoi_tra"].queryset = nhom.thanh_vien.all()
        self.fields["nguoi_tra"].empty_label = None
        self.initial["nguoi_tra"] = nguoi_tao.pk

        for tv in self.cac_thanh_vien:
            self.fields[f"chon_{tv.pk}"] = forms.BooleanField(required=False, initial=True)
            self.fields[f"gia_tri_{tv.pk}"] = forms.CharField(
                required=False, widget=forms.TextInput(attrs={"class": "o-gia-tri"})
            )

    def cac_dong_chia(self):
        """Dùng trong template: mỗi thành viên một dòng (thành viên, ô chọn, ô nhập)."""
        return [(tv, self[f"chon_{tv.pk}"], self[f"gia_tri_{tv.pk}"]) for tv in self.cac_thanh_vien]

    def clean(self):
        """Gom dữ liệu của những người được chọn rồi tính ra phần của từng người."""
        du_lieu = super().clean()
        tong_tien = du_lieu.get("tong_tien")
        kieu_chia = du_lieu.get("kieu_chia")
        if not tong_tien or not kieu_chia:
            return du_lieu  # lỗi đã được báo ở từng ô

        du_lieu_nhap = {}
        for tv in self.cac_thanh_vien:
            if du_lieu.get(f"chon_{tv.pk}"):
                du_lieu_nhap[tv] = du_lieu.get(f"gia_tri_{tv.pk}", "")
        if not du_lieu_nhap:
            raise forms.ValidationError("Hãy chọn ít nhất một người tham gia.")

        try:
            self.ket_qua_chia = tao_cach_chia(kieu_chia, tong_tien).chia(du_lieu_nhap)
        except LoiChiaTien as loi:
            raise forms.ValidationError(str(loi))
        return du_lieu

    def save(self):
        """Lưu khoản chi và các phần chia trong cùng một giao dịch CSDL."""
        with transaction.atomic():
            khoan_chi = super().save(commit=False)
            khoan_chi.nhom = self.nhom
            khoan_chi.nguoi_tao = self.nguoi_tao
            khoan_chi.save()
            PhanChia.objects.bulk_create([
                PhanChia(khoan_chi=khoan_chi, nguoi_dung=nguoi, so_tien=so_tien)
                for nguoi, so_tien in self.ket_qua_chia.items()
                if so_tien > 0
            ])
        return khoan_chi

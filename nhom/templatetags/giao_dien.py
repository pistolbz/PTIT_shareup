"""Các bộ lọc (filter) dùng trong template: {% load giao_dien %}"""
from django import forms, template
from django.utils import timezone

from nhom.tien_te import dinh_dang_tien

register = template.Library()


@register.filter
def thoi_gian_truoc(thoi_diem):
    """{{ thong_bao.ngay_tao|thoi_gian_truoc }} -> 'vừa xong', '5 phút trước', '2 ngày trước'..."""
    so_giay = (timezone.now() - thoi_diem).total_seconds()
    if so_giay < 60:
        return "vừa xong"
    if so_giay < 3600:
        return f"{int(so_giay // 60)} phút trước"
    if so_giay < 86400:
        return f"{int(so_giay // 3600)} giờ trước"
    if so_giay < 7 * 86400:
        return f"{int(so_giay // 86400)} ngày trước"
    return timezone.localtime(thoi_diem).strftime("%d/%m/%Y")


@register.filter
def tien(so_tien):
    """{{ -150000|tien }} -> '150.000 đ' (luôn hiện số dương, dấu thể hiện bằng màu/chữ)."""
    return dinh_dang_tien(abs(so_tien or 0))


@register.filter
def tien_co_dau(so_tien):
    """{{ -150000|tien_co_dau }} -> '−150.000 đ'"""
    if not so_tien:
        return dinh_dang_tien(0)
    dau = "+" if so_tien > 0 else "−"
    return dau + dinh_dang_tien(abs(so_tien))


@register.filter
def kieu_bootstrap(truong):
    """Gắn class CSS của Bootstrap cho ô nhập: {{ form.ten|kieu_bootstrap }}"""
    widget = truong.field.widget
    if isinstance(widget, forms.CheckboxInput):
        lop = "form-check-input"
    elif isinstance(widget, forms.Select):
        lop = "form-select"
    else:
        lop = "form-control"
    if truong.errors:
        lop += " is-invalid"
    lop_co_san = widget.attrs.get("class", "")
    return truong.as_widget(attrs={"class": f"{lop_co_san} {lop}".strip()})

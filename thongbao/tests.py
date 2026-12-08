"""Kiểm thử app thongbao: gửi, đếm và mở thông báo."""
from django.test import TestCase
from django.urls import reverse

from taikhoan.models import NguoiDung

from .models import ThongBao


class ThongBaoTest(TestCase):
    """Kiểm tra việc gửi, đếm và mở thông báo."""

    def setUp(self):
        """Tạo hai người dùng an và binh."""
        self.an = NguoiDung.objects.create_user(username="an", password="MatKhauTest123")
        self.binh = NguoiDung.objects.create_user(username="binh", password="MatKhauTest123")

    def test_gui_bo_qua_nguoi_gui(self):
        """Người gây ra hành động không nhận thông báo của chính mình."""
        ThongBao.gui([self.an, self.binh], loai=ThongBao.Loai.KHOAN_CHI, noi_dung="Có khoản chi mới", nguoi_gui=self.an)
        self.assertFalse(ThongBao.objects.filter(nguoi_nhan=self.an).exists())
        self.assertTrue(ThongBao.objects.filter(nguoi_nhan=self.binh).exists())

    def test_dem_chua_doc_va_mo_thong_bao(self):
        """API đếm trả về 1; mở thông báo xong thì còn 0 chưa đọc."""
        ThongBao.gui([self.binh], loai=ThongBao.Loai.KHOAN_CHI, noi_dung="Có khoản chi mới", duong_dan="/")
        self.client.force_login(self.binh)
        self.assertEqual(self.client.get(reverse("dem_thong_bao")).json()["so_chua_doc"], 1)

        thong_bao = ThongBao.objects.get()
        self.client.get(reverse("mo_thong_bao", args=[thong_bao.pk]))
        thong_bao.refresh_from_db()
        self.assertTrue(thong_bao.da_doc)
        self.assertEqual(self.client.get(reverse("dem_thong_bao")).json()["so_chua_doc"], 0)

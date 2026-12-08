"""Kiểm thử app taikhoan: khóa tài khoản và tạo link VietQR."""
from datetime import timedelta

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import NguoiDung
from .vietqr import VietQR

MAT_KHAU_DUNG = "MatKhauDung123"


class KhoaTaiKhoanTest(TestCase):
    """Kiểm tra việc khóa tài khoản khi nhập sai mật khẩu nhiều lần."""

    def setUp(self):
        """Tạo tài khoản an để thử đăng nhập."""
        self.nguoi_dung = NguoiDung.objects.create_user(username="an", password=MAT_KHAU_DUNG)

    def dang_nhap(self, mat_khau):
        """Gửi form đăng nhập của tài khoản an với mật khẩu cho trước."""
        return self.client.post(reverse("dang_nhap"), {"ten_dang_nhap": "an", "mat_khau": mat_khau})

    def test_sai_5_lan_thi_bi_khoa(self):
        """Sai 5 lần thì bị khóa; lúc đó nhập đúng mật khẩu vẫn bị chặn."""
        for _ in range(5):
            self.dang_nhap("sai")
        self.nguoi_dung.refresh_from_db()
        self.assertTrue(self.nguoi_dung.dang_bi_khoa())

        phan_hoi = self.dang_nhap(MAT_KHAU_DUNG)  # đúng mật khẩu vẫn bị chặn
        self.assertContains(phan_hoi, "tạm khóa")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_het_thoi_gian_khoa_thi_dang_nhap_duoc(self):
        """Hết thời gian khóa thì đăng nhập lại được bình thường."""
        for _ in range(5):
            self.dang_nhap("sai")
        NguoiDung.objects.filter(pk=self.nguoi_dung.pk).update(khoa_den=timezone.now() - timedelta(seconds=1))
        self.assertRedirects(self.dang_nhap(MAT_KHAU_DUNG), reverse("trang_chu"))

    def test_dang_nhap_dung_thi_dat_lai_bo_dem(self):
        """Sai 4 lần rồi nhập đúng: bộ đếm số lần sai trở về 0."""
        for _ in range(4):
            self.dang_nhap("sai")
        self.dang_nhap(MAT_KHAU_DUNG)
        self.nguoi_dung.refresh_from_db()
        self.assertEqual(self.nguoi_dung.so_lan_sai, 0)


class VietQRTest(SimpleTestCase):
    """Kiểm tra lớp VietQR (không cần CSDL, không gọi mạng)."""

    def test_tao_link_anh(self):
        """Link ảnh có đúng mã ngân hàng, số tài khoản, số tiền và nội dung đã bỏ dấu."""
        nguoi_nhan = NguoiDung(ma_ngan_hang="970436", so_tai_khoan="1023456789", ten_chu_tai_khoan="NGUYEN VAN AN")
        link = VietQR(nguoi_nhan).tao_link_anh(150_000, "Trả nợ")
        self.assertTrue(link.startswith("https://img.vietqr.io/image/970436-1023456789-compact2.png?"))
        self.assertIn("amount=150000", link)
        self.assertIn("addInfo=Tra+no", link)

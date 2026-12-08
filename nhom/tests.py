"""Kiểm thử app nhom: đọc số tiền, chia tiền, công nợ và các chức năng trong nhóm."""
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from taikhoan.models import NguoiDung
from thongbao.models import ThongBao

from .chia_tien import ChiaDeu, ChiaTheoPhan, ChiaTheoSoTien, LoiChiaTien
from .cong_no import CongNoNhom
from .models import KhoanChi, Nhom, PhanChia, ThanhToan
from .tien_te import doc_so_tien


def tao_nguoi_dung(ten):
    """Tạo nhanh một người dùng để dùng trong test."""
    return NguoiDung.objects.create_user(username=ten, password="MatKhauTest123", ho_ten=ten.title())


class DocSoTienTest(SimpleTestCase):
    """Kiểm tra hàm doc_so_tien()."""

    def test_cac_cach_go(self):
        """Các cách gõ hợp lệ đều đọc ra đúng số tiền."""
        cac_vi_du = {
            "150000": 150_000, "150.000": 150_000, "150,000": 150_000, "150k": 150_000,
            "1tr5": 1_500_000, "1.5tr": 1_500_000, "1tr250": 1_250_000, "2m": 2_000_000,
            "120.000đ": 120_000, " 50 K ": 50_000,
        }
        for chuoi, mong_doi in cac_vi_du.items():
            with self.subTest(chuoi=chuoi):
                self.assertEqual(doc_so_tien(chuoi), mong_doi)

    def test_go_sai(self):
        """Chuỗi rỗng hoặc sai định dạng thì báo ValueError."""
        for chuoi in ["", "abc", "1tr5k"]:
            with self.subTest(chuoi=chuoi), self.assertRaises(ValueError):
                doc_so_tien(chuoi)


class CachChiaTest(SimpleTestCase):
    """Kiểm tra từng lớp con của CachChia (dùng chuỗi tên thay cho người dùng cho gọn)."""

    def test_chia_deu_con_tien_le(self):
        """100.000 đ chia 3: người đầu tiên nhận thêm 1 đồng lẻ."""
        ket_qua = ChiaDeu(100_000).chia({"An": "", "Bình": "", "Chi": ""})
        self.assertEqual(ket_qua, {"An": 33_334, "Bình": 33_333, "Chi": 33_333})

    def test_chia_theo_so_tien(self):
        """Số tiền từng người được đọc đúng từ chuỗi gõ tắt."""
        ket_qua = ChiaTheoSoTien(300_000).chia({"An": "100k", "Bình": "200.000"})
        self.assertEqual(ket_qua, {"An": 100_000, "Bình": 200_000})

    def test_chia_theo_so_tien_khong_khop_tong(self):
        """Các phần cộng lại khác tổng tiền thì báo LoiChiaTien."""
        with self.assertRaises(LoiChiaTien):
            ChiaTheoSoTien(300_000).chia({"An": "100k", "Bình": "100k"})

    def test_chia_theo_phan(self):
        """Chia theo tỉ lệ 2:1:1, người có 0 phần không có trong kết quả."""
        ket_qua = ChiaTheoPhan(400_000).chia({"An": "2", "Bình": "1", "Chi": "1", "Dũng": "0"})
        self.assertEqual(ket_qua, {"An": 200_000, "Bình": 100_000, "Chi": 100_000})

    def test_tong_cac_phan_luon_bang_tong_tien(self):
        """Dù chia không hết, tổng các phần vẫn đúng bằng tổng tiền."""
        for cach_chia in [ChiaDeu(100_001), ChiaTheoPhan(100_001)]:
            ket_qua = cach_chia.chia({"An": "1", "Bình": "1", "Chi": "1"})
            self.assertEqual(sum(ket_qua.values()), 100_001)


class NhomCoSanTest(TestCase):
    """Lớp cha cho các test cần sẵn một nhóm 3 người: An (trưởng nhóm), Bình, Chi."""

    def setUp(self):
        """Tạo 3 người dùng và nhóm Phòng 302."""
        self.an = tao_nguoi_dung("an")
        self.binh = tao_nguoi_dung("binh")
        self.chi = tao_nguoi_dung("chi")
        self.nhom = Nhom.objects.create(ten="Phòng 302", truong_nhom=self.an)
        for nguoi in [self.an, self.binh, self.chi]:
            self.nhom.them_thanh_vien(nguoi)

    def them_khoan_chi(self, nguoi_tra, tong_tien, cac_phan):
        """Tạo khoản chi với các phần chia cho sẵn: cac_phan = {người: số tiền}."""
        khoan_chi = KhoanChi.objects.create(
            nhom=self.nhom, ten="Khoản chi thử", tong_tien=tong_tien, nguoi_tra=nguoi_tra, nguoi_tao=nguoi_tra
        )
        for nguoi, so_tien in cac_phan.items():
            PhanChia.objects.create(khoan_chi=khoan_chi, nguoi_dung=nguoi, so_tien=so_tien)
        return khoan_chi


class CongNoTest(NhomCoSanTest):
    """Kiểm tra lớp CongNoNhom: số dư và gợi ý trả nợ."""

    def test_so_du_va_goi_y(self):
        """An trả 300k chia đều cho 3 người: Bình và Chi mỗi người nợ An 100k."""
        self.them_khoan_chi(self.an, 300_000, {self.an: 100_000, self.binh: 100_000, self.chi: 100_000})
        cong_no = CongNoNhom(self.nhom)
        self.assertEqual(cong_no.so_du_cua(self.an), 200_000)
        self.assertEqual(cong_no.so_du_cua(self.binh), -100_000)
        cac_goi_y = [(g.nguoi_tra, g.nguoi_nhan, g.so_tien) for g in cong_no.goi_y_thanh_toan()]
        self.assertCountEqual(cac_goi_y, [(self.binh, self.an, 100_000), (self.chi, self.an, 100_000)])

    def test_gop_no_giam_so_lan_chuyen(self):
        """Bình nợ An, Chi nợ Bình: gợi ý gộp thành một lần Chi trả thẳng cho An."""
        self.them_khoan_chi(self.an, 100_000, {self.binh: 100_000})   # Bình nợ An
        self.them_khoan_chi(self.binh, 100_000, {self.chi: 100_000})  # Chi nợ Bình
        cong_no = CongNoNhom(self.nhom)
        cac_goi_y = cong_no.goi_y_thanh_toan()
        # Trả riêng: 2 lần. Gộp nợ: Chi trả thẳng cho An, chỉ 1 lần.
        self.assertEqual(cong_no.so_lan_neu_tra_rieng, 2)
        self.assertEqual(len(cac_goi_y), 1)
        self.assertEqual((cac_goi_y[0].nguoi_tra, cac_goi_y[0].nguoi_nhan), (self.chi, self.an))

    def test_chi_tinh_thanh_toan_da_xac_nhan(self):
        """Thanh toán chỉ được trừ vào nợ sau khi người nhận xác nhận."""
        self.them_khoan_chi(self.an, 200_000, {self.an: 100_000, self.binh: 100_000})
        thanh_toan = ThanhToan.objects.create(nhom=self.nhom, nguoi_tra=self.binh, nguoi_nhan=self.an, so_tien=100_000)
        self.assertEqual(CongNoNhom(self.nhom).so_du_cua(self.binh), -100_000)  # chưa xác nhận
        thanh_toan.xac_nhan()
        self.assertEqual(CongNoNhom(self.nhom).so_du_cua(self.binh), 0)


class ChucNangNhomTest(NhomCoSanTest):
    """Kiểm tra các chức năng trong nhóm qua trình khách giả lập (self.client)."""

    def test_cac_trang_mo_duoc(self):
        """Thành viên mở được mọi trang chính (mã trả về 200)."""
        khoan_chi = self.them_khoan_chi(self.an, 200_000, {self.an: 100_000, self.binh: 100_000})
        self.client.force_login(self.binh)
        cac_dia_chi = [
            reverse("trang_chu"), reverse("tao_nhom"), reverse("tham_gia_nhom"), reverse("ho_so"),
            reverse("danh_sach_thong_bao"), reverse("chi_tiet_nhom", args=[self.nhom.pk]),
            reverse("them_khoan_chi", args=[self.nhom.pk]),
            reverse("chi_tiet_khoan_chi", args=[self.nhom.pk, khoan_chi.pk]),
            reverse("tra_tien", args=[self.nhom.pk, self.an.pk]),
            reverse("xuat_excel", args=[self.nhom.pk]),
        ]
        for dia_chi in cac_dia_chi:
            with self.subTest(dia_chi=dia_chi):
                self.assertEqual(self.client.get(dia_chi).status_code, 200)

    def test_them_khoan_chi_va_bao_cho_nhom(self):
        """Gửi form thêm khoản chi: lưu đủ 3 phần chia và báo cho thành viên khác."""
        self.client.force_login(self.an)
        phan_hoi = self.client.post(reverse("them_khoan_chi", args=[self.nhom.pk]), {
            "ten": "Tiền điện", "tong_tien": "300k", "ngay_chi": "2026-11-01",
            "nguoi_tra": self.an.pk, "danh_muc": "nha_o", "kieu_chia": "deu",
            f"chon_{self.an.pk}": "on", f"chon_{self.binh.pk}": "on", f"chon_{self.chi.pk}": "on",
        })
        self.assertEqual(phan_hoi.status_code, 302)
        khoan_chi = KhoanChi.objects.get()
        self.assertEqual(khoan_chi.tong_tien, 300_000)
        self.assertEqual(khoan_chi.cac_phan.count(), 3)
        self.assertEqual(ThongBao.objects.filter(nguoi_nhan=self.binh).count(), 1)
        self.assertFalse(ThongBao.objects.filter(nguoi_nhan=self.an).exists())  # không tự báo cho mình

    def test_nguoi_ngoai_nhom_bi_chan(self):
        """Người không thuộc nhóm mở trang nhóm thì nhận lỗi 403."""
        self.client.force_login(tao_nguoi_dung("nguoila"))
        phan_hoi = self.client.get(reverse("chi_tiet_nhom", args=[self.nhom.pk]))
        self.assertEqual(phan_hoi.status_code, 403)

    def test_chi_truong_nhom_duoc_them_thanh_vien(self):
        """Thành viên thường bị chặn (403), trưởng nhóm thêm được."""
        dung = tao_nguoi_dung("dung")
        dia_chi = reverse("them_thanh_vien", args=[self.nhom.pk])

        self.client.force_login(self.binh)
        self.assertEqual(self.client.post(dia_chi, {"ten_dang_nhap": "dung"}).status_code, 403)

        self.client.force_login(self.an)
        self.client.post(dia_chi, {"ten_dang_nhap": "dung"})
        self.assertTrue(self.nhom.co_thanh_vien(dung))

    def test_tham_gia_bang_ma_nhom(self):
        """Nhập mã nhóm bằng chữ thường vẫn tham gia được."""
        dung = tao_nguoi_dung("dung")
        self.client.force_login(dung)
        self.client.post(reverse("tham_gia_nhom"), {"ma_nhom": self.nhom.ma_nhom.lower()})
        self.assertTrue(self.nhom.co_thanh_vien(dung))

    def test_bao_da_tra_roi_nguoi_nhan_xac_nhan(self):
        """Bình báo đã trả, An xác nhận thì Bình hết nợ."""
        self.them_khoan_chi(self.an, 200_000, {self.an: 100_000, self.binh: 100_000})
        dia_chi_tra = reverse("tra_tien", args=[self.nhom.pk, self.an.pk])

        self.client.force_login(self.binh)
        self.client.post(dia_chi_tra)
        self.client.post(dia_chi_tra)  # bấm 2 lần cũng chỉ tạo 1 thanh toán
        thanh_toan = ThanhToan.objects.get()
        self.assertEqual(thanh_toan.trang_thai, ThanhToan.TrangThai.CHO_XAC_NHAN)

        self.client.force_login(self.an)
        self.client.post(reverse("xac_nhan_thanh_toan", args=[self.nhom.pk, thanh_toan.pk]))
        thanh_toan.refresh_from_db()
        self.assertEqual(thanh_toan.trang_thai, ThanhToan.TrangThai.DA_XAC_NHAN)
        self.assertEqual(CongNoNhom(self.nhom).so_du_cua(self.binh), 0)

    def test_nhac_no_toi_da_1_lan_moi_gio(self):
        """Nhắc hai lần liên tiếp chỉ tạo một thông báo nhắc nợ."""
        self.them_khoan_chi(self.an, 200_000, {self.an: 100_000, self.binh: 100_000})
        self.client.force_login(self.an)
        dia_chi = reverse("nhac_no", args=[self.nhom.pk, self.binh.pk])
        self.client.post(dia_chi)
        self.client.post(dia_chi)
        self.assertEqual(ThongBao.objects.filter(loai=ThongBao.Loai.NHAC_NO).count(), 1)

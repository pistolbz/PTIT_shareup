"""Các model của app nhom: nhóm, thành viên, khoản chi, phần chia, thanh toán."""
import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Nhom(models.Model):
    """Một nhóm chi tiêu: phòng trọ, chuyến du lịch, câu lạc bộ..."""

    KY_TU_MA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    DO_DAI_MA = 6

    ten = models.CharField("Tên nhóm", max_length=100)
    mo_ta = models.CharField("Mô tả", max_length=255, blank=True)
    ma_nhom = models.CharField("Mã nhóm", max_length=6, unique=True, editable=False)
    truong_nhom = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="nhom_lam_truong"
    )
    thanh_vien = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="ThanhVien", related_name="cac_nhom"
    )
    ngay_tao = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "nhóm"
        verbose_name_plural = "nhóm"
        ordering = ["-ngay_tao"]

    def __str__(self):
        """Hiển thị nhóm bằng tên nhóm."""
        return self.ten

    def get_absolute_url(self):
        """Địa chỉ trang chi tiết của nhóm."""
        return reverse("chi_tiet_nhom", args=[self.pk])

    def save(self, *args, **kwargs):
        """Lần lưu đầu tiên thì tự sinh mã nhóm."""
        if not self.ma_nhom:
            self.ma_nhom = self.tao_ma_nhom()
        super().save(*args, **kwargs)

    @classmethod
    def tao_ma_nhom(cls):
        """Sinh mã ngẫu nhiên 6 ký tự, không trùng với nhóm nào khác."""
        while True:
            ma = "".join(secrets.choice(cls.KY_TU_MA) for _ in range(cls.DO_DAI_MA))
            if not cls.objects.filter(ma_nhom=ma).exists():
                return ma

    def co_thanh_vien(self, nguoi_dung):
        """Người này có phải thành viên của nhóm không."""
        return self.thanh_vien.filter(pk=nguoi_dung.pk).exists()

    def la_truong_nhom(self, nguoi_dung):
        """Người này có phải trưởng nhóm không."""
        return self.truong_nhom_id == nguoi_dung.pk

    def them_thanh_vien(self, nguoi_dung):
        """Thêm người vào nhóm (đã là thành viên thì không thêm lần nữa)."""
        ThanhVien.objects.get_or_create(nhom=self, nguoi_dung=nguoi_dung)

    def thong_ke_theo_danh_muc(self):
        """Tổng tiền từng danh mục, xếp từ nhiều đến ít, kèm phần trăm."""
        tong_theo_danh_muc = {}
        for khoan in self.cac_khoan_chi.all():
            tong_theo_danh_muc[khoan.danh_muc] = tong_theo_danh_muc.get(khoan.danh_muc, 0) + khoan.tong_tien

        tong_cong = sum(tong_theo_danh_muc.values())
        ket_qua = []
        for danh_muc, so_tien in tong_theo_danh_muc.items():
            ket_qua.append({
                "ten": KhoanChi.DanhMuc(danh_muc).label,
                "bieu_tuong": KhoanChi.BIEU_TUONG[danh_muc],
                "so_tien": so_tien,
                "phan_tram": round(so_tien * 100 / tong_cong),
            })
        ket_qua.sort(key=lambda dong: dong["so_tien"], reverse=True)
        return ket_qua


class ThanhVien(models.Model):
    """Bảng trung gian giữa Nhóm và Người dùng: ai ở nhóm nào, vào từ khi nào."""

    nhom = models.ForeignKey(Nhom, on_delete=models.CASCADE)
    nguoi_dung = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    ngay_tham_gia = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "thành viên"
        verbose_name_plural = "thành viên"
        constraints = [
            models.UniqueConstraint(fields=["nhom", "nguoi_dung"], name="moi_nguoi_vao_nhom_mot_lan"),
        ]


class KhoanChi(models.Model):
    """Một khoản chi chung: ai trả, bao nhiêu tiền, chia cho ai."""

    class DanhMuc(models.TextChoices):
        """Các danh mục chi tiêu (giá trị lưu trong CSDL, tên hiển thị)."""

        AN_UONG = "an_uong", "Ăn uống"
        DI_LAI = "di_lai", "Đi lại"
        NHA_O = "nha_o", "Nhà ở, điện nước"
        MUA_SAM = "mua_sam", "Mua sắm"
        GIAI_TRI = "giai_tri", "Giải trí"
        KHAC = "khac", "Khác"

    class KieuChia(models.TextChoices):
        """Ba cách chia tiền, ứng với ba lớp con của CachChia."""

        DEU = "deu", "Chia đều"
        SO_TIEN = "so_tien", "Theo số tiền"
        PHAN = "phan", "Theo phần"

    BIEU_TUONG = {
        "an_uong": "🍜", "di_lai": "🚕", "nha_o": "🏠",
        "mua_sam": "🛒", "giai_tri": "🎉", "khac": "📌",
    }

    nhom = models.ForeignKey(Nhom, on_delete=models.CASCADE, related_name="cac_khoan_chi")
    ten = models.CharField("Nội dung", max_length=150)
    tong_tien = models.PositiveBigIntegerField("Tổng tiền")
    ngay_chi = models.DateField("Ngày chi", default=timezone.localdate)
    nguoi_tra = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="khoan_chi_da_tra", verbose_name="Người trả",
    )
    nguoi_tao = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="khoan_chi_da_tao"
    )
    danh_muc = models.CharField("Danh mục", max_length=20, choices=DanhMuc.choices, default=DanhMuc.AN_UONG)
    kieu_chia = models.CharField("Cách chia", max_length=20, choices=KieuChia.choices, default=KieuChia.DEU)
    ngay_tao = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "khoản chi"
        verbose_name_plural = "khoản chi"
        ordering = ["-ngay_chi", "-ngay_tao"]

    def __str__(self):
        """Hiển thị khoản chi bằng nội dung khoản chi."""
        return self.ten

    def bieu_tuong(self):
        """Biểu tượng (emoji) của danh mục."""
        return self.BIEU_TUONG.get(self.danh_muc, "📌")

    def phan_cua(self, nguoi_dung):
        """Số tiền người này phải chịu trong khoản chi (0 nếu không tham gia)."""
        for phan in self.cac_phan.all():
            if phan.nguoi_dung_id == nguoi_dung.pk:
                return phan.so_tien
        return 0

    def co_the_xoa(self, nguoi_dung):
        """Chỉ người tạo khoản chi hoặc trưởng nhóm được xóa."""
        return nguoi_dung.pk == self.nguoi_tao_id or self.nhom.la_truong_nhom(nguoi_dung)


class PhanChia(models.Model):
    """Số tiền một người phải chịu trong một khoản chi."""

    khoan_chi = models.ForeignKey(KhoanChi, on_delete=models.CASCADE, related_name="cac_phan")
    nguoi_dung = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    so_tien = models.PositiveBigIntegerField()

    class Meta:
        verbose_name = "phần chia"
        verbose_name_plural = "phần chia"


class ThanhToan(models.Model):
    """Một lần trả nợ giữa hai thành viên.

    Người trả bấm "Tôi đã trả" -> trạng thái Chờ xác nhận.
    Chỉ khi người nhận xác nhận thì khoản trả mới được trừ vào công nợ.
    """

    class TrangThai(models.TextChoices):
        """Ba trạng thái của một lần trả nợ."""

        CHO_XAC_NHAN = "cho_xac_nhan", "Chờ xác nhận"
        DA_XAC_NHAN = "da_xac_nhan", "Đã xác nhận"
        TU_CHOI = "tu_choi", "Bị từ chối"

    nhom = models.ForeignKey(Nhom, on_delete=models.CASCADE, related_name="cac_thanh_toan")
    nguoi_tra = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="thanh_toan_da_tra"
    )
    nguoi_nhan = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="thanh_toan_duoc_nhan"
    )
    so_tien = models.PositiveBigIntegerField()
    trang_thai = models.CharField(max_length=20, choices=TrangThai.choices, default=TrangThai.CHO_XAC_NHAN)
    ngay_tao = models.DateTimeField(auto_now_add=True)
    ngay_xac_nhan = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "thanh toán"
        verbose_name_plural = "thanh toán"
        ordering = ["-ngay_tao"]

    def xac_nhan(self):
        """Người nhận xác nhận đã nhận tiền: đổi trạng thái và ghi thời điểm xác nhận."""
        self.trang_thai = self.TrangThai.DA_XAC_NHAN
        self.ngay_xac_nhan = timezone.now()
        self.save()

    def tu_choi(self):
        """Người nhận báo chưa nhận được tiền: khoản nợ giữ nguyên."""
        self.trang_thai = self.TrangThai.TU_CHOI
        self.save()

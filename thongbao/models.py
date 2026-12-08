"""Model thông báo của ShareUp."""
from django.conf import settings
from django.db import models


class ThongBao(models.Model):
    """Thông báo gửi tới một người khi trong nhóm có giao dịch mới."""

    class Loai(models.TextChoices):
        """Bốn loại thông báo, ứng với bốn loại sự kiện trong nhóm."""

        KHOAN_CHI = "khoan_chi", "Khoản chi"
        THANH_TOAN = "thanh_toan", "Thanh toán"
        THANH_VIEN = "thanh_vien", "Thành viên"
        NHAC_NO = "nhac_no", "Nhắc nợ"

    BIEU_TUONG = {  # tên icon của Bootstrap Icons
        "khoan_chi": "bi-receipt",
        "thanh_toan": "bi-cash-coin",
        "thanh_vien": "bi-people",
        "nhac_no": "bi-alarm",
    }

    nguoi_nhan = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cac_thong_bao"
    )
    nguoi_gui = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    nhom = models.ForeignKey("nhom.Nhom", on_delete=models.CASCADE, null=True, blank=True)
    loai = models.CharField(max_length=20, choices=Loai.choices)
    noi_dung = models.CharField(max_length=255)
    duong_dan = models.CharField(max_length=255, blank=True)
    da_doc = models.BooleanField(default=False)
    ngay_tao = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "thông báo"
        verbose_name_plural = "thông báo"
        ordering = ["-ngay_tao"]

    def __str__(self):
        """Hiển thị thông báo bằng nội dung của nó."""
        return self.noi_dung

    def bieu_tuong(self):
        """Tên biểu tượng Bootstrap Icons ứng với loại thông báo."""
        return self.BIEU_TUONG.get(self.loai, "bi-bell")

    @classmethod
    def gui(cls, cac_nguoi_nhan, loai, noi_dung, nhom=None, nguoi_gui=None, duong_dan=""):
        """Gửi cùng một thông báo cho nhiều người.

        Bỏ qua chính người gây ra hành động (không tự báo cho mình).
        """
        cac_thong_bao = []
        for nguoi in cac_nguoi_nhan:
            if nguoi_gui is not None and nguoi.pk == nguoi_gui.pk:
                continue
            cac_thong_bao.append(cls(
                nguoi_nhan=nguoi, nguoi_gui=nguoi_gui, nhom=nhom,
                loai=loai, noi_dung=noi_dung, duong_dan=duong_dan,
            ))
        cls.objects.bulk_create(cac_thong_bao)

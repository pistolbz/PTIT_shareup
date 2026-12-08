from django.apps import AppConfig


class TaikhoanConfig(AppConfig):
    """Cấu hình của app tài khoản, được Django nạp khi khởi động."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "taikhoan"
    verbose_name = "Tài khoản"

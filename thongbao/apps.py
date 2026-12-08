from django.apps import AppConfig


class ThongbaoConfig(AppConfig):
    """Cấu hình của app thông báo, được Django nạp khi khởi động."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "thongbao"
    verbose_name = "Thông báo"

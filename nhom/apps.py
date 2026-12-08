from django.apps import AppConfig


class NhomConfig(AppConfig):
    """Cấu hình của app nhóm chi tiêu, được Django nạp khi khởi động."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "nhom"
    verbose_name = "Nhóm chi tiêu"

"""Bộ xử lý ngữ cảnh (context processor) của app thongbao."""
def thong_bao(request):
    """Đưa số thông báo chưa đọc vào mọi template (hiện trên chuông ở thanh menu)."""
    if not request.user.is_authenticated:
        return {}
    return {"so_thong_bao_chua_doc": request.user.cac_thong_bao.filter(da_doc=False).count()}

"""Xuất dữ liệu chi tiêu của nhóm ra file Excel (.xlsx)."""
from openpyxl import Workbook
from openpyxl.styles import Font

from .cong_no import CongNoNhom

DINH_DANG_TIEN = "#,##0"


def tao_file_excel(nhom):
    """Tạo file Excel gồm 2 trang: danh sách khoản chi và bảng công nợ."""
    file_excel = Workbook()

    # Trang 1: khoản chi
    trang_khoan_chi = file_excel.active
    trang_khoan_chi.title = "Khoản chi"
    trang_khoan_chi.append(["Ngày chi", "Nội dung", "Danh mục", "Người trả", "Tổng tiền", "Chia cho"])
    cac_khoan_chi = nhom.cac_khoan_chi.select_related("nguoi_tra").prefetch_related("cac_phan__nguoi_dung")
    for khoan in cac_khoan_chi:
        chia_cho = ", ".join(f"{phan.nguoi_dung}: {phan.so_tien:,}" for phan in khoan.cac_phan.all())
        trang_khoan_chi.append([
            khoan.ngay_chi, khoan.ten, khoan.get_danh_muc_display(),
            str(khoan.nguoi_tra), khoan.tong_tien, chia_cho,
        ])

    # Trang 2: công nợ
    trang_cong_no = file_excel.create_sheet("Công nợ")
    trang_cong_no.append(["Thành viên", "Đã chi", "Phải chịu", "Số dư (+ được nhận, - cần trả)"])
    for dong in CongNoNhom(nhom).bang_so_du():
        trang_cong_no.append([str(dong["thanh_vien"]), dong["da_chi"], dong["phai_chiu"], dong["so_du"]])

    trang_tri(trang_khoan_chi, cot_tien=["E"], do_rong=[12, 30, 18, 20, 14, 60])
    trang_tri(trang_cong_no, cot_tien=["B", "C", "D"], do_rong=[24, 14, 14, 30])
    for o in trang_khoan_chi["A"][1:]:
        o.number_format = "DD/MM/YYYY"
    return file_excel


def trang_tri(trang, cot_tien, do_rong):
    """In đậm dòng tiêu đề, chỉnh độ rộng cột và định dạng cột tiền."""
    for o in trang[1]:
        o.font = Font(bold=True)
    for thu_tu, rong in enumerate(do_rong):
        trang.column_dimensions[chr(ord("A") + thu_tu)].width = rong
    for cot in cot_tien:
        for o in trang[cot][1:]:
            o.number_format = DINH_DANG_TIEN

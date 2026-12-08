"""Đọc và hiển thị số tiền theo thói quen của người Việt."""
import re

HE_SO_DON_VI = {"k": 1_000, "n": 1_000, "tr": 1_000_000, "m": 1_000_000}

# Số + đơn vị + phần lẻ phía sau, vd: "150k", "1.5tr", "1tr5", "2m"
MAU_CO_DON_VI = re.compile(r"^(\d+(?:[.,]\d+)?)(k|n|tr|m)(\d*)$")


def doc_so_tien(chuoi):
    """Đổi chuỗi người dùng gõ thành số tiền (đồng).

    '150000', '150.000', '150k', '1tr5', '1.5tr', '2m', '120.000đ' đều đọc được.
    Gõ sai thì báo lỗi ValueError.
    """
    chuoi = str(chuoi).strip().lower().replace(" ", "")
    chuoi = re.sub(r"(vnđ|vnd|đ)$", "", chuoi)
    if not chuoi:
        raise ValueError("Chưa nhập số tiền.")

    khop = MAU_CO_DON_VI.match(chuoi)
    if khop:
        phan_so, don_vi, phan_le = khop.groups()
        he_so = HE_SO_DON_VI[don_vi]
        so_tien = float(phan_so.replace(",", ".")) * he_so
        if phan_le:  # "1tr5" nghĩa là 1 triệu + 5/10 triệu
            so_tien += int(phan_le) * he_so / 10 ** len(phan_le)
        return round(so_tien)

    chi_co_so = chuoi.replace(".", "").replace(",", "")
    if not chi_co_so.isdigit():
        raise ValueError(f"Không đọc được số tiền '{chuoi}'.")
    return int(chi_co_so)


def dinh_dang_tien(so_tien):
    """150000 -> '150.000 đ' (dấu cách không ngắt dòng để chữ đ không bị rớt dòng)."""
    return f"{so_tien:,}".replace(",", ".") + " đ"

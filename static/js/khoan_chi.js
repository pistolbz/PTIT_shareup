// Trang thêm khoản chi: ẩn/hiện ô nhập theo cách chia và xem trước số tiền mỗi người.
// Việc kiểm tra chính thức vẫn do máy chủ (Python) làm, đây chỉ để người dùng thấy ngay.
(function () {
  const form = document.getElementById("form-khoan-chi");
  if (!form) return;

  const oTongTien = form.querySelector("[name=tong_tien]");
  const xemTruocTong = document.getElementById("xem-truoc-tong");
  const giaiThich = document.getElementById("giai-thich-cach-chia");
  const tongKet = document.getElementById("tong-ket-chia");
  const cacDong = form.querySelectorAll(".dong-chia");

  const GIAI_THICH = {
    deu: "Chia đều cho những người được chọn.",
    so_tien: "Nhập số tiền của từng người (gõ tắt được, vd 50k). Cộng lại phải bằng tổng tiền.",
    phan: "Nhập số phần của từng người, vd người lớn 2 phần, trẻ em 1 phần.",
  };

  // Giống hàm doc_so_tien() bên Python: "50k" -> 50000, "1tr5" -> 1500000
  function docSoTien(chuoi) {
    chuoi = chuoi.trim().toLowerCase().replace(/\s/g, "").replace(/(vnđ|vnd|đ)$/, "");
    const khop = chuoi.match(/^(\d+(?:[.,]\d+)?)(k|n|tr|m)(\d*)$/);
    if (khop) {
      const heSo = { k: 1e3, n: 1e3, tr: 1e6, m: 1e6 }[khop[2]];
      let soTien = parseFloat(khop[1].replace(",", ".")) * heSo;
      if (khop[3]) soTien += (parseInt(khop[3]) * heSo) / Math.pow(10, khop[3].length);
      return Math.round(soTien);
    }
    const chiCoSo = chuoi.replace(/[.,]/g, "");
    return /^\d+$/.test(chiCoSo) ? parseInt(chiCoSo) : NaN;
  }

  function dinhDang(soTien) {
    return Math.round(soTien).toLocaleString("vi-VN") + " đ";
  }

  function capNhat() {
    const kieuChia = form.querySelector("[name=kieu_chia]:checked").value;
    const tongTien = docSoTien(oTongTien.value);
    xemTruocTong.textContent = isNaN(tongTien) ? "" : "= " + dinhDang(tongTien);
    giaiThich.textContent = GIAI_THICH[kieuChia];

    // Bước 1: tìm những người được chọn, cộng số tiền / số phần đã nhập
    let soNguoi = 0, tongDaNhap = 0, tongSoPhan = 0;
    cacDong.forEach(function (dong) {
      const duocChon = dong.querySelector("input[type=checkbox]").checked;
      const oNhap = dong.querySelector(".o-gia-tri");
      dong.classList.toggle("khong-chon", !duocChon);
      oNhap.classList.toggle("d-none", kieuChia === "deu" || !duocChon);
      oNhap.placeholder = kieuChia === "phan" ? "Số phần" : "Số tiền";
      if (!duocChon) return;
      soNguoi += 1;
      tongDaNhap += docSoTien(oNhap.value) || 0;
      tongSoPhan += parseInt(oNhap.value) || 0;
    });

    // Bước 2: hiện số tiền dự kiến của từng người
    cacDong.forEach(function (dong) {
      const duocChon = dong.querySelector("input[type=checkbox]").checked;
      const giaTri = dong.querySelector(".o-gia-tri").value;
      let phan = NaN;
      if (duocChon && kieuChia === "deu" && soNguoi) phan = tongTien / soNguoi;
      if (duocChon && kieuChia === "phan" && tongSoPhan) phan = (tongTien * (parseInt(giaTri) || 0)) / tongSoPhan;
      if (duocChon && kieuChia === "so_tien") phan = docSoTien(giaTri);
      dong.querySelector(".xem-truoc-phan").textContent = isNaN(phan) ? "" : dinhDang(phan);
    });

    // Bước 3: với cách chia theo số tiền, báo còn thiếu/thừa bao nhiêu
    tongKet.textContent = "";
    tongKet.className = "small mt-2";
    if (kieuChia === "so_tien" && !isNaN(tongTien)) {
      const conLai = tongTien - tongDaNhap;
      if (conLai === 0) {
        tongKet.textContent = "✓ Đã chia đủ " + dinhDang(tongTien);
        tongKet.classList.add("text-thu");
      } else {
        tongKet.textContent = (conLai > 0 ? "Còn thiếu " : "Thừa ") + dinhDang(Math.abs(conLai));
        tongKet.classList.add("text-no");
      }
    }
  }

  form.addEventListener("input", capNhat);
  form.addEventListener("change", capNhat);
  capNhat();
})();

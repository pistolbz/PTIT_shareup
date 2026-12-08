// Cứ 15 giây hỏi máy chủ một lần: có thông báo mới thì cập nhật chuông và hiện hộp thông báo.
(function () {
  const diaChiApi = document.body.dataset.apiThongBao;
  if (!diaChiApi) return; // chưa đăng nhập

  const CHU_KY = 15000;
  let idMoiNhatDaBiet = -1; // -1: chưa hỏi lần nào

  function capNhatHuyHieu(soChuaDoc) {
    document.querySelectorAll(".huy-hieu-thong-bao").forEach(function (huyHieu) {
      huyHieu.textContent = soChuaDoc > 9 ? "9+" : soChuaDoc;
      huyHieu.classList.toggle("d-none", soChuaDoc === 0);
    });
  }

  function hienHopThongBao(thongBao) {
    const hop = document.getElementById("toast-thong-bao");
    hop.querySelector(".ten-nhom").textContent = thongBao.ten_nhom;
    hop.querySelector(".noi-dung").textContent = thongBao.noi_dung;
    hop.querySelector(".noi-dung").href = thongBao.duong_dan;
    bootstrap.Toast.getOrCreateInstance(hop).show();
  }

  function kiemTraThongBao() {
    fetch(diaChiApi)
      .then(function (phanHoi) { return phanHoi.json(); })
      .then(function (duLieu) {
        capNhatHuyHieu(duLieu.so_chua_doc);
        const idMoi = duLieu.moi_nhat ? duLieu.moi_nhat.id : 0;
        // Lần hỏi đầu tiên chỉ ghi nhớ, không hiện (để khỏi báo lại cái cũ)
        if (idMoiNhatDaBiet !== -1 && idMoi > idMoiNhatDaBiet) {
          hienHopThongBao(duLieu.moi_nhat);
        }
        idMoiNhatDaBiet = Math.max(idMoiNhatDaBiet, idMoi);
      })
      .catch(function () { /* mất mạng thì bỏ qua, lần sau hỏi lại */ });
  }

  kiemTraThongBao();
  setInterval(kiemTraThongBao, CHU_KY);
})();

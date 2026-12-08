// Nút sao chép: <button data-sao-chep="nội dung cần sao chép">
document.addEventListener("click", function (suKien) {
  const nut = suKien.target.closest("[data-sao-chep]");
  if (!nut || nut.dataset.dangHien) return;
  saoChep(nut.dataset.saoChep);
  hienDaSaoChep(nut);
});

function saoChep(noiDung) {
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(noiDung);
    return;
  }
  // Mở trang bằng http://192.168... (thử trên điện thoại) thì trình duyệt
  // không cho dùng navigator.clipboard, nên dùng cách cũ với ô nhập tạm.
  const oTam = document.createElement("textarea");
  oTam.value = noiDung;
  document.body.appendChild(oTam);
  oTam.select();
  document.execCommand("copy");
  oTam.remove();
}

function hienDaSaoChep(nut) {
  const noiDungCu = nut.innerHTML;
  nut.dataset.dangHien = "1";
  nut.innerHTML = '<i class="bi bi-check2"></i> Đã chép';
  setTimeout(function () {
    nut.innerHTML = noiDungCu;
    delete nut.dataset.dangHien;
  }, 1500);
}

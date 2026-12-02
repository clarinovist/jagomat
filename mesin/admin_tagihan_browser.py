"""Skrip kecil berhash CSP untuk tombol "Salin kode tagihan" di Detail tagihan (P9-2).

Tombol menyalin teks `<code>` kode tagihan lewat `navigator.clipboard`. Bila API itu tidak ada atau menolak
(mis. konteks tidak aman), kode dipilih supaya bisa disalin manual dengan Ctrl+C / Cmd+C. Tanpa jaringan dan tanpa
penyimpanan. Hash CSP dihitung `admin_security.header_privat` dari isi skrip; halaman memasangnya lewat jalur
`skrip_tambahan`, jadi tidak ada `onclick` inline.
"""
from __future__ import annotations

ID_TOMBOL = "salin-kode-tagihan"
ID_KODE = "kode-tagihan"
ID_STATUS = "salin-kode-status"
_SKRIP = """\
(function(){
  var tombol = document.getElementById('%(tombol)s');
  var kode = document.getElementById('%(kode)s');
  var status = document.getElementById('%(status)s');
  if (!tombol || !kode) { return; }
  function kabar(teks) { if (status) { status.textContent = teks; } }
  function pilihKode() {
    if (!window.getSelection || !document.createRange) { return; }
    var rentang = document.createRange();
    rentang.selectNodeContents(kode);
    var pilihan = window.getSelection();
    pilihan.removeAllRanges();
    pilihan.addRange(rentang);
  }
  function gagal() {
    pilihKode();
    kabar('Browser tidak mengizinkan salin otomatis. Kode sudah dipilih; salin dengan Ctrl+C atau Cmd+C.');
  }
  tombol.addEventListener('click', function() {
    var teks = (kode.textContent || '').trim();
    if (!navigator.clipboard || !navigator.clipboard.writeText) { gagal(); return; }
    navigator.clipboard.writeText(teks).then(function() { kabar('Kode tagihan sudah disalin.'); }, gagal);
  });
})();
"""
SKRIP_SALIN_KODE = _SKRIP % {"tombol": ID_TOMBOL, "kode": ID_KODE, "status": ID_STATUS}

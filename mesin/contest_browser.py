"""Skrip peramban Latihan Lomba: penghitung mundur di bilah atas dan konfirmasi sebelum kumpul.

Server tetap satu-satunya penegak waktu (jawaban setelah batas ditolak, sesi ditutup di server);
skrip ini cuma menampilkan sisa waktu agar anak tahu kapan waktunya habis. Memakai selisih terbesar dari jam monoton (`performance.now`, berhenti saat perangkat tidur) dan
jam dinding (`Date.now`, terus maju; bila dimundurkan tidak menambah waktu). Jam dinding hanya
dipakai untuk selisih sejak halaman dimuat, bukan sebagai waktu mutlak.
Tanpa network, storage, atau autosave. Tanpa JS, halaman tetap benar: MM:SS statis dari server tampil.

`SKRIP_TIMER` hanya isi skrip; halaman membungkusnya sebagai `<script>` polos tanpa atribut
supaya `csp_tautan` menghash-nya.
"""
from __future__ import annotations

SKRIP_TIMER = """
(function () {
  var BATAS_MERAH = 180;
  var JEDA_MS = 500;
  try {
    var penanda = document.getElementById('timer');
    if (!penanda) { return; }
    var sisa = parseInt(penanda.getAttribute('data-sisa'), 10);
    var tujuan = penanda.getAttribute('data-hasil');
    if (isNaN(sisa) || !tujuan) { return; }
    var mulaiPerf = performance.now();
    var mulaiJam = Date.now();
    var sudahPindah = false;
    function dua(angka) { return (angka < 10 ? '0' : '') + angka; }
    function berlalu() { return Math.max(performance.now() - mulaiPerf, Date.now() - mulaiJam); }
    function tampilkan() {
      var detik = Math.ceil(sisa - berlalu() / 1000);
      if (detik <= 0) {
        if (!sudahPindah) { sudahPindah = true; location.replace(tujuan); }
        return;
      }
      penanda.textContent = dua(Math.floor(detik / 60)) + ':' + dua(detik % 60);
      if (detik <= BATAS_MERAH) { penanda.classList.add('merah'); }
    }
    tampilkan();
    setInterval(tampilkan, JEDA_MS);
    document.addEventListener('visibilitychange', tampilkan);
    window.addEventListener('pageshow', function (kejadian) {
      if (kejadian.persisted) { location.reload(); }
    });
  } catch (galat) {
    /* Penghitung hanya tambahan tampilan; server tetap menegakkan batas waktu. */
  }
})();
"""

# Konfirmasi sebelum "Selesai & kumpulkan": menyebut jumlah soal kosong. Soal yang sedang diketik dan belum tersimpan
# dihitung terisi bila isiannya angka yang sah (sama dengan aturan server). Tanpa JS, kumpul tetap berjalan langsung.
SKRIP_KUMPUL = r"""
(function () {
  var POLA_ANGKA = /^[0-9]{1,6}$/;
  try {
    var tombol = document.querySelectorAll('button[data-kosong]');
    for (var i = 0; i < tombol.length; i++) {
      tombol[i].addEventListener('click', function (kejadian) {
        var kosong = parseInt(this.getAttribute('data-kosong'), 10);
        var isian = document.getElementById('isi-jawaban');
        if (isian && isian.getAttribute('data-tersimpan') !== '1' && POLA_ANGKA.test(isian.value.replace(/\s/g, ''))) {
          kosong -= 1;
        }
        var pesan = kosong > 0
          ? 'Masih ada ' + kosong + ' soal kosong. Yakin mau dikumpulkan sekarang?'
          : 'Semua soal sudah kamu jawab. Yakin mau dikumpulkan sekarang?';
        if (!window.confirm(pesan)) { kejadian.preventDefault(); }
      });
    }
  } catch (galat) {
    /* Tanpa konfirmasi, kumpul tetap diterima server. */
  }
})();
"""

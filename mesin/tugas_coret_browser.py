"""Papan coret sesi tugas guru (Ruang Anak les 1c; kasus JS disetujui Pemilik P3, 29 Nov 2026).

Satu kanvas per soal. Coretan diserialisasi ke field tersembunyi `coretan_<id>` setiap goresan selesai dan saat form dikirim, dan hanya
untuk kanvas yang dicoret sejak halaman dibuka; terkirim HANYA bersama form (Simpan sementara / Lanjut ke kirim, atau
kirim otomatis timer sesi yang memakai form.submit() tanpa event submit). Tanpa fetch, tanpa
localStorage, tanpa simpan otomatis. Tanpa JS: tombol papan tetap tersembunyi; jawaban, tanda ragu, dan foto tetap jalan.
Server tetap otoritatif (`tugas_lampiran`: PNG saja, batas ukuran, metadata dibuang).
"""
from __future__ import annotations

import design_tokens as T

GAYA_PAPAN_TUGAS = f"""
.tugas-coret {{ margin-block-start: {T.SP_2}; }}
.tugas-coret-buka, .tugas-coret-hapus {{ font: inherit; font-weight: 700; padding: {T.SP_1} {T.SP_3};
  border: 2px solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_KARTU}; cursor: pointer; }}
.tugas-papan {{ -webkit-user-select: none; user-select: none; -webkit-touch-callout: none;
  margin-block-start: {T.SP_2}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.tugas-papan[hidden] {{ display: none; }}
.tugas-papan canvas {{ width: 100%; height: auto; touch-action: none; background: {T.ANAK_ABU_HANGAT};
  border: {T.TEBAL_GARIS} dashed {T.ANAK_BORDER_PIL}; border-radius: {T.RADIUS_KARTU}; }}
.tugas-coret-tersimpan {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ANAK_TEKS_REDUP}; margin: {T.SP_1} 0 0; }}
"""

SKRIP_PAPAN_TUGAS = """<script>
(function () {
  var form = document.querySelector('form');
  if (!form) { return; }
  var papanSemua = [];
  document.querySelectorAll('.tugas-coret').forEach(function (blok) {
    var tombol = blok.querySelector('.tugas-coret-buka');
    var papan = blok.querySelector('.tugas-papan');
    var kanvas = blok.querySelector('canvas');
    var hapus = blok.querySelector('.tugas-coret-hapus');
    var isian = blok.querySelector('input[type=hidden]');
    if (!tombol || !papan || !kanvas || !hapus || !isian || !kanvas.getContext) { return; }
    var ctx = kanvas.getContext('2d');
    ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = kanvas.getAttribute('data-warna') || 'black';
    var turun = false, dicoret = false;
    function titik(e) {
      var r = kanvas.getBoundingClientRect();
      return [(e.clientX - r.left) * kanvas.width / r.width, (e.clientY - r.top) * kanvas.height / r.height];
    }
    tombol.hidden = false;
    tombol.addEventListener('click', function () {
      papan.hidden = !papan.hidden;
      tombol.setAttribute('aria-expanded', String(!papan.hidden));
    });
    // iOS: ketukan beruntun di kanvas jangan memulai seleksi teks; pointer event tetap jalan.
    kanvas.addEventListener('touchstart', function (e) { e.preventDefault(); }, {passive: false});
    kanvas.addEventListener('pointerdown', function (e) {
      turun = true;
      if (!dicoret) { isian.dispatchEvent(new Event('input', {bubbles: true})); }
      dicoret = true;
      kanvas.setPointerCapture(e.pointerId);
      var p = titik(e);
      ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0] + 0.01, p[1]); ctx.stroke();
    });
    kanvas.addEventListener('pointermove', function (e) {
      if (!turun) { return; }
      var p = titik(e);
      ctx.lineTo(p[0], p[1]); ctx.stroke();
    });
    function isi() { isian.value = dicoret ? kanvas.toDataURL('image/png') : ''; }
    ['pointerup', 'pointercancel'].forEach(function (nama) {
      kanvas.addEventListener(nama, function () { if (turun) { turun = false; isi(); } });
    });
    hapus.addEventListener('click', function () {
      ctx.clearRect(0, 0, kanvas.width, kanvas.height); dicoret = false; isi();
    });
    papanSemua.push(isi);
  });
  form.addEventListener('submit', function () { papanSemua.forEach(function (isi) { isi(); }); });
})();
</script>"""

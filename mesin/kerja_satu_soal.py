"""Satu soal per layar untuk sesi buatan guru (P5 5d-ii, mockup layar 10; keputusan Pemilik KP-5/KP-7).

Peningkatan tampilan murni: SATU form dan semua isian tetap ada di HTML (nama field, POST, validasi server tidak berubah),
jadi tanpa JS semua soal tampil berurutan seperti biasa. Dengan JS, hanya satu kartu soal tampil: "Soal i dari N",
progres, "Sebelumnya"/"Soal berikutnya", dan tombol kirim hanya di soal terakhir. Mulai dari soal pertama yang belum terisi.
Tidak ada data baru yang dibaca atau dikirim: kunci, skor, dan pembahasan tetap tidak ada di halaman ini.
"""
from __future__ import annotations

import html

import design_tokens as T

MIN_SOAL = 2  # satu soal saja tidak perlu pager

GAYA = f"""
.kerja-posisi-st {{ margin: {T.SP_3} 0; }}
.kerja-posisi-st[hidden] {{ display: none; }}
.kerja-posisi-st p {{ margin: 0 0 {T.SP_2}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.kerja-progres-st {{ height: .5rem; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_AKSEN_LATAR}; overflow: hidden; }}
.kerja-progres-st span {{ display: block; height: 100%; width: 0; background: {T.ANAK_AKSEN}; }}
.kerja-satu-soal .kerja-soal-st:not(.aktif), .kerja-satu-soal .kerja-bagian-st, .kerja-satu-soal .kerja-catatan-bagian-st {{ display: none; }}
.kerja-nav-soal-st {{ display: flex; gap: {T.SP_3}; margin: {T.SP_3} 0; }}
.kerja-nav-soal-st button {{ flex: 1; min-height: {T.TARGET_SENTUH}; font: inherit; font-weight: 700; cursor: pointer;
  border: 2px solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; }}
.kerja-nav-soal-st button.utama {{ background: {T.ANAK_AKSEN}; border-color: {T.ANAK_AKSEN}; color: {T.TEKS_PUTIH}; }}
.kerja-nav-soal-st button[hidden], .kerja-simpan-strip-st button[hidden] {{ display: none; }}
"""

SKRIP = """<script>
(function () {
  var form = document.querySelector('form');
  if (!form) { return; }
  var kartu = Array.prototype.slice.call(form.querySelectorAll('.kerja-soal-st'));
  var posisi = document.getElementById('kerja-posisi');
  var progres = document.getElementById('kerja-progres');
  var strip = form.querySelector('.kerja-simpan-strip-st');
  if (kartu.length < 2 || !posisi || !progres || !strip) { return; }
  var kirim = strip.querySelector('button[value=selesai]');
  var nav = document.createElement('div');
  nav.className = 'kerja-nav-soal-st';
  var balik = document.createElement('button');
  balik.type = 'button'; balik.textContent = 'Sebelumnya';
  var maju = document.createElement('button');
  maju.type = 'button'; maju.className = 'utama'; maju.textContent = 'Soal berikutnya';
  nav.appendChild(balik); nav.appendChild(maju);
  strip.parentNode.insertBefore(nav, strip);
  form.classList.add('kerja-satu-soal');
  posisi.parentNode.hidden = false;
  function terisi(k) {
    var ada = false;
    k.querySelectorAll('input, textarea').forEach(function (e) {
      if ((e.type === 'radio' || e.type === 'checkbox') ? e.checked && e.type === 'radio'
          : (e.type !== 'hidden' && e.value.trim() !== '')) { ada = true; }
    });
    return ada;
  }
  var kini = 0;
  function tampil(n, fokus) {
    kini = n;
    kartu.forEach(function (k, i) { k.classList.toggle('aktif', i === n); });
    posisi.textContent = 'Soal ' + (n + 1) + ' dari ' + kartu.length;
    progres.style.width = ((n + 1) * 100 / kartu.length) + '%';
    balik.hidden = n === 0;
    maju.hidden = n === kartu.length - 1;
    if (kirim) { kirim.hidden = n !== kartu.length - 1; }
    if (fokus) {
      kartu[n].setAttribute('tabindex', '-1');
      kartu[n].focus({ preventScroll: true });
      kartu[n].scrollIntoView({ block: 'start' });
    }
  }
  balik.addEventListener('click', function () { if (kini > 0) { tampil(kini - 1, true); } });
  maju.addEventListener('click', function () { if (kini < kartu.length - 1) { tampil(kini + 1, true); } });
  var awal = 0;
  for (var i = 0; i < kartu.length; i++) { if (!terisi(kartu[i])) { awal = i; break; } }
  tampil(awal, false);
})();
</script>
"""


def judul(sapaan: str) -> str:
    """Judul layar: "Soal dari Kak <nama>" (atau "Soal dari gurumu" bila nama guru tak tersedia)."""
    return "Soal dari " + html.escape(sapaan or "gurumu")


def penanda_posisi() -> str:
    """Penanda "Soal i dari N" dan progres; tersembunyi sampai skrip pager jalan (tanpa JS tetap semua soal tampil)."""
    return ('<div class="kerja-posisi-st" hidden><p id="kerja-posisi" aria-live="polite"></p>'
            '<div class="kerja-progres-st"><span id="kerja-progres"></span></div></div>')

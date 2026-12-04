"""Skrip grid ketuk jadwal tetap guru v2 (K1, JS bebas 2 Des 2026).

Hanya mengubah nilai 28 select yang sudah ada di form bertanda `data-grid-jadwal`
dan teks ringkasan; tanpa network/storage, tanpa input baru. Server tetap
memvalidasi (kelipatan 30, minimal 60 menit, maksimal 2 blok per hari).
Skrip statis (tanpa interpolasi) sehingga hash CSP-nya tetap.
"""
import base64
import hashlib
import re

SKRIP_GRID_JADWAL = r"""(function () {
'use strict';
var HARI = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'];
function label(m) {
  var j = Math.floor(m / 60), s = m % 60;
  return (j < 10 ? '0' : '') + j + '.' + (s < 10 ? '0' : '') + s;
}
Array.prototype.forEach.call(document.querySelectorAll('form[data-grid-jadwal]'), function (form) {
  var grid = form.querySelector('[data-grid]');
  if (!grid) return;
  var ringkas = form.querySelector('[data-grid-ringkas]');
  var galat = form.querySelector('[data-grid-galat]');
  var kirim = form.querySelector('button[type=submit]');
  var menit = form.querySelector('[data-atur-menit]');
  var sel = Array.prototype.slice.call(grid.querySelectorAll('button[data-hari]'));
  function field(h, slot, ujung) { return form.elements['h' + h + slot + '_' + ujung]; }
  function blokHari(h) {
    var hasil = [];
    ['a', 'b'].forEach(function (slot) {
      var m = field(h, slot, 'm'), s = field(h, slot, 's');
      if (m && s && m.value !== '' && s.value !== '') hasil.push([parseInt(m.value, 10), parseInt(s.value, 10)]);
    });
    return hasil;
  }
  function selHari(h) {
    return sel.filter(function (b) { return b.getAttribute('data-hari') === String(h); });
  }
  function rentang(h) {
    var jam = selHari(h).filter(function (b) { return b.getAttribute('aria-pressed') === 'true'; })
      .map(function (b) { return parseInt(b.getAttribute('data-jam'), 10); }).sort(function (x, y) { return x - y; });
    var hasil = [];
    jam.forEach(function (j) {
      var akhir = hasil[hasil.length - 1];
      if (akhir && akhir[1] === j * 60) akhir[1] = (j + 1) * 60; else hasil.push([j * 60, (j + 1) * 60]);
    });
    return hasil;
  }
  var bulat = true;
  function baca() {
    bulat = true;
    for (var h = 1; h <= 7; h++) {
      var blok = blokHari(h);
      blok.forEach(function (b) { if (b[0] % 60 || b[1] % 60) bulat = false; });
      selHari(h).forEach(function (b) {
        var awal = parseInt(b.getAttribute('data-jam'), 10) * 60;
        var isi = blok.some(function (x) { return x[0] <= awal && awal + 60 <= x[1]; });
        b.setAttribute('aria-pressed', isi ? 'true' : 'false');
      });
    }
    sel.forEach(function (b) { b.disabled = !bulat; });
  }
  function tulis(h) {
    var r = rentang(h);
    if (r.length > 2) return;
    ['a', 'b'].forEach(function (slot, i) {
      field(h, slot, 'm').value = r[i] ? String(r[i][0]) : '';
      field(h, slot, 's').value = r[i] ? String(r[i][1]) : '';
    });
  }
  function perbarui() {
    var lebih = [], teks = [], kelompok = [];
    for (var h = 1; h <= 7; h++) {
      if (bulat && rentang(h).length > 2) lebih.push(HARI[h - 1]);
      var jam = blokHari(h).map(function (b) { return label(b[0]) + '–' + label(b[1]); }).join(', ');
      if (!jam) continue;
      var akhir = kelompok[kelompok.length - 1];
      if (akhir && akhir.b === h - 1 && akhir.jam === jam) akhir.b = h; else kelompok.push({a: h, b: h, jam: jam});
    }
    kelompok.forEach(function (k) {
      teks.push((k.a === k.b ? HARI[k.a - 1] : HARI[k.a - 1] + '–' + HARI[k.b - 1]) + ' ' + k.jam);
    });
    ringkas.textContent = teks.length ? 'Jadwal yang akan dikirim: ' + teks.join('; ') + '.' : 'Jadwal yang akan dikirim: kosong, tanpa jam mengajar.';
    var pesan = '';
    if (!bulat) pesan = 'Jadwal ini memakai menit (misalnya 15.30). Ubah lewat "Atur menit".';
    else if (lebih.length) pesan = 'Maksimal 2 rentang per hari: ' + lebih.join(', ') + '. Gabungkan atau hapus satu rentang.';
    galat.textContent = pesan;
    galat.hidden = !pesan;
    if (kirim) kirim.disabled = lebih.length > 0;
  }
  function ubah(b, nilai) {
    if (b.disabled) return;
    b.setAttribute('aria-pressed', nilai ? 'true' : 'false');
    tulis(parseInt(b.getAttribute('data-hari'), 10));
    perbarui();
  }
  var seret = null, ditangani = false;
  grid.addEventListener('pointerdown', function (ev) {
    var b = ev.target.closest('button[data-hari]');
    if (!b || ev.pointerType === 'touch' || b.disabled) return;
    ev.preventDefault();
    seret = b.getAttribute('aria-pressed') !== 'true';
    ditangani = true;
    ubah(b, seret);
  });
  grid.addEventListener('pointerover', function (ev) {
    if (seret === null) return;
    var b = ev.target.closest('button[data-hari]');
    if (b) ubah(b, seret);
  });
  document.addEventListener('pointerup', function () { seret = null; });
  grid.addEventListener('click', function (ev) {
    // Klik mouse susulan setelah pointerdown sudah ditangani; klik keyboard (detail 0) selalu diproses.
    var lewati = ditangani;
    ditangani = false;
    var b = ev.target.closest('button[data-hari]');
    if (!b || (lewati && ev.detail !== 0)) return;
    ubah(b, b.getAttribute('aria-pressed') !== 'true');
  });
  form.addEventListener('change', function (ev) {
    if (ev.target.tagName === 'SELECT' && /^h[1-7][ab]_[ms]$/.test(ev.target.name)) { baca(); perbarui(); }
  });
  baca();
  perbarui();
  if (!bulat && menit) menit.open = true;
  grid.hidden = false;
});
})();"""


def _hash(skrip: str) -> str:
    return base64.b64encode(hashlib.sha256(skrip.encode("utf-8")).digest()).decode("ascii")


HASH_GRID_JADWAL = _hash(SKRIP_GRID_JADWAL)


def memiliki_grid_jadwal(isi: bytes) -> bool:
    """Deteksi form grid nyata (atribut tag), bukan teks pengguna atau stylesheet."""
    return bool(re.search(rb'<form\b[^>]*\bdata-grid-jadwal(?:\s|=|>)', isi))

"""Enhancement JS berhash CSP Panel Guru v2 (disetujui Pemilik 1 Des 2026, K11).

1. `SKRIP_CARI_MURID`: cari murid langsung di bilah atas via fetch same-origin ke `/guru/cari?format=json&q=...`;
   render dropdown hasil dengan DOM aman (`createElement`/`textContent`), tanpa `innerHTML`. Fallback form GET utuh.
2. `SKRIP_FILTER_MURID`: filter tabel Murid Private instan (kelas + status) pada baris yang sudah dirender server,
   tanpa network atau storage. Fallback tautan filter GET utuh.
"""
from __future__ import annotations

import base64
import hashlib
import re


def _hash(skrip: str) -> str:
    return base64.b64encode(hashlib.sha256(skrip.encode("utf-8")).digest()).decode("ascii")


def memiliki_cari_murid(isi: bytes) -> bool:
    return bool(re.search(rb'<form\b[^>]*\bdata-cari-murid-v2(?:\s|=|>)', isi))


def memiliki_filter_murid(isi: bytes) -> bool:
    return bool(re.search(rb'<table\b[^>]*\bdata-tabel-murid-v2(?:\s|=|>)', isi))


SKRIP_CARI_MURID = r"""(function () {
'use strict';
var form = document.querySelector('form[data-cari-murid-v2]');
if (!form) return;
var input = form.querySelector('input[name="q"]');
var kotak = form.querySelector('[data-hasil-cari-v2]');
if (!input || !kotak) return;
var timer = null;
function kosongkan() {
  while (kotak.firstChild) kotak.removeChild(kotak.firstChild);
  kotak.hidden = true;
}
function tampilkan(daftar) {
  kosongkan();
  if (!daftar || !daftar.length) return;
  daftar.forEach(function (item) {
    var a = document.createElement('a');
    a.href = item.href;
    a.className = 'pg-cari-item';
    var nama = document.createElement('strong');
    nama.textContent = item.nama;
    var meta = document.createElement('span');
    meta.textContent = (item.kode || '') + (item.paket ? ' · ' + item.paket : '');
    a.appendChild(nama);
    a.appendChild(meta);
    kotak.appendChild(a);
  });
  kotak.hidden = false;
}
input.addEventListener('input', function () {
  if (timer) clearTimeout(timer);
  var q = input.value.trim();
  if (!q) { kosongkan(); return; }
  timer = setTimeout(function () {
    fetch('/guru/cari?format=json&q=' + encodeURIComponent(q), { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d && Array.isArray(d.hasil)) tampilkan(d.hasil); })
      .catch(function () { kosongkan(); });
  }, 200);
});
document.addEventListener('click', function (e) {
  if (!form.contains(e.target)) kosongkan();
});
})();"""

HASH_CARI_MURID = _hash(SKRIP_CARI_MURID)


SKRIP_FILTER_MURID = r"""(function () {
'use strict';
var tabel = document.querySelector('table[data-tabel-murid-v2]');
if (!tabel) return;
var baris = Array.prototype.slice.call(tabel.querySelectorAll('tbody tr[data-status]'));
var chip = Array.prototype.slice.call(document.querySelectorAll('a[data-filter-murid]'));
var hitung = document.querySelector('[data-hitung-murid-v2]');
if (!baris.length || !chip.length) return;
var state = {
  kelas: tabel.getAttribute('data-aktif-kelas') || '',
  status: tabel.getAttribute('data-aktif-status') || ''
};
function terapkan() {
  var tampil = 0;
  baris.forEach(function (tr) {
    var okK = !state.kelas || tr.getAttribute('data-kelas') === state.kelas;
    var okS = !state.status || tr.getAttribute('data-status') === state.status;
    var cocok = okK && okS;
    tr.hidden = !cocok;
    if (cocok) tampil += 1;
  });
  if (hitung) hitung.textContent = tampil + ' murid ditampilkan';
  chip.forEach(function (a) {
    var jenis = a.getAttribute('data-filter-murid');
    var nilai = a.getAttribute('data-filter-nilai') || '';
    if (state[jenis] === nilai) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  });
}
chip.forEach(function (a) {
  a.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    var jenis = a.getAttribute('data-filter-murid');
    state[jenis] = a.getAttribute('data-filter-nilai') || '';
    terapkan();
    try { history.replaceState(null, '', a.getAttribute('href')); } catch (_) {}
  });
});
})();"""

HASH_FILTER_MURID = _hash(SKRIP_FILTER_MURID)


def memiliki_hitung_karakter(isi: bytes) -> bool:
    return bool(re.search(rb'<textarea\b[^>]*\bdata-hitung-karakter(?:\s|=|>)', isi))


# 3. `SKRIP_HITUNG_KARAKTER` (P6a, JS bebas 2 Des): penghitung "n/maks karakter" untuk textarea bertanda
#    `data-hitung-karakter="<id span>"`; hanya textContent, tanpa network/storage. Server tetap memvalidasi panjang.
SKRIP_HITUNG_KARAKTER = r"""(function () {
'use strict';
var daftar = document.querySelectorAll('textarea[data-hitung-karakter]');
Array.prototype.forEach.call(daftar, function (ta) {
  var sasaran = document.getElementById(ta.getAttribute('data-hitung-karakter'));
  if (!sasaran) return;
  function perbarui() { sasaran.textContent = String(ta.value.length); }
  ta.addEventListener('input', perbarui);
  perbarui();
});
})();"""

HASH_HITUNG_KARAKTER = _hash(SKRIP_HITUNG_KARAKTER)


def memiliki_kelas_untuk(isi: bytes) -> bool:
    return bool(re.search(rb'<select\b[^>]*\bdata-kelas-ke=', isi))


# 4. `SKRIP_KELAS_UNTUK` (P6f): isian Kelas (readonly) di Buat tugas mengikuti `data-kelas` opsi Untuk yang dipilih;
#    hanya .value, tanpa network/storage. Server tidak membaca isian ini.
SKRIP_KELAS_UNTUK = r"""(function () {
'use strict';
var daftar = document.querySelectorAll('select[data-kelas-ke]');
Array.prototype.forEach.call(daftar, function (sel) {
  var sasaran = document.getElementById(sel.getAttribute('data-kelas-ke'));
  if (!sasaran) return;
  function perbarui() {
    var opsi = sel.options[sel.selectedIndex];
    sasaran.value = opsi ? (opsi.getAttribute('data-kelas') || '') : '';
  }
  sel.addEventListener('change', perbarui);
  perbarui();
});
})();"""

HASH_KELAS_UNTUK = _hash(SKRIP_KELAS_UNTUK)


def memiliki_kompetensi_topik(isi: bytes) -> bool:
    return bool(re.search(rb'<select\b[^>]*\bdata-topik-ke=', isi))


# 5. `SKRIP_KOMPETENSI_TOPIK` (keputusan Pemilik 3 Des 2026 untuk mockup Kompetensi): saat Topik berubah, opsi Kompetensi
#    milik topik lain disembunyikan dan dinonaktifkan; pilihan yang tak cocok direset ke "Semua kompetensi". Hanya
#    atribut opsi, tanpa network/storage. Server tetap memvalidasi kompetensi terhadap topik.
SKRIP_KOMPETENSI_TOPIK = r"""(function () {
'use strict';
var daftar = document.querySelectorAll('select[data-topik-ke]');
Array.prototype.forEach.call(daftar, function (kom) {
  var topik = document.getElementById(kom.getAttribute('data-topik-ke'));
  if (!topik) return;
  function perbarui() {
    var aktif = topik.value;
    var cocok = false;
    Array.prototype.forEach.call(kom.options, function (opsi) {
      var milik = opsi.getAttribute('data-topik');
      var tampil = !milik || milik === aktif;
      opsi.hidden = !tampil;
      opsi.disabled = !tampil;
      if (tampil && opsi.selected) cocok = true;
    });
    if (!cocok) kom.value = '';
  }
  topik.addEventListener('change', perbarui);
  perbarui();
});
})();"""

HASH_KOMPETENSI_TOPIK = _hash(SKRIP_KOMPETENSI_TOPIK)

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


def memiliki_topik_level(isi: bytes) -> bool:
    return bool(re.search(rb'<select\b[^>]*\bdata-urutan-level=', isi))


# 7. `SKRIP_TOPIK_LEVEL` (Pemilik 28 Des 2026): Topik di Buat tugas hanya menawarkan topik yang punya soal di level anak
#    (`data-tingkat` opsi Untuk) digeser Tingkat kesulitan (`data-geser`). Kelompok, kelas kosong, atau level di luar
#    urutan: semua topik tampil dan server yang memutuskan. Hanya atribut opsi, tanpa network/storage.
SKRIP_TOPIK_LEVEL = r"""(function () {
'use strict';
var topik = document.querySelector('select[data-urutan-level]');
var form = topik && topik.form;
var untuk = form && form.querySelector('select[name="untuk"]');
if (!untuk) return;
var urutan = topik.getAttribute('data-urutan-level').split(' ');
function levelTarget() {
  var opsi = untuk.options[untuk.selectedIndex];
  var posisi = urutan.indexOf(opsi ? opsi.getAttribute('data-tingkat') : '');
  var radio = form.querySelector('input[name="kesulitan"]:checked');
  if (posisi < 0) return '';
  return urutan[posisi + (radio ? parseInt(radio.getAttribute('data-geser'), 10) : 0)] || '';
}
function perbarui() {
  var level = levelTarget();
  var pertama = null;
  var cocok = false;
  Array.prototype.forEach.call(topik.options, function (opsi) {
    var tampil = !level || opsi.getAttribute('data-level').split(' ').indexOf(level) >= 0;
    opsi.hidden = !tampil;
    opsi.disabled = !tampil;
    if (tampil && !pertama) pertama = opsi;
    if (tampil && opsi.value === topik.value) cocok = true;
  });
  if (cocok || !pertama) return;
  topik.value = pertama.value;
  topik.dispatchEvent(new Event('change'));
}
untuk.addEventListener('change', perbarui);
Array.prototype.forEach.call(form.querySelectorAll('input[name="kesulitan"]'), function (r) {
  r.addEventListener('change', perbarui);
});
perbarui();
})();"""

HASH_TOPIK_LEVEL = _hash(SKRIP_TOPIK_LEVEL)


def memiliki_draf_tugas(isi: bytes) -> bool:
    return bool(re.search(rb'<(?:form|table)\b[^>]*\bdata-draf-akun(?:\s|=|>)', isi))


# 6. `SKRIP_DRAF_TUGAS` (butir 2 "Simpan draf", keputusan Pemilik 3 Des 2026): draf Buat tugas di localStorage per perangkat,
#    satu slot per akun guru (`data-draf-akun`). Hanya nilai kontrol dan waktu simpan yang disimpan (tanpa teks label, seed,
#    atau token). Tab Semua tugas menambah baris dari <template> dan peta label milik guru (`draf-tugas-peta`) dengan DOM aman
#    (textContent); tanpa network. Server tetap memvalidasi saat kirim; draf dihapus hanya setelah kirim berhasil.
SKRIP_DRAF_TUGAS = r"""(function () {
'use strict';
var ID_TOMBOL = 'bt-draf';
var ID_STATUS = 'bt-draf-status';
var ID_PETA = 'draf-tugas-peta';
var ID_BARIS = 'draf-tugas-baris';
var KUNCI_DRAF = 'jagomat:draf-tugas:';
var KUNCI_KIRIM = 'jagomat:kirim-tugas:';
var NAMA_KONTROL = ['untuk', 'topik', 'kompetensi', 'kesulitan', 'jumlah', 'tenggat'];
var POLA_TENGGAT = /^(\d{4}-\d{2}-\d{2})?$/;
var TEKS_TERSIMPAN = 'Draf tersimpan di perangkat ini.';
var TEKS_GAGAL = 'Draf tidak bisa disimpan di perangkat ini.';
var TEKS_KOSONG = '–';
var TEKS_CHIP = 'Draf';
var BULAN = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
var form = document.querySelector('form[data-draf-akun]');
var tabel = document.querySelector('table[data-draf-akun]');
var wadah = form || tabel;
if (!wadah || !wadah.getAttribute('data-draf-akun')) return;
var akun = wadah.getAttribute('data-draf-akun');
var kunci = KUNCI_DRAF + akun;
var kunciKirim = KUNCI_KIRIM + akun;
var parameter = new URLSearchParams(window.location.search);

/* Akses storage yang gagal (mode privat, kuota) dianggap "tidak ada draf"; tidak pernah melempar. */
function bacaJson(nama, kunciSimpan) {
  try {
    var teks = window[nama].getItem(kunciSimpan);
    return teks === null ? null : JSON.parse(teks);
  } catch (galat) {
    return null;
  }
}
function tulisJson(nama, kunciSimpan, nilai) {
  try {
    window[nama].setItem(kunciSimpan, JSON.stringify(nilai));
    return true;
  } catch (galat) {
    return false;
  }
}
function hapusKunci(nama, kunciSimpan) {
  try {
    window[nama].removeItem(kunciSimpan);
  } catch (galat) {
    return;
  }
}

function nilaiKendali(formEl, nama) {
  var kendali = formEl.querySelector('[name="' + nama + '"]');
  return kendali ? kendali.value : '';
}
function daftarRadio(formEl, nama) {
  return formEl.querySelectorAll('input[name="' + nama + '"]');
}
function nilaiRadio(formEl, nama) {
  var terpilih = Array.prototype.filter.call(daftarRadio(formEl, nama), function (r) { return r.checked; });
  return terpilih.length ? terpilih[0].value : '';
}
function nilaiKontrol(formEl) {
  return {
    untuk: nilaiKendali(formEl, 'untuk'),
    topik: nilaiKendali(formEl, 'topik'),
    kompetensi: nilaiKendali(formEl, 'kompetensi'),
    kesulitan: nilaiRadio(formEl, 'kesulitan'),
    jumlah: nilaiRadio(formEl, 'jumlah'),
    tenggat: nilaiKendali(formEl, 'tenggat')
  };
}
function drafSah(draf) {
  return !!draf && typeof draf === 'object' && NAMA_KONTROL.every(function (nama) {
    return typeof draf[nama] === 'string';
  });
}
function sama(a, b) {
  return NAMA_KONTROL.every(function (nama) { return a[nama] === b[nama]; });
}
function punyaKunci(objek, nama) {
  return !!objek && Object.prototype.hasOwnProperty.call(objek, nama);
}
function adaOpsi(kendali, nilai, syarat) {
  return !!kendali && Array.prototype.some.call(kendali.options, function (opsi) {
    return opsi.value === nilai && (!syarat || syarat(opsi));
  });
}
function adaRadio(formEl, nama, nilai) {
  return Array.prototype.some.call(daftarRadio(formEl, nama), function (r) { return r.value === nilai; });
}
function drafCocokForm(formEl, draf) {
  return adaOpsi(formEl.querySelector('[name="untuk"]'), draf.untuk)
    && adaOpsi(formEl.querySelector('[name="topik"]'), draf.topik)
    && adaOpsi(formEl.querySelector('[name="kompetensi"]'), draf.kompetensi, function (opsi) {
      return draf.kompetensi === '' || opsi.getAttribute('data-topik') === draf.topik;
    })
    && adaRadio(formEl, 'kesulitan', draf.kesulitan)
    && adaRadio(formEl, 'jumlah', draf.jumlah)
    && POLA_TENGGAT.test(draf.tenggat);
}
function drafCocokPeta(draf, peta) {
  if (!punyaKunci(peta.untuk, draf.untuk) || !punyaKunci(peta.topik, draf.topik)) return false;
  return draf.kompetensi === '' || (punyaKunci(peta.kompetensi, draf.kompetensi)
    && peta.kompetensi[draf.kompetensi] === draf.topik);
}

function setRadio(formEl, nama, nilai) {
  Array.prototype.forEach.call(daftarRadio(formEl, nama), function (r) { r.checked = r.value === nilai; });
}
function pulihkanForm(formEl, draf) {
  var untuk = formEl.querySelector('[name="untuk"]');
  var topik = formEl.querySelector('[name="topik"]');
  setRadio(formEl, 'kesulitan', draf.kesulitan);
  untuk.value = draf.untuk;
  untuk.dispatchEvent(new Event('change'));
  topik.value = draf.topik;
  topik.dispatchEvent(new Event('change'));
  formEl.querySelector('[name="kompetensi"]').value = draf.kompetensi;
  setRadio(formEl, 'jumlah', draf.jumlah);
  formEl.querySelector('[name="tenggat"]').value = draf.tenggat;
}

function simpanDraf(formEl, status) {
  var draf = Object.assign({}, nilaiKontrol(formEl), { waktu: Date.now() });
  var tersimpan = tulisJson('localStorage', kunci, draf);
  if (status) status.textContent = tersimpan ? TEKS_TERSIMPAN : TEKS_GAGAL;
}
function simpanSidik(formEl, e) {
  var pengirim = e.submitter;
  if (!pengirim || pengirim.value !== 'kirim') return;
  /* Gagal menulis sidik: draf tidak dihapus otomatis setelah kirim, tetapi tetap utuh dan bisa dipakai lagi. */
  tulisJson('sessionStorage', kunciKirim, nilaiKontrol(formEl));
}
function selesaikanKirim() {
  var sidik = bacaJson('sessionStorage', kunciKirim);
  hapusKunci('sessionStorage', kunciKirim);
  if (parameter.get('pesan') !== 'dibuat') return;
  var draf = bacaJson('localStorage', kunci);
  if (drafSah(sidik) && drafSah(draf) && sama(sidik, draf)) hapusKunci('localStorage', kunci);
}
function pulihkanDariStorage(formEl) {
  var draf = bacaJson('localStorage', kunci);
  if (!drafSah(draf) || !drafCocokForm(formEl, draf)) {
    hapusKunci('localStorage', kunci);
    return;
  }
  pulihkanForm(formEl, draf);
}
function pasangForm(formEl) {
  var status = document.getElementById(ID_STATUS);
  var tombol = document.getElementById(ID_TOMBOL);
  if (tombol) tombol.addEventListener('click', function () { simpanDraf(formEl, status); });
  formEl.addEventListener('submit', function (e) { simpanSidik(formEl, e); });
  if (parameter.get('draf') === '1') pulihkanDariStorage(formEl);
}

function bacaPeta() {
  var el = document.getElementById(ID_PETA);
  try {
    return el ? JSON.parse(el.textContent) : null;
  } catch (galat) {
    return null;
  }
}
/* '2026-12-10' -> '10 Des', sama dengan kolom Tenggat baris lain (guru_murid_pages._tanggal_cek). */
function tanggalSingkat(iso) {
  if (!iso) return TEKS_KOSONG;
  var bagian = iso.split('-');
  return parseInt(bagian[2], 10) + ' ' + BULAN[parseInt(bagian[1], 10) - 1];
}
function tambahBarisDraf(tabelEl, draf, peta) {
  var tpl = document.getElementById(ID_BARIS);
  var tbody = tabelEl.querySelector('tbody');
  if (!tpl || !tbody) return;
  var tr = tpl.content.cloneNode(true).querySelector('tr');
  var sel = tr.querySelectorAll('td');
  sel[0].textContent = peta.topik[draf.topik];
  sel[1].textContent = peta.untuk[draf.untuk];
  sel[3].textContent = tanggalSingkat(draf.tenggat);
  sel[4].querySelector('span').textContent = TEKS_CHIP;
  var kosong = tbody.querySelector('tr[data-tanpa-tugas]');
  if (kosong) tbody.removeChild(kosong);
  tbody.insertBefore(tr, tbody.firstChild);
}
function tampilkanDrafSemua(tabelEl) {
  var draf = bacaJson('localStorage', kunci);
  if (!drafSah(draf)) {
    hapusKunci('localStorage', kunci);
    return;
  }
  var peta = bacaPeta();
  if (!peta) return;
  if (!drafCocokPeta(draf, peta)) {
    hapusKunci('localStorage', kunci);
    return;
  }
  var saring = parameter.get('status') || 'semua';
  if (saring !== 'semua' && saring !== 'draf') return;
  tambahBarisDraf(tabelEl, draf, peta);
}

selesaikanKirim();
if (form) pasangForm(form);
if (tabel) tampilkanDrafSemua(tabel);
})();"""

HASH_DRAF_TUGAS = _hash(SKRIP_DRAF_TUGAS)


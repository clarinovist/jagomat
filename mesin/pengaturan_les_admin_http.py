"""Rute admin Pengaturan les (/admin/kelas/pengaturan-les): sakelar fitur Ruang Anak les dan angka aturannya.

Non-admin = 404 identik. Satu form berisi semua pengaturan (`pengaturan_les.DEFINISI`); simpan memakai CSRF + tinjauan
bertanda tangan (pola `ruang_guru_admin_http`), isian harus persis kunci yang dikenal, hanya nilai yang berubah yang
dicatat (append-only, siapa dan kapan tersimpan). Halaman ini sendiri TIDAK di balik sakelar yang diaturnya, supaya
fitur yang dimatikan selalu bisa dinyalakan lagi. Galat dipetakan ke pesan tetap tanpa gema isian.

Harga Latihan Harian (Bulanan/Tahunan) TIDAK lagi punya isian di halaman ini: form dan handler yang sama dipakai
halaman Harga & rekening (`/admin/harga`), jadi di sini keduanya dikirim sebagai field tersembunyi bernilai apa
adanya dan diganti tautan. Handler tetap menerima form lama tanpa field `yakin`.
"""
from __future__ import annotations

import html
import sqlite3
from typing import Mapping

import admin_harga_pages as harga_ui
import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_verifikasi_pages as vp
import admin_store
import database
import harga
import harga_aturan
import harga_validasi
import jadwal_admin_http as jah
import pengaturan_les as pl
import pesanan_alur as alur

RUTE = "/admin/kelas/pengaturan-les"
AKSI_SIMPAN = "pengaturan_les_simpan"
SECTION = "aturan_les"
JUDUL = "Pengaturan les"
SUBJUDUL = "Sakelar fitur Ruang Anak les dan angka aturannya. Berlaku di permintaan berikutnya, tanpa rilis."
COPY_PETUNJUK = ("Mematikan sakelar langsung menyembunyikan fiturnya (rute jadi tidak ada) tanpa menghapus data. "
                 "Batas keamanan foto dan coretan tidak diatur di sini.")
COPY_ISIAN = "Isian tidak sah: periksa batas angka dan panjang nama. Tidak ada yang diubah."
COPY_KONFLIK = "Pengaturan berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Pengaturan belum bisa disimpan. Coba lagi beberapa saat; tidak ada yang diubah."
COPY_HARGA_PINDAH = (
    "Harga Latihan Harian (Bulanan dan Tahunan) diatur di halaman Harga & rekening, beserta riwayat perubahannya."
)
COPY_HARGA_TAUTAN = "Harga diatur di Harga & rekening"
COPY_HARGA_TIDAK_SAH = (
    "Harga Latihan Harian harus rupiah bulat %s sampai %s, kelipatan %s, dan tidak beririsan dengan nominal produk "
    "lain. Tidak ada yang diubah."
)
COPY_SELISIH_BESAR = (
    "Harga baru lebih dari 2 kali lipat atau kurang dari separuh harga yang berlaku. Periksa angkanya (salah ketik "
    "nol?). Bila sudah benar, centang konfirmasi \"Saya yakin\" di form lalu simpan lagi. Tidak ada yang diubah."
)
# Field di luar kunci DEFINISI yang boleh ikut dikirim: centang konfirmasi selisih besar di halaman Harga.
_ISIAN_TAMBAHAN = frozenset((harga_ui.FIELD_YAKIN,))
_GALAT_LAYANAN = (sqlite3.Error, OSError)


def _rupiah(nilai: int) -> str:
    return "Rp" + format(int(nilai), ",").replace(",", ".")


class _PesanHarga(ValueError):
    """Harga harian ditolak penjaga; pesannya spesifik dan ditampilkan apa adanya (400, tanpa tulis)."""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _medan(kunci: str, nilai) -> str:
    jenis, _bawaan, label, batas = pl.DEFINISI[kunci]
    if jenis == pl.BOOL:
        pilihan = "".join(f'<option value="{v}"{" selected" if (v == "1") == bool(nilai) else ""}>{t}</option>'
                          for v, t in (("1", "Hidup"), ("0", "Mati")))
        return f'<label>{_e(label)}<select name="{kunci}">{pilihan}</select></label>'
    if jenis == pl.RUPIAH:
        raise ValueError("harga diatur di halaman Harga & rekening")
    if jenis == pl.ANGKA:
        return (f'<label>{_e(label)}<input type="number" name="{kunci}" min="{batas[0]}" max="{batas[1]}" '
                f'value="{_e(nilai)}" required></label>')
    return (f'<label>{_e(label)}<input type="text" name="{kunci}" minlength="{batas[0]}" maxlength="{batas[1]}" '
            f'value="{_e(nilai)}" required></label>')


def _harga_tersembunyi(atur: Mapping[str, object]) -> str:
    """Harga harian dikirim apa adanya sebagai field tersembunyi; isian yang persis kunci DEFINISI tetap utuh."""
    return "".join(f'<input type="hidden" name="{kunci}" value="{_e(pl.ke_teks(atur[kunci]))}">'
                   for kunci in pl.KUNCI_HARGA_HARIAN.values())


def _kartu_harga() -> str:
    return ('<section class="admin-kartu" id="harga-harian"><h2>Harga Latihan Harian</h2>'
            '<p class="admin-meta">%s</p><p><a class="admin-tautan" href="%s">%s</a></p></section>'
            % (_e(COPY_HARGA_PINDAH), harga_ui.RUTE, _e(COPY_HARGA_TAUTAN)))


def halaman(atur: Mapping[str, object], token) -> str:
    kunci_harga = tuple(pl.KUNCI_HARGA_HARIAN.values())
    medan = "".join(_medan(k, atur[k]) for k in pl.DEFINISI if k not in kunci_harga) + _harga_tersembunyi(atur)
    if token is None:
        form = f'<div class="admin-form">{medan}</div><p class="admin-meta">Masuk dengan sesi cookie untuk mengubah.</p>'
    else:
        form = (f'<form method="post" action="{RUTE}" class="admin-form">{vp._hidden(token["csrf"], token["tinjauan"])}'
                f'{medan}<button class="admin-tombol" type="submit">Simpan pengaturan</button></form>')
    return (f'<section class="admin-kartu"><h2>{_e(JUDUL)}</h2><p class="admin-meta">{_e(COPY_PETUNJUK)}</p>'
            f'{form}</section>' + _kartu_harga())


def _kirim(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL), kode, skrip=True)


def _get(penangan, principal) -> None:
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        atur = pl.semua()
        token = jah.bentuk_token(penangan, principal, AKSI_SIMPAN,
                                 {"target_id": "pengaturan", "target_revisi": pl.revisi()})
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    _kirim(penangan, principal, halaman(atur, token))


def _harga_kelas_aktif() -> dict:
    """Harga aktif Private, Mini, dan Peta untuk memeriksa pita nominal; tabel harga belum dipasang = harga awal."""
    try:
        with admin_store.buka_baca(h._path_admin()) as kon:
            return dict(harga.harga_semua(kon))
    except admin_store.StoreBelumSiap:
        return dict(harga.HARGA_AWAL)
    except (ValueError, sqlite3.Error, OSError) as galat:
        raise OSError("harga kelas tidak terbaca") from galat


def _periksa_harga_harian(data) -> None:
    """Harga harian yang berubah harus lolos penjaga selisih besar dan aturan harga (rentang, kelipatan, pita).

    Dicek sebelum menulis apa pun; `_PesanHarga` = ditolak dengan pesan spesifik (400, tanpa tulis), galat baca
    harga kelas = layanan (503). Harga harian yang tidak berubah tidak diperiksa, supaya pengaturan lain tetap
    bisa disimpan. Centang `yakin=1` membolehkan lonjakan lebih dari 2 kali atau kurang dari separuh.
    """
    sekarang = pl.semua()
    kandidat = _kandidat_harga(data)
    if all(kandidat[kode] == sekarang[kunci] for kode, kunci in pl.KUNCI_HARGA_HARIAN.items()):
        return
    _periksa_lonjakan(sekarang, kandidat, _yakin(data))
    try:
        harga_validasi.validasi_harga_harian(kandidat, _harga_kelas_aktif())
    except ValueError as galat:
        raise _PesanHarga("%s Tidak ada yang diubah." % galat) from None


def _kandidat_harga(data) -> Mapping[str, int]:
    """Nilai harga harian dari form (rentang dan kelipatan diperiksa `pengaturan_les.ubah_nilai`)."""
    try:
        return {kode: pl.ubah_nilai(kunci, data[kunci]) for kode, kunci in pl.KUNCI_HARGA_HARIAN.items()}
    except pl.PengaturanTidakSah as galat:
        raise _PesanHarga(COPY_HARGA_TIDAK_SAH % (
            _rupiah(harga_aturan.HARGA_MIN), _rupiah(harga_aturan.HARGA_MAKS),
            _rupiah(harga_aturan.KELIPATAN))) from galat


def _yakin(data) -> bool:
    """Centang konfirmasi selisih besar; tidak dikirim (tidak dicentang) = False, nilai lain = isian tidak sah."""
    if harga_ui.FIELD_YAKIN not in data:
        return False
    if data[harga_ui.FIELD_YAKIN] != harga_ui.NILAI_YAKIN:
        raise _PesanHarga(COPY_ISIAN)
    return True


def _periksa_lonjakan(sekarang: Mapping[str, object], kandidat: Mapping[str, int], yakin: bool) -> None:
    """Penjaga salah ketik nol: harga yang lonjakannya ekstrem butuh centang `yakin` di form."""
    if yakin:
        return
    for kode, kunci in pl.KUNCI_HARGA_HARIAN.items():
        lama = int(sekarang[kunci])
        if kandidat[kode] != lama and harga_aturan.selisih_besar(lama, kandidat[kode]):
            raise _PesanHarga(COPY_SELISIH_BESAR)


def _wajib_isian(data) -> None:
    """Isian harus tepat kunci DEFINISI, ditambah field opsional `yakin` (centang di halaman Harga)."""
    harap = frozenset(pl.DEFINISI)
    if _ISIAN_TAMBAHAN & set(data):
        harap = harap | _ISIAN_TAMBAHAN
    aksi.wajib_field(data, harap)


def _isian_pengaturan(data: Mapping[str, str]) -> Mapping[str, str]:
    """Hanya kunci pengaturan yang ditulis; field tambahan (centang `yakin`) tidak dikirim ke penyimpanan."""
    return {kunci: nilai for kunci, nilai in data.items() if kunci in pl.DEFINISI}


def _wajib_revisi_sama(revisi_form: int, revisi_kini: int) -> None:
    """Form dibuka pada revisi lain dari keadaan sekarang = KonflikOperasi (409, tanpa tulis)."""
    if revisi_form != revisi_kini:
        raise admin_store.KonflikOperasi("pengaturan les berubah sejak form dibuka")


def _simpan(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_SIMPAN,
                                 maks=len(pl.DEFINISI) + len(_ISIAN_TAMBAHAN) + 2)
    revisi_form = tinjauan["data"].get("target_revisi")
    if tinjauan["data"].get("target_id") != "pengaturan" or type(revisi_form) is not int:
        raise PermissionError("Tinjauan tidak cocok.")
    _wajib_isian(data)
    _wajib_revisi_sama(revisi_form, pl.revisi())     # form usang ditolak sebelum validasi apa pun
    _periksa_harga_harian(data)
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            _wajib_revisi_sama(revisi_form, pl.revisi(kon))   # ulang di dalam transaksi tulis: tidak ada penyimpanan di sela
            pl.simpan(kon, _isian_pengaturan(data), principal.id_akun, alur.waktu_sekarang())
    except _GALAT_LAYANAN as galat:
        raise OSError("pengaturan les tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE)


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def _jalankan(penangan, principal) -> None:
    """Jalankan simpan; penolakan penjaga harga ditampilkan dengan pesannya sendiri (400, tanpa tulis)."""
    try:
        _simpan(penangan, principal)
    except _PesanHarga as galat:
        h._galat(penangan, 400, str(galat))


def tangani_post(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _jalankan(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True

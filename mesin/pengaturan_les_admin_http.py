"""Rute admin Aturan les (/admin/kelas/pengaturan-les): angka dan teks aturan les saja.

Non-admin = 404 identik. Sakelar fitur Pengaturan les sudah pindah ke halaman Sakelar fitur (/admin/sakelar) dan
harga Latihan Harian ke Harga & rekening (/admin/harga); di sini keduanya hanya tautan. Form tetap satu form berisi
kunci `pengaturan_les.DEFINISI`: sakelar dan harga dikirim sebagai field tersembunyi bernilai apa adanya (handler
tetap menuntut semua kunci itu), sedangkan angka dan teks aturan tampil dikelompokkan per area. Simpan memakai
CSRF + tinjauan bertanda tangan + sandi admin (aksi berat, tiap kali; pola `ruang_guru_admin_http`), isian harus persis kunci yang dikenal, hanya nilai
yang berubah yang dicatat (append-only, siapa dan kapan tersimpan). Halaman ini sendiri TIDAK di balik sakelar yang
diaturnya, supaya fitur yang dimatikan selalu bisa dinyalakan lagi. Galat dipetakan ke pesan tetap tanpa gema isian.
"""
from __future__ import annotations

import html
import logging
import sqlite3
from typing import Mapping

import admin_harga_pages as harga_ui
import admin_honor_aturan_http as honor_ui
import admin_http as h
import admin_pola
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_verifikasi_pages as vp
import admin_store
import database
import harga
import harga_aturan
import harga_validasi
import guru_honor_dasar as hd
import jadwal_admin_http as jah
import lomba_paket_katalog
import pengaturan_les as pl
import pesanan_alur as alur

RUTE = "/admin/kelas/pengaturan-les"
AKSI_SIMPAN = "pengaturan_les_simpan"
SECTION = "aturan_les"
JUDUL = "Aturan les"
SUBJUDUL = "Angka yang mengatur les, honor, dan laporan. Berlaku di permintaan berikutnya, tanpa rilis."
RUTE_SAKELAR = "/admin/sakelar"
RUTE_HONOR = "/admin/honor"  # halaman GET; /admin/honor/aturan hanya POST
HALAMAN_HARGA = "harga"  # tinjauan dari form harga harian di Harga & rekening: sukses kembali ke sana
RUTE_HARGA_TERSIMPAN = "/admin/harga?hasil=tersimpan"
COPY_PETUNJUK = ("Angka aturan di sini dipakai permintaan berikutnya tanpa rilis. Sakelar fitur diatur di halaman "
                 "Sakelar fitur; harga diatur di Harga & rekening.")
COPY_HONOR_IZIN = ("Ikut dipakai saat menghitung ulang bulan-bulan sebelumnya. Jumlah yang sudah dibayar di Riwayat "
                   "tetap seperti saat dibayar.")
JUDUL_GALAT = "Aturan tidak bisa dimuat"
KALIMAT_GALAT = "Aplikasi tetap memakai nilai terakhir."
BOBOT_BINTANG_TOTAL = 100
# Area angka/teks aturan; semua kunci DEFINISI lain hanya dikirim sebagai field tersembunyi.
ATURAN_AREA = (
    ("ruang-anak", "Ruang Anak", ("bintang_tiga_persen", "bintang_dua_persen", "menit_buka_kelas")),
    ("guru", "Guru", ("izin_hari_minimal", "jam_jawab_pengganti", "jam_mendadak_pengganti")),
    ("bintang-guru", "Bintang guru", tuple(pl.KUNCI_BOBOT_BINTANG.values())),
    ("pesan", "Pesan", ("jendela_wa_hari",)),
    ("lencana", "Lencana", ("nama_lencana_rajin", "nama_lencana_tepat")),
    ("peta", "Peta Kemampuan", ("kuota_antrean_peta",)),
    ("honor-izin", "Honor Mini Class", (pl.KUNCI_HONOR_MINI_IZIN,)),
)
# Label dan satuan untuk tampilan (mockup "Aturan les"); nama kunci dan DEFINISI tidak berubah.
TAMPILAN = {
    "bintang_tiga_persen": ("Tiga bintang bila benar minimal", "%"),
    "bintang_dua_persen": ("Dua bintang bila benar minimal", "%"),
    "menit_buka_kelas": ("Tombol Masuk kelas aktif sebelum les", "menit"),
    "izin_hari_minimal": ("Izin guru paling lambat", "hari sebelum"),
    "jam_jawab_pengganti": ("Batas menjawab tawaran pengganti", "jam"),
    "jam_mendadak_pengganti": ("Sesi mulai kurang dari, guru dihubungi manual dulu", "jam lagi"),
    "jendela_wa_hari": ("Antrean WhatsApp memuat momen", "hari terakhir"),
    "nama_lencana_rajin": ("Lencana hadir + tugas lengkap", ""),
    "nama_lencana_tepat": ("Lencana tugas tepat waktu", ""),
    "kuota_antrean_peta": ("Kuota antrean pesanan belum dibayar", "pesanan"),
    "bobot_bintang_hadir": ("Bobot bintang guru: hadir sesuai jadwal", "%"),
    "bobot_bintang_izin": ("Bobot bintang guru: jarang izin dan ganti jadwal", "%"),
    "bobot_bintang_keluhan": ("Bobot bintang guru: tanpa keluhan", "%"),
    "bobot_bintang_pengganti": ("Bobot bintang guru: mau jadi pengganti", "%"),
    "bobot_bintang_lapor": ("Bobot bintang guru: laporan sesi tepat waktu", "%"),
    "bobot_bintang_lanjut": ("Bobot bintang guru: murid lanjut paket", "%"),
}
KUNCI_SAKELAR = pl.KUNCI_SAKELAR_LES
KUNCI_HARGA = tuple(pl.KUNCI_HARGA_HARIAN.values())


def _periksa_area() -> None:
    """Semua kunci DEFINISI harus tampil sebagai angka/teks di satu area, atau tersembunyi; tidak ada yang hilang."""
    tampil = tuple(kunci for _id, _judul, daftar in ATURAN_AREA for kunci in daftar)
    if set(tampil) & (set(KUNCI_SAKELAR) | set(KUNCI_HARGA)) or \
            set(tampil) | set(KUNCI_SAKELAR) | set(KUNCI_HARGA) != set(pl.DEFINISI):
        raise RuntimeError("Aturan les harus memuat semua kunci selain sakelar dan harga; sakelar dan harga hanya tersembunyi.")


_periksa_area()
COPY_ISIAN = ("Isian tidak sah: periksa batas angka, panjang nama, dan jumlah bobot bintang guru (harus tepat 100). "
              "Tidak ada yang diubah.")
COPY_BOBOT_BINTANG = ("Bobot bintang guru dihitung per bulan dari data mengajar; jumlah keenam bobot harus tepat 100. "
                      "Hal yang datanya belum ada tidak dihitung dan bobotnya dibagi ke hal yang ada.")
COPY_KONFLIK = "Pengaturan berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Pengaturan belum bisa disimpan. Coba lagi beberapa saat; tidak ada yang diubah."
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
# csrf, tinjauan, sandi ulang (reauth), dan centang yakin: batas jumlah kolom form Simpan aturan.
MAKS_FIELD_SIMPAN = len(pl.DEFINISI) + len(_ISIAN_TAMBAHAN) + 3
_GALAT_LAYANAN = (sqlite3.Error, OSError)
# GET: RuntimeError = pl.revisi() galat baca (pengaturan_les.py) -> kartu galat, bukan 500. POST tetap _GALAT_LAYANAN.
_GALAT_BACA = _GALAT_LAYANAN + (RuntimeError,)
_log = logging.getLogger(__name__)


def _rupiah(nilai: int) -> str:
    return "Rp" + format(int(nilai), ",").replace(",", ".")


class _PesanHarga(ValueError):
    """Harga harian ditolak penjaga; pesannya spesifik dan ditampilkan apa adanya (400, tanpa tulis)."""


class _SelisihHarian(_PesanHarga):
    """Lonjakan harga harian tanpa centang `yakin`; halaman Harga dibuka lagi dengan centang di form medan ini."""

    def __init__(self, medan: str) -> None:
        super().__init__(COPY_SELISIH_BESAR)
        self.medan = medan


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _pilihan_ya_tidak(kunci: str, label: str, nilai) -> str:
    """Dua pil radio Ya/Tidak; nilai tersimpan yang terpilih, jadi kiriman selalu memuat satu nilai untuk kunci ini."""
    ya = " checked" if nilai is True else ""
    tidak = "" if nilai is True else " checked"
    return ('<fieldset class="aturan-pil"><legend>%s</legend><div class="aturan-pil-pilihan">'
            '<label><input type="radio" name="%s" value="1"%s> Ya</label>'
            '<label><input type="radio" name="%s" value="0"%s> Tidak</label>'
            '</div></fieldset>' % (_e(label), kunci, ya, kunci, tidak))


def _medan(kunci: str, nilai) -> str:
    jenis, _bawaan, label_asli, batas = pl.DEFINISI[kunci]
    if kunci in pl.KUNCI_PILIHAN_ATURAN:
        return _pilihan_ya_tidak(kunci, label_asli, nilai)
    if jenis == pl.BOOL:
        raise ValueError("sakelar diatur di halaman Sakelar fitur")
    if jenis == pl.RUPIAH:
        raise ValueError("harga diatur di halaman Harga & rekening")
    label, satuan = TAMPILAN.get(kunci, (label_asli, ""))
    if jenis == pl.ANGKA:
        isian = (f'<input type="number" name="{kunci}" min="{batas[0]}" max="{batas[1]}" '
                 f'value="{_e(nilai)}" required>')
    else:
        isian = (f'<input type="text" name="{kunci}" minlength="{batas[0]}" maxlength="{batas[1]}" '
                 f'value="{_e(nilai)}" required>')
    unit = f'<span class="aturan-satuan">{_e(satuan)}</span>' if satuan else ""
    return f'<label>{_e(label)}<span class="aturan-isian">{isian}{unit}</span></label>'


def _harga_tersembunyi(atur: Mapping[str, object]) -> str:
    """Harga harian dan sakelar dikirim apa adanya sebagai field tersembunyi; isian tepat kunci DEFINISI tetap utuh."""
    return _tersembunyi(atur, KUNCI_HARGA + KUNCI_SAKELAR)


def _tersembunyi(atur: Mapping[str, object], kunci) -> str:
    return "".join(f'<input type="hidden" name="{nama}" value="{_e(pl.ke_teks(atur[nama]))}">' for nama in kunci)


def _kepala_area(id_area: str, judul: str, atur: Mapping[str, object]) -> str:
    """Judul kartu; kartu Bintang guru memuat chip total bobot (hijau bila tepat 100, koral bila tidak, seperti mockup)."""
    chip = ""
    if id_area == "bintang-guru":
        total = sum(int(atur[kunci]) for kunci in pl.KUNCI_BOBOT_BINTANG.values())
        chip = admin_pola.chip("Total %d dari %d" % (total, BOBOT_BINTANG_TOTAL),
                               "baik" if total == BOBOT_BINTANG_TOTAL else "bahaya")
    return '<div class="admin-kartu-kepala"><h2>%s</h2>%s</div>' % (_e(judul), chip)


def _isi_area(id_area: str, kunci, atur: Mapping[str, object]) -> str:
    """Isian area. Pada Guru, baris akses guru pengganti (baca-saja) tampil tepat sesudah izin guru, seperti mockup."""
    medan = [_medan(k, atur[k]) for k in kunci]
    if id_area != "guru":
        return '<div class="admin-form">%s</div>' % "".join(medan)
    return ('<div class="admin-form">%s</div>%s<div class="admin-form">%s</div>'
            % (medan[0], _baris_pengganti(atur), "".join(medan[1:])))


def _kartu_area(id_area: str, judul: str, kunci, atur: Mapping[str, object]) -> str:
    return ('<section class="admin-kartu" id="aturan-%s">%s%s%s</section>'
            % (slug(judul), _kepala_area(id_area, judul, atur), _isi_area(id_area, kunci, atur),
               _tambahan_area(id_area, atur)))


def _baris_pengganti(atur: Mapping[str, object]) -> str:
    """Baca-saja flag akses guru pengganti; penulisnya tetap form Sakelar yang sudah ada."""
    aktif = atur.get("pengganti_tawar_aktif") is True
    return (
        '<ul class="admin-antrean"><li class="admin-antrean-item">'
        '<div class="admin-antrean-isi"><b>Akses guru pengganti sampai laporan dikirim</b>'
        '<p class="admin-meta">Dibaca dari Sakelar fitur; tidak diubah dari halaman ini.</p></div>'
        '%s<a class="admin-tautan" href="%s#s-les-pengganti_tawar_aktif">Ubah di Sakelar</a></li></ul>'
        % (admin_pola.chip("Ya" if aktif else "Tidak", "baik" if aktif else "netral"), _e(RUTE_SAKELAR))
    )


def slug(judul: str) -> str:
    return judul.lower().replace(" ", "-")


def _catatan_kaki(atur: Mapping[str, object]) -> str:
    """Tombol kecil ke Sakelar fitur dan Harga & rekening, lalu satu kalimat (mockup). Tautan Aturan honor guru
    ikut hanya bila modul honor hidup (kalau mati halamannya 404 = tautan mati)."""
    honor = ('<a class="%s" href="%s">Buka Aturan honor guru</a>'
             % (admin_pola.KELAS_TOMBOL_BARIS, _e(RUTE_HONOR))) if atur.get("honor_guru_aktif") is True else ""
    return (
        '<div class="aturan-catatan" id="aturan-pindah"><div class="admin-aksi-baca">'
        '<a class="%s" href="%s">Buka Sakelar fitur</a>'
        '<a class="%s" id="harga-harian" href="%s">Harga &amp; rekening</a>%s'
        '<span class="admin-meta">Batas keamanan foto dan coretan tidak diatur di sini.</span>'
        '</div></div>'
        % (admin_pola.KELAS_TOMBOL_BARIS, _e(RUTE_SAKELAR), admin_pola.KELAS_TOMBOL_BARIS,
           _e(harga_ui.RUTE), honor)
    )


def _tambahan_area(id_area: str, atur: Mapping[str, object]) -> str:
    if id_area == "honor-izin":
        return '<p class="admin-meta">%s</p>' % _e(COPY_HONOR_IZIN)
    if id_area == "bintang-guru":
        return '<p class="admin-meta">%s</p>' % _e(COPY_BOBOT_BINTANG)
    return ""


def _kolom_sandi() -> str:
    """Sandi admin untuk Simpan aturan: aksi berat, diminta setiap kali (tidak masuk jendela ingatan)."""
    return ('<label class="aturan-sandi">Sandi admin<input type="password" name="reauth" '
            'autocomplete="current-password" required></label>')


def halaman(atur: Mapping[str, object], token, *, aturan_honor=None, token_honor=None,
            honor_aktif=None) -> str:
    """Halaman Aturan les: angka/teks aturan per area; sakelar dan harga hanya field tersembunyi + catatan.

    Formulir aturan (Ruang Anak sampai Lencana) selesai dengan tombol Simpan aturan. Kartu Honor guru punya
    formulir dan handler sendiri, jadi tidak digabung ke formulir ini; ia tampil sesudahnya.
    """
    if aturan_honor is None:
        aturan_honor = hd.aturan_aktif()
    if honor_aktif is None:
        honor_aktif = hd.aktif()
    tersembunyi = _harga_tersembunyi(atur)
    area = "".join(_kartu_area(id_area, judul, kunci, atur) for id_area, judul, kunci in ATURAN_AREA)
    if token is None:
        form = f'<div class="admin-form">{area}</div><p class="admin-meta">Masuk dengan sesi cookie untuk mengubah.</p>'
    else:
        form = (f'<form method="post" action="{RUTE}" class="admin-form">{vp._hidden(token["csrf"], token["tinjauan"])}'
                f'{tersembunyi}{area}<div class="aturan-kaki">{_kolom_sandi()}<button class="admin-tombol" type="submit">'
                f'Simpan aturan</button></div></form>')
    honor = honor_ui.bagian(aturan_honor, token_honor, aktif=honor_aktif,
                            flag_pengganti=atur.get("pengganti_tawar_aktif") is True,
                            rute_sakelar=RUTE_SAKELAR)
    return f'<div class="aturan-les">{form}{honor}{_catatan_kaki(atur)}</div>'


def _halaman_galat() -> str:
    """Angka aturan tidak terbaca: kartu galat dengan Coba lagi; tanpa formulir dan tanpa kartu honor (mockup)."""
    return '<div class="aturan-les">%s%s</div>' % (admin_pola.galat_kartu(JUDUL_GALAT, KALIMAT_GALAT, RUTE), _catatan_kaki({}))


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
        aktif_honor = hd.aktif()
        aturan_honor = hd.aturan_aktif()
        token_honor = (honor_ui.token(penangan, principal, aturan_honor)
                       if aktif_honor and principal.metode == "cookie" else None)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA as galat:
        _log.warning("Aturan les tidak terbaca: %s", type(galat).__name__)
        return _kirim(penangan, principal, _halaman_galat())
    _kirim(penangan, principal, halaman(atur, token, aturan_honor=aturan_honor,
                                        token_honor=token_honor, honor_aktif=aktif_honor))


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
        harga_validasi.validasi_harga_harian(kandidat, _harga_kelas_aktif(), lomba_paket_katalog.harga_ketat())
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
            raise _SelisihHarian(kunci)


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


def _tujuan_sukses(meta: Mapping[str, object]) -> str:
    """PRG sukses: form harga harian dari Harga & rekening kembali ke sana; Aturan les tetap ke dirinya sendiri."""
    return RUTE_HARGA_TERSIMPAN if meta.get("halaman") == HALAMAN_HARGA else RUTE


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, AKSI_SIMPAN, maksimum_field=MAKS_FIELD_SIMPAN)
    meta = tinjauan["data"]
    if type(meta) is not dict or meta.get("target_id") != "pengaturan" or type(meta.get("target_revisi")) is not int:
        raise PermissionError("Tinjauan tidak cocok.")
    revisi_form = meta["target_revisi"]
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
    h._redirect(penangan, _tujuan_sukses(meta))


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
    except _SelisihHarian as galat:
        _kirim_selisih_harian(penangan, principal, galat)
    except _PesanHarga as galat:
        h._galat(penangan, 400, str(galat))


def _kirim_selisih_harian(penangan, principal, galat: _SelisihHarian) -> None:
    """Galat selisih besar: halaman Harga dibuka lagi dengan centang (impor lokal; admin_harga_http memuat modul ini)."""
    import admin_harga_http
    admin_harga_http.kirim_selisih_harian(penangan, principal, str(galat), galat.medan)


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

"""Renderer murni halaman admin pengaturan rekening tujuan transfer (tanpa I/O, tanpa JS baru).

Nomor rekening hanya tampil ter-mask (empat digit terakhir) dan tidak pernah dipantulkan kembali di form:
admin mengetik ulang nomor setiap perubahan (handler memang menuntut field itu). Copy menyebut semua produk,
tanpa nama sakelar/env dan tanpa istilah lama. Semua nilai dinamis di-escape; waktu ditampilkan dalam WIB.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple

import admin_labels as L
import admin_pola
import nama_akun
from admin_komponen import e
from admin_pesanan_pages import RUTE, RUTE_REKENING
from pesanan_rekening import BATAS_ATAS_NAMA, BATAS_NAMA_BANK, BATAS_NOMOR

JUDUL = "Rekening tujuan transfer"
SUBJUDUL = ("Rekening tujuan transfer untuk semua produk. Nomor tampil ter-mask; perubahan tercatat di audit "
            "hanya sebagai sidik.")
AKSI_UBAH = "ubah_rekening"
KEADAAN_TERISI = "terisi"
KEADAAN_KOSONG = "kosong"
KEADAAN_BELUM_DIPASANG = "belum_dipasang"
DIGIT_TERAKHIR = 4
KARAKTER_TOPENG = "*"

COPY_TRANSFER_HIDUP = "Transfer hidup"
COPY_TRANSFER_TERTUTUP = "Transfer tertutup"
COPY_BELUM_SINGKAT = "Belum diisi"
COPY_HASIL = {"tersimpan": "Rekening tersimpan. Nomor lengkap tidak ditampilkan lagi di halaman ini."}
KODE_HASIL = frozenset(COPY_HASIL)
COPY_BELUM_DIISI = "Belum diisi. Orang tua belum bisa membayar lewat transfer."
COPY_TIDAK_SIAP = (
    "Skema rekening belum dipasang atau database belum siap di server ini. Operator memasangnya lebih dulu "
    "lewat mesin/pesanan_transfer_migrasi.py (lihat docs/production-release.md). Tidak ada yang diubah."
)
COPY_PETUNJUK_NOMOR = (
    "Ketik ulang nomor rekening setiap kali menyimpan: %d sampai %d digit, bukan satu angka berulang."
    % BATAS_NOMOR
)
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah rekening."
COPY_GALAT_ISIAN = (
    "Isian rekening tidak sah. Nama bank %d sampai %d karakter, atas nama %d sampai %d karakter, nomor %d sampai "
    "%d digit dan bukan satu angka berulang; tanpa spasi ganda atau di awal/akhir. Tidak ada yang diubah."
    % (BATAS_NAMA_BANK + BATAS_ATAS_NAMA + BATAS_NOMOR)
)
FIELD_NOMOR_ULANG = "nomor_rekening_ulang"
COPY_GALAT_ULANG = "Ketik ulang nomor rekening harus sama persis dengan nomor rekening. Tidak ada yang diubah."
COPY_GALAT_KONFLIK = (
    "Rekening sudah diubah sejak halaman ini dibuka, atau permintaan ini bentrok dengan catatan yang ada. "
    "Buka ulang halaman rekening, periksa nilai terbaru, lalu coba lagi. Tidak ada yang diubah."
)


def topeng_nomor(nomor: str) -> str:
    """Nomor ter-mask: hanya `DIGIT_TERAKHIR` digit terakhir yang terlihat."""
    return KARAKTER_TOPENG * max(0, len(nomor) - DIGIT_TERAKHIR) + nomor[-DIGIT_TERAKHIR:]


def _hidden(csrf: str, tinjauan: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(csrf), e(tinjauan)))


def _form(keadaan: Mapping, token: Tuple[str, str]) -> str:
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s'
        '<label>Nama bank<input type="text" name="nama_bank" required minlength="%d" maxlength="%d" '
        'autocomplete="off" value="%s"></label>'
        '<label>Nomor rekening<input type="text" name="nomor_rekening" required inputmode="numeric" '
        'pattern="[0-9]*" minlength="%d" maxlength="%d" autocomplete="off"></label>'
        '<p class="admin-meta">%s</p>'
        '<label>Ketik ulang nomor rekening<input type="text" name="%s" required inputmode="numeric" '
        'pattern="[0-9]*" minlength="%d" maxlength="%d" autocomplete="off"></label>'
        '<label>Atas nama<input type="text" name="atas_nama" required minlength="%d" maxlength="%d" '
        'autocomplete="off" value="%s"></label>'
        '<label>Sandi admin<input type="password" name="reauth" required '
        'autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Simpan rekening</button></form>'
        % (RUTE_REKENING, _hidden(*token), BATAS_NAMA_BANK[0], BATAS_NAMA_BANK[1],
           e(keadaan.get("nama_bank", "")), BATAS_NOMOR[0], BATAS_NOMOR[1], e(COPY_PETUNJUK_NOMOR),
           FIELD_NOMOR_ULANG, BATAS_NOMOR[0], BATAS_NOMOR[1],
           BATAS_ATAS_NAMA[0], BATAS_ATAS_NAMA[1], e(keadaan.get("atas_nama", ""))))


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in COPY_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _sakelar_teks(aktif: bool) -> str:
    """Penjelasan status transfer; gerbang lain (funnel, runtime, rekening) tetap ikut menentukan."""
    if aktif:
        return "Pembayaran baru dibuka hanya setelah funnel, runtime produksi, dan rekening terisi."
    return "Pembayaran lewat transfer belum dibuka untuk orang tua."


def halaman(keadaan: Mapping, token: Optional[Tuple[str, str]], *, hasil: Optional[str] = None,
            sakelar_aktif: bool = False, peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Isi halaman rekening: form selalu terbuka di sini, karena halaman ini memang tempat mengubah rekening."""
    return (kartu_ubah(keadaan, token, sakelar_aktif=sakelar_aktif, hasil=hasil, terbuka=True, peta_nama=peta_nama)
            + '<p class="admin-meta"><a class="admin-tautan" href="%s">Kembali ke pesanan</a></p>' % RUTE)


def kartu_ubah(keadaan: Mapping, token: Optional[Tuple[str, str]], *, sakelar_aktif: bool = False,
               hasil: Optional[str] = None, terbuka: bool = False,
               peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Kartu rekening untuk halaman Harga (form terlipat) dan halaman rekening (form terbuka).

    `token` None = baca-saja: tanpa form.
    """
    if not token:
        return _umpan_balik(hasil) + _kartu_baris(
            keadaan, sakelar_aktif, '<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI), peta_nama)
    aksi = ('<details class="admin-rekening-ubah"%s><summary class="%s">%s</summary>'
            '<div class="admin-form-tindakan">%s</div></details>'
            % (" open" if terbuka else "", _kelas_ubah(keadaan), _label_ubah_tutup(keadaan), _form(keadaan, token)))
    return _umpan_balik(hasil) + _kartu_baris(keadaan, sakelar_aktif, aksi, peta_nama)


def kartu_harga_baca(keadaan: Mapping, *, sakelar_aktif: bool = False,
                      peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Kartu rekening untuk halaman Harga tanpa sesi form: satu baris, tautan ke rute rekening, tanpa nomor."""
    aksi = '<a class="admin-tombol admin-tombol-sekunder" href="%s">%s</a>' % (RUTE_REKENING, e(_label_ubah(keadaan)))
    return _kartu_baris(keadaan, sakelar_aktif, aksi, peta_nama)


def _kartu_baris(keadaan: Mapping, sakelar_aktif: bool, aksi: str,
                 peta_nama: Optional[Mapping[str, str]]) -> str:
    """Judul dan subjudul, chip status transfer kecil, aksi di kanan; meta di baris bawahnya. Sama untuk form dan baca-saja."""
    terisi = keadaan["status"] == KEADAAN_TERISI
    subjudul = _subjudul(keadaan) if terisi else COPY_BELUM_DIISI
    meta = _info_revisi(keadaan, peta_nama) if terisi else ""
    bawah = " ".join(e(teks) for teks in (meta, _sakelar_teks(sakelar_aktif)) if teks)
    return ('<section class="admin-kartu admin-rekening-baris" id="rekening">'
            '<div class="admin-rekening-judul"><h2>%s</h2><p class="admin-meta">%s</p></div>%s%s'
            '<p class="admin-meta admin-rekening-meta">%s</p></section>'
            % (e(JUDUL), e(subjudul), _chip_transfer(sakelar_aktif and terisi), aksi, bawah))


def _chip_transfer(aktif: bool) -> str:
    if aktif:
        return admin_pola.chip(COPY_TRANSFER_HIDUP, "baik")
    return admin_pola.chip(COPY_TRANSFER_TERTUTUP, "perhatian")


def _label_ubah_tutup(keadaan: Mapping) -> str:
    """Label tombol lipat: "Ubah/Isi rekening" saat tertutup, "Tutup" saat terbuka (mockup); dipilih CSS lewat [open]."""
    return ('<span class="admin-label-tertutup">%s</span><span class="admin-label-terbuka">Tutup</span>'
            % e(_label_ubah(keadaan)))


def _label_ubah(keadaan: Mapping) -> str:
    return "Ubah rekening" if keadaan["status"] == KEADAAN_TERISI else "Isi rekening"


def _kelas_ubah(keadaan: Mapping) -> str:
    """Isi rekening (belum terisi) memakai tombol utama; Ubah rekening tombol sekunder (mockup Harga & rekening)."""
    if keadaan["status"] == KEADAAN_TERISI:
        return "admin-tombol admin-tombol-sekunder"
    return "admin-tombol"


def _subjudul(keadaan: Mapping) -> str:
    """Bank, nomor ter-mask seperti topeng_nomor (empat digit terakhir), dan atas nama; nomor lengkap tidak tampil."""
    return "%s · %s · a.n. %s · dipakai semua produk" % (
        keadaan["nama_bank"], topeng_nomor(keadaan["nomor"]), keadaan["atas_nama"])


def _info_revisi(keadaan: Mapping, peta_nama: Optional[Mapping[str, str]]) -> str:
    return "Revisi %d, diperbarui %s oleh %s." % (
        keadaan["revisi"], L.tanggal(keadaan["diperbarui"]), nama_akun.nama(keadaan["actor"], peta_nama or {}))


KESIAPAN_GALAT = (True, "Sedang tidak bisa dibaca. Coba muat ulang halaman.")


def ringkas_kesiapan(keadaan: Mapping) -> Tuple[bool, str]:
    """(penting, subjudul) untuk baris Rekening transfer di Kesiapan layanan: bank dan nomor ter-mask saja.

    Nomor lengkap dan atas nama tidak ikut. Belum diisi atau belum dipasang = penting."""
    if keadaan["status"] == KEADAAN_TERISI:
        return False, "%s · %s" % (keadaan["nama_bank"], topeng_nomor(keadaan["nomor"]))
    if keadaan["status"] == KEADAAN_KOSONG:
        return True, COPY_BELUM_SINGKAT
    return KESIAPAN_GALAT


def kartu_tidak_siap() -> str:
    """Pengganti kartu #rekening saat skema/DB rekening belum siap; halaman lain tetap tampil."""
    return ('<section class="admin-kartu admin-galat" id="rekening" role="alert"><h3>%s</h3><p>%s</p></section>'
            % (e(JUDUL), e(COPY_TIDAK_SIAP)))


def halaman_tidak_siap() -> str:
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>Belum siap</h2><p>%s</p></section>'
            % e(COPY_TIDAK_SIAP))

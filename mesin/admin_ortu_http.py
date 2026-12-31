"""Akun orang tua di detail anak admin: kartu dan `POST /admin/siswa/ortu/<aksi>` (plan 24 Des 2026, F5b, Kritis).

Gerbang berurutan, berhenti di langkah pertama yang gagal, tanpa efek: principal admin (bukan admin -> 404 identik
rute tak dikenal); asal sama, CSRF, tinjauan aksi ini, dan sandi admin (`tinjau` tanpa sandi karena tidak menulis
apa pun); field ketat; lalu aturan `admin_ortu_layanan` dalam satu transaksi. Nomor penuh tidak masuk halaman, URL,
log, atau pesan galat; sandi baru tampil sekali di respons `sandi`.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from typing import NamedTuple

import admin_akses_dialog
import admin_anak_pages
import admin_http as h
import admin_ortu_layanan as layanan
import admin_ortu_pages as halaman
import admin_pesanan_aksi as aksi
import admin_pola
import admin_security
import admin_verifikasi_pages as vp
import akun_ortu_store as ortu
import auth
import database
import students
import surel_ortu_alamat
from surel_ortu_dasar import GalatSurelOrtu

_log = logging.getLogger(__name__)

SECTION = "siswa"
AWALAN_AKSI = "admin_ortu_"
COPY_ISIAN = "Isian tidak sah. Isi alasan (paling banyak 200 huruf), lalu coba lagi."
COPY_KONFLIK = layanan.PESAN_BERUBAH
COPY_LAYANAN = ("Perubahan akun orang tua belum selesai. Muat ulang halaman, periksa keadaannya, "
                "lalu ulangi bila perlu.")


class Sasaran(NamedTuple):
    """Akun orang tua dan anak yang terikat di tinjauan bertanda tangan."""
    siswa_id: int
    id_akun: str
    revisi: int


def _alamat(siswa_id: int, pesan: str = "") -> str:
    ekor = "&pesan=" + pesan if pesan else ""
    return "/admin?section=siswa&id=%d&tab=orang_tua%s" % (siswa_id, ekor)


def _pembuat_hidden(akun_admin: dict, sesi: str, csrf: str, meta: dict):
    """`hidden(nama_aksi)` -> field csrf dan tinjauan yang terikat aksi itu."""
    def hidden(nama: str) -> str:
        return vp._hidden(csrf, admin_security.buat_tinjauan(akun_admin, sesi, AWALAN_AKSI + nama, meta))
    return hidden


def _meta_sasaran(siswa_id: int, akun: dict) -> dict:
    return {"siswa_id": siswa_id, "section": SECTION, "target_id": akun["id_akun"],
            "target_revisi": auth.revisi_auth(akun), "target_peran": auth.PERAN_ORANG_TUA}


def _keadaan_sambungan(kon, siswa_id: int, id_akun: str) -> halaman.Sambungan:
    nama = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()[0]
    sejak = kon.execute("SELECT dibuat FROM wali_anak WHERE siswa_id = ? AND dicabut IS NULL",
                        (siswa_id,)).fetchone()[0]
    return halaman.Sambungan(
        nama, admin_anak_pages.samar_wa(ortu.nomor_dari(kon, id_akun)),
        admin_pola.tanggal_wib(sejak + "Z"), len(ortu.anak_dari(kon, id_akun)))


def _isi_kartu(kon, siswa_id: int, pembuat) -> str:
    """Isi kartu menurut keadaan: tersambung, bermasalah, atau belum tersambung (dengan sisa penghapusan)."""
    id_akun = ortu.wali_dari(kon, siswa_id)
    if id_akun is not None:
        akun = auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)
        if akun is None:
            return halaman.bermasalah()
        return halaman.tersambung(_keadaan_sambungan(kon, siswa_id, id_akun), pembuat(_meta_sasaran(siswa_id, akun)))
    isi = halaman.belum_tersambung(pembuat({"siswa_id": siswa_id, "section": SECTION}))
    yatim = layanan.hapus_belum_tuntas(kon, siswa_id)
    if yatim is None:
        return isi
    akun = auth.cari_akun_id(yatim, auth.PERAN_ORANG_TUA)
    return halaman.belum_tuntas(pembuat(_meta_sasaran(siswa_id, akun))) + isi


def kartu(kon, akun_admin: dict, sesi: str, csrf: str, siswa_id: int, pesan: str = "") -> str:
    """Kartu "Akun orang tua" untuk admin bersesi kuki."""
    isi = _isi_kartu(kon, siswa_id, lambda meta: _pembuat_hidden(akun_admin, sesi, csrf, meta))
    ada_murid = bool(students.id_akun_murid_banyak(kon, [siswa_id]))
    return halaman.bungkus(isi, pesan, ada_murid=ada_murid)


# --- POST -----------------------------------------------------------------------------------------------


def _baca_tinjau(penangan, principal) -> tuple:
    """Langkah tinjau: asal sama, CSRF, dan tinjauan; tanpa sandi karena tidak ada yang ditulis."""
    data = admin_security.baca_form(penangan, maksimum_field=aksi.MAKS_FIELD)
    akun = h._akun_principal(principal)
    if akun is None:
        raise PermissionError("Identitas pengelola berubah.")
    sesi = h._wajib_cookie(penangan, principal)
    h._cek_csrf(akun, sesi, data.pop("csrf", None))
    tinjauan = admin_security.periksa_tinjauan(akun, sesi, data.pop("tinjauan", None))
    if tinjauan["aksi"] != AWALAN_AKSI + "tinjau":
        raise PermissionError("Tinjauan tidak cocok.")
    return akun, sesi, tinjauan["data"], data


def _tinjau(penangan, principal) -> None:
    akun_admin, sesi, meta, data = _baca_tinjau(penangan, principal)
    aksi.wajib_field(data, frozenset({"wa", "alasan"}))
    siswa_id = meta["siswa_id"]
    alasan = ortu.alasan_sah(principal.id_akun, data["alasan"])
    with database.buka() as kon:
        nama = layanan.pastikan_belum_tersambung(kon, siswa_id)
        id_akun = layanan.cari_dari_nomor(kon, data["wa"])
        nomor = admin_anak_pages.samar_wa(ortu.nomor_dari(kon, id_akun))
        anak_lain = len(ortu.anak_dari(kon, id_akun))
        terbukti = ortu.nomor_terbukti(kon, id_akun)
    pembuat = _pembuat_hidden(akun_admin, sesi, h._csrf(akun_admin, sesi),
                              _meta_sasaran(siswa_id, layanan.akun_ortu(id_akun)))
    isi = halaman.tinjauan_sambung(nama, nomor, anak_lain, alasan, pembuat("sambung"), _alamat(siswa_id),
                                   sandi_disetel=not terbukti)
    h._kirim_privat(penangan, h._halaman_admin(principal, SECTION, isi, penangan=penangan,
                                               judul="Tinjau sambungan"))


def _sasaran(tinjauan: dict) -> Sasaran:
    meta = tinjauan["data"]
    if meta.get("target_peran") != auth.PERAN_ORANG_TUA:
        raise PermissionError("Tinjauan tidak cocok.")
    return Sasaran(meta["siswa_id"], meta["target_id"], meta["target_revisi"])


def _terima(penangan, principal, nama: str, *tambahan: str) -> tuple:
    tinjauan, data = aksi.terima_form(penangan, principal, AWALAN_AKSI + nama)
    aksi.wajib_field(data, frozenset({"alasan", *tambahan}))
    return _sasaran(tinjauan), data


def _ubah(kerja) -> object:
    """Jalankan `kerja(kon, kini)` dalam satu transaksi tulis."""
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        return kerja(kon, int(time.time()))


def _kirim_sandi(penangan, principal, siswa_id: int, nomor: str, sandi: str, kabar: str) -> None:
    """Sandi baru tampil sekali di respons ini."""
    kembali = _alamat(siswa_id)
    isi = admin_akses_dialog.latar(kabar, kembali)
    isi += admin_akses_dialog.render_sandi_baru(nomor, sandi, kembali=kembali, penerima=halaman.PENERIMA)
    h._kirim_akses(principal, penangan, SECTION, isi, judul="Sandi baru akun orang tua")


def _sambung(penangan, principal) -> None:
    t, data = _terima(penangan, principal, "sambung")

    def sambungkan(kon, kini):
        sandi_baru = layanan.sambung(kon, t.id_akun, t.revisi, t.siswa_id, principal.id_akun, data["alasan"], kini)
        return admin_anak_pages.samar_wa(ortu.nomor_dari(kon, t.id_akun)), sandi_baru

    nomor, sandi = _ubah(sambungkan)
    if sandi is None:
        return h._redirect(penangan, _alamat(t.siswa_id, "ortu-sambung"))
    _kirim_sandi(penangan, principal, t.siswa_id, nomor, sandi, halaman.KABAR_SAMBUNG_SANDI % nomor)


def _lepas(penangan, principal) -> None:
    t, data = _terima(penangan, principal, "lepas")
    _ubah(lambda kon, kini: layanan.lepas(
        kon, t.id_akun, t.revisi, t.siswa_id, principal.id_akun, data["alasan"], kini))
    h._redirect(penangan, _alamat(t.siswa_id, "ortu-lepas"))


def _setel_sandi(penangan, principal) -> None:
    t, data = _terima(penangan, principal, "sandi")

    def setel(kon, kini):
        sandi_baru = layanan.setel_sandi(
            kon, t.id_akun, t.revisi, t.siswa_id, principal.id_akun, data["alasan"], kini)
        return admin_anak_pages.samar_wa(ortu.nomor_dari(kon, t.id_akun)), sandi_baru

    nomor, sandi = _ubah(setel)
    _kirim_sandi(penangan, principal, t.siswa_id, nomor, sandi, halaman.KABAR_SANDI % nomor)


def _ganti_nomor(penangan, principal) -> None:
    t, data = _terima(penangan, principal, "nomor", "wa")
    _ubah(lambda kon, kini: layanan.ganti_nomor(
        kon, t.id_akun, t.revisi, t.siswa_id, data["wa"], principal.id_akun, data["alasan"], kini))
    h._redirect(penangan, _alamat(t.siswa_id, "ortu-nomor"))


def _hapus_surel(id_akun: str) -> None:
    """Sesudah akun terhapus; gagal tidak membatalkan (sapuan yatim membereskan), hanya jenis galat yang dicatat."""
    try:
        surel_ortu_alamat.hapus(id_akun)
    except (GalatSurelOrtu, ValueError) as galat:
        _log.warning("alamat email orang tua belum terhapus: %s", type(galat).__name__)


def _hapus(penangan, principal) -> None:
    """DB dulu (commit), baru akun di `sandi.json`; urutan ini yang membuat pengulangan selalu aman."""
    t, data = _terima(penangan, principal, "hapus")
    _ubah(lambda kon, kini: layanan.hapus_data(
        kon, t.id_akun, t.revisi, principal.id_akun, data["alasan"], kini))
    auth.hapus_akun_orang_tua(t.id_akun)
    _hapus_surel(t.id_akun)
    h._redirect(penangan, _alamat(t.siswa_id, "ortu-hapus"))


_PENANGAN = {
    "tinjau": _tinjau, "sambung": _sambung, "lepas": _lepas, "sandi": _setel_sandi, "nomor": _ganti_nomor,
    "hapus": _hapus,
}


def _jalankan(penangan, principal, proses) -> None:
    """Penolakan aturan dikirim dengan pesannya; galat layanan dicatat tipenya saja lalu dipetakan."""
    try:
        proses(penangan, principal)
    except layanan.Penolakan as galat:
        h._galat(penangan, galat.kode, galat.pesan)
    except GalatSurelOrtu as galat:  # alamat email tidak bisa dihapus: sandi tidak disetel, transaksi digulung
        _log.error("Aksi akun orang tua gagal: %s", type(galat).__name__)
        h._galat(penangan, 503, COPY_LAYANAN)
    except (sqlite3.Error, OSError) as galat:
        _log.error("Aksi akun orang tua gagal: %s", type(galat).__name__)
        raise


def tangani_post(penangan, jalur: str) -> bool:
    if not jalur.startswith(halaman.RUTE_DASAR):
        return False
    proses = _PENANGAN.get(jalur[len(halaman.RUTE_DASAR):])
    if proses is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _jalankan(penangan, principal, proses), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True

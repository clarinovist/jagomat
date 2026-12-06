"""Rute admin POST `/admin/guru/penghargaan`: beri penghargaan "Guru bintang" ke Guru terbaik bulan berjalan.

Non-admin = 404 identik rute tak dikenal. Pola sama dengan `admin_guru_kontak_http` (CSRF, tinjauan terikat aksi dan
sesi, sandi ulang). Target guru hanya dari tinjauan (`target_id`). Server menghitung ulang peringkat memakai pembaca
yang sama dengan kartu; target yang bukan Guru terbaik peringkat 1 atau tidak aktif ditolak tanpa tulis. Satu baris
per guru per bulan (idempotent). Bahan kolom penghargaan di kartu juga disiapkan di sini; token hanya lewat sesi berkuki.
"""
from __future__ import annotations

import admin_guru_akun as G
import admin_guru_akun_pages as P
import admin_guru_baca as B
import admin_guru_bintang_pages as bintang_ui
import admin_http as h
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import auth
import bintang_guru_baca as bgb
import database
import guru_penghargaan as GP
import pesanan_alur as alur

RUTE = "/admin/guru/penghargaan"
AKSI_PENGHARGAAN = "admin_guru_penghargaan"
SECTION = "guru"
COPY_BUKAN_TERBAIK = "Penghargaan hanya bisa diberikan kepada Guru terbaik bulan ini."
COPY_KONFLIK = "Data akun guru berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Penghargaan belum bisa dicatat. Coba lagi sebentar."


AWAL_JUDUL = "Guru bintang"


def bulan_kode(kini: str) -> str:
    """Bulan WIB yang memuat `kini` (waktu baku UTC naif) sebagai `YYYY-MM`; isian tak sah = ValueError."""
    return bgb.bulan_dari(kini).awal_wib[:7]


def judul_untuk(bulan: str) -> str:
    """`2026-12` -> "Guru bintang Desember"; nama bulan dari daftar yang sama dengan label kartu."""
    return "%s %s" % (AWAL_JUDUL, bgb.BULAN[int(bulan[5:7]) - 1])


def kondisi_daftar(penangan, principal, kon, bintang, sekarang: str) -> bintang_ui.KondisiPenghargaan:
    """Bahan kolom penghargaan kartu Guru terbaik: bulan berjalan, guru yang sudah diberi, dan token untuk Peringkat 1."""
    bulan = bulan_kode(sekarang)
    sudah = GP.sudah(kon, bulan)
    token = None
    if bintang is not None and bintang.terbaik and bintang.terbaik[0] not in sudah:
        token = _token_untuk(penangan, principal, bintang.terbaik[0])
    return bintang_ui.KondisiPenghargaan(bulan, judul_untuk(bulan), sudah, token)


def _token_untuk(penangan, principal, id_akun: str):
    """(csrf, tinjauan) untuk Guru terbaik; None bila sesi tidak berkuki atau target tidak sah."""
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    target = h._target_akun(id_akun)
    if akun is None or target is None or target.get("peran") != "guru":
        return None
    tinjauan = admin_security.buat_tinjauan(akun, sesi, AKSI_PENGHARGAAN, {
        "target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target),
        "target_peran": "guru", "section": SECTION,
    })
    return h._csrf(akun, sesi), tinjauan


def _guru_terverifikasi(kon, id_akun, revisi, akun, mentah) -> G.GuruRingkas:
    if not auth.id_akun_sah(id_akun) or type(revisi) is not int:
        raise LookupError("guru tidak ada")
    target = h._target_akun(id_akun)
    if target is None or target.get("peran") != "guru":
        raise LookupError("guru tidak ada")
    guru = G.satu_guru(kon, akun, mentah, id_akun)
    if guru is None:
        raise LookupError("guru tidak ada")
    if auth.revisi_auth(target) != revisi:
        raise admin_store.KonflikOperasi("akun berubah")
    return guru


def _pastikan_guru_terbaik(bintang, guru: G.GuruRingkas) -> None:
    """Guru harus aktif dan tepat peringkat 1 bulan ini; selain itu ValueError (400) tanpa tulis."""
    if bintang is None or guru.nonaktif or not bintang.terbaik or bintang.terbaik[0] != guru.id_akun:
        raise ValueError("bukan guru terbaik")


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, AKSI_PENGHARGAAN)
    aksi.wajib_field(data, frozenset())
    meta = tinjauan["data"]
    if meta.get("target_peran") != "guru":
        raise LookupError("guru tidak ada")
    kini = alur.waktu_sekarang()
    bulan = bulan_kode(kini)
    with database.buka() as kon:
        akun, mentah = auth.muat_akun(), auth.muat_sandi()
        guru = _guru_terverifikasi(kon, meta.get("target_id"), meta.get("target_revisi"), akun, mentah)
        bintang = B.baca_daftar(kon, akun, mentah, path_admin=h._path_admin(), sekarang=kini).bintang
        _pastikan_guru_terbaik(bintang, guru)
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(GP.SKEMA)
        GP.beri(kon, guru.id_akun, bulan, judul_untuk(bulan), principal.id_akun, kini)
        kon.commit()
    h._redirect(penangan, P.RUTE + "&pesan=" + bintang_ui.PESAN_PENGHARGAAN)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(
        penangan,
        lambda: _simpan(penangan, principal),
        copy_konflik=COPY_KONFLIK,
        copy_isian=COPY_BUKAN_TERBAIK,
        copy_layanan=COPY_LAYANAN,
    )
    return True

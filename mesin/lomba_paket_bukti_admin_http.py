"""Rute admin bukti Paket Lomba: `/admin/bukti-lomba/verifikasi`, `/bukti`, `/setujui`, `/tolak`.

Aturan sama dengan verifikasi Latihan Harian: CSRF + tinjauan bertanda tangan + sandi admin; order dan bukti yang dilihat
hanya dari tinjauan, `admin_id` dari sesi. Selain admin = 404 rute tak dikenal sebelum DB disentuh. Tidak bergantung
sakelar Lomba, supaya bukti yang sudah masuk tetap bisa diputuskan. Setujui menyalakan Mode Lomba di transaksi yang sama.
"""
from __future__ import annotations

import admin_http as h
import admin_pembayaran_semua as bayar_semua
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_security
import admin_verifikasi_browser
import admin_verifikasi_http as umum
import admin_verifikasi_pages as vp
import alasan_tolak
import bukti_berkas
import database
import harian_langganan_admin_http as harian
import lomba_paket_berkas as berkas
import lomba_paket_bukti_admin_pages as ui
import lomba_paket_dasar as dasar
import lomba_paket_putusan as putusan
import nominal_kembar
import pembayaran_lanjutan
import pesanan
import pesanan_alur as alur
from schema_transfer import BATAS_UKURAN_BUKTI, MIME_BUKTI

_AKSI_POST = {ui.RUTE_SETUJUI: ui.AKSI_SETUJUI, ui.RUTE_TOLAK: ui.AKSI_TOLAK}


def _kirim(penangan, principal, isi: str, kode: int = 200, *, jejak: str = "", skrip: str = "") -> None:
    if h._principal_admin(penangan) != principal:
        return h._tidak_ada(penangan)
    h._kirim_privat(penangan, h._halaman_admin(
        principal, ui.SECTION, isi, penangan=penangan, skrip=True, judul=ui.JUDUL, subjudul=ui.SUBJUDUL, jejak=jejak,
        skrip_tambahan=skrip), kode, skrip=True, skrip_tambahan=skrip)


def _muat_bukti(bukti_id):
    """(mime, isi) bukti yang cocok dengan ledger; None bila id tak dikenal atau berkas hilang; rusak = BuktiBerkasError."""
    with database.buka() as kon:
        meta = putusan.bukti_meta(kon, bukti_id)
    if meta is None:
        return None
    try:
        with berkas.buka(meta["berkas"]) as sumber:
            isi = sumber.read(BATAS_UKURAN_BUKTI + 1)
    except FileNotFoundError:
        return None
    except OSError:
        raise bukti_berkas.BuktiBerkasError("berkas bukti tidak bisa dibuka") from None
    if (meta["mime"] not in MIME_BUKTI or len(isi) != meta["ukuran"]
            or bukti_berkas.mime_dari_isi(isi) != meta["mime"]):
        raise bukti_berkas.BuktiBerkasError("berkas bukti tidak cocok dengan catatan")
    return meta["mime"], isi


def _forms(penangan, principal, detail):
    """Token Setujui/Tolak hanya untuk order menunggu dan sesi berkuki."""
    if principal.metode != "cookie" or detail["status"] != dasar.STATUS_MENUNGGU:
        return None
    akun, sesi = h._akun_principal(principal), h._wajib_cookie(penangan, principal)
    isi = {"target_id": detail["order_id"], "target_revisi": detail["bukti_terakhir_id"]}
    return {nama: (h._csrf(akun, sesi), admin_security.buat_tinjauan(akun, sesi, kode, isi))
            for nama, kode in (("setujui", ui.AKSI_SETUJUI), ("tolak", ui.AKSI_TOLAK))}


def _get_detail(penangan, principal) -> None:
    try:
        query = h._query(penangan, diizinkan={"order", "bukti"})
        order_id, bukti_id = dasar.periksa_order_id(query.get("order")), umum._bukti_query(query)
    except (ValueError, pesanan.PesananDataTidakSah):
        return h._tidak_ada(penangan)
    kini = alur.waktu_sekarang()
    try:
        with database.buka() as kon:
            detail = putusan.detail(kon, order_id, kini)
        forms = None if detail is None else _forms(penangan, principal, detail)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except harian._GALAT_BACA:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    if detail is None:
        return h._tidak_ada(penangan)
    siswa_id = detail["siswa_id"]
    anak = vp.label_anak(bayar_semua.nama_anak((siswa_id,)).get(siswa_id), siswa_id)
    kembar = detail["status"] == dasar.STATUS_MENUNGGU and nominal_kembar.lain("lomba", detail["nominal"], kini)
    _kirim(penangan, principal, ui.halaman_detail(
        detail, forms, anak=anak, sandi=h._kolom_sandi(penangan, principal, ui.AKSI_SETUJUI),
        baca_saja=principal.metode != "cookie", kembar=kembar, sekarang=umum._sekarang_epoch(kini), bukti_id=bukti_id,
        lanjut=umum.bukti_berikutnya(h._path_admin(), kini, order_id),
        berkas_rusak=umum._berkas_rusak(detail, bukti_id, _muat_bukti)),
        jejak=vp.remah_bukti(anak), skrip=admin_verifikasi_browser.SKRIP_KUNCI_SETUJU)


def _get_bukti(penangan, principal) -> None:
    try:
        bukti_id, unduh = umum._query_bukti(penangan)
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        muat = _muat_bukti(bukti_id)
    except bukti_berkas.BuktiBerkasError:
        return _kirim(penangan, principal, umum.ui.halaman_bukti_rusak(), 503)
    except harian._GALAT_BACA:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    if muat is None:
        return _kirim(penangan, principal, umum.ui.halaman_bukti_tidak_tersedia(), 404)
    if h._principal_admin(penangan) != principal:
        return h._tidak_ada(penangan)
    umum._kirim_bukti(penangan, muat[0], muat[1], unduh)


def tangani_get(penangan, jalur) -> bool:
    if jalur not in (ui.RUTE_VERIFIKASI, ui.RUTE_BUKTI):
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    (_get_detail if jalur == ui.RUTE_VERIFIKASI else _get_bukti)(penangan, principal)
    return True


def _putuskan(penangan, principal, jalur: str) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, _AKSI_POST[jalur])
    setuju = jalur == ui.RUTE_SETUJUI
    if setuju:
        aksi.wajib_field(data, frozenset(), opsional=frozenset())
    else:
        aksi.wajib_field(data, alasan_tolak.FIELD_WAJIB, opsional=alasan_tolak.FIELD_OPSIONAL)
    alasan = None if setuju else alasan_tolak.susun_alasan(data)
    order_id, dilihat = dasar.periksa_order_id(tinjauan["data"].get("target_id")), harian._bukti_dilihat(tinjauan)
    kode = ui.HASIL_SETUJU
    with database.buka() as kon:
        if setuju:
            putusan.setujui(kon, order_id, principal.id_akun, alur.waktu_sekarang(), bukti_dilihat=dilihat)
        else:
            kode = pembayaran_lanjutan.kode_tolak(ui.HASIL_TOLAK, putusan.tolak(
                kon, order_id, principal.id_akun, alasan, alur.waktu_sekarang(), bukti_dilihat=dilihat))
    h._redirect(penangan, "%s&hasil=%s" % (ui.RUTE_KOTAK_MASUK, kode))


def tangani_post(penangan, jalur) -> bool:
    if jalur not in _AKSI_POST:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _putuskan(penangan, principal, jalur), copy_konflik=ui.COPY_GALAT_KONFLIK,
                       copy_isian=alasan_tolak.COPY_GALAT_ALASAN if jalur == ui.RUTE_TOLAK else daftar_ui.COPY_GALAT_ISIAN)
    return True

"""Rute murid jadwal Private otomatis (Fase 4, K-A): kartu pilihan di /murid/paket dan POST kunci jadwal.

Dipanggil `kelas_murid_http` setelah gerbang sakelar PAKET_BELAJAR, sesi anak, rekening, dan PIN tirai (sama dengan pola
K1). Gerbang fitur `private_otomatis_aktif()` (konstanta + sakelar Pengaturan les, bawaan MATI): mati = kartu pola K1
lama dan POST 404 murid identik tanpa efek. Order TIDAK pernah dari form: diturunkan dari (akun sesi, anak sesi) di dalam
transaksi kunci. Form persis `{token, pilihan}`. Jam penuh saat dikunci = 409 berpesan + antrean "Perlu admin" (admin
menghubungi dalam 24 jam). Baca gagal-diam: kartu hilang, halaman tetap utuh.
"""
from __future__ import annotations

import logging
from typing import Callable, Optional

import admin_store
import database
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_pola_http as jpp
import jadwal_store as js
import kelas_dasar as kd
import kelas_pages as halaman
import kelas_private_pages as priv
import kode_murid
import orang_tua_pintu as pintu
import pesanan_alur as alur
import pesanan_dasar as d
import pesanan_http
import support_settings
from kontak_http import _alihkan, _baca_form

_log = logging.getLogger(__name__)
PRIVATE_OTOMATIS_AKTIF = True
KEPERLUAN_JADWAL = "mengatur jadwal atau kelompok les"
AKHIR_JADWAL = " Hari dan jam yang cocok: "
JUDUL_PENUH = "Jam itu baru saja penuh"
COPY_PENUH = ("Jam yang Anda pilih baru saja terisi. Tidak ada yang dikunci. Admin akan menghubungi Anda lewat "
              "WhatsApp dalam 24 jam untuk mencarikan jadwal, atau pilih jam lain di halaman paket.")


def aktif() -> bool:
    if PRIVATE_OTOMATIS_AKTIF is not True:
        return False
    import guru_jadwal_tetap_aturan
    import pengaturan_les
    return guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif() and pengaturan_les.nilai("private_otomatis_aktif") is True


def _kode_murid_aman(siswa_id: int) -> Optional[str]:
    try:
        with database.buka() as kon:
            return kode_murid.ambil(kon, siswa_id)
    except Exception as galat:  # noqa: BLE001 - pesan tetap terkirim tanpa kode
        _log.warning("kode murid untuk pesan admin tidak terbaca: %s", type(galat).__name__)
        return None


def tautan_admin(siswa_id: int) -> Optional[str]:
    """WhatsApp admin dengan pesan siap kirim untuk mengatur jadwal; None bila nomor dukungan belum ada."""
    try:
        dukungan = support_settings.baca_publik()
    except Exception:  # noqa: BLE001 - kartu tetap tampil tanpa tautan admin
        return None
    if dukungan is None:
        return None
    return pintu.href_wa_anak(dukungan.whatsapp_url, KEPERLUAN_JADWAL, _kode_murid_aman(siswa_id), AKHIR_JADWAL)


def kartu_untuk(akun_id: str, siswa_id: int, kini: str, token_untuk) -> str:
    if not aktif():
        return jpp.kartu_untuk(akun_id, siswa_id, kini, token_untuk)
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            oid, pilihan = oto.pilihan_untuk(kon, akun_id, siswa_id, kini)
    except jpp.GALAT_LAYANAN:
        return ""
    if oid is None:
        return ""
    import kelas_murid_baca as murid  # impor malas: hindari siklus dengan halaman murid
    return priv.kartu_otomatis(pilihan, token_untuk, tautan_admin(siswa_id), nama_anak=murid._nama_anak_aman(siswa_id),
                               materi_awal=murid._materi_awal_aman(siswa_id))


def _ke_daftar_paket() -> str:
    return halaman.RUTE


def post_kunci(penangan, principal, siswa_id: int, tujuan_sesudah: Callable[[], str] = _ke_daftar_paket) -> None:
    """Kunci jadwal otomatis; `tujuan_sesudah` dipanggil SETELAH transaksi tersimpan (tujuan pengalihan)."""
    if not aktif():
        jpp._tidak_ada(penangan)
        return
    if not pesanan_http._izinkan(penangan, principal):
        pesanan_http._tolak_laju(penangan)
        return
    data = _baca_form(penangan)
    if data is None or set(data) != {"token", "pilihan"}:
        penangan._tolak_isian()
        return
    if not pesanan_http.token_sah(principal, penangan._ambil_token(), priv.AKSI_OTOMATIS, data["token"]):
        penangan._tolak_isian(403)
        return
    kini = kd.ke_baku(alur.waktu_sekarang())
    try:
        with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
            oid = oto.bc.order_boleh_mengajukan(kon, principal.id_akun, siswa_id, kini)
            if oid is None:
                raise d.PesananTidakDitemukan()
            oto.kunci_order(kon, oid, data["pilihan"], kini, aktor=principal.id_akun, akun_id=principal.id_akun,
                            siswa_id=siswa_id)
    except jd.JadwalPenuh:
        _catat_penuh(principal.id_akun, siswa_id, data["pilihan"], kini)
        jpp._info(penangan, JUDUL_PENUH, COPY_PENUH, jpp.KODE_KONFLIK, ("jam", "amber"))
        return
    except jpp.GALAT_LAYANAN as galat:
        jpp._balas_galat(penangan, galat, jpp.JUDUL_GAGAL_AJUKAN, jpp.COPY_KONFLIK_AJUKAN)
        return
    _tutup_minta(principal.id_akun, siswa_id, kini)
    _alihkan(penangan, tujuan_sesudah())


def _order(akun_id: str, siswa_id: int, kini: str) -> Optional[str]:
    with js.buka(admin_store.BAWAAN) as kon:
        return oto.bc.order_boleh_mengajukan(kon, akun_id, siswa_id, kini)


def _catat_penuh(akun_id: str, siswa_id: int, kode: str, kini: str) -> None:
    try:
        oid = _order(akun_id, siswa_id, kini)
        hari_a, hari_b, jam = oto.urai_kode(kode)
        if oid is not None:
            oto.catat_minta_admin(oid, oto.JENIS_JAM_PENUH, oto.pola.teks_pola(hari_a, hari_b, jam), kini)
    except (jpp.GALAT_LAYANAN + (dsr.GalatJadwalPrivate,)) as galat:
        _log.warning("permintaan admin jam penuh tidak tercatat: %s", type(galat).__name__)


def _tutup_minta(akun_id: str, siswa_id: int, kini: str) -> None:
    """Jadwal terkunci: tutup permintaan "jam penuh" lama order itu (bila ada). Gagal = dicatat, tidak membatalkan."""
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            baris = kon.execute("SELECT order_id FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id "
                                "WHERE o.akun_id=? AND o.siswa_id=? ORDER BY p.dibuat DESC LIMIT 1",
                                (akun_id, siswa_id)).fetchone()
        if baris is not None:
            oto.tutup_minta_order(baris[0], oleh=oto.PELAKU_SISTEM, kini=kini)
    except (jpp.GALAT_LAYANAN + (dsr.GalatJadwalPrivate,)) as galat:
        _log.warning("permintaan admin tidak tertutup: %s", type(galat).__name__)

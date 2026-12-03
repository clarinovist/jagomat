"""Rute admin nonaktifkan / aktifkan kembali guru (/admin/guru/nonaktifkan, /admin/guru/aktifkan).

Non-admin = 404 identik rute tak dikenal sebelum data dibaca. GET menampilkan konfirmasi (query hanya `id`); POST memakai pola
uang admin (`aksi.terima_form`: CSRF, tinjauan terikat aksi dan sesi, sandi ulang). Target hanya dari tinjauan bertanda tangan
(field `id` di form harus sama). Perubahan = satu tulis atomik berkas akun (`guru_status`): `dinonaktifkan` + revisi_auth naik.
Koordinator lembaga ditolak. Sukses = PRG ke halaman guru. Tanpa kredensial di respons.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from typing import Optional

import admin_guru_akun as G
import admin_guru_akun_pages as P
import admin_guru_serah as sr
import admin_guru_serah_pages as srui
import admin_guru_status_pages as ui
import admin_http as h
import admin_pembayaran_semua as bayar_semua
import admin_penempatan_pages as penempatan_ui
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import auth
import database
import guru_status
import guru_status_jurnal
import jadwal_admin_http as jah
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_dasar as kd
import pesanan_alur as alur

_log = logging.getLogger(__name__)

SECTION = "guru"
KUNCI_QUERY = frozenset({"id"})
FORM_ID = frozenset({ui.FIELD_ID})
RUTE_AKSI = {ui.RUTE_NONAKTIFKAN: (ui.AKSI_NONAKTIFKAN, True), ui.RUTE_AKTIFKAN: (ui.AKSI_AKTIFKAN, False)}
FORM_PINDAH = frozenset({srui.FIELD_ID, srui.FIELD_TUJUAN})
FORM_PINDAH_SEMUA = frozenset({srui.FIELD_ID})
COPY_KONFLIK_PINDAH = ("Guru tujuan sudah tidak kosong atau butir ini sudah pindah. Buka ulang halaman, lalu coba lagi. "
                       "Tidak ada yang diubah.")


class _Tolak(ValueError):
    """Perintah ditolak dengan pesan Bahasa Indonesia tetap (400)."""


def _principal_pengelola(penangan):
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
    return principal


def _kirim(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=ui.JUDUL, subjudul=ui.SUBJUDUL), skrip=True)


def _guru(id_akun) -> Optional[G.GuruRingkas]:
    if not auth.id_akun_sah(id_akun):
        return None
    with database.buka() as kon:
        return G.satu_guru(kon, auth.muat_akun(), auth.muat_sandi(), id_akun)


def _periksa_keadaan(guru: Optional[G.GuruRingkas], nonaktifkan: bool) -> G.GuruRingkas:
    """Guru harus ada; nonaktifkan: guru aktif bukan koordinator; aktifkan: guru nonaktif-admin."""
    if guru is None:
        raise LookupError("guru tidak ada")
    if nonaktifkan and guru.nonaktif or not nonaktifkan and not guru.nonaktif:
        raise _Tolak(ui.COPY_TIDAK_BISA)
    if nonaktifkan and guru.peran_lembaga == G.PERAN_KOORDINATOR:
        raise _Tolak(ui.COPY_TAHAN_KOORDINATOR % guru.lembaga)
    return guru


def _alasan_tahan(guru: G.GuruRingkas, nonaktifkan: bool) -> Optional[str]:
    """Alasan tampilan tanpa form (koordinator); keadaan lain yang tidak cocok = _Tolak."""
    try:
        _periksa_keadaan(guru, nonaktifkan)
    except _Tolak as galat:
        if nonaktifkan and not guru.nonaktif and guru.peran_lembaga == G.PERAN_KOORDINATOR:
            return str(galat)
        raise
    return None


def _token(penangan, principal, guru: G.GuruRingkas, aksi_kode: str):
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    target = auth.cari_akun(guru.pengguna)
    if akun is None or target is None or target.get("id_akun") != guru.id_akun:
        raise LookupError("guru tidak ada")
    tinjauan = admin_security.buat_tinjauan(akun, sesi, aksi_kode, {
        "target_id": guru.id_akun, "target_revisi": auth.revisi_auth(target), "target_peran": "guru", "section": SECTION})
    return h._csrf(akun, sesi), tinjauan


_GALAT_SERAH = (sr.RiwayatTakTerbaca, dsr.GalatJadwalPrivate, admin_store.StoreBelumSiap, OSError, sqlite3.Error)


def _kini() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _label_anak(siswa_id, nama: dict) -> str:
    if siswa_id is None:
        return "Anak"
    return ("%s (#%d)" % (nama[siswa_id], siswa_id)) if nama.get(siswa_id) else "Anak #%d" % siswa_id


def _sub(item: "sr.Item") -> str:
    awal = penempatan_ui.waktu_pendek(item.pertemuan[0][1])
    sisa = "%d pertemuan belum mulai, berikutnya %s WIB" % (len(item.pertemuan), awal)
    return sisa if item.jenis == sr.JENIS_PRIVATE else "%d anak · %s" % (item.anggota, sisa)


def _bagian_serah(penangan, principal, guru: G.GuruRingkas):
    """(HTML serah-terima, masih ada butir). Hanya membaca; token per butir Private mengikat guru dan order."""
    guru_sah = jah.guru_map()
    kini = _kini()
    with js.buka(admin_store.BAWAAN) as kon:
        serah = sr.baca_serah(kon, guru.id_akun, kini, guru_sah)
        otomatis = _kartu_otomatis(kon, guru.id_akun, kini)
    nama = bayar_semua.nama_anak(frozenset(i.siswa_id for i in serah.items if i.siswa_id is not None))
    serah_aktif = _serah_terima_aktif()
    baris = []
    for i in serah.items:
        row = {"jenis": i.jenis, "ref": i.ref, "sub": _sub(i), "saran": i.saran}
        if i.jenis == sr.JENIS_PRIVATE:
            row.update(label=_label_anak(i.siswa_id, nama), calon=[(g, guru_sah[g]) for g in i.calon], serah=serah_aktif,
                       token=jah.bentuk_token(penangan, principal, srui.AKSI_PINDAH,
                                              {"target_id": guru.id_akun, "order_id": i.ref}))
        else:
            row.update(label=i.nama_kelompok)
        baris.append(row)
    semua = jah.bentuk_token(penangan, principal, srui.AKSI_PINDAH_SEMUA, {"target_id": guru.id_akun})
    jumlah = sum(1 for i in serah.items if i.jenis == sr.JENIS_PRIVATE)
    return (srui.bagian_serah(guru.id_akun, baris, serah.sisa_sesi, semua, jumlah_private=jumlah) + otomatis,
            serah.memegang)


def _serah_terima_aktif() -> bool:
    import guru_notifikasi_dasar as nd
    return nd.aktif()


def _tanggal_bayar_honor() -> Optional[int]:
    """Tanggal bayar honor bila sakelar honor hidup; None bila mati atau aturan tak terbaca (baris honor tidak tampil)."""
    import guru_honor_dasar as honor
    try:
        return int(honor.aturan_aktif()["tanggal_bayar"]) if honor.aktif() else None
    except (sqlite3.Error, OSError, KeyError, TypeError, ValueError) as galat:
        _log.warning("Aturan honor tidak terbaca: %s", type(galat).__name__)
        return None


def _kartu_otomatis(kon, guru_id: str, kini: str) -> str:
    """Kartu "Yang terjadi otomatis" (hanya membaca). Riwayat tak terbaca = baris netral, halaman tetap tampil."""
    try:
        terakhir, terbaca = sr.terakhir_mengajar(kon, guru_id, kini), True
    except (sqlite3.Error, OSError, KeyError, ValueError) as galat:
        _log.warning("Tanggal terakhir mengajar tidak terbaca: %s", type(galat).__name__)
        terakhir, terbaca = None, False
    label = penempatan_ui.waktu_pendek(terakhir) if terakhir else None
    return srui.kartu_otomatis(label, terbaca=terbaca, tanggal_bayar=_tanggal_bayar_honor(),
                               serah_aktif=_serah_terima_aktif())


def _get(penangan, principal, rute: str) -> None:
    aksi_kode, nonaktifkan = RUTE_AKSI[rute]
    try:
        query = h._query(penangan, diizinkan=KUNCI_QUERY)
        guru = _guru(query.get("id"))
        if guru is None:
            raise LookupError("guru tidak ada")
        tahan = _alasan_tahan(guru, nonaktifkan)
        token = None if tahan else _token(penangan, principal, guru, aksi_kode)
    except (ValueError, LookupError):
        return h._tidak_ada(penangan)
    except PermissionError:
        return h._galat(penangan, 403, ui.COPY_TANPA_SESI)
    serah, tertahan = "", False
    if nonaktifkan and token and not tahan:
        try:
            serah, tertahan = _bagian_serah(penangan, principal, guru)
        except _GALAT_SERAH as galat:
            _log.error("Serah-terima guru gagal dibaca: %s", type(galat.__cause__ or galat).__name__)
            return h._galat(penangan, 503, ui.COPY_SERAH_GAGAL)
    _kirim(penangan, principal, ui.halaman_konfirmasi(guru, nonaktifkan=nonaktifkan, token=token, tahan=tahan,
                                                      serah=serah, tertahan=tertahan))


def _terapkan(principal, guru: G.GuruRingkas, revisi: int, nonaktifkan: bool) -> None:
    try:
        if nonaktifkan:
            revisi_baru = guru_status.nonaktifkan(guru.id_akun, revisi, principal.id_akun, int(time.time()))
        else:
            revisi_baru = guru_status.aktifkan(guru.id_akun, revisi)
    except guru_status.StatusBerubah:
        raise admin_store.KonflikOperasi("akun berubah") from None
    except guru_status.StatusDitolak:
        raise _Tolak(ui.COPY_TIDAK_BISA) from None
    _catat_jurnal(principal, guru.id_akun, revisi_baru, nonaktifkan)


def _catat_jurnal(principal, id_akun: str, revisi_baru: int, nonaktifkan: bool) -> None:
    """Jejak sesudah tulis akun berhasil. Gagal hanya masuk log (nama tipe galat, tanpa identitas); aksi tetap sah."""
    aksi_jurnal = guru_status_jurnal.AKSI_NONAKTIFKAN if nonaktifkan else guru_status_jurnal.AKSI_AKTIFKAN
    try:
        guru_status_jurnal.catat(aksi_jurnal, id_akun, principal.id_akun, int(time.time()), revisi_baru)
    except (sqlite3.Error, OSError, ValueError, guru_status_jurnal.GalatJurnal) as galat:
        _log.error("Jurnal status guru gagal dicatat: %s", type(galat.__cause__ or galat).__name__)


def _pastikan_serah_selesai(guru: G.GuruRingkas) -> None:
    """Guard server (tombol mati bukan pengaman): guru yang masih memegang jadwal belum mulai tidak dinonaktifkan."""
    with js.buka(admin_store.BAWAAN) as kon:
        if sr.baca_serah(kon, guru.id_akun, _kini(), jah.guru_map()).memegang:
            raise sr.MasihMemegang(sr.PESAN_MEMEGANG)


def _simpan(penangan, principal, aksi_kode: str, nonaktifkan: bool) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, aksi_kode)
    aksi.wajib_field(data, FORM_ID)
    meta = tinjauan["data"]
    id_akun, revisi = meta.get("target_id"), meta.get("target_revisi")
    if data[ui.FIELD_ID] != id_akun or type(revisi) is not int:
        raise _Tolak(ui.COPY_TIDAK_BISA)
    guru = _periksa_keadaan(_guru(id_akun), nonaktifkan)
    if nonaktifkan:
        _pastikan_serah_selesai(guru)
    _terapkan(principal, guru, revisi, nonaktifkan)
    h._redirect(penangan, P.alamat_guru(guru.id_akun))


def _jalankan(penangan, principal, rute: str) -> None:
    aksi_kode, nonaktifkan = RUTE_AKSI[rute]
    try:
        _simpan(penangan, principal, aksi_kode, nonaktifkan)
    except _Tolak as galat:
        h._galat(penangan, 400, str(galat))
    except sr.MasihMemegang:
        h._galat(penangan, 409, ui.COPY_MASIH_MEMEGANG)


# --- pindah murid Private (langkah 1 nonaktifkan; tanpa sandi ulang, tinjauan + CSRF seperti Ganti guru) ----------

def _guru_serah(tinjauan, data) -> G.GuruRingkas:
    """Guru asal dari tinjauan (field id harus sama); harus bisa dinonaktifkan (koordinator ditolak, 400)."""
    id_akun = tinjauan["data"].get("target_id")
    if data.get(srui.FIELD_ID) != id_akun:
        raise _Tolak(ui.COPY_TIDAK_BISA)
    return _periksa_keadaan(_guru(id_akun), True)


def _dengan_galat_layanan(fungsi) -> None:
    try:
        fungsi()
    except (sr.RiwayatTakTerbaca, dsr.GalatJadwalPrivate) as galat:
        _log.error("Pindah murid guru gagal: %s", type(galat.__cause__ or galat).__name__)
        raise admin_store.StoreBelumSiap("jadwal private belum siap") from galat


def _pindah(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, srui.AKSI_PINDAH)
    aksi.wajib_field(data, FORM_PINDAH)
    guru = _guru_serah(tinjauan, data)
    ref = kd.periksa_order_id(tinjauan["data"].get("order_id"))
    with js.buka(admin_store.BAWAAN) as kon:
        sr.pindah_private(kon, guru.id_akun, ref, data[srui.FIELD_TUJUAN], principal.id_akun, _kini(), jah.guru_map())
    h._redirect(penangan, ui.alamat_konfirmasi(ui.RUTE_NONAKTIFKAN, guru.id_akun))


def _pindah_semua(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, srui.AKSI_PINDAH_SEMUA)
    aksi.wajib_field(data, FORM_PINDAH_SEMUA)
    guru = _guru_serah(tinjauan, data)
    with js.buka(admin_store.BAWAAN) as kon:
        sr.pindah_semua_private(kon, guru.id_akun, principal.id_akun, _kini(), jah.guru_map())
    h._redirect(penangan, ui.alamat_konfirmasi(ui.RUTE_NONAKTIFKAN, guru.id_akun))


_POST_SERAH = {srui.RUTE_PINDAH: _pindah, srui.RUTE_PINDAH_SEMUA: _pindah_semua}


def _jalankan_serah(penangan, principal, fungsi) -> None:
    try:
        _dengan_galat_layanan(lambda: fungsi(penangan, principal))
    except _Tolak as galat:
        h._galat(penangan, 400, str(galat))


def tangani_get(penangan, jalur) -> bool:
    if jalur not in RUTE_AKSI:
        return False
    principal = _principal_pengelola(penangan)
    if principal is not None:
        _get(penangan, principal, jalur)
    return True


def tangani_post(penangan, jalur) -> bool:
    if jalur in _POST_SERAH:
        principal = _principal_pengelola(penangan)
        if principal is not None:
            aksi.jalankan_aman(penangan, lambda: _jalankan_serah(penangan, principal, _POST_SERAH[jalur]),
                               copy_konflik=COPY_KONFLIK_PINDAH, copy_isian=ui.COPY_PINDAH_ISIAN,
                               copy_layanan=ui.COPY_PINDAH_TERHENTI)
        return True
    if jalur not in RUTE_AKSI:
        return False
    principal = _principal_pengelola(penangan)
    if principal is not None:
        aksi.jalankan_aman(penangan, lambda: _dengan_galat_layanan(lambda: _jalankan(penangan, principal, jalur)),
                           copy_konflik=ui.COPY_BERUBAH, copy_isian=ui.COPY_TIDAK_BISA, copy_layanan=ui.COPY_TIDAK_BISA)
    return True

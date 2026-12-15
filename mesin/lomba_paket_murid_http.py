"""Rute orang tua untuk Paket Lomba lewat akun anak: kartu pilih, buat tagihan, unggah bukti, dan status.

`GET /murid/paket-lomba` (Pembayaran), `POST /buat`, `POST /bukti`; kartu dirender di halaman orang tua (`kartu`).
Palang yang ditegakkan di sini:

- Hidup hanya bila sakelar `OSN_LOMBA` menyala; mati = False (dijawab 404 murid biasa). Anonim, guru, admin = False.
- Anak hanya dari sesi. Form buat persis `{token, paket}`; jenis, harga, dan event ditentukan server. Token terikat
  `sidik` penawaran, jadi paket/harga/status les yang berubah = 409 tanpa tulis.
- Status les tidak terbaca = penawaran tertutup (tidak ditebak). Rekening belum diisi = 404 tanpa efek.
- PIN tirai tertutup = tanpa efek. Bukti: laju ketat, ukuran, tipe dari magic bytes; berkas dihapus bila gagal dicatat.
"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional

import bukti_multipart
import contest_gate
import database
import harian_langganan_murid_http as umum
import lomba_paket_akses as akses
import lomba_paket_beli as beli
import lomba_paket_berkas as berkas
import lomba_paket_dasar as dasar
import lomba_paket_les as les_baca
import lomba_paket_ortu_pages as halaman
import pembayaran_identitas
import pesanan_alur as alur
import pesanan_http
import tirai_aksi
from kontak_http import _alihkan, _baca_form

_log = logging.getLogger(__name__)
_POST = frozenset({halaman.RUTE_BUAT, halaman.RUTE_BUKTI})
EMBER_BUKTI = "bukti_lomba"
COPY = umum.halaman


def _info(penangan, judul: str, teks: str, kode: int) -> None:
    penangan._kirim_privat(halaman.halaman_info(judul, teks), kode)


def _kelas_anak(kon, siswa_id: int) -> Optional[int]:
    import cek_status
    kelas = cek_status.kelas_anak(kon, siswa_id)
    return kelas if type(kelas) is int else None


def _sapaan(guru_id: Optional[str]) -> str:
    """"Kak <nama>" untuk guru aktif; "" bila belum ditempatkan atau akun tak terbaca."""
    from jadwal_anak_kartu import nama_guru
    from les_anak_teks import sapaan_guru
    nama = nama_guru(guru_id) if guru_id else None
    return sapaan_guru(nama) if nama else ""


# --- kartu di halaman orang tua -----------------------------------------------------------------------

def _kartu(kon, penangan, principal, siswa_id: int) -> str:
    kini = alur.waktu_sekarang()
    berjalan = beli.terbuka(kon, siswa_id, kini)
    if berjalan is not None:
        return halaman.kartu_tagihan(berjalan)
    if umum._rekening() is None:
        return ""
    status = les_baca.baca(siswa_id, kini)
    tawaran = beli.penawaran(kon, siswa_id, _kelas_anak(kon, siswa_id), status, kini)
    guru, token = _sapaan(status.guru_id) if tawaran else "", umum._token_untuk(penangan, principal)
    return "".join(halaman.kartu_pilih(t, token, guru, status.sisa) for t in tawaran)


def kartu(kon, penangan, principal, siswa_id: int) -> str:
    """Kartu Paket Lomba untuk halaman orang tua; "" bila sakelar mati, tidak ada yang dijual, atau galat baca."""
    if principal is None or not contest_gate.aktif():
        return ""
    try:
        return _kartu(kon, penangan, principal, siswa_id)
    except Exception as galat:  # noqa: BLE001 - kartu tambahan tidak boleh menjatuhkan halaman orang tua
        _log.warning("kartu paket lomba dilewati: %s", type(galat).__name__)
        return ""


# --- GET Pembayaran ---------------------------------------------------------------------------------

def _les_tampil(siswa_id: int, tagihan: beli.Tagihan, kini: str) -> tuple:
    """(sapaan guru, sisa) untuk rincian upgrade; tak terbaca = ("", None) karena hanya keterangan."""
    if tagihan.jenis != "upgrade":
        return "", None
    try:
        status = les_baca.baca(siswa_id, kini)
        return (_sapaan(status.guru_id), status.sisa) if status.jenis == "upgrade" else ("", None)
    except les_baca.GALAT_BACA as galat:
        _log.warning("rincian les paket lomba dilewati: %s", type(galat).__name__)
        return "", None


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    if jalur != halaman.RUTE or not contest_gate.aktif():
        return False
    pembeli = umum._pembeli(penangan)
    if pembeli is None:
        return False
    principal, siswa_id = pembeli
    kini = alur.waktu_sekarang()
    try:
        with database.buka() as kon:
            tagihan = beli.terbaru(kon, siswa_id, kini)
            aktif = tagihan is not None and (tagihan.status != dasar.STATUS_LUNAS
                                             or akses.berhak(kon, siswa_id, tagihan.event_id, kini))
    except umum._GALAT_LAYANAN:
        _info(penangan, "Belum bisa diproses", COPY.COPY_BELUM_SIAP, umum.KODE_TIDAK_SIAP)
        return True
    if tagihan is None:  # belum membeli atau tagihan kedaluwarsa: pilihan paket ada di halaman orang tua
        _alihkan(penangan, halaman.RUTE_ORTU)
        return True
    guru, sisa = _les_tampil(siswa_id, tagihan, kini)
    penangan._kirim_privat(halaman.halaman_bayar(tagihan, umum._rekening(), umum._token_untuk(penangan, principal),
                                                 pembayaran_identitas.baca(siswa_id), aktif=aktif, guru=guru, sisa=sisa))
    return True


# --- POST ------------------------------------------------------------------------------------------------

def _paket_form(penangan) -> Optional[dict]:
    """`{token, paket}` dengan paket bilangan bulat, atau None (400 sudah dikirim)."""
    data = _baca_form(penangan)
    paket = (data or {}).get("paket", "")
    if data is None or set(data) != {"token", "paket"} or not (paket.isascii() and paket.isdigit() and len(paket) <= 9):
        penangan._tolak_isian()
        return None
    return {"token": data["token"], "paket": int(paket)}


def _buat(penangan, principal, siswa_id: int, form: dict) -> bool:
    """Buat tagihan; True bila anak sekarang punya tagihan terbuka, False bila penawaran sudah berubah."""
    kini = alur.waktu_sekarang()
    with database.buka() as kon:
        if beli.terbuka(kon, siswa_id, kini) is not None:  # klik ganda: arahkan ke tagihan yang ada
            return True
        kelas, status = _kelas_anak(kon, siswa_id), les_baca.baca(siswa_id, kini)
        tawar = next((t for t in beli.penawaran(kon, siswa_id, kelas, status, kini)
                      if any(p.id == form["paket"] for p in t.paket)), None)
        if tawar is None or not pesanan_http.token_sah(principal, penangan._ambil_token(),
                                                       halaman.AKSI_BELI + tawar.sidik, form["token"]):
            return False
        beli.buat_tagihan(kon, siswa_id, kelas, status, form["paket"], tawar.sidik, kini)
    return True


def _post_buat(penangan, principal, siswa_id: int) -> None:
    if not pesanan_http._izinkan(penangan, principal):
        pesanan_http._tolak_laju(penangan)
        return
    form = _paket_form(penangan)
    if form is None:
        return
    try:
        dibuat = _buat(penangan, principal, siswa_id, form)
    except dasar.KodeUnikHabis:
        return _info(penangan, "Tagihan belum bisa dibuat", halaman.COPY_PENUH, umum.KODE_BENTROK)
    except dasar.BeliKonflik:
        dibuat = False
    except umum._GALAT_LAYANAN + les_baca.GALAT_BACA:
        return _info(penangan, "Belum bisa diproses", COPY.COPY_BELUM_SIAP, umum.KODE_TIDAK_SIAP)
    if not dibuat:
        return _info(penangan, "Tagihan belum dibuat", halaman.COPY_GAGAL, umum.KODE_BENTROK)
    _alihkan(penangan, halaman.RUTE)


def _baca_unggahan(penangan, principal):
    """Form bukti bertoken sah, atau None (penolakan sudah dikirim)."""
    tubuh = penangan._baca_tubuh(umum.BATAS_BODY_UNGGAH)
    if tubuh is None:
        penangan.close_connection = True
        penangan._tolak_isian(umum.KODE_BERKAS_BESAR)
        return None
    form = bukti_multipart.parse(tubuh, penangan.headers.get("Content-Type", ""))
    if form is None:
        _info(penangan, "Berkas tidak terbaca", COPY.COPY_BERKAS["terbaca"], 400)
        return None
    if not pesanan_http.token_sah(principal, penangan._ambil_token(), halaman.AKSI_BUKTI, form.token):
        penangan._tolak_isian(403)
        return None
    return form


def _simpan_bukti(siswa_id: int, isi: bytes, mime: str) -> None:
    """Tulis berkas lalu catat; gagal atau duplikat = berkas dihapus lagi."""
    nama, baru = berkas.simpan(isi), False
    try:
        with database.buka() as kon:
            baru = beli.catat_bukti(kon, siswa_id, mime, len(isi), hashlib.sha256(isi).hexdigest(), nama,
                                    alur.waktu_sekarang())
    finally:
        if not baru:
            berkas.hapus(nama)


def _post_bukti(penangan, principal, siswa_id: int) -> None:
    if not pesanan_http._izinkan(penangan, principal, ketat=True, ember=EMBER_BUKTI):
        penangan.close_connection = True
        pesanan_http._tolak_laju(penangan)
        return
    form = _baca_unggahan(penangan, principal)
    if form is None:
        return
    kode, pesan, mime = umum._periksa_isi(form.isi)
    if kode is not None:
        return _info(penangan, "Berkas belum bisa diterima", pesan, kode)
    try:
        _simpan_bukti(siswa_id, form.isi, mime)
    except dasar.BatasBukti:
        return _info(penangan, "Batas bukti tercapai", COPY.COPY_BATAS_BUKTI, umum.KODE_BENTROK)
    except dasar.BeliKonflik:
        return _info(penangan, "Bukti belum bisa diterima", COPY.COPY_TIDAK_TERIMA, umum.KODE_BENTROK)
    except umum._GALAT_LAYANAN:
        return _info(penangan, "Belum bisa diproses", COPY.COPY_BELUM_SIAP, umum.KODE_TIDAK_SIAP)
    _alihkan(penangan, halaman.RUTE)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur not in _POST or not contest_gate.aktif():
        return False
    pembeli = umum._pembeli(penangan)
    if pembeli is None:
        return False
    if umum._rekening() is None:
        umum._tidak_ada(penangan)
        return True
    if tirai_aksi.tertutup(penangan, *pembeli):
        _info(penangan, "Untuk Ayah/Bunda", tirai_aksi.COPY_TERTUTUP, tirai_aksi.KODE_TERTUTUP)
        return True
    (_post_buat if jalur == halaman.RUTE_BUAT else _post_bukti)(penangan, *pembeli)
    return True

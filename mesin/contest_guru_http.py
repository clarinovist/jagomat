"""Rute HTTP guru/admin untuk Latihan Lomba satu anak: riwayat (GET, hanya-lihat) dan pengaturan Mode Lomba (POST).

Kontrak dengan `web.py`: `tangani_get(penangan, jalur, jalur_penuh)` dipanggil setelah `_lolos_sandi` dan sebelum
penangkap `/anak/...`; True bila jalur milik modul ini dan sudah dijawab, False bila bukan atau gerbang mati
(sehingga jawabannya identik dengan jalur `/anak/...` lain yang tidak dikenal). `tangani_post(penangan, jalur)`
dipasang setelah `_lolos_sandi` dan `_asal_sama_post`.

Rute: ``/anak/<siswa_id>/lomba`` (kartu Mode Lomba + progress), ``/anak/<siswa_id>/lomba/<sesi_id>`` (detail sesi
selesai), dan POST ``/anak/<siswa_id>/lomba/pengaturan`` (aktifkan/matikan Mode Lomba, target harian, hitung mundur,
waktu Latihan/Simulasi dalam menit 5-180; kosong = bawaan; tanggal_lomba YYYY-MM-DD kosong = tanpa tanggal; nama_lomba
<= 60 karakter, kosong = tanpa nama; kolom yang tidak dikirim = nilai tersimpan tetap; durasi/tanggal/nama tidak sah ->
303 ke `?galat=durasi|tanggal|nama` tanpa tulis; token form hilang/salah -> 403 tanpa tulis).
Id hanya angka ASCII 1-12 digit. Anak tidak ada, bukan milik pemanggil (`_bisa_lihat_siswa`), sesi bukan
milik anak itu, sesi masih berjalan, id tidak sah, dan sakelar induk mati semuanya dijawab 404 yang sama dengan
rute `/anak/...` tak dikenal (tubuh dan header identik); POST dengan 404 tidak menulis apa pun. Isian POST dibaca SETELAH
kepemilikan terbukti, jadi bukan pemilik tidak bisa membedakan 404 dari 400. Satu-satunya tulisan DB di GET adalah
penutupan malas sesi yang batas waktunya sudah lewat (lewat `contest_results`).
"""
from __future__ import annotations

import datetime
import re
import time
import urllib.parse
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import contest_assignment_store as AS
import contest_event as CE
import contest_gate
import contest_guru_pages as H
import contest_paket as PK
import contest_results as R
import contest_store as K
import database
import form_token
import guru_jadwal_http as jadwal_http
import guru_lomba_panel_baca as panel
import guru_panel_http
from support_pages import halaman_pesan

MAKS_DIGIT_ID = 12
BATAS_FORM = 2048
DOMAIN_TOKEN = b"lomba-pengaturan-anak-v1:"
AWAL_AKSI_TOKEN = "pengaturan:"
_POLA_RUTE = re.compile(r"/anak/([^/]+)/lomba(?:/([^/]+))?")
_POLA_PENGATURAN = re.compile(r"/anak/([^/]+)/lomba/pengaturan")
_POLA_ID = re.compile(rf"[0-9]{{1,{MAKS_DIGIT_ID}}}")
_KOLOM_PENGATURAN = frozenset({"aktif", "target", "hitung_mundur", "durasi_latihan", "durasi_simulasi",
                               "tanggal_lomba", "nama_lomba", "event", "kembali", "token"})
_NILAI_AKTIF = {"1": True, "0": False}
_NILAI_CENTANG = "1"
_NILAI_SEMBUNYI = "0"                       # radio Hitung mundur "Sembunyikan" (panel Atur)
_POLA_MENIT = re.compile(r"[0-9]{1,3}")     # ASCII saja: int()/isdigit() menerima digit non-ASCII
_POLA_TANGGAL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")    # ASCII saja, sebelum date.fromisoformat
_TETAP = object()                            # isian tidak dikirim (form lama): nilai tersimpan dipertahankan
_AWALAN_GALAT = "galat_"
GALAT_DURASI = H.KODE_GALAT_DURASI
GALAT_TANGGAL = H.KODE_GALAT_TANGGAL
GALAT_NAMA = H.KODE_GALAT_NAMA


class _IsianTidakSah(Exception):
    """Durasi di luar 5-180 menit, tanggal tak sah, atau nama tak sah: tidak menulis apa pun, Guru dapat pesan ramah.

    `kembali` = alamat panel tervalidasi (bila isian berasal dari panel) supaya pesan galat tetap kembali ke panel.
    """

    def __init__(self, kode: str, kembali: Optional[str] = None):
        super().__init__(kode)
        self.kode = kode
        self.kembali = kembali


class _IsiTidakSah(Exception):
    """Isian `event` atau `kembali` tidak sah (tidak cocok dengan anak dan event): 400 tanpa tulis."""


class _TidakAda(Exception):
    """Rute dikenal tetapi sasarannya tidak boleh dilihat; dijawab 404 yang sama untuk semua sebabnya."""


@dataclass(frozen=True)
class _Pengaturan:
    aktif: Optional[bool]                    # None = tidak dikirim; hanya dipakai untuk admin
    target_harian: Optional[int]
    tampil_hitung_mundur: bool               # dibandingkan dengan hitung mundur event saat disimpan
    durasi_latihan: object = _TETAP          # _TETAP, None (bawaan paket), atau detik
    durasi_simulasi: object = _TETAP
    tanggal_lomba: object = _TETAP           # _TETAP, None (tanpa tanggal), atau datetime.date
    nama_lomba: object = _TETAP              # _TETAP, None (tanpa nama), atau teks tervalidasi
    event_id: Optional[str] = None           # event yang diatur (panel); None = penugasan terpilih atau bawaan
    kembali: Optional[str] = None            # alamat panel tervalidasi, dibangun ulang server
    token: Optional[str] = None              # token form; dicek sebelum tulis (403 bila tidak sah)


def _sekarang() -> int:
    return int(time.time())


def buat_token_pengaturan(principal, sesi, siswa_id: int) -> str:
    """Token form pengaturan Mode Lomba, terikat akun, sesi, dan anak ini."""
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=AWAL_AKSI_TOKEN + str(int(siswa_id)))


def token_pengaturan(penangan, siswa_id: int) -> str:
    """Token untuk form di halaman; kosong bila tanpa principal (mode lokal tanpa sandi: POST ditolak 403)."""
    principal = penangan._principal()
    return "" if principal is None else buat_token_pengaturan(principal, penangan._ambil_token(), siswa_id)


def _token_sah(penangan, siswa_id: int, token: Optional[str]) -> bool:
    principal = penangan._principal()
    return principal is not None and form_token.token_sah(
        principal, penangan._ambil_token(), token, domain=DOMAIN_TOKEN, aksi=AWAL_AKSI_TOKEN + str(int(siswa_id)))


def _kenali(jalur: str) -> Optional[Tuple[str, Optional[str]]]:
    cocok = _POLA_RUTE.fullmatch(jalur)
    return None if cocok is None else (cocok.group(1), cocok.group(2))


def _angka_id(mentah: str) -> int:
    if _POLA_ID.fullmatch(mentah) is None:
        raise _TidakAda(mentah)
    return int(mentah)


def _kirim_tidak_ada(penangan) -> None:
    penangan._kirim(halaman_pesan("404", "<h1>Halaman tidak ada</h1>"), 404)


def _query(jalur_penuh: str) -> Dict[str, list]:
    return urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query, keep_blank_values=True)


def _tersimpan(jalur_penuh: str) -> bool:
    return _query(jalur_penuh).get("tersimpan") == ["1"]


def _kode_galat(jalur_penuh: str) -> str:
    """Kode galat dari kueri hanya bila termasuk daftar putih; selain itu kosong."""
    nilai = _query(jalur_penuh).get("galat")
    return nilai[0] if nilai is not None and len(nilai) == 1 and nilai[0] in H.PESAN_GALAT else ""


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET ``/anak/<id>/lomba[/<sesi_id>]``; False bila bukan milik modul atau gerbang mati."""
    rute = _kenali(jalur)
    if rute is None or not contest_gate.aktif():
        return False
    try:
        alamat = _alamat_panel_guru(penangan, rute)
        if alamat is not None:
            _alihkan(penangan, alamat)
            return True
        isi = _bangun(penangan, *rute, tersimpan=_tersimpan(jalur_penuh), galat=_kode_galat(jalur_penuh))
    except (_TidakAda, K.SesiTidakDitemukan, K.SesiBerjalan):
        _kirim_tidak_ada(penangan)
        return True
    penangan._kirim_tautan(isi)
    return True


def _alamat_panel_guru(penangan, rute: Tuple[str, Optional[str]]) -> Optional[str]:
    """C4: guru dengan Panel Guru v2 hidup dibuka ke panel Lomba (303) bila anak ini ada di event aktif; None = halaman lama."""
    siswa_mentah, sesi_mentah = rute
    principal = jadwal_http._principal_guru(penangan)
    if sesi_mentah is not None or principal is None or not guru_panel_http.aktif():
        return None
    siswa_id = _angka_id(siswa_mentah)
    with database.buka() as kon:
        if not penangan._bisa_lihat_siswa(kon, siswa_id):
            return None
        return panel.alamat_panel_anak(kon, principal, siswa_id, _sekarang(), jadwal_http._kini())


def _bangun(penangan, siswa_mentah: str, sesi_mentah: Optional[str], tersimpan: bool = False,
            galat: str = "") -> bytes:
    siswa_id = _angka_id(siswa_mentah)
    sesi_id = None if sesi_mentah is None else _angka_id(sesi_mentah)
    ident = penangan._identitas()
    with database.buka() as kon:
        siswa = kon.execute("SELECT * FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
        if siswa is None or not penangan._bisa_lihat_siswa(kon, siswa_id):
            raise _TidakAda(siswa_id)
        if sesi_id is None:
            return _progres(kon, siswa, ident, tersimpan, galat, token=token_pengaturan(penangan, siswa_id))
        return H.halaman_detail(siswa, R.hasil_rinci(kon, siswa_id, sesi_id, _sekarang()), ident)


def _progres(kon, siswa, ident, tersimpan: bool, galat: str = "", token: str = "") -> bytes:
    sekarang = _sekarang()
    siswa_id = int(siswa["id"])
    penugasan = AS.ambil(kon, siswa_id)
    paket_id = CE.id_bawaan(kon) if penugasan is None else penugasan.paket_id
    return H.halaman_progres(
        siswa, R.progres(kon, siswa_id, sekarang, paket_id=paket_id),
        R.jenis_sering_salah(kon, siswa_id, sekarang, paket_id=paket_id), ident,
        penugasan=penugasan, paket=CE.paket_tampilan(kon, paket_id), tersimpan=tersimpan and not galat,
        galat=H.PESAN_GALAT.get(galat, ""), boleh_atur=CE.aktif(kon, paket_id), token=token,
        boleh_aktif=_peran_admin(ident))


# --- POST pengaturan Mode Lomba -------------------------------------------------------------------

def _baca_isian(penangan) -> Optional[Dict[str, str]]:
    """Isian form satu-nilai per kolom dengan kolom yang dikenal saja; None bila tidak sah."""
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None:
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True, max_num_fields=16)
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(nilai) != 1 for nilai in pasangan.values()) or not set(pasangan) <= _KOLOM_PENGATURAN:
        return None
    return {nama: nilai[0] for nama, nilai in pasangan.items()}


def _target_dari_isian(mentah: Optional[str]) -> Tuple[bool, Optional[int]]:
    """(sah, target): "paket" -> None (ikut paket); angka harus salah satu pilihan Guru."""
    if mentah == H.NILAI_IKUT_PAKET:
        return True, None
    pilihan = {str(n): n for n in H.PILIHAN_TARGET}
    if mentah in pilihan:
        return True, pilihan[mentah]
    return False, None


def _durasi_dari_isian(mentah: Optional[str]):
    """None (kolom tidak dikirim) -> _TETAP; "" -> None (bawaan paket); "20" -> 1200 detik; selain itu galat."""
    if mentah is None:
        return _TETAP
    bersih = mentah.strip()
    if not bersih:
        return None
    if _POLA_MENIT.fullmatch(bersih) is None or not PK.menit_sah(int(bersih)):
        raise _IsianTidakSah(GALAT_DURASI)
    return int(bersih) * PK.DETIK_PER_MENIT


def _tanggal_dari_isian(mentah: Optional[str]):
    """None (tidak dikirim) -> _TETAP; "" -> None (tanpa tanggal); "2026-12-20" -> date; selain itu galat."""
    if mentah is None:
        return _TETAP
    bersih = mentah.strip()
    if not bersih:
        return None
    if _POLA_TANGGAL.fullmatch(bersih) is None:
        raise _IsianTidakSah(GALAT_TANGGAL)
    try:
        return datetime.date.fromisoformat(bersih)
    except ValueError:
        raise _IsianTidakSah(GALAT_TANGGAL) from None


def _nama_dari_isian(mentah: Optional[str]):
    """None (tidak dikirim) -> _TETAP; "" -> None (tanpa nama); selain itu nama tervalidasi store penugasan."""
    if mentah is None:
        return _TETAP
    if not mentah.strip():
        return None
    try:
        return AS.bersihkan_nama_lomba(mentah)
    except ValueError:
        raise _IsianTidakSah(GALAT_NAMA) from None


def _event_sah(event_id: str) -> bool:
    return 1 <= len(event_id) <= AS.MAKS_PANJANG_PAKET_ID and event_id.isprintable()


def _event_dan_kembali(isian: Dict[str, str], siswa_id: int) -> Tuple[Optional[str], Optional[str]]:
    """(event, alamat panel) bila keduanya tidak ada (form lama), atau keduanya ada dan sah; selain itu _IsiTidakSah."""
    event, kembali = isian.get("event"), isian.get("kembali")
    if event is None and kembali is None:
        return None, None
    if event is None or kembali is None or not _event_sah(event):
        raise _IsiTidakSah()
    tujuan = H.kembali_aman(kembali, siswa_id, event)
    if tujuan is None:
        raise _IsiTidakSah()
    return event, tujuan


def _baca_pengaturan(penangan, siswa_id: int) -> Optional[_Pengaturan]:
    """Pengaturan tervalidasi dari isian; None bila isian tidak sah (400). Hitung mundur sama dengan paket -> None.

    Bentuk form rusak, atau `event`/`kembali` yang tidak cocok dengan anak dan event -> None (400, tanpa tulis).
    Durasi, tanggal, atau nama tak sah -> _IsianTidakSah (pesan ramah, tanpa tulis) dengan alamat kembali bila ada.
    """
    isian = _baca_isian(penangan)
    if isian is None or isian.get("aktif", _NILAI_CENTANG) not in _NILAI_AKTIF:
        return None
    sah, target = _target_dari_isian(isian.get("target"))
    centang = isian.get("hitung_mundur")
    if not sah or centang not in (None, _NILAI_SEMBUNYI, _NILAI_CENTANG):
        return None
    try:
        event_id, kembali = _event_dan_kembali(isian, siswa_id)
    except _IsiTidakSah:
        return None
    try:
        durasi_latihan = _durasi_dari_isian(isian.get("durasi_latihan"))
        durasi_simulasi = _durasi_dari_isian(isian.get("durasi_simulasi"))
        tanggal_lomba = _tanggal_dari_isian(isian.get("tanggal_lomba"))
        nama_lomba = _nama_dari_isian(isian.get("nama_lomba"))
    except _IsianTidakSah as galat:
        raise _IsianTidakSah(galat.kode, kembali) from None
    return _Pengaturan(
        aktif=_NILAI_AKTIF.get(isian.get("aktif")), target_harian=target,
        tampil_hitung_mundur=centang == _NILAI_CENTANG,
        durasi_latihan=durasi_latihan, durasi_simulasi=durasi_simulasi,
        tanggal_lomba=tanggal_lomba, nama_lomba=nama_lomba, event_id=event_id, kembali=kembali,
        token=isian.get("token"))


def _pilih(baru, lama):
    return lama if baru is _TETAP else baru


def _tampil_simpan(tampil: bool, paket: PK.PaketLomba) -> Optional[bool]:
    """None (ikut event) bila sama dengan hitung mundur event; selain itu pilihan Guru untuk anak ini."""
    return None if tampil == paket.tampil_hitung_mundur else tampil


def _pastikan_boleh(penangan, kon, siswa_id: int) -> None:
    ada = kon.execute("SELECT 1 FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    if ada is None or not penangan._bisa_lihat_siswa(kon, siswa_id):
        raise _TidakAda(siswa_id)


def _peran_admin(ident) -> bool:
    """Hanya admin yang boleh menyalakan atau mematikan Mode Lomba (keputusan Pemilik 15 Des 2026)."""
    return ident is not None and ident[1] == "admin"


def _pastikan_sudah_aktif(penugasan: Optional[AS.Penugasan], siswa_id: int) -> None:
    """Selain admin hanya mengatur penugasan yang SUDAH aktif; selain itu 404 tanpa tulis."""
    if penugasan is None or not penugasan.aktif:
        raise _TidakAda(siswa_id)


def _event_untuk_simpan(kon, siswa_id: int, event_id: Optional[str]) -> str:
    """Event yang diatur; selalu AKTIF (P3). Dengan `event` (panel) penugasan aktif ke event itu wajib sudah ada, tanpa
    membuat baris baru. Tanpa `event` (form lama): penugasan terpilih anak, atau bawaan. Selain itu _TidakAda (404, tanpa tulis)."""
    if event_id is None:
        lama = AS.ambil(kon, siswa_id)
        event_id = lama.paket_id if lama else CE.id_bawaan(kon)
    else:
        penugasan = AS.ambil_event(kon, siswa_id, event_id)
        if penugasan is None or not penugasan.aktif:
            raise _TidakAda(event_id)
    if not CE.aktif(kon, event_id):
        raise _TidakAda(event_id)
    return event_id


def _simpan(penangan, kon, siswa_id: int) -> Tuple[str, Optional[str]]:
    """Validasi lalu tulis dalam satu transaksi. Hasil: ("tersimpan" | "galat_<kode>" | "ditolak", alamat panel atau None).

    Isian dibaca SETELAH kepemilikan terbukti (bukan pemilik selalu 404 identik, tanpa membaca isian). Token form
    (terikat akun, sesi, dan anak) wajib sah sebelum tulis: hilang/salah = 403 tanpa tulis. Event dicek ulang di dalam
    transaksi, sama seperti kepemilikan.
    """
    _pastikan_boleh(penangan, kon, siswa_id)
    try:
        pengaturan = _baca_pengaturan(penangan, siswa_id)
    except _IsianTidakSah as galat:
        return _AWALAN_GALAT + galat.kode, galat.kembali
    admin = _peran_admin(penangan._identitas())
    if pengaturan is None or (admin and pengaturan.aktif is None):
        penangan._tolak_isian()
        return "ditolak", None
    if not _token_sah(penangan, siswa_id, pengaturan.token):
        penangan._tolak_isian(403)
        return "ditolak", None
    kon.execute("BEGIN IMMEDIATE")
    _pastikan_boleh(penangan, kon, siswa_id)
    paket_id = _event_untuk_simpan(kon, siswa_id, pengaturan.event_id)
    lama = AS.ambil_event(kon, siswa_id, paket_id)
    if not admin:
        _pastikan_sudah_aktif(lama, siswa_id)
    tampil = _tampil_simpan(pengaturan.tampil_hitung_mundur, CE.paket_tampilan(kon, paket_id))
    AS.atur(kon, siswa_id, aktif=pengaturan.aktif if admin else True, target_harian=pengaturan.target_harian,
            tampil_hitung_mundur=tampil, paket_id=paket_id,
            durasi_latihan_detik=_pilih(pengaturan.durasi_latihan, lama.durasi_latihan_detik if lama else None),
            durasi_simulasi_detik=_pilih(pengaturan.durasi_simulasi, lama.durasi_simulasi_detik if lama else None),
            tanggal_lomba=_pilih(pengaturan.tanggal_lomba, lama.tanggal_lomba if lama else None),
            nama_lomba=_pilih(pengaturan.nama_lomba, lama.nama_lomba if lama else None),
            sekarang=_sekarang(), oleh=penangan._identitas()[0][:AS.MAKS_PANJANG_OLEH])
    return "tersimpan", pengaturan.kembali


def _tujuan_simpan(siswa_id: int, galat: str, kembali: Optional[str]) -> str:
    """Tujuan PRG setelah simpan: kembali ke panel (dengan pesan) bila asalnya panel; selain itu halaman Latihan anak."""
    if kembali is not None:
        pesan = [("galat", galat)] if galat else [("hasil", H.HASIL_ATUR)]
        return kembali + "&" + urllib.parse.urlencode(pesan)
    tujuan = f"galat={galat}" if galat else "tersimpan=1"
    return f"{H.alamat_progres(siswa_id)}?{tujuan}"


def _alihkan(penangan, tujuan: str) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.send_header("Cache-Control", "no-store")
    penangan.end_headers()


def tangani_post(penangan, jalur: str) -> bool:
    """POST ``/anak/<id>/lomba/pengaturan``; False bila bukan milik modul. Sakelar induk mati -> 404 tanpa tulis."""
    cocok = _POLA_PENGATURAN.fullmatch(jalur)
    if cocok is None:
        return False
    try:
        if not contest_gate.aktif():
            raise _TidakAda(jalur)
        siswa_id = _angka_id(cocok.group(1))
        with database.buka() as kon:
            hasil, kembali = _simpan(penangan, kon, siswa_id)
    except _TidakAda:
        _kirim_tidak_ada(penangan)
        return True
    if hasil != "ditolak":
        galat = hasil[len(_AWALAN_GALAT):] if hasil.startswith(_AWALAN_GALAT) else ""
        _alihkan(penangan, _tujuan_simpan(siswa_id, galat, kembali))
    return True

"""Rute guru Lomba Panel Guru v2: GET `/guru/lomba`, POST `/guru/lomba/tugaskan` (7d), dan POST `/guru/lomba/hasil` (7f).

Gerbang yang gagal = 404 identik rute tak dikenal (`lembaga_http._tidak_ada`), tanpa tulis: principal bukan guru,
sakelar Panel Guru v2 mati, sakelar `OSN_LOMBA` mati, atau (GET) tak ada anak ditugaskan ke event aktif (KP-26).
Asal sama untuk POST dicek dispatcher `web.py` sebelum modul ini.

POST, berhenti tanpa tulis pada langkah pertama yang gagal: gerbang (404), isian (400), event harus ada di daftar guru
(404) dan aktif untuk Tugaskan (404),
token terikat event (403), tiap id lolos `guru_akses` (404 untuk SEMUA id bila satu gagal), kelas peserta dan event lain
(400). Tanpa anak dipilih: PRG 303 `?galat=pilih`. Sukses: tulis lalu PRG 303 `?hasil=ditugaskan`. Semua cek sesudah
isian (event, token, `guru_akses`, aturan) dan tulisnya berada dalam SATU transaksi `BEGIN IMMEDIATE`.

POST hasil (7f) mengikuti urutan yang sama, dengan isian satu anak + hasil + catatan. Anak yang lolos `guru_akses`
tetapi tidak ditugaskan ke event ini = 400 tanpa tulis. Sukses: upsert lalu PRG 303 `?hasil=dicatat`.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import time
import urllib.parse
from typing import Callable, Dict, List, Optional, Tuple

import contest_assignment_store as AS
import contest_gate
import contest_guru_http as pengaturan_http
import database
import form_token
import guru_akses
import guru_jadwal_http as jadwal_http
import guru_lomba_baca as baca
import guru_lomba_pages as halaman
import guru_lomba_panel_baca as panel_baca
import guru_lomba_panel_pages as panel_pages
import guru_lomba_tugas as tugas
import guru_panel_http
import lembaga_http
import lomba_hasil_resmi as hasil_resmi
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)
RUTE = halaman.RUTE
RUTE_TUGASKAN = halaman.RUTE_TUGASKAN
RUTE_HASIL = halaman.RUTE_HASIL
DOMAIN = b"guru-lomba-tugaskan-v1:"
AWAL_AKSI = "tugaskan:"
DOMAIN_HASIL = b"guru-lomba-hasil-v1:"
PESAN_BELUM_SIAP = "Pilihan ini belum bisa dipakai. Coba lagi nanti."
AWAL_AKSI_HASIL = "hasil:"
_POLA_ID = re.compile(r"[1-9][0-9]{0,9}")
KUNCI_FORM = frozenset({"token", "siswa", "event"})
KUNCI_FORM_HASIL = frozenset({"token", "siswa", "hasil", "catatan", "event"})
BATAS_FORM = 4096
MAKS_ISIAN = tugas.MAKS_ANAK_PER_TUGAS + 3   # id + token + event + satu cadangan; lebih dari itu ditolak parser


class _Tolak(Exception):
    """Permintaan ditolak tanpa tulis; `kode` = status HTTP.

    404 identik, 403 token, 400 isian atau aturan, 503 pilihan belum siap (migrasi belum jalan).
    """

    def __init__(self, kode: int):
        super().__init__(kode)
        self.kode = kode


def _hidup() -> bool:
    return guru_panel_http.aktif() and contest_gate.aktif()


def _sekarang() -> int:
    return int(time.time())


def _aksi(event_id: str) -> str:
    return AWAL_AKSI + event_id


def _buat_token(principal, penangan, event_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN, aksi=_aksi(event_id))


def _aksi_hasil(event_id: str) -> str:
    return AWAL_AKSI_HASIL + event_id


def _buat_token_hasil(principal, penangan, event_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_HASIL,
                                 aksi=_aksi_hasil(event_id))


def _menu(principal) -> list:
    gerbang = guru_panel_http._gerbang(principal)
    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
    catatan, periksa = guru_panel_http._lencana(principal, gerbang)
    return guru_panel_http.item_menu(gerbang, catatan=catatan, periksa=periksa)


def _parameter(jalur_penuh: str) -> Dict[str, str]:
    kueri = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    return {nama: nilai[0] for nama, nilai in kueri.items() if len(nilai) == 1}


def _panel(kon, data: baca.HalamanLomba, params: Dict[str, str], epoch: int) -> Optional[panel_baca.PanelAnak]:
    """Panel anak `anak`; tanpa `anak` = anak pertama di daftar (mockup: satu anak selalu terbuka).

    None bila belum ada anak ditugaskan, atau bila `anak` tidak sah/tidak ditugaskan (pemanggil menjawab 404).
    """
    if params.get("anak"):
        return panel_baca.muat(kon, data, params["anak"], epoch)
    if not data.ditugaskan:
        return None
    return panel_baca.muat(kon, data, str(int(data.ditugaskan[0].siswa_id)), epoch)


def _kode_hasil(kon) -> Tuple[str, ...]:
    """Pilihan Hasil yang boleh tampil: "Tidak ikut" hanya bila DB sudah termigrasi (fail-closed)."""
    if hasil_resmi.menerima_tidak_ikut(kon):
        return tuple(hasil_resmi.LABEL_HASIL)
    return halaman.KODE_HASIL_TANPA_TIDAK_IKUT


def _halaman(penangan, principal, params: Dict[str, str]) -> Optional[bytes]:
    """Isi halaman, atau None bila event tak ada di daftar guru, anak panel tak ditugaskan, atau baca gagal (404 identik)."""
    epoch = _sekarang()
    baku = jadwal_http._kini()
    try:
        with database.buka() as kon:
            data = baca.muat_halaman(kon, principal, epoch, baku, params.get("event", ""))
            if data is None:
                return None
            panel = _panel(kon, data, params, epoch)
            if params.get("anak") and panel is None:
                return None
            token = _buat_token(principal, penangan, data.event_id)
            token_hasil = _buat_token_hasil(principal, penangan, data.event_id)
            kode_hasil = _kode_hasil(kon)
    except sqlite3.Error as galat:
        _log.warning("halaman lomba guru tidak terbaca: %s", type(galat).__name__)
        return None
    return halaman.halaman(
        data, token=token, token_hasil=token_hasil, menu=_menu(principal),
        nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or "",
        hasil=params.get("hasil", ""), galat=params.get("galat", ""),
        panel_html=_panel_html(penangan, panel), terpilih=int(panel.anak.siswa_id) if panel else 0,
        kode_hasil=kode_hasil)


def _panel_html(penangan, panel: Optional[panel_baca.PanelAnak]) -> str:
    """Panel anak dengan token form Atur (terikat anak ini); kosong bila panel tidak diminta."""
    if panel is None:
        return ""
    return panel_pages.panel_html(panel, token=pengaturan_http.token_pengaturan(penangan, int(panel.anak.siswa_id)))


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET `/guru/lomba`; False bila bukan jalur ini."""
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _hidup():
        lembaga_http._tidak_ada(penangan)
        return True
    isi = _halaman(penangan, principal, _parameter(jalur_penuh))
    if isi is None:
        lembaga_http._tidak_ada(penangan)
        return True
    penangan._kirim_privat(isi)
    return True


# --- POST Tugaskan -----------------------------------------------------------------------------

def _baca_isian(penangan, kunci: frozenset = KUNCI_FORM) -> Optional[Dict[str, List[str]]]:
    """Isian urlencoded dengan kunci yang dikenal dan tepat satu token; None bila bentuknya tidak sah."""
    if penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None:
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True,
                                         max_num_fields=MAKS_ISIAN)
    except (UnicodeDecodeError, ValueError):
        return None
    if not set(pasangan) <= kunci or len(pasangan.get("token", [])) != 1:
        return None
    return pasangan


def _ids_dari_isian(pasangan: Dict[str, List[str]]) -> List[int]:
    """Id anak unik dan urut; format salah atau lebih dari batas = 400 tanpa tulis."""
    mentah = pasangan.get("siswa", [])
    if any(_POLA_ID.fullmatch(nilai) is None for nilai in mentah):
        raise _Tolak(400)
    ids = list(dict.fromkeys(int(nilai) for nilai in mentah))
    if len(ids) > tugas.MAKS_ANAK_PER_TUGAS:
        raise _Tolak(400)
    return ids


def _query(kunci: str, nilai: str, event_id: str) -> str:
    """Query PRG: hasil/galat plus event yang diproses, supaya halaman kembali ke event yang sama."""
    return "?" + urllib.parse.urlencode([(kunci, nilai), ("event", event_id)])


def _event_dari_isian(pasangan: Dict[str, List[str]]) -> str:
    """Isian `event` (opsional; kosong = bawaan). Lebih dari satu nilai = 400."""
    nilai = pasangan.get("event", [""])
    if len(nilai) != 1:
        raise _Tolak(400)
    return nilai[0]


def _event_guru(kon, principal, pasangan: Dict[str, List[str]], baku: str) -> baca.PilihanEvent:
    """Event yang diproses guru ini; di luar daftar guru (asing, draf, tak ada) = 404 identik tanpa tulis."""
    pilih = baca.event_dipilih(kon, principal, baku, _event_dari_isian(pasangan))
    if pilih is None:
        raise _Tolak(404)
    return pilih


def _pastikan_aktif(pilih: baca.PilihanEvent) -> None:
    """Tugaskan dan Atur hanya untuk event aktif; event arsip = 404 identik tanpa tulis."""
    if not pilih.aktif:
        raise _Tolak(404)


def _periksa_token(penangan, principal, pasangan: Dict[str, List[str]], event_id: str) -> None:
    if not form_token.token_sah(principal, penangan._ambil_token(), pasangan["token"][0],
                                domain=DOMAIN, aksi=_aksi(event_id)):
        raise _Tolak(403)


def _periksa_akses(kon, principal, ids: List[int]) -> None:
    """Setiap anak WAJIB lolos `guru_akses`; satu saja gagal = 404 untuk seluruh permintaan."""
    if not all(guru_akses.boleh_siswa(kon, principal, sid) for sid in ids):
        raise _Tolak(404)


def _periksa_penugasan(kon, ids: List[int], event_id: str) -> None:
    """Kelas di luar rentang event, atau anak sudah aktif di event lain = 400 (tidak dipindahkan diam-diam)."""
    rentang = baca.rentang_kelas(kon, event_id)
    kelas = baca.kelas_anak(kon, ids)
    for sid in ids:
        if tugas.sudah_event_lain(AS.ambil(kon, sid), event_id, kon) or tugas.di_luar_rentang(kelas.get(sid), rentang):
            raise _Tolak(400)


def _mulai_transaksi(kon) -> None:
    """BEGIN IMMEDIATE sebelum cek event, token, dan `guru_akses`: cek dan tulis satu transaksi di DB belajar, jadi
    perubahan pemilik keluarga (`siswa.pemilik`) atau event yang diarsip di antara cek dan tulis tidak bisa menyelinap.
    Batas: penugasan guru lembaga dibaca dari DB admin (berkas lain) sebagai snapshot tepat sebelum tulis; kunci ini tidak
    menyerialkan pemindahan di DB admin, hanya mempersempit jendelanya. Tolak = rollback oleh `database.buka`."""
    kon.execute("BEGIN IMMEDIATE")


def _tulis(kon, principal, ids: List[int], event_id: str) -> None:
    if not kon.in_transaction:
        kon.execute("BEGIN IMMEDIATE")
    tugas.atur_ke_event(kon, ids, event_id, principal.pengguna, _sekarang())


def _tugaskan(penangan, principal, pasangan: Dict[str, List[str]]) -> str:
    """Query tujuan PRG bila berhasil atau tanpa pilihan; melempar `_Tolak` bila ditolak (tanpa tulis)."""
    ids_mentah = _ids_dari_isian(pasangan)
    baku = jadwal_http._kini()
    with database.buka() as kon:
        _mulai_transaksi(kon)
        pilih = _event_guru(kon, principal, pasangan, baku)
        _pastikan_aktif(pilih)
        event_id = pilih.paket.id
        _periksa_token(penangan, principal, pasangan, event_id)
        if not ids_mentah:
            return _query("galat", "pilih", event_id)
        _periksa_akses(kon, principal, ids_mentah)
        _periksa_penugasan(kon, ids_mentah, event_id)
        _tulis(kon, principal, ids_mentah, event_id)
    return _query("hasil", "ditugaskan", event_id)


def _jawab_tolak(penangan, kode: int) -> None:
    if kode == 404:
        lembaga_http._tidak_ada(penangan)
    elif kode == 503:
        _kirim_belum_siap(penangan)
    else:
        penangan._tolak_isian(kode)


def _kirim_belum_siap(penangan) -> None:
    """Pilihan belum bisa dipakai (migrasi belum jalan): pesan ramah, tanpa tulis dan tanpa memantulkan isian."""
    penangan._kirim(halaman_pesan("Belum bisa dipakai", "<h1>Belum bisa dipakai</h1><p>%s</p>" % PESAN_BELUM_SIAP), 503)


# --- POST Catat hasil resmi (7f) ---------------------------------------------------------------

def _isian_hasil(pasangan: Dict[str, List[str]]) -> Tuple[int, str, Optional[str]]:
    """Satu anak, satu hasil yang dikenal, dan catatan opsional; bentuk atau aturan salah = 400 tanpa tulis."""
    siswa, hasil, catatan = pasangan.get("siswa", []), pasangan.get("hasil", []), pasangan.get("catatan", [""])
    if len(siswa) != 1 or _POLA_ID.fullmatch(siswa[0]) is None or len(hasil) != 1 or len(catatan) != 1:
        raise _Tolak(400)
    try:
        return int(siswa[0]), hasil_resmi.periksa_hasil(hasil[0]), hasil_resmi.bersihkan_catatan(catatan[0])
    except ValueError as galat:
        raise _Tolak(400) from galat


def _periksa_token_hasil(penangan, principal, pasangan: Dict[str, List[str]], event_id: str) -> None:
    if not form_token.token_sah(principal, penangan._ambil_token(), pasangan["token"][0],
                                domain=DOMAIN_HASIL, aksi=_aksi_hasil(event_id)):
        raise _Tolak(403)


def _periksa_ditugaskan_event(kon, siswa_id: int, event_id: str) -> None:
    """Hasil hanya untuk anak yang penugasannya aktif ke event ini (aktif atau arsip); selain itu 400 tanpa tulis."""
    if baca.ditugaskan_ke(kon, siswa_id, event_id) is None:
        raise _Tolak(400)


def _periksa_tanggal(pilih: baca.PilihanEvent, epoch: int) -> None:
    """Hasil baru dicatat mulai hari lomba (WIB); sebelum itu 400 tanpa tulis."""
    if not baca.hasil_boleh_dicatat(pilih.paket, epoch):
        raise _Tolak(400)


def _tulis_hasil(kon, principal, siswa_id: int, event_id: str, hasil: str, catatan: Optional[str]) -> None:
    if not kon.in_transaction:
        kon.execute("BEGIN IMMEDIATE")
    try:
        hasil_resmi.catat(kon, event_id, siswa_id, hasil, catatan, principal.pengguna, _sekarang())
    except hasil_resmi.HasilBelumSiap as galat:
        _log.warning("hasil 'Tidak ikut' belum bisa dicatat: migrasi lomba_hasil_resmi belum berjalan")
        raise _Tolak(503) from galat
    except sqlite3.IntegrityError as galat:
        _log.warning("hasil resmi lomba ditolak basis data: %s", type(galat).__name__)
        raise _Tolak(400) from galat


def _catat_hasil(penangan, principal, pasangan: Dict[str, List[str]]) -> str:
    """Query tujuan PRG bila tercatat; melempar `_Tolak` bila ditolak (tanpa tulis)."""
    siswa_id, hasil, catatan = _isian_hasil(pasangan)
    epoch, baku = _sekarang(), jadwal_http._kini()
    with database.buka() as kon:
        _mulai_transaksi(kon)
        pilih = _event_guru(kon, principal, pasangan, baku)
        event_id = pilih.paket.id
        _periksa_token_hasil(penangan, principal, pasangan, event_id)
        _periksa_akses(kon, principal, [siswa_id])
        _periksa_ditugaskan_event(kon, siswa_id, event_id)
        _periksa_tanggal(pilih, epoch)
        _tulis_hasil(kon, principal, siswa_id, event_id, hasil, catatan)
    return _query("hasil", "dicatat", event_id)


# --- Dispatch POST ------------------------------------------------------------------------------

def _tangani_isian(penangan, kunci: frozenset, jalankan: Callable) -> None:
    """Gerbang, isian, lalu `jalankan` (melempar `_Tolak` bila ditolak); sukses = PRG ke halaman Lomba."""
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _hidup():
        lembaga_http._tidak_ada(penangan)
        return
    pasangan = _baca_isian(penangan, kunci)
    if pasangan is None:
        penangan._tolak_isian()
        return
    try:
        query = jalankan(penangan, principal, pasangan)
    except _Tolak as tolak:
        _jawab_tolak(penangan, tolak.kode)
        return
    lembaga_http._alihkan(penangan, RUTE + query)


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/lomba/tugaskan` dan `/guru/lomba/hasil`; False bila bukan jalur ini."""
    if jalur == RUTE_TUGASKAN:
        _tangani_isian(penangan, KUNCI_FORM, _tugaskan)
    elif jalur == RUTE_HASIL:
        _tangani_isian(penangan, KUNCI_FORM_HASIL, _catat_hasil)
    else:
        return False
    return True

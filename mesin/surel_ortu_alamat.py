"""Alamat email orang tua: simpan, konfirmasi, berhenti, hapus, dan aktivitas.

Satu akun orang tua satu alamat. Kabar hanya untuk status `aktif`; alamat baru selalu `menunggu` sampai tautan
konfirmasi (berlaku `KONFIRMASI_HARI`) dipakai. Email konfirmasi dibatasi per akun DAN per kotak surat (`kotak`) dalam
24 jam, supaya form pendaftaran tidak bisa dipakai membanjiri kotak surat orang lain. Alamat dan token tidak pernah masuk log,
pesan galat, atau `repr`.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
from dataclasses import dataclass, field
from typing import Mapping, Optional

import auth
import surel_resend
from auth import id_akun_sah
from surel_ortu_dasar import (JENIS_KONFIRMASI, KIRIM_ANTRE, KIRIM_BATAL, KIRIM_TERKIRIM, STATUS_AKTIF,
                              STATUS_BERHENTI, STATUS_MENUNGGU, TIMEOUT_DETIK, ada_berkas, akhiri, buka_baca, buka_tulis,
                              geser, ke_baku, transaksi)

PANJANG_MASUKAN_MAKS = 320
KONFIRMASI_HARI = 3
BATAS_KONFIRMASI = 3
JENDELA_KONFIRMASI_JAM = 24
PESAN_ALAMAT_TIDAK_SAH = "Alamat email tidak sah."
_PANJANG_TANGGAL = 10  # "YYYY-MM-DD"
_PANJANG_TOKEN_BYTE = 32
_KUNCI_SAMBUTAN = ("baru", "tka")  # satu-satunya penanda yang disimpan di `kiriman.data` konfirmasi
_POLA_TOKEN = re.compile(r"[0-9a-f]{64}")
_DOMAIN_GMAIL = ("gmail.com", "googlemail.com")  # satu layanan; titik di bagian lokal diabaikan
_KOLOM = ("id_akun", "alamat", "status", "token_konfirmasi", "konfirmasi_hingga", "token_berhenti", "aktif_pada")


class AlamatTidakSah(ValueError):
    def __init__(self):
        super().__init__(PESAN_ALAMAT_TIDAK_SAH)


class SandiBerganti(Exception):
    """Sandi akun berganti (atau akunnya hilang) sesudah diperiksa pemanggil; alamat tidak disimpan."""


@dataclass(frozen=True)
class Alamat:
    id_akun: str = field(repr=False)
    alamat: str = field(repr=False)
    status: str
    token_konfirmasi: Optional[str] = field(repr=False)
    konfirmasi_hingga: Optional[str]
    token_berhenti: str = field(repr=False)
    aktif_pada: Optional[str]


@dataclass(frozen=True)
class HasilSimpan:
    """`dibatasi` = alamat tersimpan tetapi email konfirmasi tidak diantrekan (batas 24 jam atau batas pendaftaran)."""

    status: str
    diantrekan: bool
    dibatasi: bool


def normalisasi(teks) -> Optional[str]:
    """Alamat rapi (tanpa spasi tepi, domain huruf kecil) atau None."""
    if type(teks) is not str or len(teks) > PANJANG_MASUKAN_MAKS:
        return None
    lokal, pemisah, domain = teks.strip().rpartition("@")
    hasil = lokal + pemisah + domain.lower()
    return hasil if surel_resend.alamat_sah(hasil) else None


def samar(alamat: str) -> str:
    lokal, _, domain = alamat.rpartition("@")
    return "%s•••@%s" % (lokal[:1], domain)


def sidik(alamat: str) -> str:
    return hashlib.sha256(alamat.lower().encode("utf-8")).hexdigest()


def kotak(alamat: str) -> str:
    """Kunci satu kotak surat untuk batas kirim: variasi `+tag` (dan titik di Gmail) dihitung sama."""
    lokal, _, domain = alamat.lower().rpartition("@")
    lokal = lokal.split("+", 1)[0]
    if domain in _DOMAIN_GMAIL:
        lokal, domain = lokal.replace(".", ""), _DOMAIN_GMAIL[0]
    return lokal + "@" + domain


def sidik_kotak(alamat: str) -> str:
    return sidik(kotak(alamat))


def token_sah(token) -> bool:
    return type(token) is str and _POLA_TOKEN.fullmatch(token) is not None


def _periksa_id_akun(id_akun) -> None:
    if not id_akun_sah(id_akun):
        raise ValueError("id_akun tidak sah")


def baris(kon, id_akun: str) -> Optional[Alamat]:
    """Alamat akun ini pada koneksi email orang tua, atau None."""
    hasil = kon.execute("SELECT %s FROM alamat WHERE id_akun = ?" % ", ".join(_KOLOM), (id_akun,)).fetchone()
    return None if hasil is None else Alamat(*hasil)


def ambil(id_akun: str, *, path=None) -> Optional[Alamat]:
    _periksa_id_akun(id_akun)
    with buka_baca(path) as kon:
        return None if kon is None else baris(kon, id_akun)


def ada_konfirmasi(id_akun: str, kini, *, path=None) -> bool:
    """Ada email konfirmasi (antre atau terkirim) untuk alamat sekarang yang tautannya masih dalam masa berlaku."""
    _periksa_id_akun(id_akun)
    sejak = geser(ke_baku(kini), hari=-KONFIRMASI_HARI)
    with buka_baca(path) as kon:
        lama = None if kon is None else baris(kon, id_akun)
        if lama is None:
            return False
        return kon.execute(
            "SELECT 1 FROM kiriman WHERE id_akun = ? AND jenis = ? AND alamat_sidik = ? AND status IN (?, ?) "
            "AND dibuat > ? LIMIT 1",
            (id_akun, JENIS_KONFIRMASI, sidik(lama.alamat), KIRIM_ANTRE, KIRIM_TERKIRIM, sejak)).fetchone() is not None


# ── Simpan ──────────────────────────────────────────────────────────────


def _revisi_berlaku(id_akun: str, revisi: int) -> bool:
    akun = auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)
    return akun is not None and auth.revisi_auth(akun) == revisi


def simpan(id_akun: str, alamat_mentah, kini, *, path=None, hanya_baru: bool = False,
           kirim_konfirmasi: bool = True, sambutan: Optional[Mapping] = None,
           revisi: Optional[int] = None) -> Optional[HasilSimpan]:
    """Simpan atau ganti alamat, lalu antrekan konfirmasi. Alamat sama yang sudah aktif tidak berubah.

    `hanya_baru` (jalur pendaftaran): akun yang sudah punya alamat dibiarkan dan hasilnya None; diperiksa di dalam
    transaksi tulis, jadi dua kiriman form yang sama tidak bisa saling menimpa. `kirim_konfirmasi=False` menyimpan
    alamat tanpa mengantrekan email (`dibatasi`). `sambutan` (jalur pendaftaran) menandai konfirmasi ini sebagai
    email "akun sudah jadi"; kirim ulang dan ganti alamat tidak membawanya.

    `revisi` = `revisi_auth` saat sandi pemanggil diperiksa. Sandi yang sudah berganti sejak itu -> `SandiBerganti`.
    Diperiksa di dalam transaksi tulis: bersama penghapusan ulang di `admin_ortu_layanan`, permintaan yang sedang
    berjalan saat admin menyetel sandi tidak bisa memasang lagi alamat pendaftar lama.
    """
    _periksa_id_akun(id_akun)
    alamat = normalisasi(alamat_mentah)
    if alamat is None:
        raise AlamatTidakSah()
    waktu = ke_baku(kini)
    with buka_tulis(path) as kon, transaksi(kon):
        if revisi is not None and not _revisi_berlaku(id_akun, revisi):
            raise SandiBerganti()
        if hanya_baru and baris(kon, id_akun) is not None:
            return None
        return _simpan(kon, id_akun, alamat, waktu, kirim_konfirmasi, sambutan)


def ulang(id_akun: str, kini, *, path=None) -> Optional[HasilSimpan]:
    """Kirim ulang konfirmasi (atau aktifkan lagi) untuk alamat tersimpan; None bila belum punya alamat."""
    _periksa_id_akun(id_akun)
    if not ada_berkas(path):
        return None
    waktu = ke_baku(kini)
    with buka_tulis(path) as kon, transaksi(kon):
        lama = baris(kon, id_akun)
        return None if lama is None else _simpan(kon, id_akun, lama.alamat, waktu)


def _simpan(kon, id_akun: str, alamat: str, waktu: str, kirim_konfirmasi: bool = True,
            sambutan: Optional[Mapping] = None) -> HasilSimpan:
    lama = baris(kon, id_akun)
    sama = lama is not None and lama.alamat == alamat
    if sama and lama.status == STATUS_AKTIF:
        return HasilSimpan(STATUS_AKTIF, False, False)
    _tulis_menunggu(kon, id_akun, alamat, waktu, lama if sama else None)
    if not kirim_konfirmasi:
        return HasilSimpan(STATUS_MENUNGGU, False, True)
    return _antre_konfirmasi(kon, id_akun, alamat, waktu, sambutan)


def _token_baru() -> str:
    return secrets.token_hex(_PANJANG_TOKEN_BYTE)


def _tulis_menunggu(kon, id_akun: str, alamat: str, waktu: str, lama_sama: Optional[Alamat]) -> None:
    """Alamat sama memakai token yang masih berlaku; alamat lain mendapat token baru, termasuk tautan berhenti."""
    masih = lama_sama is not None and lama_sama.token_konfirmasi and lama_sama.konfirmasi_hingga > waktu
    konfirmasi_token = lama_sama.token_konfirmasi if masih else _token_baru()
    berhenti_token = _token_baru() if lama_sama is None else lama_sama.token_berhenti
    kon.execute(
        """INSERT INTO alamat(id_akun, alamat, status, token_konfirmasi, konfirmasi_hingga, token_berhenti,
                              aktif_pada, aktivitas_terakhir, dibuat, diperbarui)
           VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
           ON CONFLICT(id_akun) DO UPDATE SET
               alamat = excluded.alamat, status = excluded.status,
               token_konfirmasi = excluded.token_konfirmasi, konfirmasi_hingga = excluded.konfirmasi_hingga,
               token_berhenti = excluded.token_berhenti, aktif_pada = NULL,
               aktivitas_terakhir = excluded.aktivitas_terakhir, diperbarui = excluded.diperbarui""",
        (id_akun, alamat, STATUS_MENUNGGU, konfirmasi_token, geser(waktu, hari=KONFIRMASI_HARI), berhenti_token,
         waktu, waktu, waktu),
    )


def _jumlah_konfirmasi(kon, kolom: str, nilai: str, sejak: str) -> int:
    return kon.execute("SELECT COUNT(*) FROM kiriman WHERE jenis = ? AND %s = ? AND dibuat > ?" % kolom,
                       (JENIS_KONFIRMASI, nilai, sejak)).fetchone()[0]


def _data_sambutan(sambutan: Optional[Mapping]) -> str:
    return json.dumps({k: 1 for k in _KUNCI_SAMBUTAN if sambutan and sambutan.get(k)})


def _antre_konfirmasi(kon, id_akun: str, alamat: str, waktu: str,
                      sambutan: Optional[Mapping] = None) -> HasilSimpan:
    sejak = geser(waktu, jam=-JENDELA_KONFIRMASI_JAM)
    kunci_kotak = sidik_kotak(alamat)
    terpakai = max(_jumlah_konfirmasi(kon, "id_akun", id_akun, sejak),
                   _jumlah_konfirmasi(kon, "kotak_sidik", kunci_kotak, sejak))
    if terpakai >= BATAS_KONFIRMASI:
        return HasilSimpan(STATUS_MENUNGGU, False, True)
    kon.execute("UPDATE kiriman SET status = ?, selesai = ? WHERE id_akun = ? AND jenis = ? AND status = ?",
                (KIRIM_BATAL, waktu, id_akun, JENIS_KONFIRMASI, KIRIM_ANTRE))
    kon.execute(
        """INSERT INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, status, berikut, dibuat)
           VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, ?)""",
        ("%s:%s" % (JENIS_KONFIRMASI, secrets.token_hex(16)), id_akun, JENIS_KONFIRMASI, _data_sambutan(sambutan),
         sidik(alamat), kunci_kotak,
         KIRIM_ANTRE, waktu, waktu))
    return HasilSimpan(STATUS_MENUNGGU, True, False)


# ── Konfirmasi dan berhenti ─────────────────────────────────────────────


def konfirmasi(token, kini, *, path=None) -> bool:
    """Aktifkan hanya bila token cocok, belum kedaluwarsa, dan status menunggu. Sebab gagal tidak dibedakan."""
    if not token_sah(token) or not ada_berkas(path):
        return False
    waktu = ke_baku(kini)
    with buka_tulis(path) as kon, transaksi(kon):
        return kon.execute(
            """UPDATE alamat SET status = ?, aktif_pada = ?, token_konfirmasi = NULL, konfirmasi_hingga = NULL,
                                 aktivitas_terakhir = ?, diperbarui = ?
               WHERE token_konfirmasi = ? AND status = ? AND konfirmasi_hingga > ?""",
            (STATUS_AKTIF, waktu, waktu, waktu, token, STATUS_MENUNGGU, waktu)).rowcount == 1


def _hentikan(kon, id_akun: str, waktu: str) -> None:
    kon.execute("UPDATE alamat SET status = ?, token_konfirmasi = NULL, konfirmasi_hingga = NULL, aktif_pada = NULL, "
                "diperbarui = ? WHERE id_akun = ?", (STATUS_BERHENTI, waktu, id_akun))
    akhiri(kon, KIRIM_BATAL, waktu, "id_akun = ? AND status = ?", (id_akun, KIRIM_ANTRE))


def berhenti(token, kini, *, path=None) -> bool:
    """Tautan berhenti di email; idempoten. False bila token tidak dikenal."""
    if not token_sah(token) or not ada_berkas(path):
        return False
    waktu = ke_baku(kini)
    with buka_tulis(path) as kon, transaksi(kon):
        cocok = kon.execute("SELECT id_akun FROM alamat WHERE token_berhenti = ?", (token,)).fetchone()
        if cocok is None:
            return False
        _hentikan(kon, cocok[0], waktu)
        return True


def berhenti_akun(id_akun: str, kini, *, path=None) -> bool:
    """Tombol berhenti di halaman orang tua (akun dari sesi)."""
    _periksa_id_akun(id_akun)
    if not ada_berkas(path):
        return False
    waktu = ke_baku(kini)
    with buka_tulis(path) as kon, transaksi(kon):
        if baris(kon, id_akun) is None:
            return False
        _hentikan(kon, id_akun, waktu)
        return True


# ── Hapus dan aktivitas ─────────────────────────────────────────────────


def buang(kon, id_akun: str) -> bool:
    """Hapus alamat dan antrean akun di transaksi pemanggil."""
    kon.execute("DELETE FROM kiriman WHERE id_akun = ?", (id_akun,))
    return kon.execute("DELETE FROM alamat WHERE id_akun = ?", (id_akun,)).rowcount > 0


def hapus(id_akun: str, *, path=None) -> bool:
    """Untuk jalur hapus akun; True bila ada alamat yang terhapus."""
    _periksa_id_akun(id_akun)
    if not ada_berkas(path):
        return False
    with buka_tulis(path) as kon, transaksi(kon):
        return buang(kon, id_akun)


def sentuh_aktivitas(id_akun: str, kini, *, path=None, timeout: float = TIMEOUT_DETIK) -> bool:
    """Majukan `aktivitas_terakhir` maksimal sekali sehari; tidak pernah membuat baris atau berkas."""
    _periksa_id_akun(id_akun)
    if not ada_berkas(path):
        return False
    waktu = ke_baku(kini)
    with buka_tulis(path, timeout=timeout) as kon, transaksi(kon):
        return kon.execute(
            "UPDATE alamat SET aktivitas_terakhir = ? WHERE id_akun = ? "
            "AND substr(aktivitas_terakhir, 1, ?) < substr(?, 1, ?)",
            (waktu, id_akun, _PANJANG_TANGGAL, waktu, _PANJANG_TANGGAL)).rowcount > 0

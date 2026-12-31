"""Pembantu tes email orang tua: penyimpanan sementara, jam tetap, dan penangan HTTP palsu. Bukan berkas tes.

Semua alamat `@contoh.test`, semua akun buatan. Jaringan ditutup lewat `isolasi_surel` (surel_kit).
"""
from __future__ import annotations

import email.message
import sys
import urllib.parse
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_store  # noqa: E402
import akun_ortu_store as ortu_store  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import sessions  # noqa: E402
import surel_ortu_alamat as alamat  # noqa: E402
import surel_ortu_dasar as dasar  # noqa: E402
import surel_ortu_sapu  # noqa: E402
from surel_kit import KUNCI_SINTETIS, TransportPalsu, isolasi_surel  # noqa: E402,F401

AKUN_A = "akun_" + "a1" * 16
AKUN_B = "akun_" + "b2" * 16
AKUN_C = "akun_" + "c3" * 16
SUREL_A = "bunda.a@contoh.test"
SUREL_B = "ayah.b@contoh.test"
KINI = "2026-12-20T03:00:00"
WA_A = "6281200000001"
WA_B = "6281200000002"
SANDI_LAMA = "sandi-lama-sintetis"
SANDI_BARU = "sandi-baru-sintetis"


def akun_ke(n: int) -> str:
    return "akun_%032x" % (n + 0x1000)


def waktu(**delta) -> str:
    """KINI digeser."""
    return dasar.geser(KINI, **delta)


@pytest.fixture
def lingkungan(tmp_path, monkeypatch, isolasi_surel):
    """Semua penyimpanan diarahkan ke tmp_path; kunci Resend sintetis terpasang."""
    db_surel = tmp_path / "surel-ortu.db"
    monkeypatch.setenv(dasar.ENV_DB, str(db_surel))
    monkeypatch.setenv("RESEND_API_KEY", KUNCI_SINTETIS)
    for modul, nama, berkas in ((admin_store, "BAWAAN", "admin.db"), (database, "BAWAAN", "belajar.db"),
                                (auth, "BERKAS_SANDI", "sandi.json"), (sessions, "BERKAS_SESI", "sesi.json")):
        monkeypatch.setattr(modul, nama, tmp_path / berkas)
    surel_ortu_sapu._terakhir.clear()
    return SimpleNamespace(tmp=tmp_path, db=db_surel)


def baca_semua(sql: str, argumen=()) -> list:
    with dasar.buka_baca() as kon:
        return [] if kon is None else [tuple(b) for b in kon.execute(sql, argumen)]


def kiriman(*kolom: str) -> list:
    return baca_semua("SELECT %s FROM kiriman ORDER BY rowid" % (", ".join(kolom) or "*"))


def keadaan_db() -> tuple:
    return (baca_semua("SELECT * FROM alamat ORDER BY id_akun"), baca_semua("SELECT * FROM kiriman ORDER BY kunci"))


def daftar_alamat(id_akun=AKUN_A, surel=SUREL_A, kini=KINI):
    alamat.simpan(id_akun, surel, kini)
    return alamat.ambil(id_akun)


def aktifkan(id_akun=AKUN_A, surel=SUREL_A, kini=KINI):
    """Alamat terkonfirmasi; antrean konfirmasinya dibuang supaya tes kirim mulai bersih."""
    baris = daftar_alamat(id_akun, surel, kini)
    assert alamat.konfirmasi(baris.token_konfirmasi, kini)
    with dasar.buka_tulis() as kon:
        kon.execute("DELETE FROM kiriman WHERE id_akun = ?", (id_akun,))
    return alamat.ambil(id_akun)


class Penangan:
    """Penangan HTTP palsu: cukup untuk dispatcher modul surel dan pembantu `akun_ortu_http`."""

    def __init__(self, principal=None, form=None, *, ip="203.0.113.5", token=None):
        self.principal = principal
        self.tubuh = b"" if form is None else urllib.parse.urlencode(form).encode()
        self.headers = email.message.Message()
        self.headers["Content-Type"] = "application/x-www-form-urlencoded"
        self.client_address = (ip, 40000)
        self.token = token
        self.kode = None
        self.isi = b""
        self.tujuan = None
        self.jalur_kirim = None

    def _principal(self):
        return self.principal

    def _ambil_token(self):
        return self.token

    def _baca_tubuh(self, batas):
        return self.tubuh if len(self.tubuh) <= batas else None

    def _beranda_saya(self):
        return "/orang-tua"

    def _kirim_privat(self, isi, kode=200, **_opsi):
        self.kode, self.isi, self.jalur_kirim = kode, isi, "privat"

    def _kirim_tautan(self, isi, kode=200, csp=None):
        self.kode, self.isi, self.jalur_kirim = kode, isi, "tautan"

    def send_response(self, kode):
        self.kode = kode

    def send_header(self, nama, nilai):
        if nama == "Location":
            self.tujuan = nilai

    def end_headers(self):
        pass

    @property
    def teks(self) -> str:
        return self.isi.decode("utf-8")


def ortu(id_akun=AKUN_A):
    return SimpleNamespace(peran=auth.PERAN_ORANG_TUA, metode="cookie", id_akun=id_akun, revisi_auth=1,
                           pengguna=auth.nama_akun_orang_tua(id_akun))


def daftarkan_ortu(id_akun=AKUN_A, wa=WA_A, sandi=SANDI_LAMA):
    """Akun orang tua sintetis lengkap: sandi di berkas akun dan nomor login di DB belajar."""
    if not database.BAWAAN.exists():
        database.siapkan(database.BAWAAN)
    principal = auth.terbitkan_akun_orang_tua(id_akun, sandi)
    with database.buka() as kon:
        ortu_store.daftarkan_login(kon, id_akun, wa, 1800000000)
    return principal


def peran_lain(peran, metode="cookie", id_akun=AKUN_B):
    return SimpleNamespace(peran=peran, metode=metode, id_akun=id_akun, pengguna="akun_sintetis")

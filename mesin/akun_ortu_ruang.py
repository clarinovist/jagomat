"""Ruang anak: orang tua memakai halaman orang tua dan pembelian yang sudah ada, untuk satu anak tersambung.

`/orang-tua/anak/<id>` dan `/orang-tua/anak/<id>/ruang/<rute lama>` diperiksa di sini lalu dijalankan router lama dengan
identitas akun murid anak itu (pembeli dan riwayat tetap akun anak). Satu pintu ini menggantikan perubahan di belasan
modul; token form lama otomatis terikat ke anak karena dihitung dari akun muridnya dan sesi orang tua.

- Hanya sesi cookie `orang_tua` dan anak dengan sambungan aktif; diperiksa ulang setiap kali identitas dibaca, jadi
  sambungan yang dicabut di tengah permintaan langsung berlaku. Selain itu jalur dibiarkan dan `akun_ortu_http`
  menjawab 303/404.
- Hanya keluarga rute di `_KELUARGA` yang bisa dicapai. Latihan, soal, dan jawaban anak tidak termasuk.
- Keluarga yang sama ditutup dari sesi murid untuk anak yang punya wali (`tertutup_untuk_murid`).
"""
from __future__ import annotations

import re
import sqlite3
import urllib.parse
from dataclasses import dataclass
from typing import Optional

import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import sessions
import students
import tirai_orang_tua

BERANDA = "/orang-tua"
RUTE_INDUK = "/murid/orang-tua"
_POLA = re.compile(r"/orang-tua/anak/([1-9][0-9]{0,9})(?:/ruang(/[a-z0-9/._-]+))?")
_ATRIBUT = re.compile(rb'(\s(?:href|action|formaction|src)=")(/[^"]*)"')
# Rute exact atau berawalan "<rute>/". PIN tirai lama sengaja tidak ada: orang tua punya PIN akun sendiri.
_KELUARGA = ("/pembayaran", "/murid/pesanan", "/murid/langganan", "/murid/paket", "/murid/paket-lomba",
             "/murid/orang-tua/peta", "/murid/orang-tua/kode", "/murid/orang-tua/tautan")


@dataclass(frozen=True)
class RuangAnak:
    siswa_id: int

    @property
    def awalan(self) -> str:
        return f"{BERANDA}/anak/{self.siswa_id}"


def _dalam_keluarga(jalur: str) -> bool:
    return jalur == RUTE_INDUK or any(jalur == r or jalur.startswith(r + "/") for r in _KELUARGA)


def _anak_untuk(penangan, siswa_id: int):
    """(principal orang tua, Anak) dari sesi cookie saat ini, atau None."""
    pemilik = sessions.ambil_principal(penangan._ambil_token())
    if pemilik is None or pemilik.peran != auth.PERAN_ORANG_TUA:
        return None
    with database.buka() as kon:
        anak = layanan.anak_milik(kon, pemilik.id_akun, siswa_id)
    return None if anak is None else (pemilik, anak)


def siapkan(penangan) -> None:
    """Tetapkan ruang permintaan ini dan petakan jalurnya ke rute lama; tanpa hak = jalur tidak diubah.

    `ruang_anak` selalu ditulis ulang karena satu objek penangan melayani banyak permintaan pada koneksi yang sama.
    """
    penangan.ruang_anak = None
    urai = urllib.parse.urlsplit(penangan.path)
    cocok = _POLA.fullmatch(urai.path.rstrip("/"))
    if cocok is None:
        return
    tujuan = cocok.group(2) or RUTE_INDUK
    if ".." in tujuan or "//" in tujuan or not _dalam_keluarga(tujuan):
        return
    siswa_id = int(cocok.group(1))
    milik = _anak_untuk(penangan, siswa_id)
    if milik is None:
        return
    # Orang tua sudah masuk dengan akunnya sendiri, jadi tirai PIN lama anak ini dianggap terbuka untuk sesi ini.
    tirai_orang_tua.buka(penangan._ambil_token(), milik[1].akun.id_akun, siswa_id)
    penangan.ruang_anak = RuangAnak(siswa_id)
    penangan.path = urllib.parse.urlunsplit(("", "", tujuan, urai.query, ""))


def principal(penangan) -> Optional[sessions.Principal]:
    """Identitas akun murid anak di ruang ini, atau None bila sesi/sambungannya sudah tidak berlaku."""
    milik = _anak_untuk(penangan, penangan.ruang_anak.siswa_id)
    if milik is None:
        return None
    akun = milik[1].akun
    return sessions.Principal(akun.pengguna, akun.peran, akun.id_akun, akun.revisi_auth, "cookie")


def alamat(ruang: Optional[RuangAnak], url: str) -> str:
    """Alamat rute lama menjadi alamat ruang ini. Halaman anak lain (beranda, latihan) menuju beranda orang tua."""
    if ruang is None or not url.startswith("/") or url.startswith("//"):
        return url
    jalur = re.split(r"[?#]", url, maxsplit=1)[0]
    ekor = url[len(jalur):]
    if jalur == RUTE_INDUK:
        return ruang.awalan + ekor
    if _dalam_keluarga(jalur):
        return ruang.awalan + "/ruang" + url
    return BERANDA if jalur == "/murid" or jalur.startswith("/murid/") else url


def tautan(penangan, isi: bytes) -> bytes:
    """Tulis ulang tautan dan form di halaman lama supaya tetap di ruang anak ini."""
    ruang = getattr(penangan, "ruang_anak", None)
    if ruang is None:
        return isi
    return _ATRIBUT.sub(lambda m: m[1] + alamat(ruang, m[2].decode("utf-8")).encode("utf-8") + b'"', isi)


def tertutup_untuk_murid(penangan, jalur: str) -> bool:
    """True bila sesi murid ini membuka rute orang tua/pembelian padahal anaknya sudah punya wali. Galat baca = tertutup."""
    if getattr(penangan, "ruang_anak", None) is not None:
        return False
    if not (_dalam_keluarga(jalur) or jalur.startswith(RUTE_INDUK + "/")):
        return False
    murid = penangan._principal()
    if murid is None or murid.peran != "murid":
        return False
    try:
        with database.buka() as kon:
            siswa_id = students.siswa_dari_akun(kon, murid.pengguna)
            return siswa_id is not None and ortu.wali_dari(kon, siswa_id) is not None
    except sqlite3.Error:
        return True

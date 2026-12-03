"""Jalur tautan orang tua (`/ortu/<token>`, tanpa login): tautan relatif tidak boleh berakhir di login.

Keputusan Pemilik 3 Des 2026 (4e-2): di jalur tautan tidak ada "← Kembali" ke /murid, dan tombol yang menuju rute
berlogin diganti tautan WhatsApp admin atau kalimat. Tes ini memakai server HTTP nyata dan TIDAK mengikuti redirect:
setiap tautan relatif di halaman diminta anonim, dan tidak boleh 303 ke /masuk. Tiga keadaan: tanpa PIN, PIN tertutup,
dan PIN terbuka (cookie tirai). Data sintetis; tanpa jaringan.
"""
from __future__ import annotations

import html as html_lib
import re
import types
import urllib.error
import urllib.parse
import urllib.request

import pytest

import auth
import daftar_anak_gate
import database
import harian_langganan_ringkas as ringkas
import kelas_masa
import orang_tua_data as data_modul
import orang_tua_kartu_les_baca as baca_modul
import orang_tua_pages as halaman_ortu
import paket_belajar_katalog as katalog
import pesanan_pages
import pin_orang_tua_store as pin_store
import tautan_ortu_dasar as dasar
import tautan_ortu_laju as laju
import tautan_ortu_token as tok
import tirai_tautan
from http_test_kit import ServerUji

KUNCI_HEX = "ab" * 32
OLEH = "akun_" + "0" * 32
KINI = "2026-11-28T10:00:00"
NAMA_ANAK = "Raka Sintetis"
AKUN_MURID = "raka-m"
SANDI_MURID_UJI = "sandi-raka-sintetis-123"
PIN_ANAK = "4821"
WAKTU_PIN = 1_800_000_000
JALUR_TAUTAN = "/ortu/"
JALUR_MASUK = "/masuk"
JALUR_AKUN = "/murid/orang-tua"
NOMOR_ADMIN = "https://wa.me/6281200000001"
HARGA_KOSONG = {"private": None, "mini": None}
POLA_HREF = re.compile(r'href="([^"]+)"')


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _minta(server, jalur, *, data=None, cookie=None):
    """Satu permintaan tanpa mengikuti redirect: (kode, isi, header). 303 ke /masuk tetap terlihat."""
    isi = None if data is None else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(server.alamat + jalur, data=isi)
    if cookie:
        req.add_header("Cookie", cookie)
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", "replace"), dict(galat.headers)


def _hrefs(isi: str) -> list:
    """Tautan relatif (diawali /) di halaman, tanpa jangkar (#) dan tanpa tautan eksternal."""
    return sorted({html_lib.unescape(h) for h in POLA_HREF.findall(isi) if h.startswith("/")})


def _ditolak_ke_masuk(server, jalur: str) -> bool:
    kode, _, header = _minta(server, jalur)
    return kode == 303 and JALUR_MASUK in header.get("Location", "")


@pytest.fixture
def dunia(tmp_path, monkeypatch):
    laju._reset()
    tirai_tautan._reset()
    server = ServerUji(tmp_path, monkeypatch)
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    monkeypatch.setenv("PAKET_BELAJAR", "1")
    monkeypatch.setenv("LATIHAN_HARIAN", "1")
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    with server.buka() as kon:
        anak = database.tambah_siswa(kon, NAMA_ANAK, "P4", pemilik="koordinator-sintetis")
    auth.tambah_akun_dan_principal(AKUN_MURID, SANDI_MURID_UJI, "murid", siswa_id=anak)
    bearer = dasar.pastikan_tautan(anak, OLEH, kini=KINI)
    yield types.SimpleNamespace(server=server, anak=anak, bearer=bearer, jalur=JALUR_TAUTAN + bearer)
    tirai_tautan._reset()
    laju._reset()
    server.berhenti()


def _keadaan(dunia, keadaan: str):
    """(jalur, cookie) untuk keadaan: tanpa PIN, PIN tertutup, atau PIN terbuka (cookie tirai dari PIN benar)."""
    if keadaan == "tanpa_pin":
        return dunia.jalur, None
    with dunia.server.buka() as kon:
        pin_store.simpan(kon, dunia.anak, PIN_ANAK, WAKTU_PIN)
    if keadaan == "pin_tertutup":
        return dunia.jalur, None
    isian = {"token": tirai_tautan.buat_token_form(dunia.bearer, dunia.anak), "pin": PIN_ANAK}
    kode, _, header = _minta(dunia.server, dunia.jalur, data=isian)
    assert kode == 303, kode
    return dunia.jalur, header["Set-Cookie"].split(";")[0]


def test_kontrol_tautan_tanpa_pin_menampilkan_halaman_anak(dunia):
    kode, isi, _ = _minta(dunia.server, dunia.jalur)
    assert kode == 200 and NAMA_ANAK in isi


def test_kontrol_pin_tertutup_hanya_form_tanpa_data_anak(dunia):
    jalur, _ = _keadaan(dunia, "pin_tertutup")
    kode, isi, _ = _minta(dunia.server, jalur)
    assert kode == 200 and NAMA_ANAK not in isi and 'name="pin"' in isi


def test_kontrol_pin_terbuka_menampilkan_halaman_anak(dunia):
    jalur, cookie = _keadaan(dunia, "pin_terbuka")
    kode, isi, _ = _minta(dunia.server, jalur, cookie=cookie)
    assert kode == 200 and NAMA_ANAK in isi


def test_kontrol_akun_murid_tetap_memuat_tautan_rute_berlogin(dunia):
    kode, _, header = _minta(dunia.server, JALUR_MASUK, data={"nama": AKUN_MURID, "sandi": SANDI_MURID_UJI})
    assert kode == 303, kode
    cookie = header["Set-Cookie"].split(";")[0]
    kode, isi, _ = _minta(dunia.server, JALUR_AKUN, cookie=cookie)
    assert kode == 200
    assert "/pembayaran?produk=langganan" in isi and "/murid/paket/pilih" in isi


@pytest.mark.parametrize("keadaan", ["tanpa_pin", "pin_tertutup", "pin_terbuka"])
def test_tautan_anonim_tidak_memuat_tautan_yang_ditolak_ke_masuk(dunia, keadaan):
    jalur, cookie = _keadaan(dunia, keadaan)
    kode, isi, _ = _minta(dunia.server, jalur, cookie=cookie)
    assert kode == 200
    bermasalah = [h for h in _hrefs(isi) if _ditolak_ke_masuk(dunia.server, h)]
    assert bermasalah == []


def _les(kode: str, nama: str, **ganti) -> baca_modul.Les:
    dasar_les = dict(paket_kode=kode, paket_nama=nama, mode="online", sesi_selesai=3, total=8, jadwal_rutin="",
                     kelompok="Kelompok Bilangan" if kode == katalog.KODE_MINI else None,
                     berikutnya={"ke": 4, "mulai": "2026-12-10T09:00:00", "menit": 60, "berlangsung": False})
    return baca_modul.Les(**{**dasar_les, **ganti})


SELESAI = {"hadir": 8, "total": 8, "materi": [], "catatan_guru": None, "cek_ulang": None}
TAGIHAN = kelas_masa.KartuTagihan(katalog.KODE_MINI, "Mini Class", 2, katalog.STATUS_BELUM_BAYAR,
                                  "2026-12-28T00:00:00", 300000, 300000)
DATA_BELUM_CEK = {"status": "belum_mulai"}
DATA_CEK_SELESAI = {"status": "selesai", "skor": 25, "kategori": "Perlu penguatan",
                     "ringkasan": {"kuat": [], "perlu": []}, "jumlah_soal": 20}
# kondisi: (kwargs halaman, penanda yang harus tampil sebagai kontrol positif, isian DataOrangTua di atas dasar)
KONDISI = {
    "tanpa_paket": ({}, NAMA_ANAK, {}),
    "les_berjalan": ({"les": _les(katalog.KODE_MINI, "Mini Class")}, "Paket Mini Class", {}),
    "les_selesai": ({"les": _les(katalog.KODE_PRIVATE, "Private", sesi_selesai=8, berikutnya=None),
                     "selesai": SELESAI}, "Paket Private selesai", {}),
    "tagihan_belum_bayar": ({"tagihan_paket": (TAGIHAN,)}, "Tagihan paket 2", {}),
    "cek_selesai_tanpa_pesanan": ({}, f"Langkah berikutnya untuk {NAMA_ANAK}", {"hasil_cek": DATA_CEK_SELESAI}),
    "pesanan_lunas": ({}, "Belajar dengan guru", {"status_pesanan": pesanan_pages.STATUS_SUDAH_DIBAYAR}),
}


def _halaman_tautan(kondisi: str, *, latihan: bool, nomor_wa: str) -> str:
    """Isi jalur tautan (baca saja) untuk satu kondisi, memakai komposisi halaman orang tua yang sama."""
    kwargs, _penanda, isian_khusus = KONDISI[kondisi]
    isian = {"hasil_cek": DATA_BELUM_CEK, "laporan": None, "status_pesanan": None, **isian_khusus}
    langganan = ringkas.Ringkasan("gratis", None, 0, None) if latihan else None
    data = data_modul.DataOrangTua(NAMA_ANAK, langganan=langganan, kode_murid="JM-K7P-4QX", **isian)
    halaman = halaman_ortu.halaman_isi(data, False, tautan_paket=True, harga_kelas=HARGA_KOSONG, pilihan_lain=True,
                                       baca_saja=True, sertakan_peta=True, nomor_wa=nomor_wa, **kwargs)
    return halaman.decode("utf-8")


@pytest.mark.parametrize("nomor_wa", ["", NOMOR_ADMIN])
@pytest.mark.parametrize("latihan", [True, False])
@pytest.mark.parametrize("kondisi", list(KONDISI))
def test_render_jalur_tautan_tanpa_tautan_rute_masuk(dunia, kondisi, latihan, nomor_wa):
    # Arrange / Act
    isi = _halaman_tautan(kondisi, latihan=latihan, nomor_wa=nomor_wa)
    # Assert: kontrol positif (halaman sungguhan) lalu tidak ada tautan relatif yang ditolak ke /masuk
    assert KONDISI[kondisi][1] in isi
    bermasalah = [h for h in _hrefs(isi) if _ditolak_ke_masuk(dunia.server, h)]
    assert bermasalah == []

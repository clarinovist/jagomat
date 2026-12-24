"""Tolak terlambat lewat HTTP nyata: pesan admin jujur, orang tua bisa unggah ulang, detail tagihan menyebut 24 jam.

Satu skenario per ledger (kelas, Latihan Harian, Paket Lomba); Peta ada di `test_pembayaran_lanjutan_peta_http.py`.
Data dan jam sintetis; penolakan dikirim lewat form admin asli.
"""
from __future__ import annotations

import html

import pytest

import admin_http
import admin_security
import admin_store
import auth
import lomba_paket_kit as K
import pembayaran_lanjutan as pl
import pembayaran_lanjutan_buka
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from bukti_kit import PNG, bukti
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN
from harian_kit import M as HARIAN_MURID
from harian_kit import buat as buat_harian
from harian_kit import unggah as unggah_harian
from kelas_http_kit import (baca_admin, buat_dan_unggah, buat_murid, jam, kidup, kmati,  # noqa: F401
                            minta_mentah, minta_multipart, order_terakhir, server, tagihan_halaman, token, unggah)

LEWAT_JAM = 80
# Jam sintetis mulai 23 Nov 03.00 UTC; tolak +80 jam lalu lanjutan 24 jam = 27 Nov 18.00 WIB.
TANGGAL_LANJUTAN = "27 Nov"
TAGIHAN_ADMIN = "/admin/pesanan/tagihan?kode=%s"
LOMBA_MURID = "/murid/paket-lomba"


def _putus(server, cookie, rute, aksi, order_id, bukti_id, *, tolak=True):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    data = {"csrf": admin_http._csrf(akun, cookie), "reauth": SANDI_ADMIN,
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi,
                                                     {"target_id": order_id, "target_revisi": bukti_id}),
            **({"alasan_kode": "nominal"} if tolak else {})}
    return minta_mentah(server, rute, None, data, {"Cookie": "osn_sesi=" + cookie})


def _teks(server, jalur, *, akun=None, cookie=None):
    kode, isi, _ = (minta_mentah(server, jalur, akun) if cookie is None else minta_admin(server, jalur, cookie))
    assert kode == 200, (jalur, kode)
    return html.unescape(isi)


class Kelas:
    rute, aksi, aksi_setuju = "/admin/kelas/tolak", "tolak_kelas", "setujui_kelas"
    kode_hasil = "kelas_tolak"
    penulis = "buka_kelas"

    def __init__(self, server):
        self.server = server
        self.murid = buat_murid(server, "murid-kelas", "Anak Kelas")
        self.order_id = buat_dan_unggah(server, self.murid, "mini")

    def bukti_id(self):
        return baca_admin("SELECT MAX(id) AS id FROM kelas_bukti")[0]["id"]

    def halaman_bayar(self):
        """Halaman orang tua (kartu "Perlu unggah ulang" beralasan) lalu halaman Pembayaran (form unggah)."""
        ortu = _teks(self.server, "/murid/orang-tua", akun=self.murid.akun)
        assert "Perlu unggah ulang" in ortu
        kode, bayar, _ = tagihan_halaman(self.server, self.murid, "mini")
        assert kode == 200, kode
        return ortu + html.unescape(bayar)

    def unggah_ulang(self):
        return unggah(self.server, self.murid, PNG, kode="mini")[0]

    def order_baru(self):
        return order_terakhir()["id"]


class Harian:
    rute, aksi, aksi_setuju = "/admin/langganan/tolak", "tolak_langganan", "setujui_langganan"
    kode_hasil = "verifikasi_tolak"
    penulis = "buka_harian"

    def __init__(self, server):
        self.server = server
        self.murid = buat_murid(server, "murid-harian", "Anak Harian")
        assert buat_harian(server, self.murid)[0] == 303
        assert unggah_harian(server, self.murid)[0] == 303
        self.order_id = self.order_baru()

    def _satu(self, sql):
        with self.server.buka() as kon:
            return kon.execute(sql).fetchone()[0]

    def bukti_id(self):
        return self._satu("SELECT MAX(id) FROM harian_bukti")

    def halaman_bayar(self):
        return _teks(self.server, HARIAN_MURID, akun=self.murid.akun)

    def unggah_ulang(self):
        return unggah_harian(self.server, self.murid, PNG)[0]

    def order_baru(self):
        return self._satu("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC LIMIT 1")


class Lomba(Harian):
    rute, aksi, aksi_setuju = "/admin/bukti-lomba/tolak", "tolak_paket_lomba", "setujui_paket_lomba"
    penulis = "buka_lomba"

    def __init__(self, server):
        self.server = server
        self.murid = buat_murid(server, "murid-lomba", "Anak Lomba")
        with server.buka() as kon:
            K.siapkan_event(kon)
            paket = K.paket(kon)
            K.tagih(kon, self.murid.siswa_id, paket, kini=server.jam())
            K.unggah(kon, self.murid.siswa_id, kini=server.jam())
        self.order_id = self.order_baru()

    def bukti_id(self):
        return self._satu("SELECT MAX(id) FROM lombapaket_bukti")

    def halaman_bayar(self):
        return _teks(self.server, LOMBA_MURID, akun=self.murid.akun)

    def unggah_ulang(self):
        isian = bukti(token(self.murid.akun, "lombapaket_bukti"), PNG)
        return minta_multipart(self.server, LOMBA_MURID + "/bukti", self.murid.akun, isian)[0]

    def order_baru(self):
        return self._satu("SELECT id FROM lombapaket_order ORDER BY dibuat DESC,id DESC LIMIT 1")


@pytest.fixture()
def semua(kidup, jam, monkeypatch):
    monkeypatch.setenv("LATIHAN_HARIAN", "1")
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    kidup.jam = jam
    return kidup


@pytest.fixture(params=(Kelas, Harian, Lomba), ids=("kelas", "harian", "lomba"))
def jalur(request, semua):
    return request.param(semua)


def _tolak_terlambat(jalur):
    jalur.server.jam.maju_jam(LEWAT_JAM)
    cookie = login_admin(jalur.server)
    kode, _isi, tajuk = _putus(jalur.server, cookie, jalur.rute, jalur.aksi, jalur.order_id, jalur.bukti_id())
    assert kode == 303
    return cookie, tajuk["Location"]


def test_tolak_terlambat_orang_tua_bisa_unggah_ulang_sampai_disetujui(jalur):
    cookie, tujuan = _tolak_terlambat(jalur)
    baru = jalur.order_baru()
    assert baru != jalur.order_id
    assert tujuan.endswith("hasil=" + jalur.kode_hasil)
    assert pl.COPY_HASIL_HABIS not in _teks(jalur.server, tujuan, cookie=cookie)
    ortu = jalur.halaman_bayar()
    assert "Nominal tidak sesuai" in ortu and TANGGAL_LANJUTAN in ortu and 'name="berkas"' in ortu
    detail = _teks(jalur.server, TAGIHAN_ADMIN % baru + "&tab=perjalanan", cookie=cookie)
    assert "batas bayar 24 jam" in detail and "batas bayar 72 jam" not in detail
    assert jalur.unggah_ulang() == 303
    rute = jalur.rute.replace("/tolak", "/setujui")
    assert _putus(jalur.server, cookie, rute, jalur.aksi_setuju, baru, jalur.bukti_id(), tolak=False)[0] == 303


def test_lanjutan_kedaluwarsa_di_detail_tagihan_menyebut_24_jam(jalur):
    cookie, _tujuan = _tolak_terlambat(jalur)
    baru = jalur.order_baru()
    jalur.server.jam.maju_jam(pl.JAM_LANJUTAN)
    detail = _teks(jalur.server, TAGIHAN_ADMIN % baru, cookie=cookie)
    assert "Lewat batas bayar 24 jam tanpa bukti" in detail and "72 jam" not in detail
    lama = _teks(jalur.server, TAGIHAN_ADMIN % jalur.order_id, cookie=cookie)
    assert "Lewat batas bayar 72 jam dan buktinya ditolak" in lama and "tanpa bukti" not in lama
    lama = _teks(jalur.server, TAGIHAN_ADMIN % jalur.order_id + "&tab=perjalanan", cookie=cookie)
    assert "lewat 72 jam, bukti ditolak" in lama and "tanpa bukti" not in lama


def test_tolak_terlambat_tanpa_lanjutan_pesan_jujur(jalur, monkeypatch):
    monkeypatch.setattr(pembayaran_lanjutan_buka, jalur.penulis, lambda *a, **k: False)
    cookie, tujuan = _tolak_terlambat(jalur)
    assert tujuan.endswith("hasil=" + jalur.kode_hasil + pl.AKHIRAN_HABIS)
    assert pl.COPY_HASIL_HABIS in _teks(jalur.server, tujuan, cookie=cookie)
    assert jalur.order_baru() == jalur.order_id


def test_dialog_konfirmasi_tolak_menyebut_24_jam(jalur):
    cookie = login_admin(jalur.server)
    awalan = jalur.rute.rsplit("/", 1)[0]
    assert pl.COPY_KONFIRMASI_TOLAK in _teks(jalur.server, "%s/verifikasi?order=%s" % (awalan, jalur.order_id),
                                             cookie=cookie)

"""Tolak bukti SESUDAH jendela bayar: tagihan dilanjutkan 24 jam (keputusan Pemilik 24 Des 2026). Data sintetis.

Satu rangkaian aturan diuji pada keempat ledger uang (kelas, Latihan Harian, Paket Lomba, Peta Kemampuan) lewat
adaptor tipis di atas API yang sama dengan yang dipakai HTTP.
"""
from __future__ import annotations

import logging
from collections import namedtuple

import pytest

import database
import harian_langganan_putusan
import harian_langganan_store
import kelas_putusan
import kelas_status as ks
import kelas_store
import lomba_paket_beli
import lomba_paket_kit as K
import lomba_paket_putusan
import pesanan
import pesanan_dasar as d
import pesanan_jendela as jd
import pesanan_transfer as tf
import pesanan_transfer_tampil as tampil_peta
from kelas_kit import siapkan_db_kelas
from pesanan_kit import AKUN_A, AKUN_B, buat, operasi, ord_id, terapkan
from transfer_kit import berkas, sha, siapkan_db_transfer

T0 = "2026-12-01T03:00:00"
ADMIN = "admin_sintetis_a"
ALASAN = "foto buram"


def jam(n):
    """Waktu `n` jam sesudah tagihan dibuat."""
    return d.tambah_jam(T0, n)


UNGGAH = jam(1)
DALAM = jam(2)          # masih di jendela 72 jam
LEWAT = jam(80)         # sesudah jendela 72 jam
BATAS_LANJUTAN = jam(80 + 24)

# Potret sisi orang tua atas tagihan yang masih terbuka.
Tampak = namedtuple("Tampak", "order_id status alasan nominal kode kedaluwarsa boleh_unggah")


def _jumlah(kon, tabel):
    return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]


class Kelas:
    nama, menunggu = "kelas", "menunggu"

    def __init__(self, kon):
        self.kon = kon

    def tagih(self, waktu=T0, paket="mini"):
        return kelas_store.buat_tagihan(self.kon, AKUN_A, 1, paket, waktu, acak=lambda bebas: bebas[0]).order_id

    def unggah(self, order_id, n, waktu=UNGGAH, akun=AKUN_A):
        paket = ks.baris_order(self.kon, order_id)["paket"]
        return kelas_store.catat_bukti(self.kon, akun, 1, paket, "image/jpeg", 100, sha(n), berkas(n),
                                       waktu)["bukti_id"]

    def tolak(self, order_id, waktu, bukti, alasan=ALASAN):
        return kelas_putusan.tolak(self.kon, order_id, ADMIN, alasan, waktu, bukti_dilihat=bukti)

    def setujui(self, order_id, waktu, bukti):
        return kelas_putusan.setujui(self.kon, order_id, ADMIN, waktu, bukti_dilihat=bukti)

    def tampak(self, waktu, paket="mini"):
        ada = ks.order_terbuka(self.kon, AKUN_A, 1, paket, waktu)
        if ada is None:
            return None
        order, fakta, status = ada
        tagihan = ks.baris_tagihan(self.kon, order["id"])
        return Tampak(order["id"], status, fakta.alasan if status == "ditolak" else None, tagihan["total_transfer"],
                      tagihan["kode_unik"], order["kedaluwarsa"], waktu < order["kedaluwarsa"])

    def status(self, order_id, waktu):
        return kelas_putusan.detail(self.kon, order_id, waktu)["status"]

    def jumlah_order(self):
        return _jumlah(self.kon, "kelas_order")


class Harian:
    nama, menunggu = "harian", "menunggu_verifikasi"

    def __init__(self, kon):
        self.kon = kon
        self.siswa = K.anak(kon)

    def tagih(self, waktu=T0):
        return harian_langganan_store.buat_tagihan(self.kon, self.siswa, "bulanan", waktu,
                                                   acak=lambda bebas: bebas[0])["order_id"]

    def unggah(self, order_id, n, waktu=UNGGAH):
        return harian_langganan_store.catat_bukti(self.kon, self.siswa, "image/png", 100, sha(n), berkas(n),
                                                  waktu)["bukti_id"]

    def tolak(self, order_id, waktu, bukti, alasan=ALASAN):
        return harian_langganan_putusan.tolak(self.kon, order_id, ADMIN, alasan, waktu, bukti_dilihat=bukti)

    def setujui(self, order_id, waktu, bukti):
        return harian_langganan_putusan.setujui(self.kon, order_id, ADMIN, waktu, bukti_dilihat=bukti)

    def tampak(self, waktu):
        t = harian_langganan_store.tampilan_terbuka(self.kon, self.siswa, waktu)
        return None if t is None else Tampak(t.order_id, t.status, t.alasan_tolak, t.nominal, t.kode_unik,
                                             t.kedaluwarsa, t.boleh_unggah)

    def status(self, order_id, waktu):
        return harian_langganan_putusan.detail(self.kon, order_id, waktu)["status"]

    def jumlah_order(self):
        return _jumlah(self.kon, "harian_order")


class Lomba:
    nama, menunggu = "lombapaket", "menunggu_verifikasi"

    def __init__(self, kon):
        K.siapkan_event(kon)
        self.kon = kon
        self.siswa, self.paket = K.anak(kon), K.paket(kon)

    def tagih(self, waktu=T0):
        return K.tagih(self.kon, self.siswa, self.paket, kini=waktu)

    def unggah(self, order_id, n, waktu=UNGGAH):
        lomba_paket_beli.catat_bukti(self.kon, self.siswa, "image/png", 10, sha(n), berkas(n), waktu)
        return self.kon.execute("SELECT MAX(id) FROM lombapaket_bukti").fetchone()[0]

    def tolak(self, order_id, waktu, bukti, alasan=ALASAN):
        return lomba_paket_putusan.tolak(self.kon, order_id, ADMIN, alasan, waktu, bukti_dilihat=bukti)

    def setujui(self, order_id, waktu, bukti):
        return lomba_paket_putusan.setujui(self.kon, order_id, ADMIN, waktu, bukti_dilihat=bukti)

    def tampak(self, waktu):
        t = lomba_paket_beli.terbuka(self.kon, self.siswa, waktu)
        if t is None:
            return None
        kode = self.kon.execute("SELECT kode_unik FROM lombapaket_tagihan WHERE order_id=?",
                                (t.order_id,)).fetchone()[0]
        return Tampak(t.order_id, t.status, t.alasan_tolak, t.nominal, kode, t.kedaluwarsa, t.boleh_unggah)

    def status(self, order_id, waktu):
        return lomba_paket_putusan.detail(self.kon, order_id, waktu)["status"]

    def jumlah_order(self):
        return _jumlah(self.kon, "lombapaket_order")


class Peta:
    """Peta memakai order yang sama; lanjutannya berupa jendela bayar baru."""
    nama, menunggu = "peta", "menunggu_verifikasi"

    def __init__(self, kon):
        self.kon = kon

    def tagih(self, waktu=T0):
        order = buat(self.kon, 1, sekarang=waktu)
        tf.buat_tagihan_transfer(self.kon, order["order_id"], AKUN_A, waktu, acak=lambda bebas: bebas[0])
        return order["order_id"]

    def unggah(self, order_id, n, waktu=UNGGAH, akun=AKUN_A):
        return tf.catat_bukti(self.kon, order_id, akun, "image/jpeg", 100, sha(n), berkas(n), waktu)["bukti_id"]

    def tolak(self, order_id, waktu, bukti, alasan=ALASAN):
        return tf.tolak(self.kon, order_id, ADMIN, alasan, waktu, bukti_terakhir_id=bukti)

    def setujui(self, order_id, waktu, bukti):
        return tf.setujui(self.kon, order_id, ADMIN, waktu, bukti_terakhir_id=bukti)

    def tampak(self, waktu):
        t = tampil_peta.baca(self.kon, ord_id(1), AKUN_A, waktu)
        if t.status == "kedaluwarsa":
            return None
        kode = None if t.nominal is None else tf.ambil_tagihan(self.kon, ord_id(1), AKUN_A)["kode_unik"]
        return Tampak(ord_id(1), t.status, t.alasan_tolak, t.nominal, kode, t.kedaluwarsa, t.boleh_unggah)

    def status(self, order_id, waktu):
        return tampil_peta.baca(self.kon, order_id, AKUN_A, waktu).status

    def jumlah_order(self):
        return _jumlah(self.kon, "pesanan_jendela")


@pytest.fixture()
def kon_admin_kelas(tmp_path):
    with d.buka(siapkan_db_kelas(tmp_path), tulis_data=True) as kon:
        yield kon


@pytest.fixture()
def kon_admin_peta(tmp_path):
    with d.buka(siapkan_db_transfer(tmp_path), tulis_data=True) as kon:
        yield kon


@pytest.fixture()
def kon_belajar(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        yield kon


@pytest.fixture(params=(Kelas, Harian, Lomba, Peta), ids=lambda kelas: kelas.nama)
def jalur(request):
    fixture = {Kelas: "kon_admin_kelas", Peta: "kon_admin_peta"}.get(request.param, "kon_belajar")
    return request.param(request.getfixturevalue(fixture))


def _ditolak_terlambat(jalur):
    """Tagihan dibuat, bukti masuk, admin baru menolak sesudah 72 jam."""
    order_id = jalur.tagih()
    awal = jalur.tampak(T0)
    hasil = jalur.tolak(order_id, LEWAT, jalur.unggah(order_id, 1))
    return awal, hasil


# --- aturan bersama keempat ledger ----------------------------------------------------------------

def test_tolak_sesudah_72_jam_membuka_24_jam_dengan_nominal_dan_alasan_sama(jalur):
    awal, hasil = _ditolak_terlambat(jalur)
    sesudah = jalur.tampak(LEWAT)
    assert hasil["lanjutan"] is True
    assert (sesudah.status, sesudah.alasan, sesudah.boleh_unggah) == ("ditolak", ALASAN, True)
    assert (sesudah.nominal, sesudah.kode) == (awal.nominal, awal.kode)
    assert sesudah.kedaluwarsa == BATAS_LANJUTAN
    assert jalur.status(sesudah.order_id, jam(80 + 23)) == "ditolak"


def test_unggah_ulang_pada_lanjutan_lalu_disetujui_sampai_akses_aktif(jalur):
    _ditolak_terlambat(jalur)
    order_id = jalur.tampak(LEWAT).order_id
    bukti = jalur.unggah(order_id, 2, jam(81))
    assert jalur.status(order_id, jam(200)) == jalur.menunggu
    jalur.setujui(order_id, jam(82), bukti)
    assert jalur.status(order_id, jam(83)) in ("aktif", "sudah_dibayar", "lunas")


def test_lewat_24_jam_tanpa_bukti_kedaluwarsa_dan_bisa_tagihan_baru(jalur):
    _ditolak_terlambat(jalur)
    order_id = jalur.tampak(LEWAT).order_id
    assert jalur.status(order_id, BATAS_LANJUTAN) == "kedaluwarsa"
    assert jalur.tampak(BATAS_LANJUTAN) is None
    if jalur.nama == "peta":
        jd.buka_jendela_ulang(jalur.kon, order_id, AKUN_A, BATAS_LANJUTAN, "ulg-sintetis-0001")
        tf.buat_tagihan_transfer(jalur.kon, order_id, AKUN_A, BATAS_LANJUTAN)
    else:
        order_id = jalur.tagih(BATAS_LANJUTAN)
    baru = jalur.tampak(BATAS_LANJUTAN)
    assert (baru.status, baru.alasan) == ("belum_bayar", None)


def test_tolak_sebelum_72_jam_tetap_seperti_semula(jalur, caplog):
    order_id = jalur.tagih()
    jumlah = jalur.jumlah_order()
    hasil = jalur.tolak(order_id, DALAM, jalur.unggah(order_id, 1))
    sesudah = jalur.tampak(DALAM)
    assert hasil["lanjutan"] is False
    assert jalur.jumlah_order() == jumlah
    assert (sesudah.order_id, sesudah.status, sesudah.kedaluwarsa) == (order_id, "ditolak", jam(72))
    assert jalur.status(order_id, jam(72)) == "kedaluwarsa"
    # Lanjutan tidak boleh dicoba sama sekali: tanpa catatan "tidak dibuka" (trigger DB bukan penjaganya).
    assert "lanjutan bayar" not in caplog.text


def test_kiriman_tolak_ganda_tidak_membuat_dua_lanjutan(jalur):
    order_id = jalur.tagih()
    bukti = jalur.unggah(order_id, 1)
    jalur.tolak(order_id, LEWAT, bukti)
    jumlah = jalur.jumlah_order()
    with pytest.raises(d.PesananKonflik):
        jalur.tolak(order_id, LEWAT, bukti)
    assert jalur.jumlah_order() == jumlah == 2


def test_lanjutan_yang_ditolak_terlambat_dilanjutkan_lagi(jalur):
    awal, _ = _ditolak_terlambat(jalur)
    order_id = jalur.tampak(LEWAT).order_id
    bukti = jalur.unggah(order_id, 2, jam(81))
    hasil = jalur.tolak(order_id, jam(200), bukti, alasan="nominal beda")
    sesudah = jalur.tampak(jam(200))
    assert hasil["lanjutan"] is True
    assert (sesudah.status, sesudah.alasan, sesudah.nominal) == ("ditolak", "nominal beda", awal.nominal)
    assert sesudah.kedaluwarsa == jam(224)
    assert jalur.jumlah_order() == 3


# --- penolakan tetap tercatat walau lanjutan tidak bisa dibuka ------------------------------------

def _tanpa_lanjutan(jalur, hasil, order_id, waktu):
    assert hasil["lanjutan"] is False
    assert jalur.status(order_id, waktu) == "kedaluwarsa"
    assert jalur.tampak(waktu) is None


def test_deposit_tidak_lagi_tersedia_tanpa_lanjutan_dan_tagihan_baru_tidak_mewarisi(kon_admin_kelas, caplog):
    kon = kon_admin_kelas
    order = buat(kon, 1, sekarang=T0)
    terapkan(kon, order, 1, sekarang=T0)
    jalur = Kelas(kon)
    order_id = jalur.tagih()
    assert ks.baris_tagihan(kon, order_id)["potongan_deposit"] > 0
    bukti = jalur.unggah(order_id, 1)
    basi = LEWAT
    pesanan.catat_refund(kon, order["order_id"], operasi(2), ADMIN, "kebijakan", UNGGAH)
    with caplog.at_level(logging.WARNING):
        hasil = jalur.tolak(order_id, basi, bukti)
    _tanpa_lanjutan(jalur, hasil, order_id, basi)
    assert _jumlah(kon, "kelas_verifikasi") == 1
    assert "lanjutan" in caplog.text and order_id not in caplog.text
    jalur.tagih(basi)                                       # order lain, `dibuat` sama persis dengan penolakan
    assert (jalur.tampak(basi).status, jalur.tampak(basi).alasan) == ("belum_bayar", None)


def test_deposit_ikut_lanjutan_dan_hanya_dipakai_sekali(kon_admin_kelas):
    kon = kon_admin_kelas
    order = buat(kon, 1, sekarang=T0)
    terapkan(kon, order, 1, sekarang=T0)
    jalur = Kelas(kon)
    awal, hasil = _ditolak_terlambat(jalur)
    baru = jalur.tampak(LEWAT).order_id
    assert hasil["lanjutan"] is True and jalur.tampak(LEWAT).nominal == awal.nominal
    assert ks.baris_tagihan(kon, baru)["deposit_order_id"] == order["order_id"]
    jalur.setujui(baru, jam(82), jalur.unggah(baru, 2, jam(81)))
    assert _jumlah(kon, "purna_voucher_pakai") == 1


@pytest.mark.parametrize("ubah", (
    "UPDATE lombapaket_katalog SET harga=harga+1000",
    "UPDATE lombapaket_katalog SET status='arsip'",
    "UPDATE lomba_event SET status='arsip'",
))
def test_lomba_katalog_atau_event_berubah_tanpa_lanjutan(kon_belajar, ubah, caplog):
    jalur = Lomba(kon_belajar)
    order_id = jalur.tagih()
    bukti = jalur.unggah(order_id, 1)
    kon_belajar.execute(ubah)
    kon_belajar.commit()
    with caplog.at_level(logging.WARNING):
        hasil = jalur.tolak(order_id, LEWAT, bukti)
    _tanpa_lanjutan(jalur, hasil, order_id, LEWAT)
    assert jalur.jumlah_order() == 1 and _jumlah(kon_belajar, "lombapaket_tagihan") == 1
    assert _jumlah(kon_belajar, "lombapaket_verifikasi") == 1
    assert "lanjutan" in caplog.text and order_id not in caplog.text


def test_lomba_tanggal_event_lewat_tanpa_lanjutan(kon_belajar):
    jalur = Lomba(kon_belajar)
    order_id = jalur.tagih()
    bukti = jalur.unggah(order_id, 1)
    sesudah_event = jam(24 * 25)                            # event sintetis 20 Des
    hasil = jalur.tolak(order_id, sesudah_event, bukti)
    _tanpa_lanjutan(jalur, hasil, order_id, sesudah_event)


def test_lomba_tagihan_baru_sedetik_dengan_penolakan_tidak_mewarisinya(kon_belajar):
    jalur = Lomba(kon_belajar)
    order_id = jalur.tagih()
    bukti = jalur.unggah(order_id, 1)
    kon_belajar.execute("UPDATE lombapaket_katalog SET harga=harga+1000")
    kon_belajar.commit()
    jalur.tolak(order_id, LEWAT, bukti)
    jalur.tagih(LEWAT)
    assert (jalur.tampak(LEWAT).status, jalur.tampak(LEWAT).alasan) == ("belum_bayar", None)


def _peta_di_batas_bukti(jalur):
    """Lima bukti (batas per order): empat ditolak di dalam jendela, yang kelima ditolak terlambat."""
    order_id = jalur.tagih()
    for n in range(1, 5):
        jalur.tolak(order_id, UNGGAH, jalur.unggah(order_id, n))
    return order_id, jalur.tolak(order_id, LEWAT, jalur.unggah(order_id, 5))


def test_peta_di_batas_bukti_tanpa_lanjutan_dan_jendela_ulang_tidak_mewarisi(kon_admin_peta):
    jalur = Peta(kon_admin_peta)
    order_id, hasil = _peta_di_batas_bukti(jalur)
    _tanpa_lanjutan(jalur, hasil, order_id, LEWAT)
    assert jalur.jumlah_order() == 1
    jd.buka_jendela_ulang(kon_admin_peta, order_id, AKUN_A, LEWAT, "ulg-sintetis-0002")
    assert (jalur.tampak(LEWAT).status, jalur.tampak(LEWAT).alasan) == ("belum_bayar", None)


def test_peta_di_batas_jendela_tanpa_lanjutan(kon_admin_peta):
    jalur = Peta(kon_admin_peta)
    order_id = jalur.tagih()
    waktu = T0
    for n in range(2, jd.MAKS_JENDELA + 1):
        waktu = d.tambah_jam(waktu, 73)
        jd.buka_jendela_ulang(kon_admin_peta, order_id, AKUN_A, waktu, "ulg-sintetis-%04d" % n)
    tf.buat_tagihan_transfer(kon_admin_peta, order_id, AKUN_A, waktu)
    bukti = jalur.unggah(order_id, 1, waktu)
    terlambat = d.tambah_jam(waktu, 73)
    _tanpa_lanjutan(jalur, jalur.tolak(order_id, terlambat, bukti), order_id, terlambat)
    assert jalur.jumlah_order() == jd.MAKS_JENDELA


# --- kepemilikan ----------------------------------------------------------------------------------

def test_lanjutan_kelas_tetap_milik_akun_yang_sama(kon_admin_kelas):
    jalur = Kelas(kon_admin_kelas)
    _ditolak_terlambat(jalur)
    baru = jalur.tampak(LEWAT).order_id
    with pytest.raises(d.PesananTidakDitemukan):
        kelas_store.tagihan_dari(kon_admin_kelas, AKUN_B, baru, LEWAT)
    with pytest.raises(d.PesananKonflik):                  # akun lain tidak punya tagihan untuk anak ini
        jalur.unggah(baru, 2, jam(81), akun=AKUN_B)
    assert _jumlah(kon_admin_kelas, "kelas_bukti") == 1


def test_lanjutan_peta_tetap_milik_akun_yang_sama(kon_admin_peta):
    jalur = Peta(kon_admin_peta)
    _ditolak_terlambat(jalur)
    with pytest.raises(d.PesananTidakDitemukan):
        tampil_peta.baca(kon_admin_peta, ord_id(1), AKUN_B, LEWAT)
    with pytest.raises(d.PesananTidakDitemukan):
        jalur.unggah(ord_id(1), 2, jam(81), akun=AKUN_B)

"""Deposit Peta dipegang tagihan kelas sejak dibuat (keputusan 24 Des 2026, P7). Data sintetis.

Masa 90 hari dinilai saat tagihan DIBUAT (lanjutan 24 jam: saat order pertama di rantai dibuat). Refund, sudah dipakai,
ditahan, dan belum lunas tetap dinilai saat ini. Tagihan baru dan pemulihan tagihan batal tetap menuntut deposit aktif
saat ini.
"""
import pytest

import kelas_batal
import kelas_dasar as k
import kelas_putusan
import kelas_rincian
import kelas_status as ks
import kelas_store
import pembayaran_lanjutan as pl
import pesanan
import pesanan_dasar as d
import pesanan_kit
import purna
from kelas_kit import (ADMIN, AKUN_A, KINI, SESUDAH_DEPOSIT, SESUDAH_UPLOAD, baris, db_kelas, kon_kelas,  # noqa: F401
                       menunggu, peta_lunas, setuju, sisip_order, sisip_tagihan, sisip_verifikasi, sisip_bukti,
                       tagih, unggah)
from tagihan_kit import db_tagihan, kon_tagihan  # noqa: F401

# Deposit berlaku sampai 2027-02-16T10:00:00; tagihan rantai dibuat sebelum itu, ditolak sesudah 72 jam.
SEBELUM_HABIS = "2027-02-16T00:00:00"
UNGGAH_1 = "2027-02-16T00:30:00"
TOLAK_1 = d.tambah_jam(SEBELUM_HABIS, 80)
UNGGAH_2 = d.tambah_jam(TOLAK_1, 1)
TOLAK_2 = d.tambah_jam(TOLAK_1, 30)
UNGGAH_3 = d.tambah_jam(TOLAK_2, 1)
SETUJU_AKHIR = d.tambah_jam(TOLAK_2, 2)


def tulisan(kon):
    return {t: baris(kon, t) for t in ("kelas_verifikasi", "kelas_akses", "purna_voucher_pakai")}


def pakai(kon):
    return [(b[1], b[2], b[3], b[4]) for b in baris(kon, "purna_voucher_pakai")]


def tolak(kon, order_id, waktu, bukti):
    return kelas_putusan.tolak(kon, order_id, ADMIN, "foto buram", waktu, bukti_dilihat=bukti)


def setujui(kon, order_id, waktu, bukti):
    return kelas_putusan.setujui(kon, order_id, ADMIN, waktu, bukti_dilihat=bukti)


def terbuka(kon, waktu):
    ada = ks.order_terbuka(kon, AKUN_A, 1, "mini", waktu)
    return None if ada is None else ada[0]["id"]


# --- disetujui sesudah 90 hari ------------------------------------------------------------------------

def test_disetujui_sesudah_90_hari_aktif_deposit_dipakai_sekali_nominal_sama(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    tagihan, bukti = menunggu(kon_kelas, 1, "mini", 1)
    sebelum = tuple(ks.baris_tagihan(kon_kelas, tagihan.order_id))
    hasil = setuju(kon_kelas, tagihan, bukti, sekarang=SESUDAH_DEPOSIT)
    assert (hasil["status"], hasil["baru"]) == ("aktif", True)
    assert pakai(kon_kelas) == [(peta, ADMIN, "kelas", SESUDAH_DEPOSIT)]       # dibuat = waktu pencatatan
    assert tuple(ks.baris_tagihan(kon_kelas, tagihan.order_id)) == sebelum
    assert setuju(kon_kelas, tagihan, bukti, sekarang=SESUDAH_DEPOSIT)["baru"] is False
    assert len(pakai(kon_kelas)) == 1
    assert purna.keadaan(kon_kelas, peta, SESUDAH_DEPOSIT).voucher == "dipakai"


# --- yang tetap dinilai saat ini ----------------------------------------------------------------------

def test_deposit_direfund_tetap_ditolak_sesudah_90_hari_tanpa_tulisan(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    tagihan, bukti = menunggu(kon_kelas, 1, "mini", 1)
    pesanan.catat_refund(kon_kelas, peta, pesanan_kit.operasi(2), ADMIN, "kebijakan", SESUDAH_UPLOAD)
    sebelum = tulisan(kon_kelas)
    with pytest.raises(k.DepositTidakAktif):
        setuju(kon_kelas, tagihan, bukti, sekarang=SESUDAH_DEPOSIT)
    assert tulisan(kon_kelas) == sebelum and not kon_kelas.in_transaction


def test_deposit_dipakai_di_tempat_lain_ditolak_sesudah_90_hari(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    tagihan, bukti = menunggu(kon_kelas, 1, "mini", 1)
    purna.catat_pakai(kon_kelas, peta, pesanan_kit.operasi(1), ADMIN, "lainnya", SESUDAH_UPLOAD)
    sebelum = tulisan(kon_kelas)
    with pytest.raises(k.DepositTidakAktif):
        setuju(kon_kelas, tagihan, bukti, sekarang=SESUDAH_DEPOSIT)
    assert tulisan(kon_kelas) == sebelum


def test_deposit_ditahan_ditolak_sesudah_90_hari(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    tagihan, bukti = menunggu(kon_kelas, 1, "mini", 1)
    pesanan_kit.terapkan(kon_kelas, {"order_id": peta}, 9, sekarang=SESUDAH_UPLOAD, transaction_status="chargeback",
                         transaction_id="trx-sintetis-0001")
    assert purna.keadaan(kon_kelas, peta, SESUDAH_UPLOAD).voucher == "ditahan"      # premis
    sebelum = tulisan(kon_kelas)
    with pytest.raises(k.DepositTidakAktif, match="perlu diperiksa"):
        setuju(kon_kelas, tagihan, bukti, sekarang=SESUDAH_DEPOSIT)
    assert tulisan(kon_kelas) == sebelum


# --- tagihan baru dan pemulihan tetap memakai waktu sekarang ------------------------------------------

def test_tagihan_baru_sesudah_90_hari_tanpa_potongan(kon_kelas):
    peta_lunas(kon_kelas, 1)
    lama, bukti = menunggu(kon_kelas, 1, "mini", 1)
    assert lama.rincian.potongan_deposit == 49_000
    tolak(kon_kelas, lama.order_id, SESUDAH_UPLOAD, bukti)
    baru = tagih(kon_kelas, 1, "mini", sekarang=SESUDAH_DEPOSIT)
    assert baru.order_id != lama.order_id
    assert (baru.rincian.potongan_deposit, baru.rincian.nominal) == (0, 300_000)


def test_tagihan_batal_tidak_dipulihkan_sesudah_90_hari(kon_tagihan):
    peta_lunas(kon_tagihan, 1)
    tagihan = tagih(kon_tagihan, 1, "mini", sekarang=SEBELUM_HABIS)
    assert tagihan.rincian.potongan_deposit == 49_000
    kelas_batal.batalkan_tagihan(kon_tagihan, AKUN_A, 1, "mini", UNGGAH_1)
    kon_tagihan.commit()
    sebelum = kon_tagihan.total_changes
    with pytest.raises(k.KelasKonflik, match="deposit"):
        tagih(kon_tagihan, 1, "mini", sekarang="2027-02-16T11:00:00")
    assert kon_tagihan.total_changes == sebelum


# --- lanjutan 24 jam ----------------------------------------------------------------------------------

def _rantai_ditolak_terlambat(kon):
    """Tagihan dibuat sebelum deposit habis, bukti masuk, ditolak sesudah 72 jam (deposit sudah lewat 90 hari)."""
    peta = peta_lunas(kon, 1)
    awal = tagih(kon, 1, "mini", sekarang=SEBELUM_HABIS)
    bukti = unggah(kon, 1, "mini", 1, sekarang=UNGGAH_1)["bukti_id"]
    return peta, awal, tolak(kon, awal.order_id, TOLAK_1, bukti)


def test_lanjutan_dibuka_dan_bisa_disetujui_sesudah_deposit_habis_waktu(kon_kelas):
    peta, awal, hasil = _rantai_ditolak_terlambat(kon_kelas)
    assert hasil["lanjutan"] is True
    lanjut = terbuka(kon_kelas, TOLAK_1)
    tagihan = ks.baris_tagihan(kon_kelas, lanjut)
    assert (tagihan["deposit_order_id"], tagihan["nominal"]) == (peta, awal.rincian.nominal)
    bukti = unggah(kon_kelas, 1, "mini", 2, sekarang=UNGGAH_2)["bukti_id"]
    assert setujui(kon_kelas, lanjut, UNGGAH_2, bukti)["status"] == "aktif"
    assert pakai(kon_kelas) == [(peta, ADMIN, "kelas", UNGGAH_2)]


def test_lanjutan_kedua_tetap_memegang_deposit_dari_order_pertama(kon_kelas):
    peta, awal, _ = _rantai_ditolak_terlambat(kon_kelas)
    pertama = terbuka(kon_kelas, TOLAK_1)
    bukti = unggah(kon_kelas, 1, "mini", 2, sekarang=UNGGAH_2)["bukti_id"]
    assert tolak(kon_kelas, pertama, TOLAK_2, bukti)["lanjutan"] is True
    kedua = terbuka(kon_kelas, TOLAK_2)
    assert len({awal.order_id, pertama, kedua}) == 3
    assert kelas_rincian.waktu_pegang_deposit(kon_kelas, kedua) == SEBELUM_HABIS
    bukti = unggah(kon_kelas, 1, "mini", 3, sekarang=UNGGAH_3)["bukti_id"]
    assert setujui(kon_kelas, kedua, SETUJU_AKHIR, bukti)["status"] == "aktif"
    assert pakai(kon_kelas) == [(peta, ADMIN, "kelas", SETUJU_AKHIR)]


def test_lanjutan_dengan_deposit_direfund_tidak_dibuka(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    awal = tagih(kon_kelas, 1, "mini", sekarang=SEBELUM_HABIS)
    bukti = unggah(kon_kelas, 1, "mini", 1, sekarang=UNGGAH_1)["bukti_id"]
    pesanan.catat_refund(kon_kelas, peta, pesanan_kit.operasi(2), ADMIN, "kebijakan", UNGGAH_1)
    assert tolak(kon_kelas, awal.order_id, TOLAK_1, bukti)["lanjutan"] is False
    assert terbuka(kon_kelas, TOLAK_1) is None


def test_lanjutan_dengan_deposit_sudah_dipakai_tidak_dibuka(kon_kelas):
    peta = peta_lunas(kon_kelas, 1)
    awal = tagih(kon_kelas, 1, "mini", sekarang=SEBELUM_HABIS)
    bukti = unggah(kon_kelas, 1, "mini", 1, sekarang=UNGGAH_1)["bukti_id"]
    purna.catat_pakai(kon_kelas, peta, pesanan_kit.operasi(1), ADMIN, "lainnya", UNGGAH_1)
    assert tolak(kon_kelas, awal.order_id, TOLAK_1, bukti)["lanjutan"] is False
    assert terbuka(kon_kelas, TOLAK_1) is None


def test_lanjutan_yang_depositnya_direfund_sesudah_dibuka_tidak_bisa_disetujui(kon_kelas):
    peta, _, _ = _rantai_ditolak_terlambat(kon_kelas)
    lanjut = terbuka(kon_kelas, TOLAK_1)
    bukti = unggah(kon_kelas, 1, "mini", 2, sekarang=UNGGAH_2)["bukti_id"]
    pesanan.catat_refund(kon_kelas, peta, pesanan_kit.operasi(2), ADMIN, "kebijakan", UNGGAH_2)
    with pytest.raises(k.DepositTidakAktif):
        setujui(kon_kelas, lanjut, UNGGAH_2, bukti)
    assert pakai(kon_kelas) == []


def test_order_biasa_sedetik_dengan_penolakan_bukan_lanjutan(kon_kelas):
    """Asal-usul dibuktikan lewat id, bukan waktu yang sama: waktu pegangnya waktu dibuatnya sendiri."""
    lama = sisip_order(kon_kelas, 1, dibuat=KINI)
    sisip_tagihan(kon_kelas, lama)
    bukti = sisip_bukti(kon_kelas, lama)
    sisip_verifikasi(kon_kelas, lama, bukti, keputusan="tolak", alasan="buram", dibuat=SESUDAH_DEPOSIT)
    baru = sisip_order(kon_kelas, 2, dibuat=SESUDAH_DEPOSIT, kedaluwarsa="2027-02-20T00:00:00")
    assert pl.order_awal(kon_kelas, pl.LEDGER_KELAS, baru) == baru
    assert kelas_rincian.waktu_pegang_deposit(kon_kelas, baru) == SESUDAH_DEPOSIT

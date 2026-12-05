"""Efek refund Latihan Harian ke akses (5 Des 2026): berhenti tepat pada waktu refund, rantai lain tidak bergeser,
akses gratis sesudahnya, dan ringkasan orang tua tanpa keterangan atau nominal admin (data sintetis)."""
import pytest

import akses_harian
import database
import harian_langganan_akses as akses
import harian_langganan_dasar as h
import harian_langganan_pages as halaman
import harian_langganan_putusan as putusan
import harian_langganan_ringkas as ringkas
import harian_langganan_store as store
import harian_refund as hr
import pesanan_dasar as d

T0 = "2026-11-23T03:00:00"        # order 1 disetujui: akses 23 Nov s.d. 23 Des (03:00 UTC)
T_SEHARI = "2026-11-24T03:00:00"  # order 2 disetujui saat akses order 1 masih berjalan (rantai: mulai 23 Des)
T1 = "2026-11-25T03:00:00"        # refund order 1 dicatat, setelah order 2 disetujui
T2 = "2026-11-26T03:00:00"        # setelah refund
ADMIN = "admin_sintetis"
OPERASI = "rfd_" + "e" * 32
KETERANGAN_RAHASIA = "salah transfer dari rekening keluarga"


@pytest.fixture
def kon(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


_nomor = [0]


def anak(kon, nama="Anak Uji"):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return siswa


def setujui_di(kon, siswa, waktu):
    """Order bulanan baru yang disetujui pada `waktu`; mengembalikan order_id."""
    _nomor[0] += 1
    tagihan = store.buat_tagihan(kon, siswa, "bulanan", waktu)
    bukti = store.catat_bukti(kon, siswa, "image/png", 100, "%064x" % _nomor[0], "%032x" % _nomor[0], waktu)
    putusan.setujui(kon, tagihan["order_id"], ADMIN, waktu, bukti_dilihat=bukti["bukti_id"])
    return tagihan["order_id"]


def refund(kon, order_id, waktu, nominal=None, catatan="kebijakan", keterangan=None):
    return hr.catat_refund_harian(kon, order_id, OPERASI, ADMIN, catatan, waktu, keterangan=keterangan,
                                  nominal=nominal)


SEBELUM_T1 = "2026-11-25T02:59:59"


def test_refund_penuh_menghentikan_akses_tepat_pada_waktu_refund(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    refund(kon, oid, T1)
    assert akses.berakhir_aktif(kon, siswa, SEBELUM_T1) is not None
    assert akses.berakhir_aktif(kon, siswa, T1) is None


def test_refund_sebagian_juga_menghentikan_akses_pada_waktu_refund(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    refund(kon, oid, T1, nominal=hr.rupiah_order(kon, oid) - 1)
    assert akses.berakhir_aktif(kon, siswa, T1) is None


def test_akses_harian_jatuh_ke_gratis_setelah_refund(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    sebelum = akses_harian.akses(kon, siswa, SEBELUM_T1)
    refund(kon, oid, T1)
    sesudah = akses_harian.akses(kon, siswa, T1)
    assert (sebelum.tanpa_batas, sebelum.sumber) == (True, akses_harian.SUMBER_LANGGANAN)
    assert (sesudah.tanpa_batas, sesudah.sumber) == (False, akses_harian.SUMBER_GRATIS)


def test_order_lain_di_rantai_tidak_bergeser_setelah_refund_order_sebelumnya(kon):
    siswa = anak(kon)
    oid1 = setujui_di(kon, siswa, T0)
    oid2 = setujui_di(kon, siswa, T_SEHARI)
    baris_sebelum = [b for b in akses.baris_efektif(kon, siswa) if b["order_id"] == oid2][0]
    refund(kon, oid1, T1)
    baris_sesudah = [b for b in akses.baris_efektif(kon, siswa) if b["order_id"] == oid2][0]
    assert (baris_sesudah["mulai"], baris_sesudah["berakhir"]) == (baris_sebelum["mulai"], baris_sebelum["berakhir"])
    # Celah 25 Nov s.d. 23 Des (order 1 dihentikan refund); order 2 tetap 23 Des s.d. 23 Jan.
    assert akses.berakhir_aktif(kon, siswa, "2026-12-30T03:00:00") == "2027-01-23T03:00:00"
    assert akses.berakhir_aktif(kon, siswa, "2026-12-10T03:00:00") is None


def test_celah_akibat_refund_memutus_rentang_aktif(kon):
    siswa = anak(kon)
    oid1 = setujui_di(kon, siswa, T0)
    setujui_di(kon, siswa, T_SEHARI)
    refund(kon, oid1, T1)
    assert akses.berakhir_aktif(kon, siswa, T2) is None


def test_order_baru_setelah_refund_memulai_rantai_dari_kini(kon):
    siswa = anak(kon)
    oid1 = setujui_di(kon, siswa, T0)
    refund(kon, oid1, T1)
    oid3 = setujui_di(kon, siswa, T2)
    baris3 = [b for b in akses.baris_efektif(kon, siswa) if b["order_id"] == oid3][0]
    assert baris3["mulai"] == T2
    assert akses.berakhir_aktif(kon, siswa, T2) == "2026-12-26T03:00:00"


def test_refund_order_terakhir_boleh_diikuti_pembelian_baru_tanpa_order_terbuka(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    refund(kon, oid, T1)
    baru = store.buat_tagihan(kon, siswa, "bulanan", T2)
    assert baru["baru"] is True
    assert store.tampilan_terbuka(kon, siswa, T2).status == h.STATUS_BELUM_BAYAR


def test_status_order_direfund_dan_tidak_lagi_terbuka(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    refund(kon, oid, T1)
    detail = putusan.detail(kon, oid, T2)
    assert detail["status"] == "direfund"
    assert store.tampilan_terbuka(kon, siswa, T2) is None


def test_ringkasan_orang_tua_dihentikan_tanpa_keterangan_atau_nominal(kon):
    siswa = anak(kon)
    oid = setujui_di(kon, siswa, T0)
    tagihan = hr.rupiah_order(kon, oid)
    refund(kon, oid, T1, nominal=tagihan - 1, catatan="lainnya", keterangan=KETERANGAN_RAHASIA)
    r = ringkas.ringkasan(kon, siswa, T2)
    assert r.dihentikan is True and r.sumber == akses_harian.SUMBER_GRATIS
    teks = halaman.kalimat_status(r)
    assert teks == halaman.COPY_DIHENTIKAN
    assert KETERANGAN_RAHASIA not in teks and str(tagihan - 1) not in teks and "Pengembalian" not in teks


def test_ringkasan_tidak_dihentikan_tanpa_refund(kon):
    siswa = anak(kon)
    setujui_di(kon, siswa, T0)
    r = ringkas.ringkasan(kon, siswa, T1)
    assert r.dihentikan is False and r.langganan_aktif is True

"""Momen per produk, diturunkan dari ledger yang ditulis domainnya sendiri (data sintetis)."""
import logging
import sqlite3

import pytest

import admin_store
import database
import guru_catatan_dasar
import harian_langganan_putusan
import harian_langganan_store
import harian_refund
import jadwal_store
import kelas_batal
import kelas_putusan
import lomba_paket_putusan
import pengembalian_kelas
import pesanan
import pesanan_transfer
import surel_ortu_dasar as dasar
import surel_ortu_momen as sumber
import wa_antrean
from akun_ortu_store import daftarkan_login, sambungkan
from surel_ortu_kit import AKUN_A, isolasi_surel, lingkungan  # noqa: F401

import schema_jadwal
import schema_pengembalian_kelas
import schema_tagihan_catatan
import kelas_kit
import lomba_paket_kit
import pesanan_kit
import transfer_kit

ADMIN = "admin_sintetis_a"
T0 = "2026-11-20T09:00:00"
EPOCH = 1795000000


def geser(waktu, **selisih):
    return dasar.geser(waktu, **selisih)


@pytest.fixture
def dunia(lingkungan, monkeypatch):
    """DB belajar (dua anak; anak 1 punya wali) + DB admin (pesanan, transfer, kelas, jadwal)."""
    monkeypatch.setenv("GURU_CATATAN_DB", str(lingkungan.tmp / "guru-catatan.db"))
    database.siapkan(database.BAWAAN)
    admin = kelas_kit.siapkan_db_kelas(lingkungan.tmp)
    for schema in (schema_jadwal, schema_tagihan_catatan, schema_pengembalian_kelas):
        schema.migrasikan(admin)
    monkeypatch.setattr(admin_store, "BAWAAN", admin)
    with database.buka() as kon:
        wali = database.tambah_siswa(kon, "Anak Sintetis", "P4", pemilik="guru")
        tanpa = database.tambah_siswa(kon, "Anak Tanpa Wali", "P4", pemilik="guru")
        daftarkan_login(kon, AKUN_A, "6281200000001", EPOCH)
        sambungkan(kon, AKUN_A, wali, ADMIN, "uji sintetis", EPOCH)
    return type("Dunia", (), {"admin": admin, "anak": wali, "tanpa": tanpa})


def momen(kini):
    with database.buka() as belajar, jadwal_store.buka(admin_store.BAWAAN) as admin:
        return sumber.momen(belajar, admin, kini)


def ringkas(kini):
    return sorted((m.jenis, m.produk) for m in momen(kini))


def satu(kini, jenis):
    cocok = [m for m in momen(kini) if m.jenis == jenis]
    assert len(cocok) == 1, cocok
    return cocok[0]


def kelas(dunia):
    return pesanan.buka(dunia.admin, tulis_data=True)


def akhir_akses(dunia):
    with kelas(dunia) as kon:
        return kon.execute("SELECT MAX(berakhir) FROM kelas_akses").fetchone()[0]


# ── Paket les ───────────────────────────────────────────────────────────


def test_kelas_tagihan_baru_sesudah_30_menit(dunia):
    with kelas(dunia) as kon:
        order = kelas_kit.tagih(kon, dunia.anak)
    assert ringkas(geser(T0, menit=29)) == []
    m = satu(geser(T0, menit=31), "tagihan")
    assert (m.kunci, m.produk, m.waktu, m.siswa_id) == (
        "tagihan:kelas:%s" % order.order_id, "kelas", geser(T0, menit=30), dunia.anak)


def test_kelas_tagihan_batal_tidak_dikabarkan(dunia):
    with kelas(dunia) as kon:
        kelas_kit.tagih(kon, dunia.anak)
        kelas_batal.batalkan_tagihan(kon, AKUN_A, dunia.anak, "mini", geser(T0, menit=5))
    assert ringkas(geser(T0, jam=2)) == []


def test_kelas_tagihan_kedaluwarsa_tidak_dikabarkan(dunia):
    with kelas(dunia) as kon:
        order = kelas_kit.tagih(kon, dunia.anak)
        habis = kon.execute("SELECT kedaluwarsa FROM kelas_order WHERE id=?", (order.order_id,)).fetchone()[0]
    assert ringkas(geser(habis, menit=1)) == []


def test_kelas_bukti_setuju_dan_tagihan_hilang(dunia):
    with kelas(dunia) as kon:
        kelas_kit.lunas(kon, dunia.anak)
    assert ringkas(geser(T0, jam=1)) == [("bukti_setuju", "kelas")]
    assert satu(geser(T0, jam=1), "bukti_setuju").waktu == kelas_kit.SESUDAH_UPLOAD


def test_kelas_bukti_menunggu_tanpa_momen_lalu_tolak(dunia):
    with kelas(dunia) as kon:
        order, bukti = kelas_kit.menunggu(kon, dunia.anak)
    assert ringkas(geser(T0, jam=1)) == []
    with kelas(dunia) as kon:
        kelas_putusan.tolak(kon, order.order_id, ADMIN, "tidak_terbaca", geser(T0, jam=1), bukti_dilihat=bukti)
    assert ("bukti_tolak", "kelas") in ringkas(geser(T0, jam=2))


def test_kelas_segera_habis_dan_habis(dunia):
    with kelas(dunia) as kon:
        kelas_kit.lunas(kon, dunia.anak)
    akhir = akhir_akses(dunia)
    assert ringkas(geser(akhir, hari=-4)) == []
    m = satu(geser(akhir, hari=-2), "segera_habis")
    assert m.waktu == geser(akhir, hari=-3)
    assert m.kunci == "segera_habis:kelas:%d:%s" % (dunia.anak, akhir[:10])
    assert m.data["tanggal"] >= akhir[:10]
    assert satu(geser(akhir, jam=1), "habis").waktu == akhir
    assert ringkas(geser(akhir, hari=6)) == []


def test_kelas_sudah_diperpanjang_tanpa_momen_masa(dunia):
    with kelas(dunia) as kon:
        kelas_kit.lunas(kon, dunia.anak)
    akhir = akhir_akses(dunia)
    with kelas(dunia) as kon:
        kelas_kit.tagih(kon, dunia.anak, sekarang=geser(akhir, hari=-2))
    assert ("segera_habis", "kelas") not in ringkas(geser(akhir, hari=-2, jam=1))


def test_kelas_perpanjangan_disetujui_membuat_momen_tanggal_baru(dunia):
    with kelas(dunia) as kon:
        kelas_kit.lunas(kon, dunia.anak)
    lama = akhir_akses(dunia)
    saat = geser(lama, hari=-2)
    with kelas(dunia) as kon:
        order = kelas_kit.tagih(kon, dunia.anak, sekarang=saat)
        kon_bukti = kelas_kit.unggah(kon, dunia.anak, n=2, sekarang=saat)["bukti_id"]
        kelas_putusan.setujui(kon, order.order_id, ADMIN, saat, bukti_dilihat=kon_bukti)
    baru = akhir_akses(dunia)
    assert baru > lama
    assert not [m for m in momen(geser(lama, jam=1)) if m.jenis in ("habis", "segera_habis")]
    assert satu(geser(baru, hari=-1), "segera_habis").kunci.endswith(baru[:10])


def test_kelas_refund_tanpa_momen_masa(dunia):
    with kelas(dunia) as kon:
        order = kelas_kit.lunas(kon, dunia.anak)
    akhir = akhir_akses(dunia)
    with kelas(dunia) as kon:
        pengembalian_kelas.catat_refund_kelas(kon, order.order_id, "rfd_" + "a" * 32, ADMIN, "permintaan_pembeli",
                                              geser(T0, hari=1))
    assert ringkas(geser(akhir, hari=-2)) == []
    assert ringkas(geser(akhir, jam=1)) == []


# ── Latihan Harian ──────────────────────────────────────────────────────


def _harian_tagih(kon, anak, waktu):
    return harian_langganan_store.buat_tagihan(kon, anak, "bulanan", waktu)["order_id"]


def _harian_unggah(kon, anak, waktu, n=1):
    return harian_langganan_store.catat_bukti(kon, anak, "image/png", 100, "%064x" % n, "%032x" % n, waktu)["bukti_id"]


def _harian_lunas(anak, waktu=T0, n=1):
    with database.buka() as kon:
        order = _harian_tagih(kon, anak, waktu)
        bukti = _harian_unggah(kon, anak, waktu, n)
        harian_langganan_putusan.setujui(kon, order, ADMIN, waktu, bukti_dilihat=bukti)
        return order, kon.execute("SELECT MAX(berakhir) FROM harian_akses WHERE siswa_id=?", (anak,)).fetchone()[0]


def test_harian_tagihan_lalu_tolak(dunia):
    with database.buka() as kon:
        order = _harian_tagih(kon, dunia.anak, T0)
    assert satu(geser(T0, jam=1), "tagihan").kunci == "tagihan:harian:%s" % order
    with database.buka() as kon:
        bukti = _harian_unggah(kon, dunia.anak, geser(T0, jam=1))
        harian_langganan_putusan.tolak(kon, order, ADMIN, "tidak_terbaca", geser(T0, jam=2), bukti_dilihat=bukti)
    assert ("bukti_tolak", "harian") in ringkas(geser(T0, jam=3))


def test_harian_setuju_segera_habis_habis(dunia):
    _order, akhir = _harian_lunas(dunia.anak)
    assert ringkas(geser(T0, jam=1)) == [("bukti_setuju", "harian")]
    assert satu(geser(akhir, hari=-1), "segera_habis").produk == "harian"
    assert satu(geser(akhir, jam=1), "habis").waktu == akhir


def test_harian_perpanjangan_menghapus_momen_tanggal_lama(dunia):
    _order, lama = _harian_lunas(dunia.anak)
    _order2, baru = _harian_lunas(dunia.anak, geser(lama, hari=-2), n=2)
    assert baru > lama
    assert not [m for m in momen(geser(lama, jam=1)) if m.jenis in ("habis", "segera_habis")]


def test_harian_refund_tanpa_momen_masa(dunia):
    order, akhir = _harian_lunas(dunia.anak)
    with database.buka() as kon:
        harian_refund.catat_refund_harian(kon, order, "rfd_" + "a" * 32, ADMIN, "permintaan_pembeli",
                                          geser(T0, hari=1))
    for kini in (geser(T0, hari=1, jam=1), geser(akhir, hari=-2), geser(akhir, jam=1)):
        assert not [m for m in momen(kini) if m.jenis in ("habis", "segera_habis")]


def test_harian_refund_menjelang_habis_bukan_momen_habis(dunia):
    """Refund dekat akhir memotong akhir efektif ke dalam jendela: tetap bukan "masa habis"."""
    order, akhir = _harian_lunas(dunia.anak)
    saat = geser(akhir, hari=-2)
    with database.buka() as kon:
        harian_refund.catat_refund_harian(kon, order, "rfd_" + "b" * 32, ADMIN, "permintaan_pembeli", saat)
    for kini in (geser(saat, jam=1), geser(akhir, jam=1)):
        assert not [m for m in momen(kini) if m.jenis in ("habis", "segera_habis")]


def test_harian_refund_perpanjangan_tetap_mengingatkan_akses_pertama(dunia):
    _order, pertama = _harian_lunas(dunia.anak)
    kedua, _akhir = _harian_lunas(dunia.anak, geser(pertama, hari=-3), n=2)
    with database.buka() as kon:
        harian_refund.catat_refund_harian(kon, kedua, "rfd_" + "c" * 32, ADMIN, "permintaan_pembeli",
                                          geser(pertama, hari=-3, jam=1))
    assert satu(geser(pertama, hari=-1), "segera_habis").kunci.endswith(pertama[:10])


# ── Lomba dan Peta ──────────────────────────────────────────────────────


def test_lomba_tagihan_dan_putusan(dunia):
    kini = lomba_paket_kit.KINI
    with database.buka() as kon:
        lomba_paket_kit.siapkan_event(kon)
        pid = lomba_paket_kit.paket(kon)
        order = lomba_paket_kit.tagih(kon, dunia.anak, pid)
    assert satu(geser(kini, jam=1), "tagihan").kunci == "tagihan:lomba:%s" % order
    with database.buka() as kon:
        bukti = lomba_paket_kit.unggah(kon, dunia.anak)
        lomba_paket_putusan.setujui(kon, order, ADMIN, kini, bukti_dilihat=bukti)
    assert ringkas(geser(kini, jam=1)) == [("bukti_setuju", "lomba")]


def test_peta_tagihan_tolak_lalu_setuju(dunia):
    saat = pesanan_kit.SEKARANG
    with kelas(dunia) as kon:
        order, _tag = transfer_kit.tagihan(kon, dunia.anak)
    assert satu(geser(saat, jam=1), "tagihan").kunci == "tagihan:peta:%s" % order["order_id"]
    with kelas(dunia) as kon:
        transfer_kit.unggah(kon, order, dunia.anak)
        pesanan_transfer.tolak(kon, order["order_id"], ADMIN, "tidak_terbaca", transfer_kit.SESUDAH_UPLOAD)
    assert ("bukti_tolak", "peta") in ringkas(geser(transfer_kit.SESUDAH_UPLOAD, menit=1))
    with kelas(dunia) as kon:
        transfer_kit.unggah(kon, order, 9, sekarang=geser(transfer_kit.SESUDAH_UPLOAD, jam=1))
        pesanan_transfer.setujui(kon, order["order_id"], ADMIN, geser(transfer_kit.SESUDAH_UPLOAD, jam=2))
    akhir = ringkas(geser(transfer_kit.SESUDAH_UPLOAD, jam=3))
    assert akhir == [("bukti_setuju", "peta"), ("bukti_tolak", "peta")]
    assert len({m.kunci for m in momen(geser(transfer_kit.SESUDAH_UPLOAD, jam=3))}) == 2


# ── Jadwal, catatan, dan ketahanan ──────────────────────────────────────


def _butir(kunci, momen_, siswa, waktu, **tambahan):
    return {"kunci": kunci, "momen": momen_, "siswa_id": siswa, "akun": None, "waktu": waktu, **tambahan}


def test_jadwal_hanya_pengganti_guru_baru_kelompok(dunia, monkeypatch):
    anak = dunia.anak
    monkeypatch.setattr(wa_antrean, "_momen_izin", lambda kon, kini: [
        _butir("ganti:1_1", wa_antrean.GANTI, anak, T0, ke=3), _butir("ulang:2_1", wa_antrean.ULANG, anak, T0, ke=4)])
    monkeypatch.setattr(wa_antrean, "_momen_guru_baru", lambda kon, kini: [
        _butir("guru_baru:1_5", wa_antrean.GURU_BARU, anak, T0)])
    monkeypatch.setattr(wa_antrean, "_momen_kelompok", lambda kon, kini: [
        _butir("kelompok:1_2026", wa_antrean.KELOMPOK, anak, T0)])
    hasil = {m.jenis: m for m in momen(geser(T0, jam=1))}
    assert sorted(hasil) == ["guru_baru", "kelompok", "pengganti"]
    assert hasil["pengganti"].data["ke"] == 3 and hasil["pengganti"].kunci == "ganti:1_1"


def test_catatan_les_hanya_yang_terkirim(dunia):
    for status, ke in (("draf", 3), ("terkirim", 4)):
        baris = guru_catatan_dasar.bentuk_baris(
            pertemuan_ref="kor_" + "c" * 32 + ":%d" % ke, mulai=T0, pertemuan_ke=ke, guru_akun="akun_" + "d" * 32,
            materi=["Materi sintetis"], catatan_anak_ortu={dunia.anak: "Catatan sintetis"}, catatan_kelompok=None,
            status=status, dibuat=T0)
        guru_catatan_dasar.catat(baris)
    m = satu(geser(T0, jam=1), "catatan")
    assert m.data["ke"] == 4 and "sintetis" not in repr(m)


def test_anak_tanpa_wali_dilewati(dunia):
    with database.buka() as kon:
        _harian_tagih(kon, dunia.tanpa, T0)
    assert ringkas(geser(T0, jam=1)) == []


def test_momen_lebih_lama_dari_jendela_tidak_dibaca(dunia):
    with kelas(dunia) as kon:
        kelas_kit.lunas(kon, dunia.anak)
    assert ringkas(geser(T0, hari=6)) == []


def test_tabel_belum_ada_berarti_tanpa_momen_dan_tanpa_galat(caplog):
    kosong = sqlite3.connect(":memory:")
    kosong.row_factory = sqlite3.Row
    with caplog.at_level(logging.WARNING):
        assert sumber.momen(kosong, kosong, T0) == ()
        assert sumber.momen(kosong, None, T0) == ()


def test_satu_sumber_rusak_tidak_mematikan_yang_lain(dunia, monkeypatch, caplog):
    def rusak(kon, kini):
        raise RuntimeError("rahasia 6281200000001")

    with database.buka() as kon:
        _harian_tagih(kon, dunia.anak, T0)
    monkeypatch.setattr(wa_antrean, "_momen_guru_baru", rusak)
    with caplog.at_level(logging.WARNING):
        assert ringkas(geser(T0, jam=1)) == [("tagihan", "harian")]
    assert "RuntimeError" in caplog.text and "rahasia" not in caplog.text


def test_momen_hanya_membaca(dunia):
    with kelas(dunia) as kon:
        kelas_kit.tagih(kon, dunia.anak)
    with database.buka() as belajar, jadwal_store.buka(admin_store.BAWAAN) as admin:
        sebelum = (belajar.total_changes, admin.total_changes)
        sumber.momen(belajar, admin, geser(T0, jam=1))
        assert (belajar.total_changes, admin.total_changes) == sebelum


def test_momen_berakun_memetakan_akun_orang_tua(dunia):
    with kelas(dunia) as kon:
        kelas_kit.tagih(kon, dunia.anak)
    with database.buka() as kon:
        _harian_tagih(kon, dunia.anak, T0)
    hasil = sumber.momen_berakun(geser(T0, jam=1))
    assert sorted((akun, m.produk) for akun, m in hasil) == [(AKUN_A, "harian"), (AKUN_A, "kelas")]


def test_momen_berakun_tanpa_db_admin_tetap_membawa_produk_belajar(dunia, monkeypatch):
    with database.buka() as kon:
        _harian_tagih(kon, dunia.anak, T0)
    monkeypatch.setattr(admin_store, "BAWAAN", dunia.admin.parent / "belum-ada.db")
    assert [m.produk for _akun, m in sumber.momen_berakun(geser(T0, jam=1))] == ["harian"]


def test_momen_berakun_tanpa_db_belajar_kosong(lingkungan):
    assert sumber.momen_berakun(T0) == ()
    assert not database.BAWAAN.exists()

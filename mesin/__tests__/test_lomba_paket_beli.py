"""Domain Paket Lomba: penawaran, tagihan, bukti, setujui (Mode Lomba menyala), dan uang kembali. Data sintetis."""
from __future__ import annotations

import sqlite3

import pytest

import contest_assignment_store as AS
import database
import lomba_paket_akses as akses
import lomba_paket_beli as beli
import lomba_paket_dasar as dasar
import lomba_paket_kit as K
import lomba_paket_putusan as putusan
import nominal_kembar
import pesanan_dasar as d
import schema_lomba_paket as sk


@pytest.fixture()
def path(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


@pytest.fixture()
def kon(path):
    with database.buka(path) as koneksi:
        K.siapkan_event(koneksi)
        yield koneksi


# --- penawaran -----------------------------------------------------------------------------------

def test_belum_les_membeli_penuh_dengan_harga_penuh(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    (tawar,) = beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI)
    assert (tawar.jenis, tawar.harga(tawar.paket[0])) == ("penuh", 900_000)
    order = kon.execute("SELECT * FROM lombapaket_order WHERE id=?", (K.tagih(kon, siswa, pid),)).fetchone()
    assert (order["rupiah"], order["jenis"], order["les_order"], order["pertemuan"]) == (900_000, "penuh", None, 8)


def test_les_private_hanya_ditawari_upgrade_dengan_harga_upgrade(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order = kon.execute("SELECT * FROM lombapaket_order WHERE id=?", (K.tagih(kon, siswa, pid, K.UPGRADE),)).fetchone()
    assert (order["rupiah"], order["jenis"], order["les_order"]) == (250_000, "upgrade", K.UPGRADE.les_order)


def test_les_mini_tidak_bisa_membeli_walau_memakai_sidik_lama(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    sidik_penuh = beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI)[0].sidik
    (tawar,) = beli.penawaran(kon, siswa, 4, K.MINI, K.KINI)
    assert tawar.paket == ()
    for sidik in (sidik_penuh, tawar.sidik):
        with pytest.raises(dasar.BeliKonflik):
            beli.buat_tagihan(kon, siswa, 4, K.MINI, pid, sidik, K.KINI)
    assert K.isi_tabel(kon)["lombapaket_order"] == []


@pytest.mark.parametrize("ubah", [{"tanggal": "2026-11-30"}, {"status": "arsip"}])
def test_event_lewat_atau_tidak_aktif_tidak_dijual(kon, ubah):
    siswa = K.anak(kon)
    K.paket(kon)
    K.siapkan_event(kon, **ubah)
    assert beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI) == ()


def test_hari_h_dihitung_wib(kon):
    siswa = K.anak(kon)
    K.paket(kon)
    assert beli.penawaran(kon, siswa, 4, K.PENUH, K.HARI_H + "T16:59:59")      # 23.59 WIB hari H
    assert not beli.penawaran(kon, siswa, 4, K.PENUH, K.HARI_H + "T17:00:00")  # 00.00 WIB besoknya


def test_kelas_di_luar_sasaran_dan_paket_arsip_tidak_dijual(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    assert beli.penawaran(kon, siswa, 9, K.PENUH, K.KINI) == ()
    kon.execute("UPDATE lombapaket_katalog SET status='arsip' WHERE id=?", (pid,))
    assert beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI) == ()


# --- tagihan -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("ubah", ["harga=800000,revisi=2", "status='arsip'"])
def test_katalog_berubah_sejak_halaman_dibuka_menolak_tanpa_tulis(kon, ubah):
    siswa, pid = K.anak(kon), K.paket(kon)
    sidik = beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI)[0].sidik
    kon.execute("UPDATE lombapaket_katalog SET %s WHERE id=?" % ubah, (pid,))
    kon.commit()
    with pytest.raises(dasar.BeliKonflik):
        beli.buat_tagihan(kon, siswa, 4, K.PENUH, pid, sidik, K.KINI)
    assert K.isi_tabel(kon)["lombapaket_order"] == []


def test_status_les_berubah_sejak_halaman_dibuka_menolak(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    sidik = beli.penawaran(kon, siswa, 4, K.UPGRADE, K.KINI)[0].sidik
    with pytest.raises(dasar.BeliKonflik):
        beli.buat_tagihan(kon, siswa, 4, K.PENUH, pid, sidik, K.KINI)


def test_satu_tagihan_terbuka_per_anak_lintas_event(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba B")
    lain = K.paket(kon, K.EVENT_B)
    sidik = beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI)
    K.tagih(kon, siswa, pid)
    assert beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI) == ()
    for tawar in sidik:
        with pytest.raises(dasar.BeliKonflik):
            beli.buat_tagihan(kon, siswa, 4, K.PENUH, lain, tawar.sidik, K.KINI)
    # Sesudah 72 jam tanpa bukti, anak boleh membuat tagihan lagi.
    assert K.tagih(kon, siswa, lain, kini="2026-12-04T03:00:00")


def test_trigger_menolak_tagihan_kedua_dan_harga_di_luar_katalog(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order = dict(kon.execute("SELECT * FROM lombapaket_order WHERE id=?", (K.tagih(kon, siswa, pid),)).fetchone())
    sisip = "INSERT INTO lombapaket_order(%s) VALUES(%s)" % (",".join(order), ",".join("?" * len(order)))
    with pytest.raises(sqlite3.IntegrityError, match="terbuka"):
        kon.execute(sisip, tuple({**order, "id": "lor_" + "a" * 32}.values()))
    with pytest.raises(sqlite3.IntegrityError, match="katalog"):
        kon.execute(sisip, tuple({**order, "id": "lor_" + "b" * 32, "siswa_id": K.anak(kon, "Lain"),
                                  "rupiah": 100_000}.values()))


def test_nominal_unik_bersama_semua_paket(kon):
    """Dua paket berharga sama di event berbeda tidak boleh mendapat nominal transfer yang sama."""
    pid = K.paket(kon)
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba B")
    lain = K.paket(kon, K.EVENT_B)
    K.tagih(kon, K.anak(kon, "Satu"), pid)
    K.tagih(kon, K.anak(kon, "Dua"), lain)
    nominal = [b[0] for b in kon.execute("SELECT nominal_transfer FROM lombapaket_tagihan")]
    assert len(set(nominal)) == 2


def test_kode_unik_habis_tidak_menulis(kon, monkeypatch):
    siswa, pid = K.anak(kon), K.paket(kon)
    monkeypatch.setattr(beli, "nominal_dipegang", lambda *_a: {900_000 + k for k in range(dasar.KODE_MIN, dasar.KODE_MAKS + 1)})
    with pytest.raises(dasar.KodeUnikHabis):
        K.tagih(kon, siswa, pid)
    assert K.isi_tabel(kon)["lombapaket_order"] == []


def test_nominal_lomba_memicu_spanduk_kembar_produk_lain(kon, path, tmp_path):
    K.tagih(kon, K.anak(kon), K.paket(kon))
    nominal = kon.execute("SELECT nominal_transfer FROM lombapaket_tagihan").fetchone()[0]
    opsi = {"path_latihan": path, "path_admin": tmp_path / "tidak-ada.db"}
    assert nominal_kembar.lain("peta", nominal, K.KINI, **opsi)
    assert not nominal_kembar.lain("lomba", nominal, K.KINI, **opsi)


# --- bukti ---------------------------------------------------------------------------------------------

def test_bukti_tanpa_tagihan_duplikat_dan_batas(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    with pytest.raises(dasar.BeliKonflik):
        K.unggah(kon, siswa)
    K.tagih(kon, siswa, pid)
    assert beli.catat_bukti(kon, siswa, "image/png", 10, "a" * 64, "a" * 32, K.KINI) is True
    assert beli.catat_bukti(kon, siswa, "image/png", 10, "a" * 64, "b" * 32, K.KINI) is False
    for n in range(1, dasar.MAKS_BUKTI):
        K.unggah(kon, siswa, n)
    with pytest.raises(dasar.BatasBukti):
        K.unggah(kon, siswa, 99)


def test_bukti_sesudah_jendela_bayar_ditolak(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    K.tagih(kon, siswa, pid)
    with pytest.raises(dasar.BeliKonflik):
        K.unggah(kon, siswa, kini="2026-12-04T03:00:00")


# --- putusan dan Mode Lomba -----------------------------------------------------------------------

def test_mode_lomba_menyala_hanya_sesudah_disetujui(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id = K.tagih(kon, siswa, pid)
    bukti = K.unggah(kon, siswa)
    assert not K.aktif(kon, siswa) and akses.hak(kon, siswa, K.KINI) == ()
    assert [a["order_id"] for a in putusan.antrean(kon, K.KINI)] == [order_id]
    putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=bukti)
    assert K.aktif(kon, siswa) and akses.berhak(kon, siswa, K.EVENT, K.KINI)
    assert putusan.antrean(kon, K.KINI) == () and beli.terbaru(kon, siswa, K.KINI).status == dasar.STATUS_LUNAS
    assert beli.penawaran(kon, siswa, 4, K.PENUH, K.KINI) == ()  # satu anak satu lomba


def test_setujui_gagal_menyalakan_berarti_tidak_lunas(kon, monkeypatch):
    """Lunas dan Mode Lomba satu transaksi: galat saat menyalakan membatalkan keputusannya."""
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id, bukti = K.tagih(kon, siswa, pid), K.unggah(kon, siswa)
    monkeypatch.setattr(akses, "selaraskan", lambda *_a: (_ for _ in ()).throw(sqlite3.OperationalError("uji")))
    with pytest.raises(sqlite3.OperationalError):
        putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=bukti)
    assert K.isi_tabel(kon)["lombapaket_verifikasi"] == [] and not K.aktif(kon, siswa)


def test_putusan_atas_bukti_lama_atau_dua_kali_ditolak(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id, lama = K.tagih(kon, siswa, pid), K.unggah(kon, siswa, 1)
    baru = K.unggah(kon, siswa, 2)
    for aksi in (lambda b: putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=b),
                 lambda b: putusan.tolak(kon, order_id, K.ADMIN, "Nominal beda.", K.KINI, bukti_dilihat=b)):
        with pytest.raises(dasar.BeliKonflik):
            aksi(lama)
    assert not K.aktif(kon, siswa)
    putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=baru)
    with pytest.raises(dasar.BeliKonflik):
        putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=baru)


def test_ditolak_bisa_unggah_ulang_lalu_disetujui(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id, bukti = K.tagih(kon, siswa, pid), K.unggah(kon, siswa, 1)
    putusan.tolak(kon, order_id, K.ADMIN, "Nominal beda.", K.KINI, bukti_dilihat=bukti)
    tagihan = beli.terbuka(kon, siswa, K.KINI)
    assert (tagihan.status, tagihan.alasan_tolak, tagihan.boleh_unggah) == (dasar.STATUS_DITOLAK, "Nominal beda.", True)
    putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=K.unggah(kon, siswa, 2))
    assert K.aktif(kon, siswa)


@pytest.mark.parametrize("ubah", [{"tanggal": "2026-11-30"}, {"status": "arsip"}])
def test_event_lewat_atau_arsip_lunas_tanpa_menyala(kon, ubah):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id, bukti = K.tagih(kon, siswa, pid), K.unggah(kon, siswa)
    K.siapkan_event(kon, **ubah)
    assert putusan.detail(kon, order_id, K.KINI)["akan_aktif"] is False
    putusan.setujui(kon, order_id, K.ADMIN, K.KINI, bukti_dilihat=bukti)
    assert beli.terbaru(kon, siswa, K.KINI).status == dasar.STATUS_LUNAS and not K.aktif(kon, siswa)


def test_pengaturan_guru_lama_dipertahankan_dan_lomba_lain_mati(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    K.siapkan_event(kon, K.EVENT_B, nama="Lomba B")
    for event, hidup in ((K.EVENT, False), (K.EVENT_B, True)):
        AS.atur(kon, siswa, aktif=hidup, paket_id=event, sekarang=1_700_000_000, oleh="guru", target_harian=4,
                tampil_hitung_mundur=None, durasi_latihan_detik=None, durasi_simulasi_detik=None, tanggal_lomba=None,
                nama_lomba=None)
    kon.commit()
    K.lunas(kon, siswa, pid)
    assert K.aktif(kon, siswa) and AS.ambil_event(kon, siswa, K.EVENT).target_harian == 4
    assert not K.aktif(kon, siswa, K.EVENT_B)


# --- uang kembali -------------------------------------------------------------------------------------

def test_refund_menghentikan_mode_lomba_riwayat_tetap(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id = K.lunas(kon, siswa, pid)
    argumen = (kon, order_id, "refund_sintetis_1", K.ADMIN, sorted(set(_catatan()) - {"lainnya"})[0], K.BESOK)
    assert putusan.catat_refund(*argumen)["baru"] is True
    assert not K.aktif(kon, siswa) and beli.terbaru(kon, siswa, K.BESOK) is None
    assert AS.ambil_event(kon, siswa, K.EVENT) is not None
    assert putusan.catat_refund(*argumen)["baru"] is False
    with pytest.raises(d.PesananKonflik):
        putusan.catat_refund(*argumen, nominal=1000)
    assert K.lunas(kon, siswa, pid, kini=K.BESOK, n=5) and K.aktif(kon, siswa)  # boleh membeli lagi


def test_refund_order_belum_lunas_ditolak(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    order_id = K.tagih(kon, siswa, pid)
    with pytest.raises(d.PesananKonflik):
        putusan.catat_refund(kon, order_id, "refund_sintetis_1", K.ADMIN, sorted(set(_catatan()) - {"lainnya"})[0], K.KINI)
    assert K.isi_tabel(kon)["lombapaket_refund"] == []


def _catatan():
    from schema_pesanan import CATATAN_REFUND
    return CATATAN_REFUND


# --- skema ----------------------------------------------------------------------------------------------

def test_skema_idempoten_dan_ledger_tidak_bisa_diubah(kon, path):
    siswa, pid = K.anak(kon), K.paket(kon)
    K.lunas(kon, siswa, pid)
    kon.commit()
    sebelum = K.isi_tabel(kon)
    database.siapkan(path)
    assert K.isi_tabel(kon) == sebelum and kon.execute("PRAGMA foreign_key_check").fetchall() == []
    for tabel in ("lombapaket_order", "lombapaket_tagihan", "lombapaket_bukti", "lombapaket_verifikasi"):
        for sql in ("DELETE FROM %s", "UPDATE %s SET rowid=rowid"):
            with pytest.raises(sqlite3.IntegrityError, match="immutable"):
                kon.execute(sql % tabel)
        baris = dict(kon.execute("SELECT * FROM %s" % tabel).fetchone())
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT OR REPLACE INTO %s(%s) VALUES(%s)"
                        % (tabel, ",".join(baris), ",".join("?" * len(baris))), tuple(baris.values()))
    assert K.isi_tabel(kon) == sebelum


def test_anak_berorder_tidak_bisa_dihapus(kon):
    siswa, pid = K.anak(kon), K.paket(kon)
    K.tagih(kon, siswa, pid)
    import admin_students
    assert admin_students._referensi_siswa_ada(kon, siswa)
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("DELETE FROM siswa WHERE id=?", (siswa,))


# --- retensi bukti ------------------------------------------------------------------------------------

def test_retensi_hanya_bukti_yang_sudah_diputuskan_30_hari(kon, tmp_path):
    import lomba_paket_retensi as retensi
    folder = tmp_path / "bukti" / "lomba"
    folder.mkdir(parents=True)
    pid = K.paket(kon)
    diputus, menunggu = K.anak(kon, "Satu"), K.anak(kon, "Dua")
    K.lunas(kon, diputus, pid)
    K.tagih(kon, menunggu, pid)
    K.unggah(kon, menunggu, 2)
    nama = [b[0] for b in kon.execute("SELECT berkas FROM lombapaket_bukti ORDER BY id")]
    for berkas in nama:
        (folder / berkas).write_bytes(b"x")
    assert retensi.sapu(kon, tmp_path / "bukti", "2026-12-30T03:00:00").ditandai == 0
    hasil = retensi.sapu(kon, tmp_path / "bukti", "2026-12-31T03:00:00")
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.gagal) == (1, 1, 0)
    assert [p.name for p in folder.iterdir()] == [nama[1]]
    assert retensi.sapu(kon, tmp_path / "bukti", "2026-12-31T03:00:00").ditandai == 0
    assert retensi.sapu(kon, tmp_path / "salah", "2027-06-01T03:00:00").gagal == 0  # tersisa hanya bukti menunggu
    with pytest.raises(dasar.BeliKonflik):
        retensi.tandai_dihapus(kon, 2, "2027-06-01T03:00:00")


def test_tabel_ledger_terdaftar_lengkap(kon):
    ada = {b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'lombapaket_%'")}
    assert ada == set(sk.TABEL) | {"lombapaket_katalog"}

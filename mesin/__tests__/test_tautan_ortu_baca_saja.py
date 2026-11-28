"""Jalur tautan (`baca_saja=True`) tidak menulis ke DB utama maupun ledger; jalur murid (default) tetap seperti semula.

Data sintetis, DB sementara. Ledger diarahkan ke berkas yang belum ada, sehingga pembacaan pesanan dianggap belum
dipasang dan tidak menyentuh berkas admin asli.
"""

import admin_store
import cek_gratis
import database
import orang_tua_data
import pesanan_dasar
import peta_otomatis

ID_AKUN = "akun_" + "1" * 32
SEKARANG = "2026-11-28T10:00:00"
AWALAN_TULIS = ("INSERT", "UPDATE", "DELETE", "REPLACE", "CREATE", "ALTER", "DROP", "BEGIN IMMEDIATE")


def _tulis(pernyataan: str) -> bool:
    return pernyataan.lstrip().upper().startswith(AWALAN_TULIS)


def _siapkan(tmp_path, monkeypatch):
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    monkeypatch.setattr(database, "BAWAAN", utama)
    monkeypatch.setattr(admin_store, "BAWAAN", tmp_path / "ledger-belum-dipasang.db")
    with database.buka(utama) as kon:
        siswa = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
    return utama, siswa


def _jalankan_dengan_jejak(utama, siswa, baca_saja: bool):
    jejak = []
    with database.buka(utama) as kon:
        kon.set_trace_callback(jejak.append)
        try:
            orang_tua_data.kumpulkan(kon, ID_AKUN, siswa, SEKARANG, baca_saja=baca_saja)
        finally:
            kon.set_trace_callback(None)
    assert jejak, "jejak SQL harus tertangkap agar bukti 'tanpa tulis' bermakna"
    return jejak


def test_tautan_anak_belum_selesai_tidak_menilai_dan_tidak_menulis(tmp_path, monkeypatch):
    # Arrange
    utama, siswa = _siapkan(tmp_path, monkeypatch)
    monkeypatch.setattr(cek_gratis, "hasil_siswa", lambda kon, id_akun, siswa_id: {"status": "belum_selesai"})
    dinilai = []
    monkeypatch.setattr(cek_gratis, "selesaikan_jika_siap", lambda *args, **kw: dinilai.append(args))
    sebelum = utama.read_bytes()

    # Act
    jejak = _jalankan_dengan_jejak(utama, siswa, baca_saja=True)

    # Assert
    assert dinilai == []
    assert [p for p in jejak if _tulis(p)] == []
    assert utama.read_bytes() == sebelum


def test_tautan_anak_lunas_tidak_menerbitkan_peta_dan_tidak_menulis(tmp_path, monkeypatch):
    # Arrange
    utama, siswa = _siapkan(tmp_path, monkeypatch)
    monkeypatch.setattr(orang_tua_data, "status_pesanan",
                        lambda id_akun, siswa_id, sekarang=None: pesanan_dasar.STATUS_SUDAH_DIBAYAR)
    diterbitkan = []
    monkeypatch.setattr(peta_otomatis, "pastikan_untuk_siswa", lambda *args, **kw: diterbitkan.append(args))
    sebelum = utama.read_bytes()

    # Act
    jejak = _jalankan_dengan_jejak(utama, siswa, baca_saja=True)

    # Assert
    assert diterbitkan == []
    assert [p for p in jejak if _tulis(p)] == []
    assert utama.read_bytes() == sebelum


def test_jalur_murid_default_tetap_menilai_dan_menerbitkan(tmp_path, monkeypatch):
    # Arrange: bukti bahwa default `baca_saja=False` tidak berubah (pemicu tetap jalan)
    utama, siswa = _siapkan(tmp_path, monkeypatch)
    monkeypatch.setattr(cek_gratis, "hasil_siswa", lambda kon, id_akun, siswa_id: {"status": "belum_selesai"})
    dinilai = []
    monkeypatch.setattr(cek_gratis, "selesaikan_jika_siap", lambda *args, **kw: dinilai.append(args))
    monkeypatch.setattr(orang_tua_data, "status_pesanan",
                        lambda id_akun, siswa_id, sekarang=None: pesanan_dasar.STATUS_SUDAH_DIBAYAR)
    diterbitkan = []
    monkeypatch.setattr(peta_otomatis, "pastikan_untuk_siswa", lambda *args, **kw: diterbitkan.append(args))
    with database.buka(utama) as kon:
        orang_tua_data.kumpulkan(kon, ID_AKUN, siswa, SEKARANG)

    # Assert
    assert len(dinilai) == 1
    assert len(diterbitkan) == 1

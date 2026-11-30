"""OSN_DASAR_LENGKAP diubah SAAT proses berjalan: writer, keterangan level, dan palang pembuat tetap konsisten.

Sebelum 30 Nov 2026 `topic_basic_numbers` membekukan komposisi writer dan keterangan level saat impor, sedangkan palang
pembuat membaca sakelar tiap panggilan; sakelar admin yang diubah saat berjalan membuat `buat_lembar` gagal
("Materi ini belum dibuka") untuk semua percobaan. Tes ini mengunci perbaikannya (data sintetis, DB sakelar temp).
"""
from __future__ import annotations

import dataclasses

import pytest

import basic_numbers_versions as versi
import feature_switch
import generator
import topics

TOPIK = "bilangan-dasar"
NAMA = "OSN_DASAR_LENGKAP"
LAMA = "tambah_dasar"
BARU = ("kurang_dasar", "bilangan_hilang", "nilai_tempat", "bandingkan_bilangan")
LEVEL = ("P1", "P2")
SEED = tuple(range(30))


@pytest.fixture(autouse=True)
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.delenv(NAMA, raising=False)
    monkeypatch.setenv("OSN_MATERI_DASAR", "1")  # topik dasar terbuka; yang diuji hanya jenis baru
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "sakelar.db"))
    feature_switch.bersihkan_cache()
    yield
    feature_switch.bersihkan_cache()


def _ubah(aktif: bool) -> None:
    seed = {n: False for n in feature_switch.NAMA_SAKELAR}
    saat_ini = next(s.revisi for s in feature_switch.daftar(seed=seed) if s.nama == NAMA)
    feature_switch.ubah(NAMA, aktif, actor_id="admin_sintetis", revisi_diharapkan=saat_ini or 1, seed=seed)


def _jenis_lembar(level: str) -> set:
    jenis = set()
    for seed in SEED:
        jenis |= {s.template_id for s in generator.buat_lembar(seed, level=level, topik=TOPIK).soal}
    return jenis


def _semua_konsisten_mati():
    paket = topics.ambil(TOPIK)
    assert paket.keterangan_efektif() == versi.KETERANGAN_MATI
    for level in LEVEL:
        assert paket.komposisi_untuk(level) == (LAMA,) * 10
        assert _jenis_lembar(level) == {LAMA}


def _semua_konsisten_hidup():
    paket = topics.ambil(TOPIK)
    assert paket.keterangan_efektif() == versi.KETERANGAN_HIDUP
    for level in LEVEL:
        assert paket.komposisi_untuk(level) == paket.komposisi[level]
        assert _jenis_lembar(level) == {LAMA, *BARU}


def test_penyedia_bukan_nilai_beku_saat_impor():
    """Penjaga struktur: field Topik dasar harus penyedia (callable), bukan dict yang dihitung saat impor."""
    paket = topics.ambil(TOPIK)
    assert callable(paket.komposisi_writer) and callable(paket.keterangan_level)


@pytest.mark.parametrize("urutan", [(False, True, False), (True, False, True)])
def test_sakelar_admin_diubah_saat_berjalan_membuat_lembar_tetap_berhasil_dan_konsisten(urutan):
    """Reproduksi masalah lama: mati -> hidup -> mati (dan sebaliknya) dalam SATU proses, tanpa satu pun kegagalan."""
    for aktif in urutan:
        _ubah(aktif)
        (_semua_konsisten_hidup if aktif else _semua_konsisten_mati)()


def test_baris_db_menang_atas_env_dan_semuanya_ikut_konsisten(monkeypatch):
    monkeypatch.setenv(NAMA, "1")
    _ubah(False)                      # DB mati walau env hidup
    _semua_konsisten_mati()
    _ubah(True)
    monkeypatch.setenv(NAMA, "0")     # DB hidup walau env mati
    _semua_konsisten_hidup()


def test_tanpa_db_mengikuti_env_saat_berjalan(monkeypatch):
    _semua_konsisten_mati()
    monkeypatch.setenv(NAMA, "1")
    _semua_konsisten_hidup()
    monkeypatch.setenv(NAMA, "0")
    _semua_konsisten_mati()


def test_db_rusak_mematikan_semuanya_dan_pembuatan_soal_tetap_jalan(tmp_path, monkeypatch):
    """Dulu: proses yang start hidup lalu DB rusak -> writer hidup tetapi palang mati -> semua gagal. Kini mati bersama."""
    monkeypatch.setenv(NAMA, "1")
    _semua_konsisten_hidup()
    (tmp_path / "sakelar.db").write_bytes(b"bukan sqlite")
    feature_switch.bersihkan_cache()
    _semua_konsisten_mati()


def test_nilai_env_salah_tetap_ditolak_keras_saat_dipakai(monkeypatch):
    monkeypatch.setenv(NAMA, "true")
    with pytest.raises(ValueError, match=NAMA):
        topics.ambil(TOPIK).komposisi_untuk("P1")


# --- Topik: penyedia versus nilai tetap -------------------------------------------------------------------

def _topik(**ubah):
    return dataclasses.replace(topics.ambil("pola-bilangan"), **ubah)


def test_topik_nilai_tetap_tidak_berubah_perilakunya():
    tetap = {"P3": ("a", "b")}
    paket = _topik(komposisi_writer=tetap, keterangan_level={"P3": "x"})
    assert paket.writer_efektif() == tetap and paket.keterangan_efektif() == {"P3": "x"}
    assert paket.komposisi_untuk("P3") == ("a", "b")
    kosong = _topik(komposisi_writer=None, keterangan_level=None)
    assert kosong.writer_efektif() is None and kosong.keterangan_efektif() is None
    assert kosong.komposisi_untuk("P3") == kosong.komposisi["P3"]


def test_topik_penyedia_dibaca_ulang_tiap_dipakai_dan_boleh_none():
    keadaan = {"writer": {"P3": ("a",)}, "ket": {"P3": "satu"}}
    paket = _topik(komposisi_writer=lambda: keadaan["writer"], keterangan_level=lambda: keadaan["ket"])
    assert paket.komposisi_untuk("P3") == ("a",) and paket.keterangan_efektif() == {"P3": "satu"}
    keadaan["writer"], keadaan["ket"] = {"P3": ("b", "c")}, {"P3": "dua"}
    assert paket.komposisi_untuk("P3") == ("b", "c") and paket.keterangan_efektif() == {"P3": "dua"}
    keadaan["writer"] = None
    assert paket.komposisi_untuk("P3") == paket.komposisi["P3"]

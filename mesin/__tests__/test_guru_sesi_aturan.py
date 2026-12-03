"""Aturan murni isian form sesi Panel Guru v2 (tanpa DB dan HTTP): jenis, jumlah, waktu, level, dan cara."""
from __future__ import annotations

import pytest

import guru_sesi_aturan as aturan

TOPIK = "pola-bilangan"  # komposisi hanya P3..P6; P2 diteruskan apa adanya, layanan sesi memakai profil terdekat


def _isian(**ubah) -> dict:
    isian = {"jenis": "campuran", "topik": TOPIK, "jumlah_soal": "10", "durasi_menit": "",
             "level": "sesuai", "cara": "akun"}
    return {**isian, **ubah}


def _tolak(isian: dict, tingkat: str = "P3") -> None:
    with pytest.raises(aturan.IsianTidakSah):
        aturan.rencana_dari_isian(isian, tingkat)


def test_konstanta_pilihan_sesuai_keputusan_pemilik():
    assert aturan.JUMLAH_PILIHAN == (5, 8, 10, 15, 20, 30)
    assert aturan.JUMLAH_BAWAAN == 10
    assert aturan.DURASI_PILIHAN == 20
    assert aturan.CARA_PILIHAN == ("akun", "tautan", "cetak")
    assert aturan.CARA_BAWAAN == "akun"


@pytest.mark.parametrize("jenis", ("campuran", "cepat", "diagnostik"))
def test_tiga_jenis_sesi_diterima(jenis):
    assert aturan.rencana_dari_isian(_isian(jenis=jenis), "P3").jenis == jenis


def test_jenis_di_luar_tiga_pilihan_ditolak():
    _tolak(_isian(jenis="lain"))


@pytest.mark.parametrize("jumlah", ("5", "8", "10", "15", "20", "30"))
def test_jumlah_pilihan_form_diterima_untuk_latihan(jumlah):
    assert aturan.rencana_dari_isian(_isian(jenis="cepat", jumlah_soal=jumlah), "P3").jumlah == int(jumlah)


@pytest.mark.parametrize("jumlah", ("", "7", "12", "25", "010"))
def test_jumlah_di_luar_pilihan_ditolak_untuk_latihan(jumlah):
    _tolak(_isian(jenis="cepat", jumlah_soal=jumlah))


@pytest.mark.parametrize("durasi,harap", (("", None), ("20", 20)))
def test_waktu_latihan_cepat_tanpa_batas_atau_20_menit(durasi, harap):
    assert aturan.rencana_dari_isian(_isian(jenis="cepat", durasi_menit=durasi), "P3").durasi_menit == harap


@pytest.mark.parametrize("durasi", ("", "20"))
def test_diagnostik_selalu_tanpa_timer_walau_waktu_dipilih(durasi):
    assert aturan.rencana_dari_isian(_isian(jenis="campuran", durasi_menit=durasi), "P3").durasi_menit is None


@pytest.mark.parametrize("jenis", ("campuran", "cepat"))
@pytest.mark.parametrize("durasi", ("4", "15", "30", "180"))
def test_waktu_selain_20_menit_ditolak(jenis, durasi):
    _tolak(_isian(jenis=jenis, durasi_menit=durasi))


def test_baku_mengabaikan_waktu_20_menit_tetapi_menolak_nilai_asing():
    assert aturan.rencana_dari_isian(_isian(jenis="diagnostik", durasi_menit="20"), "P3").durasi_menit is None
    _tolak(_isian(jenis="diagnostik", durasi_menit="15"))


def test_baku_mengabaikan_materi_dan_jumlah_dari_form():
    rencana = aturan.rencana_dari_isian(_isian(jenis="diagnostik", topik="tidak-ada", jumlah_soal="25"), "P3")
    assert (rencana.jenis, rencana.topik, rencana.jumlah) == ("diagnostik", "", None)


def test_topik_tidak_dikenal_ditolak_untuk_latihan():
    _tolak(_isian(jenis="campuran", topik="tidak-ada"))


def test_opsi_level_relatif_terhadap_tingkat_anak():
    assert aturan.opsi_level("P3") == (("sesuai", "P3"), ("turun", "P2"), ("naik", "P4"))


def test_opsi_level_di_tepi_tidak_melewati_p1_dan_p6():
    assert aturan.opsi_level("P1") == (("sesuai", "P1"), ("naik", "P2"))
    assert aturan.opsi_level("P6") == (("sesuai", "P6"), ("turun", "P5"))


def test_level_naik_dihitung_dari_tingkat_anak():
    assert aturan.rencana_dari_isian(_isian(level="naik"), "P3").level == "P4"


def test_level_baku_turun_dihitung_dari_tingkat_anak():
    assert aturan.rencana_dari_isian(_isian(jenis="diagnostik", level="turun"), "P3").level == "P2"


def test_level_tak_didukung_materi_diteruskan_sebagai_acuan():
    assert aturan.rencana_dari_isian(_isian(level="turun"), "P3").level == "P2"


@pytest.mark.parametrize("nilai", ("P3", "P6", "P99", "kelas-3"))
def test_level_bukan_pilihan_relatif_ditolak(nilai):
    _tolak(_isian(level=nilai))


def test_level_di_luar_kelas_1_sampai_6_ditolak():
    _tolak(_isian(jenis="diagnostik", level="naik"), "P6")
    _tolak(_isian(jenis="diagnostik", level="turun"), "P1")


@pytest.mark.parametrize("cara", ("akun", "tautan", "cetak"))
def test_cara_pilihan_form_diterima(cara):
    assert aturan.rencana_dari_isian(_isian(cara=cara), "P3").cara == cara


@pytest.mark.parametrize("cara", ("", "pdf", "lembar"))
def test_cara_di_luar_pilihan_ditolak(cara):
    _tolak(_isian(cara=cara))


def test_pesan_galat_tidak_memantulkan_nilai_klien():
    with pytest.raises(aturan.IsianTidakSah) as galat:
        aturan.rencana_dari_isian(_isian(jumlah_soal="25"), "P3")
    assert "25" not in str(galat.value)

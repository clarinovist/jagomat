"""Pencarian jenis soal di admin Lomba > Video (`admin_lomba_video_cari`): murni, atas bank dan daftar video nyata."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_lomba_video_cari as video_cari  # noqa: E402
import admin_lomba_video_pages as pages  # noqa: E402
import lomba_video_daftar as daftar  # noqa: E402

SEPEDA = {"sasmo_p3_ayam_kelinci", "sasmo_p4_ayam_kelinci"}


@pytest.fixture(autouse=True)
def _sasmo(monkeypatch):
    monkeypatch.setenv("OSN_LOMBA_SASMO", "1")


def _ids(kueri: str) -> set:
    temuan = video_cari.cari(video_cari.rapikan(kueri), pages.semua_jenis())
    assert temuan is not None, kueri
    return {j.template_id for j in temuan}


def _video(nomor: int) -> daftar.Video:
    return next(v for v in daftar.DAFTAR if v.nomor == nomor)


# --- data daftar video ---------------------------------------------------------------------------

def test_nomor_video_unik_1_sampai_111_dan_201_sampai_287():
    assert sorted(v.nomor for v in daftar.DAFTAR) == list(range(1, 112)) + list(range(201, 288))
    assert _video(103).kelas == (5,) and _video(111).kelas == (6,)


def test_setiap_template_video_dikenal_bank_dan_tidak_ganda():
    semua = [t for v in daftar.DAFTAR for t in v.template_ids]

    assert set(semua) <= {j.template_id for j in pages.semua_jenis()}
    assert len(semua) == len(set(semua))


def test_hampir_semua_jenis_osn_punya_nomor_video():
    osn = {j.template_id for j in pages.semua_jenis() if j.template_id.startswith("osn_")}
    tanpa = {t for t in osn if daftar.video_untuk(t) is None}

    assert osn and tanpa == {"osn_bil_satuan_pangkat", "osn_bil_satuan_pangkat_isian"}


def test_jenis_osn_hanya_pilihan_ganda_tidak_menyebut_template_isian():
    assert _video(283).template_ids == ("osn_kom_logika_kelompok",)
    assert _video(287).template_ids == ("osn_kom_jabat_tangan", "osn_kom_jabat_tangan_isian")


# --- cara mencari --------------------------------------------------------------------------------

def test_setiap_video_ditemukan_lewat_nomor_judul_dan_judul_youtube():
    for video in daftar.DAFTAR:
        judul = video.judul_youtube or video.judul    # video 201+ tidak diunggah ke YouTube
        lengkap = "%s | Kelas %s SD" % (judul, "-".join(str(k) for k in video.kelas))
        for kueri in (str(video.nomor), video.judul, judul, lengkap):
            assert set(video.template_ids) <= _ids(kueri), (video.nomor, kueri)


def test_batas_kueri_cukup_untuk_judul_youtube_terpanjang():
    assert max(len(v.judul_youtube) for v in daftar.DAFTAR) <= pages.MAKS_PANJANG_CARI


def test_kueri_dipotong_sesudah_dirapikan():
    assert video_cari.rapikan("   becak   ") == "becak"
    assert video_cari.rapikan("a" * 200) == "a" * pages.MAKS_PANJANG_CARI


@pytest.mark.parametrize("kueri", ["36", " 36 ", "video 36", "Video nomor 36", "video no 36", "No. 36", "036"])
def test_kueri_satu_angka_cocok_persis_dengan_nomor_video(kueri):
    assert _ids(kueri) == SEPEDA


@pytest.mark.parametrize("kueri", ["287", "video 287", "Jabat tangan", "287. Jabat tangan", "Video 287 · Jabat tangan"])
def test_video_osn_ditemukan_lewat_nomor_dan_judul(kueri):
    assert {"osn_kom_jabat_tangan", "osn_kom_jabat_tangan_isian"} <= _ids(kueri)


def test_video_lama_yang_dipakai_osn_menemukan_kedua_bank():
    assert _ids("44") == {"sasmo_p3_urutan_baris", "sasmo_p4_urutan_baris", "osn_kom_logika_urutan", "osn_kom_logika_urutan_isian"}


def test_angka_6_tidak_menemukan_video_36():
    assert _ids("6") == set(_video(6).template_ids)


@pytest.mark.parametrize("kueri", ["4x4", "4 x 4", "4×4", "4 × 4", "4X4"])
def test_angka_kali_angka_dirapatkan(kueri):
    hasil = _ids(kueri)

    for nomor in (41, 82, 96):
        assert set(_video(nomor).template_ids) <= hasil, nomor


def test_tiga_faktor_dirapatkan_seluruhnya():
    assert _ids("kubus 4 x 4 x 4") == set(_video(41).template_ids)


def test_angka_di_antara_kata_harus_sama_utuh():
    assert _ids("becak 36") == SEPEDA
    assert _ids("becak 3") == {"sasmo_p3_ayam_kelinci"}    # "3" utuh datang dari nama bank "SASMO kelas 3"
    assert not _ids("becak 6") & SEPEDA


@pytest.mark.parametrize("kueri", [
    "36. Sepeda dan becak (`ayam_kelinci`)", "Video 36 · Sepeda dan becak", "No. 36 Sepeda dan becak",
])
def test_tempelan_baris_daftar_video_menemukan_videonya(kueri):
    assert _ids(kueri) == SEPEDA


def test_kode_jenis_menemukan_semua_video_keluarganya_di_semua_kelas():
    harapan = {t for nomor in (2, 36, 71) for t in _video(nomor).template_ids}

    assert harapan <= _ids("ayam_kelinci")


def test_setiap_jenis_ditemukan_lewat_nama_dan_id_template():
    for jenis in pages.semua_jenis():
        for kueri in (jenis.nama, jenis.template_id):
            assert jenis.template_id in _ids(kueri), kueri


def test_nama_bank_ikut_diindeks():
    osn_k = {j.template_id for j in pages.jenis_bank(pages.semua_jenis(), "osn_k")}

    assert osn_k and osn_k <= _ids("OSN-K")


def test_urutan_hasil_mengikuti_semua_jenis():
    semua = pages.semua_jenis()

    temuan = video_cari.cari("kubus", semua)

    assert len(temuan) > 1 and temuan == tuple(j for j in semua if j in temuan)


@pytest.mark.parametrize("kueri", ["", "    ", "?!.,", "`_`", "|", "| Kelas 3-4 SD"])
def test_kueri_tanpa_kata_berarti_daftar_biasa(kueri):
    assert video_cari.cari(kueri, pages.semua_jenis()) is None


@pytest.mark.parametrize("kueri", ["tidakadasamasekali", "999", "²", "video 0"])
def test_tanpa_hasil_berupa_tuple_kosong(kueri):
    assert video_cari.cari(kueri, pages.semua_jenis()) == ()

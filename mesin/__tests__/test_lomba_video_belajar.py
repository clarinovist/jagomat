"""Tombol "Tonton caranya" di Belajar jenis soal (Tahap 2): halaman contoh punya tombol di bawah jawaban dan sebelum
"Coba 5 soal" bila jenisnya punya video; halaman soal dan umpan tidak pernah; tanpa video halaman byte-identik. HTTP asli."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_belajar_pages as BP  # noqa: E402
import contest_core as C  # noqa: E402
import lomba_video  # noqa: E402
import lomba_video_pemutar as LVP  # noqa: E402
from csp_test_kit import assert_skrip_inline_berhash  # noqa: E402
from test_contest_belajar_http import (  # noqa: E402,F401
    DASAR, HARI, ISIAN_T, PG_T, _alamat_soal, _benar, _jawab, _minta, _salah, _soal, hidup, jam, server,
)

ID_A = "dQw4w9WgXcQ"
FRAME = "frame-src https://www.youtube-nocookie.com; "


def _pasang(uji, *templat, video=ID_A):
    with uji.buka() as kon:
        lomba_video.simpan(kon, {t.id: video for t in templat}, "admin-uji", "2026-12-17 10:00:00")


def _contoh(uji, template):
    hasil = _minta(uji, f"{DASAR}/jenis?t={template.id}")
    assert hasil.kode == 200
    return hasil.teks, hasil.header["content-security-policy"]


def _tabel_ada(uji):
    with uji.buka() as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE name = 'lomba_video'").fetchone() is not None


# --- Unit --------------------------------------------------------------------------------------

def _halaman(template, video_id=""):
    from contest_contoh import contoh_soal
    contoh = contoh_soal(template.id, 1, HARI, frozenset())
    return BP.halaman_contoh(template, contoh, True, video_id).decode()


def test_halaman_contoh_tanpa_video_byte_identik_dan_tanpa_skrip_atau_gaya():
    dasar = _halaman(PG_T)

    assert _halaman(PG_T, "") == dasar and _halaman(PG_T, "tidak sah") == dasar
    assert "lv-" not in dasar and "<script" not in dasar and "data-video-id" not in dasar


def test_halaman_contoh_dengan_video_tombol_di_bawah_jawaban_dan_sebelum_coba_5_soal():
    isi = _halaman(PG_T, ID_A)

    assert isi.index("Jawaban:") < isi.index(LVP.AWAL_TOMBOL_VIDEO) < isi.index(BP.TOMBOL_MULAI)
    assert isi.count(LVP.AWAL_TOMBOL_VIDEO) == 1 and isi.count(LVP.SKRIP_VIDEO) == 1
    assert isi.count(".lv-tombol {") == 1 and BP.ALAMAT_DAFTAR in isi


def test_halaman_tanpa_contoh_atau_tanpa_putaran_tidak_memuat_tombol_walau_ada_video():
    isi = BP.halaman_contoh(PG_T, None, False, ID_A).decode()

    assert "data-video-id" not in isi and BP.PESAN_BELUM_PUTARAN in isi and "<script" not in isi


# --- HTTP ---------------------------------------------------------------------------------------

def test_http_contoh_dengan_video_tombol_hash_skrip_dan_frame_src(hidup):
    _pasang(hidup, PG_T)

    isi, csp = _contoh(hidup, PG_T)

    assert isi.count(LVP.AWAL_TOMBOL_VIDEO) == 1 and isi.count(LVP.SKRIP_VIDEO) == 1
    assert isi.index("Jawaban:") < isi.index(LVP.AWAL_TOMBOL_VIDEO) < isi.index(BP.TOMBOL_MULAI)
    assert FRAME in csp and csp.count("frame-src") == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())
    assert "<iframe" not in isi


def test_http_jenis_tanpa_video_tanpa_tombol_dan_csp_tanpa_frame_src(hidup):
    _pasang(hidup, PG_T)

    isi, csp = _contoh(hidup, ISIAN_T)

    assert "data-video-id" not in isi and "<script" not in isi and "lv-" not in isi
    assert "frame-src" not in csp and "script-src 'none'" in csp


def test_http_tanpa_video_sama_sekali_tidak_membuat_tabel(hidup):
    isi, csp = _contoh(hidup, PG_T)

    assert "data-video-id" not in isi and "frame-src" not in csp
    assert not _tabel_ada(hidup)


def test_http_halaman_soal_umpan_selesai_dan_daftar_tidak_pernah_memuat_video(hidup):
    _pasang(hidup, PG_T, ISIAN_T)
    butir = _soal(hidup, PG_T)
    halaman = [
        _minta(hidup, DASAR),
        _minta(hidup, _alamat_soal(PG_T, 0, 1)),
        _jawab(hidup, PG_T, 0, 1, _salah(butir[0])),
        _minta(hidup, f"{DASAR}/selesai?t={PG_T.id}&p=0"),
    ]

    for hasil in halaman:
        assert hasil.kode == 200, hasil.kode
        assert "data-video-id" not in hasil.teks and "lv-" not in hasil.teks
        assert "frame-src" not in hasil.header["content-security-policy"]


def test_http_video_dicabut_contoh_kembali_tanpa_tombol(hidup):
    _pasang(hidup, PG_T)
    _pasang(hidup, PG_T, video="")

    isi, csp = _contoh(hidup, PG_T)

    assert "data-video-id" not in isi and "frame-src" not in csp


def test_http_tabel_rusak_contoh_tetap_tampil(hidup, caplog):
    with hidup.buka() as kon:
        kon.execute("CREATE TABLE lomba_video (x INTEGER)")

    isi, csp = _contoh(hidup, PG_T)

    assert BP.TOMBOL_MULAI in isi and "data-video-id" not in isi and "frame-src" not in csp
    assert "video cara mengerjakan tidak terbaca" in caplog.text


def test_http_video_tidak_mengubah_isi_selain_blok_tombol(hidup):
    dasar, _ = _contoh(hidup, PG_T)
    _pasang(hidup, PG_T)

    isi, _ = _contoh(hidup, PG_T)

    blok = LVP.tombol(ID_A)
    sisa = isi.replace(blok, "").replace(LVP.SKRIP_VIDEO, "").replace(LVP.GAYA_VIDEO, "")
    assert re.sub(r"\s+", "", sisa) == re.sub(r"\s+", "", dasar)
    assert C.JENIS_PG


# --- HTTP: video sendiri --------------------------------------------------------------------------

ID_S = "jgm.041.v01"
MEDIA = "media-src https://video.jagomat.id; "


def test_http_contoh_dengan_video_sendiri_hanya_media_src(hidup):
    _pasang(hidup, PG_T, video=ID_S)

    isi, csp = _contoh(hidup, PG_T)

    assert f'data-video-id="{ID_S}"' in isi and isi.count(LVP.SKRIP_VIDEO) == 1
    assert MEDIA in csp and csp.count("media-src") == 1 and "frame-src" not in csp
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())
    assert "<video" not in isi.split("<script>")[0]

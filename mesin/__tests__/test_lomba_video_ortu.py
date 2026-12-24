"""Tombol "Tonton caranya" di contoh "Sering salah" halaman orang tua (Tahap 2): akun anak dan tautan /ortu/<token>.

Tombol tidak bergantung pada sakelar salin-AI; PIN tirai tetap menutup kartu; tautan tetap baca-saja (tanpa pernyataan tulis);
tanpa video halaman byte-identik. Data sepenuhnya sintetis di tmp_path.
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lomba_video  # noqa: E402
import lomba_video_pemutar as LVP  # noqa: E402
import orang_tua_bantu_ai as BA  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
from csp_test_kit import assert_skrip_inline_berhash  # noqa: E402
from test_orang_tua_bantu_ai import (  # noqa: E402,F401
    PIN_A, SEKARANG, _bagian_kartu, _csp, _get, _halaman_akun, _nyalakan_bantu_ai, _pasang_pin, _soal, _tugaskan_dan_isi,
    ID_KARTU, jejak_sql, ortu, tautan, AWALAN_TULIS, dunia,
)

ID_A, ID_B = "dQw4w9WgXcQ", "aB3-_xYz012"
FRAME = "frame-src https://www.youtube-nocookie.com; "


def _jenis_sering(ortu):
    with ortu.server.buka() as kon:
        data = kartu_lomba.baca(kon, ortu.a, SEKARANG, baca_saja=True)
    return [j for j in data.sering_salah if j.soal is not None]


def _pasang_video(ortu, video=ID_A, hanya=None):
    jenis = _jenis_sering(ortu)
    assert jenis
    terpilih = jenis if hanya is None else [jenis[i] for i in hanya]
    with ortu.server.buka() as kon:
        lomba_video.simpan(kon, {j.template_id: video for j in terpilih}, "admin-uji", "2026-12-17 10:00:00")
    return jenis


def _tabel_video_ada(ortu):
    with ortu.server.buka() as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE name = 'lomba_video'").fetchone() is not None


# --- Unit ---------------------------------------------------------------------------------------

def test_jenis_contoh_membawa_template_id_dari_data_dan_tidak_menampilkannya(ortu):
    _tugaskan_dan_isi(ortu)

    jenis = _jenis_sering(ortu)

    assert jenis and all(j.template_id for j in jenis)
    with ortu.server.buka() as kon:
        blok = kartu_lomba.kartu(kon, ortu.a, SEKARANG)
    assert not any(j.template_id in blok for j in jenis)


def test_blok_contoh_tanpa_video_identik_dan_dengan_video_tombol_sebelum_tombol_salin():
    jenis = kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, _soal(), "tpl_uji")

    dasar = kartu_lomba._blok_contoh(jenis, 4, True)

    assert kartu_lomba._blok_contoh(jenis, 4, True, None) == dasar
    assert kartu_lomba._blok_contoh(jenis, 4, True, {}) == dasar
    assert kartu_lomba._blok_contoh(jenis, 4, True, {"lain": ID_A}) == dasar
    ada = kartu_lomba._blok_contoh(jenis, 4, True, {"tpl_uji": ID_A})
    assert ada.index("Jawaban: ") < ada.index(LVP.AWAL_TOMBOL_VIDEO) < ada.index(BA.AWAL_TOMBOL) < ada.index("</details>")
    assert LVP.AWAL_TOMBOL_VIDEO in kartu_lomba._blok_contoh(jenis, 4, False, {"tpl_uji": ID_A})


def test_blok_contoh_tanpa_contoh_atau_tanpa_template_id_tidak_memuat_tombol():
    tanpa_soal = kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, None, "tpl_uji")
    tanpa_id = kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, _soal())

    assert kartu_lomba._blok_contoh(tanpa_soal, 4, True, {"tpl_uji": ID_A}) == ""
    assert LVP.AWAL_TOMBOL_VIDEO not in kartu_lomba._blok_contoh(tanpa_id, 4, True, {"": ID_A})


# --- HTTP: akun anak -------------------------------------------------------------------------------

def test_akun_tanpa_video_halaman_tanpa_skrip_gaya_frame_src_dan_tanpa_tabel(ortu):
    _tugaskan_dan_isi(ortu)

    isi, header = _halaman_akun(ortu)

    assert "data-video-id" not in isi and 'class="lv-' not in isi and ".lv-tombol" not in isi
    assert "frame-src" not in header["Content-Security-Policy"]
    assert not _tabel_video_ada(ortu)


def test_akun_dengan_video_tombol_per_jenis_ber_video_skrip_sekali_dan_csp(ortu):
    _tugaskan_dan_isi(ortu)
    jenis = _pasang_video(ortu)

    isi, header = _halaman_akun(ortu)

    bagian = _bagian_kartu(isi)
    assert bagian.count(LVP.AWAL_TOMBOL_VIDEO) == len(jenis)
    assert isi.count(LVP.SKRIP_VIDEO) == 1 and isi.count(".lv-tombol {") == 1
    csp = header["Content-Security-Policy"]
    assert FRAME in csp and csp.count("frame-src") == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())


def test_akun_hanya_jenis_yang_punya_video_mendapat_tombol(ortu):
    _tugaskan_dan_isi(ortu)
    jenis = _jenis_sering(ortu)
    if len(jenis) < 2:
        pytest.skip("skenario sintetis hanya menghasilkan satu jenis sering salah")
    _pasang_video(ortu, hanya=[0])

    isi, _ = _halaman_akun(ortu)

    assert _bagian_kartu(isi).count(LVP.AWAL_TOMBOL_VIDEO) == 1


def test_akun_video_tidak_bergantung_pada_sakelar_salin_ai(ortu):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu)

    isi, _ = _halaman_akun(ortu)

    assert LVP.AWAL_TOMBOL_VIDEO in isi and BA.AWAL_TOMBOL not in isi and BA.SKRIP_BANTU_AI not in isi


def test_akun_video_dan_salin_ai_berdampingan_video_dulu_dan_kedua_hash_di_csp(ortu):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu)
    _nyalakan_bantu_ai(ortu)

    isi, header = _halaman_akun(ortu)

    for contoh in re.findall(r'<details class="ortu-contoh">.*?</details>', _bagian_kartu(isi), re.S):
        assert contoh.index(LVP.AWAL_TOMBOL_VIDEO) < contoh.index(BA.AWAL_TOMBOL)
    assert isi.count(LVP.SKRIP_VIDEO) == 1 and isi.count(BA.SKRIP_BANTU_AI) == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": header["Content-Security-Policy"]}, isi.encode())


def test_akun_pin_tirai_terpasang_tanpa_kartu_tombol_skrip_dan_frame_src(ortu):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu)
    _pasang_pin(ortu, ortu.a, PIN_A)

    isi, header = _halaman_akun(ortu)

    assert ID_KARTU not in isi and "data-video-id" not in isi and 'class="lv-' not in isi and ".lv-tombol" not in isi
    assert "frame-src" not in header["Content-Security-Policy"]


def test_akun_kartu_tanpa_penugasan_tetap_tanpa_video_walau_peta_terisi(ortu):
    _tugaskan_dan_isi(ortu)
    jenis = _pasang_video(ortu)
    with ortu.server.buka() as kon:
        kon.execute("DELETE FROM lomba_penugasan")

    isi, header = _halaman_akun(ortu)

    assert jenis and ID_KARTU not in isi and "data-video-id" not in isi
    assert "frame-src" not in header["Content-Security-Policy"]


def test_akun_galat_baca_tabel_kartu_tetap_tampil_tanpa_tombol(ortu, caplog):
    _tugaskan_dan_isi(ortu)
    with ortu.server.buka() as kon:
        kon.execute("CREATE TABLE lomba_video (x INTEGER)")

    isi, header = _halaman_akun(ortu)

    assert ID_KARTU in isi and "data-video-id" not in isi and "frame-src" not in header["Content-Security-Policy"]
    assert "video cara mengerjakan tidak terbaca" in caplog.text


# --- HTTP: tautan /ortu/<token> --------------------------------------------------------------------

def test_tautan_dengan_video_tombol_skrip_hash_dan_frame_src(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    jenis = _pasang_video(ortu)

    penangan = _get(tautan.a)
    teks = penangan.teks()
    csp = _csp(penangan)

    assert penangan.kode == 200
    assert _bagian_kartu(teks).count(LVP.AWAL_TOMBOL_VIDEO) == len(jenis)
    assert teks.count(LVP.SKRIP_VIDEO) == 1 and FRAME in csp and csp.count("frame-src") == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, teks.encode())
    assert "<form" not in _bagian_kartu(teks) and "href" not in _bagian_kartu(teks).split(LVP.AWAL_TOMBOL_VIDEO)[1][:400]


def test_tautan_tanpa_video_tanpa_tombol_skrip_dan_frame_src(ortu, tautan):
    _tugaskan_dan_isi(ortu)

    penangan = _get(tautan.a)

    assert penangan.kode == 200 and "data-video-id" not in penangan.teks() and 'class="lv-' not in penangan.teks()
    assert ".lv-tombol" not in penangan.teks()
    assert "frame-src" not in _csp(penangan)


def test_tautan_dengan_video_hanya_membaca_tanpa_pernyataan_tulis_dan_tanpa_membuat_tabel(ortu, tautan, jejak_sql):
    _tugaskan_dan_isi(ortu)
    _get(tautan.a)                      # pemanasan: tabel video belum ada
    jejak_sql.clear()
    assert not _tabel_video_ada(ortu)

    penangan = _get(tautan.a)
    tulis = [p for p in jejak_sql if p.lstrip().upper().startswith(AWALAN_TULIS)]

    assert penangan.kode == 200 and jejak_sql and tulis == []
    assert not _tabel_video_ada(ortu)

    _pasang_video(ortu)
    jejak_sql.clear()
    penangan = _get(tautan.a)
    tulis = [p for p in jejak_sql if p.lstrip().upper().startswith(AWALAN_TULIS)]

    assert LVP.AWAL_TOMBOL_VIDEO in penangan.teks() and tulis == []
    assert any("lomba_video" in p for p in jejak_sql)


def test_tautan_pin_tirai_terpasang_tanpa_tombol_atau_frame_src(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu)
    _pasang_pin(ortu, ortu.a, PIN_A)

    penangan = _get(tautan.a)

    assert penangan.kode == 200 and ID_KARTU not in penangan.teks()
    assert "data-video-id" not in penangan.teks() and "frame-src" not in _csp(penangan)


def test_kartu_akun_dan_tautan_membawa_tombol_yang_sama(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu)

    isi, _ = _halaman_akun(ortu)
    teks = _get(tautan.a).teks()

    def tombol(halaman):
        return re.findall(re.escape(LVP.AWAL_TOMBOL_VIDEO) + r"([^\"]+)", _bagian_kartu(halaman))

    assert tombol(isi) == tombol(teks) and tombol(isi)


# --- HTTP: video sendiri di akun anak dan tautan ----------------------------------------------------

ID_S = "jgm.041.v01"
MEDIA = "media-src https://video.jagomat.id; "


def test_akun_dan_tautan_video_sendiri_hanya_media_src(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _pasang_video(ortu, ID_S)

    isi, header = _halaman_akun(ortu)
    penangan = _get(tautan.a)

    for teks, csp in ((isi, header["Content-Security-Policy"]), (penangan.teks(), _csp(penangan))):
        assert f'data-video-id="{ID_S}"' in _bagian_kartu(teks)
        assert MEDIA in csp and csp.count("media-src") == 1 and "frame-src" not in csp
        assert_skrip_inline_berhash({"Content-Security-Policy": csp}, teks.encode())


def test_akun_dan_tautan_dua_jenis_video_memuat_kedua_arahan(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    jenis = _pasang_video(ortu)
    assert len(jenis) > 1
    with ortu.server.buka() as kon:
        lomba_video.simpan(kon, {jenis[0].template_id: ID_S}, "admin-uji", "2026-12-25 10:00:00")

    _, header = _halaman_akun(ortu)
    penangan = _get(tautan.a)

    for csp in (header["Content-Security-Policy"], _csp(penangan)):
        assert FRAME + MEDIA in csp and csp.count("frame-src") == 1 and csp.count("media-src") == 1

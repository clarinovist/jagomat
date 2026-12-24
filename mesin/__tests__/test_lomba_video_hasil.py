"""Tombol "Tonton caranya" di hasil Latihan Lomba anak (Tahap 2): kartu, halaman, dan HTTP end-to-end dengan CSP asli.

Aturan yang dikunci: hanya soal salah/kosong yang jenisnya punya video; tidak pernah untuk guru atau soal benar;
SESUDAH pembahasan dan SEBELUM tombol salin AI; tanpa video halaman byte-identik; tanpa tulis dan tanpa membuat tabel.
Data sepenuhnya sintetis di tmp_path.
"""
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_guru_pages  # noqa: E402
import contest_results_pages as RP  # noqa: E402
import lomba_video  # noqa: E402
import lomba_video_pemutar as LVP  # noqa: E402
import orang_tua_bantu_ai as BA  # noqa: E402
from csp_test_kit import assert_skrip_inline_berhash  # noqa: E402
from test_contest_http import MURID_SATU, _get, _soal_db, jam, server  # noqa: E402,F401
from test_contest_results_pages import _butir, _hasil, _isian, _salah  # noqa: E402
from test_hasil_anak_bantu_ai import _hasil_http, _nyalakan, _selesai_campur  # noqa: E402

ID_A, ID_B = "dQw4w9WgXcQ", "aB3-_xYz012"
FRAME = "frame-src https://www.youtube-nocookie.com; "


def _kosong(**ubah):
    return _salah(**{**dict(jawaban=None, jawaban_teks=None, kesalahan=None), **ubah})


def _halaman(butir, video=None, **kw):
    return RP.halaman_hasil_anak(_hasil(butir=butir), video=video, **kw).decode()


def _kartu_pertama(isi):
    return re.findall(r'<article class="hl-soal".*?</article>', isi, re.S)


# --- Unit: kartu soal -----------------------------------------------------------------------------

@pytest.mark.parametrize("butir", [_salah(), _kosong(), _isian(benar=False, jawaban="9", jawaban_teks="9")],
                         ids=["pg-salah", "pg-kosong", "isian-salah"])
def test_kartu_salah_atau_kosong_dengan_video_memuat_tombol_setelah_pembahasan(butir):
    kartu = RP.kartu_soal(butir, video_id=ID_A)

    assert kartu.count(LVP.AWAL_TOMBOL_VIDEO) == 1 and f'data-video-id="{ID_A}"' in kartu
    assert kartu.index("Pembahasan") < kartu.index(LVP.AWAL_TOMBOL_VIDEO) < kartu.index("</article>")


def test_kartu_soal_benar_tidak_pernah_memuat_tombol_video():
    assert LVP.AWAL_TOMBOL_VIDEO not in RP.kartu_soal(_butir(), video_id=ID_A)
    assert LVP.AWAL_TOMBOL_VIDEO not in RP.kartu_soal(_isian(), video_id=ID_A)


@pytest.mark.parametrize("butir", [_salah(), _kosong(), _butir()], ids=["salah", "kosong", "benar"])
def test_kartu_untuk_guru_tidak_pernah_memuat_tombol_walau_video_diberikan(butir):
    kartu = RP.kartu_soal(butir, untuk_guru=True, bantu_ai=True, kelas=4, video_id=ID_A)

    assert LVP.AWAL_TOMBOL_VIDEO not in kartu and "lv-" not in kartu


def test_kartu_tanpa_video_atau_id_tak_sah_identik_dengan_kartu_lama():
    dasar = RP.kartu_soal(_salah(), bantu_ai=True, kelas=4)

    assert RP.kartu_soal(_salah(), bantu_ai=True, kelas=4, video_id="") == dasar
    assert RP.kartu_soal(_salah(), bantu_ai=True, kelas=4, video_id="bukan-id") == dasar
    assert LVP.AWAL_TOMBOL_VIDEO not in dasar


def test_urutan_pembahasan_lalu_video_lalu_tombol_ai():
    kartu = RP.kartu_soal(_salah(), bantu_ai=True, kelas=4, video_id=ID_A)

    assert (kartu.index("Pembahasan") < kartu.index(LVP.AWAL_TOMBOL_VIDEO) < kartu.index(BA.AWAL_TOMBOL_SOAL)
            < kartu.index("</article>"))


def test_video_tampil_tanpa_sakelar_ai_dan_tanpa_pembahasan():
    kartu = RP.kartu_soal(_salah(pembahasan=()), bantu_ai=False, video_id=ID_A)

    assert LVP.AWAL_TOMBOL_VIDEO in kartu and BA.AWAL_TOMBOL_SOAL not in kartu


def test_halaman_guru_tidak_pernah_membawa_video():
    guru = contest_guru_pages.__dict__
    sumber = Path(contest_guru_pages.__file__).read_text(encoding="utf-8")

    assert "video" not in sumber.lower() and guru


# --- Unit: halaman hasil anak ---------------------------------------------------------------------

def test_halaman_tanpa_video_byte_identik_apa_pun_bentuk_peta_kosongnya():
    butir = [_butir(nomor=1), _salah(nomor=2), _kosong(nomor=3)]
    dasar = RP.halaman_hasil_anak(_hasil(butir=butir))

    assert RP.halaman_hasil_anak(_hasil(butir=butir), video=None) == dasar
    assert RP.halaman_hasil_anak(_hasil(butir=butir), video={}) == dasar
    assert RP.halaman_hasil_anak(_hasil(butir=butir), video={"jenis_lain": ID_A}) == dasar
    isi = dasar.decode()
    assert "lv-" not in isi and "<script" not in isi and "data-video-id" not in isi


def test_halaman_dengan_video_hanya_soal_salah_dan_kosong_serta_skrip_dan_gaya_sekali():
    butir = [_butir(nomor=1), _salah(nomor=2), _kosong(nomor=3), _isian(nomor=4)]
    isi = _halaman(butir, {"bil_uji": ID_A})

    kartu = {int(re.search(r'id="soal-(\d+)"', k).group(1)): k for k in _kartu_pertama(isi)}
    assert sorted(kartu) == [1, 2, 3, 4]
    assert {n: LVP.AWAL_TOMBOL_VIDEO in k for n, k in kartu.items()} == {1: False, 2: True, 3: True, 4: False}
    assert isi.count(LVP.AWAL_TOMBOL_VIDEO) == 2 and isi.count(LVP.SKRIP_VIDEO) == 1
    assert isi.count(".lv-tombol {") == 1


def test_video_hanya_untuk_jenis_yang_punya_video():
    butir = [_salah(nomor=1, template_id="a_jenis"), _salah(nomor=2, template_id="b_jenis")]

    isi = _halaman(butir, {"b_jenis": ID_B})

    kartu = _kartu_pertama(isi)
    assert LVP.AWAL_TOMBOL_VIDEO not in kartu[0] and f'data-video-id="{ID_B}"' in kartu[1]


def test_semua_benar_dengan_video_tanpa_skrip_dan_gaya_video():
    isi = _halaman([_butir(nomor=1), _butir(nomor=2)], {"bil_uji": ID_A})

    assert isi.encode() == RP.halaman_hasil_anak(_hasil(butir=[_butir(nomor=1), _butir(nomor=2)]))
    assert LVP.SKRIP_VIDEO not in isi and ".lv-tombol" not in isi


def test_skrip_video_bersama_skrip_ai_dua_blok_polos_terpisah():
    isi = _halaman([_salah(nomor=1)], {"bil_uji": ID_A}, bantu_ai=True, kelas=4)

    assert isi.count(BA.SKRIP_BANTU_AI) == 1 and isi.count(LVP.SKRIP_VIDEO) == 1
    assert isi.index(BA.SKRIP_BANTU_AI) < isi.index(LVP.SKRIP_VIDEO)


def test_teks_soal_yang_mirip_penanda_tidak_memicu_skrip_video():
    tiruan = LVP.AWAL_TOMBOL_VIDEO + ID_A + '">'
    isi = _halaman([_butir(nomor=1, teks=tiruan), _salah(nomor=2, teks=tiruan)], {"jenis_lain": ID_A})

    assert LVP.AWAL_TOMBOL_VIDEO not in isi and LVP.SKRIP_VIDEO not in isi


# --- HTTP ------------------------------------------------------------------------------------------

def _template_sesi(uji, sesi_id):
    with uji.buka() as kon:
        return sorted({b["template_id"] for b in kon.execute(
            "SELECT template_id FROM lomba_soal WHERE sesi_id = ?", (sesi_id,))})


def _pasang_video(uji, sesi_id, video=ID_A):
    jenis = _template_sesi(uji, sesi_id)
    with uji.buka() as kon:
        lomba_video.simpan(kon, {t: video for t in jenis}, "admin-uji", "2026-12-17 10:00:00")
    return jenis


def _tabel_video_ada(uji):
    with uji.buka() as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE name = 'lomba_video'").fetchone() is not None


def test_http_tanpa_video_halaman_dan_csp_seperti_semula_tanpa_membuat_tabel(server):
    sesi_id = _selesai_campur(server)

    _, isi, csp = _hasil_http(server, sesi_id)

    assert "data-video-id" not in isi and "lv-" not in isi and "<script" not in isi
    assert "frame-src" not in csp and "script-src 'none'" in csp
    assert not _tabel_video_ada(server)


def test_http_dengan_video_tombol_di_soal_salah_dan_kosong_dengan_csp_asli(server):
    sesi_id = _selesai_campur(server)
    _pasang_video(server, sesi_id)

    hasil, isi, csp = _hasil_http(server, sesi_id)

    kartu = _kartu_pertama(isi)
    bukan_benar = [k for k in kartu if "hl-status hl-benar" not in k]
    assert len(bukan_benar) >= 5
    assert all(LVP.AWAL_TOMBOL_VIDEO in k for k in bukan_benar)
    assert all(LVP.AWAL_TOMBOL_VIDEO not in k for k in kartu if k not in bukan_benar)
    assert isi.count(LVP.SKRIP_VIDEO) == 1
    assert FRAME in csp and csp.count("frame-src") == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())
    assert "<iframe" not in isi and "youtube" not in isi.lower().replace("youtube-nocookie", "").split("<script>")[0]


def test_http_video_dan_tombol_ai_berdampingan_video_dulu(server):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)
    _pasang_video(server, sesi_id)

    _, isi, csp = _hasil_http(server, sesi_id)

    dengan_ai = [k for k in _kartu_pertama(isi) if BA.AWAL_TOMBOL_SOAL in k]
    assert dengan_ai and all(k.index(LVP.AWAL_TOMBOL_VIDEO) < k.index(BA.AWAL_TOMBOL_SOAL) for k in dengan_ai)
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())


def test_http_video_tidak_bergantung_pada_sakelar_ai(server):
    sesi_id = _selesai_campur(server)
    _pasang_video(server, sesi_id)

    _, isi, _ = _hasil_http(server, sesi_id)

    assert LVP.AWAL_TOMBOL_VIDEO in isi and BA.AWAL_TOMBOL_SOAL not in isi


def test_http_video_dicabut_halaman_kembali_tanpa_tombol(server):
    sesi_id = _selesai_campur(server)
    jenis = _pasang_video(server, sesi_id)
    with server.buka() as kon:
        lomba_video.simpan(kon, {t: "" for t in jenis}, "admin-uji", "2026-12-17 11:00:00")

    _, isi, csp = _hasil_http(server, sesi_id)

    assert "data-video-id" not in isi and "frame-src" not in csp


def test_http_sesi_berjalan_dan_halaman_soal_tidak_pernah_memuat_video(server):
    from test_contest_http import _mulai
    sesi_id = _mulai(server)
    _pasang_video(server, sesi_id)

    soal = _get(server, f"/murid/lomba/sesi/{sesi_id}?no=1")
    hasil = _get(server, f"/murid/lomba/hasil/{sesi_id}")

    assert soal.kode == 200 and "data-video-id" not in soal.isi.decode()
    assert "frame-src" not in soal.header["content-security-policy"]
    assert hasil.kode == 303 and hasil.isi == b""


def test_http_tabel_rusak_halaman_tetap_tampil_tanpa_video(server, caplog):
    sesi_id = _selesai_campur(server)
    with server.buka() as kon:
        kon.execute("CREATE TABLE lomba_video (x INTEGER)")

    _, isi, csp = _hasil_http(server, sesi_id)

    assert "Sesi selesai!" in isi and "data-video-id" not in isi and "frame-src" not in csp
    assert "video cara mengerjakan tidak terbaca" in caplog.text


def test_http_halaman_hasil_hanya_membaca_tabel_video_tidak_berubah(server):
    sesi_id = _selesai_campur(server)
    _pasang_video(server, sesi_id)
    with server.buka() as kon:
        sebelum = [tuple(b) for b in kon.execute("SELECT * FROM lomba_video ORDER BY id")]

    _hasil_http(server, sesi_id)

    with server.buka() as kon:
        assert [tuple(b) for b in kon.execute("SELECT * FROM lomba_video ORDER BY id")] == sebelum


# --- HTTP: video sendiri (CSP asli, respons privat) -------------------------------------------------

ID_S = "jgm.041.v01"
MEDIA = "media-src https://video.jagomat.id; "


def _pasang_campur(uji, sesi_id):
    """Jenis soal nomor 2 (salah) memakai video sendiri, jenis lain YouTube: dua macam tombol di satu halaman."""
    with uji.buka() as kon:
        soal = dict(tuple(b) for b in kon.execute(
            "SELECT nomor, template_id FROM lomba_soal WHERE sesi_id = ?", (sesi_id,)))
    assert len(set(soal.values())) > 1
    with uji.buka() as kon:
        lomba_video.simpan(kon, {t: (ID_S if t == soal[2] else ID_A) for t in set(soal.values())},
                           "admin-uji", "2026-12-25 10:00:00")


def test_http_hasil_video_sendiri_hanya_media_src(server):
    sesi_id = _selesai_campur(server)
    _pasang_video(server, sesi_id, ID_S)

    _, isi, csp = _hasil_http(server, sesi_id)

    assert f'data-video-id="{ID_S}"' in isi and isi.count(LVP.SKRIP_VIDEO) == 1
    assert MEDIA in csp and csp.count("media-src") == 1 and "frame-src" not in csp
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())
    assert "<video" not in isi.split("<script>")[0] and ".mp4" not in isi.split("<script>")[0]


def test_http_hasil_csp_hanya_berbeda_di_arahan_video_antar_keadaan(server):
    sesi_id = _selesai_campur(server)

    csp = {}
    for nama, pasang in (("youtube", lambda: _pasang_video(server, sesi_id, ID_A)),
                         ("sendiri", lambda: _pasang_video(server, sesi_id, ID_S)),
                         ("keduanya", lambda: _pasang_campur(server, sesi_id))):
        pasang()
        _, isi, csp[nama] = _hasil_http(server, sesi_id)

    assert f'data-video-id="{ID_S}"' in isi and f'data-video-id="{ID_A}"' in isi
    assert FRAME + MEDIA in csp["keduanya"]
    dasar = csp["keduanya"].replace(FRAME + MEDIA, "")
    assert csp["youtube"].replace(FRAME, "") == dasar and csp["sendiri"].replace(MEDIA, "") == dasar
    assert "media-src" not in csp["youtube"] and "frame-src" not in csp["sendiri"]

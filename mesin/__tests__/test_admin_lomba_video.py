"""Admin Lomba > Video cara mengerjakan (Tahap 2) lewat HTTP nyata: gerbang pengelola, token, simpan/coba/hapus, "Pakai di".

Data sintetis: DB uji dari `cek_http_kit.server`, akun pengelola dan guru uji. Tanpa data anak.
"""
from __future__ import annotations

import html
import http.cookies
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_lomba_video_pages as pages  # noqa: E402
import lomba_video  # noqa: E402
import lomba_video_pemutar as LVP  # noqa: E402
from admin_pesanan_kit import login_admin  # noqa: E402
from cek_http_kit import AKUN_A, AKUN_ADMIN, minta_mentah, server  # noqa: E402,F401
from csp_test_kit import assert_skrip_inline_berhash  # noqa: E402
from http_test_kit import _basic  # noqa: E402

RUTE = "/admin/lomba/video-soal"
ID_A, ID_B = "dQw4w9WgXcQ", "aB3-_xYz012"
LINK_A, LINK_B = "https://youtu.be/" + ID_A, "https://www.youtube.com/watch?v=" + ID_B
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_TOKEN = re.compile(r'name="token" value="([^"]+)"')


@pytest.fixture(autouse=True)
def _sasmo(monkeypatch):
    monkeypatch.setenv("OSN_LOMBA_SASMO", "1")


def _cookie_admin(server) -> str:
    return login_admin(server)


def _cookie_guru(server) -> str:
    kode, _isi, tajuk = minta_mentah(server, "/masuk", None, {"nama": AKUN_A[0], "sandi": AKUN_A[1]})
    assert kode == 303
    return http.cookies.SimpleCookie(tajuk["Set-Cookie"])["osn_sesi"].value


def _kepala(cookie: str) -> dict:
    return {"Cookie": "osn_sesi=" + cookie} if cookie else {}


def _get(server, jalur, cookie=""):
    return minta_mentah(server, jalur, None, None, _kepala(cookie))


def _post(server, jalur, cookie="", data=None, headers=None):
    return minta_mentah(server, jalur, None, data if data is not None else {}, {**_kepala(cookie), **(headers or {})})


def _token(isi: str, aksi_jalur: str, penanda: str = "") -> str:
    for action, badan in POLA_FORM.findall(isi):
        if html.unescape(action) == aksi_jalur and penanda in badan:
            return POLA_TOKEN.search(badan).group(1)
    raise AssertionError("form %s (%s) tidak ada" % (aksi_jalur, penanda))


def _pasangan():
    """(jenis, kerabat) pertama: jenis SASMO kelas 2 yang punya kerabat di bank lain."""
    semua = pages.semua_jenis()
    for jenis in semua:
        if jenis.bank_id == "sasmo_p2":
            kerabat = pages.kerabat(jenis, semua)
            if kerabat:
                return jenis, kerabat
    raise AssertionError("tidak ada pasangan serumpun")


def _peta(server):
    with server.buka() as kon:
        return lomba_video.peta(kon)


def _jumlah_baris(server) -> int:
    with server.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name = 'lomba_video'").fetchone()
        return 0 if ada is None else kon.execute("SELECT COUNT(*) FROM lomba_video").fetchone()[0]


def _form(server, cookie, template_id):
    kode, isi, kepala = _get(server, "%s/%s" % (RUTE, template_id), cookie)
    assert kode == 200
    return isi, kepala


def _simpan(server, cookie, template_id, link, pakai=(), aksi="simpan", token=None, **tambah):
    isi, _ = _form(server, cookie, template_id)
    jalur = "%s/%s" % (RUTE, template_id)
    data = {"token": token if token is not None else _token(isi, jalur, 'value="simpan"'), "link": link,
            "aksi": aksi, **tambah}
    if pakai:
        data["pakai"] = list(pakai)
    return _post(server, jalur, cookie, data)


# --- gerbang ------------------------------------------------------------------------------------

def test_non_admin_dan_anonim_404_identik_dengan_rute_tak_dikenal_tanpa_efek(server):
    jenis, _ = _pasangan()
    asing = _get(server, "/admin/lomba/rute-tidak-ada", _cookie_guru(server))
    cookie_guru = _cookie_guru(server)

    for cookie in (cookie_guru, ""):
        for jalur in (RUTE, "%s/%s" % (RUTE, jenis.template_id), RUTE + "/tidak_ada_abc"):
            kode, isi, _h = _get(server, jalur, cookie)
            assert kode == 404 and isi == asing[1]
        kode, isi, _h = _post(server, "%s/%s" % (RUTE, jenis.template_id), cookie,
                              {"token": "x", "link": LINK_A, "aksi": "simpan"})
        assert kode == 404 and isi == asing[1]
    assert _jumlah_baris(server) == 0


def test_admin_menu_tab_video_ada_di_bar_lomba(server):
    kode, isi, _h = _get(server, "/admin/lomba", _cookie_admin(server))

    assert kode == 200 and 'href="%s"' % RUTE in isi and ">Video<" in isi


def test_jenis_tak_dikenal_atau_kueri_asing_404_tanpa_efek(server):
    cookie = _cookie_admin(server)
    asing = _get(server, "/admin/lomba/rute-tidak-ada", cookie)[1]

    for jalur in (RUTE + "/tidak_ada_abc", RUTE + "?bank=bank_asing", RUTE + "?hasil=ngawur", RUTE + "?x=1",
                  RUTE + "/" + _pasangan()[0].template_id + "?hasil=tersimpan"):
        kode, isi, _h = _get(server, jalur, cookie)
        assert kode == 404 and isi == asing, jalur
    kode, _isi, _h = _post(server, RUTE + "/tidak_ada_abc", cookie, {"token": "x", "link": LINK_A, "aksi": "simpan"})
    assert kode == 404 and _jumlah_baris(server) == 0


def test_basic_admin_hanya_membaca_dan_tidak_bisa_menulis(server):
    jenis, _ = _pasangan()
    jalur = "%s/%s" % (RUTE, jenis.template_id)

    kode, isi, _h = minta_mentah(server, jalur, AKUN_ADMIN)
    kode_post, _i, _h2 = minta_mentah(server, jalur, AKUN_ADMIN, {"token": "x", "link": LINK_A, "aksi": "simpan"})

    assert kode == 200 and "<form" not in isi.split("Video cara")[-1].split("id=\"form-video\"")[0] and pages.COPY_TANPA_SESI in isi
    assert kode_post == 403 and _jumlah_baris(server) == 0


# --- daftar -------------------------------------------------------------------------------------

def test_daftar_memuat_tab_per_bank_ringkasan_dan_kolom(server):
    cookie = _cookie_admin(server)

    kode, isi, kepala = _get(server, RUTE, cookie)

    assert kode == 200
    for kolom in ("Jenis soal", "Video", "Dipakai juga di"):
        assert "<th>%s</th>" % kolom in isi
    assert re.search(r"<strong>0 dari \d+ ada</strong>", isi)
    assert "SASMO kelas 2" in isi and "OSN-K" in isi and isi.count("Tempel link") >= 20
    assert "frame-src" not in kepala["Content-Security-Policy"]
    assert _jumlah_baris(server) == 0


def test_daftar_menghitung_n_dari_m_dan_menandai_ubah_serta_pemakai_sama(server):
    cookie = _cookie_admin(server)
    jenis, kerabat = _pasangan()
    with server.buka() as kon:
        lomba_video.simpan(kon, {jenis.template_id: ID_A, kerabat[0].template_id: ID_A}, "admin-uji", "2026-12-17 10:00:00")

    kode, isi, _h = _get(server, "%s?bank=%s" % (RUTE, jenis.bank_id), cookie)

    total = len(pages.jenis_bank(pages.semua_jenis(), jenis.bank_id))
    assert kode == 200 and "<strong>1 dari %d ada</strong>" % total in isi
    baris = re.search(r"<tr><td data-l=\"Jenis soal\">(?:(?!</tr>).)*%s\"(?:(?!</tr>).)*</tr>" % jenis.template_id, isi, re.S)
    assert baris and "Ada video" in baris.group(0) and "Ubah" in baris.group(0)
    assert pages.nama_bank_pendek(kerabat[0].bank_id) in baris.group(0)


def test_daftar_kode_hasil_tampil_sebagai_pesan(server):
    kode, isi, _h = _get(server, RUTE + "?hasil=tersimpan", _cookie_admin(server))

    assert kode == 200 and pages.COPY_HASIL["tersimpan"] in isi


# --- form: tampil, coba, simpan -----------------------------------------------------------------

def test_form_memuat_link_pakai_di_dan_tiga_tombol_dengan_csp(server):
    jenis, kerabat = _pasangan()

    isi, kepala = _form(server, _cookie_admin(server), jenis.template_id)

    assert 'placeholder="https://youtu.be/... atau https://video.jagomat.id/..."' in isi
    assert "Pakai di" in isi and "Simpan" in isi
    assert "Coba putar dulu" in isi and "Hapus video" not in isi
    for k in kerabat:
        assert 'name="pakai" value="%s"' % k.template_id in isi
    assert "checked" not in re.search(r"<fieldset.*?</fieldset>", isi, re.S).group(0).split("disabled")[1]
    assert "frame-src" not in kepala["Content-Security-Policy"] and LVP.AWAL_TOMBOL_VIDEO not in isi


def test_coba_putar_tidak_menulis_menampilkan_pemutar_dan_menjaga_isian(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()

    kode, isi, kepala = _simpan(server, cookie, jenis.template_id, LINK_A, [kerabat[0].template_id], aksi="coba")

    assert kode == 200 and "Belum disimpan" in isi and f'data-video-id="{ID_A}"' in isi
    assert 'value="%s"' % html.escape(LINK_A) in isi and 'value="%s" checked' % kerabat[0].template_id in isi
    csp = kepala["Content-Security-Policy"]
    assert csp.count("frame-src https://www.youtube-nocookie.com;") == 1
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())
    assert LVP.ISI_SKRIP_VIDEO in isi
    assert _jumlah_baris(server) == 0


def test_simpan_satu_jenis_lalu_pesan_dan_video_dipakai_di_sisi_anak(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()

    kode, _isi, kepala = _simpan(server, cookie, jenis.template_id, LINK_A)

    assert kode == 303
    assert kepala["Location"] == "%s?bank=%s&hasil=tersimpan" % (RUTE, jenis.bank_id)
    assert _peta(server) == {jenis.template_id: ID_A}
    kode, isi, _h = _get(server, kepala["Location"], cookie)
    assert kode == 200 and pages.COPY_HASIL["tersimpan"] in isi


def test_simpan_beberapa_jenis_sekaligus_dengan_pakai_di(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    pilih = [k.template_id for k in kerabat[:2]]

    kode, _i, _h = _simpan(server, cookie, jenis.template_id, LINK_B, pilih)

    assert kode == 303
    assert _peta(server) == {t: ID_B for t in (jenis.template_id, *pilih)}
    assert _jumlah_baris(server) == 1 + len(pilih)


def test_kerabat_tak_dicentang_tidak_diubah_dan_yang_sudah_sama_tercentang(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    with server.buka() as kon:
        lomba_video.simpan(kon, {kerabat[0].template_id: ID_A}, "admin-uji", "2026-12-17 10:00:00")

    _simpan(server, cookie, jenis.template_id, LINK_B)

    assert _peta(server) == {kerabat[0].template_id: ID_A, jenis.template_id: ID_B}
    isi, _ = _form(server, cookie, jenis.template_id)
    assert 'value="%s" checked' % kerabat[0].template_id not in isi    # video berbeda: tidak tercentang bawaan


def test_menyimpan_ulang_link_sama_tidak_menambah_baris(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    _simpan(server, cookie, jenis.template_id, LINK_A)

    kode, _i, _h = _simpan(server, cookie, jenis.template_id, LINK_A)

    assert kode == 303 and _jumlah_baris(server) == 1


def test_link_tidak_sah_form_dikirim_ulang_dengan_pesan_dan_isian_utuh_tanpa_tulis(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    buruk = "https://contoh.invalid/watch?v=" + ID_A

    kode, isi, _h = _simpan(server, cookie, jenis.template_id, buruk, [kerabat[0].template_id])

    assert kode == 400 and lomba_video.COPY_LINK_HOST in html.unescape(isi)
    assert 'value="%s"' % html.escape(buruk) in isi and 'value="%s" checked' % kerabat[0].template_id in isi
    assert "Tidak ada yang diubah" in isi and _jumlah_baris(server) == 0


def test_link_kosong_ditolak_bukan_dianggap_cabut(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    _simpan(server, cookie, jenis.template_id, LINK_A)

    kode, isi, _h = _simpan(server, cookie, jenis.template_id, "   ")

    assert kode == 400 and lomba_video.COPY_LINK_KOSONG in html.unescape(isi) and _peta(server) == {jenis.template_id: ID_A}


def test_pakai_di_di_luar_kerabat_ditolak_tanpa_tulis(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    asing = [j for j in pages.semua_jenis() if j.template_id != jenis.template_id and j not in kerabat
             and j.bank_id != jenis.bank_id][0]

    for pakai in ([asing.template_id], [kerabat[0].template_id, asing.template_id], ["bukan_template"],
                  [jenis.template_id]):
        kode, isi, _h = _simpan(server, cookie, jenis.template_id, LINK_A, pakai)
        assert kode == 400, pakai

    assert _jumlah_baris(server) == 0


# --- hapus ---------------------------------------------------------------------------------------

def test_hapus_mencabut_jenis_ini_dan_pemakai_video_sama_dengan_konfirmasi_yang_menyebut_jumlah(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    _simpan(server, cookie, jenis.template_id, LINK_A, [kerabat[0].template_id])
    with server.buka() as kon:
        lomba_video.simpan(kon, {kerabat[-1].template_id: ID_B}, "admin-uji", "2026-12-17 10:00:00")
    isi, _ = _form(server, cookie, jenis.template_id)
    jalur = "%s/%s" % (RUTE, jenis.template_id)
    assert 'data-konfirmasi="%s"' % html.escape(pages.teks_konfirmasi_hapus(2)) in isi

    kode, _i, kepala = _post(server, jalur, cookie, {"token": _token(isi, jalur, 'value="hapus"'), "aksi": "hapus"})

    assert kode == 303 and kepala["Location"].endswith("hasil=dihapus")
    assert len(kerabat) >= 2 and kerabat[-1].template_id != kerabat[0].template_id
    assert _peta(server) == {kerabat[-1].template_id: ID_B}


def test_tombol_hapus_hanya_ada_bila_jenis_punya_video(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    assert "Hapus video" not in _form(server, cookie, jenis.template_id)[0]

    _simpan(server, cookie, jenis.template_id, LINK_A)

    isi, kepala = _form(server, cookie, jenis.template_id)
    assert "Hapus video" in isi and f'data-video-id="{ID_A}"' in isi and LVP.AWAL_TOMBOL_VIDEO in isi
    assert "frame-src https://www.youtube-nocookie.com;" in kepala["Content-Security-Policy"]
    assert_skrip_inline_berhash({"Content-Security-Policy": kepala["Content-Security-Policy"]}, isi.encode())


# --- token, asal, bentuk ------------------------------------------------------------------------

def test_tanpa_token_token_rusak_dan_token_aksi_lain_ditolak_403_tanpa_tulis(server):
    cookie, (jenis, kerabat) = _cookie_admin(server), _pasangan()
    isi_lain, _ = _form(server, cookie, kerabat[0].template_id)
    jalur_lain = "%s/%s" % (RUTE, kerabat[0].template_id)
    token_jenis_lain = _token(isi_lain, jalur_lain, 'value="simpan"')

    for token in ("", "1.deadbeef", token_jenis_lain):
        kode, _i, _h = _simpan(server, cookie, jenis.template_id, LINK_A, token=token)
        assert kode == 403, token
    data = {"link": LINK_A, "aksi": "simpan"}
    assert _post(server, "%s/%s" % (RUTE, jenis.template_id), cookie, data)[0] == 403
    assert _jumlah_baris(server) == 0


def test_token_simpan_tidak_bisa_dipakai_untuk_hapus(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    _simpan(server, cookie, jenis.template_id, LINK_A)
    isi, _ = _form(server, cookie, jenis.template_id)
    jalur = "%s/%s" % (RUTE, jenis.template_id)

    kode, _i, _h = _post(server, jalur, cookie, {"token": _token(isi, jalur, 'value="simpan"'), "aksi": "hapus"})

    assert kode == 403 and _peta(server) == {jenis.template_id: ID_A}


def test_aksi_asing_lintas_situs_dan_isian_ganda_ditolak_tanpa_tulis(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    jalur = "%s/%s" % (RUTE, jenis.template_id)
    isi, _ = _form(server, cookie, jenis.template_id)
    token = _token(isi, jalur, 'value="simpan"')

    assert _post(server, jalur, cookie, {"token": token, "link": LINK_A, "aksi": "ngawur"})[0] == 400
    assert _post(server, jalur, cookie, {"token": token, "link": LINK_A})[0] == 400
    assert _post(server, jalur, cookie, {"token": token, "link": [LINK_A, LINK_B], "aksi": "simpan"})[0] == 400
    assert _post(server, jalur, cookie, {"token": token, "link": LINK_A, "aksi": "simpan"},
                 {"Origin": "https://jahat.invalid"})[0] == 403
    assert _post(server, jalur, cookie, {"token": token, "link": LINK_A, "aksi": "simpan"},
                 {"Sec-Fetch-Site": "cross-site"})[0] == 403
    assert _jumlah_baris(server) == 0


def test_post_ke_daftar_tanpa_jenis_404_dan_basic_tanpa_efek(server):
    cookie = _cookie_admin(server)

    assert _post(server, RUTE, cookie, {"aksi": "simpan"})[0] == 404
    assert _jumlah_baris(server) == 0


def test_ukuran_isian_berlebih_ditolak(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    jalur = "%s/%s" % (RUTE, jenis.template_id)

    kode, _i, _h = _post(server, jalur, cookie, {"token": "x", "link": "a" * 40000, "aksi": "simpan"})

    assert kode in (400, 403, 413) and _jumlah_baris(server) == 0


def test_galat_baca_tabel_rusak_daftar_503_bukan_500(server):
    cookie = _cookie_admin(server)
    with server.buka() as kon:
        kon.execute("CREATE TABLE lomba_video (x INTEGER)")

    kode, _isi, _h = _get(server, RUTE, cookie)

    assert kode == 503


# --- cari jenis soal -----------------------------------------------------------------------------

POLA_TAB_BANK = re.compile(r'<div class="admin-tab-baris" role="group" aria-label="Bank soal">.*?</div>', re.S)


def _cari(server, cookie, kueri, bank="sasmo_p2"):
    kode, isi, _h = _get(server, "%s?%s" % (RUTE, urlencode({"bank": bank, "cari": kueri})), cookie)
    assert kode == 200, kueri
    return isi


def _baris_jenis(isi: str) -> list:
    return re.findall(r'href="%s/([a-z0-9_]+)"' % RUTE, isi)


def test_form_cari_di_atas_tab_bank_membawa_bank_aktif(server):
    kode, isi, _h = _get(server, RUTE + "?bank=sasmo_p3", _cookie_admin(server))

    form = re.search(r'<form method="get" action="%s" class="admin-form-cari">.*?</form>' % RUTE, isi, re.S)
    assert kode == 200 and form
    assert "Cari jenis soal" in form.group(0) and '<input type="hidden" name="bank" value="sasmo_p3">' in form.group(0)
    assert 'type="search" name="cari" value="" maxlength="%d"' % pages.MAKS_PANJANG_CARI in form.group(0)
    assert 'placeholder="Nomor, judul video, atau kode jenis"' in form.group(0) and ">Cari</button>" in form.group(0)
    assert form.start() < POLA_TAB_BANK.search(isi).start()


def test_daftar_biasa_menyebut_nomor_dan_judul_video_hanya_bila_ada(server):
    cookie = _cookie_admin(server)

    sasmo = _get(server, RUTE + "?bank=sasmo_p3", cookie)[1]
    osn = _get(server, RUTE + "?bank=osn_k", cookie)[1]
    level = _get(server, RUTE + "?bank=lomba_level_1", cookie)[1]

    assert 'Video 36 · Sepeda dan becak</small><br><small class="admin-meta">' in sasmo
    assert 'Video 287 · Jabat tangan</small><br><small class="admin-meta">' in osn
    assert re.search(r"Video \d+ ·", level) is None


def test_cari_nomor_menemukan_video_di_bank_lain(server):
    isi = _cari(server, _cookie_admin(server), "36")

    assert _baris_jenis(isi) == ["sasmo_p3_ayam_kelinci", "sasmo_p4_ayam_kelinci"]
    assert isi.count("Video 36 · Sepeda dan becak") == 2
    assert "SASMO kelas 3 · " in isi and "SASMO kelas 4 · " in isi
    assert "2 jenis soal untuk “36”" in isi and "dari" not in re.search(r"<strong>.*?</strong>", isi).group(0)
    assert "aria-current" not in POLA_TAB_BANK.search(isi).group(0)
    assert 'href="%s?bank=sasmo_p2">Hapus pencarian</a>' % RUTE in isi and 'name="cari" value="36"' in isi


@pytest.mark.parametrize("kueri", [
    "Sepeda dan becak", "Sepeda dan Becak, 36 Roda: Berapa Becaknya? | Kelas 3-4 SD", "ayam_kelinci",
    "Ayam dan kelinci", "36. Sepeda dan becak (`ayam_kelinci`)",
])
def test_cari_lewat_judul_youtube_kode_dan_nama_jenis(server, kueri):
    assert "sasmo_p3_ayam_kelinci" in _baris_jenis(_cari(server, _cookie_admin(server), kueri))


@pytest.mark.parametrize("kueri, template_id", [
    ("Cara Menghitung Diskon 25% dari Rp40.000", "sasmo_p5_persen_cerita"),
    ("Trik Jumlah Pecahan Berantai: 1/(1x2) + 1/(2x3) + ...", "sasmo_p6_teleskopik"),
])
def test_cari_judul_bertanda_persen_dan_tambah_lewat_url(server, kueri, template_id):
    assert template_id in _baris_jenis(_cari(server, _cookie_admin(server), kueri))


def test_cari_tanpa_hasil_menyarankan_nomor_video_dan_meloloskan_html(server):
    jahat = '"><script>zzz</script>'

    isi = _cari(server, _cookie_admin(server), jahat)

    assert jahat not in isi and "<script>zzz" not in isi
    assert 'value="%s"' % html.escape(jahat) in isi and "“%s”" % html.escape(jahat) in isi
    assert "nomor video" in isi and "<table" not in isi and "Hapus pencarian" in isi


def test_cari_dengan_hasil_meloloskan_html_di_kalimat(server):
    isi = _cari(server, _cookie_admin(server), "<becak>")

    assert "<becak>" not in isi and "untuk “&lt;becak&gt;”" in isi and _baris_jenis(isi)


@pytest.mark.parametrize("kueri", ["", "   ", "?!.", "| Kelas 3-4 SD"])
def test_cari_kosong_sama_dengan_daftar_biasa(server, kueri):
    isi = _cari(server, _cookie_admin(server), kueri)

    total = len(pages.jenis_bank(pages.semua_jenis(), "sasmo_p2"))
    assert "<strong>0 dari %d ada</strong>" % total in isi and "Hapus pencarian" not in isi
    assert 'aria-current="page"' in POLA_TAB_BANK.search(isi).group(0)


def test_cari_terlalu_panjang_dipotong(server):
    isi = _cari(server, _cookie_admin(server), "z" * 200)

    assert 'value="%s"' % ("z" * pages.MAKS_PANJANG_CARI) in isi and "z" * (pages.MAKS_PANJANG_CARI + 1) not in isi


def test_cari_tidak_menulis_dan_gerbang_tetap_404(server):
    cookie, guru = _cookie_admin(server), _cookie_guru(server)
    asing = _get(server, "/admin/lomba/rute-tidak-ada", cookie)[1]

    _cari(server, cookie, "becak")
    for jalur, pemakai in ((RUTE + "?cari=becak&x=1", cookie), (RUTE + "?cari=a&cari=b", cookie)):
        kode, isi, _h = _get(server, jalur, pemakai)
        assert kode == 404 and isi == asing, jalur
    asing_guru = _get(server, "/admin/lomba/rute-tidak-ada", guru)[1]
    for pemakai in (guru, ""):
        kode, isi, _h = _get(server, RUTE + "?cari=becak", pemakai)
        assert kode == 404 and isi == asing_guru
    assert _jumlah_baris(server) == 0


def test_cari_dengan_sakelar_sasmo_mati_tetap_200(server, monkeypatch):
    cookie = _cookie_admin(server)
    monkeypatch.delenv("OSN_LOMBA_SASMO")

    kode, isi, _h = _get(server, RUTE + "?cari=36", cookie)

    assert kode == 200 and "nomor video" in isi and not _baris_jenis(isi)


def test_form_menyebut_nomor_video_bila_ada(server):
    cookie = _cookie_admin(server)
    level = pages.jenis_bank(pages.semua_jenis(), "lomba_level_1")[0]

    ada, _ = _form(server, cookie, "sasmo_p3_ayam_kelinci")
    tanpa, _ = _form(server, cookie, level.template_id)

    assert re.search(r'<p class="admin-meta">SASMO kelas 3 · [^<]* · Video 36 · Sepeda dan becak</p>', ada)
    assert re.search(r"Video \d+ ·", tanpa) is None


# --- aturan serumpun dan ringkasan (murni) -------------------------------------------------------

def test_kunci_serumpun_sasmo_lintas_kelas_dan_pasangan_osn():
    assert pages.kunci_serumpun("sasmo_p2_selisih") == pages.kunci_serumpun("sasmo_p5_selisih") == "sasmo:selisih"
    assert pages.kunci_serumpun("osn_pecahan") == pages.kunci_serumpun("osn_pecahan_isian")
    assert pages.kunci_serumpun("osn_pecahan") != pages.kunci_serumpun("osn_lain")
    assert pages.kunci_serumpun("bil_uji") == "id:bil_uji"


def test_kerabat_hanya_bank_lain_tidak_pernah_jenis_itu_sendiri_atau_satu_bank():
    semua = pages.semua_jenis()
    for jenis in semua:
        for k in pages.kerabat(jenis, semua):
            assert k.bank_id != jenis.bank_id and k.template_id != jenis.template_id


def test_semua_jenis_mencakup_setiap_template_bank_tanpa_duplikat():
    semua = pages.semua_jenis()

    assert {j.template_id for j in semua} == lomba_video.template_dikenal()
    assert len({j.template_id for j in semua}) == len(semua)


def test_ringkasan_menghitung_hanya_jenis_ber_video_sah():
    semua = pages.jenis_bank(pages.semua_jenis(), "sasmo_p2")
    peta = {semua[0].template_id: ID_A, semua[1].template_id: "", "tak_ada": ID_A}

    assert pages.ringkasan(semua, peta) == (1, len(semua))


def test_nama_bank_pendek_ringkas_dan_aman_untuk_bank_asing():
    assert pages.nama_bank_pendek("sasmo_p3") == "SASMO kelas 3"
    assert pages.nama_bank_pendek("osn_k") == "OSN-K" and pages.nama_bank_pendek("lomba_level_1") == "Lomba Level 1"
    assert pages.nama_bank_pendek("bank_asing") == "bank_asing"


def test_halaman_form_meloloskan_html_dari_link_dan_nama():
    semua = pages.semua_jenis()
    isi = pages.halaman_form(semua[0], semua, {}, {"simpan": "t1", "hapus": "t2"}, link='"><script>x</script>')

    assert "<script>x</script>" not in isi and "&lt;script&gt;x&lt;/script&gt;" in isi


# --- video sendiri ------------------------------------------------------------------------------

ID_S = "jgm.041.v01"
LINK_S = "https://video.jagomat.id/041-v01.mp4"
MEDIA = "media-src https://video.jagomat.id;"


def test_coba_dan_simpan_video_sendiri_lalu_form_menampilkan_alamat_berkas(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()

    kode, isi, kepala = _simpan(server, cookie, jenis.template_id, LINK_S, aksi="coba")

    csp = kepala["Content-Security-Policy"]
    assert kode == 200 and f'data-video-id="{ID_S}"' in isi and _jumlah_baris(server) == 0
    assert csp.count(MEDIA) == 1 and "frame-src" not in csp
    assert_skrip_inline_berhash({"Content-Security-Policy": csp}, isi.encode())

    assert _simpan(server, cookie, jenis.template_id, LINK_S)[0] == 303 and _peta(server) == {jenis.template_id: ID_S}

    isi, kepala = _form(server, cookie, jenis.template_id)
    csp = kepala["Content-Security-Policy"]
    assert 'name="link" value="%s"' % LINK_S in isi and f'data-video-id="{ID_S}"' in isi
    assert "youtu.be/jgm" not in isi
    assert csp.count(MEDIA) == 1 and "frame-src" not in csp


def test_link_video_sendiri_tak_sah_ditolak_dengan_pesan_video_tanpa_tulis(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()

    kode, isi, kepala = _simpan(server, cookie, jenis.template_id, LINK_S.replace("https", "http"))

    assert kode == 400 and lomba_video.COPY_LINK_VIDEO in html.unescape(isi) and _jumlah_baris(server) == 0
    assert "media-src" not in kepala["Content-Security-Policy"]


def test_teks_admin_menyebut_youtube_dan_video_jagomat(server):
    cookie, (jenis, _) = _cookie_admin(server), _pasangan()
    daftar = html.unescape(_get(server, RUTE, cookie)[1])
    form = html.unescape(_form(server, cookie, jenis.template_id)[0])

    for teks in (pages.COPY_KETERANGAN, pages.COPY_PLACEHOLDER, pages.COPY_LINK_KET, pages.teks_konfirmasi_hapus(1)):
        assert "YouTube" in teks or "youtu.be" in teks
        assert "video.jagomat.id" in teks
    assert pages.COPY_KETERANGAN in daftar and pages.COPY_LINK == "Link video" and pages.COPY_LINK in form

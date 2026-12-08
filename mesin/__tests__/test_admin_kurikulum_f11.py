"""F11 — Papan Kurikulum per kelas, pemetaan CP/cetakan N+1, Pratinjau soal, dan Cetakan halaman sendiri.

Yang dibekukan dan diuji di sini: hanya bab kelas terpilih yang dirender; form CP dan cetakan merender
N+1 baris (terisi + satu baris kosong) dengan sisa slot sebagai hidden kosong; form dari tata letak baru
diterima handler lama dan menyimpan isi yang sama dengan form tata letak lama; rute lama tetap 200;
non-admin 404 identik. Data SINTETIS di tmp_path.
"""
from __future__ import annotations

import re
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_kurikulum_cetakan_pages as cetakan_ui  # noqa: E402
import admin_kurikulum_cp_pages as cp_ui  # noqa: E402
import cetakan_store as store  # noqa: E402
import kurikulum_cp as cp  # noqa: E402
import kurikulum_kelas as kk  # noqa: E402
import kurikulum_override as override  # noqa: E402
from test_admin_http_c import (  # noqa: E402,F401
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,
)

RUTE = "/admin/kurikulum"
RUTE_BUAT = "/admin/kurikulum/buat"
RUTE_CETAKAN = "/admin/kurikulum/cetakan"
RUTE_CP = "/admin/kurikulum/cp"
RUTE_CP_DETAIL = "/admin/kurikulum/cp-detail"
TAK_ADA = "/admin/tidak-ada"
GRUP = ("bilangan-dasar", "membandingkan")
GRUP_LAIN = ("matematika-awal", "bilang_benda_awal")
GRUP_BAWAAN = (("A.bilangan.1", "sebagian"), ("A.bilangan.3", "sebagian"))
TAMBAHAN = ("A.bilangan.2", "penuh")
POLA_FORM = re.compile(r'<form\b[^>]*action="(/admin/kurikulum/(?:cp|cetakan/[^"]*))"[^>]*>(.*?)</form>', re.S)
POLA_SELECT = re.compile(r'<select name="((?:butir|cocok)_\d+)">(.*?)</select>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)">')
POLA_TEKS = re.compile(r'<input type="text" name="(\w+)" value="([^"]*)"')
POLA_TERPILIH = re.compile(r'<option value="([^"]*)" selected>')


@pytest.fixture(autouse=True)
def _db_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(override.ENV_BERKAS_DB, str(tmp_path / "kurikulum-f11.db"))
    monkeypatch.setenv(store.ENV_BERKAS_DB, str(tmp_path / "cetakan-f11.db"))
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")
    override.bersihkan_cache()
    store.bersihkan_cache()
    yield
    override.bersihkan_cache()
    store.bersihkan_cache()


def _admin(server):
    return _login(server, "Admin-C", SANDI_ADMIN)


def _isi(server, jalur, cookie=None):
    kode, isi, _tajuk = _minta(server, jalur, cookie=cookie)
    assert kode == 200
    return isi


def _post(server, jalur, data, cookie):
    return _minta(server, jalur, raw=urllib.parse.urlencode(data).encode(), cookie=cookie,
                  headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def _blok_form(isi, action):
    """Blok form pertama dengan action itu (halaman sudah dipotong ke <main> oleh pemanggil)."""
    for aksi, blok in POLA_FORM.findall(isi):
        if aksi == action:
            return blok
    raise AssertionError("form %s tidak ada" % action)


def _data_form(blok):
    """Field form seperti peramban mengirimnya: hidden + opsi terpilih tiap select."""
    data = {nama: nilai for nama, nilai in POLA_HIDDEN.findall(blok) + POLA_TEKS.findall(blok)}
    for nama, opsi in POLA_SELECT.findall(blok):
        terpilih = POLA_TERPILIH.search(opsi)
        data[nama] = terpilih.group(1) if terpilih else re.search(r'value="([^"]*)"', opsi).group(1)
    return data


def _form_grup(isi, kode):
    """Blok form CP untuk grup `kode`: form pertama setelah judul grup itu di dalam <details>."""
    pos = isi.index("<code>%s</code></p>" % kode)
    mulai = isi.index('<form class="admin-form-bagian" method="post" action="%s">' % RUTE_CP, pos)
    akhir = isi.index("</form>", mulai)
    return isi[mulai:akhir]


def _item(kunci=GRUP):
    override.bersihkan_cache()
    return next(i for i in override.daftar_cp() if (i.topik_id, i.grup_kode) == kunci)


# --- tab kelas -------------------------------------------------------------------------------

def test_tab_kelas_hanya_merender_bab_kelas_itu(server):
    admin = _admin(server)
    kelas1 = _isi(server, RUTE, admin)
    assert 'id="kelas-1"' in kelas1 and 'id="kelas-2"' not in kelas1
    assert kk.KELAS[0].bab[0].judul in kelas1
    assert kk.KELAS[1].bab[0].judul not in kelas1
    kelas2 = _isi(server, RUTE + "?kelas=2", admin)
    assert 'id="kelas-2"' in kelas2 and 'id="kelas-1"' not in kelas2
    assert kk.KELAS[1].bab[0].judul in kelas2 and kk.KELAS[0].bab[-1].judul not in kelas2
    assert len(re.findall(r'class="kur-tab" role="tab"', kelas2)) == 6


def test_kelas_tak_sah_404_dan_nonadmin_404_identik(server):
    acuan = _minta(server, TAK_ADA)[:2]
    for jalur in (RUTE, RUTE + "?kelas=3", RUTE + "?kelas=0", RUTE + "?kelas=9"):
        assert _minta(server, jalur)[:2] == acuan
        assert _minta(server, jalur, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2] == acuan
    assert acuan[0] == 404


def test_rute_lama_tetap_menjawab_dan_jejak_baru(server):
    admin = _admin(server)
    for jalur in (RUTE, RUTE_BUAT + "?kelas=3&bab=1&jumlah=5&seed=7",
                  RUTE_CETAKAN + "?kelas=3&bab=1", RUTE_CETAKAN + "/baru?kelas=3&bab=1",
                  RUTE_CP + "?grup=bilangan-dasar%2Fmembandingkan", RUTE_CP_DETAIL):
        assert _minta(server, jalur, cookie=admin)[0] == 200, jalur
    pratinjau = _isi(server, RUTE_BUAT + "?kelas=3&bab=1&seed=7", admin)
    assert "Pratinjau soal" in pratinjau and "admin-jejak" in pratinjau
    assert "Buat soal" not in pratinjau
    cetakan = _isi(server, RUTE_CETAKAN + "?kelas=3&bab=1", admin)
    assert '<a href="%s">Kurikulum</a> \u203a Cetakan' % RUTE in cetakan


# --- N+1 -------------------------------------------------------------------------------------

def test_pemetaan_cp_di_papan_memakai_n_plus_satu_baris(server):
    admin = _admin(server)
    isi = _isi(server, RUTE, admin).split('<main id="konten-admin"', 1)[1]
    blok = _form_grup(isi, "membandingkan")
    assert isi.count("+ Tambah butir") >= 1
    assert len(POLA_SELECT.findall(blok)) == 2 * (len(GRUP_BAWAAN) + 1)  # tiap baris: butir + cocok
    assert blok.count('<input type="hidden" name="butir_') == override.MAKS_PASANGAN_CP - (len(GRUP_BAWAAN) + 1)
    data = _data_form(blok)
    assert (data["butir_1"], data["cocok_1"]) == GRUP_BAWAAN[0]
    assert data["butir_3"] == ""
    # Semua slot tetap terkirim, jadi handler lama yang mewajibkan 24 field tetap menerima.
    assert set("butir_%d" % n for n in range(1, override.MAKS_PASANGAN_CP + 1)) <= set(data)


def test_form_cetakan_baru_dan_ubah_memakai_n_plus_satu_baris(server):
    admin = _admin(server)
    baru = _isi(server, RUTE_CETAKAN + "/baru?kelas=3&bab=1", admin).split('<main id="konten-admin"', 1)[1]
    blok = _blok_form(baru, cetakan_ui.RUTE_BARU)
    assert len(re.findall(r'<li data-baris="variabel">', blok)) == 1  # hanya N+1 baris tampil tanpa skrip
    assert len(re.findall(r'<li data-baris="variabel" hidden>', blok)) == 3
    assert len(re.findall(r'name="var_\d+_nama"', blok)) == 4  # semua baris tetap terkirim
    assert len(re.findall(r'<li data-baris="syarat" hidden>', blok)) == 4
    assert len(re.findall(r'name="syarat_\d+"', blok)) == 5
    assert "+ Tambah variabel" in blok and "+ Tambah syarat" in blok

    isi = {
        "kelas": 3, "bab": 1, "judul": "Draf N+1", "teks": "{nama} punya {a} kelereng. Ia diberi {b} lagi.",
        "variabel": {"a": [10, 50], "b": [1, 40]}, "nama": True, "syarat": ["a + b <= 99"], "kunci": "a + b",
        "pembahasan": "{a} + {b} = {kunci}"}
    item = store.buat_draf(isi, sumber="manual", actor_id="admin-sintetis")
    periksa = _isi(server, cetakan_ui.url_periksa(item.id), admin).split('<main id="konten-admin"', 1)[1]
    ubah = _blok_form(periksa, cetakan_ui.RUTE_UBAH)
    assert len(re.findall(r'<li data-baris="variabel">', ubah)) == 3  # 2 terisi + 1 kosong tampil
    assert len(re.findall(r'<li data-baris="variabel" hidden>', ubah)) == 1
    assert len(re.findall(r'name="var_\d+_nama"', ubah)) == 4  # tetap terkirim semua
    assert len(re.findall(r'<li data-baris="syarat">', ubah)) == 1  # syarat 2 kosong tampil
    assert len(re.findall(r'<li data-baris="syarat" hidden>', ubah)) == 3
    assert len(re.findall(r'name="syarat_\d+"', ubah)) == 5  # semua tetap terkirim


# --- submit dari tata letak baru -------------------------------------------------------------

def test_submit_cp_dari_papan_sama_dengan_submit_dari_halaman_lama(server):
    admin = _admin(server)
    papan = _isi(server, RUTE, admin).split('<main id="konten-admin"', 1)[1]
    data = _data_form(_form_grup(papan, "membandingkan"))
    data["butir_3"], data["cocok_3"] = TAMBAHAN
    kode, isi, tajuk = _post(server, RUTE_CP, {**data, "reauth": SANDI_ADMIN}, admin)
    assert (kode, isi) == (303, "")
    assert tajuk["Location"].endswith("hasil=tersimpan")
    dari_papan = _item().efektif
    assert len(dari_papan) == len(GRUP_BAWAAN) + 1 and set(dari_papan) == set(GRUP_BAWAAN) | {TAMBAHAN}

    # Ulangi isian yang sama dari tata letak lama (halaman ubah CP) di DB segar.
    jalur_db = override._path_db(None)
    if jalur_db.exists():
        jalur_db.unlink()
    override.bersihkan_cache()
    lama = _isi(server, "%s?grup=bilangan-dasar%%2Fmembandingkan" % RUTE_CP, admin)
    lama = lama.split('<main id="konten-admin"', 1)[1]
    data_lama = _data_form(_blok_form(lama, RUTE_CP))
    data_lama["butir_3"], data_lama["cocok_3"] = TAMBAHAN
    assert _post(server, RUTE_CP, {**data_lama, "reauth": SANDI_ADMIN}, admin)[0] == 303
    assert _item().efektif == dari_papan


def test_submit_cetakan_dari_form_n_plus_satu_diterima_handler_lama(server):
    admin = _admin(server)
    baru = _isi(server, RUTE_CETAKAN + "/baru?kelas=3&bab=1", admin).split('<main id="konten-admin"', 1)[1]
    data = _data_form(_blok_form(baru, cetakan_ui.RUTE_BARU))
    data.update(judul="Dari form N+1", teks="{nama} punya {a} kelereng. Ia diberi {b} lagi.",
                kunci="a + b", pembahasan="{a} + {b} = {kunci}", nama="ya",
                var_1_nama="a", var_1_min="10", var_1_max="50",
                var_2_nama="b", var_2_min="1", var_2_max="40",
                syarat_1="a + b <= 99", reauth=SANDI_ADMIN)
    kode, _isi_post, tajuk = _post(server, cetakan_ui.RUTE_BARU, data, admin)
    assert kode == 303 and tajuk["Location"].endswith("hasil=dibuat")
    item = store.ambil(1)
    assert item is not None and item.cetakan.judul == "Dari form N+1"
    assert item.cetakan.variabel == (("a", 10, 50), ("b", 1, 40))
    assert item.cetakan.syarat == ("a + b <= 99",) and item.cetakan.kunci == "a + b"


def test_form_cp_di_papan_membawa_token_dan_sandi_tetap_diminta(server):
    admin = _admin(server)
    papan = _isi(server, RUTE, admin).split('<main id="konten-admin"', 1)[1]
    blok = _form_grup(papan, "membandingkan")
    assert 'name="csrf"' in blok and 'name="tinjauan"' in blok and 'name="reauth"' in blok
    data = _data_form(blok)
    data["butir_3"], data["cocok_3"] = TAMBAHAN
    assert _post(server, RUTE_CP, {**data, "reauth": "salah-sandi"}, admin)[0] == 403
    assert _item().revisi == 0 and not override._path_db(None).exists()


def test_kepala_tidak_membocorkan_nilai_boolean():
    """Regresi render F11: flag `tutup` pernah tercetak sebagai teks "False"/"True" di kepala halaman."""
    import admin_kurikulum_merdeka_pages as hal
    for semua in ([],):
        isi = hal._kepala(semua, True, 0)
        assert ">False<" not in isi and "False<details" not in isi and "True<details" not in isi

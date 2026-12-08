"""F10 — Lembaga, Topik Cek Kemampuan (label orang tua), dan Profil guru publik.

Yang dibekukan dan diuji di sini: form aksi tetap identik (action, nama field, CSRF,
sandi admin) dengan handler lama; Bubarkan/Hapus berada di zona bahaya; satu-satunya
form di Topik Cek adalah form label; non-admin 404 identik. Data SINTETIS di tmp_path.
"""
from __future__ import annotations

import html
import re
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_store  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import kurikulum_override as override  # noqa: E402
import lembaga_store as lembaga  # noqa: E402
import admin_cek_topik_pages as ui_cek  # noqa: E402
import admin_profil_guru_pages as ui_profil  # noqa: E402
import profil_guru_settings as pg  # noqa: E402
import topik_awam  # noqa: E402
from http_test_kit import SANDI_MURID  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,  # noqa: F401
)

RUTE_LEMBAGA = "/admin/lembaga"
RUTE_TOPIK = "/admin/cek-topik"
RUTE_LABEL = "/admin/kurikulum/label"
RUTE_PROFIL = "/admin/profil-guru"
TAK_ADA = "/admin/tidak-ada"
TOPIK = "aritmetika-dasar"
KELAS_TOPIK = next(k for k in ui_cek.KELAS_CEK if TOPIK in ui_cek.topik_kelas(k))
PENANDA_TOPIK = 'value="%s"' % html.escape(topik_awam.nama(TOPIK))
POLA_FORM = re.compile(r'(<form\b[^>]*>)(.*?)</form>', re.S)
POLA_NAMA = re.compile(r'<(?:input|select|textarea)\b[^>]*\bname="([a-z_]+)"', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="([a-z_]+)" value="([^"]*)"', re.S)
BUAT, ANGGOTA, LEPAS, BUBARKAN = (
    "/admin/lembaga/buat", "/admin/lembaga/anggota", "/admin/lembaga/lepas", "/admin/lembaga/bubarkan")
PROFIL_TAMBAH, PROFIL_UBAH, PROFIL_HAPUS = (
    RUTE_PROFIL + "/tambah", RUTE_PROFIL + "/ubah", RUTE_PROFIL + "/hapus")
ISIAN_PROFIL = dict(nama="Guru Contoh F10", latar="S1 Pendidikan Matematika (contoh)",
                    lama_mengajar="5 tahun (contoh)", urutan="1")


@pytest.fixture(autouse=True)
def _db_kurikulum_tmp(tmp_path, monkeypatch):
    """Label topik memakai DB kurikulum privat; tidak pernah /data nyata."""
    monkeypatch.setenv(override.ENV_BERKAS_DB, str(tmp_path / "kurikulum-f10.db"))
    override.bersihkan_cache()
    yield
    override.bersihkan_cache()


@pytest.fixture()
def admin(server):
    for nama in ("pemilik-f10", "anggota-f10", "calon-f10"):
        auth.tambah_akun(nama, SANDI_ORANG_TUA + nama, "guru")
    with server.buka() as kon:
        lembaga_id = lembaga.buat_lembaga(kon, nama="Les F10", pemilik="pemilik-f10")
        lembaga.tambah_anggota(kon, lembaga_id=lembaga_id, guru="anggota-f10")
        database.tambah_siswa(kon, "Anak Anggota F10", "P3", pemilik="anggota-f10")
        database.tambah_siswa(kon, "Anak Pemilik F10", "P3", pemilik="pemilik-f10")
    server.lembaga_id = lembaga_id
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    return server


# --- alat bantu ---------------------------------------------------------------------------

def _halaman(server, jalur, *, token=None, basic=None):
    kode, isi, _tajuk = _minta(server, jalur, cookie=token or getattr(server, "token", None),
                               auth_basic=basic)
    return kode, isi


def _utama(isi):
    """Isi `<main>` saja: form tema dan keluar di kerangka tidak dihitung sebagai form halaman."""
    return isi.split('<main id="konten-admin"', 1)[1].split("</main>", 1)[0]


def _action(tag):
    return re.search(r'action="([^"]*)"', tag).group(1)


def _form(isi, action, *penanda):
    """(tag pembuka, isi) form pertama di `<main>` yang action-nya `action` dan memuat penanda."""
    for tag, blok in POLA_FORM.findall(_utama(isi)):
        if _action(tag) == action and all(p in blok for p in penanda):
            return tag, blok
    raise AssertionError("form %s %r tidak ada" % (action, penanda))


def _field(action, isi, *penanda):
    _tag, blok = _form(isi, action, *penanda)
    return set(POLA_NAMA.findall(blok)), blok


def _post(server, jalur, data, *, token=None):
    return _minta(server, jalur, raw=urllib.parse.urlencode(data).encode(),
                  cookie=token or server.token,
                  headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


# --- Lembaga: form identik + zona bahaya -------------------------------------------------

def test_form_lembaga_identik_action_field_csrf_dan_sandi(admin):
    kode, isi = _halaman(admin, RUTE_LEMBAGA)
    assert kode == 200
    harap = {
        BUAT: {"csrf", "tinjauan", "nama", "pemilik", "reauth"},
        ANGGOTA: {"csrf", "tinjauan", "lembaga_id", "guru", "reauth"},
        LEPAS: {"csrf", "tinjauan", "lembaga_id", "guru", "reauth"},
        BUBARKAN: {"csrf", "tinjauan", "lembaga_id", "konfirmasi_nama", "reauth"},
    }
    for action, nama in harap.items():
        penanda = ('name="guru" value="anggota-f10"',) if action == LEPAS else ()
        field, blok = _field(action, isi, *penanda)
        assert field == nama, action
        assert 'name="csrf"' in blok and 'name="tinjauan"' in blok
        assert 'type="password" name="reauth" required' in blok
    # Lepas tetap memakai konfirmasi() di baris itu dan menyebut jumlah anak yang TETAP milik gurunya.
    tag_lepas, _lepas = _form(isi, LEPAS, 'name="guru" value="anggota-f10"')
    assert 'data-konfirmasi="Lepas anggota-f10 dari lembaga? 1 anak tetap milik anggota-f10' in tag_lepas


def test_bubarkan_di_zona_bahaya_dan_kartu_menampilkan_jumlah_tanpa_nama_anak(admin):
    _, isi = _halaman(admin, RUTE_LEMBAGA)
    kartu = isi.split('<section class="admin-kartu admin-lembaga">', 1)[1]
    assert "<h2>Les F10</h2>" in kartu
    assert '<span class="admin-pihak-peran">Koordinator</span>' in kartu and "<strong>pemilik-f10</strong>" in kartu
    assert '<span class="admin-pihak-peran">Anggota</span>' in kartu and "<strong>anggota-f10</strong>" in kartu
    assert '<span class="admin-meta">2 guru · 2 anak</span>' in kartu
    assert "Anak Anggota F10" not in isi and "Anak Pemilik F10" not in isi
    # Bubarkan di kotak merah terpisah di luar kartu lembaga, pola ketik nama dipertahankan.
    zona = isi.split('<section class="admin-kartu admin-zona-bahaya" aria-label="Bubarkan Les F10">', 1)[1]
    assert zona.startswith("<h2>Bubarkan Les F10</h2>")
    assert BUBARKAN in zona and 'name="konfirmasi_nama"' in zona and "data-konfirmasi=" in zona
    assert BUBARKAN not in kartu.split("</section>", 1)[0]


def test_buat_lembaga_tersembunyi_sampai_dibuka_lewat_query(admin):
    _, isi = _halaman(admin, RUTE_LEMBAGA)
    assert '<section class="admin-kartu admin-lembaga-buat" id="buat-lembaga" hidden>' in isi
    assert 'action="/admin/lembaga/buat"' in isi  # form tetap ada di markup, hanya tersembunyi
    assert isi.count("+ Buat lembaga") == 1  # satu pintu: tombol kepala
    _kode, terbuka = _halaman(admin, RUTE_LEMBAGA + "?baru=1")
    assert '<section class="admin-kartu admin-lembaga-buat" id="buat-lembaga">' in terbuka
    assert 'href="/admin/lembaga?baru=1"' in isi  # tombol kepala tanpa JavaScript
    assert _halaman(admin, RUTE_LEMBAGA + "?baru=0")[0] == 404
    assert _halaman(admin, RUTE_LEMBAGA + "?x=1")[0] == 404


def test_lembaga_kosong_menampilkan_langkah_berikutnya(server):
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    _, isi = _halaman(server, RUTE_LEMBAGA)
    assert "Belum ada lembaga" in isi
    assert "Buat lembaga supaya guru bisa dikelompokkan" in isi
    assert 'href="/admin/lembaga?baru=1"' in isi
    # Mockup: keadaan kosong punya tombol "+ Buat lembaga" sendiri, selain tombol kepala (dua pintu, satu tujuan).
    assert isi.count("+ Buat lembaga") == 2
    assert 'href="/admin/lembaga?baru=1">+ Buat lembaga</a>' in isi.split("Belum ada lembaga", 1)[1]


# --- Topik Cek: satu-satunya form adalah label --------------------------------------------

def test_form_label_topik_identik_dengan_halaman_ubah_label(admin):
    kode, isi = _halaman(admin, "%s?ubah=%d" % (RUTE_TOPIK, KELAS_TOPIK))
    assert kode == 200
    semua_form = POLA_FORM.findall(_utama(isi))
    assert len(semua_form) == len(ui_cek.topik_kelas(KELAS_TOPIK))  # satu form per topik di kelas terbuka
    assert all(_action(tag) == RUTE_LABEL for tag, _blok in semua_form)
    _tag, blok = _form(isi, RUTE_LABEL, PENANDA_TOPIK)
    field = set(POLA_NAMA.findall(blok))
    assert field == {"csrf", "tinjauan", "label", "reauth"}
    assert 'type="password" name="reauth" required' in blok
    # Nilai awal tidak dikosongkan: Simpan tanpa mengetik ulang tidak menghapus label.
    nilai = re.search(r'<input type="text" name="label" value="([^"]*)"', blok).group(1)
    assert html.unescape(nilai) == topik_awam.nama(TOPIK)
    # Baris kelas yang terbuka tidak menampilkan tautan Ubah label miliknya.
    assert 'href="%s?ubah=%d"' % (RUTE_TOPIK, KELAS_TOPIK) not in isi
    # Form di halaman ubah label penuh memakai action dan field yang sama.
    kode_penuh, penuh = _halaman(admin, "%s?topik=%s" % (RUTE_LABEL, TOPIK))
    assert kode_penuh == 200
    field_penuh, _blok = _field(RUTE_LABEL, penuh)
    assert field_penuh == field


def test_topik_tanpa_query_tidak_punya_form_dan_query_asing_404(admin):
    kode, isi = _halaman(admin, RUTE_TOPIK)
    assert kode == 200 and POLA_FORM.findall(_utama(isi)) == []
    assert 'href="%s?ubah=%d"' % (RUTE_TOPIK, KELAS_TOPIK) in isi and ">Ubah label</a>" in isi
    assert _halaman(admin, RUTE_TOPIK + "?ubah=asing")[0] == 404
    assert _halaman(admin, RUTE_TOPIK + "?x=1")[0] == 404


def test_label_dari_halaman_topik_tersimpan_lewat_handler_lama(admin):
    _, isi = _halaman(admin, "%s?ubah=%d" % (RUTE_TOPIK, KELAS_TOPIK))
    _, blok = _form(isi, RUTE_LABEL, PENANDA_TOPIK)
    data = {nama: html.unescape(nilai) for nama, nilai in POLA_HIDDEN.findall(blok)}
    data.update(label="Hitung dasar F10", reauth=SANDI_ADMIN)
    assert set(data) == {"csrf", "tinjauan", "label", "reauth"}
    kode, _isi, tajuk = _post(admin, RUTE_LABEL, data)
    assert kode == 303 and "topik=%s" % TOPIK in tajuk["Location"]


# --- Profil guru publik: form identik + hapus di zona bahaya ------------------------------

@pytest.fixture()
def profil_siap(admin):
    pg.migrasikan(admin_store.BAWAAN, sekarang=2)
    _, isi = _halaman(admin, RUTE_PROFIL)
    _, blok = _form(isi, PROFIL_TAMBAH)
    data = {nama: html.unescape(nilai) for nama, nilai in POLA_HIDDEN.findall(blok)}
    data.update(ISIAN_PROFIL, reauth=SANDI_ADMIN, setuju_tertulis="1")
    assert _post(admin, PROFIL_TAMBAH, data)[0] == 303
    return admin


def test_form_profil_identik_action_field_csrf_dan_sandi(profil_siap):
    _, isi = _halaman(profil_siap, RUTE_PROFIL)
    harap = {
        PROFIL_TAMBAH: {"csrf", "tinjauan", "nama", "latar", "lama_mengajar", "urutan", "tampil", "setuju_tertulis", "reauth"},
        PROFIL_UBAH: {"csrf", "tinjauan", "nama", "latar", "lama_mengajar", "urutan", "tampil", "reauth"},
        PROFIL_HAPUS: {"csrf", "tinjauan", "reauth"},
    }
    for action, nama in harap.items():
        field, blok = _field(action, isi)
        assert field == nama, action
        assert 'name="csrf"' in blok and 'name="tinjauan"' in blok
        assert 'type="password" name="reauth" required' in blok
    # Ubah/Simpan tidak mengosongkan nilai yang sudah tersimpan.
    _, blok_ubah = _form(isi, PROFIL_UBAH, 'maxlength="80"')  # sakelar juga beraksi ubah; pilih form Ubah
    assert 'name="nama" maxlength="80" value="Guru Contoh F10"' in blok_ubah
    # Hapus (destruktif) ada di zona bahaya, bukan di kartu daftar.
    zona = isi.split('<section class="admin-kartu admin-zona-bahaya admin-zona-bar" aria-label="Zona bahaya · Guru Contoh F10">', 1)[1]
    assert PROFIL_HAPUS in zona and "data-konfirmasi=" in zona
    assert PROFIL_HAPUS not in isi.split('<section class="admin-kartu admin-profil">', 1)[1].split("</section>", 1)[0]


def test_tambah_profil_tersembunyi_sampai_dibuka_lewat_query(profil_siap):
    _, isi = _halaman(profil_siap, RUTE_PROFIL)
    assert '<section class="admin-kartu admin-profil-baru" id="tambah-profil" hidden>' in isi
    assert isi.count("+ Tambah profil") == 1  # satu pintu: tombol kepala
    _kode, terbuka = _halaman(profil_siap, RUTE_PROFIL + "?baru=1")
    assert '<section class="admin-kartu admin-profil-baru" id="tambah-profil">' in terbuka
    assert 'href="/admin/profil-guru?baru=1"' in isi
    assert _halaman(profil_siap, RUTE_PROFIL + "?baru=0")[0] == 404
    assert _halaman(profil_siap, RUTE_PROFIL + "?x=1")[0] == 404


def test_daftar_profil_satu_kartu_dengan_satu_baris_per_profil(profil_siap):
    _, isi = _halaman(profil_siap, RUTE_PROFIL)
    kartu = isi.split('<section class="admin-kartu admin-profil">', 1)[1].split("</section>", 1)[0]
    assert kartu.count('class="admin-profil-baris"') == 1
    assert '<span class="admin-profil-status">Tersembunyi</span>' in kartu  # fixture belum ditandai tampil
    assert "Ubah</summary>" in kartu  # tindakan ubah tetap ada, terlipat


def test_sakelar_dan_zona_bahaya_per_profil_memakai_copy_mockup(profil_siap):
    # Arrange: profil_siap berisi "Guru Contoh F10" yang belum tampil.

    # Act
    _, isi = _halaman(profil_siap, RUTE_PROFIL)

    # Assert
    assert 'aria-label="Zona bahaya · Guru Contoh F10"' in isi
    assert "Hapus profil dari halaman publik. Butuh sandi admin." in isi
    assert ">Hapus profil…</button>" in isi
    assert "Ubah status tampil butuh sandi admin." in isi
    assert ">Tampilkan</button>" in isi


def test_profil_kosong_menampilkan_langkah_berikutnya(admin):
    pg.migrasikan(admin_store.BAWAAN, sekarang=2)
    _, isi = _halaman(admin, RUTE_PROFIL)
    assert "Belum ada profil guru" in isi
    assert isi.count("+ Tambah profil") == 1  # satu pintu: tombol kepala saja
    assert "sampai dicentang" in isi  # petunjuk langkah, bukan tabel kosong
    assert 'href="/admin/profil-guru?baru=1"' in isi


# --- non-admin 404 identik tanpa membocorkan isi ------------------------------------------

@pytest.mark.parametrize("jalur", [
    RUTE_LEMBAGA, RUTE_LEMBAGA + "?baru=1", RUTE_TOPIK, RUTE_TOPIK + "?ubah=" + TOPIK,
    RUTE_PROFIL, RUTE_PROFIL + "?baru=1",
])
def test_non_admin_404_identik_rute_tak_dikenal(admin, jalur):
    acuan = _minta(admin, TAK_ADA)[:2]
    assert acuan[0] == 404
    anonim = _minta(admin, jalur)[:2]
    guru = _minta(admin, jalur, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
    murid = _minta(admin, jalur, auth_basic=("feby", SANDI_MURID))[:2]
    assert anonim == guru == murid == acuan
    for rahasia in ("Les F10", "Guru Contoh F10", "Hitung dasar"):
        assert rahasia not in anonim[1]


def test_sakelar_tampil_role_switch_dengan_sandi_ulang_dan_isian_tersembunyi(profil_siap):
    _, isi = _halaman(profil_siap, RUTE_PROFIL)
    kartu = isi.split('<section class="admin-kartu admin-profil">', 1)[1].split("</section>", 1)[0]
    assert kartu.count('role="switch"') == 1 and 'aria-checked="false"' in kartu
    sakelar = kartu.split('<details class="admin-togel-lipat">', 1)[1].split("</details>", 1)[0]
    assert 'type="password" name="reauth" required' in sakelar  # sandi ulang tetap wajib
    assert 'type="hidden" name="tampil" value="1"' in sakelar  # profil tersembunyi: sakelar membuka tampil
    assert 'type="hidden" name="nama"' in sakelar and 'type="hidden" name="urutan"' in sakelar


def test_tanpa_token_profil_hanya_teks_status_tanpa_sakelar():
    profil = (pg.ProfilGuru(1, "Guru Contoh", "S1 Matematika", "3 tahun", 1, False, 1, 0, 0),)
    isi = ui_profil.halaman(profil, None)
    assert '<span class="admin-profil-status">Tersembunyi</span>' in isi
    assert 'role="switch"' not in isi and "admin-togel" not in isi

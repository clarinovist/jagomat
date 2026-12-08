"""Halaman admin `/admin/kurikulum` (papan Kurikulum Merdeka per kelas) dan `/admin/kurikulum/buat` (Pratinjau soal).

F11: satu tab kelas per halaman (bawaan kelas 1), jadi tes meminta `?kelas=` untuk kelas lain. Data sintetis.
"""
from __future__ import annotations

from dataclasses import replace
import re
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kurikulum_kelas as kk  # noqa: E402
import kurikulum_kelas_hitung as hitung  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,  # noqa: F401
)

RUTE = "/admin/kurikulum"
RUTE_DETAIL = "/admin/kurikulum/cp-detail"
RUTE_BUAT = "/admin/kurikulum/buat"
RUTE_EDIT_CP = "/admin/kurikulum/cp?grup=aritmatika-lanjut%2Fkonversi"
DIR_RENDER = Path(tempfile.gettempdir()) / "jagomat-render"
POLA_SEL = re.compile(r"<td[^>]*>(.*?)</td>", re.S)


def _dipakai(sel) -> str:
    """Nilai kolom "Dipakai" (indeks 3 di baris penuh; kolom sendiri sejak keputusan Pemilik 6 Des)."""
    return sel[3]
BATAS_RENDER_DETIK = 2.0


@pytest.fixture(autouse=True)
def _sakelar_mati(monkeypatch):
    """Hasil tak bergantung env mesin: sakelar jenis baru mati kecuali tes yang menyalakannya."""
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "0")
    monkeypatch.delenv("OSN_MATEMATIKA_AWAL", raising=False)  # bawaan 1 (menyala)


@pytest.fixture
def bab_tanpa_pelatih(monkeypatch):
    """K1 B4 tanpa pelatih. Data nyata tak lagi punya bab "belum" (21 Nov 2026), jadi kontrak
    tampilan bab tanpa jenis soal diuji dengan data yang disimulasikan, bukan dengan bab nyata."""
    kelas = tuple(
        replace(k, bab=tuple(replace(b, pelatih=()) if (k.kelas, b.nomor) == (1, 4) else b
                             for b in k.bab))
        for k in kk.KELAS)
    monkeypatch.setattr(kk, "KELAS", kelas)


def _admin(server):
    return _login(server, "Admin-C", SANDI_ADMIN)


def _baris(isi: str, kelas: int, bab: int) -> list:
    """Sel [Bab, Jenis soal, Status, Aksi] untuk (kelas, bab); Variasi/Dipakai dibaca lewat `_baris_penuh`."""
    sel = _baris_penuh(isi, kelas, bab)
    return [sel[0], sel[1], sel[4], sel[5]]


def _baris_penuh(isi: str, kelas: int, bab: int) -> list:
    """Semua sel baris: [Bab, Jenis soal, Variasi, Dipakai, Status, Aksi]."""
    kartu = isi[isi.index('id="kelas-%d"' % kelas):]
    kartu = kartu[:kartu.index("</section>")]
    for baris in kartu.split("<tr>")[1:]:
        sel = POLA_SEL.findall(baris)
        if sel and sel[0].startswith('<strong>%d.' % bab):
            return sel
    raise AssertionError((kelas, bab))


def _jumlah_soal_db(server) -> int:
    with server.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM soal").fetchone()[0]


def _sisip_soal(server, template_id: str, level: str, banyak: int) -> None:
    with server.buka() as kon:
        for i in range(banyak):
            kon.execute(
                "INSERT INTO soal (tanda_tangan, template_id, parameter, kunci, level) VALUES (?, ?, '{}', '1', ?)",
                ("sintetis|%s|%s|%d" % (level, template_id, i), template_id, level))


# --- akses ---------------------------------------------------------------------------------

@pytest.mark.parametrize("jalur", [RUTE, RUTE_DETAIL, RUTE_BUAT + "?kelas=3&bab=1"])
def test_anonim_dan_guru_404_identik_tanpa_isi(server, jalur):
    acuan = _minta(server, "/admin/tidak-ada")[:2]
    anonim = _minta(server, jalur)[:2]
    guru = _minta(server, jalur, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
    assert anonim == guru == acuan and acuan[0] == 404


@pytest.mark.parametrize("jalur", [RUTE, RUTE_DETAIL, RUTE_BUAT + "?kelas=3&bab=1"])
def test_admin_200_tanpa_skrip_dan_privat(server, jalur):
    kode, isi, header = _minta(server, jalur, cookie=_admin(server))
    assert kode == 200 and "<script" not in isi and header["Cache-Control"] == "no-store"


# --- tabel ---------------------------------------------------------------------------------

def _tabel(server, kelas: int = 1) -> str:
    return _minta(server, RUTE + "?kelas=%d" % kelas, cookie=_admin(server))[1]


def test_papan_merender_satu_kelas_per_tab_dan_kolom_lengkap(server):
    isi = _tabel(server)
    assert len(re.findall(r'<h2 id="kelas-\d">Kelas \d</h2>', isi)) == 1
    assert 'id="kelas-1"' in isi and len(re.findall(r'<tr><td data-l="Bab">', isi)) == len(kk.KELAS[0].bab)
    for kolom in ("Bab", "Jenis soal", "Variasi", "Dipakai", "Status", "Aksi"):
        assert isi.count('<th scope="col">%s</th>' % kolom) == 1
    assert kk.SUMBER_BAB in isi and "Bab Kurikulum Merdeka" in isi and ">40<" in isi
    assert len(re.findall(r'class="kur-tab" role="tab"', isi)) == 6
    assert 'aria-current="true">Kelas 1</a>' in isi
    assert "Pengayaan di luar buku" in isi and '<div class="admin-tabel-wrap"' in isi
    assert "admin-tabel-kartu" in isi
    assert re.search(r"Butir CP SD tanpa soal</span><strong>\d+</strong>", isi)
    kelas3 = _tabel(server, 3)
    assert 'id="kelas-3"' in kelas3 and 'id="kelas-1"' not in kelas3
    assert len(re.findall(r'<tr><td data-l="Bab">', kelas3)) == len(kk.KELAS[2].bab)


def test_query_kelas_tak_sah_atau_asing_404(server):
    admin = _admin(server)
    assert _minta(server, RUTE + "?kelas=1", cookie=admin)[0] == 200
    for query in ("?kelas=0", "?kelas=7", "?kelas=", "?kelas=abc", "?kelas=01", "?kelas=1&kelas=1"):
        assert _minta(server, RUTE + query, cookie=admin)[0] == 404, query


def test_status_dihitung_dari_level_kelas(server):
    isi = _tabel(server)
    # K1 B4 naik "ada" (22 Nov 2026) lewat kenali_bangun_awal (bentuk bergambar, adegan_awal `bentuk`).
    assert "<strong>Sudah ada soal</strong>" in _baris(isi, 1, 4)[2]
    assert "Perlu disempurnakan" not in isi  # data nyata 40 bab "ada"
    assert "Belum ada soal" not in isi  # tak ada bab "belum" di data nyata
    assert "<strong>Sudah ada soal</strong>" in _baris(isi, 1, 2)[2]
    # K1 B6 naik ke "ada" lewat tambah_kurang_20; K1 B7 naik lewat satuan tak baku bergambar (adegan_awal).
    assert "<strong>Sudah ada soal</strong>" in _baris(isi, 1, 6)[2]
    assert "<strong>Sudah ada soal</strong>" in _baris(isi, 1, 7)[2]


def test_status_belum_ada_soal_untuk_bab_tanpa_pelatih(server, bab_tanpa_pelatih):
    sel = _baris(_tabel(server), 1, 4)
    assert "<strong>Belum ada soal</strong>" in sel[2] and "Pratinjau soal" not in sel[3]


def test_pelatih_yang_belum_ada_di_kelas_itu_diberi_catatan(server):
    # K2 B4: pelatih lama (pola-bilangan/siklus) baru ada di kelas 3+, pelatih baru (pola_posisi) ada di
    # kelas 2 dan menaikkan bab ke "Sudah ada soal" (keputusan pemilik 21 Nov 2026); catatan kelas lain tetap tampil.
    sel = _baris(_tabel(server, 2), 2, 4)
    assert "baru ada di kelas 3, 4, 5, 6" in sel[0] and "Matematika Awal" in sel[0]
    assert "Sudah ada soal" in sel[2] and "Perlu disempurnakan" not in sel[2] and "Belum ada soal" not in sel[2]


def test_aksi_buat_soal_hanya_bila_ada_jenis_yang_bisa_dibuat(server, bab_tanpa_pelatih, monkeypatch):
    monkeypatch.setenv("OSN_MATEMATIKA_AWAL", "0")  # K1 bab 1: jenis lama dan baru sama-sama tertutup
    isi = _tabel(server, 3)
    assert 'href="/admin/kurikulum/buat?kelas=3&amp;bab=1"' in _baris(isi, 3, 1)[3]
    assert "Pratinjau soal" not in _baris(_tabel(server), 1, 4)[3]
    # K1 bab 1 hanya punya jenis yang sakelarnya mati: tidak ada tautan, variasi jujur 0 + catatan.
    sel = _baris_penuh(_tabel(server), 1, 1)
    assert "Pratinjau soal" not in sel[5] and "belum dinyalakan" in sel[2]  # catatan di kolom Variasi


def test_bab_k1_b1_bisa_dibuat_lewat_jenis_baru_walau_pelatih_lama_tertutup(server):
    # Sakelar matematika-awal bawaan 1: bilang_benda_awal terbuka walau bilangan-dasar masih tertutup.
    sel = _baris(_tabel(server), 1, 1)
    assert "Pratinjau soal" in sel[3] and "<strong>Sudah ada soal</strong>" in sel[2]


def test_sakelar_menyala_membuka_variasi_dan_tautan(server, monkeypatch):
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    sel = _baris_penuh(_tabel(server), 1, 1)
    assert "Pratinjau soal" in sel[5] and "belum dinyalakan" not in sel[2]


def test_sudah_dipakai_menghitung_template_dan_level_yang_tepat(server):
    admin = _admin(server)
    awal = int(_dipakai(_baris_penuh(_tabel(server), 1, 2)))
    awal_k2 = int(_dipakai(_baris_penuh(_tabel(server, 2), 2, 2)))
    _sisip_soal(server, "tambah_dasar", "P1", 3)
    _sisip_soal(server, "tambah_dasar", "P2", 2)
    isi = _tabel(server)
    assert int(_dipakai(_baris_penuh(isi, 1, 2))) == awal + 3  # level P2 tidak ikut
    assert int(_dipakai(_baris_penuh(_tabel(server, 2), 2, 2))) == awal_k2 + 2  # level P1 tidak ikut


def test_db_rusak_sudah_dipakai_strip_dan_halaman_tetap_200(server):
    admin = _admin(server)
    server.db.write_bytes(b"bukan sqlite sama sekali")
    kode, isi, _t = _minta(server, RUTE, cookie=admin)
    assert kode == 200 and _dipakai(_baris_penuh(isi, 1, 2)) == "–"
    assert "belum bisa dibaca" in isi
    assert str(server.db) not in isi

def test_waktu_render_di_bawah_batas(server):
    admin = _admin(server)
    _minta(server, RUTE, cookie=admin)  # pemanasan cache variasi
    mulai = time.perf_counter()
    assert _minta(server, RUTE, cookie=admin)[0] == 200
    assert time.perf_counter() - mulai < BATAS_RENDER_DETIK


def test_bab_satu_baris_dengan_rincian_dan_aksi_sebaris(server):
    """Mockup Kurikulum: satu baris ringkas per bab; rincian dilipat di bawah judul, aksi berjajar satu baris."""
    sel = _baris(_tabel(server), 1, 1)
    assert sel[0].startswith("<strong>1. ") and '<details class="kur-rincian">' in sel[0]
    assert "Soal Jagomat: " in sel[0] and "Variasi: " not in sel[0] and "Dipakai: " not in sel[0]
    penuh = _baris_penuh(_tabel(server), 1, 1)
    assert re.match(r"[≥±]?\d[\d.]*", penuh[2]) and re.fullmatch(r"\d[\d.]*", penuh[3])
    assert re.fullmatch(r"<strong data-angka>\d+</strong>", sel[1])
    assert re.fullmatch(r'<span class="kur-pil kur-pil-ada"><strong>Sudah ada soal</strong></span>', sel[2])
    assert sel[3].startswith('<div class="kur-aksi"><a class="') and 'href="#cp-1-1"' in sel[3]
    assert sel[3].index("Pemetaan CP") < sel[3].index("Pratinjau soal") < sel[3].index(">Cetakan</a>")


def test_pemetaan_cp_terbuka_sebagai_baris_colspan_di_bawah_bab(server):
    """Mockup Kurikulum: Pemetaan CP membuka baris colspan di bawah bab, bukan lipatan di sel Aksi."""
    isi = _tabel(server)
    assert 'id="cp-1-1" class="admin-ubah-baris"><td colspan="6">' in isi
    assert 'href="#kelas-1">Tutup</a>' in isi and '<details class="kur-cp">' not in isi
    assert ".admin-ubah-baris:not(:target)" in isi


def test_kartu_angka_lepas_dan_keterangan_dilipat_di_bawah_tabel(server):
    """Mockup Kurikulum: tiga kartu angka lepas di bawah judul; penjelasan dilipat di bawah tabel."""
    isi = _tabel(server)
    assert isi.count('class="admin-ringkas-kartu"') == 4  # + "Soal sudah dibuat" (Pemilik 6 Des)
    assert "Kurikulum Merdeka per kelas" not in isi and "Arti tiap kolom" not in isi
    assert ">Kurikulum</h1>" in isi
    selesai_tabel = isi.index("</section>", isi.index('<section class="admin-kartu admin-kartu-tabel"'))
    keterangan = isi.index('<details class="kur-keterangan"><summary>Keterangan</summary>')
    assert keterangan > selesai_tabel and kk.SUMBER_BAB in isi[keterangan:]
    assert ('href="%s"' % RUTE_DETAIL) in isi[keterangan:]
    assert "Fase D (Kelas 7-9) di luar pilot" in isi and "cetakan aktif" not in isi


def test_katalog_tak_terbaca_menampilkan_kartu_galat_bukan_papan_kosong(server, monkeypatch):
    # Arrange
    def katalog_rusak(*_args, **_kwargs):
        raise sqlite3.DatabaseError("uji: katalog tak terbaca")
    monkeypatch.setattr(hitung, "ringkasan_kelas", katalog_rusak)

    # Act
    kode, isi = _minta(server, RUTE, cookie=_admin(server))[:2]

    # Assert
    assert kode == 200
    assert "admin-galat-kartu" in isi and 'role="alert"' in isi and "Katalog kurikulum tidak bisa dimuat" in isi
    assert 'class="admin-kartu admin-kartu-tabel"' not in isi


def test_query_apa_pun_di_papan_404(server):
    assert _minta(server, RUTE + "?x=1", cookie=_admin(server))[0] == 404


# --- tab dan Detail CP ----------------------------------------------------------------------

def _tab_aktif(isi: str) -> list:
    return re.findall(r'<a class="admin-tab" href="[^"]*" aria-current="page">([^<]+)</a>', isi)


def test_tab_aktif_benar_di_semua_halaman(server):
    """S2: halaman Kurikulum tidak lagi memakai bar tab lama; tautan Detail CP tetap ada di halaman itu."""
    admin = _admin(server)
    isi = _minta(server, RUTE, cookie=admin)[1]
    assert _tab_aktif(isi) == [] and isi.count('class="admin-tab"') == 0
    assert 'href="%s"' % RUTE_DETAIL in isi
    for jalur, nama in ((RUTE_DETAIL, "Detail CP"),
                        (RUTE_BUAT + "?kelas=3&bab=1", "Kurikulum Merdeka"),
                        (RUTE_EDIT_CP, "Detail CP")):
        isi = _minta(server, jalur, cookie=admin)[1]
        assert _tab_aktif(isi) == [nama], jalur
        assert isi.count('class="admin-tab"') == 3


def test_cek_topik_tidak_lagi_memakai_bar_tab(server):
    """F10: Topik Cek Kemampuan keluar dari tab Kurikulum; hanya tautan ke Kurikulum."""
    isi = _minta(server, "/admin/cek-topik", cookie=_admin(server))[1]
    assert _tab_aktif(isi) == [] and isi.count('class="admin-tab"') == 0
    assert 'href="/admin/kurikulum"' in isi


def test_detail_cp_memuat_isi_lama_dan_tautan_ubah(server):
    isi = _minta(server, RUTE_DETAIL, cookie=_admin(server))[1]
    assert "disahkan pemilik" in isi and "Celah cakupan SD" in isi
    assert 'href="/admin/kurikulum/cp?grup=' in isi and ">Ubah</a>" in isi
    assert "Butir CP per fase" in isi


def test_halaman_edit_cp_kembali_ke_detail_cp(server):
    isi = _minta(server, RUTE_EDIT_CP, cookie=_admin(server))[1]
    assert 'href="/admin/kurikulum/cp-detail">&larr; Kembali ke Detail CP</a>' in isi


# --- Buat soal -----------------------------------------------------------------------------

def _item(isi: str) -> list:
    daftar = isi[isi.index('<ol class="kur-soal-daftar">'):]
    return re.findall(r'<li><span class="admin-chip admin-chip-netral">Soal (\d+)</span>', daftar)


def test_buat_soal_sah_menampilkan_jumlah_soal_kunci_dan_seed(server):
    kode, isi, _t = _minta(server, RUTE_BUAT + "?kelas=3&bab=1&jumlah=10&seed=7", cookie=_admin(server))
    assert kode == 200
    assert len(_item(isi)) == 10 and isi.count("Kunci:") == 10 and "Kunci jawaban" not in isi
    assert "Seed 7" in isi and "seed=7" in isi
    assert "Buat ulang dengan soal lain" in isi and "tidak disimpan" in isi
    assert '<select name="jumlah">' in isi and 'name="seed" value="7"' in isi


def test_buat_soal_tanpa_seed_mengundi_dan_menampilkannya(server):
    isi = _minta(server, RUTE_BUAT + "?kelas=3&bab=1", cookie=_admin(server))[1]
    seed = int(re.search(r"Seed (\d+)", isi).group(1))
    assert 1 <= seed <= 2 ** 31 and len(_item(isi)) == 10


def test_buat_soal_seed_sama_sama_dan_beda_seed_beda(server):
    admin = _admin(server)

    def teks(seed):
        isi = _minta(server, RUTE_BUAT + "?kelas=5&bab=1&jumlah=10&seed=%d" % seed, cookie=admin)[1]
        return isi[isi.index('<ol class="kur-soal-daftar">'):]

    assert teks(11) == teks(11) and teks(11) != teks(12)


@pytest.mark.parametrize("jumlah", [5, 10, 20, 30])
def test_buat_soal_jumlah_yang_diizinkan(server, jumlah):
    isi = _minta(server, RUTE_BUAT + "?kelas=5&bab=1&jumlah=%d&seed=3" % jumlah, cookie=_admin(server))[1]
    assert len(_item(isi)) == jumlah


@pytest.mark.parametrize("query", [
    "kelas=7&bab=1", "kelas=0&bab=1", "kelas=3&bab=99", "kelas=3&bab=0", "kelas=3", "bab=1", "",
    "kelas=3&bab=1&jumlah=15", "kelas=3&bab=1&jumlah=", "kelas=3&bab=1&seed=abc", "kelas=3&bab=1&seed=0",
    "kelas=3&bab=1&seed=2147483649", "kelas=3&bab=1&seed=-5", "kelas=3&bab=1&seed=1.5",
    "kelas=3&bab=1&x=1", "kelas=3&kelas=3&bab=1", "kelas=03&bab=1", "kelas=%EF%BC%93&bab=1",
    "kelas=3&bab=1&seed=" + "9" * 40,
])
def test_buat_soal_query_tak_sah_404(server, query):
    kode, isi, _t = _minta(server, RUTE_BUAT + "?" + query, cookie=_admin(server))
    assert kode == 404 and "Kunci jawaban" not in isi


def test_buat_soal_seed_batas_atas_sah(server):
    assert _minta(server, RUTE_BUAT + "?kelas=3&bab=1&seed=2147483648", cookie=_admin(server))[0] == 200


def test_bab_tanpa_pelatih_pesan_jujur(server, bab_tanpa_pelatih):
    kode, isi, _t = _minta(server, RUTE_BUAT + "?kelas=1&bab=4", cookie=_admin(server))
    assert kode == 200 and "Bab ini belum punya jenis soal di kelas 1." in isi and "Kunci jawaban" not in isi


def test_bab_dengan_jenis_belum_dinyalakan_pesan_jujur(server, monkeypatch):
    monkeypatch.setenv("OSN_MATEMATIKA_AWAL", "0")
    isi = _minta(server, RUTE_BUAT + "?kelas=1&bab=1", cookie=_admin(server))[1]
    assert "belum dinyalakan" in isi and "Kunci jawaban" not in isi


def test_sakelar_menyala_bab_dasar_bisa_dibuat(server, monkeypatch):
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    isi = _minta(server, RUTE_BUAT + "?kelas=1&bab=1&seed=4", cookie=_admin(server))[1]
    assert len(_item(isi)) == 10


def test_jumlah_terbesar_tercapai_bila_variasi_cukup(server, monkeypatch):
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    isi = _minta(server, RUTE_BUAT + "?kelas=1&bab=5&jumlah=30&seed=4", cookie=_admin(server))[1]
    assert len(_item(isi)) == 30  # nilai_tempat 20 + bandingkan 218: cukup
    isi = _minta(server, RUTE_BUAT + "?kelas=4&bab=3&jumlah=30&seed=4", cookie=_admin(server))[1]
    assert len(_item(isi)) == 30


def test_buat_soal_tidak_menulis_db(server):
    admin = _admin(server)
    sebelum = _jumlah_soal_db(server)
    for seed in (1, 2, 3):
        assert _minta(server, RUTE_BUAT + "?kelas=5&bab=1&jumlah=30&seed=%d" % seed, cookie=admin)[0] == 200
    assert _minta(server, RUTE, cookie=admin)[0] == 200
    assert _jumlah_soal_db(server) == sebelum


def test_simpan_render_sintetis(server):
    admin = _admin(server)
    DIR_RENDER.mkdir(parents=True, exist_ok=True)
    for nama, jalur in (("kurikulum-merdeka.html", RUTE),
                        ("kurikulum-buat.html", RUTE_BUAT + "?kelas=3&bab=1&jumlah=10&seed=2026"),
                        ("kurikulum-cp-detail.html", RUTE_DETAIL)):
        (DIR_RENDER / nama).write_text(_minta(server, jalur, cookie=admin)[1], "utf-8")

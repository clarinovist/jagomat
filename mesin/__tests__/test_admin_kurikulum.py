"""Halaman admin baca-saja Detail CP `/admin/kurikulum/cp-detail` (dulunya `/admin/kurikulum`). Data sintetis."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_kurikulum_pages as ui  # noqa: E402
import cek_materi  # noqa: E402
import kurikulum_cp as cp  # noqa: E402
import kurikulum_katalog as kat  # noqa: E402
from admin_komponen import e  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,  # noqa: F401
)

RUTE = "/admin/kurikulum/cp-detail"
RUTE_UTAMA = "/admin/kurikulum"
POLA_NAV = re.compile(r'<nav class="admin-nav admin-menu"[^>]*>(.*?)</nav>', re.S)


def _bagian(isi: str, awal: str, akhir: str) -> str:
    mulai = isi.index(awal)
    return isi[mulai:isi.index(akhir, mulai)] if akhir in isi[mulai:] else isi[mulai:]


def test_anonim_dan_guru_404_identik_tanpa_isi(server):
    acuan = _minta(server, "/admin/tidak-ada")[:2]
    anonim = _minta(server, RUTE)[:2]
    guru = _minta(server, RUTE, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
    assert anonim == guru == acuan and acuan[0] == 404
    assert cp.STATUS_PEMETAAN not in anonim[1]


def test_admin_melihat_ringkasan_celah_dan_tab_aktif(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, header = _minta(server, RUTE, cookie=token)
    assert kode == 200 and "<script" not in isi and header["Cache-Control"] == "no-store"
    assert e(cp.STATUS_PEMETAAN) in isi
    for b in cp.butir_tanpa_grup():
        if b.fase in ui.FASE_SD:
            assert "<code>%s</code>" % b.id in isi
    for entri in kat.KATALOG:
        assert e(ui._nama_topik(entri.topik_id)) in isi
    assert '<a class="admin-tab" href="%s" aria-current="page">Detail CP</a>' % RUTE in isi
    assert '<a class="admin-tab" href="%s">Kurikulum Merdeka</a>' % RUTE_UTAMA in isi


def test_query_apa_pun_404(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    assert _minta(server, RUTE + "?x=1", cookie=token)[0] == 404


def test_cek_topik_tanpa_bar_tab_dan_menautkan_kurikulum(server):
    """F10: tab kurikulum lama dipindah dari Topik Cek ke Kurikulum; halaman ini hanya menautkan."""
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, "/admin/cek-topik", cookie=token)[1]
    assert 'class="admin-tab-baris"' not in isi
    assert '<a class="admin-tautan admin-tautan-kecil" href="%s">Buka Kurikulum</a>' % RUTE_UTAMA in isi
    menu = POLA_NAV.search(isi).group(1)
    assert '<a href="/admin/cek-topik" aria-current="page">' in menu
    assert '<a href="%s" aria-current="page">' % RUTE_UTAMA not in menu


def test_menu_menyorot_butir_kurikulum(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    menu = POLA_NAV.search(_minta(server, RUTE, cookie=token)[1]).group(1)
    assert '<a href="/admin/kurikulum" aria-current="page">' in menu
    assert '<a href="/admin/cek-topik" aria-current="page">' not in menu


def test_kelas_cek_tiap_topik_dari_susunan_cek_yang_dipakai():
    """Dulu dari susunan cek 15 soal, jadi topik baru di cek 20 soal tertulis "tidak dipakai cek gratis"."""
    dipakai = {"matematika-awal": "1, 2, 3", "bilangan-sekolah": "5, 6", "pengukuran": "4, 5, 6"}
    for topik_id, kelas in dipakai.items():
        assert "dipakai cek gratis kelas %s" % kelas in ui._info_topik(topik_id, ""), topik_id
    for entri in kat.KATALOG:
        ada = any(entri.topik_id in cek_materi.pemilik_topik(k) for k in cek_materi.kelas_blueprint())
        assert ("tidak dipakai cek gratis" in ui._info_topik(entri.topik_id, "")) is not ada, entri.topik_id


def test_setiap_grup_katalog_tepat_sekali_di_bagian_topik():
    bagian = ui.halaman().split("<h2>Topik dan grup soal</h2>")[1]
    for entri in kat.KATALOG:
        blok = bagian[bagian.index("<summary>%s " % e(ui._nama_topik(entri.topik_id))):]
        blok = blok[:blok.index("</details>")]
        for kode, nama, _pola in entri.grup:
            kepala = '<p class="kurikulum-kepala">%s <code>%s</code></p>' % (e(nama), e(kode))
            assert blok.count(kepala) == 1, (entri.topik_id, kode)
        assert blok.count("<li>") == len(entri.grup)


def test_setiap_butir_capaian_ada_di_bagian_fase():
    isi = ui.halaman()
    bagian = isi.split("<h2>Butir CP per fase</h2>")[1].split("<h2>Topik dan grup soal</h2>")[0]
    for b in cp.CAPAIAN:
        assert bagian.count("<code>%s</code>" % b.id) == 1
    assert ui.TANPA_SOAL in bagian

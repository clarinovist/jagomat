"""Halaman admin /admin/sakelar: lima sakelar fitur, optimistic concurrency, prasyarat transfer, guard.

Data SINTETIS. DB sakelar diarahkan ke tmp_path; nama, target, dan revisi hanya dari tinjauan bertanda tangan.
"""
from __future__ import annotations

import html
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_http  # noqa: E402
import admin_sakelar_http  # noqa: E402
import admin_sakelar_pages as sak  # noqa: E402
import admin_security  # noqa: E402
import admin_store  # noqa: E402
import auth  # noqa: E402
import feature_switch as fs  # noqa: E402
import pesanan_rekening  # noqa: E402
import sakelar_registry  # noqa: E402
from admin_transfer_kit import (  # noqa: E402
    LINTAS_SITUS, TAK_ADA, id_admin, login_admin, minta_admin, token_rekening,
)
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN  # noqa: E402

from http_test_kit import SANDI_GURU, SANDI_MURID  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402
    isi_rekening, jam, keluarga, minta_mentah, server, tertutup,
)

SAKELAR = "/admin/sakelar"
AKSI = "ubah_sakelar"
FUNNEL, TRANSFER = "FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF"
KALIMAT = "OSN_BANK_KALIMAT"
POLA_FORM = re.compile(r'<form[^>]*action="/admin/sakelar"[^>]*>(.*?)</form>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')
AREA_FITUR = len([1 for _i, _j, _a in sak.AREA if any(n in fs.NAMA_SAKELAR for n in _a)])


def _jumlah_form(peta=None):
    """Form ke /admin/sakelar = form baris (sakelar hidup) + satu form simpan per area bersakelar fitur mati."""
    peta = {s.nama: s for s in fs.daftar(seed=sakelar_registry.seed_env())} if peta is None else peta
    hidup = sum(1 for s in peta.values() if s.aktif)
    area = sum(1 for _i, _j, anggota in sak.AREA
               if any(nama in peta and not peta[nama].aktif for nama in anggota))
    return hidup + area
AKUN_GURU = ("guru", SANDI_GURU)
AKUN_MURID = ("feby", SANDI_MURID)


@pytest.fixture(autouse=True)
def _db_sakelar_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _badan(isi: str) -> str:
    """Isi halaman tanpa blok CSS bingkai (yang memuat kata seperti name="reauth" dan disabled)."""
    return isi.rsplit("</style>", 1)[-1]


def _db() -> Path:
    return Path(fs._path_db(None))


def _stempel():
    """(baris sakelar, audit) mentah; kosong bila berkas belum ada."""
    if not _db().exists():
        return [], []
    with sqlite3.connect(_db()) as kon:
        kon.row_factory = sqlite3.Row
        return ([dict(r) for r in kon.execute("SELECT * FROM sakelar ORDER BY nama")],
                [dict(r) for r in kon.execute("SELECT * FROM audit_sakelar ORDER BY id")])






def _funnel(monkeypatch, nyala: bool):
    if nyala:
        monkeypatch.setenv(FUNNEL, "1")
    else:
        monkeypatch.delenv(FUNNEL, raising=False)


def _rekening(terisi: bool):
    pesanan_rekening.migrasikan(admin_store.BAWAAN, sekarang=10)
    if terisi:
        isi_rekening(admin_store.BAWAAN)




# --- akses ----------------------------------------------------------------------------



# --- tampilan -------------------------------------------------------------------------

def test_halaman_admin_memuat_semua_sakelar_dengan_form_dan_tanpa_rahasia(tertutup, admin, tmp_path):
    kode, isi, tajuk = minta_admin(tertutup, SAKELAR, admin)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    for nama in fs.NAMA_SAKELAR:
        assert html.escape(sakelar_registry.info(nama).label) in isi
    for nama_field in ("csrf", "tinjauan", "reauth"):
        assert 'name="%s"' % nama_field in isi
    assert len(POLA_FORM.findall(isi)) == 1  # satu form untuk semua area (KP-36)
    assert sak.COPY_SETELAN_AWAL in isi  # DB sakelar baru: belum ada yang disimpan dari halaman ini
    assert SANDI_ADMIN not in isi and str(tmp_path) not in isi and "sakelar.db" not in isi
    assert 'href="/admin/sakelar" aria-current="page"' in isi


def test_halaman_basic_auth_baca_saja_tanpa_form(tertutup):
    kode, isi, _t = minta_mentah(tertutup, SAKELAR, AKUN_ADMIN)
    assert kode == 200 and 'name="reauth"' not in _badan(isi) and 'name="tinjauan"' not in _badan(isi)
    assert "baca-saja" in isi.lower()
    for nama in fs.NAMA_SAKELAR:
        assert html.escape(sakelar_registry.info(nama).label) in isi


@pytest.mark.parametrize("query", ["?hasil=sembarang", "?x=1", "?hasil=tersimpan&hasil=tersimpan",
                                   "?dukungan=sembarang", "?dukungan=", "?dukungan=tersimpan&dukungan=tersimpan"])
def test_query_tak_sah_404_identik(tertutup, admin, query):
    acuan = minta_admin(tertutup, TAK_ADA, admin)
    kode, isi, _t = minta_admin(tertutup, SAKELAR + query, admin)
    assert (kode, isi) == acuan[:2] and kode == 404


def test_umpan_balik_tersimpan_hanya_dari_kode_dikenal(tertutup, admin):
    assert 'role="status"' in minta_admin(tertutup, SAKELAR + "?hasil=tersimpan", admin)[1]


def test_baris_transfer_menampilkan_prasyarat_dan_tombol_nonaktif_saat_belum_terpenuhi(tertutup, admin):
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    baris = _kartu(isi, "s-pesanan_transfer_aktif")
    assert html.escape(sakelar_registry.info(TRANSFER).label) in baris
    assert "cek kemampuan" in baris.lower() and "rekening" in baris.lower()
    assert 'href="/admin/pesanan/rekening"' in baris  # prasyarat rekening menautkan halaman rekening
    assert "disabled" in baris and 'name="tinjauan"' not in baris


def test_baris_transfer_dapat_dinyalakan_saat_prasyarat_terpenuhi(tertutup, admin, monkeypatch):
    _funnel(monkeypatch, True)
    _rekening(True)
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    assert len(POLA_FORM.findall(isi)) == 1
    assert 'name="PESANAN_TRANSFER_AKTIF"' in isi  # transfer ikut bisa dinyalakan lewat form tunggal
    assert "disabled" not in _badan(isi)


# --- ubah -----------------------------------------------------------------------------













# --- prasyarat transfer (ditegakkan di server saat POST) --------------------------------











# --- guard ----------------------------------------------------------------------------











# --- DB sakelar rusak -----------------------------------------------------------------

def _rusakkan(isi=b"bukan sqlite"):
    _db().write_bytes(isi)


def test_db_rusak_halaman_503_jujur_tanpa_path_dan_tanpa_form(tertutup, admin, tmp_path):
    _rusakkan()
    kode, isi, _t = minta_admin(tertutup, SAKELAR, admin)
    assert kode == 503 and 'action="/admin/sakelar"' not in isi  # tanpa form sakelar
    assert str(tmp_path) not in isi and "sakelar.db" not in isi and "Traceback" not in isi
    # Halaman Pengaturan layanan lain tetap tampil: galat sakelar tidak membuang kesiapan.
    assert "Sakelar tidak bisa dibaca" in isi
    assert 'id="kesiapan"' in isi and 'id="rekening"' not in isi




def test_skema_db_tak_dikenal_503(tertutup, admin):
    with sqlite3.connect(_db()) as kon:
        kon.execute("PRAGMA user_version = 99")
    assert minta_admin(tertutup, SAKELAR, admin)[0] == 503


# --- rombak tampilan Pengaturan layanan (23 Nov 2026): ringkasan, checklist, tindakan terlipat --------------

def ui_id(nama: str) -> str:
    return "s-" + nama.lower()


def _utama(isi: str) -> str:
    return isi.split('<main id="konten-admin"', 1)[1].split("</main>", 1)[0]


def _kartu(isi: str, sid: str) -> str:
    """Isi satu baris tabel sakelar (atau kartu biasa) untuk sid yang dicari."""
    sisa = isi.split('id="%s"' % sid, 1)[1]
    return sisa.split("</tr>", 1)[0] if "</tr>" in sisa.split("</section>", 1)[0] else sisa.split("</section>", 1)[0]


def _langkah(isi: str):
    return re.findall(r'<li class="admin-langkah-item (\S+)">', _kartu(isi, "buka-transfer"))


def test_blok_ringkasan_dan_checklist_lama_dibuang_dan_sakelar_tampil_sekali(tertutup, admin):
    """S2 membuang "Yang aktif sekarang" dan checklist buka transfer; status tetap terbaca di baris tabel."""
    kode, isi, _t = minta_admin(tertutup, SAKELAR, admin)
    utama = _utama(isi)
    assert kode == 200 and 'id="ringkasan"' not in utama and 'id="buka-transfer"' not in utama
    assert "Yang aktif sekarang" not in utama and "Cara membuka transfer rekening" not in utama
    for nama in fs.NAMA_SAKELAR:
        assert utama.count('id="%s"' % ui_id(nama)) == 1, nama
    assert 'id="sakelar"' in utama and "Mati" in utama


def test_tabel_sakelar_berkelompok_per_area_dan_kesiapan_di_atas(tertutup, admin):
    utama = _utama(minta_admin(tertutup, SAKELAR, admin)[1])
    penjualan = utama.split('id="penjualan"', 1)[1].split('id="pendaftaran-layanan"', 1)[0]
    belajar = utama.split('id="belajar"', 1)[1].split('id="latihan-harian"', 1)[0]
    for nama in (ui_name("FUNNEL_AKTIF"), ui_name("PESANAN_TRANSFER_AKTIF"), ui_name("PAKET_BELAJAR")):
        assert 'id="%s"' % nama in penjualan
    for nama in ("OSN_LOMBA", "OSN_BANK_KALIMAT"):
        assert 'id="s-%s"' % nama.lower() in belajar
    assert 'id="s-osn_cetak_ringkas"' not in utama  # dipensiunkan 15 Des 2026
    # Area "belajar" tidak memuat sakelar penjualan.
    assert 'id="%s"' % ui_name("FUNNEL_AKTIF") not in belajar
    # Tabel sakelar di panel pertama; Kesiapan layanan di panel kedua (tab). Checklist buka transfer dibuang di S2.
    assert utama.index('id="sakelar"') < utama.index('id="kesiapan"') < utama.index('id="pembayaran"')
    assert 'id="buka-transfer"' not in utama
    # 16 sakelar Pengaturan les ikut di tabel yang sama, sekali masing-masing.
    for kunci in ui_kunci_les():
        assert utama.count('id="s-les-%s"' % kunci) == 1
    assert "Dukungan pengguna" in utama and utama.index('id="dukungan"') > utama.index('id="pendaftaran"')


def ui_name(nama):
    return "s-" + nama.lower()


def ui_kunci_les():
    import pengaturan_les
    return pengaturan_les.KUNCI_SAKELAR_LES






def test_tidak_ada_baris_ai_dan_jargon_lama_di_halaman(tertutup, admin):
    utama = _utama(minta_admin(tertutup, SAKELAR, admin)[1])
    for teks in ("AI: tidak dipakai", 'id="ai"', 'href="/admin/ai"', "Sakelar pembayaran", "Env (belum diatur",
                 "Key/provider produksi", "Recovery exact-pair", "Kebijakan D8/D9", "Prasyarat tepercaya",
                 "migrator opt-in", "runtime produksi", "Perubahan pertama menyimpan nilai env"):
        assert teks not in utama, teks


def test_baca_saja_tanpa_cookie_tidak_punya_form_tombol_atau_konfirmasi(tertutup):
    kode, isi, _t = minta_mentah(tertutup, SAKELAR, AKUN_ADMIN)
    utama = _utama(isi)
    assert kode == 200 and "Tampilan baca-saja" in utama
    for terlarang in ("<form", "data-konfirmasi", 'name="reauth"', 'name="tinjauan"'):
        assert terlarang not in utama, terlarang
    assert not re.findall(r'<button(?![^>]*type="button")', utama)  # filter dan tab hanya type=button
    # Status tetap terbaca lewat tabel sakelar; blok ringkasan/checklist lama sudah dibuang.
    assert 'id="sakelar"' in utama and 'id="ringkasan"' not in utama and 'id="buka-transfer"' not in utama

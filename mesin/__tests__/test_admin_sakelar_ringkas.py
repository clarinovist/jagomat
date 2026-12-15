"""Sakelar fitur ringkas (plan 2026-12-08): area dilipat, centang tetap di form, tombol i, tinjau, dan tab.

Data SINTETIS: daftar sakelar dan nilai Pengaturan les dibuat di sini. Satu tes (CSP) memakai server uji
dalam proses dan DB sementara (tmp_path), pola yang sama dengan test_admin_sistem_f12.py; sisanya tanpa DB
dan tanpa server.
"""
from __future__ import annotations

import base64
import hashlib
import html
import re
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_launch_pages as launch  # noqa: E402
import admin_sakelar_pages as ui  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import sakelar_les_teks  # noqa: E402
import sakelar_registry as reg  # noqa: E402
from admin_transfer_kit import login_admin, minta_admin  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    jam, keluarga, server, tertutup, transfer,
)

XSS = '"><script>alert(1)</script>&'
TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
SEMUA_BOLEH = frozenset(fs.NAMA_SAKELAR) | frozenset(ui.KUNCI_LES)
POLA_FORM = re.compile(r'<form id="form-sakelar"[^>]*>(.*?)</form>', re.S)
POLA_CENTANG = re.compile(r'<input type="checkbox" name="(\w+)" value="1"( checked)?')
POLA_AREA = re.compile(r'<details class="admin-kartu admin-sakelar-area" id="([^"]+)"( open)?>')
TANDA_ANAK = '<span class="admin-sakelar-anak-tanda" aria-hidden="true">↳</span>'


def _daftar(**ganti):
    dasar = {nama: fs.Sakelar(nama, False, 0, "env") for nama in fs.NAMA_SAKELAR}
    dasar.update(ganti)
    return tuple(dasar[nama] for nama in fs.NAMA_SAKELAR)


def _nilai_les(**ganti):
    dasar = {kunci: data[1] for kunci, data in pl.DEFINISI.items()}
    dasar.update(ganti)
    return dasar


NILAI_LES_BAWAAN = _nilai_les()


def _bagian(daftar=None, *, token=TOKEN, boleh=SEMUA_BOLEH, prasyarat=None, hasil=None, les=NILAI_LES_BAWAAN):
    return ui.bagian(_daftar() if daftar is None else daftar, boleh=boleh, token=token, prasyarat=prasyarat,
                     hasil=hasil, les=les)


def _id(nama):
    return ui.id_kartu(nama) if nama in fs.NAMA_SAKELAR else ui.id_baris(nama)


def _baris(isi, id_):
    cocok = re.search(r'<li class="admin-sakelar-baris[^"]*" id="%s"[^>]*>.*?</div></li>' % re.escape(id_), isi, re.S)
    assert cocok is not None, "baris %s tidak dirender" % id_
    return cocok.group(0)


def _area(isi, id_area):
    """Seluruh kartu area (pembuka <details> sampai </ul></details>), termasuk lipatan di dalamnya."""
    awal = isi.index('<details class="admin-kartu admin-sakelar-area" id="%s"' % id_area)
    return isi[awal:isi.index("</ul></details>", awal) + len("</ul></details>")]


def _area_terbuka(isi):
    return {m.group(1) for m in POLA_AREA.finditer(isi) if m.group(2)}


def _centang_form(isi):
    """Daftar (nama, dicentang) untuk setiap centang di dalam form #form-sakelar, dalam urutan render."""
    tubuh = POLA_FORM.search(isi).group(1)
    return [(nama, bool(ada)) for nama, ada in POLA_CENTANG.findall(tubuh)]


def _ringkas():
    return {
        "admin": "Siap", "pembayaran": "Terkonfigurasi", "backup": "Belum terverifikasi",
        "backup_cutoff": None, "dukungan_config": None,
        "pembayaran_config": {"tahap": "checkout", "revisi": 3},
        "pembayaran_kesiapan": {k: True for k in ("provider_produksi", "callback", "recovery", "kebijakan")},
        "ai": (("pendamping", "Diizinkan oleh konfigurasi"),), "ai_gagal": 0,
    }


def test_setiap_sakelar_yang_boleh_tetap_dicentang_di_form_walau_area_tertutup():
    # Arrange
    daftar = _daftar(OSN_BANK_KALIMAT=fs.Sakelar("OSN_BANK_KALIMAT", True, 2, "db"))
    les = _nilai_les(honor_guru_aktif=True)

    # Act
    isi = _bagian(daftar, les=les).tabel

    # Assert
    centang = _centang_form(isi)
    assert sorted(nama for nama, _ada in centang) == sorted(SEMUA_BOLEH)  # tepat satu per nama
    status = dict(centang)
    assert status["OSN_BANK_KALIMAT"] is True and status["honor_guru_aktif"] is True
    assert status["FUNNEL_AKTIF"] is False
    assert "belajar" not in _area_terbuka(isi)  # area tertutup, tetapi centangnya tetap di dalam form
    assert 'name="OSN_BANK_KALIMAT"' in _area(isi, "belajar")


def test_area_terbuka_bawaan_hanya_penjualan_dan_pendaftaran():
    isi = _bagian().tabel
    assert _area_terbuka(isi) == {"penjualan", "pendaftaran-layanan"}


def test_area_dengan_sakelar_terkunci_prasyarat_ikut_terbuka_dan_menampilkan_syarat():
    prasyarat = {"LATIHAN_HARIAN": ("Syarat sintetis untuk uji.",)}
    isi = _bagian(boleh=SEMUA_BOLEH - {"LATIHAN_HARIAN"}, prasyarat=prasyarat).tabel
    assert _area_terbuka(isi) == {"penjualan", "pendaftaran-layanan", "latihan-harian"}
    assert "Belum bisa dinyalakan:" in _baris(isi, ui.id_kartu("LATIHAN_HARIAN"))


def test_prasyarat_terpenuhi_atau_sakelar_hidup_tidak_membuka_area():
    prasyarat = {"LATIHAN_HARIAN": ("Syarat sintetis untuk uji.",)}
    hidup = _daftar(LATIHAN_HARIAN=fs.Sakelar("LATIHAN_HARIAN", True, 1, "db"))
    isi_hidup = _bagian(hidup, boleh=SEMUA_BOLEH - {"LATIHAN_HARIAN"}, prasyarat=prasyarat).tabel
    isi_kosong = _bagian(boleh=SEMUA_BOLEH - {"LATIHAN_HARIAN"}, prasyarat={"LATIHAN_HARIAN": ()}).tabel
    assert "latihan-harian" not in _area_terbuka(isi_hidup)
    assert "latihan-harian" not in _area_terbuka(isi_kosong)


def test_les_tak_terbaca_membuka_area_yang_memuat_barisnya():
    isi = _bagian(les=None).tabel
    assert {"panel-guru", "kelas-jadwal"} <= _area_terbuka(isi)


def test_baca_saja_tidak_membuka_area_karena_prasyarat():
    isi = _bagian(token=None, boleh=frozenset(), prasyarat={"LATIHAN_HARIAN": ("Syarat sintetis.",)}).tabel
    assert _area_terbuka(isi) == {"penjualan", "pendaftaran-layanan"}


def test_lencana_n_m_hidup_benar_per_area_dan_hijau_saat_semua_hidup():
    les = _nilai_les(honor_guru_aktif=True, notifikasi_guru_aktif=True)
    daftar = _daftar(FUNNEL_AKTIF=fs.Sakelar("FUNNEL_AKTIF", True, 1, "db"))
    isi = _bagian(daftar, les=les).tabel
    hidup = {"FUNNEL_AKTIF"} | {kunci for kunci, nilai in les.items() if nilai}
    for id_area, judul, anggota in ui.AREA:
        jumlah = sum(1 for nama in anggota if nama in hidup)
        kelas = " bien" if jumlah == len(anggota) else ""
        teks = '<h2>%s</h2><span class="admin-badge%s">%d/%d hidup</span>' % (
            html.escape(judul), kelas, jumlah, len(anggota))
        assert teks in isi, id_area
    assert '<span class="admin-badge bien">2/2 hidup</span>' in isi  # area Panel Guru


def test_tombol_i_punya_aria_label_dan_isi_lipatan_lengkap():
    daftar = _daftar(OSN_BANK_KALIMAT=fs.Sakelar("OSN_BANK_KALIMAT", True, 3, "db"))
    isi = _bagian(daftar).tabel
    info = reg.info("OSN_BANK_KALIMAT")
    baris = _baris(isi, ui.id_kartu("OSN_BANK_KALIMAT"))
    label_info = html.escape("Apa yang terjadi saat mati? (%s)" % info.label, quote=True)
    assert 'class="admin-sakelar-info" data-info' in baris
    assert 'aria-label="%s"' % label_info in baris
    assert 'title="Apa yang terjadi saat mati?"' in baris
    assert "<b>Saat hidup:</b> " + html.escape(info.dampak, quote=True) in baris
    assert "<b>Saat mati:</b> " + html.escape(info.akibat_mati, quote=True) in baris
    assert "Revisi" not in baris and "Nilai ini" not in baris


def test_tombol_i_sakelar_les_menuju_aturan_les_hanya_bila_ada_angkanya():
    isi = _bagian().tabel
    baris = _baris(isi, ui.id_baris("honor_guru_aktif"))
    label_info = html.escape("Apa yang terjadi saat mati? (%s)" % pl.DEFINISI["honor_guru_aktif"][2], quote=True)
    assert 'aria-label="%s"' % label_info in baris
    for kunci in ui.KUNCI_LES:
        ada_tautan = "Angka aturannya diatur di" in _baris(isi, ui.id_baris(kunci))
        assert ada_tautan is sakelar_les_teks.teks(kunci).ada_angka, kunci


def test_baris_turunan_menjorok_dan_induk_valid():
    isi = _bagian().tabel
    for anak, induk in ui.INDUK.items():
        assert ui.URUTAN.index(induk) < ui.URUTAN.index(anak), anak
        baris = _baris(isi, _id(anak))
        assert 'class="admin-sakelar-baris admin-sakelar-anak"' in baris, anak
        assert TANDA_ANAK in baris, anak
    induk_baris = _baris(isi, ui.id_kartu("FUNNEL_AKTIF"))
    assert 'class="admin-sakelar-baris"' in induk_baris and "admin-sakelar-anak" not in induk_baris


def test_induk_yang_tampil_setelah_anak_ditolak_saat_validasi(monkeypatch):
    monkeypatch.setitem(ui.INDUK, "PESANAN_TRANSFER_AKTIF", "PAKET_BELAJAR")
    with pytest.raises(RuntimeError):
        ui._periksa_induk(ui.URUTAN)


def test_sakelar_pensiun_tanpa_kartu_dan_tanpa_penanda_rilis_materi():
    # Gerbang materi, cetak ringkas, dan sepuluh sakelar les dipensiunkan 15 Des 2026: tidak tampil, tidak bisa dikirim.
    isi = _bagian().tabel
    assert "admin-sakelar-rilis" not in isi and "admin-sakelar-catatan" not in isi
    for nama in fs.NAMA_PENSIUN + pl.KUNCI_PENSIUN:
        assert 'id="%s"' % ui.id_kartu(nama) not in isi and 'id="%s"' % ui.id_baris(nama) not in isi, nama
        assert 'name="%s"' % nama not in isi, nama
        assert nama not in ui.URUTAN, nama


def test_data_label_dan_data_akibat_ter_escape_untuk_sakelar_les(monkeypatch):
    kunci = "honor_guru_aktif"
    jenis, bawaan, _label, batas = pl.DEFINISI[kunci]
    monkeypatch.setitem(pl.DEFINISI, kunci, (jenis, bawaan, XSS, batas))
    isi = _bagian(les=_nilai_les(**{kunci: True})).tabel
    escaped = html.escape(XSS, quote=True)
    assert XSS not in isi
    assert 'data-label="%s"' % escaped in isi
    akibat = html.escape(sakelar_les_teks.teks(kunci).akibat_mati, quote=True)
    assert 'data-akibat="%s: %s"' % (escaped, akibat) in isi
    assert 'data-cari="%s"' % html.escape(XSS.lower(), quote=True) in isi


def test_data_label_dan_data_akibat_ter_escape_untuk_sakelar_fitur(monkeypatch):
    info_asli = reg.info

    def info_palsu(nama):
        info = info_asli(nama)
        label = XSS if nama == "OSN_BANK_KALIMAT" else info.label
        return types.SimpleNamespace(label=label, dampak=info.dampak, akibat_mati=info.akibat_mati)

    monkeypatch.setattr(reg, "info", info_palsu)
    daftar = _daftar(OSN_BANK_KALIMAT=fs.Sakelar("OSN_BANK_KALIMAT", True, 1, "db"))
    isi = _bagian(daftar).tabel
    escaped = html.escape(XSS, quote=True)
    assert XSS not in isi
    akibat = html.escape(info_asli("OSN_BANK_KALIMAT").akibat_mati, quote=True)
    assert 'data-akibat="%s: %s"' % (escaped, akibat) in isi
    assert 'data-label="%s"' % escaped in isi


def test_baca_saja_tanpa_form_dialog_reauth_dan_bar_tetapi_filter_tetap():
    bagian_baca = _bagian(token=None, boleh=frozenset())
    isi = bagian_baca.tabel
    for terlarang in ("<form", "<dialog", 'name="reauth"', "data-bar", "data-tinjau", 'type="checkbox"'):
        assert terlarang not in isi, terlarang
    assert 'data-filter="semua"' in isi and 'type="search"' in isi
    assert 'data-filter="berubah"' not in isi  # tidak ada yang bisa diubah, jadi tanpa pil Belum disimpan
    assert "Tampilan baca-saja" in bagian_baca.catatan


def test_filter_menghitung_semua_hidup_dan_mati():
    daftar = _daftar(FUNNEL_AKTIF=fs.Sakelar("FUNNEL_AKTIF", True, 1, "db"))
    isi = _bagian(daftar).tabel
    hidup = 1 + sum(1 for kunci in ui.KUNCI_LES if NILAI_LES_BAWAAN[kunci])
    total = len(ui.URUTAN)
    assert "Semua %d" % total in isi
    assert "Hidup %d" % hidup in isi
    assert "Mati %d" % (total - hidup) in isi
    assert "Belum disimpan 0" in isi


def test_satu_reauth_dan_satu_tombol_simpan_di_form_termasuk_dialog():
    isi = _bagian().tabel
    tubuh = POLA_FORM.search(isi).group(1)
    assert tubuh.count('name="reauth"') == 1 and isi.count('name="reauth"') == 1
    assert tubuh.count('type="submit"') == 1 and tubuh.count(">Simpan perubahan</button>") == 1
    assert tubuh.index("<dialog") < tubuh.index('class="admin-kartu admin-sakelar-simpan"') < tubuh.index("</dialog>")
    assert 'id="tinjau-sakelar"' in tubuh and "data-daftar-ubah" in tubuh


def test_operasional_dua_panel_sakelar_dan_layanan():
    isi = launch.operasional(_ringkas(), "", "", sakelar=_bagian(),
                             pendaftaran='<section id="pendaftaran">P</section>',
                             status_rekening="terisi", pendaftaran_dibuka=True)
    panel_sakelar = isi.split('id="panel-sakelar"', 1)[1].split('id="panel-layanan"', 1)[0]
    panel_layanan = isi.split('id="panel-layanan"', 1)[1]
    assert 'id="sakelar"' in panel_sakelar and 'id="kesiapan"' not in panel_sakelar
    for id_ in ("kesiapan", "pembayaran", "pendaftaran", "dukungan"):
        assert 'id="%s"' % id_ in panel_layanan and 'id="%s"' % id_ not in panel_sakelar, id_
    assert isi.count('role="tab"') == 2 and "Sakelar (%d)" % len(ui.URUTAN) in isi
    assert 'class="admin-tab-sakelar" role="tablist"' in isi and 'aria-label="Bagian Pengaturan layanan" hidden' in isi


def test_umpan_pendaftaran_dan_dukungan_tampil_di_panel_layanan():
    bagian_daftar = _bagian(hasil="pendaftaran_tersimpan")
    assert bagian_daftar.umpan_balik == "" and "Pengaturan pendaftaran mandiri tersimpan." in bagian_daftar.umpan_pendaftaran
    isi = launch.operasional(_ringkas(), "", "", feedback="Kontak dukungan tersimpan.", sakelar=bagian_daftar)
    panel_sakelar = isi.split('id="panel-sakelar"', 1)[1].split('id="panel-layanan"', 1)[0]
    panel_layanan = isi.split('id="panel-layanan"', 1)[1]
    assert "Pengaturan pendaftaran mandiri tersimpan." in panel_layanan
    assert "Pengaturan pendaftaran mandiri tersimpan." not in panel_sakelar
    assert "Kontak dukungan tersimpan." in panel_layanan
    umpan_sakelar = _bagian(hasil="tersimpan")
    assert "Pengaturan tersimpan." in umpan_sakelar.umpan_balik and umpan_sakelar.umpan_pendaftaran == ""


def test_skrip_konfirmasi_memakai_dialog_tanpa_window_confirm():
    skrip = ui.SKRIP_KONFIRMASI_SAKELAR
    assert "window.confirm" not in skrip and "showModal" in skrip
    # Enter di form dicegat agar simpan selalu lewat dialog tinjau.
    assert "addEventListener('submit'" in skrip and "ev.preventDefault();bukaTinjau();" in skrip
    assert '"form": "form-sakelar"' in skrip and "document.getElementById(KONFIG.form)" in skrip
    assert "</script" not in skrip.lower()


@pytest.fixture()
def db_sakelar_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


def test_csp_halaman_sakelar_mengizinkan_tepat_skrip_yang_dikirim(db_sakelar_tmp, transfer):
    """Skrip sakelar (tinjau dan tab) harus berhash di CSP; hash yang tak cocok diblokir browser tanpa galat terlihat."""
    # Arrange
    admin = login_admin(transfer)

    # Act
    kode, isi, kepala = minta_admin(transfer, "/admin/sakelar", admin)

    # Assert
    assert kode == 200
    skrip = re.findall(r"<script>(.*?)</script>", isi, re.S)[-1]
    assert ui.SKRIP_KONFIRMASI_SAKELAR in skrip
    csp = next(v for k, v in kepala.items() if k.lower() == "content-security-policy")
    hash_skrip = base64.b64encode(hashlib.sha256(skrip.encode()).digest()).decode()
    assert "'sha256-%s'" % hash_skrip in csp

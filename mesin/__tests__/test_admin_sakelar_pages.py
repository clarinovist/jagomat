"""Renderer murni halaman admin sakelar fitur: satu form untuk semua area (KP-36), escape, status, sumber,
baca-saja, dan prasyarat. Kontrak: satu form #form-sakelar, satu centang per sakelar yang bisa diubah, satu sandi,
satu tombol simpan; sakelar yang prasyaratnya belum terpenuhi tidak dicentang.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_sakelar_pages as ui  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import sakelar_registry as reg  # noqa: E402
from admin_rekening_pages import KEADAAN_BELUM_DIPASANG, KEADAAN_TERISI  # noqa: E402

XSS = '"><script>alert(1)</script>'
TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
SEMUA_BOLEH = frozenset(fs.NAMA_SAKELAR) | frozenset(ui.KUNCI_LES)
POLA_FORM = re.compile(r'<form id="form-sakelar"[^>]*>(.*?)</form>', re.S)
POLA_CENTANG = re.compile(r'<input type="checkbox" name="(\w+)" value="1"( checked)?((?: data-\w+="[^"]*")*)>')


def _daftar(**ganti):
    dasar = {nama: fs.Sakelar(nama, False, 0, "env") for nama in fs.NAMA_SAKELAR}
    dasar.update(ganti)
    return tuple(dasar[nama] for nama in fs.NAMA_SAKELAR)


def _nilai_les(**ganti):
    dasar = {kunci: data[1] for kunci, data in pl.DEFINISI.items()}
    dasar.update(ganti)
    return dasar


def _semua(daftar, token=TOKEN, *, boleh=SEMUA_BOLEH, les=None, prasyarat=None, hasil=None):
    """Seluruh markup bagian sakelar (tabel, umpan balik, catatan) untuk satu keadaan."""
    b = ui.bagian(daftar, boleh=boleh, token=token, les=_nilai_les() if les is None else les,
                  prasyarat=prasyarat, hasil=hasil)
    return b.tabel + b.umpan_balik + b.catatan + b.catatan_teknis + b.galat_les


def _baris(isi, id_):
    """Satu baris sakelar berdasarkan id jangkarnya (s-... untuk fitur, s-les-... untuk Pengaturan les)."""
    cocok = re.search(r'<li class="admin-sakelar-baris[^"]*" id="%s"[^>]*>.*?</div></li>' % re.escape(id_), isi, re.S)
    assert cocok is not None, "baris %s tidak dirender" % id_
    return cocok.group(0)


def _centang(isi):
    """{nama: dicentang} untuk setiap centang di dalam form tunggal."""
    cocok = POLA_FORM.search(isi)
    assert cocok is not None
    return {nama: bool(ada) for nama, ada, _akibat in POLA_CENTANG.findall(cocok.group(1))}


def test_setiap_sakelar_punya_label_status_sumber_revisi_dan_dampak():
    daftar = _daftar(OSN_CETAK_RINGKAS=fs.Sakelar("OSN_CETAK_RINGKAS", True, 3, "db"))
    isi = _semua(daftar, None)
    for nama in fs.NAMA_SAKELAR:
        assert reg.info(nama).label in isi and reg.info(nama).dampak in isi
    hidup_bawaan = {kunci for kunci, data in pl.DEFINISI.items() if data[0] == pl.BOOL and data[1] is True}
    assert len(hidup_bawaan) == 4  # Ruang Anak les, cek ulang, jadwal tetap, antrean WA
    assert isi.count('<span class="admin-sakelar-status">Hidup</span>') == 1 + len(hidup_bawaan)
    assert isi.count('<span class="admin-sakelar-status">Mati</span>') == len(ui.URUTAN) - 1 - len(hidup_bawaan)
    # Sumber dan revisi hanya di lipatan "Apa yang terjadi saat mati?", bukan di baris status.
    assert "diatur admin di halaman ini. Revisi 3." in _baris(isi, ui.id_kartu("OSN_CETAK_RINGKAS"))
    assert isi.count("nilai bawaan server, belum pernah diubah di sini. Revisi 0.") == len(fs.NAMA_SAKELAR) - 1
    for jargon in ("Admin (DB)", "Env (belum diatur admin)", "Sumber:"):
        assert jargon not in isi


def test_satu_tabel_per_area_di_dalam_satu_form():
    isi = _semua(_daftar())
    assert isi.count('class="admin-kartu admin-sakelar-area"') == len(ui.AREA) and "<table" not in isi
    assert len(POLA_FORM.findall(isi)) == 1


def test_satu_form_berisi_satu_sandi_dan_satu_tombol_simpan():
    tubuh = POLA_FORM.search(_semua(_daftar())).group(1)
    assert tubuh.count('name="reauth"') == 1
    assert tubuh.count(">Simpan perubahan</button>") == 1
    assert tubuh.count('name="csrf"') == 1 and tubuh.count('name="tinjauan"') == 1


def test_setiap_sakelar_yang_bisa_diubah_punya_satu_centang_dan_tidak_ada_field_asing():
    isi = _semua(_daftar())
    centang = _centang(isi)
    assert set(centang) == SEMUA_BOLEH
    tubuh = POLA_FORM.search(isi).group(1)
    nama_input = set(re.findall(r'name="(\w+)"', tubuh))
    assert nama_input <= SEMUA_BOLEH | {"csrf", "tinjauan", "reauth"}
    assert not {"nama", "target_id", "aksi", "aktif", "target_revisi"} & nama_input


def test_centang_hidup_dan_akibat_mati_hanya_untuk_sakelar_yang_sedang_hidup():
    daftar = _daftar(OSN_CETAK_RINGKAS=fs.Sakelar("OSN_CETAK_RINGKAS", True, 2, "db"))
    isi = _semua(daftar)
    assert re.search(r'name="OSN_CETAK_RINGKAS" value="1" checked data-akibat="', isi)
    assert re.search(r'name="FUNNEL_AKTIF" value="1" data-label="[^"]*">', isi)  # mati: tanpa checked/data-akibat
    assert not re.search(r'name="FUNNEL_AKTIF" value="1"[^>]* (checked|data-akibat)', isi)


def test_prasyarat_belum_terpenuhi_tanpa_centang_dan_tombol_nonaktif():
    boleh = SEMUA_BOLEH - {ui.TRANSFER}
    prasyarat = {ui.TRANSFER: (ui.COPY_BELUM_FUNNEL,)}
    isi = _semua(_daftar(), boleh=boleh, prasyarat=prasyarat)
    assert 'name="PESANAN_TRANSFER_AKTIF"' not in isi
    baris = _baris(isi, ui.id_kartu(ui.TRANSFER))
    assert "disabled" in baris and "Belum bisa dinyalakan:" in baris
    assert "Cek Kemampuan dan Paket Coba" in baris


def test_tanpa_token_tampilan_baca_saja_tanpa_form_dan_tanpa_centang():
    isi = _semua(_daftar(), None, boleh=frozenset())
    assert "<form" not in isi and 'name="reauth"' not in isi and 'type="checkbox"' not in isi
    assert "Masuk melalui formulir" in isi
    assert ui.COPY_TANPA_SESI in isi


def test_sakelar_les_centang_mengikuti_nilai_berlaku():
    isi = _semua(_daftar(), les=_nilai_les(panel_guru_aktif=True, cek_ulang_aktif=False))
    centang = _centang(isi)
    assert centang["panel_guru_aktif"] is True and centang["cek_ulang_aktif"] is False


def test_les_tak_terbaca_jujur_tanpa_menebak_mati():
    b = ui.bagian(_daftar(), boleh=SEMUA_BOLEH, token=TOKEN, les=None)
    assert "Tidak bisa dibaca" in b.tabel
    assert b.galat_les and "Sakelar Pengaturan les belum bisa dibaca" in b.galat_les
    assert "panel_guru_aktif" not in _centang(b.tabel)


def test_hasil_tak_dikenal_tidak_menampilkan_umpan_balik():
    assert ui.bagian(_daftar(), boleh=SEMUA_BOLEH, token=TOKEN, hasil="sembarang").umpan_balik == ""
    assert 'role="status"' in ui.bagian(_daftar(), boleh=SEMUA_BOLEH, token=TOKEN, hasil="tersimpan").umpan_balik


def test_nilai_dinamis_di_escape():
    isi = _semua(_daftar(), (XSS, XSS))
    assert XSS not in isi
    assert html.escape(XSS, quote=True) in isi


def test_status_hidup_mati_menonjol_dan_istilah_teknis_hilang():
    isi = _semua(_daftar())
    assert 'admin-sakelar-teks-mati" aria-hidden="true">Mati<' in isi and 'admin-sakelar-teks-hidup" aria-hidden="true">Hidup<' in isi
    assert "Sumber:" not in isi and "Admin (DB)" not in isi


def _checklist(rekening, qris_tutup, transfer_aktif):
    return ui.checklist_transfer(rekening=rekening, qris_tutup=qris_tutup, transfer_aktif=transfer_aktif)


def _status_langkah(isi):
    """[(kelas status, teks)] per langkah bernomor."""
    return [(m.group(1), m.group(2)) for m in re.finditer(
        r'<li class="admin-langkah-item (\S+)"><div class="admin-langkah-isi"><strong>(.*?)</strong>', isi)]


def test_checklist_transfer_semua_belum():
    isi = _checklist("kosong", False, False)
    assert isi.count('<li class="admin-langkah-item') == 3 and "<ol" in isi
    assert [s for s, _t in _status_langkah(isi)] == ["belum", "belum", "belum"]
    assert 'href="/admin/pesanan/rekening">Isi di halaman rekening</a>' in isi
    assert 'href="#pembayaran">Pembayaran QRIS</a>' in isi
    assert 'href="#%s">Pembayaran transfer rekening</a>' % ui.id_kartu(ui.TRANSFER) in isi
    assert "<form" not in isi and "<button" not in isi


def test_checklist_transfer_sebagian_selesai():
    isi = _checklist(KEADAAN_TERISI, False, False)
    assert [s for s, _t in _status_langkah(isi)] == ["selesai", "belum", "belum"]
    assert "Lihat atau ubah rekening" in isi and "QRIS masih terbuka" in isi


def test_checklist_transfer_semua_selesai():
    isi = _checklist(KEADAAN_TERISI, True, True)
    assert [s for s, _t in _status_langkah(isi)] == ["selesai", "selesai", "selesai"]
    assert isi.count('admin-badge bien">Selesai<') == 3 and "QRIS sudah tertutup" in isi and "Sudah menyala" in isi


def test_checklist_transfer_skema_rekening_belum_dipasang_jujur_dan_tanpa_tautan():
    isi = _checklist(KEADAAN_BELUM_DIPASANG, True, False)
    assert _status_langkah(isi)[0][0] == "belum"
    assert "belum dipasang operator" in isi and 'href="/admin/pesanan/rekening"' not in isi


def test_checklist_transfer_status_tak_terbaca_bukan_selesai():
    isi = _checklist(None, None, False)
    assert [s for s, _t in _status_langkah(isi)] == ["tak-tahu", "tak-tahu", "belum"]
    assert isi.count("Belum bisa diperiksa") == 2


def test_halaman_galat_jujur_tanpa_form_dan_tanpa_path():
    isi = ui.halaman_galat()
    assert 'role="alert"' in isi and "<form" not in isi and "/data/" not in isi and ".db" not in isi


def test_registry_seed_env_memetakan_semua_nama_ke_bool_dan_env_tak_sah_jadi_false(monkeypatch):
    monkeypatch.setenv("OSN_CETAK_RINGKAS", "1")
    monkeypatch.setenv("OSN_BANK_KALIMAT", "bukan-nol-satu")
    monkeypatch.setenv("FUNNEL_AKTIF", " 1 ")
    monkeypatch.setenv("OSN_CEK_BLUEPRINT", "1")
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "bukan-nol-satu")
    monkeypatch.setenv("OSN_MATEMATIKA_AWAL", "bukan-nol-satu")
    monkeypatch.delenv("PESANAN_TRANSFER_AKTIF", raising=False)
    monkeypatch.delenv("OSN_LOMBA", raising=False)
    monkeypatch.delenv("DAFTAR_AKUN_ANAK", raising=False)
    monkeypatch.delenv("LATIHAN_HARIAN", raising=False)
    monkeypatch.delenv("PAKET_BELAJAR", raising=False)
    monkeypatch.delenv("DAFTAR_GURU", raising=False)
    monkeypatch.delenv("OSN_MATERI_DASAR", raising=False)
    monkeypatch.delenv("OSN_LOMBA_SASMO", raising=False)
    seed = reg.seed_env()
    assert set(seed) == set(fs.NAMA_SAKELAR) and all(type(v) is bool for v in seed.values())
    assert seed == {"FUNNEL_AKTIF": True, "PESANAN_TRANSFER_AKTIF": False,
                    "OSN_CETAK_RINGKAS": True, "OSN_BANK_KALIMAT": False, "OSN_LOMBA": False,
                    "DAFTAR_AKUN_ANAK": False, "LATIHAN_HARIAN": False, "PAKET_BELAJAR": False,
                    "DAFTAR_GURU": False, "OSN_CEK_BLUEPRINT": True, "OSN_DASAR_LENGKAP": True,
                    "OSN_BILANGAN_SEKOLAH": False, "OSN_MATEMATIKA_AWAL": False, "OSN_MATERI_DASAR": False,
                    "OSN_LOMBA_SASMO": False}


def test_navigasi_admin_memuat_sakelar_fitur_di_grup_sistem():
    import admin_pages
    assert ("operasional", "Pengaturan layanan", "/admin/sakelar") in admin_pages.SECTION
    assert ("sakelar", "Sakelar fitur", "/admin/sakelar") in admin_pages.SECTION
    assert "sakelar" in dict(admin_pages.GRUP_SECTION)["Sistem"]
    assert "operasional" not in [sid for _g, daftar in admin_pages.GRUP_SECTION for sid in daftar]
    assert "sakelar" in admin_pages.SECTION_LOKAL
    # Id lama "operasional" tetap sah dan menyorot butir Sakelar fitur.
    for section in ("sakelar", "operasional"):
        isi = admin_pages.halaman_admin(section, "", pengguna="Pengelola").decode()
        assert isi.count('<a href="/admin/sakelar" aria-current="page">') == 2  # desktop + seluler
        assert '<strong>Sakelar fitur</strong>' in isi


def test_registry_info_lengkap_dan_nama_asing_ditolak():
    for nama in fs.NAMA_SAKELAR:
        info = reg.info(nama)
        assert info.label.strip() and info.dampak.strip().endswith(".")
    with pytest.raises(KeyError):
        reg.info("PENDAMPING_AKTIF")


def test_setiap_baris_sakelar_punya_satu_saklar_dan_penjelasan_terlipat():
    isi = _semua(_daftar())
    for nama in fs.NAMA_SAKELAR:
        baris = _baris(isi, ui.id_kartu(nama))
        assert baris.count('type="checkbox"') == 1, nama
        label_info = html.escape("Apa yang terjadi saat mati? (%s)" % reg.info(nama).label, quote=True)
        assert 'class="admin-sakelar-info" data-info aria-expanded="false"' in baris, nama
        assert 'aria-label="%s"' % label_info in baris, nama
        assert 'id="ket-%s" hidden' % ui.id_kartu(nama) in baris, nama


def test_kepala_area_menampilkan_jumlah_hidup_per_area():
    isi = _semua(_daftar(OSN_CETAK_RINGKAS=fs.Sakelar("OSN_CETAK_RINGKAS", True, 2, "db")))
    assert '<h2>Penjualan</h2><span class="admin-badge">0/3 hidup</span>' in isi
    assert '<h2>Kelas &amp; jadwal</h2><span class="admin-badge">1/4 hidup</span>' in isi
    assert '<h2>Pesan</h2><span class="admin-badge bien">1/1 hidup</span>' in isi

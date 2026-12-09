"""Kartu langkah 3 di /murid/paket mengikuti mockup 8 Des 2026 (plan docs/plan/2026-12-08-pilih-jadwal-ikut-mockup.md).

Data sintetis. Markup Private diuji lewat fungsi murni; Mini lewat HTTP nyata. Kontrak POST tidak berubah:
Mini {token, kelompok}, Private {token, pilihan}.
"""
from __future__ import annotations

import datetime
import html
import re
import shutil
import sqlite3
import subprocess
from types import SimpleNamespace

import pytest

import admin_store
import jadwal_dasar as jd
import jadwal_private_otomatis as oto
import jadwal_store as js
import kapasitas_baca as kb
import kelas_murid_http
import kelas_pages as kp
import kelas_pilih_komponen as kpk
import kelas_private_pages as priv
import pengaturan_les
import web
from jadwal_private_pola_aturan import NAMA_HARI
from kelas_alur_kit import lunaskan, siapkan_jadwal
from kelas_http_kit import JPEG, M, buat_dan_unggah, halaman, jam, kidup, kmati, minta_mentah, server, token  # noqa: F401
from test_jadwal_pilih_http import _aktifkan, _kelompok, siap, teks  # noqa: F401

JADWAL = M + "/jadwal"
KELOMPOK_PENUH = "klp_" + "1" * 32
KELOMPOK_BEBAS = "klp_" + "2" * 32


def _tok(aksi: str) -> str:
    return "tok-" + aksi


def _pil(hari_a: int, hari_b: int, jam_: str, status: str = "ada") -> oto.Pilihan:
    return oto.Pilihan(hari_a, hari_b, jam_, status, "2026-12-10")


def _kel(nama: str, kid: str, penuh: bool = False) -> SimpleNamespace:
    return SimpleNamespace(kelompok_id=kid, nama=nama, hari_jam="Selasa, 09.00", penuh=penuh, sisa=3,
                           mulai="2026-11-24")


def _saran_kode(isi: str) -> list:
    saran = isi.split('class="lg-saran"', 1)[1].split('class="lg-chips"', 1)[0]
    return re.findall(r'data-kode="([^"]+)"', saran)


# --- Private (fungsi murni) ---------------------------------------------------------------

def test_saran_maksimal_tiga_pasangan_dengan_jam_terdekat_17_lebih_dulu():
    # Arrange
    bisa = [_pil(0, 2, "16:00"), _pil(1, 3, "17:00"), _pil(2, 4, "17:00", "hampir"),
            _pil(0, 4, "19:00"), _pil(2, 5, "15:00")]
    # Act
    isi = priv.kartu_otomatis(bisa, _tok, None, nama_anak="Anak Alfa")
    # Assert
    assert _saran_kode(isi) == ["1-3-17:00", "0-2-16:00", "2-5-15:00"]


def test_kartu_private_berjudul_dan_bertombol_seperti_mockup():
    # Arrange
    bisa = [_pil(1, 3, "17:00")]
    # Act
    isi = priv.kartu_otomatis(bisa, _tok, None)
    # Assert
    assert "<h2>Pilih jadwal private</h2>" in isi
    assert "Pembayaran terverifikasi. Sekarang pilih jadwal." in isi
    assert ">Kunci jadwal</button>" in isi and "Kunci jadwal ini" not in isi


def test_pilihan_penuh_tidak_tampil_sebagai_saran_maupun_jam():
    bisa = [_pil(0, 2, "16:00", "penuh"), _pil(1, 3, "17:00")]
    isi = priv.kartu_otomatis(bisa, _tok, None)
    assert "0-2-16:00" not in isi and _saran_kode(isi) == ["1-3-17:00"]


def test_form_kunci_hanya_punya_name_token_dan_pilihan_menuju_rute_otomatis():
    isi = priv.kartu_otomatis([_pil(1, 3, "17:00")], _tok, None)
    assert isi.count('name="') == 2
    assert 'name="token" value="tok-jadwal_private_otomatis"' in isi
    assert 'name="pilihan" value="1-3-17:00"' in isi
    assert f'action="{priv.RUTE_OTOMATIS}"' in isi
    assert priv.COPY_OTOMATIS_KUNCI in teks(isi)


def test_chip_hari_sen_sab_dan_hari_tanpa_pilihan_nonaktif():
    isi = priv.kartu_otomatis([_pil(0, 2, "16:00")], _tok, None)
    chip = {m.group(1): m.group(0) for m in re.finditer(r'<button type="button" class="lg-chip" data-hari="(\d)"[^>]*>', isi)}
    assert sorted(chip) == ["0", "1", "2", "3", "4", "5"]
    assert "disabled" not in chip["0"] and "disabled" in chip["1"] and "disabled" not in chip["2"]


def test_chip_jam_di_luar_pasangan_terpilih_disembunyikan():
    isi = priv.kartu_otomatis([_pil(1, 3, "17:00"), _pil(0, 2, "16:00")], _tok, None)
    assert 'data-kode="1-3-17:00" data-pasangan="1-3" aria-pressed="true">' in isi
    assert 'data-kode="0-2-16:00" data-pasangan="0-2" aria-pressed="false" hidden>' in isi


def test_materi_awal_tampil_hanya_bila_diberikan():
    dengan = teks(priv.kartu_otomatis([_pil(1, 3, "17:00")], _tok, None, nama_anak="Anak Alfa", materi_awal="Pecahan"))
    tanpa = teks(priv.kartu_otomatis([_pil(1, 3, "17:00")], _tok, None))
    assert "Materi awal: Pecahan." in dengan and "Materi awal" not in tanpa


def test_tanpa_pilihan_tersedia_tampil_kabar_tanpa_form():
    isi = priv.kartu_otomatis([_pil(1, 3, "17:00", "penuh")], _tok, None)
    assert "<form" not in isi and priv.COPY_OTOMATIS_KOSONG in teks(isi)


def test_tanpa_pilihan_kotak_admin_tidak_bertanya_jam_penuh_dan_tidak_dobel():
    # Arrange: semua jam penuh, nomor admin tersedia
    pilihan = [_pil(1, 3, "17:00", "penuh")]

    # Act
    isi = priv.kartu_otomatis(pilihan, _tok, "https://wa.me/620000000000")
    t = teks(isi)

    # Assert: judul kotak = ajakan ke admin, bukan pertanyaan jam penuh; kalimat "Hubungi admin" hanya sekali (tautan)
    assert priv.COPY_OTOMATIS_ADMIN_JUDUL not in t
    assert "<b>Atur jadwal dengan admin</b>" in isi and ">Hubungi admin</a>" in isi
    assert t.count("Hubungi admin") == 1 and t.count("24 jam") == 1


def test_dengan_pilihan_kotak_admin_tetap_bertanya_jam_penuh():
    isi = teks(priv.kartu_otomatis([_pil(1, 3, "17:00")], _tok, "https://wa.me/620000000000"))
    assert priv.COPY_OTOMATIS_ADMIN_JUDUL in isi and priv.COPY_OTOMATIS_ADMIN in isi


def test_nama_anak_dan_materi_di_escape():
    isi = priv.kartu_otomatis([_pil(1, 3, "17:00")], _tok, None, nama_anak="<script>x</script>", materi_awal="<b>p</b>")
    assert "<script>x" not in isi and "<b>p</b>" not in isi


# --- Komponen bersama (kelas_pilih_komponen) ----------------------------------------------

def test_info_hijau_meng_escape_teks():
    isi = kpk.info_hijau("<i>x</i>")
    assert "<i>x</i>" not in isi and "&lt;i&gt;x&lt;/i&gt;" in isi and "by-info-hijau" in isi


def test_kotak_admin_tanpa_tautan_tanpa_anchor():
    assert "<a " not in kpk.kotak_admin("Judul", "Kalimat", None, "Atur")


def test_kotak_admin_tautan_di_escape_dan_dibuka_tab_aman():
    isi = kpk.kotak_admin("Judul", "Kalimat", "/admin/x?a=1&b=2", "Atur")
    assert 'href="/admin/x?a=1&amp;b=2"' in isi
    assert 'target="_blank"' in isi and 'rel="noopener noreferrer"' in isi


def test_skrip_pilih_satu_blok_skrip():
    assert kpk.SKRIP_PILIH_JADWAL.startswith("<script>") and kpk.SKRIP_PILIH_JADWAL.endswith("</script>")
    assert kpk.SKRIP_PILIH_JADWAL.count("<script") == 1


@pytest.mark.skipif(shutil.which("node") is None, reason="node tidak ada di PATH")
def test_skrip_pilih_lolos_pemeriksaan_sintaks_node(tmp_path):
    berkas = tmp_path / "skrip.js"
    berkas.write_text(kpk.SKRIP_PILIH_JADWAL.removeprefix("<script>").removesuffix("</script>"), encoding="utf-8")
    hasil = subprocess.run(["node", "--check", str(berkas)], capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr


# --- Mini (kelas_pages, fungsi murni) -----------------------------------------------------

def test_kartu_kelompok_meng_escape_nama_dan_token_per_kelompok():
    isi = kp._kartu_kelompok(_kel("<b>Mini</b>", KELOMPOK_BEBAS), _tok, frozenset(), {}, True)
    assert "<b>Mini</b>" not in isi and "&lt;b&gt;Mini&lt;/b&gt;" in isi
    assert f'data-token="tok-jadwal_pilih:{KELOMPOK_BEBAS}" checked>' in isi


def test_daftar_mini_radio_terbuka_pertama_terpilih_dan_penuh_tanpa_token():
    urut = [_kel("Mini A", KELOMPOK_PENUH, penuh=True), _kel("Mini B", KELOMPOK_BEBAS)]
    isi = kp._daftar_mini(urut, _tok, frozenset(), {}, "Anak", None)
    assert f'value="{KELOMPOK_PENUH}" disabled>' in isi
    assert f'name="token" value="tok-jadwal_pilih:{KELOMPOK_BEBAS}"' in isi
    assert f'value="{KELOMPOK_BEBAS}" data-token="tok-jadwal_pilih:{KELOMPOK_BEBAS}" checked>' in isi
    assert isi.count(f'action="{JADWAL}"') == 1


def test_daftar_mini_semua_penuh_tanpa_form_dan_tanpa_token():
    isi = kp._daftar_mini([_kel("Mini A", KELOMPOK_PENUH, penuh=True)], _tok, frozenset(), {}, "Anak", None)
    assert "<form" not in isi and 'name="token"' not in isi
    assert kp.COPY_SEMUA_PENUH in teks(isi)


# --- Mini (HTTP nyata) --------------------------------------------------------------------

def test_daftar_mini_satu_form_satu_gabung_dan_token_kelompok_pertama(siap):
    _aktifkan(siap, siap.a)
    kid_a = _kelompok("Mini A")
    _kelompok("Mini B")
    isi = halaman(siap, siap.a)
    assert teks(isi).count("Gabung kelompok") == 1
    assert isi.count(f'action="{JADWAL}"') == 1
    assert isi.count('data-token="') == 2
    assert f'name="token" value="{token(siap.a.akun, "jadwal_pilih:" + kid_a)}"' in isi
    assert re.search(r'value="%s" data-token="[^"]+" checked>' % kid_a, isi)


def test_kirim_tanpa_js_memakai_token_dan_kelompok_dari_field_terpilih(siap):
    _aktifkan(siap, siap.a)
    _kelompok("Mini A")
    form = halaman(siap, siap.a)
    form = form[form.index('class="lg-kel-form"'):]
    tok = re.search(r'name="token" value="([^"]+)"', form).group(1)
    kid = re.search(r'name="kelompok" value="([^"]+)" data-token="[^"]+" checked>', form).group(1)
    kode, _isi, tajuk = minta_mentah(siap, JADWAL, siap.a.akun, {"token": tok, "kelompok": kid})
    assert (kode, tajuk["Location"]) == (303, M + "/terdaftar?kode=mini")


def test_kartu_mini_menyebut_hari_dan_jam_kelompok(siap):
    _aktifkan(siap, siap.a)
    _kelompok()
    hari = NAMA_HARI[datetime.date(2026, 11, 24).weekday()]
    t = html.unescape(teks(halaman(siap, siap.a)))
    assert re.search(rf"{hari}(?: & \w+)?, 09\.00", t)


def test_csp_memuat_hash_skrip_pilih_saat_kartu_mini_tampil(siap):
    _aktifkan(siap, siap.a)
    _kelompok()
    kode, _isi, tajuk = minta_mentah(siap, M, siap.a.akun)
    hash_skrip = web._hash_skrip(web._isi_skrip(kpk.SKRIP_PILIH_JADWAL))
    assert kode == 200 and hash_skrip in tajuk["Content-Security-Policy"]


def test_csp_tanpa_hash_skrip_pilih_saat_tanpa_kartu(siap):
    kode, _isi, tajuk = minta_mentah(siap, M, siap.a.akun)
    hash_skrip = web._hash_skrip(web._isi_skrip(kpk.SKRIP_PILIH_JADWAL))
    assert kode == 200 and hash_skrip not in tajuk["Content-Security-Policy"]


# --- Private otomatis hidup (HTTP nyata; sakelar Pengaturan les dinyalakan hanya di test ini) ---

GURU_OTOMATIS = "akun_" + "5" * 32


@pytest.fixture()
def otomatis_hidup(monkeypatch):
    asli = pengaturan_les.nilai
    monkeypatch.setattr(pengaturan_les, "nilai",
                        lambda kunci: True if kunci == "private_otomatis_aktif" else asli(kunci))
    blok = {GURU_OTOMATIS: tuple((hari, 900, 1080) for hari in range(1, 7))}   # ISO: 1 = Senin .. 6 = Sabtu
    monkeypatch.setattr(kb, "guru_aktif", lambda: {g: g[-4:] for g in blok})
    monkeypatch.setattr(kb, "linimasa_guru", lambda ids: {g: ((None, b),) for g, b in blok.items() if g in ids})


def test_private_otomatis_hidup_tampil_lalu_kunci_dengan_field_apa_adanya(siap, otomatis_hidup):
    siapkan_jadwal()
    lunaskan(buat_dan_unggah(siap, siap.a, "private"))
    kode, isi, tajuk = minta_mentah(siap, M, siap.a.akun)
    hash_skrip = web._hash_skrip(web._isi_skrip(kpk.SKRIP_PILIH_JADWAL))
    assert kode == 200 and f'action="{priv.RUTE_OTOMATIS}"' in isi
    assert kpk.SKRIP_PILIH_JADWAL in isi and hash_skrip in tajuk["Content-Security-Policy"]
    form = isi[isi.index('class="lg-jp"'):]
    tok = re.search(r'name="token" value="([^"]+)"', form).group(1)
    pilihan = re.search(r'name="pilihan" value="([^"]+)"', form).group(1)
    kode_kunci = minta_mentah(siap, priv.RUTE_OTOMATIS, siap.a.akun, {"token": tok, "pilihan": pilihan})[0]
    assert kode_kunci == 303


# --- Private otomatis: sesudah kunci, layar Terdaftar Private (sama dengan Mini) -------------

def _form_kunci(siap, murid):
    isi = minta_mentah(siap, M, murid.akun)[1]
    form = isi[isi.index('class="lg-jp"'):]
    return re.search(r'name="token" value="([^"]+)"', form).group(1), re.search(r'name="pilihan" value="([^"]+)"', form).group(1)


def _kunci_private(siap, murid, token, pilihan):
    return minta_mentah(siap, priv.RUTE_OTOMATIS, murid.akun, {"token": token, "pilihan": pilihan})


def _jumlah_penempatan():
    with js.buka(admin_store.BAWAAN) as kon:
        return kon.execute("SELECT COUNT(*) FROM jadwal_penempatan").fetchone()[0]


def _gagal_baca(*_a):
    raise sqlite3.OperationalError("baca gagal")


def test_kunci_private_otomatis_arahkan_ke_terdaftar_private(siap, otomatis_hidup):
    siapkan_jadwal()
    lunaskan(buat_dan_unggah(siap, siap.a, "private"))
    tok, pilihan = _form_kunci(siap, siap.a)
    kode, _isi, tajuk = _kunci_private(siap, siap.a, tok, pilihan)
    assert (kode, tajuk["Location"]) == (303, M + "/terdaftar?kode=private")
    kode_terdaftar, isi, _ = minta_mentah(siap, M + "/terdaftar?kode=private", siap.a.akun)
    assert kode_terdaftar == 200 and "sudah dikunci" in teks(isi)


@pytest.mark.parametrize("pengganti", [lambda *_a: None, _gagal_baca], ids=["belum-terdaftar", "baca-gagal"])
def test_kunci_private_tetap_tersimpan_dan_ke_daftar_paket_bila_terdaftar_tak_terbaca(siap, otomatis_hidup, monkeypatch, pengganti):
    siapkan_jadwal()
    lunaskan(buat_dan_unggah(siap, siap.a, "private"))
    tok, pilihan = _form_kunci(siap, siap.a)
    monkeypatch.setattr(kelas_murid_http, "_data_terdaftar", pengganti)
    kode, _isi, tajuk = _kunci_private(siap, siap.a, tok, pilihan)
    assert (kode, tajuk["Location"]) == (303, M)
    assert _jumlah_penempatan() == 1


def _jam_penuh(*_a, **_k):
    raise jd.JadwalPenuh()


def test_kunci_private_jam_penuh_tetap_409_tanpa_pengalihan(siap, otomatis_hidup, monkeypatch):
    """Jam penuh saat dikunci: 409 berpesan, tanpa pengalihan dan tanpa penempatan (rebutan nyata ada di test_jadwal_private_otomatis)."""
    siapkan_jadwal()
    lunaskan(buat_dan_unggah(siap, siap.a, "private"))
    tok, pilihan = _form_kunci(siap, siap.a)
    monkeypatch.setattr(oto, "kunci_order", _jam_penuh)
    kode, isi, tajuk = _kunci_private(siap, siap.a, tok, pilihan)
    assert kode == 409 and "Location" not in tajuk and "baru saja penuh" in teks(isi)
    assert _jumlah_penempatan() == 0

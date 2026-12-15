"""Tabel Event lomba (E1) dan tampilan baca-saja event arsip (E2). Data sintetis; tanpa data anak nyata.

Render diuji langsung lewat `admin_lomba_pages`; jumlah anak dan tautan Lihat diuji lewat HTTP nyata.
"""
from __future__ import annotations

import datetime
import re

import admin_lomba_pages as halaman
from cek_http_kit import server, tambah_anak  # noqa: F401
from test_admin_lomba import (  # noqa: F401
    ID_CORE, ID_LAIN, RUTE, _cookie_admin, _get, _tambah_event)

HARI_INI = datetime.date(2026, 12, 2)
ID_ARSIP = "arsip_uji_lomba"
KOLOM_TABEL = ["Event", "Tanggal lomba", "Bank soal", "Anak", "Status"]
POLA_TH = re.compile(r"<th[^>]*>([^<]*)</th>")
POLA_BARIS = re.compile(r"<tr>.*?</tr>", re.S)


def _event(id_event, nama, status, tanggal=None, keterangan=""):
    return {
        "id": id_event, "nama": nama, "nama_pendek": "Pendek", "tanggal": tanggal, "status": status,
        "keterangan": keterangan, "bank_id": None, "kelas_min": 1, "kelas_maks": 3, "target_harian": 2,
        "durasi_latihan_detik": 900, "durasi_simulasi_detik": 3600, "tampil_hitung_mundur": 1,
        "jumlah_soal": 10, "jumlah_isian": 2, "isian_simulasi": 5,
    }


def _tokens(baris):
    return {"ubah": "t-ubah", "status": {t: "t-" + t for t in ("draf", "aktif", "arsip") if t != baris["status"]}}


def _baris_html(isi, id_event):
    """Baris tabel yang memuat tautan event `id_event` (Ubah atau Lihat)."""
    for baris in POLA_BARIS.findall(isi):
        if f'href="{RUTE}/{id_event}"' in baris:
            return baris
    raise AssertionError("baris %s tidak ada di tabel" % id_event)


def _tombol_simpan(isi):
    return [t for t in re.findall(r"<button[^>]*>[^<]*</button>", isi) if "Simpan" in t]


# --- E1: tabel daftar (pages) -------------------------------------------------------------------

def test_tabel_memakai_lima_kolom_dalam_satu_tabel():
    isi = halaman.halaman_daftar([_event("aktif_uji", "Aktif Uji", "aktif", "2026-12-12")], {}, HARI_INI)

    assert isi.count("<table") == 1
    assert POLA_TH.findall(isi) == KOLOM_TABEL


def test_urutan_aktif_draf_arsip_dan_tanggal_di_dalam_setiap_status():
    baris = [
        _event("arsip_uji", "Arsip Uji", "arsip", "2026-11-21"),
        _event("draf_uji", "Draf Uji", "draf", "2027-03-06"),
        _event("aktif_awal", "Aktif Awal", "aktif", "2026-12-12"),
        _event("aktif_akhir", "Aktif Akhir", "aktif", "2026-12-20"),
    ]

    isi = halaman.halaman_daftar(baris, {}, HARI_INI)

    posisi = [isi.index(nama) for nama in ("Aktif Awal", "Aktif Akhir", "Draf Uji", "Arsip Uji")]
    assert posisi == sorted(posisi)


def test_tanggal_format_hari_singkat_dan_hari_lagi_hanya_untuk_aktif_atau_draf_masa_depan():
    baris = [
        _event("aktif_uji", "Aktif Uji", "aktif", "2026-12-12"),
        _event("draf_uji", "Draf Uji", "draf", "2027-03-06"),
        _event("arsip_uji", "Arsip Uji", "arsip", "2026-11-21"),
        _event("hari_ini_uji", "Hari Ini Uji", "aktif", "2026-12-02"),
        _event("tanpa_uji", "Tanpa Uji", "draf", None),
    ]

    isi = halaman.halaman_daftar(baris, {}, HARI_INI)

    assert "Sab, 12 Des 2026" in _baris_html(isi, "aktif_uji") and "10 hari lagi" in _baris_html(isi, "aktif_uji")
    assert "Sab, 6 Mar 2027" in _baris_html(isi, "draf_uji") and "94 hari lagi" in _baris_html(isi, "draf_uji")
    assert "Sab, 21 Nov 2026" in _baris_html(isi, "arsip_uji")
    assert "hari lagi" not in _baris_html(isi, "arsip_uji")
    assert "hari lagi" not in _baris_html(isi, "hari_ini_uji")
    assert "Tanpa tanggal" in _baris_html(isi, "tanpa_uji") and "hari lagi" not in _baris_html(isi, "tanpa_uji")


def test_keterangan_tampil_baris_kecil_dan_jumlah_anak_sesuai_isi_peta():
    baris = [
        _event("aktif_uji", "Grand Final Uji", "aktif", "2026-12-12", keterangan="Penyelenggara Uji"),
        _event("draf_uji", "Draf Uji", "draf"),
    ]

    isi = halaman.halaman_daftar(baris, {"aktif_uji": 4}, HARI_INI)

    assert '<small class="admin-meta">Penyelenggara Uji</small>' in _baris_html(isi, "aktif_uji")
    assert re.search(r'data-l="Anak" data-angka>4</td>', _baris_html(isi, "aktif_uji"))
    assert re.search(r'data-l="Anak" data-angka>0</td>', _baris_html(isi, "draf_uji"))


def test_aksi_ubah_untuk_aktif_dan_draf_lihat_untuk_arsip():
    baris = [
        _event("aktif_uji", "Aktif Uji", "aktif", "2026-12-12"),
        _event("draf_uji", "Draf Uji", "draf"),
        _event("arsip_uji", "Arsip Uji", "arsip", "2026-11-21"),
    ]

    isi = halaman.halaman_daftar(baris, {}, HARI_INI)

    assert f'href="{RUTE}/aktif_uji"' in _baris_html(isi, "aktif_uji") and f'href="{RUTE}/draf_uji"' in _baris_html(isi, "draf_uji")
    assert f'href="{RUTE}/arsip_uji"' in _baris_html(isi, "arsip_uji") and "Aksi" not in _baris_html(isi, "arsip_uji")


def test_kalimat_alur_status_tampil_di_bawah_tabel():
    isi = halaman.halaman_daftar([_event("aktif_uji", "Aktif Uji", "aktif")], {}, HARI_INI)

    assert ("Status: Draf (belum tampil ke siapa pun) → Aktif (anak bisa berlatih) → "
            "Arsip (setelah tanggal lomba; riwayat anak tetap tersimpan).") in isi


def test_daftar_kosong_menampilkan_pesan_tanpa_tabel():
    isi = halaman.halaman_daftar([], {}, HARI_INI)

    assert "Belum ada event lomba" in isi
    assert "<table" not in isi


def test_kartu_bank_judul_punya_elemen_sendiri_terpisah_dari_ringkasan():
    """Regresi: judul 'Bank soal' dulu <b> inline yang menempel ke ringkasan ("Bank soalLomba Level 1")."""
    ringkas = {"nama": "Lomba Level 1", "jenis": 3, "sebaran": []}

    isi = halaman.halaman_daftar([], {}, HARI_INI, ringkas)
    kartu = re.search(r'<section[^>]*id="bank-ringkas"[^>]*>(.*?)</section>', isi, re.S).group(1)

    assert kartu.startswith("<h2>Bank soal</h2><p ")
    assert "<b>Bank soal</b>" not in kartu


def test_nama_event_di_tabel_tautan_teks_bukan_tombol():
    isi = halaman.halaman_daftar([_event("aktif_uji", "Aktif Uji", "aktif", "2026-12-12")], {}, HARI_INI)

    assert f'<a class="admin-tautan-teks" href="{RUTE}/aktif_uji">' in _baris_html(isi, "aktif_uji")


# --- E3: tombol simpan (pages) ------------------------------------------------------------------

def test_form_baru_punya_simpan_sebagai_draf_di_depan_lalu_simpan_dan_aktifkan():
    isi = halaman.halaman_baru(halaman.nilai_baru_kosong(), "t-baru")

    assert _tombol_simpan(isi) == [
        '<button class="admin-tombol" type="submit">Simpan sebagai draf</button>',
        '<button class="admin-tombol" type="submit" name="tujuan" value="aktif">Simpan dan aktifkan</button>',
    ]


def test_form_ubah_event_aktif_hanya_punya_simpan_perubahan():
    baris = _event("aktif_uji", "Aktif Uji", "aktif")

    isi = halaman.halaman_ubah(baris, halaman.nilai_dari_baris(baris), _tokens(baris))

    assert _tombol_simpan(isi) == ['<button class="admin-tombol" type="submit">Simpan perubahan</button>']


def test_form_ubah_event_draf_punya_dua_tombol_simpan():
    baris = _event("draf_uji", "Draf Uji", "draf")

    isi = halaman.halaman_ubah(baris, halaman.nilai_dari_baris(baris), _tokens(baris))

    assert _tombol_simpan(isi) == [
        '<button class="admin-tombol" type="submit">Simpan sebagai draf</button>',
        '<button class="admin-tombol" type="submit" name="tujuan" value="aktif">Simpan dan aktifkan</button>',
    ]


# --- E2: arsip baca-saja (pages) ----------------------------------------------------------------

def test_event_arsip_tampil_baca_saja_tanpa_form_ubah_dan_tanpa_tombol_simpan():
    baris = _event(ID_ARSIP, "Arsip Uji", "arsip", "2026-11-21", keterangan="Penyelenggara Uji")

    isi = halaman.halaman_ubah(baris, halaman.nilai_dari_baris(baris), _tokens(baris))

    assert f'action="{RUTE}/{ID_ARSIP}"' not in isi
    assert _tombol_simpan(isi) == []
    assert halaman.COPY_ARSIP_BACA in isi
    assert "Penyelenggara Uji" in isi and "Sab, 21 Nov 2026" in isi
    assert f'action="{RUTE}/{ID_ARSIP}/status"' in isi


# --- HTTP: jumlah anak dan Lihat -----------------------------------------------------------------

def _seed_penugasan(server, siswa_id, id_event, aktif):
    with server.buka() as kon:
        kon.execute(
            "INSERT INTO lomba_penugasan(siswa_id, paket_id, aktif, diubah_epoch, diubah_oleh) "
            "VALUES (?, ?, ?, 1, 'uji')", (siswa_id, id_event, aktif))


def test_daftar_http_menghitung_penugasan_aktif_per_event_saja(server):
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    anak = [tambah_anak(server, "Anak Uji %d" % indeks, "guru", 4) for indeks in range(3)]
    _seed_penugasan(server, anak[0], ID_CORE, 1)
    _seed_penugasan(server, anak[1], ID_CORE, 1)
    _seed_penugasan(server, anak[2], ID_CORE, 0)
    _seed_penugasan(server, anak[2], ID_LAIN, 1)

    # Act
    kode, isi, _tajuk = _get(server, RUTE, cookie)

    # Assert
    assert kode == 200
    assert re.search(r'data-l="Anak" data-angka>2</td>', _baris_html(isi, ID_CORE))
    assert re.search(r'data-l="Anak" data-angka>1</td>', _baris_html(isi, ID_LAIN))


def test_arsip_http_punya_tautan_lihat_dan_halaman_tanpa_form_ubah(server):
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_ARSIP, "arsip")

    # Act
    kode, isi, _tajuk = _get(server, RUTE, cookie)
    kode_halaman, isi_halaman, _tajuk = _get(server, f"{RUTE}/{ID_ARSIP}", cookie)

    # Assert
    assert kode == 200 and f'href="{RUTE}/{ID_ARSIP}"' in _baris_html(isi, ID_ARSIP)
    assert kode_halaman == 200
    assert f'action="{RUTE}/{ID_ARSIP}"' not in isi_halaman
    assert f'action="{RUTE}/{ID_ARSIP}/status"' in isi_halaman
    assert halaman.COPY_ARSIP_BACA in isi_halaman

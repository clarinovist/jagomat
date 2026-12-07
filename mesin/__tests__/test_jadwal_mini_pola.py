"""Kelompok Mini pola dua hari (P9-4b, KP-42): aturan murni, buat lewat HTTP, pratinjau, libur tetap, ringkasan jadwal.

Data sintetis. Bukti mutation (guard tanggal-pola dan tanggal 8 pertemuan) dijalankan di salinan terisolasi.
"""
from __future__ import annotations

import re
import subprocess

import pytest

import jadwal_admin_http as ah
import jadwal_admin_pages as ui
import jadwal_dasar as jd
import jadwal_libur as libur
import jadwal_mini_aksi
import jadwal_mini_pola as pola
from admin_pesanan_kit import minta_admin
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_jadwal_admin_http import (KELOMPOK, TAUTAN, _baris, _guru, _token, admin, siap)  # noqa: F401

KINI = "2026-11-20T03:00:00"  # Jumat 10.00 WIB
SELASA = "2026-12-08"
SENIN = "2026-12-07"


# --- aturan murni -----------------------------------------------------------------------------

def test_pola_selasa_jumat_dari_selasa_sama_dengan_offset_lama():
    baru = pola.rencana(SELASA, "09:00", 1, 4, KINI)
    assert baru == jd.delapan_pertemuan("2026-12-08T02:00:00")


def test_pola_bebas_senin_rabu_urut_kalender_delapan_tanggal():
    hasil = pola.rencana(SENIN, "16:30", 0, 2, KINI)
    assert [jd.tanggal_jam_wib(w)[0] for w in hasil] == [
        "2026-12-07", "2026-12-09", "2026-12-14", "2026-12-16", "2026-12-21", "2026-12-23", "2026-12-28", "2026-12-30"]
    assert {jd.tanggal_jam_wib(w)[1] for w in hasil} == {"16:30"}


def test_urutan_hari_tidak_memengaruhi_hasil():
    assert pola.rencana(SENIN, "09:00", 2, 0, KINI) == pola.rencana(SENIN, "09:00", 0, 2, KINI)


@pytest.mark.parametrize("hari", [(1, 1), (-1, 2), (0, 7), ("1", 2), (1.0, 2), (True, 2), (None, 2)])
def test_hari_tidak_sah_ditolak(hari):
    with pytest.raises(jd.JadwalTidakSah):
        pola.periksa_hari(*hari)


def test_tanggal_mulai_di_luar_hari_pola_ditolak():
    with pytest.raises(jd.JadwalTidakSah):
        pola.rencana(SELASA, "09:00", 0, 2, KINI)  # Selasa bukan Senin/Rabu


def test_tanggal_lampau_ditolak():
    with pytest.raises(jd.JadwalTidakSah):
        pola.rencana("2026-11-17", "09:00", 1, 4, KINI)


def test_libur_tetap_hanya_lima_tanggal():
    assert libur.nama_libur("2026-12-25") == "Hari Natal"
    assert libur.nama_libur("2027-01-01") == "Tahun Baru"
    assert libur.nama_libur("2026-08-17") == "Hari Kemerdekaan"
    assert libur.nama_libur("2026-12-24") is None
    assert libur.nama_libur("bukan-tanggal") is None and libur.nama_libur(None) is None
    assert libur.atribut_data().count(";") == 4 and "12-25=Hari Natal" in libur.atribut_data()


# --- ringkasan jadwal --------------------------------------------------------------------------

def test_jadwal_ringkas_memakai_pertemuan_kedua_nyata():
    dasar = {"mulai_awal": "2026-12-07T02:00:00"}
    senin_rabu = {**dasar, "mulai_kedua": "2026-12-09T02:00:00"}
    assert ui.jadwal_ringkas(senin_rabu) == "Sen &amp; Rab 09.00"
    assert ui.jadwal_ringkas(dasar) == "Sen &amp; Kam 09.00"  # tanpa mulai_kedua: offset lama


# --- HTTP --------------------------------------------------------------------------------------

def _isi(admin, **ubah):
    data = _token(admin, "jadwal_kelompok_buat", {"section": "kelas_belajar"})
    data.update({"nama": "Mini Pola", "lokasi": TAUTAN, "guru_id": _guru(), "kuota": "5",
                 "tanggal": SENIN, "jam": "16:00", "hari1": "0", "hari2": "2"})
    data.update(ubah)
    return data


def _jumlah(tabel):
    return _baris("SELECT COUNT(*) AS n FROM %s" % tabel)[0]["n"]


def test_buat_pola_senin_rabu_menulis_delapan_sesi_sesuai_pola(siap, admin):
    kode, _, tajuk = minta_admin(siap, KELOMPOK, admin, _isi(admin))
    assert kode == 303
    kid = tajuk["Location"].split("id=")[1]
    sesi = _baris("SELECT ke,mulai FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke", (kid,))
    assert [jd.tanggal_jam_wib(x["mulai"]) for x in sesi][:4] == [
        ("2026-12-07", "16:00"), ("2026-12-09", "16:00"), ("2026-12-14", "16:00"), ("2026-12-16", "16:00")]
    assert [x["ke"] for x in sesi] == list(range(1, 9))


def test_buat_pola_tanggal_di_luar_hari_pola_ditolak_400_tanpa_tulis(siap, admin):
    kode, isi, _ = minta_admin(siap, KELOMPOK, admin, _isi(admin, tanggal=SELASA))
    assert kode == 400 and ah.COPY_ISIAN in isi
    assert _jumlah("jadwal_kelompok") == 0 and _jumlah("jadwal_pertemuan") == 0


@pytest.mark.parametrize("ubah", [{"hari2": "0"}, {"hari1": "7"}, {"hari1": "x"}, {"hari2": ""}, {"hari1": "-1"}])
def test_buat_pola_hari_tidak_sah_ditolak_400_tanpa_tulis(siap, admin, ubah):
    kode, _, _ = minta_admin(siap, KELOMPOK, admin, _isi(admin, **ubah))
    assert kode == 400
    assert _jumlah("jadwal_kelompok") == 0 and _jumlah("jadwal_pertemuan") == 0


def test_buat_pola_hanya_satu_hari_ditolak_tanpa_tulis(siap, admin):
    data = _isi(admin)
    data.pop("hari2")
    assert minta_admin(siap, KELOMPOK, admin, data)[0] == 400
    assert _jumlah("jadwal_kelompok") == 0


def test_buat_pola_isian_asing_ditolak_tanpa_tulis(siap, admin):
    assert minta_admin(siap, KELOMPOK, admin, _isi(admin, order_id="kor_" + "0" * 32))[0] == 400
    assert _jumlah("jadwal_kelompok") == 0


def test_buat_pola_klik_ganda_ditolak_409_tanpa_kembaran(siap, admin):
    assert minta_admin(siap, KELOMPOK, admin, _isi(admin))[0] == 303
    kode, _, _ = minta_admin(siap, KELOMPOK, admin, _isi(admin))
    assert kode == 409 and _jumlah("jadwal_kelompok") == 1 and _jumlah("jadwal_pertemuan") == 8


def test_isian_lama_tanpa_hari_tetap_memakai_offset_lama(siap, admin):
    data = _isi(admin, tanggal=SELASA)
    data.pop("hari1"), data.pop("hari2")
    kode, _, tajuk = minta_admin(siap, KELOMPOK, admin, data)
    assert kode == 303
    kid = tajuk["Location"].split("id=")[1]
    sesi = [x["mulai"] for x in _baris("SELECT mulai FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke", (kid,))]
    assert tuple(sesi) == jd.delapan_pertemuan("2026-12-08T09:00:00")


def test_form_buat_memuat_hari_pratinjau_dan_data_libur(siap, admin):
    _, isi, _ = minta_admin(siap, "/admin/kelas?buat=1", admin)
    assert 'name="hari1"' in isi and 'name="hari2"' in isi
    assert "data-pratinjau-jadwal" in isi and "Pratinjau pertemuan" in isi
    assert "12-25=Hari Natal" in isi and "data-libur-tetap" in isi
    assert isi.count('<option value="6">Minggu</option>') == 2


def test_daftar_meringkas_jadwal_pola_bebas(siap, admin):
    assert minta_admin(siap, KELOMPOK, admin, _isi(admin))[0] == 303
    _, isi, _ = minta_admin(siap, "/admin/kelas", admin)
    assert "Sen &amp; Rab 16.00" in isi


def test_detail_menandai_libur_tetap_pada_pertemuan_aktif(siap, admin):
    # Selasa 8 Des: 8, 11, 15, 18, 22, 25 (Natal), 29 Des, 1 Jan (Tahun Baru).
    kode, _, tajuk = minta_admin(siap, KELOMPOK, admin, _isi(admin, tanggal=SELASA, hari1="1", hari2="4"))
    assert kode == 303
    _, isi, _ = minta_admin(siap, KELOMPOK + "?id=" + tajuk["Location"].split("id=")[1], admin)
    assert "Libur nasional · cek ulang (Hari Natal)" in isi and "Libur nasional · cek ulang (Tahun Baru)" in isi
    assert len(re.findall(r"Libur nasional · cek ulang \(", isi)) == 2


def test_pertemuan_dibatalkan_tidak_ditandai_libur():
    sesi = [{"id": 1, "ke": 1, "mulai": "2026-12-25T02:00:00", "dibatalkan": 1}]
    assert "Libur nasional" not in ui._baris_sesi(sesi, None, None, bisa_ubah=False, rinci=True)
    sesi[0]["dibatalkan"] = 0
    assert "Libur nasional · cek ulang (Hari Natal)" in ui._baris_sesi(sesi, None, None, bisa_ubah=False, rinci=True)


def test_dua_buat_kelompok_pola_beda_hari_tidak_dianggap_kembar(siap, admin):
    assert minta_admin(siap, KELOMPOK, admin, _isi(admin))[0] == 303
    assert minta_admin(siap, KELOMPOK, admin, _isi(admin, nama="Mini Lain"))[0] == 303
    assert _jumlah("jadwal_kelompok") == 2


# --- pratinjau JS (node) -----------------------------------------------------------------------

def _jalankan_js(skrip: str) -> str:
    return subprocess.run(["node", "-e", skrip], capture_output=True, text=True, timeout=30, check=True).stdout


def test_skrip_pratinjau_menghitung_tanggal_dan_libur_sama_dengan_server():
    kode = ui.SKRIP_CEK_JADWAL
    awal = kode.index("var NAMA_HARI")
    akhir = kode.index("function ringkas(form)")
    potongan = kode[awal:akhir]
    uji = """
    %s
    var pola = [1, 4];
    var hasil = tanggalPertemuan(new Date("2026-12-08T00:00:00Z"), pola).map(function (t) { return t.toISOString().slice(0, 10); });
    console.log(JSON.stringify({hasil: hasil, hari: hariKe(new Date("2026-12-07T00:00:00Z"))}));
    """ % potongan
    import json
    keluar = json.loads(_jalankan_js(uji))
    server = [jd.tanggal_jam_wib(w)[0] for w in pola_server()]
    assert keluar["hasil"] == server and keluar["hari"] == 0


def pola_server():
    return pola.rencana(SELASA, "09:00", 1, 4, KINI)

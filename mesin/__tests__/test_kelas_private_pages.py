"""Kartu 'Jadwal Private' pola di sisi orang tua (murni render, data sintetis).

Keadaan menunggu tidak lagi langsung merender form: status + "Batalkan pilihan" + `<details>` "Ganti pilihan" yang
dicentang sesuai pilihan menunggu. Tanpa pengajuan atau setelah ditolak, form tampil biasa.
"""
import re

import jadwal_private_dasar as dsr
from jadwal_private_pola_aturan import Pola
import kelas_private_pages as priv

TOKEN = lambda aksi: "t"  # noqa: E731


def _teks(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def _pola(status: str = dsr.STATUS_DIAJUKAN, hari_a: int = 1, hari_b: int = 3, jam: str = "16:00") -> Pola:
    return Pola(1, "ord_" + "a" * 32, hari_a, hari_b, jam, status, "2026-11-25T03:00:00")


def test_tanpa_pengajuan_form_langsung_tampil_tanpa_details_ganti():
    html = priv.kartu_pola(None, TOKEN)
    assert "Hari (pilih 2)" in html and "Ganti pilihan" not in html and "<details" not in html
    assert 'action="/murid/paket/jadwal-private/pola"' in html


def test_setelah_ditolak_form_langsung_tampil_lagi():
    html = priv.kartu_pola(_pola(dsr.STATUS_DITOLAK), TOKEN)
    assert priv.COPY_POLA_DITOLAK in _teks(html)
    assert "Ganti pilihan" not in html and "Hari (pilih 2)" in html


def test_saat_menunggu_form_tertutup_di_details_dan_status_terlihat():
    html = priv.kartu_pola(_pola(), TOKEN)
    assert "menunggu persetujuan tim" in _teks(html)
    assert "Batalkan pilihan" in _teks(html)
    assert '<details class="lg-lain lg-ganti-st"><summary>Ganti pilihan</summary>' in html
    assert priv.COPY_POLA_GANTI_PERINGATAN in _teks(html)
    assert "Hari (pilih 2)" in html and html.count("<form ") == 2  # batal + form di dalam details


def test_form_ganti_dicentang_sesuai_pilihan_menunggu():
    html = priv.kartu_pola(_pola(hari_a=1, hari_b=4, jam="17:00"), TOKEN)
    for hari in dsr.HARI_BOLEH:
        centang = 'name="hari_%d" value="1" checked>' % hari
        assert (centang in html) is (hari in (1, 4)), hari
    for jam in dsr.JAM_BOLEH:
        centang = 'name="jam" value="%s" required checked>' % jam
        assert (centang in html) is (jam == "17:00"), jam


def test_form_biasa_tanpa_centang_awal():
    html = priv.kartu_pola(None, TOKEN)
    assert "checked>" not in html


def test_nama_anak_dan_guru_tidak_muncul():
    html = priv.kartu_pola(_pola(), TOKEN)
    for terlarang in ("murid-", "guru-", "akun_"):
        assert terlarang not in html

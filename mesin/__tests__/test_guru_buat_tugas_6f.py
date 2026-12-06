"""P6f: form Buat tugas v2 mengikuti mockup; server menerima untuk/topik/jumlah/tenggat dan kesulitan.

Kompetensi aktif (pilihan per topik, lihat test_guru_tugas_kompetensi); Tingkat kesulitan tiga pilihan (keputusan
3 Des 2026); Campur dibuang dari layar (keputusan Pemilik 7 Des 2026). Kelas tampilan saja dengan skrip berhash CSP.
"""
from __future__ import annotations

import re

import guru_panel_v2_browser as br
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_tugas_penilaian_v2 import berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

KINI = "2026-11-24T01:55:00"
RUTE = "/guru/tugas-penilaian?tab=buat"


def _form(isi: str) -> str:
    cocok = re.search(r'<form method="post" action="/guru/tugas-penilaian/buat"[^>]*>(.*?)</form>', isi, re.S)
    assert cocok, "form buat tugas v2 tidak ada"
    return cocok.group(1)


def test_form_v2_isian_mockup_dan_hanya_nama_yang_diterima_server(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    kode, isi, hdr = minta_mentah(server, RUTE, AKUN_A)
    assert kode == 200
    form = _form(isi)
    for label in ("Untuk", "Kelas", "Topik", "Kompetensi", "Tingkat kesulitan", "Jumlah soal", "Tenggat"):
        assert label in form, label
    assert set(re.findall(r'name="([^"]+)"', form)) == {
        "token", "untuk", "topik", "kompetensi", "jumlah", "tenggat", "kesulitan", "aksi"}
    assert "segera" not in form and "<select disabled>" not in form
    assert "Campur" not in form and 'type="button" disabled' not in form  # Campur dibuang (Pemilik 7 Des 2026)
    assert re.findall(r'name="jumlah" value="(\d+)"', form) == ["5", "8", "10", "15", "20", "30"]
    assert 'value="8" checked' in form
    assert re.findall(r'name="kesulitan" value="(\w+)"', form) == ["mudah", "sedang", "sulit"]
    assert 'value="sedang" checked' in form
    for label in ("Di bawah kelasnya", "Sesuai kelas", "Di atas kelasnya"):
        assert label in form, label
    assert 'value="privat:%s"' % jadwal["ord_beta"] in form
    assert jadwal["ord_delta"] not in form  # target guru B tidak ditawarkan
    assert br.SKRIP_KELAS_UNTUK in isi
    assert "'sha256-%s'" % br.HASH_KELAS_UNTUK in hdr.get("Content-Security-Policy", "")


def test_kelas_mengikuti_opsi_terpilih(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    _, isi, _ = minta_mentah(server, RUTE + "&untuk=kelompok:" + jadwal["kid_a"], AKUN_A)
    form = _form(isi)
    assert 'id="bt-kelas" value="Sesuai anggota kelompok"' in form
    assert re.search(r'value="kelompok:%s" data-kelas="Sesuai anggota kelompok" selected' % jadwal["kid_a"], form)

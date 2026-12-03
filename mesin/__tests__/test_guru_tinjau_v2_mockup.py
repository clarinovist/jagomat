"""Layar Tinjau sesi v2 seperti mockup panel-guru-diagnosis (4 Des 2026), data sintetis.

Invariant utama: tampilan v2 hanya menyusun ulang. Field form (nama, pilihan terpilih), rute POST tombol, dan palang
Enter harus sama dengan tampilan lama untuk sesi yang sama.
"""
from __future__ import annotations

import re

import pytest

import database
import guru_panel_http
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_anak_v2 import berkas_ekstra, dunia, v2_hidup  # noqa: F401

POLA = ("deret_aritmetika",) * 8
JAWAB = (None, "K", None, "H", None, "B", None, None)  # None = benar


def _sesi_tinjau(server, siswa: int, *, mode: str = "diagnostik", konfirmasi: bool = False) -> int:
    with server.buka() as kon:
        sesi_id = database.buat_sesi_dari_urutan(kon, siswa, 501, POLA, level="P3", mode=mode)
        for butir, kode in zip(database.isi_sesi(kon, sesi_id), JAWAB):
            jwb = butir["kunci"] if kode is None else "999"
            jid = database.simpan_jawaban(kon, butir["sesi_soal_id"], jwb, "aku tambah terus" if kode else "")
            database.simpan_diagnosis(kon, jid, kode is None, kode, kode)
        database.tandai_selesai(kon, sesi_id)
        if konfirmasi:
            database.konfirmasi_hasil(kon, sesi_id, "guru")
    return sesi_id


def _form(isi: str, sesi_id: int) -> str:
    awal = isi.index('<form id="form-koreksi-%d"' % sesi_id)
    return isi[awal:isi.index("</form>", awal)]


def _field(form: str) -> list:
    """Nama field (multiset) plus pilihan terpilih tiap select dan input yang tercentang."""
    nama = sorted(re.findall(r'\sname="([^"]+)"', form))
    terpilih = sorted(re.findall(r'<option value="([^"]*)"[^>]*\sselected', form))
    centang = sorted(re.findall(r'name="([^"]+)"[^>]*\schecked', form))
    return [nama, terpilih, centang]


def _buka(server, sesi_id: int) -> str:
    kode, isi, _ = server.minta("/sesi/%d" % sesi_id, auth=AKUN_A)
    assert kode == 200, isi[:300]
    return isi


@pytest.mark.parametrize("mode, konfirmasi", [("diagnostik", False), ("diagnostik", True), ("drill", False)])
def test_field_form_v2_sama_dengan_tampilan_lama(server, dunia, monkeypatch, mode, konfirmasi):
    sesi_id = _sesi_tinjau(server, dunia.beta, mode=mode, konfirmasi=konfirmasi)
    v2 = _buka(server, sesi_id)
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    lama = _buka(server, sesi_id)
    assert 'class="v2-soal v2-soal-t' in v2 and "v2-soal-t" not in lama
    assert _field(_form(v2, sesi_id)) == _field(_form(lama, sesi_id))


def test_tombol_dan_palang_enter_v2(server, dunia):
    sesi_id = _sesi_tinjau(server, dunia.beta)
    isi = _buka(server, sesi_id)
    palang = '<button type="submit" form="form-koreksi-%d" hidden disabled' % sesi_id
    assert isi.count(palang) == 1
    assert isi.index(palang) < isi.index('<form id="form-koreksi-%d"' % sesi_id)
    form = _form(isi, sesi_id)
    assert form.count('formaction="/sesi/%d/tinjauan"' % sesi_id) == 1
    assert form.count('formaction="/sesi/%d/konfirmasi"' % sesi_id) == 1
    assert 'class="koreksi-simpan-st"' not in isi


def test_isi_layar_seperti_mockup(server, dunia):
    sesi_id = _sesi_tinjau(server, dunia.beta)
    isi = _buka(server, sesi_id)
    assert "Tinjau sesi · Pola Bilangan" in isi
    assert '<strong class="v2-skor-b">5/8</strong>' in isi
    assert isi.count('class="v2-soal v2-soal-t salah') == 3
    assert "Soal 1, 3, 5, 7, dan 8 benar." in isi
    assert "<h2 class=\"v2-kh\">Arti kode</h2>" in isi and "Konfirmasi hasil</h2>" in isi
    assert "Foto kertas</h2>" in isi and 'href="/sesi/%d/lampiran"' % sesi_id in isi
    assert "Belum dikonfirmasi" in isi
    assert "&lt;time" not in isi


def test_sesi_terkonfirmasi_menawarkan_konfirmasi_ulang(server, dunia):
    sesi_id = _sesi_tinjau(server, dunia.beta, konfirmasi=True)
    isi = _buka(server, sesi_id)
    assert "Konfirmasi ulang hasil</button>" in isi and "Dikonfirmasi" in isi
    assert 'class="panduan-edit-hasil-st"' not in isi


def test_drill_tanpa_cara_dan_tanpa_kode_n(server, dunia):
    sesi_id = _sesi_tinjau(server, dunia.beta, mode="drill")
    form = _form(_buka(server, sesi_id), sesi_id)
    assert 'name="cara_' not in form
    assert '<option value="N"' not in form
    assert "Latihan cepat" in _buka(server, sesi_id)

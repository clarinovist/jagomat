"""Papan Kurikulum: enumerasi variasi (mahal saat cache dingin) hanya untuk kelas yang dibuka + pemanasan latar.

Kepala halaman (status semua kelas) dan Keterangan (tanda "belum dinyalakan") tidak boleh berubah. Data sintetis.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_kurikulum_merdeka_pages as ui  # noqa: E402
import kurikulum_kelas as kk  # noqa: E402
import kurikulum_kelas_hitung as hitung  # noqa: E402
import serve  # noqa: E402
from test_admin_http_c import SANDI_ADMIN, _login, _minta, server  # noqa: E402,F401


@pytest.fixture(autouse=True)
def _sakelar_mati(monkeypatch):
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "0")
    monkeypatch.delenv("OSN_MATEMATIKA_AWAL", raising=False)


@pytest.fixture
def catat_variasi(monkeypatch):
    """Ganti `_variasi_murni` dengan pencatat level; hasil asli tetap dipakai supaya halaman utuh."""
    asli = hitung._variasi_murni
    level = []

    def pencatat(topik_id, template_id, lvl):
        level.append(lvl)
        return asli(topik_id, template_id, lvl)

    monkeypatch.setattr(hitung, "_variasi_murni", pencatat)
    return level


def test_halaman_hanya_menghitung_variasi_kelas_yang_dibuka(server, catat_variasi):
    kode, isi, _ = _minta(server, "/admin/kurikulum?kelas=3", cookie=_login(server, "Admin-C", SANDI_ADMIN))
    assert kode == 200 and 'id="kelas-3"' in isi
    assert catat_variasi, "kelas 3 tetap dihitung variasinya"
    assert set(catat_variasi) == {hitung.level_kelas(3)}


def test_kepala_dan_keterangan_identik_dengan_hitung_penuh(monkeypatch):
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "0")  # ada template tertutup, jadi catatan "belum dinyalakan" teruji
    penuh = [b for k in kk.KELAS for b in hitung.ringkasan_kelas(k, {})]
    ringan = [b for k in kk.KELAS for b in hitung.ringkasan_kelas(k, {}, hitung_variasi=k.kelas == 1)]
    assert ui._kepala(ringan, True, 0, 3) == ui._kepala(penuh, True, 0, 3)
    assert ui._keterangan(ringan) == ui._keterangan(penuh)
    assert [b.variasi.tertutup for b in ringan] == [b.variasi.tertutup for b in penuh]
    assert [b.status for b in ringan] == [b.status for b in penuh]


def test_tanpa_hitung_variasi_generator_tidak_dipanggil(catat_variasi):
    hitung.ringkasan_kelas(kk.KELAS[1], {}, hitung_variasi=False)
    assert catat_variasi == []


def test_panaskan_mengisi_cache_semua_kelas(catat_variasi):
    jumlah = hitung.panaskan()
    assert jumlah == sum(len(k.bab) for k in kk.KELAS)
    assert set(catat_variasi) == {hitung.level_kelas(k.kelas) for k in kk.KELAS}


def test_pemanasan_latar_bisa_dimatikan_lewat_env(monkeypatch):
    monkeypatch.setenv(serve.ENV_PANASKAN_KURIKULUM, "0")
    assert serve.mulai_panaskan_kurikulum() is None


def test_pemanasan_latar_daemon_dan_galat_tidak_merambat(monkeypatch, capsys):
    monkeypatch.delenv(serve.ENV_PANASKAN_KURIKULUM, raising=False)

    def rusak():
        raise RuntimeError("rahasia-jangan-dicetak")

    monkeypatch.setattr(hitung, "panaskan", rusak)
    utas = serve.mulai_panaskan_kurikulum()
    assert utas is not None and utas.daemon
    utas.join(5)
    galat = capsys.readouterr().err
    assert "RuntimeError" in galat and "rahasia" not in galat

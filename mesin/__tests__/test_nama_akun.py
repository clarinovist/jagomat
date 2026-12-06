"""Nama login untuk id akun di panel admin: peta, akun terhapus, nilai bukan id, escape, dan galat baca."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import guru_status  # noqa: E402
import nama_akun  # noqa: E402

ID_A = "akun_" + "a" * 32
ID_B = "akun_" + "b" * 32
ID_TOMB = "akun_" + "c" * 32


def test_id_dikenal_menjadi_nama_dan_id_hilang_menjadi_akun_terhapus():
    peta = {ID_A: "admin"}
    assert nama_akun.nama(ID_A, peta) == "admin"
    assert nama_akun.nama(ID_B, peta) == "Akun terhapus (akun_bbbbbbbb)"


def test_nilai_bukan_id_dikembalikan_apa_adanya():
    for nilai in ("admin", "Tidak tercatat", "akun_pendek", "akun_" + "A" * 32):
        assert nama_akun.nama(nilai, {}) == nilai
    assert nama_akun.nama(None, {}) == ""


def test_nama_html_di_escape_dan_kosong_jadi_strip():
    assert nama_akun.nama_html(ID_A, {ID_A: "<b>x</b>"}) == "&lt;b&gt;x&lt;/b&gt;"
    assert nama_akun.nama_html("", {}) == "—"


def test_peta_semua_peran_tanpa_tombstone(monkeypatch):
    akun = [
        {"id_akun": ID_A, "pengguna": "admin", "peran": "admin"},
        {"id_akun": ID_B, "pengguna": "murid-contoh", "peran": "murid"},
        {"id_akun": ID_TOMB, "pengguna": nama_akun.AWALAN_TOMBSTONE + "x", "peran": "guru"},
        {"pengguna": "tanpa-id", "peran": "guru"},
        {"id_akun": "akun_" + "d" * 32, "pengguna": "  ", "peran": "guru"},
    ]
    monkeypatch.setattr(nama_akun.auth, "muat_akun", lambda: akun)
    assert nama_akun.peta() == {ID_A: "admin", ID_B: "murid-contoh"}
    assert nama_akun.nama(ID_TOMB) == "Akun terhapus (akun_cccccccc)"


def test_galat_baca_sandi_menjadi_peta_kosong(monkeypatch):
    def rusak():
        raise OSError("tak terbaca")
    monkeypatch.setattr(nama_akun.auth, "muat_akun", rusak)
    assert nama_akun.peta() == {}
    assert nama_akun.nama(ID_A) == "Akun terhapus (akun_aaaaaaaa)"


def test_awalan_tombstone_sama_dengan_guru_status():
    assert nama_akun.AWALAN_TOMBSTONE == guru_status.AWALAN_TOMBSTONE

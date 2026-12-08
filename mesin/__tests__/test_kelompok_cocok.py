"""Label "Cocok dengan Peta Kemampuan" di pilih kelompok Mini (P1 30 Nov 2026; data sintetis, server loopback)."""
from __future__ import annotations

import logging

import pytest

import guru_kelas
import kelompok_cocok as kc
import materi_topik
from test_jadwal_pilih_http import JUDUL, _aktifkan, _kelompok, siap, teks  # noqa: F401
from kelas_http_kit import halaman, kidup, kmati, jam, server  # noqa: F401

LABEL = "Cocok dengan Peta Kemampuan"


def test_materi_topik_ikut_blueprint_kelas_dan_menolak_wadah_atau_lainnya():
    assert materi_topik.materi_untuk_topik("statistika", 4) == {"data"}
    assert materi_topik.materi_untuk_topik("berhitung-sekolah", 4) == {"bilangan", "pecahan"}
    assert materi_topik.materi_untuk_topik("cek-blueprint", 4) == frozenset()
    assert materi_topik.materi_untuk_topik("lainnya") == frozenset()
    assert kc.label_topik("lainnya") == frozenset()
    assert "Data & diagram" in kc.label_topik("statistika", 5)


def test_mayoritas_seri_ikut_urutan_materi_dan_tanpa_data_none():
    assert kc.mayoritas(["Pecahan", "Bilangan dasar", None]) == "Bilangan dasar"
    assert kc.mayoritas(["Pecahan", "Pecahan", "Bilangan dasar"]) == "Pecahan"
    assert kc.mayoritas([None, None]) is None


def test_rentang_kelas_anggota():
    assert kc._kelas_masuk(4, [4, 5])
    assert not kc._kelas_masuk(3, [4, 5])
    assert kc._kelas_masuk(None, [4]) and kc._kelas_masuk(4, [None])


@pytest.fixture()
def dua_kelompok(siap, monkeypatch):
    _aktifkan(siap, siap.a)
    siap.k1 = _kelompok("Mini Data", tanggal="2026-11-24")
    siap.k2 = _kelompok("Mini Ukur", tanggal="2026-11-25")
    topik = {siap.k1: "statistika", siap.k2: "pengukuran"}
    monkeypatch.setattr(kc, "_topik_jurnal_terakhir", lambda kon, kid, kini: topik.get(kid))
    monkeypatch.setattr(guru_kelas, "kelas_siswa", lambda ids: {int(i): 4 for i in ids})
    return siap


def _blok(isi, nama):
    """Teks satu kelompok: dari namanya sampai tombol pilih (label tampil di bawah nama)."""
    t = teks(isi)
    awal = t.index(nama)
    akhir = [t.find(p, awal + 1) for p in ("Mini Data", "Mini Ukur", "Gabung kelompok")]
    return t[awal: min(i for i in akhir if i != -1)]


def test_label_hanya_di_kelompok_yang_fokusnya_sama_dengan_peta_anak(dua_kelompok, monkeypatch, caplog):
    monkeypatch.setattr(kc, "peta_pertama", lambda ids: {int(i): "Data & diagram" for i in ids})
    with caplog.at_level(logging.WARNING, logger="kelompok_cocok"):
        isi = halaman(dua_kelompok, dua_kelompok.a)
    t = teks(isi)
    assert JUDUL in t and t.count(LABEL) == 1
    assert LABEL in _blok(isi, "Mini Data") and LABEL not in _blok(isi, "Mini Ukur")
    assert t.index("Mini Data") < t.index("Mini Ukur")          # kelompok cocok naik ke atas (tetap pertama di sini)
    assert not caplog.records


def test_kelompok_cocok_naik_ke_atas_dan_urutan_lain_tetap(dua_kelompok, monkeypatch):
    monkeypatch.setattr(kc, "peta_pertama", lambda ids: {int(i): "Pengukuran" for i in ids})
    t = teks(halaman(dua_kelompok, dua_kelompok.a))
    assert LABEL in _blok(t, "Mini Ukur") and LABEL not in _blok(t, "Mini Data")
    assert t.index("Mini Ukur") < t.index("Mini Data")            # cocok didahulukan dari urutan asal


def test_anak_tanpa_peta_terbit_tanpa_label(dua_kelompok, monkeypatch, caplog):
    monkeypatch.setattr(kc, "peta_pertama", lambda ids: {int(i): None for i in ids})
    with caplog.at_level(logging.WARNING, logger="kelompok_cocok"):
        t = teks(halaman(dua_kelompok, dua_kelompok.a))
    assert JUDUL in t and LABEL not in t and not caplog.records


def test_kelompok_tanpa_jurnal_dan_tanpa_anggota_berpeta_tanpa_label(dua_kelompok, monkeypatch, caplog):
    monkeypatch.setattr(kc, "_topik_jurnal_terakhir", lambda kon, kid, kini: None)
    monkeypatch.setattr(kc, "peta_pertama", lambda ids: {int(i): "Data & diagram" for i in ids})
    with caplog.at_level(logging.WARNING, logger="kelompok_cocok"):
        t = teks(halaman(dua_kelompok, dua_kelompok.a))
    assert JUDUL in t and LABEL not in t and not caplog.records


def test_kelas_anak_di_luar_rentang_anggota_tanpa_label(dua_kelompok, monkeypatch):
    monkeypatch.setattr(kc, "peta_pertama", lambda ids: {int(i): "Data & diagram" for i in ids})
    monkeypatch.setattr(kc, "_anggota", lambda kon, kid: (999001,))
    anak = dua_kelompok.a.siswa_id
    monkeypatch.setattr(guru_kelas, "kelas_siswa", lambda ids: {int(i): (3 if int(i) == anak else 5) for i in ids})
    assert LABEL not in teks(halaman(dua_kelompok, dua_kelompok.a))


def test_galat_baca_tanpa_label_halaman_tetap_utuh(dua_kelompok, monkeypatch):
    def rusak(ids):
        raise RuntimeError("sintetis")
    monkeypatch.setattr(kc, "peta_pertama", rusak)
    t = teks(halaman(dua_kelompok, dua_kelompok.a))
    assert JUDUL in t and LABEL not in t

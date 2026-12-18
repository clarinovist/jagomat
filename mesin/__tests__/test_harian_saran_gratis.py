"""5c (P5, Kritis: akses harian): anak GRATIS hanya boleh MULAI kelas saran; ditegakkan di POST, bukan hanya UI.

Keputusan Pemilik 2 Des 2026 (KP-2, ikut mockup): saran = kelas pada profil anak (kelas yang sama dipakai cek kemampuan);
kelas lain dan Tantangan OSN berlabel "Jagoan Plus" tanpa tombol untuk anak gratis. Pelanggan Jagoan Plus dan murid les
(tanpa batas) bebas semua kelas. Tanpa saran dikenal = tidak ada yang dibatasi (tidak mengunci anak tanpa profil).
Sesi yang sudah berjalan tetap bisa dilanjutkan, dan kunci tingkat dari guru tidak dibatasi.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import akses_harian  # noqa: E402
import database  # noqa: E402
import harian_http  # noqa: E402
import harian_tingkat as ht  # noqa: E402
from test_harian_http import (  # noqa: E402,F401
    DASAR, MURID_DUA, MURID_SATU, _db, _get, _hapus_html, _mulai, _post, jam, server,
)

ID_AKUN = "akun_" + "a" * 32


def _profil(server, anak, kelas):
    with server.buka() as kon:
        kon.execute("INSERT INTO profil_belajar(siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1)", (anak, kelas))


def _cek_selesai(server, anak, skor, kelas=5, *, dengan_sesi=True):
    """Cek selesai; kelas cek tercatat lewat level sesinya (`P<kelas>`), seperti cek sungguhan."""
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, anak, 1, level="P%d" % kelas) if dengan_sesi else None
        kon.execute(
            "INSERT INTO cek_gratis(siswa_id, id_akun, sesi_id, setuju_pada, versi_notice, dibuat, selesai_pada, skor, "
            "kategori, ringkasan) VALUES (?, ?, ?, 't', 'v1', 't', 't', ?, 'Cukup baik', 'r')", (anak, ID_AKUN, sesi, skor))


def _tanpa_batas(monkeypatch):
    monkeypatch.setattr(akses_harian, "akses", lambda k, s, kini: akses_harian.Akses(True, "langganan", None))


def _jumlah_sesi(server):
    return _db(server, "SELECT COUNT(*) FROM harian_sesi")[0][0]


# --- POST: penegakan -------------------------------------------------------------------------------

@pytest.mark.parametrize("kode", ["t3", "t6", "osn-pemula", "osn-lanjut"])
def test_gratis_mulai_kelas_bukan_saran_ditolak_tanpa_sesi(server, kode):
    _profil(server, server.anak_satu, 5)

    hasil = _post(server, DASAR + "/mulai", {"tingkat": kode})

    assert hasil.kode == 303 and hasil.lokasi == DASAR
    assert _jumlah_sesi(server) == 0
    assert _db(server, "SELECT COUNT(*) FROM harian_soal")[0][0] == 0


def test_gratis_mulai_kelas_saran_diterima(server):
    _profil(server, server.anak_satu, 5)

    sesi = _mulai(server, "t5")

    assert _db(server, "SELECT tingkat, status FROM harian_sesi WHERE id=?", (sesi,)) == [("t5", "berjalan")]


@pytest.mark.parametrize("kode", ["t3", "t6", "osn-pemula"])
def test_tanpa_batas_bebas_semua_kelas(server, monkeypatch, kode):
    _profil(server, server.anak_satu, 5)
    _tanpa_batas(monkeypatch)

    sesi = _mulai(server, kode)

    assert _db(server, "SELECT tingkat FROM harian_sesi WHERE id=?", (sesi,)) == [(kode,)]


def test_sesi_berjalan_tetap_dilanjutkan_walau_bukan_saran(server, monkeypatch):
    """Langganan habis di tengah sesi: sesi non-saran yang sudah berjalan tidak dibuang atau diblokir."""
    _profil(server, server.anak_satu, 5)
    langganan = [True]
    monkeypatch.setattr(akses_harian, "akses", lambda k, s, kini: akses_harian.Akses(langganan[0], "langganan", None))
    sesi = _mulai(server, "t3")
    langganan[0] = False

    lagi = _post(server, DASAR + "/mulai", {"tingkat": "t3"})

    assert lagi.kode == 303 and lagi.lokasi.startswith("/murid/latihan-harian/sesi/%d" % sesi)
    assert _jumlah_sesi(server) == 1


def test_kunci_tingkat_guru_tidak_dibatasi(server, monkeypatch):
    _profil(server, server.anak_satu, 5)
    monkeypatch.setattr(harian_http.harian_kunci_store, "kunci_untuk", lambda kon, siswa_id: "t3")

    sesi = _mulai(server, "t6")  # form menyebut kelas non-saran; kunci guru yang menang dan tidak dibatasi

    assert _db(server, "SELECT tingkat FROM harian_sesi WHERE id=?", (sesi,)) == [("t3",)]


def test_tanpa_profil_tidak_ada_pembatasan(server):
    sesi = _mulai(server, "t3")

    assert _db(server, "SELECT tingkat FROM harian_sesi WHERE id=?", (sesi,)) == [("t3",)]


def test_pembatasan_per_anak_anak_lain_tidak_terpengaruh(server):
    _profil(server, server.anak_satu, 5)

    assert _post(server, DASAR + "/mulai", {"tingkat": "t3"}).lokasi == DASAR
    assert _mulai(server, "t2", MURID_DUA)  # anak dua tanpa profil: bebas
    assert _db(server, "SELECT siswa_id, tingkat FROM harian_sesi") == [(server.anak_dua, "t2")]


def test_saran_di_luar_daftar_tidak_mengunci_siapa_pun(server):
    with server.buka() as kon:
        assert ht.boleh_dimulai(kon, server.anak_satu, "t3", tanpa_batas=False) is True
    assert ht.saran_dikenal_kode("t7") is None
    assert ht.boleh_dimulai_dari_saran("t7", "t3") is True
    assert ht.boleh_dimulai_dari_saran("t5", "t3") is False
    assert ht.boleh_dimulai_dari_saran("t5", "t5") is True
    assert ht.boleh_dimulai_dari_saran(None, "osn-lanjut") is True


# --- GET: tampilan ---------------------------------------------------------------------------------

def test_beranda_gratis_kelas_lain_berlabel_jagoan_plus_tanpa_tombol(server):
    _profil(server, server.anak_satu, 5)

    isi = _get(server, DASAR).isi

    assert 'name="tingkat" value="t5"' in isi
    for kode in ("t1", "t2", "t3", "t4", "t6", "osn-pemula", "osn-lanjut"):
        assert 'name="tingkat" value="%s"' % kode not in isi
    # saran Kelas 5 + tetangga Kelas 4 dan 6 + dua Tantangan: empat chip terkunci; Kelas 1-3 tidak tampil
    assert isi.count('class="hr-chip plus">Jagoan Plus<') == 4
    teks = _hapus_html(isi)
    assert all("Kelas %d" % n in teks for n in (4, 5, 6)) and not any("Kelas %d" % n in teks for n in (1, 2, 3))


def test_beranda_tanpa_batas_semua_tombol_dan_tanpa_label(server, monkeypatch):
    _profil(server, server.anak_satu, 5)
    _tanpa_batas(monkeypatch)

    isi = _get(server, DASAR).isi

    for kode in ("t1", "t2", "t3", "t4", "t5", "t6", "osn-pemula", "osn-lanjut"):
        assert 'name="tingkat" value="%s"' % kode in isi
    assert "Jagoan Plus" not in _hapus_html(isi)


def test_beranda_tanpa_saran_semua_tombol_tanpa_label(server):
    isi = _get(server, DASAR).isi

    assert 'name="tingkat" value="t3"' in isi and "Jagoan Plus" not in _hapus_html(isi)


def test_kartu_saran_menampilkan_persen_dari_cek_bila_ada(server):
    _profil(server, server.anak_satu, 5)
    _cek_selesai(server, server.anak_satu, 60)

    teks = _hapus_html(_get(server, DASAR).isi)

    assert "60% dikuasai" in teks


def test_kartu_saran_tanpa_cek_tidak_mengarang_persen(server):
    _profil(server, server.anak_satu, 5)

    assert "dikuasai" not in _hapus_html(_get(server, DASAR).isi)


@pytest.mark.parametrize("kelas_cek, dengan_sesi", [(4, True), (6, True), (5, False)])
def test_persen_cek_kelas_lain_atau_tanpa_sesi_tidak_menempel_di_kelas_saran(server, kelas_cek, dengan_sesi):
    """Profil kelas 5, cek dikerjakan di kelas lain (mis. sebelum naik kelas) atau sesi cek tak ada: tanpa persen."""
    _profil(server, server.anak_satu, 5)
    _cek_selesai(server, server.anak_satu, 60, kelas_cek, dengan_sesi=dengan_sesi)

    assert "dikuasai" not in _hapus_html(_get(server, DASAR).isi)

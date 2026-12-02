"""Layar 7 mockup (materi pertemuan terlewat): status izin/tidak ikut, poin materi katalog, tombol tugas milik anak."""
from __future__ import annotations

import re

import pytest

import guru_tugas_aturan
import les_materi_anak as lm
import paket_belajar_gate
import perjalanan_les_kartu as pk

ORDER = "ord_sintetis"
KINI = "2026-12-04T03:00:00"
RAHASIA = "CATATAN-RAHASIA-GURU"


def _titik(hadir="tidak_hadir", topik_id="berhitung-sekolah", topik="Berhitung sekolah"):
    return [
        {"ke": 2, "mulai": "2026-12-03T09:00:00", "menit": 60, "sudah_mulai": True,
         "hadir": hadir, "topik": topik, "topik_id": topik_id},
        {"ke": 3, "mulai": "2026-12-10T09:00:00", "menit": 60, "sudah_mulai": False,
         "hadir": None, "topik": None, "topik_id": None},
    ]


def _tugas(ke=2, selesai=False, ref=None, sesi_id=77):
    return {"sesi_id": sesi_id, "pertemuan_ke": ke, "pertemuan_ref": ORDER + ":%d" % ke if ref is None else ref,
            "selesai": selesai}


@pytest.fixture()
def halaman(monkeypatch):
    monkeypatch.setattr(guru_tugas_aturan, "guru_tugas_aktif", lambda: True)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(lm, "_sapaan_guru_paket", lambda *_a: "Kak Mutia")

    def buat(titik, **opsi):
        monkeypatch.setattr(pk, "paket_anak", lambda *_a: {"order_id": ORDER, "id_awal": ORDER, "titik": titik})
        isi = lm.halaman("akun_sintetis", 1, 2, KINI, **opsi)
        return None if isi is None else re.sub(r"<style>.*?</style>", "", isi.decode(), flags=re.S)
    return buat


def test_status_izin_dan_tidak_ikut_dibedakan(halaman):
    assert "<b>Kamu izin</b>" in halaman(_titik("izin"))
    isi = halaman(_titik("tidak_hadir"))
    assert "<b>Kamu tidak ikut</b>" in isi and "Kamu izin" not in isi


def test_poin_materi_dari_katalog_maksimal_tiga_dan_tanpa_peta_hanya_topik(halaman):
    isi = halaman(_titik(), kelas=3)
    assert '<ul class="la-materi-poin"><li>Bilangan dasar</li><li>Pecahan</li></ul>' in isi
    tanpa_peta = halaman(_titik(topik_id="topik-tak-dikenal", topik="Topik Tak Dikenal"), kelas=3)
    assert "Topik Tak Dikenal" in tanpa_peta and "la-materi-poin" not in tanpa_peta
    assert len(re.findall(r"<li>", halaman(_titik(topik_id="matematika-awal"), kelas=1))) <= lm.MAKS_POIN_MATERI


def test_tombol_tugas_hanya_untuk_tugas_pertemuan_ini_yang_belum_dikirim(halaman):
    ada = halaman(_titik(), daftar_tugas=[_tugas()])
    assert 'href="/murid/kerjakan/77">Kerjakan tugas pertemuan 2</a>' in ada
    assert ada.index("Kerjakan tugas pertemuan 2") < ada.index("Kembali ke beranda")
    assert "Kerjakan tugas" not in halaman(_titik())
    assert "Kerjakan tugas" not in halaman(_titik(), daftar_tugas=[_tugas(selesai=True)])
    assert "Kerjakan tugas" not in halaman(_titik(), daftar_tugas=[_tugas(ke=3)])
    assert "Kerjakan tugas" not in halaman(_titik(), daftar_tugas=[_tugas(ref="ord_paket_lain:2")])


def test_redaksi_tanya_guru_memakai_hari_les_berikutnya(halaman):
    assert "Masih bingung? Tanyakan ke Kak Mutia di les Kamis, ya." in halaman(_titik())
    hanya_satu = _titik()[:1]
    assert "Masih bingung? Tanyakan ke Kak Mutia di les berikutnya, ya." in halaman(hanya_satu)


def test_halaman_tidak_memuat_kata_terlarang(halaman):
    isi = halaman(_titik(), daftar_tugas=[_tugas()], kelas=3).lower()
    for terlarang in ("kunci", "malrule", "diagnosis", RAHASIA.lower(), "order_id", ORDER):
        assert terlarang not in isi

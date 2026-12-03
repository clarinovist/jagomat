"""Laporan Perkembangan per materi (Fase C, 30 Nov 2026): rentang sesi, pemetaan, templat cek ulang berikutnya."""
from __future__ import annotations

import pytest

import cek_ulang
import cek_materi
import laporan_perkembangan as lp
import laporan_perkembangan_data as lpd
import laporan_perkembangan_materi as lpm

NAMA = [cek_materi.NAMA_MATERI[m] for m in cek_materi.URUTAN_MATERI]  # Bilangan, Pecahan, Pengukuran, Data, Geometri


def _skor(*nilai):
    return dict(zip(NAMA, nilai))


@pytest.mark.parametrize("masuk, keluar", [
    ([1, 2, 3], "1–3"), ([1, 2, 5], "1–2, 5"), ([5, 1, 2, 2], "1–2, 5"), ([4], "4"), ([], "")])
def test_rentang_dipadatkan(masuk, keluar):
    assert lpm.rentang(masuk) == keluar


def test_sesi_per_materi_memetakan_topik_kelas_dan_mengabaikan_lainnya():
    hasil = lpm.sesi_per_materi([[1, "statistika"], [2, "statistika"], [3, "lainnya"], [4, "pengukuran"],
                                 [5, "topik-tak-dikenal"]], 4)
    assert hasil["data"] == [1, 2] and hasil["pengukuran"] == [4] and hasil["geometri"] == []


def test_susun_dilatih_belum_dan_paket_berikut():
    baris = lpm.susun(_skor(0, 0, 1, 1, 2), _skor(4, 2, 1, 2, 2), [[1, "statistika"], [2, "statistika"]], 4,
                      True, ["Pengukuran", "Geometri"])
    per = {b["materi"]: b for b in baris}
    assert per["Data & diagram"]["dilatih"] == "Dilatih di sesi 1–2"
    assert per["Pengukuran"]["dilatih"] == lpm.COPY_PAKET_BERIKUT          # materi berikutnya + tagihan ada
    assert per["Geometri"]["dilatih"] == lpm.COPY_BELUM_DILATIH
    assert per["Bilangan dasar"]["status"] == lpm.STATUS_DIKUASAI
    assert per["Pecahan"]["status"] == lpm.STATUS_IKUT_NAIK and per["Data & diagram"]["status"] == lpm.STATUS_TERBENTUK
    assert per["Pengukuran"]["status"] == lpm.STATUS_TETAP
    tanpa_tagihan = lpm.susun(_skor(0, 0, 1, 1, 2), _skor(4, 2, 1, 2, 2), [], 4, False, ["Pengukuran"])
    assert all(b["dilatih"] == lpm.COPY_BELUM_DILATIH for b in tanpa_tagihan)


def test_kelas_1_memakai_materi_operasi_dan_beda_himpunan_tidak_dibandingkan():
    assert cek_materi.urutan_materi(1) == ("bilangan", "operasi", "pengukuran", "data", "geometri")
    assert cek_materi.urutan_materi(2) == cek_materi.URUTAN_MATERI and "pecahan" in cek_materi.URUTAN_MATERI
    nama1 = [cek_materi.NAMA_MATERI[m] for m in cek_materi.urutan_materi(1)]
    soal = [{"materi": n, "benar": 1} for n in nama1 for _ in range(4)]
    assert set(lpm._hitung(soal, 1)) == set(nama1) and lpm._hitung(soal, 2) is None
    baris = lpm.susun(dict.fromkeys(nama1, 0), dict.fromkeys(nama1, 4), [[1, "statistika"]], 1, False, [])
    assert [b["materi"] for b in baris] == nama1


def test_snapshot_lama_tanpa_sesi_topik_tanpa_kolom_dilatih():
    baris = lpm.susun(_skor(0, 0, 0, 0, 0), _skor(1, 1, 1, 1, 1), None, 4, True, ["Pecahan"])
    assert all(b["dilatih"] is None for b in baris)


def test_cek_berikutnya_tiga_keadaan():
    dilatih = lpm.susun(_skor(0, 0, 1, 1, 2), _skor(4, 1, 1, 3, 2), [[1, "berhitung-sekolah"], [6, "statistika"]], 4,
                        False, ["Pengukuran"])
    assert lpm.cek_berikutnya(dilatih, ["Pengukuran"], 8) == "setelah 8 sesi lagi, untuk melihat apakah Pecahan sudah dikuasai."
    tanpa = lpm.susun(_skor(0, 0, 1, 1, 2), _skor(1, 1, 1, 1, 2), [], 4, False, ["Pengukuran", "Pecahan"])
    assert lpm.cek_berikutnya(tanpa, ["Pengukuran", "Pecahan"], 8).endswith("apakah Pengukuran sudah dikuasai.")
    semua = lpm.susun(_skor(0, 0, 0, 0, 0), _skor(4, 4, 4, 4, 4), [], 4, False, [])
    assert lpm.cek_berikutnya(semua, [], 8) == lpm.COPY_BERIKUT_SEMUA


def _butir(nilai):
    return [{"materi": n, "benar": 1 if i < v else 0} for n, v in zip(NAMA, nilai) for i in range(4)]


def test_per_materi_hanya_untuk_dua_cek_20_soal(monkeypatch):
    laporan = {"paket": {"jumlah": 8, "sesi_topik": [[1, "statistika"]]}, "akhir": {"ringkasan": {"perlu": ["Pecahan"]}}}
    monkeypatch.setattr(lpd, "_sesi_dua", lambda kon, s: (1, 2, "ord"))
    monkeypatch.setattr(lpm, "_kelas_sesi", lambda kon, s: 4)
    soal = {1: _butir([0, 0, 1, 1, 2]), 2: _butir([4, 2, 1, 2, 2])}
    monkeypatch.setattr(lpd, "_soal", lambda kon, s: soal[s])
    hasil = lpm.per_materi(None, 1, laporan)
    assert [b["akhir"] for b in hasil["baris"]] == [4, 2, 1, 2, 2]
    soal[1] = soal[1][:15]                                    # cek pertama 15 soal lama
    assert lpm.per_materi(None, 1, laporan) is None


JUDUL_BLOK = '<h3 id="lp-h-materi">Perubahan per materi</h3>'


def test_render_per_materi_dan_laporan_lama_tidak_berubah():
    dasar = {"awal": {"skor": 40, "kategori": "Perlu penguatan", "ringkasan": {"kuat": [], "perlu": ["Pecahan"]}},
             "akhir": {"skor": 70, "kategori": "Cukup", "ringkasan": {"kuat": ["Pecahan"], "perlu": []}},
             "paket": {"hadir": 8, "jumlah": 8, "tugas": 0, "tugas_terkirim": 0, "bintang": 0, "lencana": [],
                       "topik": []}}
    lama = lp.kartu_html(dasar, "Raka")
    # Periksa markup judul blok, bukan teks bebas: komentar CSS di <style> juga menyebut frasa ini.
    assert JUDUL_BLOK not in lama and "Cek ulang berikutnya" not in lama
    baris = lpm.susun(_skor(0, 0, 1, 1, 2), _skor(4, 2, 1, 2, 2), [[1, "statistika"]], 4, False, [])
    baru = lp.kartu_html({**dasar, "per_materi": {"baris": baris, "berikutnya": "setelah 8 sesi lagi, x."}}, "Raka")
    assert JUDUL_BLOK in baru and "Dilatih di sesi 1" in baru and '<span class="lp-dari">0</span> → 4' in baru
    assert "Cek ulang berikutnya:" in baru and lama.replace(" ", "") != baru.replace(" ", "")
    assert lp.kartu_html({**dasar, "per_materi": None}, "Raka") == lama


def test_snapshot_cek_ulang_menerima_sesi_topik_sah_dan_menolak_cacat():
    dasar = {"hadir": 8, "jumlah": 8, "tugas": 0, "tugas_terkirim": 0, "bintang": 0, "lencana": [], "topik": []}
    assert '"sesi_topik"' in cek_ulang._snapshot({**dasar, "sesi_topik": [[1, "statistika"]]})
    assert cek_ulang._snapshot(dasar)
    for buruk in ([[9, "x"]], [["1", "x"]], [[1, ""]], "x", [[1, "x", 2]]):
        with pytest.raises(ValueError):
            cek_ulang._snapshot({**dasar, "sesi_topik": buruk})
    with pytest.raises(ValueError):
        cek_ulang._snapshot({**dasar, "lain": 1})

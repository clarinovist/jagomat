"""Layar Tryout TKA Bahasa Indonesia di DOM tiruan: bacaan di atas soal, lipatan, bagian 12/9/9, simpanan terpisah,
hasil dengan rata-rata 60,14, pembahasan dengan bacaan, dan tabel perkiraan Matematika yang tidak berubah."""
from __future__ import annotations

import hashlib
import json

import pytest

import tka_bindo_kit as kit
import tka_bindo_soal
import tka_mapel
import tka_perkiraan
import tka_tryout_pages
from tka_dom_kit import NODE, jalankan
from tka_tryout_browser import SKRIP_TRYOUT

pytestmark = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")
MAPEL = tka_mapel.BAHASA_INDONESIA
SIDIK = "0123456789ab"
SIMPAN = "jagomat_tka_bindo_1_" + SIDIK
SIDIK_TABEL_MATEMATIKA = "60f3be9228a41d24"
_, BUTIR = kit.paket()
BACAAN = tuple(kit.teks(n, j) for n, j in enumerate(kit.JENIS, 1))
PUBLIK = [{"no": s.no, "teks": s.teks, "materi": s.materi, "kelompok": s.kelompok, "bentuk": s.bentuk,
           "tanya": s.tanya, "opsi": list(s.opsi), "gambar": ""} for s in BUTIR]
ISI_BACAAN = [{"kode": t.kode, "jenis": t.jenis, "judul": t.judul, "isi": list(t.isi)} for t in BACAAN]
KUNCI = {"kunci": [list(s.kunci) for s in BUTIR], "bahas": ["Bahas %d" % s.no for s in BUTIR]}


def _halaman():
    return tka_tryout_pages.halaman(1, PUBLIK, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=False,
                                    mapel=MAPEL, bacaan=ISI_BACAAN)


def _jalan(tmp_path, skenario, simpanan=None):
    isi = {} if simpanan is None else {SIMPAN: simpanan}
    return jalankan(tmp_path, _halaman(), SKRIP_TRYOUT, skenario, simpanan=isi, kunci=KUNCI)


def _jawaban_benar(s):
    if s.bentuk == "bs":
        return [1 if n in s.kunci else 0 for n in range(len(s.opsi))]
    return list(s.kunci)


def _keadaan(**medan) -> dict:
    dasar = {"jawab": [_jawaban_benar(s) for s in BUTIR], "ragu": [False] * 30, "posisi": 0, "mode": "bagian",
             "tuntas": 3, "detik": 0, "selesai": False}
    return {**dasar, **medan}


_BACA = """
const keadaan = () => ({judul: teks($('tka-bacaan-judul')), ket: teks($('tka-bacaan-ket')),
  lipat: teks($('tka-bacaan-lipat')), terlipat: $('tka-bacaan').className.includes('tka-t-terlipat'),
  paragraf: semua('p', $('tka-bacaan-isi')).map(p => p.className), posisi: teks($('tka-posisi'))});
const ke = (n) => klik(semua('button', $('tka-kisi-samping'))[n - 1]);
"""


def test_bacaan_tampil_dengan_rentang_soal_dan_terbuka(tmp_path):
    hasil = _jalan(tmp_path, _BACA + "klik($('tka-mulai')); return keadaan();")
    assert hasil["judul"] == "Judul bacaan 1" and hasil["ket"] == "Bacaan untuk soal 1 sampai 3"
    assert hasil["terlipat"] is False and hasil["lipat"] == "Sembunyikan bacaan" and len(hasil["paragraf"]) == 2


def test_pilihan_lipat_diingat_selama_bacaan_sama(tmp_path):
    hasil = _jalan(tmp_path, _BACA + """
klik($('tka-mulai'));
klik($('tka-bacaan-lipat'));
const tutup = keadaan();
klik($('tka-maju'));
const sama = keadaan();
ke(4);
const baru = keadaan();
klik($('tka-bacaan-lipat'));
klik($('tka-bacaan-lipat'));
return [tutup, sama, baru, keadaan()];""")
    tutup, sama, baru, buka_lagi = hasil
    assert tutup["terlipat"] and tutup["lipat"] == "Baca lagi bacaannya"
    assert sama["terlipat"] and sama["judul"] == "Judul bacaan 1"
    assert baru["terlipat"] is False and baru["ket"] == "Bacaan untuk soal 4 sampai 6"
    assert buka_lagi["terlipat"] is False


def test_soal_berikutnya_dari_bacaan_yang_sama_melipat_bacaan(tmp_path):
    hasil = _jalan(tmp_path, _BACA + """
klik($('tka-mulai'));
const awal = keadaan();
klik($('tka-maju'));
const kedua = keadaan();
klik($('tka-bacaan-lipat'));
const dibuka = keadaan();
ke(4);
return [awal, kedua, dibuka, keadaan()];""")
    assert [h["terlipat"] for h in hasil] == [False, True, False, False]
    assert hasil[1]["judul"] == hasil[0]["judul"] and hasil[3]["judul"] != hasil[0]["judul"]


def test_puisi_memakai_kelas_bait(tmp_path):
    hasil = _jalan(tmp_path, _BACA + "klik($('tka-mulai')); ke(12); klik($('tka-maju')); return keadaan();",
                   _keadaan(mode="ujian", tuntas=0, jawab=[None] * 30))
    assert hasil["posisi"].endswith("dari 30")
    puisi = _jalan(tmp_path, _BACA + "klik($('tka-mulai')); ke(28); return keadaan();",
                   _keadaan(mode="ujian", tuntas=0, jawab=[None] * 30))
    assert puisi["judul"] == "Judul bacaan 10" and puisi["paragraf"] == ["tka-t-bait", "tka-t-bait"]


def test_bagian_pertama_berisi_dua_belas_soal(tmp_path):
    hasil = _jalan(tmp_path, """
klik($('tka-mulai'));
const nomor = semua('button', $('tka-kisi-samping')).length;
const posisi = teks($('tka-posisi'));
klik($('tka-selesai-samping'));
klik($('tka-ya'));
const kabar = teks($('tka-kabar-bagian'));
klik($('tka-mulai'));
return {nomor: nomor, posisi: posisi, kabar: kabar, lanjut: teks($('tka-posisi')),
  isi: semua('button', $('tka-kisi-samping')).map(teks)};""")
    assert hasil["nomor"] == 12 and hasil["posisi"] == "Bagian 1, soal 1 dari 30"
    assert hasil["kabar"].startswith("Bagian 1 selesai!")
    assert hasil["lanjut"] == "Bagian 2, soal 13 dari 30" and hasil["isi"] == [str(n) for n in range(13, 22)]


def test_simpanan_matematika_tidak_terpakai(tmp_path):
    assert MAPEL.nama_simpanan(1, SIDIK) == SIMPAN
    assert tka_mapel.MATEMATIKA.nama_simpanan(1, SIDIK) == "jagomat_tka_1_" + SIDIK
    assert not SIMPAN.startswith("jagomat_tka_1_")
    hasil = jalankan(tmp_path, _halaman(), SKRIP_TRYOUT, "klik($('tka-mulai')); return teks($('tka-posisi'));",
                     simpanan={"jagomat_tka_1_" + SIDIK: _keadaan(posisi=7)}, kunci=KUNCI)
    assert hasil == "Bagian 1, soal 1 dari 30"


def test_hasil_memakai_rata_rata_bahasa_tanpa_blok_matematika(tmp_path):
    hasil = _jalan(tmp_path, """
await tunggu();
const buka = (n) => {
  klik(semua('button', $('tka-bahas-kisi'))[n - 1]);
  return semua('details', $('tka-bahas')).filter(d => d.className === 'tka-t-bacaan-lipatan')
    .map(d => [teks(semua('summary', d)[0]), d.open === true]);
};
return {layar: layarAktif(), rentang: teks($('tka-kira-rentang')), tawar: teks(semua('[data-layar="hasil"]')[0]),
  satu: buka(1), empat: buka(4), alamat: dunia.permintaan.map(p => p.alamat)};""", _keadaan(selesai=True))
    tabel = tka_perkiraan.tabel(1, MAPEL.rerata)
    assert hasil["layar"] == ["hasil"] and hasil["alamat"] == ["/tka/bahasa/kunci/1?s=0123456789ab&ulang=1"]
    assert hasil["rentang"] == "%d sampai %d" % (tabel[-1][0], tabel[-1][2])
    assert hasil["satu"] == [["Bacaan: Judul bacaan 1", False]]  # terlipat sampai anak membukanya
    assert hasil["empat"] == [["Bacaan: Judul bacaan 2", False]]
    for kata in ("Yang keliru", "Mini Class", "Peta Kemampuan", "Private"):
        assert kata not in hasil["tawar"], kata


def test_urutan_topik_memakai_materi_bahasa():
    isi = _halaman().decode("utf-8")
    assert json.dumps(list(tka_bindo_soal.MATERI), ensure_ascii=False)[:40] in isi


def test_tabel_matematika_tidak_berubah_dan_rerata_divalidasi():
    assert tka_perkiraan.tabel(1) == tka_perkiraan.tabel(1, tka_perkiraan.RERATA_NASIONAL)
    assert tka_perkiraan.tabel(1) != tka_perkiraan.tabel(1, MAPEL.rerata)
    assert MAPEL.rerata == 0.6014
    sidik = hashlib.sha256(json.dumps([tka_perkiraan.tabel(n) for n in (1, 2, 3)]).encode()).hexdigest()[:16]
    assert sidik == SIDIK_TABEL_MATEMATIKA  # sama dengan sebelum rerata jadi parameter
    for salah in (0, 1, -0.1, 1.5):
        with pytest.raises(ValueError):
            tka_perkiraan.tabel(1, salah)

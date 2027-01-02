"""Kewajaran bahasa dan angka cetakan TKA, dari catatan penjawab buta: pengecoh, ukuran benda, dan kalimat."""
import re
from fractions import Fraction
from functools import lru_cache

import pytest

import tka_cetak as C
import tka_cetak_paket as P

BENIH = range(150)
_ANGKA = re.compile(r"\d+(?:\.\d{3})*(?:,\d+)?")
_BS_MAKS_SERAGAM = 0.2


@lru_cache(maxsize=None)
def _katalog():
    return {c.id: c for c in P.katalog()}


@lru_cache(maxsize=None)
def _soal(ident):
    return tuple(C.buat(_katalog()[ident], benih) for benih in BENIH)


def _angka(teks):
    return Fraction(_ANGKA.search(teks).group().replace(".", "").replace(",", "."))


def _semua_teks(butir):
    return (butir.tanya,) + butir.opsi


def test_pecahan_campuran():
    assert C.campuran(Fraction(13, 4)) == "3 1/4"
    assert C.campuran(Fraction(3, 4)) == "3/4"
    assert C.campuran(Fraction(8, 4)) == "2"


def _nilai_campuran(teks):
    utuh, atas, bawah = re.match(r"(?:(\d+) (?=\d+/))?(\d+)(?:/(\d+))?", teks).groups()
    return int(utuh or 0) + Fraction(int(atas), int(bawah or 1))


@pytest.mark.parametrize("ident", ["tka_bagi_ambil", "tka_kali_sisa_bahan"])
def test_hitungan_keliru_sama_dengan_pilihan_campuran(ident):
    for butir in _soal(ident):
        for i, (_, hitungan) in butir.keliru.items():
            assert _nilai_campuran(butir.opsi[i]) == Fraction(hitungan.split("= ")[1]), (butir.opsi[i], hitungan)


@pytest.mark.parametrize("ident", ["tka_bagi_ambil", "tka_kali_sisa_bahan", "tka_pecahan_dua_benda"])
def test_cerita_tidak_memakai_pecahan_tak_sejati(ident):
    for butir in _soal(ident):
        for teks in _semua_teks(butir):
            for atas, bawah in re.findall(r"(\d+)/(\d+)", teks):
                assert int(atas) < int(bawah), teks


def test_jawaban_seragam_jarang_pada_benar_salah():
    bs = [c.id for c in _katalog().values() if c.bentuk == "bs"]
    seragam = {i: sum(len(b.kunci) in (0, 3) for b in _soal(i)) / len(BENIH) for i in bs}
    assert all(rasio <= _BS_MAKS_SERAGAM for rasio in seragam.values()), seragam
    assert sum(seragam.values()) / len(seragam) <= 0.15, seragam


def test_sudut_di_garis_lurus_di_bawah_180():
    for butir in _soal("tka_sudut_garis_lurus"):
        assert all(_angka(o) < 180 for o in butir.opsi), butir.opsi


def test_sisa_potongan_tidak_melebihi_panjang_awal():
    for butir in _soal("tka_panjang_potong"):
        awal = int(re.search(r"sepanjang (\d+) m", butir.tanya).group(1)) * 100
        assert all(_angka(o) < awal for o in butir.opsi), (awal, butir.opsi)


def test_banyak_gambar_piktogram_wajar():
    for butir in _soal("tka_data_piktogram_lengkapi"):
        assert all(_angka(o) <= 12 for o in butir.opsi), butir.opsi


def test_kurang_dari_target_tidak_melebihi_target():
    for butir in _soal("tka_data_batang_target"):
        target = _angka(butir.tanya.split("adalah ")[1])
        assert all(_angka(o) < target for o in butir.opsi), butir.opsi


def test_bagian_yang_diambil_kurang_dari_semula():
    for butir in _soal("tka_bagi_ambil"):
        awal = re.search(r"(?:(\d+) )?(\d+)/(\d+) (?:meter|kg|liter)", butir.tanya)
        semula = int(awal.group(1) or 0) + Fraction(int(awal.group(2)), int(awal.group(3)))
        for opsi in butir.opsi:
            utuh, atas, bawah = re.match(r"(?:(\d+) (?=\d+/))?(\d+)(?:/(\d+))?", opsi).groups()
            assert int(utuh or 0) + Fraction(int(atas), int(bawah or 1)) < semula, (butir.tanya, opsi)


def test_benda_di_penggaris_berukuran_wajar():
    batas = {"penghapus": (3, 6), "pensil pendek": (6, 12), "klip": (3, 5), "paku": (3, 9), "peniti": (3, 5),
             "krayon": (5, 9)}
    for butir in _soal("tka_ukur_penggaris"):
        benda = re.search(r"mengukur (.+?) dengan", butir.tanya).group(1)
        panjang = _angka(butir.opsi[butir.kunci[0]])
        assert batas[benda][0] <= panjang <= batas[benda][1], (benda, panjang)
        assert all(_angka(o) <= 15 for o in butir.opsi), butir.opsi


def test_taksiran_paling_dekat_hanya_satu():
    for butir in _soal("tka_taksir_panjang_badan"):
        satu, banyak = (int(x) for x in re.findall(r"(\d+) (?:cm\.|jengkal\.|telapak kaki\.|langkah\.)",
                                                    butir.tanya))
        assert "paling dekat dengan" in butir.tanya and satu * banyak % 10
        asli = Fraction(satu * banyak, 100 if butir.opsi[0].endswith(" m") else 1)
        jarak = [abs(_angka(o) - asli) for o in butir.opsi]
        benar = butir.kunci[0]
        assert all(j > asli / 5 > jarak[benar] for i, j in enumerate(jarak) if i != benar), (asli, butir.opsi)


def test_kubus_depan_separuh_memakai_denah_dengan_depan_lebih_tinggi():
    soal = _soal("tka_tampak_depan_kubus")
    denah = [b for b in soal if b.tanya.startswith("Denah")]
    assert 0.35 <= len(denah) / len(soal) <= 0.65
    for butir in denah:
        angka = [int(x) for x in re.findall(r"\b[0-3]\b", butir.alt)]
        belakang, depan = angka[:3], angka[3:6]
        assert any(d > b for d, b in zip(depan, belakang)), butir.alt


@pytest.mark.parametrize("ident", ["tka_tampak_depan_kubus", "tka_tampak_tiga_arah"])
def test_puncak_tiap_tumpukan_terlihat_utuh(ident):
    for butir in _soal(ident):
        for titik in re.findall(r'class="atas" points="([^"]+)"', butir.gambar):
            assert len(titik.split()) == 4, butir.alt


@pytest.mark.parametrize("ident", ["tka_tampak_depan_kubus", "tka_tampak_tiga_arah"])
def test_kubus_depan_tidak_tampak_melayang(ident):
    for butir in _soal(ident):
        if butir.tanya.startswith("Denah"):
            continue
        kiri, tengah, kanan = map(int, re.search(r"baris depan (\d), (\d), (\d)", butir.alt).groups())
        assert tengah or not kanan, butir.alt


_POLA_JUMLAH = re.compile(r"\b(Ada \d+|ada \d+|bersamaan \d+ kali|memerlukan \d+ ubin|menuang \d+ kali|"
                          r"penuh \d+|tampak \d+ persegi|terdiri atas \d+ kubus)")


def test_pernyataan_jumlah_memakai_tepat():
    for cetakan in _katalog().values():
        if cetakan.bentuk == "pg":
            continue
        for butir in _soal(cetakan.id)[:60]:
            for opsi in butir.opsi:
                assert not _POLA_JUMLAH.search(opsi), (cetakan.id, opsi)


def test_frasa_janggal_tidak_muncul():
    janggal = re.compile(r"sekolah tempat|% bagian|tabel frekuensi\. |gudang kantor|berbentuk sudut|"
                         r"yang naik sepeda motor|sebelum acara")
    for cetakan in _katalog().values():
        for butir in _soal(cetakan.id)[:60]:
            for teks in _semua_teks(butir):
                assert not janggal.search(teks), (cetakan.id, teks)


def test_sudut_terkecil_jarum_jam_tidak_melebihi_180():
    for butir in _soal("tka_sudut_jarum_jam"):
        for opsi in butir.opsi:
            assert int(re.search(r"adalah (\d+)°", opsi).group(1)) <= 180, opsi


def test_pilihan_bagian_pita_kurang_dari_satu():
    for butir in _soal("tka_senilai_pita"):
        for opsi in butir.opsi:
            assert Fraction(opsi) < 1, (butir.tanya, butir.opsi)


def test_keterangan_cocok_dengan_benda_dan_wadah():
    for butir in _soal("tka_volume_gelas_ukur"):
        assert not any(k.startswith("Air ") for k, _ in butir.keliru.values()), butir.keliru
    for butir in _soal("tka_volume_isi_kardus"):
        wadah = butir.tanya.split()[0].lower()
        assert wadah == "kardus" or not any("kardus" in k for k, _ in butir.keliru.values()), butir.keliru


def test_buku_di_tas_sekolah_tidak_terlalu_berat():
    for butir in _soal("tka_berat_isi_tas"):
        if "tas sekolah" not in butir.tanya:
            continue
        for opsi in butir.opsi:
            kg, gram = (int(x) for x in re.match(r"Buku.*? (\d+) kg (\d+) g", opsi).groups())
            assert kg * 1000 + gram <= 3500, opsi


@pytest.mark.parametrize("ident", sorted(c.id for c in P.katalog()))
def test_cetakan_cukup_beragam(ident):
    soal = [C.buat(_katalog()[ident], benih) for benih in range(200)]
    assert len({(b.tanya, tuple(sorted(b.opsi)), b.gambar) for b in soal}) >= 60

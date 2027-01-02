"""Cetakan TKA kelompok Data: lolos saringan, beragam, hitungan keliru benar; plus perakitan paket."""
import ast
import json
import operator
import re
from collections import Counter
from dataclasses import replace
from fractions import Fraction

import pytest

import tka_cetak as C
import tka_cetak_data
import tka_cetak_data_b
import tka_cetak_paket as P
import tka_soal

CETAKAN = tka_cetak_data.CETAKAN + tka_cetak_data_b.CETAKAN
BANYAK_BENIH = 40
MIN_BERBEDA = 25
_OPERASI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _hitung(simpul):
    if isinstance(simpul, ast.BinOp):
        return _OPERASI[type(simpul.op)](_hitung(simpul.left), _hitung(simpul.right))
    return Fraction(ast.literal_eval(simpul))


def _angka(teks):
    return Fraction(teks.replace(".", "").replace(",", "."))


def _periksa_hitungan(hitungan):
    """"ekspresi = hasil" harus benar; kembalikan hasilnya."""
    kiri, hasil = hitungan.split(" = ")
    ekspresi = kiri.replace(".", "").replace("×", "*").replace("÷", "/").replace("−", "-")
    ekspresi = re.sub(r"\d+(?:,\d+)?", lambda m: "'%s'" % m.group().replace(",", "."), ekspresi)
    assert _hitung(ast.parse(ekspresi, mode="eval").body) == _angka(hasil), hitungan
    return _angka(hasil)


def _soal(cetakan):
    return tuple(C.buat(cetakan, benih) for benih in range(BANYAK_BENIH))


def _bahan_jadi(cetakan):
    """Bahan (belum diacak) dari tiap soal yang lolos, supaya nilai kanonik pilihannya terlihat."""
    terakhir = []

    def catat(p):
        terakhir[:] = [cetakan.bangun(p)]
        return terakhir[0]

    for benih in range(BANYAK_BENIH):
        C.buat(replace(cetakan, bangun=catat), benih)
        yield terakhir[0]


def _angka_pilihan(nilai):
    """Angka yang disebut pilihan: nilainya sendiri, atau angka pada klaim; None bila pilihannya nama barang."""
    if isinstance(nilai, str):
        return None
    return Fraction(nilai[2] if isinstance(nilai, tuple) else nilai)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_soal_beragam_dan_bersih(cetakan):
    butir = _soal(cetakan)
    assert len({(b.tanya, tuple(sorted(b.opsi)), b.gambar) for b in butir}) >= MIN_BERBEDA
    for b in butir:
        teks = (b.tanya, b.alt) + b.opsi + tuple(str(x) for x in b.langkah) + tuple(str(x) for x in b.keliru.values())
        assert not any(tanda in t for t in teks for tanda in ("None", "{", "%")), teks
        assert "-" not in " ".join(b.opsi)
        soal = tka_soal.Soal(1, b.materi, b.kelompok, b.bentuk, b.tanya, b.opsi, b.kunci, "bahas")
        assert tuple(tka_soal._masalah_butir(soal)) == ()


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_hitungan_keliru_benar_dan_cocok_dengan_pilihan(cetakan):
    for bahan in _bahan_jadi(cetakan):
        for pilihan in (x for x in bahan.pilihan if not x.benar):
            keterangan, hitungan = pilihan.keliru
            assert 2 <= len(keterangan.split()) <= 6, keterangan
            assert len(keterangan) <= C.MAKS_KETERANGAN and len(hitungan) <= C.MAKS_HITUNGAN
            hasil = _periksa_hitungan(hitungan)
            if _angka_pilihan(pilihan.nilai) is not None:
                assert hasil == _angka_pilihan(pilihan.nilai), (pilihan.teks, hitungan)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_langkah_dan_cara_benar_secara_hitungan(cetakan):
    for b in _soal(cetakan):
        baris = [h for _, h in b.langkah] if b.bentuk == "pg" else list(b.langkah)
        for teks in baris:
            bagian = teks.split(",")[0] if "kurang dari" in teks else teks
            if " = " in bagian:
                _periksa_hitungan(bagian)


def test_tiap_materi_data_punya_dua_cetakan_dan_semua_bentuk_ada():
    materi = [m for m, kelompok in tka_soal.MATERI.items() if kelompok == "Data"]
    for m in materi:
        assert len([c for c in CETAKAN if c.materi == m]) >= 2
    assert {c.bentuk for c in CETAKAN} == set(tka_soal.BENTUK)
    assert len({c.id for c in CETAKAN}) == len(CETAKAN)


# --- Perakitan paket, diuji dengan katalog tiruan supaya tidak bergantung pada modul lain -------------------------


def _tiruan(nomor, materi, bentuk, bergambar):
    """Cetakan minimal yang sah: pilihannya angka berurutan dari parameter acak."""
    jumlah, _ = tka_soal.ATURAN_BENTUK[bentuk]
    benar = {"pg": 1, "banyak": 2, "bs": 1}[bentuk]

    def bangun(p):
        pilihan = tuple(
            C.Pilihan(str(p["a"] + i), p["a"] + i, benar=i < benar,
                      keliru=() if i < benar else ("Salah tambah", "1 + 1 = 2"), cara="1 + 1 = 2")
            for i in range(jumlah))
        return C.Bahan("Soal %d angka %d" % (nomor, p["a"]), pilihan, (("Hitung saja", "1 + 1 = 2"),),
                       "<svg/>" if bergambar else "", "gambar" if bergambar else "")

    kunci = (lambda p: p["a"]) if bentuk == "pg" else (lambda p: tuple(i < benar for i in range(jumlah)))
    salah = (lambda p: (("x", -1),)) if bentuk == "pg" else (lambda p: (("x", (False,) * jumlah),))
    return C.Cetakan("tiruan_%d" % nomor, materi, bentuk, lambda rng: {"a": rng.randint(1, 10 ** 6)}, bangun,
                     kunci, salah)


def _katalog_tiruan():
    bentuk = ("pg", "banyak", "pg", "bs")
    return tuple(_tiruan(i * 3 + j, materi, bentuk[(i + j) % 4], (i + j) % 3 == 0)
                 for i, materi in enumerate(tka_soal.MATERI) for j in range(3))


@pytest.mark.parametrize("benih", range(30))
def test_paket_sesuai_sebaran_bentuk_dan_gambar(benih):
    paket = P.buat_paket(benih, _katalog_tiruan())
    assert len(paket) == tka_soal.JUMLAH_SOAL
    assert Counter(b.kelompok for b in paket) == Counter(P.SEBARAN)
    materi = Counter(b.materi for b in paket)
    assert set(materi) == set(tka_soal.MATERI) and max(materi.values()) <= P.MAKS_PER_MATERI
    assert len({b.cetakan for b in paket}) == len(paket)
    bentuk = Counter(b.bentuk for b in paket)
    assert all(bentuk[nama] in rentang for nama, rentang in P.RENTANG_BENTUK.items()), bentuk
    assert sum(bool(b.gambar) for b in paket) >= P.MIN_BERGAMBAR
    urutan = [list(tka_soal.MATERI).index(b.materi) for b in paket]
    assert urutan == sorted(urutan)


def test_paket_deterministik_dan_berbeda_antar_benih():
    daftar = _katalog_tiruan()
    assert P.buat_paket(7, daftar) == P.buat_paket(7, tuple(reversed(daftar)))
    assert P.buat_paket(7, daftar) != P.buat_paket(8, daftar)


def test_paket_gagal_bila_ada_materi_tanpa_cetakan():
    tanpa_data = tuple(c for c in _katalog_tiruan() if c.materi != "Mengambil informasi dan memakai data")
    with pytest.raises(C.GagalMembuatSoal, match="materi tanpa cetakan"):
        P.buat_paket(1, tanpa_data)


def test_bank_unik_dan_merata():
    soal = P.bank(50, 3, CETAKAN)
    assert len({(b.tanya, tuple(sorted(b.opsi)), b.gambar) for b in soal}) == 50
    per_cetakan = Counter(b.cetakan for b in soal).values()
    assert max(per_cetakan) - min(per_cetakan) <= 1
    assert P.bank(50, 3, CETAKAN) == soal
    with pytest.raises(ValueError):
        P.bank(-1, 3, CETAKAN)


def test_bank_gagal_bila_soal_berbeda_habis():
    satu_soal = replace(_tiruan(1, "Waktu", "pg", False), sampel=lambda rng: {"a": 5})
    with pytest.raises(C.GagalMembuatSoal):
        P.bank(2, 1, (satu_soal,))


def test_sebagai_dict_json_tanpa_id_cetakan():
    for b in P.bank(len(CETAKAN), 1, CETAKAN):
        isi = P.sebagai_dict(b)
        teks = json.dumps(isi, ensure_ascii=False)
        assert b.cetakan not in teks and "cetakan" not in isi
        assert json.loads(teks) == isi


def test_katalog_menolak_id_ganda():
    satu = _tiruan(1, "Waktu", "pg", False)
    with pytest.raises(ValueError, match="ganda"):
        P._periksa_katalog((satu, satu))

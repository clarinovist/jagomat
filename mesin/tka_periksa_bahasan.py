"""Memeriksa langkah pembahasan dan catatan keliru terhadap hitungan sendiri."""

import re
from fractions import Fraction

from tka_periksa_bentuk_kalimat import dikenal, kata_soal
from tka_periksa_dasar import asing, pastikan
from tka_periksa_hitung import POLA_NILAI, SATUAN, nilai_tertulis, periksa_hitungan
from tka_periksa_judul import judul_sesuai
from tka_periksa_klaim import Konteks, klaim_sesuai
from tka_periksa_sumber import (data_soal, kumpulan, operand_sah, ratakan, sumber,
                                urai_pecahan)

# aturan pernyataan yang kalimat pembahasannya sudah dicocokkan persis dengan hitungan sendiri
LANGKAH_PERSIS = frozenset((
    "banding_pernyataan", "santan_cukup", "papan_cukup", "pita_cukup", "tim_pagar", "tim_lahan",
    "sifat_bangun", "tampak_pernyataan", "stok", "daftar_taksiran",
))
# satuan yang wajar muncul di pembahasan karena diturunkan dari satuan pada soal
SATUAN_TURUNAN = (
    (r"\bcm\b", {"cm²", "cm³", "cm", "m"}),
    (r"\bm\b", {"m", "m²", "cm", "mm"}),
    (r"\bdm\b", {"L", "dm"}),
    (r"\bjam\b|\bmenit\b|pukul", {"menit", "jam"}),
    (r"\bkg\b|\bg\b", {"g", "kg"}),
    (r"\bliter\b|\bmL\b|\bL\b", {"L", "mL"}),
)
SINGKATAN = {"liter": "L"}
POLA_SATUAN = re.compile(
    r"(?<=[\d] )(?:%s)(?![A-Za-z²³])" % "|".join(map(re.escape, SATUAN))
)


def _bentuk_sah(teks, soal):
    if not isinstance(teks, str) or not dikenal(teks, soal):
        raise asing("kalimat pembahasan %r" % teks)


def _satuan(teks):
    return set(POLA_SATUAN.findall(teks))


def _akhir_sesuai(isi, jawaban, satuan, pilihan):
    cocok = list(POLA_NILAI.finditer(isi))
    pastikan(cocok, "langkah terakhir tanpa hasil")
    pastikan(nilai_tertulis(cocok[-1].group()) == (jawaban,), "langkah tidak berakhir di kunci")
    biasa = "/" in pilihan and jawaban < 1
    pastikan(not biasa or cocok[-1].group() in pilihan,
             "bentuk pecahan pada langkah terakhir berbeda dengan kunci")
    ekor = isi[cocok[-1].end():].strip().rstrip(".")
    pastikan(ekor in ("", satuan), "satuan hasil akhir tidak sesuai: %r" % ekor)


def _satuan_sah(butir, teks):
    asal = " ; ".join([butir["tanya"], butir["alt"]] + list(butir["opsi"]))
    sah = _satuan(asal) | set(
        re.findall(r"(?<![A-Za-z])(?:cm²|cm³|m²|cm|m|km|mm|g|mg|kg|L|mL|kL|%|°)(?![A-Za-z²³])", asal)
    )
    for kata, turunan in SATUAN_TURUNAN:
        if re.search(kata, asal):
            sah |= turunan
    asing_satuan = _satuan(teks) - sah
    pastikan(not asing_satuan, "satuan pada pembahasan tidak ada di soal: %s" % asing_satuan)


def _bersambung(langkah):
    """Hitungan terakhir harus memakai angka dari langkah sebelumnya."""
    operand = set(periksa_hitungan(langkah[-1][1]))
    sebelum = set().union(set(), *(kumpulan(isi) for _, isi in langkah[:-1]))
    return len(langkah) < 2 or not operand or bool(operand & sebelum)


def _langkah_berurut(butir, langkah, aturan, dasar):
    """Tiap langkah pg hanya memakai data soal, tetapan, atau hasil langkah sebelumnya."""
    soal, sebelum = kata_soal(butir), frozenset()
    for label, isi in langkah:
        _bentuk_sah(label, soal)
        _bentuk_sah(isi, soal)
        # label hanya menyebut angka, jadi tidak perlu berjangkar pada data
        pastikan(kumpulan(label) <= sumber(aturan, dasar) | sebelum | urai_pecahan(kumpulan(isi)),
                 "angka pada label langkah tidak berasal dari soal")
        pastikan(operand_sah(aturan, periksa_hitungan(isi), dasar, sebelum, teks=isi),
                 "langkah memakai angka yang tidak ada di soal: %r" % isi)
        _satuan_sah(butir, isi)
        sebelum = sebelum | urai_pecahan(kumpulan(isi))


def langkah_pg(butir, kunci, aturan):
    langkah = butir["langkah"]
    pastikan(langkah and all(isinstance(x, list) and len(x) == 2 for x in langkah),
             "bentuk langkah pg salah")
    _langkah_berurut(butir, langkah, aturan, data_soal(butir, kunci))
    if isinstance(kunci.nilai[0], (int, Fraction)):
        _akhir_sesuai(langkah[-1][1], kunci.nilai[0], kunci.satuan,
                      butir["opsi"][kunci.benar[0]])
    if kunci.akhir is not None:
        pastikan(kunci.akhir(langkah), "isi langkah tidak sesuai dengan data soal")
    else:
        pastikan(_bersambung(langkah), "langkah terakhir tidak memakai hasil langkah sebelumnya")


def _operand_bertahap(aturan, teks, dasar):
    """Satu kalimat boleh berisi beberapa hitungan; hasil yang terdahulu boleh dipakai lagi."""
    sebelum = frozenset()
    for bagian in re.split(r"(?<=\d), | dan (?=\d+ ÷)", teks):
        if not operand_sah(aturan, periksa_hitungan(bagian), dasar, sebelum, teks=bagian):
            return False
        sebelum = sebelum | urai_pecahan(kumpulan(bagian))
    return True


def _asal_pernyataan(butir, kunci, aturan, i, teks):
    dasar = data_soal(butir, kunci, butir["opsi"][i]) | set(ratakan(kunci.nilai[i]))
    pastikan(_operand_bertahap(aturan, teks, dasar),
             "langkah pernyataan %d memakai angka yang tidak ada di soal: %r" % (i + 1, teks))


def langkah_pernyataan(butir, kunci, aturan):
    langkah = butir["langkah"]
    pastikan(len(langkah) == len(butir["opsi"]), "langkah harus satu per pernyataan")
    soal = kata_soal(butir)
    for i, teks in enumerate(langkah):
        _bentuk_sah(teks, soal)
        periksa_hitungan(teks)
        _satuan_sah(butir, teks)
        if aturan not in LANGKAH_PERSIS:
            _asal_pernyataan(butir, kunci, aturan, i, teks)
        if kunci.nilai[i] is not None:
            wajib = kunci.nilai[i] if isinstance(kunci.nilai[i], tuple) else (kunci.nilai[i],)
            pastikan(set(wajib) <= kumpulan(teks),
                     "langkah pernyataan %d tidak memuat data dan hasil yang benar" % (i + 1))
        if kunci.akhir is not None:
            pastikan(kunci.akhir(i, teks), "langkah pernyataan %d tidak sesuai" % (i + 1))


def _satuan_keliru(isi, opsi, satuan):
    """Satuan di belakang hasil keliru harus sama dengan satuan pilihannya."""
    ekor_opsi = POLA_NILAI.split(opsi)[-1].strip()
    ekor = POLA_NILAI.split(isi)[-1].strip().rstrip(".")
    if "%" in opsi:
        return ekor == "%"
    return ekor in ("", satuan, ekor_opsi, SINGKATAN.get(ekor_opsi))


def _keliru_nilai_pg(isi, opsi, nilai, satuan):
    utama = re.sub(r" sisa [\d.]+$", "", isi)
    tertulis = nilai_tertulis(utama)
    pastikan(tertulis and tertulis[-1] == nilai and _satuan_keliru(utama, opsi, satuan),
             "keliru tidak menghasilkan nilai pilihannya: %r" % isi)


def _keliru_pg(butir, kunci, aturan, i, isi):
    dasar = data_soal(butir, kunci)
    hasil = set().union(*(urai_pecahan(kumpulan(x)) for _, x in butir["langkah"]))
    pastikan(operand_sah(aturan, periksa_hitungan(isi), dasar, hasil, teks=isi),
             "keliru memakai angka yang tidak berasal dari soal: %r" % isi)
    if kunci.keliru is None:
        _keliru_nilai_pg(isi, butir["opsi"][i], kunci.opsi[i], kunci.satuan)


def _satu_keliru(butir, kunci, aturan, i, isian):
    pastikan(isinstance(isian, list) and len(isian) == 2, "bentuk keliru salah")
    judul, isi = isian
    soal = kata_soal(butir)
    _bentuk_sah(judul, soal)
    _bentuk_sah(isi, soal)
    periksa_hitungan(isi)
    pastikan(judul_sesuai(judul, isi), "judul keliru tidak cocok dengan hitungannya: %r" % isi)
    if butir["bentuk"] == "pg":
        _keliru_pg(butir, kunci, aturan, i, isi)
    if kunci.keliru is not None:
        pastikan(kunci.keliru(i, isi), "keliru tidak sesuai pilihannya: %r" % isi)
    elif butir["bentuk"] != "pg":
        pastikan(klaim_sesuai(Konteks(butir, kunci, aturan, i, judul, isi)),
                 "keliru tidak menghasilkan klaim pernyataannya: %r" % isi)


def keliru(butir, kunci, aturan):
    salah = [i for i in range(len(butir["opsi"])) if i not in kunci.benar]
    catatan = butir["keliru"]
    pastikan(isinstance(catatan, dict) and set(catatan) == {str(i) for i in salah},
             "keliru harus ada tepat untuk tiap pilihan yang salah")
    for i in salah:
        _satu_keliru(butir, kunci, aturan, i, catatan[str(i)])

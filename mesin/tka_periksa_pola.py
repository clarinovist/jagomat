"""Templat kalimat ketat dan daftar aturan (daftar putih) soal TKA."""

import re
from dataclasses import dataclass

from tka_periksa_dasar import POLA_ANGKA, POLA_JAM, POLA_PECAHAN, Tolak, asing

KATA_TERLARANG = (
    "tidak|bukan|kecuali|sekitar|kira|hampir|paling|lebih|kurang|setengah|dua|tiga|"
    "atau|sama|setiap|semua|sebagian|hanya|jika|lalu|kemudian|belum|sudah|dan"
)
_KATA = r"(?!(?:%s)\b)[a-z]+(?:-[a-z]+)?" % KATA_TERLARANG
JENIS = {
    "n": POLA_ANGKA,
    "p": POLA_PECAHAN,
    "j": POLA_JAM,
    "nama": r"(?:(?:Pak|Bu|Ibu|Bapak|Kak|Paman|Bibi) )?[A-Z][a-z]+",
    "orang": r"(?:(?:Pak|Bu|Ibu|Bapak|Kak) [A-Z][a-z]+|Paman|Bibi|Ayah|Ibu|Kakek|Nenek|[A-Z][a-z]+)",
    "b": _KATA + r"(?: " + _KATA + r"){0,3}?",
    "B": r"[A-Z][a-z]+(?: " + _KATA + r"){0,2}?",
    "k": _KATA,
    "satu": r"[\d.,]+ [A-Za-z]+(?: [\d.,]+ [A-Za-z]+)?",
    "huruf2": r"[A-Za-z]+",
    "k2": r"[A-Z][a-z]+",
    "teks2": r"[\d/ +−×÷()]+",
    "barang": r"[A-Z][a-z]+(?: (?!(?:tidak|bukan|kurang|lebih)\b)[a-z]+){0,4}?",
    "teks": r"(?:(?!(?<![A-Za-z])(?:tidak|bukan|belum|kira)(?![A-Za-z]))[A-Za-z0-9 ,-])+?",
    "huruf": r"[A-Z]",
    "frasa": r"(?:(?!(?:%s)\b)[A-Za-z]+(?:-[a-z]+)?)(?: (?!(?:%s)\b)(?:[A-Za-z]+(?:-[a-z]+)?|\d[A-Z])){0,4}?"
    % (KATA_TERLARANG.replace("|dan", ""), KATA_TERLARANG.replace("|dan", "")),
    "label": r"(?:RT \d+|Kelas \d+|(?:(?:Pak|Bu) )?[A-Z][a-z]+)",
}
_BAGIAN = re.compile(r"(<[A-Za-z]\w*(?::(?:\w+|\{[^{}]*\}))?>|\{[^{}]*\})")


def _ubah(bagian, sudah):
    if bagian.startswith("{"):
        pilihan = bagian[1:-1].split("|")
        return "(?:%s)" % "|".join(re.escape(x) for x in pilihan)
    nama, _, jenis = bagian[1:-1].partition(":")
    if nama in sudah:
        return "(?P=%s)" % nama
    sudah.add(nama)
    isi = _ubah(jenis, sudah) if jenis.startswith("{") else JENIS[jenis]
    return "(?P<%s>%s)" % (nama, isi)


def templat(teks):
    """'<a:nama> punya <n:n> {buku|pensil}.' -> regex; nama berulang wajib sama."""
    sudah = set()
    potongan = _BAGIAN.split(teks)
    return re.compile(
        "".join(
            _ubah(x, sudah) if _BAGIAN.fullmatch(x) else re.escape(x) for x in potongan
        )
    )


def cocok(pola, teks):
    hasil = pola.fullmatch(teks)
    return hasil.groupdict() if hasil else None


@dataclass(frozen=True)
class Kunci:
    """Hasil hitung sendiri.

    benar: indeks opsi yang benar. nilai: pg -> (jawaban,); bs/banyak -> angka (atau
    tuple angka: data beserta hasil) yang wajib muncul pada langkah tiap opsi
    (None = tidak dituntut). opsi: nilai tiap
    pilihan pg. akhir: pg -> f(langkah), bs/banyak -> f(indeks, teks). keliru:
    f(indeks, teks) menggantikan pemeriksaan nilai keliru baku.
    """

    benar: tuple
    nilai: tuple
    satuan: str = ""
    keliru: object = None
    akhir: object = None
    opsi: tuple = ()
    tambahan: tuple = ()


@dataclass(frozen=True)
class Aturan:
    materi: str
    bentuk: str
    pola: object
    hitung: object
    gambar: str


ATURAN = []


def aturan(materi, bentuk, teks, gambar=""):
    """Dekorator: fungsi(g, butir) -> Kunci untuk soal yang cocok penuh dengan templat."""

    def daftar(fungsi):
        ATURAN.append(Aturan(materi, bentuk, templat(teks), fungsi, gambar))
        return fungsi

    return daftar


def cari(butir):
    """Aturan pertama yang cocok penuh dengan teks soal, bentuk, dan materi."""
    calon = [(a, cocok(a.pola, butir["tanya"])) for a in ATURAN]
    calon = [(a, g) for a, g in calon if g is not None]
    if not calon:
        raise asing("kalimat soal tidak cocok dengan templat mana pun")
    pas = [
        (a, g) for a, g in calon
        if a.bentuk == butir["bentuk"] and a.materi == butir["materi"]
    ]
    if not pas:
        raise Tolak("materi atau bentuk tidak cocok dengan isi soal")
    return pas[0]

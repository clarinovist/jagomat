"""Memeriksa hitungan dalam teks pembahasan: tiap relasi (=, <, >) dihitung ulang."""

import re
from fractions import Fraction
from math import gcd

from tka_periksa_dasar import MENIT_SEHARI, POLA_ANGKA, POLA_JAM, Tolak, angka, jam, pecahan

DIMENSI = {
    "mm": ("panjang", 1), "cm": ("panjang", 10), "m": ("panjang", 1000),
    "km": ("panjang", 10 ** 6), "mg": ("berat", 1), "g": ("berat", 1000),
    "kg": ("berat", 10 ** 6), "mL": ("volume", 1), "L": ("volume", 1000),
    "kL": ("volume", 10 ** 6), "detik": ("waktu", 1), "menit": ("waktu", 60),
    "jam": ("waktu", 3600),
}
SATUAN = (
    "km per jam", "cm²", "cm³", "m²", "m³", "dm", "cm", "mm", "km", "kg", "mg",
    "mL", "kL", "menit", "detik", "jam", "hari", "butir", "pasang", "ubin",
    "m", "g", "L", "°", "%",
)
POLA_TOKEN = re.compile(
    r"(?P<jam>(?<![\d.,])" + POLA_JAM + r"(?![\d]|[.,]\d))"
    r"|(?P<campur>(?<![\d.,/])\d+ \d+/\d+)"
    r"|(?P<angka>" + POLA_ANGKA + r")"
    r"|(?P<satuan>(?<=[\d) ])(?:%s)(?![A-Za-z]))"
    % "|".join(map(re.escape, SATUAN))
    + r"|(?P<rel>[=<>≥≤≠])|(?P<op>[+−×÷/()])|(?P<sisa>\bsisa\b)"
    r"|(?P<pukul>\bpukul\b)|(?P<spasi> +)|(?P<lain>[A-Za-z]+|.)"
)
PEMBANDING = {
    "=": lambda a, b: a == b, "<": lambda a, b: a < b, ">": lambda a, b: a > b,
    "≥": lambda a, b: a >= b, "≤": lambda a, b: a <= b, "≠": lambda a, b: a != b,
}
URUTAN_OP = (("+", "−"), ("×", "÷"), ("/",))
POLA_NILAI = re.compile(
    r"(?<![\d.,])(?:%s(?![\d])|(?:\d+ )?\d+/\d+|%s)" % (POLA_JAM, POLA_ANGKA)
)


def _token(teks):
    """Daftar runtun; tiap runtun = token hitung yang tidak terputus kata."""
    runtun = [[]]
    for m in POLA_TOKEN.finditer(teks):
        jenis, isi = m.lastgroup, m.group()
        if jenis in ("spasi", "pukul"):
            continue
        if jenis == "lain":
            runtun.append([])
        elif jenis == "satuan":
            if runtun[-1]:
                runtun[-1].append(("satuan", isi))
        else:
            runtun[-1].append((jenis, isi))
    return [r for r in runtun if r]


def _nilai_token(jenis, isi):
    if jenis == "jam":
        return Fraction(jam(isi))
    if jenis == "campur":
        utuh, sisa = isi.split(" ")
        return int(utuh) + Fraction(sisa)
    return angka(isi)


def _urai(token, tingkat, daun):
    """Penurunan rekursif; mengembalikan (nilai, sisa token)."""
    if tingkat == len(URUTAN_OP):
        return _urai_atom(token, daun)
    nilai, sisa = _urai(token, tingkat + 1, daun)
    while sisa and sisa[0][0] == "op" and sisa[0][1] in URUTAN_OP[tingkat]:
        op = sisa[0][1]
        lain, sisa = _urai(sisa[1:], tingkat + 1, daun)
        nilai = _terapkan(op, nilai, lain)
    return nilai, sisa


def _terapkan(op, a, b):
    if op == "+":
        return a + b
    if op == "−":
        return a - b
    if op == "×":
        return a * b
    if b == 0:
        raise Tolak("hitungan membagi dengan nol")
    return a / b


def _urai_atom(token, daun):
    if not token:
        raise Tolak("hitungan terpotong")
    jenis, isi = token[0]
    if jenis in ("angka", "jam", "campur"):
        nilai = _nilai_token(jenis, isi)
        daun.append(nilai)
        return nilai, token[1:]
    if isi != "(":
        raise Tolak("hitungan tidak terbaca di %r" % isi)
    nilai, sisa = _urai(token[1:], 0, daun)
    if not sisa or sisa[0][1] != ")":
        raise Tolak("kurung tidak seimbang")
    return nilai, sisa[1:]


def hitung(token, daun=None):
    nilai, sisa = _urai(token, 0, [] if daun is None else daun)
    if sisa:
        raise Tolak("sisa hitungan tidak terbaca: %r" % sisa[0][1])
    return nilai


def _sisi(token):
    """Memisah satu sisi relasi menjadi (hitungan tanpa satuan, satuan)."""
    satuan = [isi for jenis, isi in token if jenis == "satuan"]
    return [t for t in token if t[0] != "satuan"], satuan


def _cocok_sisa(kiri, kanan, daun):
    posisi = [t[0] for t in kanan].index("sisa")
    bagi = hitung(kiri, daun)
    utuh = hitung(kanan[:posisi])
    sisa = hitung(kanan[posisi + 1:])
    titik = max(i for i, t in enumerate(kiri) if t[1] == "÷")
    pembagi = hitung(kiri[titik + 1:])
    return 0 <= sisa < pembagi and utuh.denominator == 1 and bagi == utuh + sisa / pembagi


def _samakan(a, b, sat_a, sat_b):
    """Menyamakan satuan bila kedua sisi menyebut satuan berbeda sedimensi."""
    if sat_a and sat_b and sat_a[-1] != sat_b[-1]:
        da, db = DIMENSI.get(sat_a[-1]), DIMENSI.get(sat_b[-1])
        if da and db and da[0] == db[0]:
            return a * da[1], b * db[1]
        if "jam" not in sat_b[-1]:
            raise Tolak("satuan dua sisi tidak sejenis: %s, %s" % (sat_a, sat_b))
    return a, b


def _benar(kiri, rel, kanan, daun):
    kiri, sat_a = _sisi(kiri)
    kanan, sat_b = _sisi(kanan)
    if any(t[0] == "sisa" for t in kanan):
        return rel == "=" and _cocok_sisa(kiri, kanan, daun)
    a = hitung(kiri, daun)
    b = hitung(kanan)
    if any(t[0] == "jam" for t in kiri) and any(t[0] == "jam" for t in kanan):
        return PEMBANDING[rel](a % MENIT_SEHARI, b % MENIT_SEHARI)
    if ("%" in sat_a) != ("%" in sat_b):
        pasangan = (a, b / 100) if "%" in sat_b else (a / 100, b)
        return PEMBANDING[rel](a, b) or PEMBANDING[rel](*pasangan)
    a, b = _samakan(a, b, sat_a, sat_b)
    return PEMBANDING[rel](a, b)


def _periksa_runtun(runtun, daun):
    rel = [i for i, t in enumerate(runtun) if t[0] == "rel"]
    batas = [-1] + rel + [len(runtun)]
    sisi = [runtun[batas[i] + 1:batas[i + 1]] for i in range(len(batas) - 1)]
    for i, posisi in enumerate(rel):
        if not sisi[i]:
            continue
        if not _benar(sisi[i], runtun[posisi][1], sisi[i + 1], daun):
            raise Tolak("hitungan salah: " + " ".join(t[1] for t in runtun))


def _cek_fpb_kpk(m):
    a, b, hasil = (int(angka(x)) for x in m.group(2, 3, 4))
    benar = gcd(a, b) if m.group(1) == "FPB" else a * b // gcd(a, b)
    if benar != hasil:
        raise Tolak("hitungan salah: " + m.group())
    return "hasil %s" % m.group(4)


def _cek_tempel(m):
    if m.group(1) + m.group(2) != m.group(3):
        raise Tolak("hitungan salah: " + m.group())
    return "hasil %s" % m.group(3)


def _cek_majemuk(m):
    besar, sat_besar, kecil, sat_kecil, hasil, sat_hasil = m.groups()
    total = angka(besar) * DIMENSI[sat_besar][1] + angka(kecil) * DIMENSI[sat_kecil][1]
    if total != angka(hasil) * DIMENSI[sat_hasil][1]:
        raise Tolak("hitungan salah: " + m.group())
    return "hasil %s %s" % (hasil, sat_hasil)


def _cek_desimal_jam(m):
    desimal, utuh, menit = m.group(1), m.group(2), m.group(3)
    depan, _, belakang = desimal.partition(",")
    if depan != utuh or belakang.ljust(2, "0") != menit:
        raise Tolak("hitungan salah: " + m.group())
    return "jadi"


def _cek_rentang(m):
    if jam(m.group(2)) - jam(m.group(1)) != angka(m.group(3)):
        raise Tolak("hitungan salah: " + m.group())
    return "lama %s menit" % m.group(3)


def _cek_sisa_diabaikan(m):
    a, b, sisa = (int(angka(x)) for x in m.groups())
    if a % b != sisa or sisa == 0:
        raise Tolak("hitungan salah: " + m.group())
    return "sisa diabaikan"


def _cek_menit_terbalik(m):
    a, b, hasil = (int(x) for x in m.groups()[:3])
    if abs(a - b) != hasil or int(m.group(4)[3:]) != hasil:
        raise Tolak("hitungan salah: " + m.group())
    return "jam %s" % m.group(4)


def _cek_jam_dibaca_bulat(m):
    a, b, hasil = (int(x) for x in m.groups())
    if a - b != hasil:
        raise Tolak("hitungan salah: " + m.group())
    return "hasil %s" % m.group(3)


A = "(" + POLA_ANGKA + ")"
J = "(" + POLA_JAM + ")"
S = "(km|cm|mm|m|kg|mg|g|kL|mL|L|jam|menit|detik)"
KHUSUS = (
    (re.compile(r"menit (\d\d) − (\d\d) = (\d+), jadi (\d\d\.\d\d)"), _cek_menit_terbalik),
    (re.compile(r"(?<![\d.,])(\d{4}) − (\d{3,4}) = (\d+)"), _cek_jam_dibaca_bulat),
    (re.compile(r"(FPB|KPK) %s dan %s = %s" % (A, A, A)), _cek_fpb_kpk),
    (re.compile(r"(\d+) dan (\d+) ditempel = (\d+)"), _cek_tempel),
    (re.compile(r"%s %s %s %s = %s %s(?![A-Za-z])" % (A, S, A, S, A, S)), _cek_majemuk),
    (re.compile(r"%s jam jadi (\d+) jam (\d+) menit" % A), _cek_desimal_jam),
    (re.compile(r"%s sampai %s = %s menit" % (J, J, A)), _cek_rentang),
    (re.compile(r"%s ÷ %s: sisa %s diabaikan" % (A, A, A)), _cek_sisa_diabaikan),
)


def periksa_hitungan(teks):
    """Menghitung ulang semua relasi; mengembalikan operand ruas kiri."""
    for pola, cek in KHUSUS:
        teks = pola.sub(cek, teks)
    daun = []
    for runtun in _token(teks):
        _periksa_runtun(runtun, daun)
    return tuple(daun)


def nilai_tertulis(teks):
    """Semua nilai dalam teks; pecahan dan jam dibaca sebagai satu nilai."""
    def baca(isi):
        if re.fullmatch(POLA_JAM, isi):
            return Fraction(jam(isi))
        return pecahan(isi)

    return tuple(baca(m.group()) for m in POLA_NILAI.finditer(teks))


def angka_teks(teks):
    """Semua bilangan dalam teks (jam sebagai menit, pecahan sebagai satu nilai)."""
    return tuple(
        _nilai_token(jenis, isi)
        for runtun in _token(re.sub(r"(?<=\d)/(?=\d)", " / ", teks))
        for jenis, isi in runtun
        if jenis in ("angka", "jam")
    )

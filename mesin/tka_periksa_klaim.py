"""Mengaitkan catatan keliru pernyataan 'banyak'/'bs' dengan pilihannya sendiri.

Baku: hasil hitungan keliru = nilai yang diklaim pernyataan (bilangan terakhirnya) dan
angka masukannya berasal dari soal atau pernyataan itu. Aturan yang klaimnya tersirat
(sasaran ada di soal) atau berupa perbandingan/fakta diperiksa oleh fungsi di KHUSUS.
"""

import re
from dataclasses import dataclass
from fractions import Fraction

from tka_periksa_dasar import angka_di
from tka_periksa_hitung import POLA_NILAI, angka_teks, nilai_tertulis, periksa_hitungan
from tka_periksa_sumber import KATA_ANGKA, data_soal, operand_sah, ratakan


LABEL_BERANGKA = re.compile(r"\b(?:[Kk]elas|RT|RW) \d+[A-Z]?")
ANGKA_UTUH = re.compile(r"\d+")
# pernyataan salah tentang bangun (angka -> N): (judul, isi) catatan yang cocok
KELIRU_FAKTA = {
    "Setiap belah ketupat memiliki empat sudut siku-siku.":
        ("Belah ketupat disamakan persegi", "sudutnya boleh bukan N°"),
    "Setiap segiempat yang keempat sisinya N cm adalah persegi.":
        ("Sudut siku-siku tidak diperiksa", "belah ketupat juga bersisi N cm"),
    "Trapesium siku-siku memiliki dua pasang sisi yang sejajar.":
        ("Trapesium disamakan jajar genjang", "hanya N pasang sisi sejajar"),
    "Segitiga siku-siku memiliki dua sudut siku-siku.":
        ("Dua sisi tegak dikira dua sudut", "sudut siku-sikunya hanya N"),
    "Persegi panjang berukuran N cm × N cm memiliki empat sisi yang sama panjang.":
        ("Persegi panjang disamakan persegi", "sisinya N cm dan N cm"),
    "Bangun datar segi N memiliki N titik sudut.":
        ("Titik sudut dikira lebih dari sisi", "segi N punya N titik sudut"),
    "Segitiga dengan panjang sisi N cm, N cm, dan N cm adalah segitiga sama sisi.":
        ("Dua sisi sama dikira cukup", "sisi ketiga N cm, bukan N cm"),
}
# judul yang hanya masuk akal untuk pernyataan berbentuk tertentu
SYARAT_JUDUL = (
    ("Pembagian dikerjakan sebagai kali", re.compile("÷")),
    ("Penyebut ikut dikali", re.compile("×")),
    ("Hanya membaca angka di ujung kanan", re.compile("^Panjang")),
    ("Hanya membandingkan ujung kanan", re.compile("lebih panjang")),
    ("Menjumlah angka di ujung kanan", re.compile("disambung")),
    ("Selisih dikerjakan dengan tambah", re.compile("lebih panjang")),
)


@dataclass(frozen=True)
class Konteks:
    """Satu catatan keliru beserta pilihan yang ditempelinya."""

    butir: dict
    kunci: object
    aturan: str
    i: int
    judul: str
    isi: str

    @property
    def opsi(self):
        return self.butir["opsi"][self.i]

    @property
    def tanya(self):
        return self.butir["tanya"]


def _hasil(teks):
    """Nilai paling belakang dalam teks (bentuk 'JJMM' di depannya diabaikan)."""
    cocok = list(POLA_NILAI.finditer(teks))
    return nilai_tertulis(cocok[-1].group())[0] if cocok else None


def _klaim(opsi):
    """Bilangan yang diklaim pernyataan: nilai terakhir di luar nama kelas/RT."""
    return _hasil(LABEL_BERANGKA.sub("", opsi))


def _berasal(k, operand):
    """Semua operand berasal dari soal/pilihan (atau turunannya) dan menyentuh datanya."""
    dasar = data_soal(k.butir, k.kunci, k.opsi) | set(ratakan(k.kunci.nilai[k.i]))
    return operand_sah(k.aturan, operand, dasar, teks=k.isi)


def baku(k):
    return _hasil(k.isi) == _klaim(k.opsi) and _berasal(k, periksa_hitungan(k.isi))


def _soal(k, pola):
    m = re.search(pola, k.tanya)
    return Fraction(m.group(1).replace(".", "").replace(",", ".")) if m else None


def _balok(k):
    """Balok sembarang dianggap setara karena besaran yang salah sama dengan milik kubus."""
    s, ukuran = _soal(k, r"rusuk (\d+) cm"), sorted(angka_di(k.opsi))
    operand, hasil = sorted(periksa_hitungan(k.isi)), _hasil(k.isi)
    if "alas" in k.judul:
        return len(operand) == 2 and set(operand) <= set(ukuran) and hasil == s * s
    harap = 3 * s if "Jumlah" in k.judul else 6 * s * s if "permukaan" in k.judul else s * s
    return operand == ukuran and hasil == harap


def _kawat(k):
    panjang = _soal(k, r"sepanjang (\d[\d.]*) cm")
    operand = set(periksa_hitungan(k.isi))
    sisi = set(angka_di(k.opsi))
    return (_hasil(k.isi) == panjang and sisi <= operand <= sisi | set(range(2, 9))
            and _sisi_terlewat(k, sisi))


def _sisi_terlewat(k, sisi):
    """'Satu sisi terlewat' pada bangun bersisi sama: pengalinya banyak sisi dikurangi satu."""
    banyak = next((n for kata, n in KATA_ANGKA if k.opsi.lower().startswith(kata)), None)
    if k.judul != "Satu sisi terlewat" or banyak is None or len(sisi) != 1:
        return True
    return sorted(periksa_hitungan(k.isi)) == sorted([Fraction(banyak - 1), *sisi])


def _hitungan_setara(k):
    sasaran = _hasil(k.tanya)
    return _hasil(k.isi) == sasaran and set(periksa_hitungan(k.isi)) == set(angka_teks(k.opsi))


def _lama(teks):
    m = re.search(r"dalam (?:(\d+) jam)? ?(?:(\d+) menit)?", teks)
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0) if m else 0


def _laju_dibaca(isi, jarak, menit, klaim):
    """Tiga kekeliruan laju: jarak = laju, menit dibaca desimal/dibuang, jarak + menit."""
    if isi == "%s km dibaca %s km per jam" % ((_tulis(jarak),) * 2):
        return klaim == jarak
    operand = sorted(periksa_hitungan(isi))
    if "÷" in isi:
        desimal = menit // 60 + Fraction(menit % 60, 100)
        return operand == sorted((jarak, desimal)) and _hasil(isi) == klaim
    if "+" in isi:
        return operand == sorted((jarak, Fraction(menit))) and _hasil(isi) == klaim
    jam = {Fraction(menit % 60, 100) + menit // 60, Fraction(menit // 60)}
    return _hasil(isi) == jarak and len(operand) == 2 and klaim in operand and bool(
        jam & set(operand))


def _tulis(nilai):
    if nilai.denominator == 1:
        return "{:,}".format(nilai.numerator).replace(",", ".")
    return ("%.3f" % float(nilai)).rstrip("0").replace(".", ",")


def _perjalanan(k):
    sasaran = _soal(k, r"([\d,]+) km per jam")
    jarak = nilai_tertulis(k.opsi)[0]
    return _laju_dibaca(k.isi, jarak, _lama("dalam " + k.opsi.split(" dalam ")[-1]), sasaran)


def _pengendara(k):
    data = {m[0]: (Fraction(m[1]), int(m[2])) for m in re.findall(
        r"([A-Z][a-z]+(?: [A-Z][a-z]+)?) menempuh (\d+) km dalam (\d+) menit", k.tanya)}
    tunggal = re.fullmatch(r"Kecepatan (.+) adalah (.+) km per jam\.", k.opsi)
    if tunggal:
        jarak, menit = data[tunggal.group(1)]
        return _laju_dibaca(k.isi, jarak, menit, _klaim(k.opsi))
    m = re.fullmatch(r"(.+) melaju lebih (cepat|lambat) daripada (.+)\.", k.opsi)
    a, b = data[m.group(1)][0], data[m.group(3)][0]
    kata, cocok = ("lebih dari", a > b) if m.group(2) == "cepat" else ("kurang dari", a < b)
    return cocok and k.isi == "%s km %s %s km" % (_tulis(a), kata, _tulis(b))


def _tas(k):
    batas = _soal(k, r"lebih dari (\d+) kg") * 1000
    operand = set(periksa_hitungan(k.isi))
    barang = set(angka_di(k.opsi))
    asli = k.kunci.nilai[k.i][-1]
    return operand - {100, 1000} <= barang and _hasil(k.isi) <= batas and _hasil(k.isi) < asli


def _stok(k):
    return k.isi == k.butir["langkah"][k.i].split(",")[0]


def _sudut(k):
    operand = sorted(periksa_hitungan(k.isi))
    return operand == sorted(angka_di(k.opsi)) and _hasil(k.isi) == sum(operand)


def _faktor(k):
    total = _soal(k, r"(\d[\d.]*) [a-z ]+? dalam beberapa baris")
    baris = angka_di(k.opsi)[0]
    sisa = re.fullmatch(r"([\d.]+) ÷ ([\d.]+): sisa ([\d.]+) diabaikan", k.isi)
    if sisa:
        periksa_hitungan(k.isi)
        return angka_di(k.isi)[:2] == (total, baris)
    operand = periksa_hitungan(k.isi)
    return total % baris != 0 and baris > total and total in operand and _hasil(k.isi) == baris


def _senilai(k):
    atas, bawah = re.search(r"dengan (\d+)/(\d+)\.", k.tanya).groups()
    m = re.fullmatch(r"\((\d+) ([×+]) (\d+)\)/\((\d+) \2 (\d+)\) = (\d+)/(\d+)", k.isi)
    if not m or "%s/%s" % m.group(6, 7) != k.opsi:
        return False
    a, op, x, b, y = m.group(1, 2, 3, 4, 5)
    hitung = (lambda u, v: u * v) if op == "×" else (lambda u, v: u + v)
    benar = (hitung(int(a), int(x)), hitung(int(b), int(y))) == tuple(map(int, m.group(6, 7)))
    return benar and (a, b) == (atas, bawah) and (x == y) == (op == "+")


def _berkala(k):
    a, c = (Fraction(x) for x in re.findall(r"setiap (\d+) ", k.tanya)[:2])
    klaim, operand = _klaim(k.opsi), periksa_hitungan(k.isi)
    if "hanya" in k.opsi:
        m = re.fullmatch(r"(\d+) = (\d+) × (\d+)", k.isi)
        return bool(m) and Fraction(m.group(1)) == klaim and Fraction(m.group(2)) in (a, c)
    if "Setelah awal" in k.opsi:
        return _hasil(k.isi) == klaim and (set(operand) == {a, c} or not operand)
    jendela = angka_di(k.opsi)[0]
    return (_hasil(k.isi) == klaim and len(operand) == 3 and operand[0] == jendela
            and operand[2] in (a * c, Fraction(_fpb(a, c))))


def _fpb(a, b):
    while b:
        a, b = b, a % b
    return a


def _bagian_pecahan(teks, letak):
    return Fraction(int(teks.split("/")[letak]))


def _sebanding(k, kiri, kanan, lebih):
    """'pembilang a < c' / 'penyebut b dan d': angka dan arahnya harus mendukung klaim."""
    m = re.fullmatch(r"(pembilang|penyebut) (\d+) (dan|<|>|≥|≤) (\d+)", k.isi)
    if not m:
        return False
    periksa_hitungan(k.isi)
    letak = 0 if m.group(1) == "pembilang" else 1
    u, v = _bagian_pecahan(kiri, letak), _bagian_pecahan(kanan, letak)
    if (Fraction(m.group(2)), Fraction(m.group(4))) != (u, v) or m.group(1) not in k.judul.lower():
        return False
    if letak == 0:
        return u > v if lebih else u < v
    besar = "besar" in k.judul
    return (u > v) == (lebih == besar) and u != v


def _banding(k):
    m = re.fullmatch(r"(\d+/\d+) lebih (besar|kecil) daripada (\d+/\d+)\.", k.opsi)
    return _sebanding(k, m.group(1), m.group(3), m.group(2) == "besar")


def _cukup(k):
    """Klaim 'cukup': bagian pilihan diadu dengan kebutuhan, tanda sesuai judul."""
    punya = re.search(r"\d+/\d+", k.opsi).group()
    perlu = re.search(r"\d+/\d+", k.tanya).group()
    m = re.fullmatch(r"(pembilang|penyebut) (\d+) ([≥≤]) (\d+)", k.isi)
    if not m:
        return False
    periksa_hitungan(k.isi)
    letak = 0 if m.group(1) == "pembilang" else 1
    arah = "≤" if letak == 1 and "kecil" in k.judul else "≥"
    angka = (Fraction(m.group(2)), Fraction(m.group(4)))
    harap = (_bagian_pecahan(punya, letak), _bagian_pecahan(perlu, letak))
    return angka == harap and m.group(3) == arah and m.group(1) in k.judul.lower()


def _baca_tim(teks):
    """Nilai persen yang benar beserta salah baca yang dikenal untuk satu capaian."""
    if teks.endswith("%"):
        return {Fraction(teks[:-1].replace(",", "."))}
    if "/" in teks:
        a, b = (int(x) for x in teks.split("/"))
        return {Fraction(100 * a, b), Fraction(a), Fraction("%d%d" % (a, b))}
    angka = Fraction(teks.replace(",", "."))
    return {100 * angka, Fraction(int(teks.split(",")[1]))}


def _tim(k):
    capai = dict(re.findall(r"Tim ([A-Z][a-z]+) (?:sudah [a-z]+ )?(\d+/\d+|\d+,\d+|\d+%)", k.tanya))
    m = re.fullmatch(r"Tim ([A-Z][a-z]+) [a-z]+ lebih (banyak|sedikit) daripada Tim ([A-Z][a-z]+)\.", k.opsi)
    isi = re.fullmatch(r"dibaca ([\d,]+)% ([<>]) ([\d,]+)%", k.isi)
    if not isi:
        return False
    periksa_hitungan(k.isi)
    kiri, kanan = (Fraction(isi.group(x).replace(",", ".")) for x in (1, 3))
    arah = ">" if m.group(2) == "banyak" else "<"
    return (isi.group(2) == arah and kiri in _baca_tim(capai[m.group(1)])
            and kanan in _baca_tim(capai[m.group(3)]))


def _jarum(k):
    pukul = int(re.search(r"Pukul (\d\d)\.", k.opsi).group(1)) % 12
    jam = Fraction(min(pukul, 12 - pukul))
    nama = re.search(r"dihitung (\d+)°", k.judul)
    langkah = Fraction(int(nama.group(1))) if nama else Fraction(6)
    operand = sorted(periksa_hitungan(k.isi))
    return operand == sorted((jam, langkah)) and _hasil(k.isi) == _klaim(k.opsi)


def _taksiran(k):
    ukuran = re.search(r"sekitar ([\d.,]+ [A-Za-z]+)\.", k.opsi).group(1)
    tukar = re.match(r"Satuan (\S+) tertukar", k.judul)
    periksa_hitungan(k.isi)
    return bool(tukar) and k.isi.startswith(ukuran + " = ") and ukuran.endswith(" " + tukar.group(1))


def _satuan(k):
    """'a X b Y = c Z' keliru: angka ruas kiri dipakai semua dan hasilnya c."""
    kiri = set(angka_di(k.opsi.split("=")[0]))
    operand = periksa_hitungan(k.isi)
    if "ditempel" in k.isi:
        return _hasil(k.isi) == _klaim(k.opsi) and kiri == set(angka_di(k.isi)[:2])
    faktor = re.match(r"1 \S+ dianggap ([\d.]+) ", k.judul)
    cocok = faktor is not None and angka_di(faktor.group(1))[0] in operand
    return cocok and kiri <= set(operand) and _hasil(k.isi) == _klaim(k.opsi)


def _fakta(k):
    """Tiap pernyataan salah punya catatannya sendiri, dengan angka dari pernyataan itu."""
    harap = KELIRU_FAKTA.get(ANGKA_UTUH.sub("N", k.opsi))
    if harap is not None and (k.judul, ANGKA_UTUH.sub("N", k.isi)) != harap:
        return False
    angka = set(angka_di(k.isi)) - {1, 90}
    return angka <= set(angka_di(k.opsi))


def _tampak(k):
    """Catatan tampak: angka yang dihasilkan sama dengan yang diklaim pernyataannya."""
    klaim = angka_di(k.opsi)
    if "=" in k.isi:
        periksa_hitungan(k.isi)
        return _hasil(k.isi) == klaim[-1]
    jumlah = re.findall(r"(\d+)\+(\d+)", k.isi)
    if jumlah:
        return tuple(Fraction(int(a) + int(b)) for a, b in jumlah) == klaim
    return angka_di(k.isi.split(":")[-1]) == klaim


KHUSUS = {
    "tampak_pernyataan": _tampak,
    "balok_setara": _balok, "bentuk_kawat": _kawat, "hasil_pecahan": _hitungan_setara,
    "hasil_cacah": _hitungan_setara, "catatan_laju": _perjalanan, "pilih_laju": _perjalanan,
    "sopir_laju": _perjalanan, "dua_pengendara": _pengendara, "batas_tas": _tas, "stok": _stok,
    "sudut_lurus": _sudut, "sudut_siku": _sudut, "susun_baris": _faktor, "tanam_baris": _faktor,
    "tata_kursi": _faktor, "pecahan_senilai": _senilai, "berkala": _berkala,
    "berkala_sekolah": _berkala, "berkala_tempat": _berkala, "banding_pernyataan": _banding,
    "santan_cukup": _cukup, "papan_cukup": _cukup, "pita_cukup": _cukup, "tim_pagar": _tim,
    "tim_lahan": _tim, "jarum_jam": _jarum, "daftar_taksiran": _taksiran, "sifat_bangun": _fakta,
}


def klaim_sesuai(konteks):
    """Benar bila catatan keliru memang menghasilkan klaim pilihan yang ditempelinya."""
    if any(frasa in konteks.judul and not pola.search(konteks.opsi)
           for frasa, pola in SYARAT_JUDUL):
        return False
    periksa = KHUSUS.get(konteks.aturan, _satuan if "=" in konteks.opsi else baku)
    return periksa(konteks)

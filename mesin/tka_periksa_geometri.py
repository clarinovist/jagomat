"""Aturan soal bangun datar, keliling, luas, dan sudut."""

from fractions import Fraction

from tka_periksa_dasar import angka, bulat_positif, dalam, jam, pastikan
from tka_periksa_gambar_bangun import bangun_l, sudut
from tka_periksa_pilihan import n, pernyataan, pg_angka
from tka_periksa_pola import aturan

BENTUK = "Bentuk segitiga, segiempat, segi banyak"
LUAS = "Keliling dan luas bangun datar"
SUDUT = "Besar sudut"
SISI = {"segitiga": 3, "persegi": 4, "segi lima": 5, "segi enam": 6, "segi delapan": 8}


def _daftar_bangun(teks):
    bagian = teks.replace(", dan ", ", ").split(", ")
    hasil = []
    for b in bagian:
        banyak, _, nama = b.partition(" ")
        pastikan(nama in SISI, "tidak dikenali: bangun %r" % nama)
        hasil.append((bulat_positif(angka(banyak), "banyak bangun"), SISI[nama], nama))
    pastikan(len({h[2] for h in hasil}) == len(hasil) >= 2, "daftar bangun kembar")
    return hasil


@aturan(BENTUK, "pg", "<o:nama> menyusun <b:b> menjadi <d:teks>. Setiap sisi memakai satu <b>, "
        "dan tidak ada sisi yang dipakai bersama. Berapa <b> yang dipakai <o>?")
def susun_batang(g, butir):
    total = sum(k * s for k, s, _ in _daftar_bangun(g["d"]))
    return pg_angka(butir, dalam(total, 3, 1000, "banyak benda"), g["b"])


@aturan(BENTUK, "banyak", "<o:nama> punya <b:b> sepanjang <a:n> cm. Seluruh <b> itu akan dibentuk "
        "menjadi tepi satu bangun datar, tanpa sisa. Pilih semua bangun yang bisa dibuat.")
def bentuk_kawat(g, butir):
    panjang = dalam(n(g, "a"), 10, 1000, "panjang")

    def cek(keliling):
        return keliling == panjang, keliling

    sama = "beraturan dengan panjang sisi <s:n> cm"
    return pernyataan(butir, (
        ("Segi lima " + sama, lambda h: cek(5 * n(h, "s"))),
        ("Segi enam " + sama, lambda h: cek(6 * n(h, "s"))),
        ("Segi delapan " + sama, lambda h: cek(8 * n(h, "s"))),
        ("Persegi dengan panjang sisi <s:n> cm", lambda h: cek(4 * n(h, "s"))),
        ("Segitiga sama sisi dengan panjang sisi <s:n> cm", lambda h: cek(3 * n(h, "s"))),
        ("Persegi panjang berukuran <p:n> cm × <l:n> cm",
         lambda h: cek(2 * (n(h, "p") + n(h, "l")))),
    ), kutip=True)


# (kalimat, benar, penjelasan langkah yang sah)
FAKTA = (
    ("Setiap belah ketupat memiliki empat sudut siku-siku.", False,
     ("Sudutnya tidak harus 90°",)),
    ("Setiap segiempat yang keempat sisinya <x:n> cm adalah persegi.", False,
     ("Bisa juga belah ketupat",)),
    ("Segitiga siku-siku memiliki tepat satu sudut siku-siku.", True, ("Satu sudut 90°",)),
    ("Segitiga yang ketiga sisinya <x:n> cm adalah segitiga sama sisi.", True,
     ("Ketiga sisi sama: {x} cm",)),
    ("Bangun datar segi <x:n> memiliki <y:n> titik sudut.", None,
     ("Titik sudut sebanyak sisi: {x}", "Titik sudutnya {x}, bukan {y}")),
    ("Segitiga siku-siku memiliki dua sudut siku-siku.", False, ("Hanya satu sudut 90°",)),
    ("Persegi panjang berukuran <x:n> cm × <y:n> cm memiliki empat sisi yang sama panjang.",
     lambda h: n(h, "x") == n(h, "y"), ("{x} cm tidak sama dengan {y} cm",)),
    ("Segitiga dengan panjang sisi <x:n> cm, <y:n> cm, dan <z:n> cm adalah segitiga sama kaki.",
     lambda h: len({n(h, "x"), n(h, "y"), n(h, "z")}) < 3, ("Dua sisi sama: {x} cm dan {y} cm",)),
    ("Jajar genjang dengan sisi <x:n> cm dan <y:n> cm memiliki dua pasang sisi sejajar.", True,
     ("Dua pasang sisi sejajar",)),
    ("Trapesium siku-siku memiliki dua pasang sisi yang sejajar.", False,
     ("Hanya sepasang yang sejajar",)),
    ("Trapesium siku-siku memiliki sepasang sisi yang sejajar.", True,
     ("Sepasang sisi sejajar",)),
    ("Belah ketupat dengan panjang sisi <x:n> cm memiliki keliling <y:n> cm.",
     lambda h: n(h, "y") == 4 * n(h, "x"), ("4 × {x} = {empat} cm",)),
    ("Segitiga dengan panjang sisi <x:n> cm, <y:n> cm, dan <z:n> cm adalah segitiga sama sisi.",
     lambda h: n(h, "x") == n(h, "y") == n(h, "z"), ("Sisi {z} cm tidak sama dengan {x} cm",)),
    ("Persegi panjang berukuran <x:n> cm × <y:n> cm memiliki dua pasang sisi berhadapan yang sama "
     "panjang.", True, ("{x} cm dengan {x} cm, {y} cm dengan {y} cm",)),
)


def _angka_teks(nilai):
    utuh = int(nilai)
    return "{:,}".format(utuh).replace(",", ".") if utuh == nilai else str(float(nilai))


def fakta_bangun(butir, daftar):
    """Pernyataan pengetahuan: kebenaran dan penjelasannya dari tabel fakta."""
    harap = {}

    def buat(benar, penjelasan):
        def nilai(h):
            if benar is None:
                kebenaran = n(h, "x") == n(h, "y")
            else:
                kebenaran = benar(h) if callable(benar) else benar
            turunan = {"empat": _angka_teks(4 * n(h, "x"))} if "x" in h else {}
            harap[len(harap)] = tuple(p.format(**h, **turunan) for p in penjelasan)
            return kebenaran

        return nilai

    kunci = pernyataan(butir, tuple((t, buat(b, p)) for t, b, p in daftar))
    return type(kunci)(
        kunci.benar, kunci.nilai, akhir=lambda i, teks: teks in harap[i]
    )


@aturan(BENTUK, "bs", "Tentukan benar atau salah untuk setiap pernyataan tentang bangun datar "
        "berikut.")
def sifat_bangun(g, butir):
    return fakta_bangun(butir, FAKTA)


@aturan(LUAS, "pg", "<o:nama> memagari <b:b> berbentuk persegi panjang berukuran <p:n> m × "
        "<l:n> m. Kawat dipasang mengelilinginya sebanyak <k:n> putaran. Harga kawat Rp<h:n> per "
        "meter. Berapa harga kawat yang diperlukan?")
def harga_pagar(g, butir):
    p, l = dalam(n(g, "p"), 2, 200, "panjang"), dalam(n(g, "l"), 1, 200, "lebar")
    pastikan(p > l, "persegi panjang: panjang harus melebihi lebar")
    k = dalam(bulat_positif(n(g, "k"), "putaran"), 2, 20, "putaran")
    h = dalam(n(g, "h"), 500, 100000, "harga")
    return pg_angka(butir, 2 * (p + l) * k * h, awalan="Rp")


@aturan(LUAS, "bs", "Lantai <b:frasa> berbentuk persegi panjang berukuran <p:n> m × <l:n> m. Lantai "
        "itu ditutup penuh dengan ubin persegi bersisi <u:n> cm. Tentukan benar atau salah untuk "
        "setiap pernyataan.")
def lantai_ubin(g, butir):
    p, l = dalam(n(g, "p"), 1, 100, "panjang"), dalam(n(g, "l"), 1, 100, "lebar")
    u = dalam(n(g, "u"), 10, 100, "sisi ubin")
    lajur, baris = p * 100 / u, l * 100 / u
    pastikan(lajur.denominator == 1 and baris.denominator == 1, "ubin tidak menutup pas")

    def cek(h, benar, *data):
        return n(h, "x") == benar, data + (benar,)

    return pernyataan(butir, (
        ("Lantai itu memerlukan tepat <x:n> ubin.",
         lambda h: cek(h, lajur * baris, lajur, baris)),
        ("Keliling lantai itu <x:n> m.", lambda h: cek(h, 2 * (p + l), p, l)),
        ("Luas lantai itu <x:n> m².", lambda h: cek(h, p * l, p, l)),
    ))


@aturan(LUAS, "pg", "Sebuah <b:b> berbentuk seperti pada gambar. Semua sudutnya siku-siku. Garis "
        "putus-putus menunjukkan bagian yang tidak termasuk <b>. Berapa luas <b> itu?", "l")
def luas_l(g, butir):
    lebar, tinggi, pl, pt = bangun_l(butir)
    return pg_angka(butir, lebar * tinggi - pl * pt, "m²")


@aturan(LUAS, "pg", "<o:nama> membuat <k:n> <b:b> dari karton. Setiap <b> berbentuk segitiga dengan "
        "alas <a:n> cm dan tinggi <t:n> cm. Berapa luas seluruh <b> itu?")
def luas_segitiga(g, butir):
    k = dalam(bulat_positif(n(g, "k"), "banyak"), 2, 100, "banyak")
    a, t = dalam(n(g, "a"), 1, 200, "alas"), dalam(n(g, "t"), 1, 200, "tinggi")
    return pg_angka(butir, k * a * t / 2, "cm²")


def _pasangan_sudut(butir, target):
    lihat = set()

    def cek(h):
        a, b = n(h, "a"), n(h, "b")
        pastikan(0 < a < 360 and 0 < b < 360, "sudut tidak wajar")
        pastikan(frozenset((a, b)) not in lihat, "ada dua pilihan yang senilai")
        lihat.add(frozenset((a, b)))
        return a + b == target, a + b

    return pernyataan(butir, (("<a:n>° dan <b:n>°", cek),), kutip=True)


GUNTING = ("<o:nama> menggunting beberapa sudut dari <b:b>. Dua sudut diletakkan berdampingan, titik "
           "sudutnya bertemu, tanpa bertumpuk. Pilih semua pasangan yang tepat membentuk sudut ")


@aturan(SUDUT, "banyak", GUNTING + "lurus.")
def sudut_lurus(g, butir):
    return _pasangan_sudut(butir, 180)


@aturan(SUDUT, "banyak", GUNTING + "siku-siku.")
def sudut_siku(g, butir):
    return _pasangan_sudut(butir, 90)


@aturan(SUDUT, "pg", "Pada gambar, titik <a:huruf>, O, dan <d:huruf> terletak pada satu garis "
        "lurus. Berapa besar sudut <b:huruf>O<c:huruf>?", "sudut")
def sudut_garis(g, butir):
    huruf, kiri, kanan = sudut(butir)
    pastikan(huruf == tuple(g[x] for x in "abcd"), "nama titik berbeda dengan gambar")
    kunci = pg_angka(butir, Fraction(180 - kiri - kanan), "°")
    garis = "sudut %sO%s = 180°" % (huruf[0], huruf[3])
    pertama = lambda langkah: langkah[0][1] == garis
    return type(kunci)(kunci.benar, kunci.nilai, "°", akhir=pertama, opsi=kunci.opsi)


def _sudut_jam(h):
    waktu = jam(h["j"])
    selisih = abs(30 * Fraction(waktu, 60) % 360 - 6 * (waktu % 60)) % 360
    benar = min(selisih, 360 - selisih)
    pukul = waktu // 60
    return n(h, "x") == benar, (Fraction(pukul), Fraction(benar))


@aturan(SUDUT, "bs", "Perhatikan sudut yang dibentuk jarum pendek dan jarum panjang jam. Tentukan "
        "benar atau salah untuk setiap pernyataan.")
def jarum_jam(g, butir):
    return pernyataan(butir, ((
        "Pukul <j:j>, sudut terkecil antara kedua jarum jam adalah <x:n>°.", _sudut_jam),))

"""Aturan soal satuan panjang, volume, berat, dan lama waktu."""

import re
from fractions import Fraction

from tka_periksa_dasar import POLA_ANGKA, angka, asing, bulat_positif, dalam, pastikan
from tka_periksa_gambar_ukur import gelas, neraca
from tka_periksa_pilihan import n, pernyataan, pg_angka
from tka_periksa_pola import Kunci, aturan

PANJANG = "Hubungan satuan panjang (mm sampai km)"
ISI = "Hubungan satuan volume (ml sampai kl)"
BOBOT = "Hubungan satuan berat (mg sampai kg)"
LAMA = "Hubungan satuan waktu"
BERAT_BAKU = "Berat benda dengan satuan baku"
VOLUME_BAKU = "Volume benda dengan satuan baku"

SATUAN = {
    "panjang": {"mm": 1, "cm": 10, "m": 1000, "km": 10 ** 6},
    "volume": {"mL": 1, "L": 1000, "kL": 10 ** 6},
    "berat": {"mg": 1, "g": 1000, "kg": 10 ** 6},
    "waktu": {"detik": 1, "menit": 60, "jam": 3600, "hari": 86400, "minggu": 604800},
}
TAHUN_BULAN = {"bulan": 1, "tahun": 12}


def _tabel(jenis, satuan):
    if jenis == "waktu" and satuan in TAHUN_BULAN:
        return TAHUN_BULAN
    return SATUAN[jenis]


def _samaan(jenis):
    """Pemeriksa pernyataan 'a X [b Y] = c Z'."""
    def cek(m):
        kiri = re.findall(r"(\S+) (\S+)", m["a"])
        kanan = (m["c"], m["z"])
        tabel = _tabel(jenis, kanan[1])
        semua = [s for _, s in kiri] + [kanan[1]]
        pastikan(all(s in tabel for s in semua), "satuan tidak sejenis: %s" % semua)
        pastikan(len(kiri) == 1 or tabel[kiri[0][1]] > tabel[kiri[1][1]], "urutan satuan janggal")
        pastikan(len(kiri) > 1 or kiri[0][1] != kanan[1], "satuan tertukar: kedua sisi sama")
        total = sum(angka(v) * tabel[s] for v, s in kiri)
        benar = total / tabel[kanan[1]]
        return angka(kanan[0]) == benar, benar

    return cek


def _pasangan(butir, jenis):
    bentuk = (
        ("<a:satu> = <c:n> <z:huruf2>", _samaan(jenis)),
    )
    kunci = pernyataan(butir, bentuk)

    def akhir(i, teks):
        satuan = butir["opsi"][i].rsplit(" ", 1)[-1]
        return bool(re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(satuan), teks))

    return Kunci(kunci.benar, kunci.nilai, akhir=akhir)


def _daftar_samaan(jenis):
    def fungsi(g, butir):
        return _pasangan(butir, jenis)

    return fungsi


def _daftarkan_samaan():
    catat = (("panjang", PANJANG, "panjang"), ("volume", ISI, "volume"),
             ("berat", BOBOT, "berat"), ("waktu", LAMA, "waktu"))
    for jenis, materi, nama in catat:
        cek = _daftar_samaan(jenis)
        for bentuk, perintah, sebut in (
            ("banyak", "Pilih semua catatan yang benar.", "catatan"),
            ("bs", "Tentukan benar atau salah untuk setiap catatan.", "catatan"),
        ):
            aturan(materi, bentuk, "<o:nama> menulis {beberapa catatan|catatan} tentang satuan %s. "
                   % nama + perintah)(cek)
        aturan(materi, "banyak", "Pilih semua pernyataan yang benar tentang satuan %s." % nama)(cek)
        aturan(materi, "bs", "Tentukan benar atau salah untuk setiap pernyataan tentang satuan %s."
               % nama)(cek)
    for jenis, materi, frasa in (("panjang", PANJANG, "ukuran panjang yang sama besar"),
                                 ("berat", BOBOT, "ukuran berat yang sama besar"),
                                 ("volume", ISI, "ukuran volume yang sama besar"),
                                 ("waktu", LAMA, "lama waktu yang sama")):
        aturan(materi, "banyak", "Pilih semua pasangan %s." % frasa)(_daftar_samaan(jenis))
    for jenis, materi, nama in catat:
        aturan(materi, "bs", "Periksa setiap pasangan ukuran %s. Tentukan benar atau salah."
               % nama)(_daftar_samaan(jenis))


_daftarkan_samaan()


@aturan(PANJANG, "pg", "<o:nama> mempunyai <b:b> sepanjang <a:n> m. Dari <b> itu ia memotong <k:n> "
        "potongan, masing-masing <c:n> cm. Berapa sentimeter <b> yang tersisa?")
def potong_kawat(g, butir):
    a = dalam(n(g, "a"), 1, 100, "panjang")
    k = bulat_positif(n(g, "k"), "potongan")
    sisa = 100 * a - k * n(g, "c")
    pastikan(k >= 2 and n(g, "c") > 0 and sisa > 0, "potongan melebihi panjang")
    return pg_angka(butir, sisa, "cm")


@aturan(PANJANG, "pg", "Jarak rumah <o:nama> ke <t:b> adalah <a:n> km <c:n> m. Setiap hari <o> pergi "
        "dan pulang lewat jalan yang sama. Berapa kilometer jarak yang ditempuhnya selama <k:n> "
        "hari?")
def pergi_pulang(g, butir):
    a = dalam(bulat_positif(n(g, "a"), "km"), 1, 50, "jarak")
    c = dalam(n(g, "c"), 1, 999, "meter")
    k = dalam(bulat_positif(n(g, "k"), "hari"), 2, 31, "hari")
    return pg_angka(butir, (a + c / 1000) * 2 * k, "km")


@aturan(ISI, "pg", "<o:nama> membuat <x:b> sebanyak <a:n> L <c:n> mL. Minuman itu dituang ke "
        "botol-botol berisi <v:n> mL sampai penuh. Paling banyak berapa botol yang terisi penuh?")
def botol_penuh(g, butir):
    a = dalam(bulat_positif(n(g, "a"), "liter"), 1, 100, "volume")
    c, v = dalam(n(g, "c"), 1, 999, "mL"), dalam(n(g, "v"), 50, 5000, "isi botol")
    return pg_angka(butir, Fraction((a * 1000 + c) // v), "botol")


@aturan(LAMA, "pg", "<o:nama> berlatih <x:b> selama <h:n> jam <m:n> menit setiap kali latihan. Ia "
        "berlatih <k:n> kali dalam seminggu. Berapa menit seluruh waktu latihannya selama <w:n> "
        "minggu?")
def latihan(g, butir):
    h = dalam(bulat_positif(n(g, "h"), "jam"), 1, 8, "jam latihan")
    m = dalam(n(g, "m"), 1, 59, "menit")
    k = dalam(bulat_positif(n(g, "k"), "kali"), 1, 7, "kali seminggu")
    w = dalam(bulat_positif(n(g, "w"), "minggu"), 1, 52, "minggu")
    return pg_angka(butir, (h * 60 + m) * k * w, "menit")


@aturan(VOLUME_BAKU, "pg", "<o:nama> menakar <x:b> dengan gelas ukur seperti pada gambar. Semua <x> "
        "itu dituang sama banyak ke <k:n> <w:b>. Berapa mililiter <x> di tiap <w>?", "gelas")
def takar(g, butir):
    _, _, _, volume = gelas(butir)
    k = dalam(bulat_positif(n(g, "k"), "wadah"), 2, 20, "banyak wadah")
    return pg_angka(butir, volume / k, "mL")


@aturan(VOLUME_BAKU, "bs", "Sebuah <w:b> kosong bisa memuat <c:n> L air. <o:nama> menuang air ke "
        "dalamnya <k:n> kali dengan <a:k> berisi <v:n> mL, tanpa tumpah. Tentukan benar atau salah "
        "untuk setiap pernyataan.")
def tuang(g, butir):
    c = dalam(n(g, "c"), 1, 1000, "daya muat")
    k = bulat_positif(n(g, "k"), "tuangan")
    v = dalam(n(g, "v"), 50, 5000, "isi penakar")
    ada = k * v
    pastikan(ada < 1000 * c, "air tumpah: melebihi daya muat")
    kurang = 1000 * c - ada

    def cek(m, benar, *asal):
        pastikan(m.get("w", g["w"]) == g["w"], "nama wadah berubah di tengah soal")
        pastikan(m.get("a", g["a"]) == g["a"], "nama penakar berubah di tengah soal")
        return n(m, "x") == benar, asal + (benar,)

    def kali(m):
        pastikan(m["o"] == g["o"] and kurang % v == 0, "sisa tidak pas dengan penakar")
        return cek(m, kurang / v)

    return pernyataan(butir, (
        ("Agar penuh, <w:b> itu masih perlu diisi <x:n> L lagi.",
         lambda m: cek(m, kurang / 1000, c, ada / 1000)),
        ("Agar penuh, <o:nama> masih harus menuang tepat <x:n> kali lagi dengan <a:k> yang sama.",
         kali),
        ("Air di dalam <w:b> sekarang <x:n> L.", lambda m: cek(m, ada / 1000)),
    ))


@aturan(BOBOT, "pg", "<o:nama>, seorang dokter kecil, mendata lemari UKS. Ada <a:n> botol <x:k>, "
        "tiap botol berisi <c:n> butir. Satu butir beratnya <m:n> mg. Berapa gram berat seluruh "
        "butir <x> itu?")
def butir_vitamin(g, butir):
    a = dalam(bulat_positif(n(g, "a"), "botol"), 2, 100, "botol")
    c = dalam(bulat_positif(n(g, "c"), "butir"), 2, 1000, "butir")
    m = dalam(n(g, "m"), 10, 2000, "berat butir")
    return pg_angka(butir, a * c * m / 1000, "g")


@aturan(BERAT_BAKU, "pg", "Neraca pada gambar seimbang. Semua <b:b> sama beratnya. Berapa gram berat "
        "<k:n> <b>?", "neraca")
def timbang(g, butir):
    banyak, benda, timbangan = neraca(butir)
    pastikan(benda == g["b"], "nama benda berbeda dengan gambar")
    k = dalam(bulat_positif(n(g, "k"), "benda"), 2, 100, "benda")
    satu = sum(timbangan) / banyak
    pastikan(banyak >= 2 and satu.denominator == 1, "berat satu benda tidak bulat")
    return pg_angka(butir, satu * k, "g")


BERAT = r"(?:%s kg(?: %s g)?|%s g)" % ((POLA_ANGKA,) * 3)
BARANG = r"[A-Z][a-z]+(?: (?!(?:tidak|bukan|kurang|lebih|kira|sekitar)\b)[a-z]+){0,3}"
PASANG = re.compile(r"(%s) (%s) dan ([a-z]+(?: [a-z]+){0,2}) (%s)" % (BARANG, BERAT, BERAT))


def _gram(teks):
    bagian = re.findall(r"(\S+) (kg|g)", teks)
    if len(bagian) == 2:
        pastikan(angka(bagian[1][0]) < 1000, "gram melebihi 999 pada bentuk kg g")
    return sum(angka(v) * (1000 if s == "kg" else 1) for v, s in bagian)


@aturan(BERAT_BAKU, "banyak", "Berat isi <t:b> <o:nama> tidak boleh lebih dari <L:n> kg. Pilih semua "
        "pasangan barang yang boleh dimasukkan.")
def batas_tas(g, butir):
    batas = dalam(n(g, "L"), 1, 50, "batas berat") * 1000
    pastikan(len(set(butir["opsi"])) == len(butir["opsi"]), "ada pilihan kembar")
    total = []
    for opsi in butir["opsi"]:
        m = PASANG.fullmatch(opsi)
        if not m or m.group(3).split()[0] in ("tidak", "bukan", "tanpa"):
            raise asing("pasangan barang %r" % opsi)
        total.append((_gram(m.group(2)), _gram(m.group(4))))
    benar = tuple(i for i, (a, b) in enumerate(total) if a + b <= batas)
    return Kunci(benar, tuple((a, b, a + b) for a, b in total))

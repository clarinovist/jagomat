"""Cetakan pilihan ganda TKA kelompok Data: piktogram, tabel frekuensi, diagram batang, dan rata-rata."""
from __future__ import annotations

from bisect import bisect_right
from fractions import Fraction

import tka_cetak as C
import tka_cetak_data_c as A

SAJI = "Penyajian data: gambar, piktogram, diagram batang, tabel"
PAKAI = "Mengambil informasi dan memakai data"

_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat")
# (judul, benda, label baris, ikon, frasa "... %s", frasa seluruh baris)
TEMA_PIKTOGRAM = (
    ("bibit pohon yang ditanam siswa", "bibit", ("Kelas 3", "Kelas 4", "Kelas 5", "Kelas 6"), "daun",
     "bibit yang ditanam %s", "bibit yang ditanam keempat kelas"),
    ("telur yang dikumpulkan peternak", "telur", _HARI[:4], "bulat", "telur yang dikumpulkan pada hari %s",
     "telur yang dikumpulkan selama empat hari"),
    ("botol bekas yang dikumpulkan warga", "botol", ("RT 1", "RT 2", "RT 3", "RT 4"), "kotak",
     "botol yang dikumpulkan warga %s", "botol yang dikumpulkan keempat RT"),
    ("ikan yang ditangkap nelayan", "ikan", ("Pak Made", "Pak Ucok", "Pak Tono", "Pak Rudi"), "bulat",
     "ikan yang ditangkap %s", "ikan yang ditangkap keempat nelayan"),
    ("kue yang terjual di kantin", "kue", _HARI[:4], "bulat", "kue yang terjual pada hari %s",
     "kue yang terjual selama empat hari"),
    ("buku yang dipinjam di perpustakaan", "buku", ("Kelas 3", "Kelas 4", "Kelas 5", "Kelas 6"), "kotak",
     "buku yang dipinjam %s", "buku yang dipinjam keempat kelas"),
)
ISI_GAMBAR = (4, 6, 8, 10, 20)
SETENGAH_MIN, SETENGAH_MAKS = 2, 12
GAMBAR_MAKS = 12  # lebih dari ini tidak mungkin digambar dalam satu baris piktogram


# --- Piktogram: selisih dua baris ---------------------------------------------------------------------------------


def _sampel_selisih(rng):
    setengah = tuple(rng.sample(range(SETENGAH_MIN, SETENGAH_MAKS + 1), 4))
    a, b = rng.sample(range(4), 2)
    if setengah[a] < setengah[b]:
        a, b = b, a
    C.syarat(setengah[a] % 2 + setengah[b] % 2 >= 1, "harus ada setengah gambar")
    return {"tema": rng.randrange(len(TEMA_PIKTOGRAM)), "isi": rng.choice(ISI_GAMBAR), "setengah": setengah,
            "a": a, "b": b, "urutan": A.acak_urutan(rng)}


def _kandidat_selisih(p):
    k, ha, hb = p["isi"], p["setengah"][p["a"]], p["setengah"][p["b"]]
    atas_a, atas_b = (ha + 1) // 2, (hb + 1) // 2
    bawah_a, bawah_b = ha // 2, hb // 2
    return (
        ("Selisih gambar tidak dikali isinya", atas_a - atas_b, A.kurang_teks(atas_a, atas_b)),
        ("Setengah gambar dihitung penuh", (atas_a - atas_b) * k, "%d × %d − %d × %d = %d"
         % (atas_a, k, atas_b, k, (atas_a - atas_b) * k)),
        ("Setengah gambar tidak dihitung", (bawah_a - bawah_b) * k, "%d × %d − %d × %d = %d"
         % (bawah_a, k, bawah_b, k, (bawah_a - bawah_b) * k)),
        ("Dijumlah, bukan dikurangi", (ha + hb) * k // 2, A.jumlah_teks((ha * k // 2, hb * k // 2))),
        ("Hanya membaca satu baris", ha * k // 2, "%s × %d = %d" % (C.angka(Fraction(ha, 2)), k, ha * k // 2)),
    )


def _bangun_selisih(p):
    judul, benda, label, ikon, frasa, _ = TEMA_PIKTOGRAM[p["tema"]]
    k, setengah, a, b = p["isi"], p["setengah"], p["a"], p["b"]
    kunci = (setengah[a] - setengah[b]) * k // 2
    nama_a, nama_b = sorted((a, b))
    gambar, alt = A.piktogram(judul, ikon, tuple(zip(label, setengah)), k, benda)
    return C.Bahan(
        tanya="Piktogram menunjukkan banyak %s. Berapa selisih banyak %s?"
              % (judul, frasa % ("%s dan %s" % (label[nama_a], label[nama_b]))),
        pilihan=A.pilihan_ganda(kunci, _kandidat_selisih(p), p["urutan"], lambda n: "%s %s" % (C.angka(n), benda)),
        langkah=(("Baca baris %s" % label[a], "%s %s" % (C.angka(setengah[a] * k // 2), benda)),
                 ("Baca baris %s" % label[b], "%s %s" % (C.angka(setengah[b] * k // 2), benda)),
                 ("Cari selisihnya", A.kurang_teks(setengah[a] * k // 2, setengah[b] * k // 2))),
        gambar=gambar, alt=alt)


def _satuan(p, baris):
    """Satu unsur daftar = satu benda; dipakai menghitung ulang dengan mencacah."""
    return ["benda"] * (p["setengah"][baris] * (p["isi"] // 2))


def _hitung_selisih(p):
    sisa, pasangan = _satuan(p, p["a"]), _satuan(p, p["b"])
    for _ in pasangan:
        sisa = sisa[1:]
    return len(sisa)


# --- Piktogram: melengkapi baris ----------------------------------------------------------------------------------


def _sampel_lengkapi(rng):
    setengah = tuple(rng.sample(range(SETENGAH_MIN, 10), 4))
    C.syarat(sum(h % 2 for h in setengah[:3]) >= 1, "baris terisi harus memuat setengah gambar")
    return {"tema": rng.randrange(len(TEMA_PIKTOGRAM)), "isi": rng.choice(ISI_GAMBAR), "setengah": setengah,
            "kosong": rng.randrange(4), "urutan": A.acak_urutan(rng)}


def _bagian_lengkapi(p):
    terisi = tuple(h for i, h in enumerate(p["setengah"]) if i != p["kosong"])
    k = p["isi"]
    return terisi, k, sum(p["setengah"]) * k // 2, sum(terisi) * k // 2


def _kandidat_lengkapi(p):
    terisi, k, total, ada = _bagian_lengkapi(p)
    atas = sum((h + 1) // 2 for h in terisi) * k
    bawah = sum(h // 2 for h in terisi) * k
    return (
        ("Lupa dibagi isi satu gambar", total - ada, A.kurang_teks(total, ada)),
        ("Baris lain tidak dikurangkan", Fraction(total, k), "%s ÷ %d = %s"
         % (C.angka(total), k, C.angka(Fraction(total, k)))),
        ("Setengah gambar dihitung penuh", Fraction(total - atas, k), _bagi_sisa(total, atas, k)),
        ("Setengah gambar tidak dihitung", Fraction(total - bawah, k), _bagi_sisa(total, bawah, k)),
        ("Satu baris terisi tidak dikurangkan", Fraction(total - ada + terisi[-1] * k // 2, k),
         _bagi_sisa(total, ada - terisi[-1] * k // 2, k)),
        ("Gambar dianggap bernilai satu", total - sum((h + 1) // 2 for h in terisi),
         ""),
    )


def _bagi_sisa(total, ada, k):
    return "(%s − %s) ÷ %d = %s" % (C.angka(total), C.angka(ada), k, C.angka(Fraction(total - ada, k)))


def _setengah_wajar(nilai):
    return A.bulat(nilai * 2) and nilai <= GAMBAR_MAKS


def _bangun_lengkapi(p):
    judul, benda, label, ikon, _, semua = TEMA_PIKTOGRAM[p["tema"]]
    terisi, k, total, ada = _bagian_lengkapi(p)
    kosong = label[p["kosong"]]
    kunci = Fraction(p["setengah"][p["kosong"]], 2)
    baris = tuple((nama, None if i == p["kosong"] else p["setengah"][i]) for i, nama in enumerate(label))
    gambar, alt = A.piktogram(judul, ikon, baris, k, benda)
    return C.Bahan(
        tanya="Piktogram %s belum lengkap. Jumlah %s adalah %s %s. Berapa banyak gambar yang harus "
              "digambar pada baris %s?" % (judul, semua, C.angka(total), benda, kosong),
        pilihan=A.pilihan_ganda(kunci, _kandidat_lengkapi(p), p["urutan"],
                                lambda n: "%s gambar" % C.angka(n), _setengah_wajar),
        langkah=(("Jumlah tiga baris terisi", A.jumlah_teks(tuple(h * k // 2 for h in terisi))),
                 ("Sisa untuk baris kosong", A.kurang_teks(total, ada)),
                 ("Bagi isi satu gambar", "%s ÷ %d = %s" % (C.angka(total - ada), k, C.angka(kunci)))),
        gambar=gambar, alt=alt)


def _hitung_lengkapi(p):
    """Coba isi baris kosong setengah gambar demi setengah gambar sampai total cocok."""
    _, k, total, _ = _bagian_lengkapi(p)
    stok = [1 for i in range(4) if i != p["kosong"] for _ in _satuan(p, i)]
    setengah = 0
    while len(stok) < total:
        stok = stok + [1] * (k // 2)
        setengah += 1
    return Fraction(setengah, 2)


# --- Daftar data -> frekuensi ------------------------------------------------------------------------------------

# (pembuka, rentang data, nama data di tabel frekuensi)
TEMA_FREKUENSI = (
    ("Nilai ulangan Matematika %d siswa", (5, 10), "nilai"),
    ("Banyak buku yang dibaca %d siswa bulan ini", (1, 6), "banyak buku"),
    ("Ukuran sepatu %d siswa kelas 6", (33, 38), "ukuran sepatu"),
)


def _sampel_frekuensi(rng):
    tema = rng.randrange(len(TEMA_FREKUENSI))
    rendah, tinggi = TEMA_FREKUENSI[tema][1]
    data = tuple(rng.randint(rendah, tinggi) for _ in range(rng.randint(14, 18)))
    batas = rng.randint(rendah + 1, tinggi - 2)
    C.syarat(data.count(batas) >= 2, "nilai batas harus muncul")
    C.syarat(len({v for v in data if v > batas}) >= 2, "di atas batas minimal dua nilai")
    C.syarat(any(v < batas for v in data), "harus ada data di bawah batas")
    return {"tema": tema, "data": data, "batas": batas, "urutan": A.acak_urutan(rng)}


def _kandidat_frekuensi(p):
    data, batas = p["data"], p["batas"]
    n, f = len(data), data.count(batas)
    lebih = sum(1 for v in data if v > batas)
    atas = tuple(v for v in data if v > batas)
    jenis = len(set(atas))
    return (
        ("Nilai batasnya ikut dihitung", lebih + f, A.jumlah_teks((f, lebih))),
        ("Yang dihitung tidak melebihi batas", n - lebih, A.kurang_teks(n, lebih)),
        ("Yang dihitung di bawah batas", n - lebih - f, A.kurang_teks(n - lebih, f)),
        ("Menghitung jenis datanya saja", jenis, A.jumlah_teks((1,) * jenis)),
        ("Semua siswa ikut dihitung", n, A.jumlah_teks((n - lebih, lebih))),
        # Hanya jebakan: hasilnya lebih besar dari banyak siswa, jadi tidak masuk akal sebagai pilihan.
        ("Datanya dijumlah, bukan dihitung", sum(atas), ""),
    )


def _bangun_frekuensi(p):
    pembuka, (rendah, tinggi), nama = TEMA_FREKUENSI[p["tema"]]
    data, batas = p["data"], p["batas"]
    atas = tuple(v for v in range(batas + 1, tinggi + 1) if v in data)
    frekuensi = tuple(data.count(v) for v in atas)
    return C.Bahan(
        tanya="%s: %s. Dalam tabel frekuensi data itu, berapa jumlah frekuensi semua %s yang lebih dari %d?"
              % (pembuka % len(data), ", ".join(str(v) for v in data), nama, batas),
        pilihan=A.pilihan_ganda(sum(frekuensi), _kandidat_frekuensi(p), p["urutan"], lambda n: "%d siswa" % n),
        langkah=(("Data di atas %d" % batas, ", ".join(str(v) for v in atas)),
                 ("Frekuensi tiap data itu", ", ".join(str(n) for n in frekuensi)),
                 ("Jumlahkan frekuensinya", A.jumlah_teks(frekuensi))))


def _hitung_frekuensi(p):
    urut = sorted(p["data"])
    return len(urut) - bisect_right(urut, p["batas"])


# --- Diagram batang: kekurangan dari target -----------------------------------------------------------------------

# (judul sumbu, cerita, benda)
TEMA_TARGET = (
    ("Banyak botol bekas", "botol bekas yang dikumpulkan kelas 6", "botol"),
    ("Banyak buku", "buku yang disumbangkan siswa untuk pojok baca", "buku"),
    ("Banyak bibit", "bibit cabai yang ditanam kelompok tani", "bibit"),
    ("Banyak kue", "kue yang dibuat Bu Sari untuk pesanan", "kue"),
)
SKALA_BATANG = (5, 10, 20)


def _sampel_target(rng):
    skala = rng.choice(SKALA_BATANG)
    kotak = tuple(rng.sample(range(2, 9), 4))
    return {"tema": rng.randrange(len(TEMA_TARGET)), "skala": skala, "nilai": tuple(k * skala for k in kotak),
            "lebih": rng.randint(2, 8) * skala, "urutan": A.acak_urutan(rng)}


def _kandidat_target(p):
    nilai, skala = p["nilai"], p["skala"]
    ada = sum(nilai)
    target = ada + p["lebih"]

    def kurang(jumlah):
        return target - jumlah, "%s − %s = %s" % (C.angka(target), C.angka(jumlah), C.angka(target - jumlah))

    return (
        ("Lupa dikurangkan dari target", ada, A.jumlah_teks(nilai)),
        ("Satu batang terlewat", *kurang(ada - nilai[-1])),
        ("Kotak dihitung satu satuan", *kurang(ada // skala)),
        ("Satu batang dibaca kurang satu garis", *kurang(ada - skala)),
        ("Satu batang dibaca lebih satu garis", *kurang(ada + skala)),
        # Hanya jebakan: hasilnya melebihi target, jadi mustahil sebagai kekurangan.
        ("Target ditambah, bukan dikurangi", target + ada, ""),
        ("Hanya batang tertinggi dikurangkan", *kurang(max(nilai))),
    )


def _bangun_target(p):
    sumbu, cerita, benda = TEMA_TARGET[p["tema"]]
    nilai, ada = p["nilai"], sum(p["nilai"])
    target = ada + p["lebih"]
    gambar, alt = A.diagram_batang(cerita, sumbu, tuple(zip(_HARI[:4], nilai)), p["skala"])
    return C.Bahan(
        tanya="Diagram batang menunjukkan %s dari Senin sampai Kamis. Target sampai Jumat adalah %s %s. "
              "Berapa %s lagi yang diperlukan pada hari Jumat agar target tercapai?"
              % (cerita, C.angka(target), benda, benda),
        pilihan=A.pilihan_ganda(target - ada, _kandidat_target(p), p["urutan"],
                                lambda n: "%s %s" % (C.angka(n), benda)),
        langkah=(("Baca keempat batang", ", ".join(C.angka(n) for n in nilai)),
                 ("Jumlah Senin sampai Kamis", A.jumlah_teks(nilai)),
                 ("Kurangkan dari target", A.kurang_teks(target, ada))),
        gambar=gambar, alt=alt)


def _hitung_target(p):
    """Naik satu kotak demi satu kotak pada tiap batang, lalu mencacah sampai target."""
    terkumpul = [1 for tinggi in p["nilai"] for _ in range(tinggi // p["skala"]) for _ in range(p["skala"])]
    return len(range(len(terkumpul), sum(p["nilai"]) + p["lebih"]))


# --- Rata-rata ----------------------------------------------------------------------------------------------------

# (yang diukur, satuan)
TEMA_RATA = (
    ("halaman buku yang dibaca Rani", "halaman"),
    ("menit Dimas berlatih pencak silat", "menit"),
    ("telur yang dihasilkan ayam Pak Wira", "butir"),
    ("gelas es yang terjual di warung Bu Tuti", "gelas"),
    ("soal latihan yang dikerjakan Lala", "soal"),
)


def _data_rata(rng, banyak):
    """Data bulat berbeda dengan rata-rata bulat."""
    rata = rng.randint(12, 40)
    awal = [rata + rng.randint(-9, 9) for _ in range(banyak - 1)]
    data = tuple(awal + [rata * banyak - sum(awal)])
    C.syarat(len(set(data)) == banyak, "data harus berbeda")
    C.syarat(rata - 10 <= data[-1] <= rata + 10, "data terakhir terlalu jauh")
    return data


def _sampel_rata(rng):
    banyak = rng.choice((4, 5))
    return {"tema": rng.randrange(len(TEMA_RATA)), "data": _data_rata(rng, banyak), "urutan": A.acak_urutan(rng)}


def _tengah(data):
    """(nilai tengah, hitungan) data urut; hitungan hanya tersedia untuk banyak data genap."""
    urut, n = sorted(data), len(data)
    if n % 2:
        return urut[n // 2], ""
    a, b = urut[n // 2 - 1], urut[n // 2]
    return Fraction(a + b, 2), "(%d + %d) ÷ 2 = %s" % (a, b, C.angka(Fraction(a + b, 2)))


def _bagi_teks(a, b):
    return "%s ÷ %d = %s" % (C.angka(a), b, C.angka(Fraction(a, b)))


def _kandidat_rata(p):
    data = p["data"]
    n, jumlah, besar, kecil = len(data), sum(data), max(data), min(data)
    tanpa = jumlah - data[-1]
    return (
        ("Lupa dibagi banyak hari", jumlah, A.jumlah_teks(data)),
        ("Dibagi kurang satu hari", Fraction(jumlah, n - 1), _bagi_teks(jumlah, n - 1)),
        ("Memakai nilai tengah data urut", *_tengah(data)),
        ("Hanya tertinggi dan terendah", Fraction(besar + kecil, 2),
         "(%d + %d) ÷ 2 = %s" % (besar, kecil, C.angka(Fraction(besar + kecil, 2)))),
        ("Yang dicari selisih data", besar - kecil, A.kurang_teks(besar, kecil)),
        ("Dibagi lebih satu hari", Fraction(jumlah, n + 1), _bagi_teks(jumlah, n + 1)),
        ("Satu data lupa dijumlah", Fraction(tanpa, n), _bagi_teks(tanpa, n)),
    )


def _bangun_rata(p):
    ukur, satuan = TEMA_RATA[p["tema"]]
    data = p["data"]
    rata = sum(data) // len(data)
    hari = _HARI[:len(data)]
    gambar, alt = A.tabel("banyak %s" % ukur, ("Hari", satuan.capitalize()), tuple(zip(hari, data)))
    return C.Bahan(
        tanya="Tabel menunjukkan banyak %s. Berapa rata-ratanya per hari?" % ukur,
        pilihan=A.pilihan_ganda(rata, _kandidat_rata(p), p["urutan"], lambda n: "%s %s" % (C.angka(n), satuan)),
        langkah=(("Jumlahkan semua data", A.jumlah_teks(data)),
                 ("Bagi banyak hari", _bagi_teks(sum(data), len(data)))),
        gambar=gambar, alt=alt)


def _hitung_rata(p):
    """Bagi rata: pindahkan satu satuan dari yang terbanyak ke yang tersedikit sampai sama."""
    tumpukan = tuple(p["data"])
    while max(tumpukan) != min(tumpukan):
        atas, bawah = tumpukan.index(max(tumpukan)), tumpukan.index(min(tumpukan))
        tumpukan = tuple(v - (i == atas) + (i == bawah) for i, v in enumerate(tumpukan))
    return tumpukan[0]


# --- Rata-rata diketahui, satu data hilang ------------------------------------------------------------------------


def _sampel_hilang(rng):
    banyak = rng.choice((4, 5))
    return {"tema": rng.randrange(len(TEMA_RATA)), "data": _data_rata(rng, banyak), "urutan": A.acak_urutan(rng)}


def _kandidat_hilang(p):
    data = p["data"]
    n, rata, ada = len(data), sum(data) // len(data), sum(data[:-1])
    satu_kurang = ada - data[0]
    return (
        ("Rata-rata dianggap data hari itu", rata, "(%d × %d) ÷ %d = %d" % (n, rata, n, rata)),
        ("Lupa dikurangi data yang ada", n * rata, A.kali_teks(n, rata)),
        ("Memakai rata-rata data yang ada", Fraction(ada, n - 1), _bagi_teks(ada, n - 1)),
        ("Salah banyak hari saat mengali", (n - 1) * rata - ada,
         "%d × %d − %d = %d" % (n - 1, rata, ada, (n - 1) * rata - ada)),
        ("Data yang ada dikurangi rata-rata", ada - rata, A.kurang_teks(ada, rata)),
        ("Satu data lupa dikurangkan", n * rata - satu_kurang,
         "%d − %d = %d" % (n * rata, satu_kurang, n * rata - satu_kurang)),
    )


def _bangun_hilang(p):
    ukur, satuan = TEMA_RATA[p["tema"]]
    data = p["data"]
    n, rata, ada = len(data), sum(data) // len(data), sum(data[:-1])
    hari = _HARI[:n]
    isi = tuple(zip(hari, data[:-1] + ("?",)))
    gambar, alt = A.tabel("banyak %s" % ukur, ("Hari", satuan.capitalize()), isi)
    return C.Bahan(
        tanya="Rata-rata banyak %s selama %d hari adalah %d %s per hari. Di tabel, data hari %s belum diisi. "
              "Berapa banyak %s pada hari %s?" % (ukur, n, rata, satuan, hari[-1], satuan, hari[-1]),
        pilihan=A.pilihan_ganda(data[-1], _kandidat_hilang(p), p["urutan"],
                                lambda v: "%s %s" % (C.angka(v), satuan)),
        langkah=(("Jumlah semua %d hari" % n, A.kali_teks(n, rata)),
                 ("Jumlah data yang ada", A.jumlah_teks(data[:-1])),
                 ("Cari data yang hilang", A.kurang_teks(n * rata, ada))),
        gambar=gambar, alt=alt)


def _hitung_hilang(p):
    """Coba data hari terakhir dari nol sampai rata-ratanya pas."""
    data = p["data"]
    rata = Fraction(sum(data), len(data))
    ada = data[:-1]
    return next(x for x in range(1000) if Fraction(sum(ada + (x,)), len(data)) == rata)


def _jebakan(kandidat):
    return lambda p: A.jebakan_ganda(kandidat(p))


CETAKAN = (
    C.Cetakan("tka_data_piktogram_selisih", SAJI, "pg", _sampel_selisih, _bangun_selisih, _hitung_selisih,
              _jebakan(_kandidat_selisih)),
    C.Cetakan("tka_data_piktogram_lengkapi", SAJI, "pg", _sampel_lengkapi, _bangun_lengkapi, _hitung_lengkapi,
              _jebakan(_kandidat_lengkapi)),
    C.Cetakan("tka_data_frekuensi_daftar", SAJI, "pg", _sampel_frekuensi, _bangun_frekuensi, _hitung_frekuensi,
              _jebakan(_kandidat_frekuensi)),
    C.Cetakan("tka_data_batang_target", PAKAI, "pg", _sampel_target, _bangun_target, _hitung_target,
              _jebakan(_kandidat_target)),
    C.Cetakan("tka_data_rata_rata", PAKAI, "pg", _sampel_rata, _bangun_rata, _hitung_rata,
              _jebakan(_kandidat_rata)),
    C.Cetakan("tka_data_rata_hilang", PAKAI, "pg", _sampel_hilang, _bangun_hilang, _hitung_hilang,
              _jebakan(_kandidat_hilang)),
)

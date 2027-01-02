"""Aturan soal pecahan: senilai, urutan, desimal dan persen."""

import re
from fractions import Fraction

from tka_periksa_dasar import angka_di, bulat_positif, pastikan, pecahan
from tka_periksa_gambar_ukur import batang_pecahan
from tka_periksa_pilihan import n, p, pernyataan, pg, pg_angka, pg_pecahan
from tka_periksa_pola import Kunci, aturan

SENILAI = "Pecahan senilai, dengan gambar dan simbol"
BANDING = "Membandingkan dan mengurutkan pecahan"
PERSEN = "Hubungan pecahan, desimal, dan persen"


def _bagian(g, *nama):
    """Bagian dari satu keseluruhan: tiap bagian di (0, 1) dan jumlahnya < 1."""
    nilai = tuple(p(g, x) for x in nama)
    pastikan(all(0 < v < 1 for v in nilai) and sum(nilai) < 1, "bagian melebihi keseluruhan")
    return nilai


def _sisa_persen(g, butir):
    a, c = _bagian(g, "a", "c")
    return pg_angka(butir, 100 * (1 - a - c), "%")


@aturan(PERSEN, "pg", "Di kelas <o:nama>, <a:p> bagian siswa ikut <x:b>, <c:p> bagian ikut <y:b>, dan "
        "sisanya ikut <z:b>. Setiap siswa ikut satu kegiatan. Berapa persen siswa yang ikut <z>?")
def persen_kegiatan(g, butir):
    pastikan(len({g["x"], g["y"], g["z"]}) == 3, "nama kegiatan kembar")
    return _sisa_persen(g, butir)


@aturan(PERSEN, "pg", "<o:nama> memakai <a:p> bagian uang sakunya untuk <x:b> dan <c:p> bagian "
        "untuk <y:b>. Sisanya ditabung. Berapa persen uang saku yang ditabung?")
def persen_tabungan(g, butir):
    return _sisa_persen(g, butir)


@aturan(PERSEN, "pg", "Dari air satu ember, <o:nama> memakai <a:p> bagian untuk <x:k> dan <c:p> "
        "bagian untuk <y:k>. Sisanya disimpan. Berapa persen air yang disimpan?")
def persen_air(g, butir):
    pastikan(g["x"] != g["y"], "dua pemakaian tidak berbeda")
    return _sisa_persen(g, butir)


@aturan(PERSEN, "pg", "Di kebun <o:nama>, <a:p> bagian ditanami <x:b>, <c:p> bagian ditanami <y:b>, "
        "dan sisanya <z:b>. Berapa persen bagian kebun yang ditanami <z>?")
def persen_kebun(g, butir):
    pastikan(len({g["x"], g["y"], g["z"]}) == 3, "nama tanaman kembar")
    return _sisa_persen(g, butir)


def _tim(g, butir):
    nilai = {g["A"]: p(g, "a") * 100, g["B"]: p(g, "c") * 100, g["C"]: n(g, "d")}
    pastikan(len(nilai) == 3 and all(0 < v < 100 for v in nilai.values()), "data tim janggal")
    pastikan(len(set(nilai.values())) == 3, "capaian tim ada yang sama")
    urut = []

    def cek(m, lebih):
        pastikan(m["v"] == g["v"] and m["X"] != m["Y"], "pernyataan tim janggal")
        pastikan(m["X"] in nilai and m["Y"] in nilai, "tim tidak ada pada soal")
        urut.append((nilai[m["X"]], nilai[m["Y"]]))
        return nilai[m["X"]] > nilai[m["Y"]] if lebih else nilai[m["X"]] < nilai[m["Y"]]

    kunci = pernyataan(butir, (
        ("Tim <X:B> <v:k> lebih banyak daripada Tim <Y:B>.", lambda m: cek(m, True)),
        ("Tim <X:B> <v:k> lebih sedikit daripada Tim <Y:B>.", lambda m: cek(m, False)),
    ))
    return Kunci(kunci.benar, kunci.nilai, akhir=lambda i, t: _relasi_persen(t, urut[i]))


def _relasi_persen(teks, pasangan):
    m = re.fullmatch(r"(\S+)% [<>] (\S+)%", teks)
    return bool(m) and tuple(pecahan(x) for x in m.groups()) == pasangan


CAPAI = (" Tim <A:B> sudah <v:k> <a:p> bagian, Tim <B:B> <c:p> bagian, dan Tim <C:B> <d:n>%. "
         "Tentukan benar atau salah setiap pernyataan berikut.")


@aturan(PERSEN, "bs", "Tiga tim <k:k> <h:b> yang sama {panjang|luas}." + CAPAI)
def tim_pagar(g, butir):
    return _tim(g, butir)


@aturan(PERSEN, "bs", "Tiga tim <k:k> <h:b> di lahan yang sama {panjang|luas}." + CAPAI)
def tim_lahan(g, butir):
    return _tim(g, butir)


def _bentuk_senilai(butir, target, persen):
    def pecah(m):
        pastikan("/" in m["x"] or "," in m["x"], "pilihan bukan pecahan, desimal, atau persen")
        return p(m, "x") == target

    def seratus(m):
        return p(m, "x") / 100 == target

    daftar = (("<x:p>", pecah), ("<x:p>%", seratus)) if persen else (("<x:p>", pecah),)
    kunci = pernyataan(butir, daftar, kutip=not persen)
    muat = lambda i, t: re.search(r"(?<![\d,/])%s(?![\d,/])" % re.escape(butir["opsi"][i]), t)
    return Kunci(kunci.benar, kunci.nilai, akhir=muat)


@aturan(PERSEN, "banyak", "<o:nama> sudah membaca <a:p> bagian dari sebuah buku cerita. Pilih semua "
        "bentuk yang senilai dengan <a>.")
def bentuk_buku(g, butir):
    (a,) = _bagian(g, "a")
    return _bentuk_senilai(butir, a, True)


@aturan(SENILAI, "banyak", "Pilih semua pecahan yang senilai dengan <a:p>.")
def pecahan_senilai(g, butir):
    (a,) = _bagian(g, "a")
    return _bentuk_senilai(butir, a, False)


def _gambar_arsir(g, butir):
    semua, arsir = batang_pecahan(butir)
    return pg_pecahan(butir, Fraction(arsir, semua))


@aturan(SENILAI, "pg", "Perhatikan gambar. Cokelat batang milik <o:nama> terbagi menjadi potongan "
        "yang sama besar. Potongan yang diarsir sudah dimakan. Pecahan mana yang senilai dengan "
        "bagian cokelat yang sudah dimakan?", "arsir")
def arsir_cokelat(g, butir):
    return _gambar_arsir(g, butir)


@aturan(SENILAI, "pg", "Perhatikan gambar. <o:nama> menanam <x:b> di bedeng yang terbagi menjadi "
        "petak sama besar. Petak yang diarsir sudah ditanami. Pecahan mana yang senilai dengan "
        "bagian bedeng yang sudah ditanami?", "arsir")
def arsir_bedeng(g, butir):
    return _gambar_arsir(g, butir)


@aturan(SENILAI, "pg", "Perhatikan gambar. <o:nama> mengecat papan yang terbagi menjadi petak sama "
        "besar. Petak yang diarsir sudah dicat. Pecahan mana yang senilai dengan bagian papan yang "
        "sudah dicat?", "arsir")
def arsir_papan(g, butir):
    return _gambar_arsir(g, butir)


@aturan(SENILAI, "pg", "Perhatikan gambar. Pita milik <o:nama> dibagi menjadi bagian-bagian yang "
        "sama panjang. Bagian yang diarsir sudah dipakai. Pecahan mana yang senilai dengan bagian "
        "pita yang sudah dipakai?", "arsir")
def arsir_pita(g, butir):
    return _gambar_arsir(g, butir)


def _bagian_dari(g, butir, satuan):
    semua = bulat_positif(n(g, "N"), "banyak bagian")
    (f,) = _bagian(g, "f")
    ambil = f * semua
    pastikan(ambil.denominator == 1, "bagian tidak utuh")
    pastikan(ambil < semua <= 1000, "banyak bagian janggal")
    return pg_angka(butir, ambil, satuan)


@aturan(SENILAI, "pg", "<o:nama> membagi kebunnya menjadi <N:n> petak sama luas. <X:B> ditanam di "
        "<f:p> bagian kebun. Berapa petak yang ditanami <x:b>?")
def petak_kebun(g, butir):
    pastikan(g["X"].lower() == g["x"], "nama tanaman berubah di tengah soal")
    return _bagian_dari(g, butir, "petak")


@aturan(SENILAI, "pg", "<o:orang> memotong <b:b> menjadi <N:n> potong sama besar. <q:nama> boleh "
        "mengambil <f:p> <b> itu. Berapa potong yang boleh diambil <q>?")
def potong_makanan(g, butir):
    return _bagian_dari(g, butir, "potong")


@aturan(SENILAI, "pg", "<o:nama> memotong <b:b> menjadi <N:n> bagian sama panjang. Ia memakai <f:p> "
        "dari seluruh <b>. Berapa bagian yang ia pakai?")
def potong_pita(g, butir):
    return _bagian_dari(g, butir, "bagian")


@aturan(SENILAI, "pg", "<w:B> dibagi menjadi <N:n> kotak sama besar. Kelompok <o:nama> mengecat "
        "<f:p> <x:k> itu. Berapa kotak yang mereka cat?")
def kotak_mural(g, butir):
    pastikan(g["w"].split()[0].lower() == g["x"], "nama bidang berubah di tengah soal")
    return _bagian_dari(g, butir, "kotak")


def _banding_dua(butir):
    urut = []

    def cek(m, besar):
        a, b = p(m, "a"), p(m, "b")
        pastikan(0 < a < 1 and 0 < b < 1 and a != b, "pecahan pembanding janggal")
        urut.append((a, b))
        return a > b if besar else a < b

    kunci = pernyataan(butir, (
        ("<a:p> lebih besar daripada <b:p>.", lambda m: cek(m, True)),
        ("<a:p> lebih kecil daripada <b:p>.", lambda m: cek(m, False)),
    ))
    return Kunci(kunci.benar, kunci.nilai, akhir=lambda i, t: _relasi(t, urut[i]))


def _relasi(teks, pasangan):
    m = re.fullmatch(r"(\d+/\d+) [<>≥≤] (\d+/\d+)", teks)
    return bool(m) and tuple(Fraction(x) for x in m.groups()) == pasangan


@aturan(BANDING, "bs", "Tentukan benar atau salah setiap pernyataan tentang pecahan berikut.")
def banding_pernyataan(g, butir):
    return _banding_dua(butir)


def _baca_urutan(nama):
    def baca(opsi):
        bagian = tuple(opsi.split(", "))
        pastikan(sorted(bagian) == sorted(nama), "tidak dikenali: pilihan %r" % opsi)
        return bagian

    return baca


def _keliru_urutan(butir, milik, teks_asli):
    """Keliru urutan: deret pembilang/penyebut (atau terbalik) sesuai urutan opsi."""
    def cek(i, teks):
        urut = butir["opsi"][i].split(", ")
        if teks == "ditulis dari yang terbesar":
            return urut == sorted(milik, key=milik.get, reverse=True)
        jenis = teks.split(" ")[0]
        if jenis not in ("pembilang", "penyebut"):
            return False
        letak = 0 if jenis == "pembilang" else 1
        deret = [Fraction(int(teks_asli[x].split("/")[letak])) for x in urut]
        return list(angka_di(teks)) == deret

    return cek


def _langkah_urutan(milik, urut):
    def cek(langkah):
        if len(langkah) != 3:
            return False
        baru = re.findall(r"(\d+/\d+) = (\d+/\d+)", langkah[0][1])
        bawah = {b.split("/")[1] for _, b in baru}
        if len(baru) != 3 or len(bawah) != 1:
            return False
        penyebut = int(bawah.pop())
        deret = " < ".join(str(int(milik[x] * penyebut)) for x in urut)
        return langkah[1][1] == deret and langkah[2][1] == ", ".join(urut)

    return cek


def _urutkan(g, butir):
    teks = {g[x.upper()]: g[x] for x in "abc"}
    milik = {k: pecahan(v) for k, v in teks.items()}
    pastikan(len(milik) == 3, "nama kembar")
    pastikan(len(set(milik.values())) == 3, "ada dua nilai yang sama")
    pastikan(all(0 < v < 10 for v in milik.values()), "besaran tidak wajar")
    urut = tuple(sorted(milik, key=milik.get))
    kunci = pg(butir, urut, _baca_urutan(tuple(milik)))
    return Kunci(
        kunci.benar, kunci.nilai, akhir=_langkah_urutan(milik, urut),
        keliru=_keliru_urutan(butir, milik, teks), opsi=kunci.opsi,
    )


@aturan(BANDING, "pg", "Pita <A:nama> panjangnya <a:p> meter, pita <B:nama> <b:p> meter, dan pita "
        "<C:nama> <c:p> meter. Urutan nama dari pemilik pita terpendek sampai terpanjang adalah …")
def urut_pita(g, butir):
    return _urutkan(g, butir)


@aturan(BANDING, "pg", "Jarak rumah <A:nama> ke sekolah <a:p> km, rumah <B:nama> <b:p> km, dan rumah "
        "<C:nama> <c:p> km. Urutan nama dari yang rumahnya paling dekat sampai paling jauh adalah …")
def urut_rumah(g, butir):
    return _urutkan(g, butir)


@aturan(BANDING, "pg", "<A:nama> minum <a:p> liter air, <B:nama> minum <b:p> liter, dan <C:nama> "
        "minum <c:p> liter. Urutan nama dari yang minum paling sedikit sampai paling banyak adalah …")
def urut_minum(g, butir):
    return _urutkan(g, butir)


@aturan(BANDING, "pg", "Tiga anak membaca buku yang sama. <A:nama> sudah membaca <a:p> bagian, "
        "<B:nama> <b:p> bagian, dan <C:nama> <c:p> bagian. Urutan nama dari yang membaca paling "
        "sedikit sampai paling banyak adalah …")
def urut_baca(g, butir):
    return _urutkan(g, butir)


def _cukup_panjang(g, butir, benda):
    (a,) = _bagian(g, "a")
    urut, nama = [], set()

    def cek(m):
        pastikan(m["B"] == benda and m["w"] not in nama, "nama pilihan janggal")
        nama.add(m["w"])
        x = p(m, "x")
        pastikan(0 < x < 10, "besaran tidak wajar")
        urut.append((x, a))
        return x >= a

    kunci = pernyataan(butir, (("<B:B> <w:k>: <x:p> meter", cek),))
    return Kunci(kunci.benar, kunci.nilai, akhir=lambda i, t: _relasi(t, urut[i]))


def _cukup_liter(g, butir):
    (a,) = _bagian(g, "a")
    urut, nama = [], set()

    def cek(m):
        pastikan(m["w"] not in nama, "nama pilihan janggal")
        nama.add(m["w"])
        x = p(m, "x")
        pastikan(0 < x < 10, "besaran tidak wajar")
        urut.append((x, a))
        return x >= a

    kunci = pernyataan(butir, (("Wadah <w:k>: <x:p> liter", cek),))
    return Kunci(kunci.benar, kunci.nilai, akhir=lambda i, t: _relasi(t, urut[i]))


@aturan(BANDING, "banyak", "Kue <o:nama> memerlukan santan paling sedikit <a:p> liter. Pilih semua "
        "wadah yang isi santannya cukup.")
def santan_cukup(g, butir):
    return _cukup_liter(g, butir)


@aturan(BANDING, "banyak", "<o:nama> memerlukan papan paling sedikit <a:p> meter untuk membuat "
        "<x:b>. Pilih semua papan yang cukup panjang.")
def papan_cukup(g, butir):
    return _cukup_panjang(g, butir, "Papan")


@aturan(BANDING, "banyak", "<o:nama> memerlukan pita paling sedikit <a:p> meter untuk mengikat "
        "<x:b>. Pilih semua pita yang cukup panjang.")
def pita_cukup(g, butir):
    return _cukup_panjang(g, butir, "Pita")

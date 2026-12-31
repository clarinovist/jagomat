"""Kuis 5 soal di halaman depan `/tka`: soal, kunci, langkah singkat, dan gambar SVG statis.

Soalnya sengaja berbeda dari 90 soal tryout. Modul murni: tanpa DB dan tanpa masukan pengguna, jadi teks dan gambar
boleh disisipkan server ke halaman. Warna gambar diatur CSS halaman lewat kelas (`tka_landing_style`).
"""
from __future__ import annotations

from dataclasses import dataclass

JENIS_PG = "pg"
JENIS_BANYAK = "banyak"
JENIS_BS = "bs"

DATA_BUKU = (("Sen", 12), ("Sel", 18), ("Rab", 9), ("Kam", 21))

_DASAR_BATANG = 140
_TINGGI_PER_BUKU = 5.2
_LEBAR_BATANG = 52
_JARAK_BATANG = 76


@dataclass(frozen=True)
class SoalKuis:
    """`kunci`: indeks opsi yang tepat ("pg"/"banyak"), atau 1 benar / 0 salah per pernyataan ("bs").

    `langkah`: pasangan (keterangan 2-5 kata, hitungan).
    """

    materi: str
    jenis: str
    tanya: str
    opsi: tuple
    kunci: tuple
    langkah: tuple
    gambar: str = ""


def _bingkai(judul: str, isi: str) -> str:
    return ('<svg class="tka-gambar" viewBox="0 0 340 170" role="img" xmlns="http://www.w3.org/2000/svg">'
            f"<title>{judul}</title>{isi}</svg>")


def _taman() -> str:
    return _bingkai(
        "Taman persegi panjang, panjang 12 meter dan lebar 8 meter",
        '<rect class="tka-g-tanah" x="50" y="10" width="210" height="126" rx="4"/>'
        '<path class="tka-g-batang-pohon" d="M95 96v-20M200 60v-20M150 112v-16"/>'
        '<g class="tka-g-daun"><circle cx="95" cy="66" r="16"/><circle cx="200" cy="32" r="14"/>'
        '<circle cx="150" cy="88" r="13"/></g>'
        '<g class="tka-g-teks"><text x="155" y="162" text-anchor="middle">12 m</text>'
        '<text x="272" y="79">8 m</text></g>')


def _batang(urutan: int, label: str, nilai: int) -> str:
    x = 30 + urutan * _JARAK_BATANG
    tengah = x + _LEBAR_BATANG // 2
    tinggi = nilai * _TINGGI_PER_BUKU
    atas = _DASAR_BATANG - tinggi
    warna = "tka-g-genap" if urutan % 2 == 0 else "tka-g-ganjil"
    return (f'<rect class="{warna}" x="{x}" y="{atas:.1f}" width="{_LEBAR_BATANG}" height="{tinggi:.1f}" rx="6"/>'
            f'<text x="{tengah}" y="{atas - 6:.1f}">{nilai}</text><text x="{tengah}" y="162">{label}</text>')


def _diagram_buku() -> str:
    rinci = ", ".join(f"{hari} {jumlah}" for hari, jumlah in DATA_BUKU)
    batang = "".join(_batang(urutan, hari, jumlah) for urutan, (hari, jumlah) in enumerate(DATA_BUKU))
    return _bingkai(f"Diagram batang buku yang dipinjam: {rinci}",
                    f'<g class="tka-g-teks" text-anchor="middle">{batang}</g>')


KUIS = (
    SoalKuis(
        materi="Persen", jenis=JENIS_PG,
        tanya="Harga sebuah tas Rp150.000. Toko memberi potongan 20%. Berapa yang harus dibayar?",
        opsi=("Rp30.000", "Rp120.000", "Rp130.000", "Rp148.000"), kunci=(1,),
        langkah=(("Potongan 20%", "20% × 150.000 = 30.000"), ("Yang harus dibayar", "150.000 − 30.000 = 120.000")),
    ),
    SoalKuis(
        materi="Keliling", jenis=JENIS_PG,
        tanya="Ani berlari mengelilingi taman ini satu kali. Berapa meter jaraknya?",
        opsi=("20 meter", "40 meter", "48 meter", "96 meter"), kunci=(1,),
        langkah=(("Keliling taman", "2 × (12 + 8) = 40 m"), ("Kalau yang luas", "12 × 8 = 96 m²")),
        gambar=_taman(),
    ),
    SoalKuis(
        materi="Pecahan senilai", jenis=JENIS_BANYAK,
        tanya="Mana saja yang nilainya sama dengan ¾?",
        opsi=("0,75", "34%", "6/8", "75%"), kunci=(0, 2, 3),
        langkah=(("Yang senilai", "¾ = 6/8 = 0,75 = 75%"), ("Yang tidak senilai", "34% = 0,34")),
    ),
    SoalKuis(
        materi="Waktu", jenis=JENIS_PG,
        tanya="Film mulai pukul 15.40 dan selesai pukul 17.15. Berapa lama filmnya?",
        opsi=("1 jam 25 menit", "1 jam 35 menit", "2 jam 25 menit", "2 jam 35 menit"), kunci=(1,),
        langkah=(("15.40 sampai 16.40", "1 jam"), ("16.40 sampai 17.15", "35 menit")),
    ),
    SoalKuis(
        materi="Membaca data", jenis=JENIS_BS,
        tanya="Diagram buku yang dipinjam dari perpustakaan. Benar atau salah?",
        opsi=("Rata-ratanya 15 buku sehari", "Pinjaman Selasa dua kali Senin",
              "Kamis lebih banyak 12 buku dari Rabu"),
        kunci=(1, 0, 1),
        langkah=(("Rata-rata per hari", "60 ÷ 4 = 15"), ("Dua kali Senin", "2 × 12 = 24, Selasa 18"),
                 ("Kamis dikurangi Rabu", "21 − 9 = 12")),
        gambar=_diagram_buku(),
    ),
)

# Contoh pembahasan yang dibaca orang tua di halaman depan; bukan soal kuis atau tryout, jadi jawabannya boleh tampil.
CONTOH = SoalKuis(
    materi="Uang", jenis=JENIS_PG,
    tanya="Ibu membeli 4 kg jeruk. Harganya Rp18.000 per kg. Ibu membayar Rp100.000. Berapa kembaliannya?",
    opsi=("Rp18.000", "Rp28.000", "Rp72.000", "Rp82.000"), kunci=(1,),
    langkah=(("Harga 4 kg jeruk", "4 × 18.000 = 72.000"), ("Uang kembalian", "100.000 − 72.000 = 28.000")),
)
CONTOH_JAWABAN_ANAK = 2

"""Belajar jenis soal (anak): daftar jenis event, contoh berjawaban, dan lima soal per putaran, tanpa sesi lomba.

Soal dibuat ulang deterministik dari seed SHA-256 (bukan `hash()`): `belajar:{siswa_id}:{template_id}:{hari_wib}:{putaran}:
{nomor}[:percobaan]`, jadi GET soal dan POST jawab membangun soal yang sama tanpa menyimpan apa pun. Tidak ada baris baru di
`lomba_sesi`/`lomba_soal`, sehingga Belajar otomatis di luar nilai terbaik, banding, tren, target harian, dan Sering salah.

Invarian: contoh dan kelima soal TIDAK PERNAH bertanda tangan sama dengan soal tersimpan anak itu (semua sesi, termasuk
yang berjalan; `contest_contoh.tanda_tersimpan`), dengan contoh hari itu, atau dengan soal lain di putaran yang sama.
Bila generator gagal atau semua percobaan bertabrakan, hasilnya None (pemanggil menampilkan jenis tanpa contoh / tidak bisa
dimulai, bukan galat). Label kesalahan pengecoh tidak pernah keluar dari modul ini: `SoalBelajar` membawa soal yang labelnya sudah dikosongkan dan SVG-nya tanpa atribut `data-*`.
Satu-satunya akses DB di sini: `contest_contoh.tanda_tersimpan` (SELECT).
"""
from __future__ import annotations

import dataclasses
import hashlib
import random
import re
from dataclasses import dataclass
from typing import FrozenSet, Optional, Sequence, Tuple

import contest_belajar_nama
import contest_contoh as CC
import contest_core as C
import contest_results

KUNCI_SAKELAR = "lomba_belajar_aktif"   # sakelar Pengaturan les; bawaan mati
JUMLAH_SOAL = 5
MAKS_PUTARAN = 99
MAKS_PERCOBAAN = 8                       # seed bergaram berikutnya bila soal bertabrakan
BYTE_SEED = 8                            # 64 bit dari awal digest SHA-256
PANJANG_SIDIK = 16                       # heksadesimal; cukup untuk membedakan soal basi, tidak memuat parameter soal
NAMA_KHUSUS_ANAK: dict = {}              # id jenis -> nama ramah anak yang menimpa label Guru (kosong = pakai label Guru)
_AWALAN_SASMO = re.compile(r"^SASMO P\d: ")
_ID_SASMO = re.compile(r"^sasmo_p\d_([a-z0-9_]+)$")
# Nama ramah anak per keluarga jenis SASMO (semua jenis kelas 2); keluarga lain memakai label Guru tanpa awalan.
NAMA_ANAK_SASMO = {
    "ayam_kelinci": "Ayam dan kelinci", "barisan": "Barisan bilangan", "dadu": "Lempar dadu",
    "diagram_batang": "Membaca diagram", "digit_halaman": "Nomor halaman buku",
    "hitung_persegi_panjang": "Menghitung persegi", "hitung_segitiga": "Menghitung segitiga",
    "hitung_trik": "Hitung cepat", "jam": "Jam dan waktu", "jarak_tiang": "Jarak pohon berjajar",
    "jumlah_selisih": "Jumlah dan selisih", "kalender_hari": "Hari dan tanggal", "kelipatan_hitung": "Kelipatan",
    "kerja_mundur": "Kerja mundur", "konversi_satuan": "Satuan dan uang", "korek": "Batang korek",
    "kriptaritma": "Huruf menjadi angka", "kubus_cat": "Kubus dicat", "lintasan_grid": "Jalan terpendek",
    "persamaan_lambang": "Buah menjadi angka", "pola_berulang": "Pola berulang", "putar_cermin": "Putar dan cermin",
    "sarang_merpati": "Ambil tanpa melihat", "umur_rantai": "Selisih umur", "urutan_baris": "Urutan anak berbaris",
    "susun_bilangan": "Menyusun bilangan", "angka_hilang": "Angka yang hilang", "tumpukan_kubus": "Tumpukan kubus",
    "jaring_kubus": "Jaring kubus", "teka_kisi": "Teka-teki kisi", "piktogram": "Piktogram dan turus",
    "antrean": "Anak dalam antrean", "tanda_hilang": "Tanda yang hilang", "persen_cerita": "Persen dalam cerita",
    "campuran": "Campuran dua bahan", "tampak_kubus": "Tampak kubus",
    "angka_terbalik": "Angka diputar terbalik", "pewarnaan_peta": "Mewarnai peta", "jadwal_optimal": "Jadwal paling cepat",
    "cara_bayar": "Cara membayar", "digit_hilang": "Angka agar habis dibagi", "digit_terakhir": "Angka satuan",
    "kecepatan_kerja": "Kecepatan dan keran", "logika_jujur": "Jujur atau bohong", "luas_arsir": "Luas daerah arsiran",
    "pecahan_sisa": "Pecahan dari sisa", "rasio_pindah": "Perbandingan berubah", "teleskopik": "Jumlah pecahan berantai",
}
_POLA_ISIAN = re.compile(r"^[0-9]{1,6}$")


@dataclass(frozen=True)
class SoalBelajar:
    """Satu soal Belajar siap tampil. `huruf_kunci` None untuk isian. `soal` sudah lewat `untuk_anak` (label kesalahan dikosongkan, SVG tanpa `data-*`)."""

    nomor: int
    soal: C.SoalLomba
    pilihan: Tuple[str, ...]
    gambar_pilihan: Tuple[str, ...]
    huruf_kunci: Optional[str]


@dataclass(frozen=True)
class Penilaian:
    """Hasil periksa: `sah` False bila bentuk jawaban salah (bukan sekadar belum tepat)."""

    sah: bool
    benar: bool = False


def nama_jenis(template_id: str) -> str:
    """Nama jenis untuk anak: `NAMA_KHUSUS_ANAK` per id, `NAMA_ANAK_SASMO` per keluarga, `NAMA_ANAK_LAIN` (bank lomba lama dan OSN), lalu label Guru."""
    if template_id in NAMA_KHUSUS_ANAK:
        return NAMA_KHUSUS_ANAK[template_id]
    keluarga = _ID_SASMO.match(template_id)
    if keluarga is not None and keluarga.group(1) in NAMA_ANAK_SASMO:
        return NAMA_ANAK_SASMO[keluarga.group(1)]
    if template_id in contest_belajar_nama.NAMA_ANAK_LAIN:
        return contest_belajar_nama.NAMA_ANAK_LAIN[template_id]
    return _AWALAN_SASMO.sub("", contest_results.label_jenis(template_id))


def urut_jenis(pool: Sequence[C.Template]) -> Tuple[C.Template, ...]:
    """Semua jenis pool, urut topik (urutan `C.SEMUA_TOPIK`) lalu tingkat, lalu nama (stabil dan deterministik)."""
    urutan_topik = {topik: i for i, topik in enumerate(C.SEMUA_TOPIK)}
    return tuple(sorted(pool, key=lambda t: (urutan_topik.get(t.topik, len(urutan_topik)), t.tingkat,
                                              nama_jenis(t.id), t.id)))


def _seed(siswa_id: int, template_id: str, hari: int, putaran: int, nomor: int, percobaan: int) -> int:
    garam = f":{percobaan}" if percobaan else ""
    kunci = f"belajar:{int(siswa_id)}:{template_id}:{int(hari)}:{int(putaran)}:{int(nomor)}{garam}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(kunci).digest()[:BYTE_SEED], "big")


def untuk_anak(soal: C.SoalLomba) -> C.SoalLomba:
    """Salinan soal yang aman dirender ke anak: label kesalahan pengecoh dikosongkan (hanya Guru yang boleh membacanya) dan
    atribut `data-*` SVG dibuang (membuka jawaban lewat view-source; sama dengan yang dilakukan penyimpanan sesi)."""
    bersih = tuple(dataclasses.replace(pengecoh, kesalahan="", svg=C.tanpa_atribut_data(pengecoh.svg))
                   for pengecoh in soal.pengecoh)
    return dataclasses.replace(soal, pengecoh=bersih, svg=C.tanpa_atribut_data(soal.svg),
                               kunci_svg=C.tanpa_atribut_data(soal.kunci_svg))


def _bangun(template: C.Template, seed: int, nomor: int) -> SoalBelajar:
    """Soal dan urutan pilihannya dari satu RNG berbenih; GagalMembuatSoal bila template gagal."""
    rng = random.Random(seed)
    soal = C.buat_soal(template, rng)
    bersih = untuk_anak(soal)
    if soal.jenis != C.JENIS_PG:
        return SoalBelajar(nomor, bersih, (), (), None)
    letak = rng.randrange(len(soal.pengecoh) + 1)
    pilihan = C.susun_pilihan(soal, letak, rng)
    huruf = C.huruf_pilihan(len(pilihan))[letak]
    return SoalBelajar(nomor, bersih, pilihan, C.gambar_pilihan(bersih, pilihan), huruf)


def _soal_unik(template: C.Template, siswa_id: int, hari: int, putaran: int, nomor: int,
               larangan: FrozenSet[str]) -> Optional[SoalBelajar]:
    for percobaan in range(MAKS_PERCOBAAN):
        try:
            butir = _bangun(template, _seed(siswa_id, template.id, hari, putaran, nomor, percobaan), nomor)
        except C.GagalMembuatSoal:
            return None
        if C.tanda_tangan(butir.soal) not in larangan:
            return butir
    return None


def rakit_putaran(template: C.Template, siswa_id: int, hari: int, putaran: int,
                  larangan: FrozenSet[str]) -> Optional[Tuple[SoalBelajar, ...]]:
    """Lima soal putaran ini (nomor 1..5), saling berbeda dan tanpa tanda tangan di `larangan`; None bila salah satu gagal."""
    hasil = []
    for nomor in range(1, JUMLAH_SOAL + 1):
        butir = _soal_unik(template, siswa_id, hari, putaran, nomor, larangan)
        if butir is None:
            return None
        hasil.append(butir)
        larangan = larangan | {C.tanda_tangan(butir.soal)}
    return tuple(hasil)


@dataclass(frozen=True)
class SiapJenis:
    """Contoh hari ini (bisa None) dan larangan tanda tangan untuk soal putaran jenis ini."""

    contoh: Optional[C.SoalLomba]
    larangan: FrozenSet[str]


def siapkan_jenis(kon, siswa_id: int, template: C.Template, hari: int) -> SiapJenis:
    """Contoh hari ini (fungsi yang sama dengan kartu orang tua) dan larangan: soal tersimpan anak + tanda contoh."""
    tersimpan = CC.tanda_tersimpan(kon, siswa_id, [template.id])
    contoh = CC.contoh_soal(template.id, siswa_id, hari, tersimpan)
    if contoh is None:
        return SiapJenis(None, tersimpan)
    return SiapJenis(untuk_anak(contoh), tersimpan | {C.tanda_tangan(contoh)})


def sidik(butir: SoalBelajar) -> str:
    """Sidik soal untuk form jawab: SHA-256 tanda tangan (bukan tanda tangan mentah, yang memuat parameter soal).

    POST membandingkannya dengan soal yang dibuat ulang; beda berarti layar anak sudah basi (hari WIB berganti atau soal
    tersimpan anak bertambah di antara GET dan POST), jadi jawaban tidak dinilai terhadap soal yang tidak dilihatnya.
    """
    return hashlib.sha256(f"sidik:{C.tanda_tangan(butir.soal)}".encode("utf-8")).hexdigest()[:PANJANG_SIDIK]


def buang_spasi(teks: str) -> str:
    return "".join(teks.split())


def periksa(butir: SoalBelajar, jawaban: str) -> Penilaian:
    """Periksa jawaban terhadap soal yang dibuat ulang server. PG: huruf pilihan; isian: 1-6 digit (spasi dibuang).

    Kebenaran selalu lewat `C.jawaban_benar` pada teks pilihan / angka; kunci dari klien tidak pernah dipakai.
    """
    soal = butir.soal
    if soal.jenis == C.JENIS_PG:
        huruf = jawaban.strip().upper()
        semua = C.huruf_pilihan(len(butir.pilihan))
        if huruf not in semua:
            return Penilaian(False)
        return Penilaian(True, C.jawaban_benar(soal.kunci, butir.pilihan[semua.index(huruf)], C.JENIS_PG))
    bersih = buang_spasi(jawaban)
    if _POLA_ISIAN.match(bersih) is None:
        return Penilaian(False)
    return Penilaian(True, C.jawaban_benar(soal.kunci, bersih, C.JENIS_ISIAN))

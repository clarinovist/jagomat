"""Proyeksi bergambar untuk jenis soal cek kelas 1-2 milik topik `cek-blueprint` (keputusan Pemilik 15 Des 2026).

Jenis di sini memakai descriptor `adegan_awal` v1 yang sudah ada dan ikut sakelar keluarga visual
`matematika-awal` (didaftarkan lewat `topic_matematika_awal_visual._PROYEKTOR`). Kunci, pilihan ganda,
malrule, dan pembahasan tetap milik soal sumber. Kalimat pertanyaan DIAMBIL dari teks soal sumber; bila
bentuk teks sumber berubah proyeksi gagal keras (ValueError).

`data_selisih_gambar_awal` (kelas 1 nomor 19): tiga baris ikon menggantikan deret titik hitam. Tambahan
("Lalu ... ditambah N lagi") sengaja tetap di kalimat, karena itu langkah hitung, bukan isi gambar.
`turus_baca_awal` (kelas 1 nomor 9): garis turus digambar (kelompok lima dengan coretan miring) menggantikan
deretan karakter `|`; nilai sampai 18 garis per baris.
Tiga soal data memakai tabel; tujuh gambar berikutnya (banding satuan, posisi benda, pola bangun, pola
warna/buah dari `pola_posisi`, penggaris, potongan pita, susunan bangun) memakai sub-adegan di
`adegan_awal_cek_data`. Angka yang kini terbaca dari gambar DIBUANG dari kalimat.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Tuple

import cek_blueprint_p1 as sumber
import awal_pola_posisi as sumber_pola
import cek_blueprint_p2 as sumber_p2
from adegan_awal_cek_data import POLA_SEBARIS
from visual_contract import DescriptorVisual

TEMPLATE_SELISIH_GAMBAR = "data_selisih_gambar_awal"
_FIELD_SELISIH_GAMBAR = {"data", "nilai", "i", "j", "t"}
# Kategori soal sumber -> nama ikon di allow-list `adegan_awal_data.IKON_DIDUKUNG`.
IKON_KATEGORI = {"apel": "apel", "jeruk": "jeruk", "pisang": "pisang", "bola": "bola", "mobil": "mobil",
                 "boneka": "boneka"}
SATUAN_IKON = 1


def _pertanyaan_selisih_gambar(parameter: Mapping[str, Any], soal) -> str:
    """Dua kalimat penutup soal sumber (tambahan + pertanyaan), setelah deret titik dibuang."""
    judul, kategori, satuan = sumber.DATA_GAMBAR[parameter["data"]]
    baris = " ".join(f"{k.capitalize()}: {'●' * n}" for k, n in zip(kategori, parameter["nilai"]))
    kepala = f"Diagram gambar {judul}. Satu titik hitam mewakili {SATUAN_IKON} {satuan}. {baris} "
    if not soal.teks.startswith(kepala):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    sisa = soal.teks[len(kepala):]
    if "●" in sisa or not sisa.startswith("Lalu ") or not sisa.endswith("?"):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def proyeksi_selisih_gambar(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    if set(parameter) != _FIELD_SELISIH_GAMBAR:
        raise ValueError(f"field parameter {TEMPLATE_SELISIH_GAMBAR} tidak tepat: {sorted(parameter)!r}")
    soal = sumber.data_selisih_gambar_awal(**dict(parameter))
    _judul, kategori, satuan = sumber.DATA_GAMBAR[parameter["data"]]
    data = {
        "adegan": "deret_ikon",
        "baris": [{"nama": k.capitalize(), "ikon": IKON_KATEGORI[k], "jumlah": n}
                  for k, n in zip(kategori, parameter["nilai"])],
        "satuan_ikon": SATUAN_IKON,
        "tanya": {"varian": "selisih", "x": parameter["i"], "y": parameter["j"]},
    }
    teks = (f"Perhatikan gambar. Satu gambar mewakili {SATUAN_IKON} {satuan}.\n"
            f"{_pertanyaan_selisih_gambar(parameter, soal)}")
    return teks, DescriptorVisual("adegan_awal", 1, data)


# ── turus_baca_awal ──────────────────────────────────────────────────────

TEMPLATE_TURUS_BACA = "turus_baca_awal"
_FIELD_TURUS_BACA = {"data", "nilai", "i", "k"}
NARASI_TURUS = ("Perhatikan gambar turus. Satu garis berarti satu, tiap lima garis dikelompokkan "
                "dengan coretan miring.")


def _pertanyaan_turus_baca(parameter: Mapping[str, Any], soal) -> str:
    judul, kategori, _satuan = sumber.DATA_TURUS[parameter["data"]]
    baris = " ".join(f"{nama.capitalize()}: {sumber._turus(n)}" for nama, n in zip(kategori, parameter["nilai"]))
    kepala = f"Turus banyak {judul}. Satu garis (|) berarti satu, dan ||||| berarti lima. {baris} "
    sisa = soal.teks[len(kepala):]
    if not soal.teks.startswith(kepala) or "|" in sisa or any(h.isdigit() for h in sisa) \
            or not sisa.startswith("Berapa banyak ") or not sisa.endswith("?"):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def proyeksi_turus_baca(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    if set(parameter) != _FIELD_TURUS_BACA:
        raise ValueError(f"field parameter {TEMPLATE_TURUS_BACA} tidak tepat: {sorted(parameter)!r}")
    soal = sumber.turus_baca_awal(**dict(parameter))
    kategori = sumber.DATA_TURUS[parameter["data"]][1]
    data = {
        "adegan": "turus",
        "baris": [{"nama": nama.capitalize(), "jumlah": n} for nama, n in zip(kategori, parameter["nilai"])],
        "tanya": {"varian": "baca", "i": parameter["i"]},
    }
    return f"{NARASI_TURUS}\n{_pertanyaan_turus_baca(parameter, soal)}", DescriptorVisual("adegan_awal", 1, data)


# ── tabel: data_terbanyak_awal, data_selisih_awal, data_cerita_dua_langkah_awal ──

TEMPLATE_TERBANYAK = "data_terbanyak_awal"
TEMPLATE_SELISIH_TABEL = "data_selisih_awal"
TEMPLATE_DUA_LANGKAH = "data_cerita_dua_langkah_awal"
KEPALA_NILAI = "Banyak"


def _tabel(kepala: str, kategori, nilai) -> DescriptorVisual:
    data = {"adegan": "tabel", "kepala": [kepala, KEPALA_NILAI],
            "baris": [{"nama": nama.capitalize(), "nilai": n} for nama, n in zip(kategori, nilai)]}
    return DescriptorVisual("adegan_awal", 1, data)


def _sisa_setelah(teks: str, kepala: str) -> str:
    """Kalimat soal sumber setelah bagian data; tidak boleh lagi memuat angka."""
    sisa = teks[len(kepala):]
    if not teks.startswith(kepala) or not sisa.endswith("?") or any(h.isdigit() for h in sisa):
        raise ValueError("bentuk teks soal sumber berubah; proyeksi perlu disesuaikan")
    return sisa


def _periksa_field(parameter: Mapping[str, Any], field: set, nama: str) -> None:
    if set(parameter) != field:
        raise ValueError(f"field parameter {nama} tidak tepat: {sorted(parameter)!r}")


def proyeksi_terbanyak(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"data", "nilai", "besar"}, TEMPLATE_TERBANYAK)
    soal = sumber.data_terbanyak_awal(**dict(parameter))
    judul, kategori, _satuan = sumber.DATA_PILIH[parameter["data"]]
    isi = ", ".join(f"{k} {n}" for k, n in zip(kategori, parameter["nilai"]))
    sisa = _sisa_setelah(soal.teks, f"Tabel {judul}: {isi}. ")
    return f"Perhatikan tabel {judul}.\n{sisa}", _tabel("Pilihan", kategori, parameter["nilai"])


def _proyeksi_tabel_p2(template_id: str) -> Any:
    def proyeksi(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
        _periksa_field(parameter, {"data", "nilai", "i", "j", "k"}, template_id)
        soal = getattr(sumber_p2, template_id)(**dict(parameter))
        judul, kategori, _satuan = sumber_p2.DATA_TABEL[parameter["data"]]
        kepala = f"Tabel banyak {judul}: {sumber_p2._baris_tabel(kategori, parameter['nilai'])}. "
        sisa = _sisa_setelah(soal.teks, kepala)
        return f"Perhatikan tabel banyak {judul}.\n{sisa}", _tabel("Jenis", kategori, parameter["nilai"])
    return proyeksi


# ── tujuh gambar berikutnya: banding satuan, posisi, pola, penggaris, pita, susunan bangun ──

TEMPLATE_BANDING = "lebih_panjang_berat_awal"
TEMPLATE_POSISI = "posisi_benda_awal"
TEMPLATE_POLA_BANGUN = "pola_bangun_awal"
TEMPLATE_POLA_POSISI = sumber_pola.TEMPLATE_ID
TEMPLATE_PENGGARIS = "ukur_panjang_baku_awal"
TEMPLATE_PITA = "pecahan_bagian_sama"
TEMPLATE_SUSUN = "bangun_gabung_awal"
BENTUK_BERUBAH = "bentuk teks soal sumber berubah; proyeksi perlu disesuaikan"
# Benda soal posisi -> ikon di allow-list; semua benda `BENDA_POSISI` wajib ada di sini.
IKON_POSISI = {nama: nama for nama in ("bola", "topi", "buku", "gelas", "boneka", "tas", "sepatu", "jam")}
PENGANTAR_BANDING = {
    "panjang": "Perhatikan gambar. Tiap benda diukur dengan klip yang disusun berjajar.",
    "berat": "Perhatikan gambar. Tiap benda seimbang dengan kelereng pada barisnya.",
}
# Urutan sama dengan `cek_blueprint_p2.SUSUNAN_BANGUN`.
SUSUNAN_GAMBAR = ("persegi_dua_segitiga", "persegi_empat_segitiga", "persegi_panjang_dua_persegi",
                  "persegi_panjang_dua_segitiga")


def _adegan(data: dict) -> DescriptorVisual:
    return DescriptorVisual("adegan_awal", 1, data)


def _pengantar_pola(kategori: str, banyak_suku: int) -> str:
    """Pola yang tidak muat satu baris digambar dua baris; urutan bacanya disebut di kalimat."""
    dasar = f"Perhatikan pola {kategori} pada gambar."
    if banyak_suku + 1 <= POLA_SEBARIS:
        return dasar
    return f"{dasar} Baca dari kiri ke kanan, mulai dari baris atas."


def _sama_persis(teks: str, harapan: str) -> None:
    if teks != harapan:
        raise ValueError(BENTUK_BERUBAH)


def proyeksi_banding(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"ukur", "benda", "nilai", "besar"}, TEMPLATE_BANDING)
    soal = sumber.lebih_panjang_berat_awal(**dict(parameter))
    besaran, satuan, _besar, _kecil, daftar = sumber.UKUR_BANDING[parameter["ukur"]]
    nama = [daftar[i] for i in parameter["benda"]]
    kata = "panjangnya" if besaran == "panjang" else "seimbang dengan"
    kepala = ". ".join(f"{n.capitalize()} {kata} {x} {satuan}" for n, x in zip(nama, parameter["nilai"])) + ". "
    sisa = _sisa_setelah(soal.teks, kepala)
    data = {"adegan": "banding_satuan", "satuan": satuan,
            "baris": [{"nama": n.capitalize(), "jumlah": x} for n, x in zip(nama, parameter["nilai"])]}
    return f"{PENGANTAR_BANDING[besaran]}\n{sisa}", _adegan(data)


def proyeksi_posisi(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"benda", "arah"}, TEMPLATE_POSISI)
    soal = sumber.posisi_benda_awal(**dict(parameter))
    nama = [sumber.BENDA_POSISI[i] for i in parameter["benda"]]
    sisa = _sisa_setelah(soal.teks, f"Di atas meja ada benda berjajar dari kiri ke kanan: {sumber._daftar(nama)}. ")
    data = {"adegan": "deret_benda", "benda": [{"nama": n, "ikon": IKON_POSISI[n]} for n in nama]}
    return f"Perhatikan benda yang berjajar di atas meja.\n{sisa}", _adegan(data)


def proyeksi_pola_bangun(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"urutan", "panjang"}, TEMPLATE_POLA_BANGUN)
    soal = sumber.pola_bangun_awal(**dict(parameter))
    pola = [sumber.BANGUN_POLA[i] for i in parameter["urutan"]]
    suku = [pola[x % len(pola)] for x in range(parameter["panjang"])]
    sisa = _sisa_setelah(soal.teks, f"Perhatikan pola bangun berikut: {', '.join(suku)}, ... ")
    return f"{_pengantar_pola('bangun', len(suku))}\n{sisa}", _adegan({"adegan": "pola", "jenis": "bangun", "suku": suku})


def proyeksi_pola_posisi(parameter: Mapping[str, Any]):
    """Hanya varian `pola` yang bergambar; urutan dan letak sengaja tetap teks (gambarnya membuka jawaban)."""
    if parameter.get("varian") != "pola":
        return None
    soal = sumber_pola.pola_posisi(**dict(parameter))
    kategori = parameter["kategori"]
    suku = [sumber_pola._suku(dict(parameter), i) for i in range(parameter["tampil"])]
    sisa = _sisa_setelah(soal.teks, f"Perhatikan pola {kategori} berikut: {', '.join(suku)}, ... ")
    jenis = "warna" if kategori == "warna" else "ikon"
    return f"{_pengantar_pola(kategori, len(suku))}\n{sisa}", _adegan({"adegan": "pola", "jenis": jenis, "suku": suku})


def proyeksi_penggaris(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"nama", "benda", "a", "b"}, TEMPLATE_PENGGARIS)
    soal = sumber_p2.ukur_panjang_baku_awal(**dict(parameter))
    orang, apa = sumber_p2.NAMA[parameter["nama"]], sumber_p2.BENDA_UKUR[parameter["benda"]]
    a, b = parameter["a"], parameter["b"]
    tanya = f"Berapa cm panjang {apa} itu?"
    _sama_persis(soal.teks, f"{orang} mengukur {apa} dengan penggaris. Ujung kiri {apa} tepat di angka {a}, "
                            f"dan ujung kanannya tepat di angka {b}. {tanya}")
    return (f"{orang} mengukur {apa} dengan penggaris seperti pada gambar.\n{tanya}",
            _adegan({"adegan": "penggaris", "awal": a, "akhir": b}))


def proyeksi_pita(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"potongan"}, TEMPLATE_PITA)
    soal = sumber_p2.pecahan_bagian_sama(**dict(parameter))
    potongan = list(parameter["potongan"])
    warna = sumber_p2.WARNA_PITA[:len(potongan)]
    tanya = "Berapa pita yang dipotong menjadi dua bagian sama besar, sehingga setiap potongnya 1/2 pita?"
    baris = " ".join(sumber_p2._kalimat_potong(w, p) for w, p in zip(warna, potongan))
    _sama_persis(soal.teks, f"Ada {len(potongan)} pita. {baris} {tanya}")
    data = {"adegan": "pita_potong",
            "pita": [{"warna": w, "potong": sumber_p2._ukuran(p)} for w, p in zip(warna, potongan)]}
    return (f"Ada {len(potongan)} pita yang dipotong seperti pada gambar. Angka pada tiap potongan adalah "
            f"panjangnya dalam cm.\n{tanya}", _adegan(data))


def proyeksi_susun(parameter: Mapping[str, Any]) -> Tuple[str, DescriptorVisual]:
    _periksa_field(parameter, {"susunan", "n"}, TEMPLATE_SUSUN)
    if len(SUSUNAN_GAMBAR) != len(sumber_p2.SUSUNAN_BANGUN):
        raise ValueError("daftar susunan bangun sumber berubah; gambar perlu disesuaikan")
    soal = sumber_p2.bangun_gabung_awal(**dict(parameter))
    besar, kecil, k, cara = sumber_p2.SUSUNAN_BANGUN[parameter["susunan"]]
    tanya = f"Berapa {kecil} yang dibutuhkan untuk menyusun {parameter['n']} {besar}?"
    _sama_persis(soal.teks, f"Satu {besar} bisa disusun dari {k} {kecil}: {cara}. {tanya}")
    return (f"Satu {besar} bisa disusun dari beberapa {kecil} seperti pada gambar.\n{tanya}",
            _adegan({"adegan": "susun_bangun", "susunan": SUSUNAN_GAMBAR[parameter["susunan"]]}))


PROYEKTOR = {
    TEMPLATE_SELISIH_GAMBAR: proyeksi_selisih_gambar,
    TEMPLATE_TURUS_BACA: proyeksi_turus_baca,
    TEMPLATE_TERBANYAK: proyeksi_terbanyak,
    TEMPLATE_SELISIH_TABEL: _proyeksi_tabel_p2(TEMPLATE_SELISIH_TABEL),
    TEMPLATE_DUA_LANGKAH: _proyeksi_tabel_p2(TEMPLATE_DUA_LANGKAH),
    TEMPLATE_BANDING: proyeksi_banding,
    TEMPLATE_POSISI: proyeksi_posisi,
    TEMPLATE_POLA_BANGUN: proyeksi_pola_bangun,
    TEMPLATE_POLA_POSISI: proyeksi_pola_posisi,
    TEMPLATE_PENGGARIS: proyeksi_penggaris,
    TEMPLATE_PITA: proyeksi_pita,
    TEMPLATE_SUSUN: proyeksi_susun,
}

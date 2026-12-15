"""Variasi kalimat dan nama untuk soal baru (opt-in lewat OSN_BANK_KALIMAT).

Dipanggil dari cek_sesi_blueprint.buat_sesi (cek kemampuan 20 soal) sebelum butir
disimpan; question_views dan berkas kontrak pemulihan lain tidak disentuh. Hanya teks yang berubah: parameter, kunci, malrule, pembahasan,
tanda tangan dan fingerprint tetap. Snapshot lama tidak dirender ulang. Palang
angka: himpunan angka teks hasil harus sama dengan teks asal, bila tidak teks
asal yang dipakai. Isi ditinjau Pemilik per versi; lihat docs/story-frames.md.
"""
from __future__ import annotations

import hashlib
import json
import re
from types import MappingProxyType
from typing import Optional

import story_frames

VERSI = "variasi-2026-12-v1"
_PENGALI_KONTEKS = 97
_PENGALI_NAMA = 9973
_LANGKAH_NAMA = 7

NAMA_ANAK = (
    "Rina", "Bayu", "Lala", "Doni", "Mira", "Fajar", "Wulan", "Gilang", "Dinda", "Raka",
    "Sari", "Bimo", "Nisa", "Arif", "Tika", "Dimas", "Rafi", "Nadia", "Sinta", "Budi",
    "Dita", "Eko", "Tono", "Ayu", "Beni", "Citra", "Putri", "Agus", "Yuni", "Rudi",
    "Maya", "Hadi", "Lina", "Joko", "Dewi", "Sekar", "Rizki", "Nanda", "Yoga", "Salsa",
)
NAMA_IBU = ("Rina", "Sari", "Wati", "Dewi", "Yuni", "Lina", "Maya", "Ani", "Tuti", "Ratna", "Indah", "Nur")
NAMA_BAPAK = ("Dedi", "Agus", "Hadi", "Joko", "Iwan", "Rudi", "Anton", "Budi", "Tono", "Hasan", "Yusuf", "Eko")
NAMA_ASAL = (
    "Rina", "Bayu", "Lala", "Doni", "Mira", "Fajar", "Wulan", "Gilang", "Dinda", "Raka",
    "Sari", "Bimo", "Nisa", "Arif", "Tika", "Dimas", "Rafi", "Nadia", "Sinta", "Budi",
    "Dita", "Eko", "Tono", "Dedi",
)

# Template -> level yang boleh diganti namanya. Setiap entri sudah diuji: nama tidak
# muncul di kunci, pembahasan, maupun malrule (tes lintas varian praktik dan blueprint).
NAMA_BOLEH = MappingProxyType({
    "urut_kejadian_waktu_awal": ("P1",),
    "cerita_tambah_kurang_awal": ("P1",),
    "tambah_kurang_20": ("P1",),
    "kenali_bangun_awal": ("P1", "P2"),
    "turus_gambar_awal": ("P2",),
    "pecahan_dari_kumpulan_awal": ("P2",),
    "ukur_panjang_baku_awal": ("P2",),
    "pecahan_cerita_sisa_awal": ("P2",),
    "lama_jam_penuh_awal": ("P2",),
    "baca_jam_awal": ("P2",),
    "tambah_kurang_100": ("P2",),
    "pecahan_bagian_dasar": ("P3", "P4"),
    "pecahan_jumlah_cerita": ("P3", "P4", "P5", "P6"),
    "lama_kegiatan_cerita": ("P3",),
    "hitung_dua_langkah_cerita": ("P3", "P4", "P5", "P6"),
    "pecahan_dari_jumlah_cerita": ("P4", "P5", "P6"),
    "rata_rata_nilai_hilang": ("P4",),
})

KONTEKS_KALI = (
    ("kotak pensil", "kotak", "pensil"), ("dus buku", "dus", "buku"),
    ("kantong kelereng", "kantong", "kelereng"), ("keranjang jeruk", "keranjang", "jeruk"),
    ("toples permen", "toples", "permen"), ("bungkus stiker", "bungkus", "stiker"),
    ("kotak kancing", "kotak", "kancing"), ("kantong manik-manik", "kantong", "manik-manik"),
)
ISI_BAGI = ("pensil", "buku", "kelereng", "jeruk", "permen", "stiker", "kancing", "manik-manik")
APA_SISI = (
    "bingkai foto", "papan nama", "kartu ucapan", "taplak meja kecil",
    "sampul buku", "amplop", "lukisan kecil", "papan tulis kecil",
)
APA_LUAS = ("kebun", "lapangan", "kolam ikan", "halaman sekolah", "taman", "sawah", "lahan parkir", "aula")

PERKALIAN_CERITA = (
    "Ada {b} {frasa}. Setiap {wadah} berisi {a} {isi}. Berapa jumlah semua {isi}?",
    "Di gudang ada {b} {frasa}. Tiap {wadah} berisi {a} {isi}. Berapa banyak {isi} seluruhnya?",
    "Setiap {wadah} berisi {a} {isi}. Jika ada {b} {wadah}, berapa banyak {isi} semuanya?",
    "Di toko ada {b} {frasa}. Masing-masing {wadah} berisi {a} {isi}. Berapa {isi} di toko itu seluruhnya?",
)
PEMBAGIAN_BAGI_RATA = (
    "{terbagi} {isi} dibagikan sama rata ke {pembagi} anak. Berapa {isi} yang diterima setiap anak?",
    "Ada {terbagi} {isi} yang akan dibagi sama banyak untuk {pembagi} anak. Berapa {isi} bagian tiap anak?",
    "Sebanyak {terbagi} {isi} dimasukkan ke {pembagi} kantong sama banyak. Berapa {isi} di setiap kantong?",
    "Sebanyak {terbagi} {isi} dibagi sama rata untuk {pembagi} kelompok. Berapa {isi} yang diterima setiap kelompok?",
)
HITUNG_TAMBAH_KURANG = (
    "{subjek} {a} {benda}, lalu {kerja} lagi {b} {benda}. Sebanyak {c} {benda} {aksi}. Berapa {benda} yang tersisa?",
    "{subjek} {a} {benda}. Setelah itu {kerja} lagi {b} {benda}. Lalu {c} {benda} {aksi}. Berapa {benda} yang masih ada?",
)
HITUNG_KALI = (
    "{subjek} {a} {wadah_penuh}, tiap {wadah} berisi {b} {benda}. Sebanyak {c} {benda} {aksi}. Berapa {benda} yang tersisa?",
    "{subjek} {a} {wadah_penuh}. Setiap {wadah} berisi {b} {benda}. Lalu {c} {benda} {aksi}. Berapa {benda} yang masih ada?",
    "Tiap {wadah} berisi {b} {benda}. {subjek} {a} {wadah_penuh}, kemudian {c} {benda} {aksi}. Berapa sisa {benda} sekarang?",
)
RATA_GABUNGAN = (
    "Kelompok A: {n1} anak dengan rata-rata {x1}. Kelompok B: {n2} anak dengan rata-rata {x2}. Berapa rata-rata gabungan keduanya?",
    "Regu A beranggota {n1} anak dengan rata-rata nilai {x1}. Regu B beranggota {n2} anak dengan rata-rata nilai {x2}. Berapa rata-rata nilai gabungan kedua regu?",
    "Rata-rata nilai {n1} anak di kelompok A adalah {x1}, sedangkan rata-rata nilai {n2} anak di kelompok B adalah {x2}. Jika kedua kelompok digabung, berapa rata-ratanya?",
    "Tim A terdiri atas {n1} anak dan rata-rata nilainya {x1}. Tim B terdiri atas {n2} anak dan rata-rata nilainya {x2}. Berapa rata-rata nilai semua anak itu?",
)
KELILING_SISI = (
    "Keliling sebuah {apa} berbentuk persegi panjang adalah {K} cm. Panjangnya {p} cm. Berapa cm lebarnya?",
    "Sebuah {apa} berbentuk persegi panjang. Kelilingnya {K} cm dan panjangnya {p} cm. Berapa cm lebar {apa} itu?",
    "Panjang sebuah {apa} berbentuk persegi panjang adalah {p} cm. Jika kelilingnya {K} cm, berapa cm lebarnya?",
)
KELILING_LUAS = (
    "Keliling sebuah {apa} berbentuk persegi panjang adalah {K} m. Panjangnya {p} m. Berapa m² luas {apa} itu?",
    "Sebuah {apa} berbentuk persegi panjang. Kelilingnya {K} m dan panjangnya {p} m. Berapa m² luasnya?",
    "Panjang sebuah {apa} berbentuk persegi panjang adalah {p} m. Jika kelilingnya {K} m, berapa m² luas {apa} itu?",
)
UKUR_CAMPURAN = (
    "Panjang {apa} {warna1} {m} m dan panjang {apa} {warna2} {cm} cm. Berapa cm panjang kedua {apa} itu jika disambung?",
    "{Apa} {warna1} panjangnya {m} m. {Apa} {warna2} panjangnya {cm} cm. Jika keduanya disambung, berapa cm panjangnya?",
    "Sebuah {apa} {warna1} sepanjang {m} m disambung dengan {apa} {warna2} sepanjang {cm} cm. Berapa cm panjang sambungan kedua {apa} itu?",
)
PECAHAN_DARI_JUMLAH = (
    "{nama} punya {n} kelereng. Ia memberikan {f1} dari semua kelerengnya kepada {teman} dan {f2} dari semua kelerengnya kepada adiknya. Berapa kelereng yang masih tersisa?",
    "{nama} mempunyai {n} kelereng. Sebanyak {f1} dari semua kelerengnya diberikan kepada {teman}, lalu {f2} dari semua kelerengnya diberikan kepada adiknya. Berapa kelereng {nama} yang tersisa?",
    "Dari {n} kelereng milik {nama}, {f1} dari semuanya diberikan kepada {teman} dan {f2} dari semuanya diberikan kepada adiknya. Berapa kelereng yang masih tersisa?",
)
PECAHAN_JUMLAH = (
    "{orang} minum {fa} liter {isi} pagi hari dan {fb} liter {isi} sore hari. Berapa liter {isi} yang ia minum seluruhnya?",
    "Pagi hari {orang} minum {fa} liter {isi}. Sore harinya ia minum lagi {fb} liter {isi}. Berapa liter {isi} yang diminum {orang} hari itu?",
    "{orang} minum {isi} dua kali: {fa} liter pada pagi hari dan {fb} liter pada sore hari. Berapa liter {isi} yang ia minum seluruhnya?",
)
RATA_HILANG = (
    "Rata-rata {m} nilai ulangan {nama} adalah {rata}. Nilai yang sudah diketahui: {daftar}. Berapa nilai ulangan yang terakhir?",
    "Nilai ulangan {nama} yang sudah diketahui: {daftar}. Rata-rata dari {m} nilai ulangannya adalah {rata}. Berapa nilai ulangan yang belum diketahui?",
    "{nama} mengikuti {m} kali ulangan dengan rata-rata nilai {rata}. Nilai yang sudah diketahui: {daftar}. Berapa nilai ulangan yang satu lagi?",
)
LAMA_KEGIATAN = (
    "{orang} mulai {apa} pukul {mulai} dan selesai pukul {selesai}. Berapa menit lamanya {orang} {apa}?",
    "{orang} {apa} dari pukul {mulai} sampai pukul {selesai}. Berapa menit lamanya {orang} {apa}?",
    "Pukul {mulai} {orang} mulai {apa}, lalu selesai pukul {selesai}. Berapa menit lama kegiatan itu?",
)


def _per_level(template_id, levels, varian, pola):
    return {(template_id, lv, varian): pola for lv in levels}


# Kunci (template, level, varian). Varian "" = template tanpa varian. Pola pertama
# adalah kalimat asal (hasil None bila terpilih dan nama tidak diganti), kecuali
# perkalian_dasar: pola pertamanya memperbaiki kata "wadah" di kalimat asal.
RANGKA = MappingProxyType({
    **_per_level("perkalian_dasar", ("P3", "P4"), "cerita", PERKALIAN_CERITA),
    **_per_level("pembagian_dasar", ("P3", "P4"), "bagi_rata", PEMBAGIAN_BAGI_RATA),
    **_per_level("hitung_dua_langkah_cerita", ("P3",), "tambah_kurang", HITUNG_TAMBAH_KURANG),
    **_per_level("hitung_dua_langkah_cerita", ("P4", "P5", "P6"), "kali", HITUNG_KALI),
    **_per_level("rata_rata_gabungan", ("P5", "P6"), "", RATA_GABUNGAN),
    **_per_level("keliling_sisi_hilang", ("P3",), "", KELILING_SISI),
    **_per_level("keliling_luas_persegi_panjang_cerita", ("P4",), "", KELILING_LUAS),
    **_per_level("ukur_campuran_cerita", ("P3",), "", UKUR_CAMPURAN),
    **_per_level("pecahan_dari_jumlah_cerita", ("P4", "P5", "P6"), "", PECAHAN_DARI_JUMLAH),
    **_per_level("pecahan_jumlah_cerita", ("P3", "P4", "P5", "P6"), "", PECAHAN_JUMLAH),
    **_per_level("rata_rata_nilai_hilang", ("P4",), "", RATA_HILANG),
    **_per_level("lama_kegiatan_cerita", ("P3",), "", LAMA_KEGIATAN),
})

POLA_NAMA = re.compile(r"\b(?:(Bu|Pak) )?(" + "|".join(NAMA_ASAL) + r")\b")
POLA_ANGKA = re.compile(r"\d+")
_NAMA_LAIN = tuple(dict.fromkeys(n for n in NAMA_ANAK + NAMA_IBU + NAMA_BAPAK if n not in NAMA_ASAL))


def _pilih(pilihan, h):
    return pilihan[(h // _PENGALI_KONTEKS) % len(pilihan)]


def _kom_perkalian(p, h):
    frasa, wadah, isi = _pilih(KONTEKS_KALI, h)
    return {"a": p["a"], "b": p["b"], "frasa": frasa, "wadah": wadah, "isi": isi}


def _kom_pembagian(p, h):
    return {"terbagi": p["hasil"] * p["pembagi"], "pembagi": p["pembagi"], "isi": _pilih(ISI_BAGI, h)}


def _kom_hitung(p, h):
    from topic_cek_blueprint import _CERITA_DUA_LANGKAH
    subjek, wadah_penuh, benda, wadah, aksi = _CERITA_DUA_LANGKAH[p["cerita"]]
    return {"a": p["a"], "b": p["b"], "c": p["c"], "subjek": subjek, "kerja": subjek.split()[-1],
            "wadah_penuh": wadah_penuh, "benda": benda, "wadah": wadah, "aksi": aksi}


def _kom_rata_gabungan(p, h):
    return {"n1": p["n1"], "n2": p["n2"], "x1": p["x1"], "x2": p["x2"]}


def _kom_keliling(p, h, kumpulan):
    return {"apa": _pilih(kumpulan, h), "p": p["p"], "K": 2 * (p["p"] + p["l"])}


def _kom_keliling_sisi(p, h):
    return _kom_keliling(p, h, APA_SISI)


def _kom_keliling_luas(p, h):
    return _kom_keliling(p, h, APA_LUAS)


def _kom_campuran(p, h):
    from cek_blueprint_p3 import BENDA_PANJANG
    apa, warna1, warna2 = BENDA_PANJANG[p["benda"]]
    return {"apa": apa, "Apa": apa.capitalize(), "warna1": warna1, "warna2": warna2, "m": p["m"], "cm": p["cm"]}


def _kom_dari_jumlah(p, h):
    from topic_cek_blueprint import _NAMA, _PASANGAN_PECAHAN
    (p1, q1), (p2, q2) = _PASANGAN_PECAHAN[p["pasangan"]]
    nama = p["nama"]
    return {"nama": _NAMA[nama], "teman": _NAMA[(nama + 1) % len(_NAMA)], "n": p["n"],
            "f1": f"{p1}/{q1}", "f2": f"{p2}/{q2}"}


def _kom_pecahan_jumlah(p, h):
    from topic_cek_blueprint import _MINUMAN, _NAMA
    penyebut_b = p.get("d2") or p["d"]
    return {"orang": _NAMA[p["nama"]], "isi": _MINUMAN[p["minuman"]],
            "fa": f"{p['a']}/{p['d']}", "fb": f"{p['b']}/{penyebut_b}"}


def _kom_rata_hilang(p, h):
    from topic_cek_blueprint import _NAMA, _NAMA_RATA_BAWAAN, _jawaban_rata_hilang
    nilai = tuple(p["nilai"])
    return {"m": len(nilai) + 1, "rata": _jawaban_rata_hilang(nilai, p["hilang"])["rata"],
            "daftar": ", ".join(str(x) for x in nilai), "nama": _NAMA[p.get("nama", _NAMA_RATA_BAWAAN)]}


def _kom_lama(p, h):
    from cek_blueprint_p3 import KEGIATAN, NAMA, _jam
    return {"orang": NAMA[p["nama"]], "apa": KEGIATAN[p["kegiatan"]],
            "mulai": _jam(p["mulai"]), "selesai": _jam(p["selesai"])}


_KOMPONEN = {
    "perkalian_dasar": _kom_perkalian,
    "pembagian_dasar": _kom_pembagian,
    "hitung_dua_langkah_cerita": _kom_hitung,
    "rata_rata_gabungan": _kom_rata_gabungan,
    "keliling_sisi_hilang": _kom_keliling_sisi,
    "keliling_luas_persegi_panjang_cerita": _kom_keliling_luas,
    "ukur_campuran_cerita": _kom_campuran,
    "pecahan_dari_jumlah_cerita": _kom_dari_jumlah,
    "pecahan_jumlah_cerita": _kom_pecahan_jumlah,
    "rata_rata_nilai_hilang": _kom_rata_hilang,
    "lama_kegiatan_cerita": _kom_lama,
}


def _varian(template_id, parameter):
    if template_id == "hitung_dua_langkah_cerita":
        return "tambah_kurang" if parameter.get("varian") == "tambah_kurang" else "kali"
    return str(parameter.get("varian", ""))


def _indeks_hash(soal) -> int:
    data = json.dumps([VERSI, soal.template_id, soal.level, soal.parameter],
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return int(hashlib.sha256(data.encode("utf-8")).hexdigest(), 16)


def _teks_bawaan(soal) -> bool:
    from templates import REGISTRI
    try:
        asli = REGISTRI[soal.template_id](**soal.parameter)
    except (KeyError, TypeError):
        return False
    return asli.teks == soal.teks


def _rakit(kunci, pola, parameter, h) -> Optional[str]:
    komponen = _KOMPONEN[kunci[0]](parameter, h)
    try:
        return pola[h % len(pola)].format(**komponen)
    except KeyError:
        # Pola rusak: pakai teks asal (dijaga tes), bukan error saat render.
        return None


def _kunci_nama(m):
    return (m.group(1) or "", m.group(2))


def _pilih_pengganti(gelar, i, h, dipakai) -> Optional[str]:
    kumpulan = NAMA_IBU if gelar == "Bu" else NAMA_BAPAK if gelar == "Pak" else NAMA_ANAK
    mulai = (h // _PENGALI_NAMA + _LANGKAH_NAMA * i) % len(kumpulan)
    for langkah in range(len(kumpulan)):
        calon = kumpulan[(mulai + langkah) % len(kumpulan)]
        if calon not in dipakai:
            return calon
    return None


def _peta_nama(kunci_unik, h, tetap) -> Optional[dict]:
    peta = {}
    for i, kunci in enumerate(kunci_unik):
        calon = _pilih_pengganti(kunci[0], i, h, tetap | set(peta.values()))
        if calon is None:
            return None
        peta = {**peta, kunci: calon}
    return peta


def _ganti_nama(teks, h) -> Optional[str]:
    """Ganti setiap pasangan (gelar, nama) berbeda; gelar Bu/Pak tetap dipertahankan."""
    kunci_unik = tuple(dict.fromkeys(_kunci_nama(m) for m in POLA_NAMA.finditer(teks)))
    tetap = {n for n in _NAMA_LAIN if re.search(r"\b" + n + r"\b", teks)}
    peta = _peta_nama(kunci_unik, h, tetap)
    if peta is None:
        return None
    return POLA_NAMA.sub(lambda m: (m.group(1) + " " if m.group(1) else "") + peta[_kunci_nama(m)], teks)


def _angka_sama(asal: str, hasil: str) -> bool:
    return sorted(POLA_ANGKA.findall(asal)) == sorted(POLA_ANGKA.findall(hasil))


def untuk_snapshot_baru(soal) -> Optional[str]:
    """Teks pengganti untuk snapshot baru, atau None bila teks asal yang dipakai."""
    if not story_frames.aktif() or soal.penyajian is not None:
        return None
    kunci = (soal.template_id, soal.level, _varian(soal.template_id, soal.parameter))
    pola = RANGKA.get(kunci, ())
    boleh_nama = soal.level in NAMA_BOLEH.get(soal.template_id, ())
    if not (pola or boleh_nama) or not _teks_bawaan(soal):
        return None
    h = _indeks_hash(soal)
    teks = _rakit(kunci, pola, soal.parameter, h) if pola else soal.teks
    if teks is not None and boleh_nama:
        teks = _ganti_nama(teks, h)
    if teks is None or teks == soal.teks or not _angka_sama(soal.teks, teks):
        return None
    return teks

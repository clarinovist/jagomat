"""Fase 0 Task 0.2: guard variasi parameter lintas paket.

Mencegah kambuhnya pola "parameter hardcoded sedikit" (contoh nyata yang
ditemukan saat diskusi seed: pecahan_operasi_campuran memilih dari 2
kombinasi per level — dua anak beda seed bisa dapat soal pecahan
identik). Paket baru WAJIB rentang parameter lebar.

Pengecualian sempit: keputusan pengguna 30 Okt 2026 untuk bilangan-dasar
P1/P2 membatasi hasil sampai 20. Domain sah memang kecil (45/145 pasangan),
bukan sampler hardcoded; jangan memperlebar angka atau variasi nama/benda.
Tiap (template, level) wajib >=ceil(90% domain enumerator) dalam 500 seed,
dan seluruh sampel wajib anggota domain. Pengecualian kedua: fakta kali/bagi P3
bilangan-sekolah (domain sah 161). Pengecualian ketiga (21 Nov 2026): topik
matematika-awal (kenali_bentuk P1=19/P2=26 parameter sah) wajib >=90% domain
enumerator dan semua sampel di domain; domain tidak diperlebar demi hitungan.
Sepuluh jenis sejak 21 Nov 2026 memakai aturan yang sama (domain terbesar dibatasi 200 unik).
Satu pengecualian lebih sempit: ukur_konversi_awal P3 (domain 198, enam varian berukuran
9/9/9/9/27/135) cukup >=50% domain, karena sampler memilih varian SERAGAM supaya satu lembar
memuat semua varian; 500 seed menutup 107 dari 198 kombinasi (seluruh varian kecil, sebagian
jumlah_campur). Sampler diganti proporsional ukuran domain justru membuat lembar didominasi
satu varian, jadi batas tes yang disesuaikan, bukan sampler. Semua sampel tetap di domain.
Dua pengecualian sempit lagi (21 Nov 2026, gelombang 1), sebab yang sama: sampler memilih varian
SERAGAM, sedangkan domainnya condong ke satu-dua varian besar, jadi 500 seed (seed 1..500) tak menutup
90%. bilang_benda_awal P1 (domain 166; varian hitung 40 dan sama_banyak 80, lima varian lain 8..10):
terukur 127 unik (76%), cukup >=70% (117). Perkiraan analitis 500/7 undian per varian menutup sekitar
126, cocok dengan ukuran. ciri_komposisi_bangun P4 (domain 234; susun_gabung 144 dari enam varian,
sisanya 8..26): terukur 150 unik (64%), cukup >=60% (141); perkiraan analitis sekitar 153, cocok.
Sampler proporsional ukuran domain ditolak karena lembar didominasi satu varian (alasan yang sama
dengan ukur_konversi_awal). Semua sampel tetap di domain; angka tidak dilebarkan demi hitungan.
Topik lain tetap >=200.

Kontrak yang diuji:
  - tiap (template, level) di paket BARU (di luar 19 template asli)
    punya >= 200 kombinasi parameter unik dari 500 seed;
  - paket LAMA diverifikasi tidak kambuh ke pola 2-combo (>= 3 kombinasi);
  - lembar dari seed berbeda mayoritas berbeda tanda tangan (>= 90%).
"""

from __future__ import annotations

import sys
from math import ceil
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import topics  # noqa: E402
from generator import buat_lembar, buat_soal  # noqa: E402

JUMLAH_SEED = 500
FAKTA_P3 = ("bilangan-sekolah", "kali_bagi_sekolah", "P3")
# Pengecualian sempit keempat: satuan baku cek kelas 4 dibatasi kunci dan pengecoh <= 10.000
# (revisi isi Pemilik 29 Nov 2026): domain eksplisit 125; pasangan satuan diundi seragam lebih dulu,
# jadi pasangan bernilai n banyak tercakup lebih jarang. Jangan melebarkan angka demi hitungan.
SATUAN_BAKU_P4 = ("cek-blueprint", "satuan_baku_ingat", "P4")
# Kelas 5 (29 Nov 2026): batas 100.000, domain eksplisit 230, aturan fraksi yang sama.
SATUAN_BAKU_P5 = ("cek-blueprint", "satuan_baku_ingat", "P5")
# Kelas 6 memakai sampler kelas 5 apa adanya (keputusan Pemilik 29 Nov 2026), domain sama.
SATUAN_BAKU_P6 = ("cek-blueprint", "satuan_baku_ingat", "P6")
# Fakta baku pecahan/desimal/persen kelas 5: domain eksplisit 16, wajib tercakup penuh.
DESIMAL_PERSEN_P5 = ("cek-blueprint", "desimal_persen_ingat", "P5")
DESIMAL_PERSEN_P6 = ("cek-blueprint", "desimal_persen_ingat", "P6")
# Kelas 3 (Fase D, disetujui Pemilik 30 Nov 2026): penyebut sampai 12 (domain eksplisit 120) dan satuan baku
# hanya pasangan yang sah di batas 1.000 dengan pengecoh "faktor saja" (revisi Pemilik 30 Nov 2026, domain eksplisit 103).
# Jangan melebarkan angka demi hitungan.
BACA_PENYEBUT_P3 = ("cek-blueprint", "pecahan_baca_penyebut", "P3")
SATUAN_BAKU_P3 = ("cek-blueprint", "satuan_baku_ingat", "P3")
# Kelas 2 (Fase D, jenis disetujui Pemilik 30 Nov 2026): menyusun bangun, domain eksplisit 12 (angka kecil fase A,
# penjumlahan berulang); wajib tercakup penuh. Jangan melebarkan angka demi hitungan.
BANGUN_GABUNG_P2 = ("cek-blueprint", "bangun_gabung_awal", "P2")
# Kelas 1: pola empat bangun fase A, domain eksplisit 168 (24 urutan x panjang 5..11), wajib >= 90%.
POLA_BANGUN_P1 = ("cek-blueprint", "pola_bangun_awal", "P1")
FRAKSI_SATUAN_BAKU = 0.8
# Pengecualian awal tersempit: pecahan domain yang wajib tercakup, menggantikan 90% (lihat docstring).
FRAKSI_AWAL_KHUSUS = {
    ("matematika-awal", "ukur_konversi_awal", "P3"): 0.5,
    ("matematika-awal", "bilang_benda_awal", "P1"): 0.7,
    ("matematika-awal", "ciri_komposisi_bangun", "P4"): 0.6,
    # baca_jam_awal: domain 244 anggota; sampler seragam atas varian dulu, jadi dua varian kecil (12 anggota)
    # jenuh lebih cepat (153 kombinasi unik pada 500 seed).
    ("matematika-awal", "baca_jam_awal", "P2"): 0.6,
}


@pytest.fixture(autouse=True)
def _sakelar_bilangan_sekolah_hidup(monkeypatch):
    """Kontrak variasi menyapu semua topik terdaftar, termasuk yang pembuatannya di balik sakelar."""
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "1")
    monkeypatch.setenv("OSN_CEK_BLUEPRINT", "1")


BATAS_UNIK_BARU = 200
BATAS_UNIK_LAMA = 3  # paket lama cukup tidak kambuh ke 2-combo
MIN_LEMBAR_BEDA = 0.9

# 19 template asli dari 2 paket pertama (pola-bilangan + aritmetika-dasar).
# Paket baru tidak boleh mengubah daftar ini — mereka diuji dengan
# BATAS_UNIK_BARU yang lebih ketat.
_TEMPLATE_BAWAAN: frozenset[str] = frozenset(
    {
        # pola-bilangan (16 template)
        "deret_aritmetika",
        "deret_aritmetika_turun",
        "deret_geometri",
        "deret_bertingkat",
        "siklus_huruf",
        "siklus_warna",
        "korek_api",
        "titik_segitiga",
        "deret_terbalik_aritmetika",
        "deret_terbalik_geometri",
        "siklus_hari",
        "jumlah_siklus",
        "suku_ke_n",
        "sisa_bagi_siklus",
        "pola_pecahan",
        "jumlah_deret",
        # aritmetika-dasar (3 template)
        "urutan_operasi_1",
        "fpb_dua_bilangan",
        "pecahan_operasi_campuran",
    }
)


def _canonical(p: dict) -> tuple:
    """Serialize parameter to hashable tuple (list -> tuple)."""
    items = []
    for k in sorted(p):
        v = p[k]
        if isinstance(v, list):
            v = tuple(v)
        items.append((k, v))
    return tuple(items)


def _pasangan_pakai() -> list[tuple[str, str, str]]:
    """(topik_id, level, template_id) untuk tiap template yang dipakai.

    Hanya template yang sudah terimplementasi di `paket.templates` yang
    diuji — komposisi boleh mendaftarkan id yang belum ada saat paket
    masih dibangun bertahap (Task 1.1 mulai dari #1 #2). Begitu semua
    template masuk, seluruh (template, level) kena uji.
    """
    hasil: list[tuple[str, str, str]] = []
    for topik_id in topics.daftar_topik():
        paket = topics.ambil(topik_id)
        for level in paket.komposisi:
            for template_id in set(paket.komposisi[level]):
                if template_id in paket.templates:
                    hasil.append((topik_id, level, template_id))
    return hasil


def _kombinasi_unik(topik_id: str, level: str, template_id: str) -> set[tuple]:
    unik: set[tuple] = set()
    for seed in range(1, JUMLAH_SEED + 1):
        s = buat_soal(template_id, seed, level=level, topik=topik_id)
        unik.add(_canonical(s.parameter))
    return unik


def test_template_baru_punya_cukup_kombinasi():
    """Paket baru (di luar 19 template asli) harus >= 200 kombinasi.

    Template lama sengaja tidak diwajibkan 200 (rentang eksponensial
    dibatasi, P3 dibatasi desain). Tapi harus >= 3 = tidak kambuh ke
    pola hardcoded 2-combo (pecahan sudah diperbaiki).
    """
    for topik_id, level, template_id in _pasangan_pakai():
        unik = _kombinasi_unik(topik_id, level, template_id)
        if topik_id == "bilangan-dasar":
            from topic_basic_numbers import domain_parameter
            domain = {_canonical(p) for p in domain_parameter(template_id, level)}
            assert domain, (topik_id, template_id, level)
            assert unik <= domain, ("sampler keluar domain", topik_id, level, unik - domain)
            # Domain kecil: cakupan >=90% (keputusan 30 Okt 2026). Domain
            # besar (bilangan_hilang P2 580): 500 seed tak mungkin menutup 90%,
            # jadi batasnya dipangkas ke 200 unik, selaras guard lama >=200
            # kombinasi untuk template baru. Hanya bilangan-dasar yang longgar.
            batas = min(ceil(0.9 * len(domain)), BATAS_UNIK_BARU)
        elif topik_id == "matematika-awal":
            # Pengecualian sempit ketiga: domain kecil dan eksplisit (ciri, benda, banyak sisi);
            # jangan memperlebar bangun/benda demi hitungan.
            domain = {_canonical(p) for p in topics.ambil(topik_id).domain_parameter(template_id, level)}
            assert domain, (topik_id, template_id, level)
            assert unik <= domain, ("sampler keluar domain", topik_id, level, unik - domain)
            fraksi = FRAKSI_AWAL_KHUSUS.get((topik_id, template_id, level), 0.9)
            batas = min(ceil(fraksi * len(domain)), BATAS_UNIK_BARU)
        elif (topik_id, template_id, level) == FAKTA_P3:
            # Pengecualian sempit kedua: fakta kali/bagi P3 dibatasi 2..10 x 2..10
            # (keputusan koordinator, Tahap B bilangan-sekolah); domain sah hanya 161.
            domain = {_canonical(p) for p in topics.ambil(topik_id).domain_parameter(template_id, level)}
            assert len(domain) == 161 and unik <= domain, (
                "sampler keluar domain", unik - domain)
            batas = min(ceil(0.9 * len(domain)), BATAS_UNIK_BARU)
        elif (topik_id, template_id, level) == SATUAN_BAKU_P4:
            from topic_cek_blueprint import n_satuan_sah, _SATUAN
            domain = {_canonical({"pasangan": i, "n": n}) for i in range(len(_SATUAN)) for n in n_satuan_sah(i)}
            assert len(domain) == 125 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = ceil(FRAKSI_SATUAN_BAKU * len(domain))
        elif (topik_id, template_id, level) in (SATUAN_BAKU_P5, SATUAN_BAKU_P6):
            from topic_cek_blueprint import BATAS_BILANGAN_P5, n_satuan_sah, _SATUAN
            domain = {_canonical({"pasangan": i, "n": n}) for i in range(len(_SATUAN))
                      for n in n_satuan_sah(i, BATAS_BILANGAN_P5)}
            assert len(domain) == 230 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = ceil(FRAKSI_SATUAN_BAKU * len(domain))
        elif (topik_id, template_id, level) == BACA_PENYEBUT_P3:
            domain = {_canonical({"varian": v, "p": p, "q": q}) for v in ("penyebut", "pembilang")
                      for q in range(3, 13) for p in range(1, q) if q != 2 * p}
            assert len(domain) == 120 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = ceil(0.9 * len(domain))
        elif (topik_id, template_id, level) == POLA_BANGUN_P1:
            from itertools import permutations
            domain = {_canonical({"urutan": list(u), "panjang": n}) for u in permutations(range(4)) for n in range(5, 12)}
            assert len(domain) == 168 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = ceil(0.9 * len(domain))
        elif (topik_id, template_id, level) == BANGUN_GABUNG_P2:
            from cek_blueprint_p2 import SUSUNAN_BANGUN, _beda_positif, _jawaban_gabung
            domain = {_canonical({"susunan": i, "n": n}) for i, s in enumerate(SUSUNAN_BANGUN) for n in range(2, 6)
                      if _beda_positif(_jawaban_gabung(s[2], n).values())}
            assert len(domain) == 12 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = len(domain)
        elif (topik_id, template_id, level) == SATUAN_BAKU_P3:
            from topic_cek_blueprint import PASANGAN_P3, PENGECOH_P3, n_satuan_sah_p3
            domain = {_canonical({"pasangan": i, "n": n, "pengecoh": PENGECOH_P3}) for i in PASANGAN_P3
                      for n in n_satuan_sah_p3(i)}
            assert len(domain) == 103 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = ceil(FRAKSI_SATUAN_BAKU * len(domain))
        elif (topik_id, template_id, level) in (DESIMAL_PERSEN_P5, DESIMAL_PERSEN_P6):
            from topic_cek_blueprint import _INDEKS_BAKU
            domain = {_canonical({"varian": v, "indeks": i}) for v, daftar in _INDEKS_BAKU.items() for i in daftar}
            assert len(domain) == 16 and unik <= domain, ("sampler keluar domain", unik - domain)
            batas = len(domain)
        else:
            batas = BATAS_UNIK_BARU if template_id not in _TEMPLATE_BAWAAN else BATAS_UNIK_LAMA
        assert len(unik) >= batas, (
            f"{topik_id}/{template_id}@{level}: "
            f"cuma {len(unik)} kombinasi unik (batas {batas})"
        )


def _paket_lengkap(topik_id: str) -> bool:
    """True jika semua template di komposisi sudah terimplementasi.

    Paket yang masih dibangun bertahap (Task 1.1 mulai #1 #2) tidak
    bisa membangun lembar penuh — skip dari test lembar signature.
    """
    paket = topics.ambil(topik_id)
    for level in paket.komposisi:
        for tid in set(paket.komposisi[level]):
            if tid not in paket.templates:
                return False
    return True


def test_lembar_seed_beda_mayoritas_berbeda():
    """Lembar dari seed berbeda harus mayoritas menghasilkan lembar beda."""
    for topik_id in topics.daftar_topik():
        if not _paket_lengkap(topik_id):
            continue
        paket = topics.ambil(topik_id)
        for level in paket.komposisi:
            tanda = {
                buat_lembar(seed, level=level, topik=topik_id).tanda_tangan
                for seed in range(1, JUMLAH_SEED + 1)
            }
            assert len(tanda) >= JUMLAH_SEED * MIN_LEMBAR_BEDA, (
                f"{topik_id}@{level}: cuma {len(tanda)}/{JUMLAH_SEED} lembar beda"
            )

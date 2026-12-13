"""Template Pengukuran Lomba Level 2 (pengembangan), bagian waktu dan kalender (id `ukur_l2_`).

Materi sama dengan Level 1 (jam, lama kegiatan, kalender), tetapi naik tingkat: melewati pergantian jam/bulan, kerja
mundur dari jam selesai, hari yang sangat jauh atau lampau, dan membandingkan lama dalam satuan campuran. Bagian uang,
satuan tak baku, timbangan, dan lama belajar dengan istirahat ada di `contest_templates_l2_measurement_b`.
Verifikator menghitung dengan cara kedua (menit demi menit, hari demi hari), bukan rumus `bangun`.
"""
from __future__ import annotations

from typing import Dict, List, Mapping, Sequence

import contest_core as C

TOPIK = "pengukuran"
BANK = C.BANK_LEVEL_2
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = (("Januari", 31), ("Maret", 31), ("April", 30), ("Mei", 31), ("Juni", 30), ("Juli", 31), ("Agustus", 31),
         ("September", 30), ("Oktober", 31), ("November", 30))   # tanpa Februari (kabisat) dan Desember (ganti tahun)
URUTAN_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
                "November", "Desember")
MENIT_SEHARI = 24 * 60


def jam_teks(menit: int) -> str:
    menit %= MENIT_SEHARI
    return f"{menit // 60:02d}.{menit % 60:02d}"


def soal_ukur(template_id: str, jenis: str, tingkat: int, teks: str, kunci: str, pengecoh,
              pembahasan: Sequence[str], p: Mapping, angka: bool = False) -> C.SoalLomba:
    return C.SoalLomba(template_id=template_id, topik=TOPIK, jenis=jenis, tingkat=tingkat, teks=teks, svg="",
                       kunci=kunci, pengecoh=pengecoh, pembahasan=tuple(pembahasan), parameter=C.kanonik(p),
                       nilai=int(kunci) if angka else None)


def _durasi_teks(menit: int) -> str:
    jam, sisa = divmod(menit, 60)
    if not jam:
        return f"{sisa} menit"
    return f"{jam} jam" if not sisa else f"{jam} jam {sisa} menit"


# --- 1. ukur_l2_jam_tambah: jam setelah/sebelum sekian jam menit, melewati pergantian jam -------

def _sampler_jam_tambah(rng) -> Dict:
    return {"mulai": rng.randrange(6 * 60, 20 * 60, 5), "lama": rng.randrange(35, 5 * 60, 5),
            "arah": rng.choice(("setelah", "sebelum"))}


def _bangun_jam_tambah(p: Mapping) -> C.SoalLomba:
    mulai, lama, setelah = p["mulai"], p["lama"], p["arah"] == "setelah"
    if (mulai % 60) + (lama % 60) < 60 and setelah or (mulai % 60) >= (lama % 60) and not setelah:
        raise C.ParameterTidakSah("harus melewati pergantian jam")
    hasil = mulai + lama if setelah else mulai - lama
    kunci = jam_teks(hasil)
    jam_lama, menit_lama = divmod(lama, 60)
    tanpa_simpan = (mulai // 60 + (jam_lama if setelah else -jam_lama)) * 60
    salah_menit = (mulai % 60 + menit_lama) if setelah else (mulai % 60 - menit_lama + 100)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(f"{tanpa_simpan // 60:02d}.{salah_menit % 100:02d}", "menghitung menit seperti bilangan biasa (1 jam dianggap 100 menit)"),
        C.Pengecoh(jam_teks(hasil - 60 if setelah else hasil + 60), "lupa menyimpan/meminjam 1 jam"),
        C.Pengecoh(jam_teks(mulai - lama if setelah else mulai + lama), "salah arah: menambah dan mengurangi tertukar"),
        C.Pengecoh(jam_teks(hasil + 5), "salah hitung 5 menit"),
    ])
    teks = f"Sekarang pukul {jam_teks(mulai)}. Pukul berapa {_durasi_teks(lama)} {p['arah']}nya?"
    if setelah:
        langkah = [f"Tambahkan {jam_lama} jam dulu: {jam_teks(mulai)} + {jam_lama} jam = {jam_teks(mulai + 60 * jam_lama)}.",
                   f"Lalu tambah {menit_lama} menit. Menit lebih dari 60 berarti 1 jam lagi.",
                   f"Jadi pukul {kunci}."]
    else:
        langkah = [f"Kurangi {jam_lama} jam dulu: {jam_teks(mulai)} - {jam_lama} jam = {jam_teks(mulai - 60 * jam_lama)}.",
                   f"Lalu kurangi {menit_lama} menit. Menit tidak cukup, pinjam 1 jam = 60 menit.",
                   f"Jadi pukul {kunci}."]
    return soal_ukur("ukur_l2_jam_tambah", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_jam_tambah(p: Mapping) -> str:
    jam, menit = divmod(p["mulai"], 60)
    for _ in range(p["lama"]):
        menit += 1 if p["arah"] == "setelah" else -1
        if menit == 60:
            jam, menit = jam + 1, 0
        elif menit < 0:
            jam, menit = jam - 1, 59
    return f"{jam % 24:02d}.{menit:02d}"


# --- 2. ukur_l2_mulai_dari: kerja mundur dari jam selesai ---------------------------------------

def _sampler_mulai_dari(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "selesai": rng.randrange(9 * 60, 21 * 60, 5),
            "lama": rng.randrange(65, 200, 5), "kegiatan": rng.choice(("menonton film", "les", "lomba"))}


def _bangun_mulai_dari(p: Mapping) -> C.SoalLomba:
    selesai, lama = p["selesai"], p["lama"]
    if selesai % 60 >= lama % 60:
        raise C.ParameterTidakSah("harus meminjam jam")
    mulai = selesai - lama
    kunci = jam_teks(mulai)
    nama = C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(jam_teks(selesai + lama), "menambah, padahal harus mundur"),
        C.Pengecoh(f"{selesai // 60 - lama // 60:02d}.{(selesai % 60 - lama % 60 + 100) % 100:02d}",
                   "meminjam 100 menit, padahal 1 jam = 60 menit"),
        C.Pengecoh(jam_teks(mulai + 60), "lupa meminjam 1 jam"),
        C.Pengecoh(jam_teks(mulai - 10), "salah hitung 10 menit"),
    ])
    kegiatan = p["kegiatan"]
    awal = kegiatan if kegiatan.startswith("menonton") else f"mengikuti {kegiatan}"
    nama_kegiatan = kegiatan.replace("menonton ", "")
    teks = (f"{nama} {awal} selama {lama} menit dan selesai pukul {jam_teks(selesai)}. "
            f"Pukul berapa {nama_kegiatan} itu dimulai?")
    langkah = [f"{lama} menit = {_durasi_teks(lama)}.",
               f"Mundur dari {jam_teks(selesai)} sejauh {_durasi_teks(lama)}; menit tidak cukup, pinjam 1 jam = 60 menit.",
               f"Jadi dimulai pukul {kunci}."]
    return soal_ukur("ukur_l2_mulai_dari", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_mulai_dari(p: Mapping) -> str:
    return next(jam_teks(m) for m in range(0, MENIT_SEHARI) if m + p["lama"] == p["selesai"])


# --- 3. ukur_l2_kalender_bulan: hari pada tanggal di bulan berikutnya ---------------------------

def _sampler_kalender_bulan(rng) -> Dict:
    return {"bulan": rng.randrange(len(BULAN)), "t1": rng.randint(1, 28), "t2": rng.randint(1, 28),
            "hari": rng.randrange(7)}


def _bangun_kalender_bulan(p: Mapping) -> C.SoalLomba:
    nama_bulan, panjang = BULAN[p["bulan"]]
    berikut = URUTAN_BULAN[URUTAN_BULAN.index(nama_bulan) + 1]
    t1, t2, h = p["t1"], p["t2"], p["hari"]
    jarak = panjang - t1 + t2
    kunci = HARI[(h + jarak) % 7]
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(HARI[(h + (30 if panjang == 31 else 31) - t1 + t2) % 7],
                   f"salah mengingat banyak hari bulan {nama_bulan}"),
        C.Pengecoh(HARI[(h + jarak - 1) % 7], "kurang satu hari"),
        C.Pengecoh(HARI[(h + jarak + 1) % 7], "lebih satu hari"),
        C.Pengecoh(HARI[(h + t2 - t1) % 7], "mengira tanggal sama berarti jaraknya hanya selisih tanggal"),
    ])
    teks = (f"Tanggal {t1} {nama_bulan} jatuh pada hari {HARI[h]}. Hari apakah tanggal {t2} {berikut} "
            f"pada tahun yang sama?")
    langkah = [f"Bulan {nama_bulan} ada {panjang} hari.",
               f"Dari {t1} {nama_bulan} ke {t2} {berikut}: {panjang} - {t1} + {t2} = {jarak} hari.",
               f"{jarak} : 7 = {jarak // 7} minggu sisa {jarak % 7}. Maju {jarak % 7} hari dari {HARI[h]}.",
               f"Jadi hari {kunci}."]
    return soal_ukur("ukur_l2_kalender_bulan", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_kalender_bulan(p: Mapping) -> str:
    nama_bulan, panjang = BULAN[p["bulan"]]
    hari, tanggal, bulan_ke = p["hari"], p["t1"], 0
    while not (bulan_ke == 1 and tanggal == p["t2"]):
        tanggal += 1
        hari = (hari + 1) % 7
        if bulan_ke == 0 and tanggal > panjang:
            bulan_ke, tanggal = 1, 1
    return HARI[hari]


# --- 4. ukur_l2_hari_jauh: sekian hari lagi / yang lalu (besar) ---------------------------------

def _sampler_hari_jauh(rng) -> Dict:
    return {"hari": rng.randrange(7), "n": rng.randint(30, 400), "arah": rng.choice(("lagi", "yang lalu"))}


def _bangun_hari_jauh(p: Mapping) -> C.SoalLomba:
    h, n, maju = p["hari"], p["n"], p["arah"] == "lagi"
    if n % 7 == 0:
        raise C.ParameterTidakSah("sisa nol terlalu mudah")
    geser = n % 7 if maju else -(n % 7)
    kunci = HARI[(h + geser) % 7]
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(HARI[(h - geser) % 7], "salah arah: maju dan mundur tertukar"),
        C.Pengecoh(HARI[(h + geser + (1 if maju else -1)) % 7], "ikut menghitung hari ini"),
        C.Pengecoh(HARI[(h + (n // 7 if maju else -(n // 7))) % 7], "memakai hasil bagi, bukan sisa"),
        C.Pengecoh(HARI[(h + geser - (1 if maju else -1)) % 7], "kurang satu hari"),
    ])
    teks = f"Hari ini hari {HARI[h]}. Hari apakah {n} hari {p['arah']}?"
    langkah = [f"Setiap 7 hari, harinya kembali sama.",
               f"{n} : 7 = {n // 7} minggu sisa {n % 7}.",
               f"{'Maju' if maju else 'Mundur'} {n % 7} hari dari {HARI[h]}. Jadi hari {kunci}."]
    return soal_ukur("ukur_l2_hari_jauh", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_hari_jauh(p: Mapping) -> str:
    hari = p["hari"]
    for _ in range(p["n"]):
        hari = (hari + (1 if p["arah"] == "lagi" else -1)) % 7
    return HARI[hari]


# --- 5. ukur_l2_banding_lama: paling lama dalam satuan campuran ---------------------------------

def _sampler_banding_lama(rng) -> Dict:
    hari = rng.sample(range(10, 40), 4)
    return {"hari": hari, "bentuk": [rng.randrange(3) for _ in hari], "tanya": rng.choice(("lama", "singkat"))}


def _tampil_hari(n: int, bentuk: int) -> str:
    if bentuk == 0 or n < 8:
        return f"{n} hari"
    if bentuk == 1:
        return f"{n // 7} minggu {n % 7} hari" if n % 7 else f"{n // 7} minggu"
    return f"{n // 7 - 1} minggu {n % 7 + 7} hari"


def _bangun_banding_lama(p: Mapping) -> C.SoalLomba:
    hari, bentuk = p["hari"], p["bentuk"]
    teks_pilihan = [_tampil_hari(n, b) for n, b in zip(hari, bentuk)]
    if len(set(teks_pilihan)) != 4 or sum(1 for b in bentuk if b) < 2:
        raise C.ParameterTidakSah("pilihan harus beragam satuannya")
    lama = p["tanya"] == "lama"
    target = max(hari) if lama else min(hari)
    i = hari.index(target)
    kunci = teks_pilihan[i]
    pengecoh = tuple(C.Pengecoh(t, "membandingkan angka yang tertulis tanpa mengubah minggu menjadi hari")
                     for j, t in enumerate(teks_pilihan) if j != i)
    teks = f"Manakah waktu yang paling {'lama' if lama else 'singkat'}?"
    langkah = ["Ubah semua ke hari: 1 minggu = 7 hari."]
    langkah.append(", ".join(f"{t} = {n} hari" for t, n in zip(teks_pilihan, hari)) + ".")
    langkah.append(f"Yang paling {'lama' if lama else 'singkat'} {target} hari. Jadi jawabannya {kunci}.")
    return soal_ukur("ukur_l2_banding_lama", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_banding_lama(p: Mapping) -> str:
    teks = [_tampil_hari(n, b) for n, b in zip(p["hari"], p["bentuk"])]
    nilai = []
    for t in teks:
        bagian = t.split()
        total = 0
        for i in range(0, len(bagian), 2):
            total += int(bagian[i]) * (7 if bagian[i + 1] == "minggu" else 1)
        nilai.append(total)
    pilih = max(nilai) if p["tanya"] == "lama" else min(nilai)
    return teks[nilai.index(pilih)]


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("ukur_l2_jam_tambah", C.JENIS_PG, 1, _sampler_jam_tambah, _bangun_jam_tambah, _verifikator_jam_tambah),
        ("ukur_l2_mulai_dari", C.JENIS_PG, 2, _sampler_mulai_dari, _bangun_mulai_dari, _verifikator_mulai_dari),
        ("ukur_l2_kalender_bulan", C.JENIS_PG, 2, _sampler_kalender_bulan, _bangun_kalender_bulan,
         _verifikator_kalender_bulan),
        ("ukur_l2_hari_jauh", C.JENIS_PG, 2, _sampler_hari_jauh, _bangun_hari_jauh, _verifikator_hari_jauh),
        ("ukur_l2_banding_lama", C.JENIS_PG, 2, _sampler_banding_lama, _bangun_banding_lama,
         _verifikator_banding_lama)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))

import contest_templates_l2_measurement_b  # noqa: E402,F401  (bagian b terdaftar bersama bagian ini)

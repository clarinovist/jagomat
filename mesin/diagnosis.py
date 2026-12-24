"""Mesin diagnosis — dari jawaban anak ke kode B/K/H/E/T/N.

Menerjemahkan "alur baca 5 langkah" di lembar penilaian menjadi kode.
Urutannya tidak boleh diubah: tiap langkah mengesampingkan yang di bawahnya,
dan urutan itulah yang memisahkan kode-kode yang mudah tertukar.

Yang dihasilkan adalah **usulan**, bukan vonis. Guru selalu bisa menimpa.
Kolom kode_usulan dan kode_final disimpan terpisah supaya nanti bisa diukur
seberapa sering mesin meleset — kalau sering, malrule-nya yang diperbaiki.

Batas yang disadari: mesin membaca teks, bukan maksud. Kotak "Caraku" hanya
diperiksa terisi atau tidak, tidak dinilai benar-salahnya. Karena itu
pemisahan K dari H bersandar pada tabel malrule; kalau jawaban salah anak
tidak ada di tabel, mesin mengembalikan None dan menyerahkannya ke guru.
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from templates import Soal


# Hanya varian konversi yang kontraknya sudah diketahui. Bukan penghapus
# satuan umum: satuan tujuan berasal dari parameter soal, bukan isian anak.
_SATUAN_TUJUAN = {
    "km_ke_m": "m", "m_ke_km": "km",
    "jam_ke_menit": "menit", "menit_ke_jam": "jam",
    "kg_ke_g": "g", "g_ke_kg": "kg",
    "liter_ke_ml": "ml", "ml_ke_liter": "liter",
}


@dataclass(frozen=True)
class Usulan:
    benar: bool
    kode: str | None
    malrule_id: str | None
    alasan: str
    yakin: bool  # False -> guru perlu memutuskan sendiri


def _rapikan_teks(teks: str) -> str:
    """Samakan Unicode dan tanda minus tanpa menafsirkan tanda koma."""
    t = unicodedata.normalize("NFKC", teks).strip().lower()
    return t.replace("−", "-").replace("–", "-")


# Satu deret angka utuh (opsional bertanda); batasnya karakter non-angka,
# supaya keputusan diambil per token, bukan per potongan regex.
_POLA_DERET_ANGKA = re.compile(r"[+-]?\d[\d.,]*")

# Bentuk ribuan bertitik: "8.000" / "357.000" / "1.234.567", boleh diikuti
# koma desimal ("8.000,5"). Bukan desimal bersusun: grup wajib 3 digit dan
# minimal ada satu titik, jadi "1.5" dan "8.00" tidak tersentuh.
_POLA_RIBUAN_TITIK = re.compile(r"[+-]?\d{1,3}(?:\.\d{3})+(?:,\d+)?")

# Ribuan berspasi: "8 000" / "1 234 567". Grup pertama dibatasi 1-2 digit
# karena grup 3 digit tak bisa dibedakan dari daftar bilangan ("125 250 375"
# tetap tiga suku, bukan seratus dua puluh lima ribu). (?!\s*\d) mencegah
# potongan separuh dari grup yang lebih panjang.
_POLA_RIBUAN_SPASI = re.compile(
    r"(?<!\S)([+-]?\d{1,2}(?: \d{3})+)(?!\s*\d)(?!\S)")


def _rapatkan_ribuan(teks: str) -> str:
    """Baca grup ribuan sebagai bilangan bulat: "8.000" -> "8000".

    Hanya titik dan spasi yang dibaca pemisah ribuan. Koma tidak pernah
    dirapatkan: dalam penulisan Indonesia koma adalah desimal, jadi "2,400"
    tetap berarti 2,4 seperti sebelum perbaikan ini.
    """
    def ganti_titik(cocok: re.Match) -> str:
        inti = cocok.group(0).rstrip(".,")  # titik/koma di ujung kalimat
        ekor = cocok.group(0)[len(inti):]
        if _POLA_RIBUAN_TITIK.fullmatch(inti):
            inti = inti.replace(".", "")
        return inti + ekor

    t = _POLA_DERET_ANGKA.sub(ganti_titik, teks)
    return _POLA_RIBUAN_SPASI.sub(lambda m: m.group(1).replace(" ", ""), t)


def normalisasi(teks: str) -> str:
    """Samakan bentuk penulisan sebelum dibandingkan.

    Utang yang dicatat di arsip lokal ~/Documents/jagomat/riset/referensi/spike/LANJUTAN.md: anak menulis "6 jam 25menit",
    kunci "6 jam 25 menit" — benar tapi terhitung salah karena spasi. Kalau
    dibiarkan, angka kecocokan tercemar oleh kesalahan yang bukan kesalahan.

    Yang disamakan: huruf besar-kecil, spasi berlebih, grup ribuan titik atau
    spasi ("8.000" / "8 000" -> "8000"), koma/titik desimal, spasi antara
    angka dan huruf, spasi di sekitar titik dua perbandingan, serta tanda
    baca di ujung.
    """
    t = _rapikan_teks(teks)
    t = re.sub(r"\s+", " ", t).strip(" .;:")
    # Dibaca SEBELUM koma menjadi titik: "2,400" harus tetap desimal 2,4,
    # sedangkan "2.400" berarti dua ribu empat ratus.
    t = _rapatkan_ribuan(t)
    # Perbandingan: "1 : 5000" -> "1:5000".
    t = re.sub(r"(?<=\d) ?: ?(?=\d)", ":", t)
    # Konteks skalar: koma rapat dibaca sebagai desimal. Daftar bilangan
    # ditangani setara() SEBELUM normalisasi ini, dengan metadata soal.
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)
    # sisipkan spasi di batas angka<->huruf: "25menit" -> "25 menit"
    t = re.sub(r"(?<=\d)(?=[a-z])", " ", t)
    t = re.sub(r"(?<=[a-z])(?=\d)", " ", t)
    return t


def _daftar_bulat(teks: str) -> list[str] | None:
    """Baca seluruh daftar, tanpa mengabaikan isian kosong atau angka desimal."""
    t = _rapikan_teks(teks).rstrip(" .;:")
    angka = r"[+-]?[0-9]+"
    pemisah = r"(?:\s*,\s*|\s+dan\s+|\s+)"
    if not re.fullmatch(angka + "(?:" + pemisah + angka + ")*", t):
        return None
    return re.split(pemisah, t)


def _angka_bersatuan(teks: str, satuan: str) -> str | None:
    """Terima angka saja atau angka dengan tepat satu satuan tujuan."""
    cocok = re.fullmatch(
        r"([+-]?[0-9]+(?:[.,][0-9]+)?)(?:\s*" + re.escape(satuan) + r")?",
        _rapikan_teks(teks).rstrip(" .;:"),
    )
    return cocok.group(1).replace(",", ".") if cocok else None


def _baca_ribuan(teks: str) -> str:
    """Rapatkan "47.000" / "47 000" menjadi "47000"; "0.125" tetap desimal."""
    t = teks.strip()
    return t if re.match(r"[+\-−]?0", t) else _rapatkan_ribuan(t)


def _sama_eksak(jawaban: str, kunci: str) -> bool:
    """Bandingkan nilai eksak; titik ribuan pada jawaban dibaca ribuan.

    Kunci desimal tiga angka ("16,875") tetap menerima "16.875": anak yang
    memakai titik desimal di situ tidak mungkin bermaksud ribuan.
    """
    from catalog_exact import baca_angka
    nilai = baca_angka(kunci)
    if nilai is None:
        return False
    if baca_angka(_baca_ribuan(jawaban)) == nilai:
        return True
    return nilai.denominator != 1 and baca_angka(jawaban) == nilai


def setara(a: str, b: str, *, soal: Soal | None = None) -> bool:
    """Bandingkan dua jawaban dengan toleransi penulisan.

    Untuk jawaban berisi beberapa bagian ("27, 31"), urutan tetap penting —
    "31, 27" bukan jawaban yang sama, karena yang diminta suku berikutnya
    secara berurutan. Metadata soal dari server memberi konteks daftar
    bilangan atau satuan; tanpa konteks, pertahankan pencocokan lama.
    Kunci pembanding tetap argumen b (termasuk kunci tersimpan/warisan),
    bukan kunci yang dihitung ulang pada objek soal.
    Satuan di belakang angka jawaban a dibuang bila sama dengan satuan yang
    diminta teks soal ("220 cm" pada soal "berapa cm"); lihat satuan_jawaban.
    Soal "pukul berapa" menerima penulisan jam yang setara; lihat jam_jawaban.
    """
    if soal is not None:
        if soal.template_id != "satuan_konversi":  # punya aturan sendiri di bawah
            from satuan_jawaban import tanpa_satuan
            a = tanpa_satuan(a, soal.teks)
        from jam_jawaban import sama_jam
        if sama_jam(a, b, soal.teks):
            return True
        from assessment_revision import kontrak
        from catalog_exact import TEMPLATE_EKSAK
        if kontrak(soal) is not None:
            return _sama_eksak(a, b)
        if (soal.parameter.get("versi_katalog") == 2
                and soal.template_id in TEMPLATE_EKSAK
                and not (soal.template_id == "skala_peta" and soal.parameter.get("varian") == "cari_skala")):
            return _sama_eksak(a, b)
        if (soal.template_id == "pecahan_bagian_dasar"):
            return _sama_eksak(a, b)
        if (soal.template_id == "deret_aritmetika"
                and isinstance(soal.parameter.get("n_minta"), int)
                and soal.parameter["n_minta"] > 1):
            # Malrule hanya-satu-isian juga berupa daftar panjang satu.
            pa, pb = _daftar_bulat(a), _daftar_bulat(b)
            return pa is not None and pb is not None and pa == pb
        if soal.template_id == "satuan_konversi":
            satuan = _SATUAN_TUJUAN.get(soal.parameter.get("varian"))
            if satuan:
                angka_a = _angka_bersatuan(_baca_ribuan(a), satuan)
                angka_b = _angka_bersatuan(b, satuan)
                return angka_a is not None and angka_b is not None and angka_a == angka_b

    na, nb = normalisasi(a), normalisasi(b)
    if na == nb:
        return True
    # samakan pemisah daftar: "27,31" / "27 dan 31" / "27 31"
    def bagian(s: str) -> list[str]:
        s = s.replace(" dan ", " ").replace(",", " ")
        return [x for x in s.split() if x]

    pa, pb = bagian(na), bagian(nb)
    return len(pa) > 1 and pa == pb


def diagnosa(
    kunci: str,
    jawaban: str,
    cara: str,
    restatement: str,
    belum_pernah: bool,
    malrule: list[sqlite3.Row] | list[dict],
    minta_restatement: bool = False,
    *,
    soal: Soal | None = None,
) -> Usulan:
    """Alur baca 5 langkah. Berhenti di kecocokan pertama.

    1. pengalaman belum pernah / bingung -> perlu tinjauan guru, tanpa kode
    2. ada jawaban tanpa "Caraku"        -> N  (jangan dinilai, tanya lisan)
    3. restatement salah menyebut        -> B  (walaupun caranya benar)
    4. jawaban cocok malrule             -> kode malrule itu
    5. jawaban == kunci                  -> benar
       selain itu                        -> tidak yakin, serahkan ke guru
    """
    jwb = jawaban.strip()
    crk = cara.strip()

    # Pengalaman/bingung adalah ucapan anak, bukan keputusan pengenalan.
    # T baru ditentukan guru setelah percakapan, bukan dari checkbox semata.
    if belum_pernah:
        return Usulan(False, None, None, "anak mencatat belum pernah melihat tipe soal ini — perlu ditinjau guru", False)
    if crk.startswith("[pilihan] bingung"):
        return Usulan(False, None, None, "anak menandai bingung — tanyakan bagian yang membingungkan", False)

    # Jawaban kosong tidak cukup untuk menebak penyebab, termasuk bila
    # ada coretan atau pengakuan menebak tanpa hasil akhir.
    if not jwb:
        return Usulan(False, None, None, "jawaban akhir belum diisi — tinjau pekerjaan dan catatan anak", False)

    # 2 — jawaban muncul tanpa jejak cara: tebakan sampai terbukti sebaliknya.
    if jwb and not crk:
        return Usulan(
            False, "N", None,
            "ada jawaban tanpa kotak Caraku — tanya lisan dulu sebelum menilai",
            True,
        )

    # 2b — anak MENGAKU menebak lewat pilihan cepat di halaman murid.
    #
    # Pengakuan sendiri lebih kuat daripada tebakan mesin: kalau anak memilih
    # "aku tebak saja", itu N tanpa perlu ditanya lisan lagi. Nilainya sama
    # dengan N dari cara-kosong, tapi alasannya berbeda supaya guru tahu ini
    # datang dari anaknya sendiri, bukan dari ketiadaan bukti.
    #
    # Dicek SEBELUM kunci dibandingkan: anak yang menebak lalu kebetulan benar
    # tetap harus tercatat menebak. Jawaban benar hasil tebakan adalah tanda
    # bahaya yang paling mudah hilang dari data.
    if crk.startswith("[pilihan] tebak"):
        return Usulan(
            False, "N", None,
            "anak sendiri menandai menebak — tanya lisan sebelum dinilai",
            True,
        )

    benar = bool(jwb) and setara(jwb, kunci, soal=soal)

    if benar:
        return Usulan(True, None, None, "jawaban benar", True)

    if soal is not None:
        from assessment_revision import kontrak
        if kontrak(soal) is not None:
            cocok = [m for m in malrule if setara(jwb, m['jawaban'], soal=soal)]
            if len(cocok) > 1:
                return Usulan(False, None, None,
                              "jawaban cocok beberapa prosedur — periksa cara anak", False)

    # 3 — cocokkan dengan kesalahan yang sudah diprediksi.
    #
    # Dicek SEBELUM restatement, dan itu perbaikan atas kesalahan desain
    # sebelumnya. Mesin tidak bisa menilai isi kotak "mintanya apa" — itu
    # kalimat bebas. Versi pertama menandai B setiap kali kotak itu terisi
    # dan jawaban salah, sehingga jawaban yang jelas-jelas K (mis. "12" pada
    # soal terbalik: lupa +1) tertutup jadi B. Akibatnya miskonsepsi yang
    # perlu diajar ulang justru menghilang dari laporan.
    #
    # Malrule membawa kodenya sendiri — termasuk B untuk kesalahan baca yang
    # memang bisa diprediksi, seperti menjawab nilainya pada soal terbalik.
    for m in malrule:
        m_jwb = m["jawaban"] if isinstance(m, sqlite3.Row) else m.get("jawaban", "")
        if setara(jwb, m_jwb, soal=soal):
            kode = m["kode"] if isinstance(m, sqlite3.Row) else m["kode"]
            mid = m["malrule_id"] if isinstance(m, sqlite3.Row) else m["malrule_id"]
            alasan = m["alasan"] if isinstance(m, sqlite3.Row) else m["alasan"]
            return Usulan(False, kode, mid, alasan, True)

    # 4 — salah, di luar tabel, dan soal ini rawan salah baca: arahkan guru
    # ke kotak "mintanya apa". Tidak yakin, karena hanya guru yang bisa
    # menilai apakah kalimat anak menyebut hal yang benar.
    if minta_restatement and restatement.strip():
        return Usulan(
            False, "B", None,
            "salah di luar pola yang terdaftar — periksa kotak 'mintanya apa': "
            "kalau menyebut hal lain, ini salah baca (B), bukan salah konsep",
            False,
        )

    # 5 — salah dengan cara yang tidak terduga. Ini bukan kegagalan mesin;
    # justru kasus paling menarik: kesalahan di luar tabel sering berarti
    # ada jalan pikir yang belum pernah terpetakan.
    return Usulan(
        False, None, None,
        "salah, tapi tidak cocok pola mana pun — baca kotak Caraku, "
        "mungkin miskonsepsi baru yang belum terdaftar",
        False,
    )


@dataclass(frozen=True)
class RingkasanKonsep:
    """Hasil gabungan 1 pasang soal diagnostik pada sub-konsep yang sama."""

    template_id: str
    judul_ramah: str
    domain_ramah: str
    triase: bool
    status: str  # kuat | konsisten_k | konsep_awal | teliti | tebak | belum_diajari | belum_dinilai
    pola_salah: str | None


def _ambil_kolom(baris, nama: str, bawaan=None):
    if isinstance(baris, dict):
        return baris.get(nama, bawaan)
    try:
        return baris[nama]
    except (IndexError, KeyError):
        return bawaan


def evaluasi_pasangan_diagnostik(
    butir_sesi: list[sqlite3.Row] | list[dict],
    level: str,
) -> dict:
    """Evaluasi ketajaman hasil sesi diagnostik berbasis pasangan probe & triase.

    Mengelompokkan butir per sub-konsep sehingga 1 kesalahan tunggal (terpeleset/
    kurang teliti) tidak langsung dicap salah konsep konsisten.
    """
    import diagnostic_battery
    from collections import Counter

    spesifikasi = diagnostic_battery.daftar_spesifikasi(level)
    kelompok: dict[str, list] = {}
    for b in butir_sesi:
        tid = _ambil_kolom(b, "template_id", "")
        if tid:
            kelompok.setdefault(tid, []).append(b)

    hasil: list[RingkasanKonsep] = []
    triase_macet = False
    for spec in spesifikasi:
        daftar = kelompok.get(spec.template_id, [])
        if not daftar:
            hasil.append(RingkasanKonsep(
                spec.template_id, spec.judul_ramah, spec.domain_ramah,
                spec.triase, "belum_dinilai", None,
            ))
            continue

        aktif = [b for b in daftar if not bool(_ambil_kolom(b, "dilewati", 0))]
        if not aktif:
            hasil.append(RingkasanKonsep(
                spec.template_id, spec.judul_ramah, spec.domain_ramah,
                spec.triase, "belum_dinilai", None,
            ))
            continue

        kode_list: list[str] = []
        alasan_k: list[str] = []
        semua_benar = True
        for b in aktif:
            if bool(_ambil_kolom(b, "benar", 0)):
                continue
            semua_benar = False
            kode = (_ambil_kolom(b, "kode_final") or _ambil_kolom(b, "kode_usulan") or "").strip()
            if not kode and bool(_ambil_kolom(b, "belum_pernah", 0)):
                kode = "T"
            kode_list.append(kode)
            alasan = (_ambil_kolom(b, "alasan") or "").strip()
            if kode == "K" and alasan:
                alasan_k.append(alasan)

        if semua_benar:
            status = "kuat"
            pola = None
        else:
            hitung = Counter(kode_list)
            pola = Counter(alasan_k).most_common(1)[0][0] if alasan_k else None
            if hitung["K"] >= 2:
                status = "konsisten_k"
            elif hitung["K"] == 1:
                # 1 salah konsep + 1 benar atau salah lain -> cek teliti / konsep awal
                status = "konsep_awal"
            elif hitung["T"] >= 1:
                status = "belum_diajari"
            elif hitung["N"] >= 1:
                status = "tebak"
            elif hitung["H"] >= 1 or hitung["B"] >= 1 or hitung["E"] >= 1:
                status = "teliti"
            else:
                status = "belum_dinilai"

        if spec.triase and status in ("konsisten_k", "konsep_awal", "tebak", "belum_diajari"):
            triase_macet = True

        hasil.append(RingkasanKonsep(
            spec.template_id, spec.judul_ramah, spec.domain_ramah,
            spec.triase, status, pola,
        ))

    return {
        "level": level,
        "triase_macet": triase_macet,
        "ringkasan": hasil,
    }

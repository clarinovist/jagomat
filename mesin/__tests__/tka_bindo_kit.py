"""Paket Bahasa Indonesia sintetis yang lolos `tka_bindo_soal.periksa`, untuk tes rute, layar, dan aturannya.

Isi berpenanda (RUJUKAN-, BAHAS-, PENGECOH-) supaya kebocoran ke HTML mudah dicari.
"""
from __future__ import annotations

import sys
import types

import tka_bindo_soal as B

JENIS = ("informasi",) * 5 + ("fiksi",) * 4 + ("puisi",)
_KELOMPOK_URUT = tuple(k for k in B.KELOMPOK for _ in range(B.SEBARAN[k]))
_BENTUK_URUT = tuple(("pg", "pg", "pg", "banyak", "bs")[n % 5] for n in range(30))
_KUNCI = {"banyak": (0, 2), "bs": (1,)}


def _isi_teks(nomor: int, jenis: str) -> tuple:
    awal = "Bacaan nomor %d ini sintetis." % nomor
    if jenis == "puisi":
        return ("\n".join((awal, "Angin pagi menyapa daun di halaman", "Burung kecil bernyanyi di dahan")),
                "\n".join("Baris bait dua yang ke %d tenang sekali" % n for n in range(1, 5)))
    kalimat = "Anak itu membaca buku cerita di teras rumah. "  # 8 kata
    return ((awal + " " + kalimat * 10).strip(), (kalimat * 10).strip())


def teks(nomor: int, jenis: str) -> B.Teks:
    return B.Teks(kode="t%d" % nomor, jenis=jenis, judul="Judul bacaan %d" % nomor, isi=_isi_teks(nomor, jenis),
                  rujukan="RUJUKAN-RAHASIA-%d" % nomor if jenis == "informasi" else "")


def _materi_urut() -> tuple:
    """Materi per nomor: berputar di dalam kelompoknya, jadi semua materi terpakai."""
    per = {k: [m for m, kelompok in B.MATERI.items() if kelompok == k] for k in B.KELOMPOK}
    return tuple(per[k][n % len(per[k])] for n, k in enumerate(_KELOMPOK_URUT))


def _bentuk_urut() -> tuple:
    """18 pg, 6 banyak, 6 bs."""
    return ("pg",) * 18 + ("banyak",) * 6 + ("bs",) * 6


def soal(penanda: str = "SINTETIS") -> tuple:
    hasil, urut_pg = [], 0
    materi, bentuk_semua = _materi_urut(), _bentuk_urut()
    for n in range(30):
        bentuk = bentuk_semua[n]
        jumlah = B.ATURAN_BENTUK[bentuk][0]
        if bentuk == "pg":
            kunci, urut_pg = (urut_pg % 4,), urut_pg + 1
        else:
            kunci = _KUNCI[bentuk]
        nomor_teks = n // 3 + 1
        hasil.append(B.Soal(
            no=n + 1, teks="t%d" % nomor_teks, materi=materi[n], kelompok=_KELOMPOK_URUT[n], bentuk=bentuk,
            tanya="Tanya-%s-%d" % (penanda, n + 1), opsi=tuple("Pilihan %d huruf %s" % (n + 1, h) for h in "abcd"[:jumlah]),
            kunci=kunci, bahas="BAHAS-RAHASIA-%d" % (n + 1), bukti=("Bacaan nomor %d ini sintetis." % nomor_teks,),
            pengecoh={i: "PENGECOH-RAHASIA-%d-%d" % (n + 1, i) for i in range(jumlah) if i not in kunci}))
    return tuple(hasil)


def paket(penanda: str = "SINTETIS") -> tuple:
    return tuple(teks(n, j) for n, j in enumerate(JENIS, 1)), soal(penanda)


def pasang(monkeypatch, penanda: str = "BINDO") -> None:
    """Ketiga modul data diganti paket sintetis."""
    for nomor in B.NOMOR_TRYOUT:
        bacaan, butir = paket("%s%d" % (penanda, nomor))
        monkeypatch.setitem(sys.modules, "tka_bindo_data_%d" % nomor, types.SimpleNamespace(TEKS=bacaan, SOAL=butir))


def buka(monkeypatch, penanda: str = "BINDO") -> None:
    pasang(monkeypatch, penanda)
    monkeypatch.setenv(B.ENV_TAYANG, "1")

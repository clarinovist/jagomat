"""Hasil rinci, riwayat, dan progress Latihan Lomba.

Berbeda dari `contest_store` (halaman anak saat sesi berjalan), modul ini MEMBACA KUNCI dan pembahasan,
jadi semua fungsinya hanya bekerja pada sesi yang sudah tidak berjalan (selesai, dikumpulkan, atau
waktu habis) dan selalu dibatasi ke satu `siswa_id`. Tidak menulis apa pun ke DB selain menutup sesi
yang batas waktunya sudah lewat (lewat `contest_store.tutup_yang_habis`).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import contest_core as C
import contest_fokus as CF
import contest_format_bank as FB
import contest_store as K
import contest_templates
from contest_label_jenis import LABEL_JENIS
from contest_paket import BATAS_DETIK_ASAL_KUMPUL, BATAS_TERISI_ASAL_KUMPUL  # noqa: F401 (diekspor ulang)
from contest_paket import MODE_LATIHAN, MODE_SIMULASI
from contest_paket import asal_kumpul as _aturan_asal_kumpul

MIN_SESI_TREN = 4              # tren baru dihitung bila ada sedikitnya empat sesi selesai
BANYAK_SESI_TREN = 3           # bandingkan rata-rata tiga sesi terakhir dengan tiga pertama
BATAS_JENIS_BAWAAN = 5
BATAS_JENIS_FOKUS = 5          # Latihan Fokus memakai paling banyak lima jenis yang paling sering salah
JENDELA_JENIS = 6             # per jenis, hanya percobaan terakhir yang dihitung untuk "sering salah"
_AWALAN_TOPIK = re.compile(r"^(?:bil|ops|ukur|bgn)_")


@dataclass(frozen=True)
class NilaiTopik:
    topik: str
    benar: int
    total: int


@dataclass(frozen=True)
class ButirRinci:
    nomor: int
    topik: str
    jenis: str
    tingkat: int
    template_id: str
    teks: str
    svg: str
    pilihan: Tuple[str, ...]
    gambar_pilihan: Tuple[str, ...]
    jawaban: Optional[str]            # huruf (PG) atau angka (isian) milik anak; None bila kosong
    jawaban_teks: Optional[str]       # teks pilihan yang dipilih (PG) atau angka (isian)
    kunci: str
    kunci_huruf: Optional[str]        # huruf pilihan benar untuk PG; None untuk isian
    benar: bool
    kesalahan: Optional[str]          # hipotesis kesalahan pengecoh yang dipilih; hanya PG yang salah
    pembahasan: Tuple[str, ...]
    inggris: bool


@dataclass(frozen=True)
class HasilRinci:
    sesi: K.SesiRingkas
    nilai: int
    jumlah_soal: int
    waktu_terpakai_detik: int
    per_topik: Tuple[NilaiTopik, ...]
    butir: Tuple[ButirRinci, ...]
    fokus: bool = False              # sesi Latihan Fokus (dibaca dari `contest_fokus`)
    skor_bobot: Optional[FB.SkorBobot] = None   # skor berbobot program (mis. OSN); None = cukup banyak benar


@dataclass(frozen=True)
class RingkasSesi:
    sesi_id: int
    mulai_epoch: int
    selesai_epoch: int
    status: str
    nilai: int
    jumlah_soal: int
    waktu_terpakai_detik: int
    per_topik: Tuple[NilaiTopik, ...]
    terisi: int = 0                  # banyak soal yang dijawab anak
    asal_kumpul: bool = False        # terlalu cepat/hampir kosong (aturan per mode di contest_paket): tak dihitung
    mode: str = MODE_LATIHAN
    fokus: bool = False              # Latihan Fokus: tidak masuk nilai terbaik, rata-rata, tren, dan banding


@dataclass(frozen=True)
class Progres:
    sesi: Tuple[RingkasSesi, ...]                 # semua sesi selesai, urut dari yang terlama
    jumlah: int                                   # semua sesi selesai, termasuk asal kumpul
    terbaik: Optional[int]                        # agregat hanya dari sesi sah (bukan asal kumpul)
    rata_rata: Optional[float]
    terakhir: Optional[int]                       # nilai sesi terakhir (semua sesi)
    selisih_tren: Optional[float]
    per_topik_total: Tuple[NilaiTopik, ...]
    jumlah_asal_kumpul: int = 0
    rata_awal: Optional[float] = None             # rata-rata 3 sesi sah pertama
    rata_akhir: Optional[float] = None            # rata-rata 3 sesi sah terakhir
    terakhir_jumlah: int = 0                      # banyak soal sesi terakhir (10 Latihan, 35 Simulasi)
    terbaik_simulasi: Optional[int] = None        # nilai terbaik Simulasi sah (dari jumlah soal sesinya)
    terbaik_simulasi_jumlah: int = 0              # banyak soal sesi Simulasi terbaik itu (35 Corexis, 30 OSN-K, ...)


@dataclass(frozen=True)
class JenisSering:
    template_id: str
    label: str
    salah: int
    total: int


def label_jenis(template_id: str) -> str:
    """Label jenis soal untuk Guru (`LABEL_JENIS`); id tak dikenal: buang awalan topik, garis bawah jadi spasi."""
    return LABEL_JENIS.get(template_id) or _AWALAN_TOPIK.sub("", template_id).replace("_", " ")


def _asal_kumpul(waktu_terpakai_detik: int, terisi: int, mode: str = MODE_LATIHAN,
                 durasi_sesi_detik: Optional[int] = None, jumlah_soal: Optional[int] = None) -> bool:
    """Sesi dikumpulkan asal; aturan tunggal per mode di `contest_paket.asal_kumpul`."""
    return _aturan_asal_kumpul(waktu_terpakai_detik, terisi, mode, durasi_sesi_detik, jumlah_soal)


def _per_topik(pasangan: Sequence[Tuple[str, bool]]) -> Tuple[NilaiTopik, ...]:
    hitung: Dict[str, List[int]] = {}
    for topik, benar in pasangan:
        akun = hitung.setdefault(topik, [0, 0])
        akun[0] += int(benar)
        akun[1] += 1
    return tuple(NilaiTopik(t, hitung[t][0], hitung[t][1]) for t in C.SEMUA_TOPIK if t in hitung)


def _ambil_baris(kon, sesi_ids: Sequence[int]):
    penampung = ",".join("?" * len(sesi_ids))
    return kon.execute(
        "SELECT s.sesi_id, s.nomor, s.topik, s.jenis, s.tingkat, s.template_id, s.teks, s.svg, s.kunci, "
        "s.pilihan_json, s.gambar_pilihan_json, s.pengecoh_json, s.pembahasan_json, s.inggris, j.jawaban "
        "FROM lomba_soal s LEFT JOIN lomba_jawaban j ON j.sesi_id = s.sesi_id AND j.nomor = s.nomor "
        f"WHERE s.sesi_id IN ({penampung}) ORDER BY s.sesi_id, s.nomor", tuple(sesi_ids)).fetchall()


def _benar(baris) -> bool:
    return K.benar(baris["jenis"], baris["kunci"], json.loads(baris["pilihan_json"]), baris["jawaban"])


def _butir(baris) -> ButirRinci:
    pilihan = tuple(json.loads(baris["pilihan_json"]))
    jawaban = baris["jawaban"]
    pg = baris["jenis"] == C.JENIS_PG
    huruf = C.HURUF_LIMA[:len(pilihan)]
    jawaban_teks = (pilihan[huruf.index(jawaban)] if pg and jawaban in huruf else jawaban)
    benar = _benar(baris)
    kesalahan = None
    if pg and jawaban is not None and not benar:
        label = {p["nilai"]: p["kesalahan"] for p in json.loads(baris["pengecoh_json"])}
        kesalahan = label.get(jawaban_teks)
    return ButirRinci(
        nomor=baris["nomor"], topik=baris["topik"], jenis=baris["jenis"], tingkat=baris["tingkat"],
        template_id=baris["template_id"], teks=baris["teks"], svg=baris["svg"], pilihan=pilihan,
        gambar_pilihan=tuple(json.loads(baris["gambar_pilihan_json"])), jawaban=jawaban,
        jawaban_teks=jawaban_teks, kunci=baris["kunci"],
        kunci_huruf=huruf[pilihan.index(baris["kunci"])] if pg else None, benar=benar,
        kesalahan=kesalahan, pembahasan=tuple(json.loads(baris["pembahasan_json"])),
        inggris=bool(baris["inggris"]))


def hasil_rinci(kon, siswa_id: int, sesi_id: int, sekarang: int) -> HasilRinci:
    """Semua soal sesi dengan jawaban anak, kunci, dan pembahasan; hanya setelah sesi tidak berjalan."""
    sesi = K.ambil_sesi(kon, siswa_id, sesi_id, sekarang)
    if sesi.status == K.BERJALAN:
        raise K.SesiBerjalan(sesi_id)
    butir = tuple(_butir(baris) for baris in _ambil_baris(kon, [sesi_id]))
    skor = FB.skor_bobot_sesi(sesi.mode, [(b.template_id, b.jenis, b.tingkat, b.benar, b.jawaban is None)
                                          for b in butir])
    return HasilRinci(
        sesi=sesi, nilai=sum(1 for b in butir if b.benar), jumlah_soal=len(butir),
        waktu_terpakai_detik=sesi.selesai_epoch - sesi.mulai_epoch,
        per_topik=_per_topik([(b.topik, b.benar) for b in butir]), butir=butir,
        fokus=sesi_id in CF.sesi_fokus(kon, [sesi_id]), skor_bobot=skor)


_SQL_SESI_SELESAI = (
    "SELECT id, mulai_epoch, batas_epoch, mode, "
    "CASE WHEN status = 'berjalan' THEN 'waktu_habis' ELSE status END AS status, "
    "CASE WHEN status = 'berjalan' THEN batas_epoch ELSE selesai_epoch END AS selesai_epoch "
    "FROM lomba_sesi WHERE siswa_id = ? AND (status != 'berjalan' OR ? >= batas_epoch) "
    "AND (? IS NULL OR paket_id = ?) ORDER BY id")


def riwayat_sesi(kon, siswa_id: int, sekarang: int, *, baca_saja: bool = False,
                 paket_id: Optional[str] = None) -> Tuple[RingkasSesi, ...]:
    """Sesi selesai milik anak, dari yang terlama (cocok untuk grafik); sesi berjalan tidak ikut.

    `baca_saja=True` tidak menulis: sesi berjalan yang batasnya sudah lewat dihitung selesai di memori (waktu_habis,
    selesai = batas), persis seperti `K.tutup_yang_habis` menulisnya ke DB. Hasilnya sama dengan pembacaan biasa.
    `paket_id` (Lomba guru per event): hanya sesi event itu; None = semua event, seperti sebelumnya.
    """
    if not baca_saja:
        K.tutup_yang_habis(kon, siswa_id, sekarang)
    sesi_baris = kon.execute(_SQL_SESI_SELESAI, (siswa_id, sekarang, paket_id, paket_id)).fetchall()
    if not sesi_baris:
        return ()
    fokus = CF.sesi_fokus(kon, [s["id"] for s in sesi_baris])
    per_sesi: Dict[int, List[Tuple[str, bool]]] = {}
    terisi: Dict[int, int] = {}
    for baris in _ambil_baris(kon, [s["id"] for s in sesi_baris]):
        per_sesi.setdefault(baris["sesi_id"], []).append((baris["topik"], _benar(baris)))
        terisi[baris["sesi_id"]] = terisi.get(baris["sesi_id"], 0) + int(baris["jawaban"] is not None)
    return tuple(_ringkas(s, per_sesi.get(s["id"], []), terisi.get(s["id"], 0), s["id"] in fokus)
                 for s in sesi_baris)


def _ringkas(sesi, pasangan: Sequence[Tuple[str, bool]], terisi: int, fokus: bool = False) -> RingkasSesi:
    waktu = sesi["selesai_epoch"] - sesi["mulai_epoch"]
    return RingkasSesi(
        sesi_id=sesi["id"], mulai_epoch=sesi["mulai_epoch"], selesai_epoch=sesi["selesai_epoch"],
        status=sesi["status"], nilai=sum(1 for _, benar in pasangan if benar), jumlah_soal=len(pasangan),
        waktu_terpakai_detik=waktu, per_topik=_per_topik(pasangan), terisi=terisi,
        asal_kumpul=_asal_kumpul(waktu, terisi, sesi["mode"], sesi["batas_epoch"] - sesi["mulai_epoch"],
                                 len(pasangan)),
        mode=sesi["mode"], fokus=fokus)


def _rata(nilai: Sequence[int]) -> float:
    return sum(nilai) / len(nilai)


def _gabung_topik(sesi: Sequence[RingkasSesi]) -> Tuple[NilaiTopik, ...]:
    gabungan: Dict[str, List[int]] = {}
    for s in sesi:
        for n in s.per_topik:
            akun = gabungan.setdefault(n.topik, [0, 0])
            akun[0] += n.benar
            akun[1] += n.total
    return tuple(NilaiTopik(t, gabungan[t][0], gabungan[t][1]) for t in C.SEMUA_TOPIK if t in gabungan)


def _tren(nilai: Sequence[int]) -> Tuple[Optional[float], Optional[float]]:
    """(rata 3 sesi sah pertama, rata 3 sesi sah terakhir); None bila sesi sah belum cukup."""
    if len(nilai) < MIN_SESI_TREN:
        return None, None
    return round(_rata(nilai[:BANYAK_SESI_TREN]), 2), round(_rata(nilai[-BANYAK_SESI_TREN:]), 2)


def progres(kon, siswa_id: int, sekarang: int, *, baca_saja: bool = False,
            paket_id: Optional[str] = None) -> Progres:
    """Ringkasan anak dari sesi sah (bukan asal kumpul).

    Terbaik, rata-rata, dan tren hanya dari sesi Latihan (nilai dari 10) supaya tidak bercampur dengan Simulasi
    (nilai dari jumlah soal Simulasi format bank); Simulasi punya `terbaik_simulasi` sendiri. Sesi Latihan Fokus tidak ikut nilai itu. Per topik
    menggabungkan semua sesi sah.
    """
    sesi = riwayat_sesi(kon, siswa_id, sekarang, baca_saja=baca_saja, paket_id=paket_id)
    if not sesi:
        return Progres(sesi=(), jumlah=0, terbaik=None, rata_rata=None, terakhir=None,
                       selisih_tren=None, per_topik_total=())
    sah = [s for s in sesi if not s.asal_kumpul]
    nilai = [s.nilai for s in sah if s.mode == MODE_LATIHAN and not s.fokus]
    simulasi = [s.nilai for s in sah if s.mode == MODE_SIMULASI]
    terbaik_sim = max((s for s in sah if s.mode == MODE_SIMULASI), key=lambda s: s.nilai, default=None)
    awal, akhir = _tren(nilai)
    selisih = None if awal is None else round(_rata(nilai[-BANYAK_SESI_TREN:]) - _rata(nilai[:BANYAK_SESI_TREN]), 2)
    return Progres(
        sesi=sesi, jumlah=len(sesi), terbaik=max(nilai) if nilai else None,
        rata_rata=round(_rata(nilai), 1) if nilai else None, terakhir=sesi[-1].nilai,
        selisih_tren=selisih, per_topik_total=_gabung_topik(sah),
        jumlah_asal_kumpul=len(sesi) - len(sah), rata_awal=awal, rata_akhir=akhir,
        terakhir_jumlah=sesi[-1].jumlah_soal, terbaik_simulasi=max(simulasi) if simulasi else None,
        terbaik_simulasi_jumlah=0 if terbaik_sim is None else terbaik_sim.jumlah_soal)


def _percobaan_per_jenis(kon, sesi_ids: Sequence[int]) -> Dict[str, List[bool]]:
    """Benar/salah tiap percobaan per jenis, urut dari yang terlama; hanya JENDELA_JENIS percobaan terakhir."""
    per_jenis: Dict[str, List[bool]] = {}
    for baris in _ambil_baris(kon, sesi_ids):
        per_jenis.setdefault(baris["template_id"], []).append(_benar(baris))
    return {template_id: hasil[-JENDELA_JENIS:] for template_id, hasil in per_jenis.items()}


def jenis_untuk_fokus(kon, siswa_id: int, sekarang: int, *, paket_id: Optional[str] = None,
                      baca_saja: bool = False) -> Tuple[str, ...]:
    """Id jenis untuk Latihan Fokus (paling sering salah dulu, paling banyak BATAS_JENIS_FOKUS); () bila kurang dari
    `CF.MIN_JENIS_FOKUS` jenis yang masih ada di katalog. Tanpa tulis bila `baca_saja`."""
    terdaftar = {template.id for template in contest_templates.semua_template()}
    jenis = tuple(j.template_id for j in jenis_sering_salah(kon, siswa_id, sekarang, BATAS_JENIS_FOKUS,
                                                             paket_id=paket_id, baca_saja=baca_saja)
                  if j.template_id in terdaftar)
    return jenis if len(jenis) >= CF.MIN_JENIS_FOKUS else ()


def jenis_sering_salah(kon, siswa_id: int, sekarang: int, batas: int = BATAS_JENIS_BAWAAN, *,
                       paket_id: Optional[str] = None, baca_saja: bool = False) -> Tuple[JenisSering, ...]:
    """Jenis soal yang paling sering salah (salah terbanyak, lalu rasio salah) dalam JENDELA_JENIS percobaan terakhir.

    Per jenis hanya percobaan terakhir (urut sesi, lalu nomor) dari sesi sah yang dihitung, jadi jenis yang sudah
    dikuasai makin jarang muncul. Jenis tanpa salah di jendela itu tidak ikut. Sesi asal kumpul tidak ikut.
    `paket_id`: hanya sesi event itu (halaman Latihan guru per event); None = semua event.
    `baca_saja`: tanpa penutupan sesi yang batasnya lewat (tanpa tulis), untuk jalur tautan.
    """
    if not baca_saja:
        K.tutup_yang_habis(kon, siswa_id, sekarang)
    ids = [s.sesi_id for s in riwayat_sesi(kon, siswa_id, sekarang, baca_saja=baca_saja, paket_id=paket_id)
           if not s.asal_kumpul]
    if not ids:
        return ()
    kandidat = []
    for template_id, hasil in _percobaan_per_jenis(kon, ids).items():
        salah = sum(1 for benar in hasil if not benar)
        if salah:
            kandidat.append(JenisSering(template_id, label_jenis(template_id), salah, len(hasil)))
    kandidat.sort(key=lambda j: (-j.salah, -(j.salah / j.total), j.template_id))
    return tuple(kandidat[:batas])

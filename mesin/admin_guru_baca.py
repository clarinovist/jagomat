"""Pembaca baca-saja halaman "Guru" (P12): daftar guru les, detail bertab, dan ringkasan pemakaian.

Hanya guru les yang punya rumah di sini: akun berperan guru yang **punya lembaga** atau berasal dari
**daftar guru sendiri** (``admin_antrean_guru.id_guru_mandiri``). Akun orang tua lama (peran guru tanpa
lembaga dan bukan daftar sendiri, keputusan 23 Nov 2026) tidak ikut; akun itu dibaca halaman
Anak & orang tua pada filter "Akun lama". Detail satu guru tetap bisa dibuka untuk akun yang dulu
tampil di daftar lama, supaya URL lama tidak menjadi 404 baru.

Semua kueri di modul ini SELECT; tidak ada tulis dan tidak ada berkas baru. Sumber yang gagal dibaca
membuat bendera ``gagal_*`` supaya halaman bisa membedakan "kosong" dari "tidak terbaca":

- identitas guru, lembaga, dan anak dari DB belajar (koneksi pemanggil),
- anak yang dipegang dari ``jadwal_penempatan`` (ledger Paket Belajar) dan pemilik anak lama,
- jadwal tetap dari ``guru_jadwal_tetap_dasar`` (berkas terpisah; baca tidak membuat berkas),
- pemakaian dari ``teacher_usage``; sinyal memakai ``admin_usage_heatmap.sinyal`` yang sudah ada,
- honor dari ``guru_honor_hitung`` (hanya bila sakelar honor hidup),
- ruang kelas dari ``ruang_guru`` dan jurnal status dari ``guru_status_jurnal``.

Tidak ada istilah internal di teks modul ini; istilah UI: Guru, Anak, Lembaga, Paket Belajar.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import admin_antrean_guru
import admin_guru_akun as G
import admin_labels as L
import admin_guru_bintang
import admin_guru_pekan as guru_pekan
import admin_guru_terakhir
import admin_jadwal_tetap_pages as tetap_pages
import admin_queries as Q
import admin_store
import admin_store_core
import admin_usage_heatmap as heat
import guru_honor_dasar as honor_dasar
import guru_honor_hitung as honor_hitung
import guru_jadwal_tetap_aturan as tetap_aturan
import guru_jadwal_tetap_dasar as tetap
import guru_kelas
import guru_murid_baca
import guru_status
import guru_status_jurnal
import jadwal_store
import kelas_store
import lembaga_baca
import lembaga_store
import paket_belajar_katalog as katalog
import ruang_guru
import teacher_usage

FILTER = ("semua", "belum_lembaga", "jadwal_belum", "pemakaian_turun", "nonaktif")
# Nilai filter lama yang masih dipakai tautan lama/tes: tetap sah, tidak lagi tampil sebagai chip.
FILTER_LAMA = ("mandiri", "di_lembaga")
LABEL_FILTER = {
    "semua": "Semua",
    "belum_lembaga": "Belum masuk lembaga",
    "jadwal_belum": "Jadwal belum diisi",
    "pemakaian_turun": "Pemakaian turun",
    "nonaktif": "Nonaktif",
}
LABEL_SINYAL = {
    heat.SINYAL_NAIK: "Naik",
    heat.SINYAL_STABIL: "Stabil",
    heat.SINYAL_TURUN: "Turun",
    heat.SINYAL_BARU_MULAI: "Baru mulai",
    heat.SINYAL_BELUM_MULAI: "Belum mulai",
}
NADA_SINYAL = {
    heat.SINYAL_NAIK: "baik",
    heat.SINYAL_STABIL: "baik",
    heat.SINYAL_TURUN: "perhatian",
    heat.SINYAL_BARU_MULAI: "netral",
    heat.SINYAL_BELUM_MULAI: "netral",
}
COPY_TANPA_JADWAL = "Belum diisi"
COPY_SEMUA_KELAS = "Semua kelas"
COPY_TANPA_LEMBAGA = "Belum masuk lembaga"
BATAS_ANAK_DETAIL = 200

_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, RuntimeError, ValueError)


@dataclass(frozen=True)
class BarisGuru:
    id_akun: str
    pengguna: str
    asal: str
    lembaga: Optional[str]
    peran_lembaga: Optional[str]
    kelas: Optional[Tuple[int, int]]
    jumlah_anak: int
    jadwal: Optional[str]
    jadwal_menunggu: bool
    sinyal: Optional[str]
    aktivitas_terakhir: Optional[str]
    nonaktif: bool = False
    nonaktif_oleh: Optional[str] = None
    nonaktif_pada: Optional[int] = None
    wa: Optional[str] = None
    terakhir_mengajar: Optional[str] = None  # `mulai` UTC pertemuan selesai terbaru; None = belum pernah/tak terbaca
    jumlah_privat: int = 0
    jumlah_mini: int = 0


@dataclass(frozen=True)
class HalamanGuru:
    item: Tuple[BarisGuru, ...]
    saring: str
    jumlah_filter: Tuple[Tuple[str, int], ...]
    total: int
    jumlah_lama: int
    jadwal_tersedia: bool
    gagal_pemakaian: bool = False
    bintang: Optional[admin_guru_bintang.RingkasBintang] = None
    gagal_terakhir: bool = False


@dataclass(frozen=True)
class AnakGuru:
    id: int
    nama: str
    kelas: Optional[int]
    paket: Optional[str] = None  # nama paket dari katalog; None = tanpa penempatan (strip di renderer)


@dataclass(frozen=True)
class DetailGuru:
    guru: G.GuruRingkas
    baris: BarisGuru
    anak: Tuple[AnakGuru, ...]
    total_anak: int
    pemakaian: Optional[teacher_usage.PemakaianGuru]
    sinyal: Optional[str]
    jadwal: Optional[str]
    jadwal_menunggu: bool
    jadwal_tersedia: bool
    kelas: Optional[Tuple[int, int]]
    kelas_tersedia: bool
    honor_aktif: bool
    honor: Optional[Mapping]
    honor_riwayat: Tuple[Mapping, ...]
    rekening: Optional[Mapping]
    jurnal: Tuple[guru_status_jurnal.EntriJurnal, ...]
    gagal_jurnal: bool
    ruang_kelas: Optional[str]
    pekan: Optional[guru_pekan.RingkasPekan] = None
    riwayat_tambahan: Tuple[Mapping, ...] = ()  # jadwal tetap disetujui dan masuk lembaga (baca saja)


def _peta_lembaga(kon) -> Dict[str, Tuple[str, str]]:
    """{nama guru: (nama lembaga, peran)} dari ``lembaga_store``; galat baca = kosong."""
    peta: Dict[str, Tuple[str, str]] = {}
    try:
        for baris, anggota in lembaga_store.daftar_lembaga(kon):
            peta[baris["pemilik"]] = (baris["nama"], G.PERAN_KOORDINATOR)
            for nama in anggota:
                peta.setdefault(nama, (baris["nama"], G.PERAN_ANGGOTA))
    except sqlite3.Error:
        return {}
    return peta


def _peta_wa(kon) -> Dict[str, str]:
    """{id_akun: nomor WhatsApp guru}; tabel belum ada = kosong. Nomor hanya untuk disamarkan renderer."""
    try:
        if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kontak_akun'").fetchone() is None:
            return {}
    except sqlite3.Error:
        return {}
    hasil: Dict[str, str] = {}
    try:
        for baris in kon.execute("SELECT id_akun, wa FROM kontak_akun"):
            if type(baris["wa"]) is str and baris["wa"]:
                hasil[baris["id_akun"]] = baris["wa"]
    except sqlite3.Error:
        return {}
    return hasil


def _aktivitas_pemilik(kon) -> Dict[str, Optional[str]]:
    """{nama pemilik: aktivitas sesi terakhir} dari DB belajar (sumber sama dengan daftar lama)."""
    try:
        baris = kon.execute(
            """SELECT w.pemilik,
                      MAX(COALESCE(s.selesai,s.mulai,s.dibuat,s.tanggal)) AS aktivitas
               FROM siswa w LEFT JOIN sesi s ON s.siswa_id=w.id
               WHERE w.pemilik IS NOT NULL AND w.pemilik<>''
               GROUP BY w.pemilik"""
        ).fetchall()
    except sqlite3.Error:
        return {}
    return {item["pemilik"]: item["aktivitas"] for item in baris}


def _siswa_semua(kon) -> Dict[int, Tuple[str, Optional[int], str]]:
    """{id anak: (nama, kelas sekolah, pemilik)}; kelas kosong = belum diisi."""
    try:
        baris = kon.execute(
            """SELECT w.id,w.nama,w.pemilik,p.kelas_sekolah
               FROM siswa w LEFT JOIN profil_belajar p ON p.siswa_id=w.id
               ORDER BY lower(w.nama),w.nama,w.id"""
        ).fetchall()
    except sqlite3.Error:
        return {}
    return {
        int(item["id"]): (item["nama"], item["kelas_sekolah"], item["pemilik"] or "")
        for item in baris
    }


def _penempatan(path_admin) -> Dict[str, Dict[int, str]]:
    """{id akun guru: {id anak: kode paket order penempatannya}}; tabel jadwal belum ada = kosong.

    Satu bacaan untuk daftar dan detail: jumlah Private/Mini, dan nama paket di tab Murid, diturunkan dari sini.
    Order Private yang gurunya sudah diganti dihitung di guru pemegang sekarang; riwayat ganti guru tak terbaca = kosong.
    """
    try:
        with kelas_store.buka(path_admin) as kon_admin:
            baris = kon_admin.execute(
                "SELECT o.id,o.siswa_id,o.paket,p.guru_id FROM jadwal_penempatan p "
                "JOIN kelas_order o ON o.id=p.order_id WHERE p.guru_id IS NOT NULL"
            ).fetchall()
            ganti = guru_murid_baca.guru_ganti_per_order(kon_admin)
    except _GALAT_BACA:
        return {}
    if ganti is None:
        return {}
    hasil: Dict[str, Dict[int, str]] = {}
    for item in baris:
        hasil.setdefault(ganti.get(item["id"], item["guru_id"]), {})[int(item["siswa_id"])] = item["paket"] or ""
    return hasil


def _jumlah_jenis(penempatan: Mapping[str, Mapping[int, str]]) -> Dict[str, Tuple[int, int]]:
    """{id akun guru: (jumlah Private, jumlah Mini)} per anak yang ditempatkan; dihitung sekali di _siap."""
    hasil = {}
    for guru_id, anak in penempatan.items():
        kode = list(anak.values())
        hasil[guru_id] = (kode.count(katalog.KODE_PRIVATE), kode.count(katalog.KODE_MINI))
    return hasil


def _nama_paket(kode: Optional[str]) -> Optional[str]:
    """Nama paket dari katalog; kode tak dikenal tampil apa adanya; tanpa kode = None."""
    if not kode:
        return None
    try:
        return katalog.ambil(kode).nama
    except ValueError:
        return kode


def _per_pemilik(siswa: Mapping[int, Tuple[str, Optional[int], str]]) -> Dict[str, set]:
    hasil: Dict[str, set] = {}
    for siswa_id, (_nama, _kelas, pemilik) in siswa.items():
        if pemilik:
            hasil.setdefault(pemilik, set()).add(siswa_id)
    return hasil


def _id_dipegang(akun, siswa, penempatan, pemilik_anak) -> Tuple[int, ...]:
    """Anak yang dipegang: penempatan jadwal ditambah anak yang pemiliknya akun guru itu sendiri."""
    ids = set(penempatan.get(akun["id_akun"], ()))
    ids |= set(pemilik_anak.get(akun.get("pengguna") or "", ()))
    return tuple(sorted(i for i in ids if i in siswa))


def _peta_pemakaian(kon, nama: Sequence[str]) -> Tuple[Dict[str, teacher_usage.PemakaianGuru], bool]:
    """{nama guru: pemakaian}; galat baca = ({}, True) supaya halaman tidak mengaku kosong.

    Jendela 8 minggu memakai bawaan ``teacher_usage`` (sekarang WIB) supaya angkanya sama dengan halaman
    Pemakaian yang sudah ada, bukan jam yang dipotret di URL.
    """
    try:
        daftar = teacher_usage.ambil_pemakaian(kon, guru_terdaftar=tuple(nama))
    except sqlite3.Error:
        return {}, True
    return {item.pengguna: item for item in daftar}, False


def _sinyal(pemakaian: Optional[teacher_usage.PemakaianGuru]) -> Optional[str]:
    if pemakaian is None:
        return None
    return heat.sinyal(tuple(m.sesi_dibuat for m in pemakaian.minggu))


def _peta_jadwal() -> Tuple[Dict[str, str], set, bool]:
    """({id guru: teks ringkas jadwal tetap}, {id guru menunggu putusan}, tersedia)."""
    if not tetap_aturan.guru_jadwal_tetap_aktif():
        return {}, set(), False
    try:
        aktif = tetap.aktif_semua()
        menunggu = tetap.menunggu_semua()
    except _GALAT_BACA:
        return {}, set(), False
    teks: Dict[str, str] = {}
    for guru_id, baris in aktif.items():
        blok = baris.get("blok") if isinstance(baris, Mapping) else None
        if not blok:
            teks[guru_id] = COPY_TANPA_JADWAL
            continue
        try:
            teks[guru_id] = tetap_pages.ringkas_blok(blok)
        except (ValueError, KeyError):
            teks[guru_id] = COPY_TANPA_JADWAL
    return teks, set(menunggu), True


def _guru_lama(akun: Mapping, peta_lembaga: Mapping, mandiri: frozenset) -> bool:
    """Akun orang tua lama: peran guru, tidak punya lembaga, dan bukan guru daftar sendiri."""
    pengguna = akun.get("pengguna") or ""
    if pengguna.startswith(guru_status.AWALAN_TOMBSTONE):
        return False
    return akun.get("id_akun") not in mandiri and pengguna not in peta_lembaga


def _calon(akun_mentah: Iterable[Mapping], mentah, peta_lembaga: Mapping) -> Tuple[list, int]:
    """(akun guru yang tampil, jumlah akun lama yang tidak ditampilkan).

    Akun nonaktif-admin tetap ikut (bertanda nonaktif); akun yang dinonaktifkan sendiri dan tombstone
    dilewati seperti daftar lama.
    """
    mandiri = admin_antrean_guru.id_guru_mandiri(mentah)
    les, lama = [], 0
    for akun in akun_mentah:
        if akun.get("peran") != guru_status.PERAN_GURU or not akun.get("id_akun"):
            continue
        if (akun.get("pengguna") or "").startswith(guru_status.AWALAN_TOMBSTONE):
            continue
        if akun.get("dinonaktifkan") and not guru_status.nonaktif_admin(akun):
            continue
        if _guru_lama(akun, peta_lembaga, mandiri):
            lama += 1
            continue
        les.append(akun)
    return les, lama


def _peta_terakhir(path_admin, kini: str) -> Tuple[Dict[str, str], bool]:
    """({id guru: waktu mulai pertemuan selesai terbaru}, gagal baca). Gagal = kolom tampil "tidak terbaca"."""
    try:
        return admin_guru_terakhir.peta_terakhir_mengajar(path_admin, kini), False
    except _GALAT_BACA:
        return {}, True


def _baris(akun, peta_lembaga: Mapping, teks_jadwal: Mapping, menunggu, peta_pemakaian,
           pemilik_anak, siswa, penempatan, wa_map, mandiri, kelas_map, aktivitas,
           terakhir: Optional[Mapping] = None, jenis: Optional[Mapping] = None) -> BarisGuru:
    id_akun = akun["id_akun"]
    pengguna = akun.get("pengguna") or ""
    nama_lembaga, peran = peta_lembaga.get(pengguna, (None, None))
    marka = guru_status.nonaktif_admin(akun)
    ids = _id_dipegang(akun, siswa, penempatan, pemilik_anak)
    privat, mini = (jenis or {}).get(id_akun, (0, 0))
    return BarisGuru(
        id_akun=id_akun,
        pengguna=pengguna,
        asal=G.ASAL_MANDIRI if id_akun in mandiri else G.ASAL_ADMIN,
        lembaga=nama_lembaga,
        peran_lembaga=peran,
        kelas=kelas_map.get(id_akun),
        jumlah_anak=len(ids),
        jadwal=teks_jadwal.get(id_akun),
        jadwal_menunggu=id_akun in menunggu,
        sinyal=_sinyal(peta_pemakaian.get(pengguna)),
        aktivitas_terakhir=aktivitas.get(pengguna),
        nonaktif=bool(marka),
        nonaktif_oleh=(akun.get(guru_status.KUNCI_MARKA) or {}).get("oleh") if marka else None,
        nonaktif_pada=(akun.get(guru_status.KUNCI_MARKA) or {}).get("pada") if marka else None,
        wa=wa_map.get(id_akun),
        terakhir_mengajar=(terakhir or {}).get(id_akun),
        jumlah_privat=privat,
        jumlah_mini=mini,
    )


def _cocok(baris: BarisGuru, saring: str) -> bool:
    if saring == "nonaktif":
        return baris.nonaktif
    if baris.nonaktif:
        return False
    if saring == "belum_lembaga":
        return baris.lembaga is None
    if saring == "mandiri":  # filter lama
        return baris.asal == G.ASAL_MANDIRI
    if saring == "di_lembaga":  # filter lama
        return baris.lembaga is not None
    if saring == "jadwal_belum":
        return baris.jadwal in (None, COPY_TANPA_JADWAL)
    if saring == "pemakaian_turun":
        return baris.sinyal == heat.SINYAL_TURUN
    return True


def _siap(kon, akun_mentah: Iterable[Mapping], mentah, *, path_admin, kini: str):
    """Bahan bersama daftar/detail: akun les, peta lembaga, siswa, penempatan, pemakaian, jadwal, WA."""
    akun_mentah = list(akun_mentah)
    peta_lembaga = _peta_lembaga(kon)
    les, jumlah_lama = _calon(akun_mentah, mentah, peta_lembaga)
    siswa = _siswa_semua(kon)
    pemilik_anak = _per_pemilik(siswa)
    penempatan = _penempatan(path_admin)
    nama = [akun.get("pengguna") or "" for akun in les]
    peta_pemakaian, gagal_pemakaian = _peta_pemakaian(kon, nama)
    teks_jadwal, menunggu, jadwal_tersedia = _peta_jadwal()
    wa_map = _peta_wa(kon)
    try:
        kelas_map = guru_kelas.rentang_semua()
    except _GALAT_BACA:
        kelas_map = {}
    mandiri = admin_antrean_guru.id_guru_mandiri(mentah)
    aktivitas = _aktivitas_pemilik(kon)
    terakhir, gagal_terakhir = _peta_terakhir(path_admin, kini)
    return {
        "jenis": _jumlah_jenis(penempatan),
        "akun_mentah": akun_mentah,
        "peta_lembaga": peta_lembaga,
        "les": les,
        "jumlah_lama": jumlah_lama,
        "siswa": siswa,
        "pemilik_anak": pemilik_anak,
        "penempatan": penempatan,
        "peta_pemakaian": peta_pemakaian,
        "gagal_pemakaian": gagal_pemakaian,
        "teks_jadwal": teks_jadwal,
        "menunggu": menunggu,
        "jadwal_tersedia": jadwal_tersedia,
        "wa_map": wa_map,
        "kelas_map": kelas_map,
        "mandiri": mandiri,
        "aktivitas": aktivitas,
        "terakhir": terakhir,
        "gagal_terakhir": gagal_terakhir,
    }


def baca_daftar(
    kon,
    akun_mentah: Iterable[Mapping],
    mentah,
    *,
    path_admin,
    saring: str = "semua",
    sekarang=None,
) -> HalamanGuru:
    """Daftar guru les beserta jumlah per chip. Filter tak dikenal = ``InputQueryTidakSah`` (404 lama)."""
    if saring not in FILTER and saring not in FILTER_LAMA:
        raise Q.InputQueryTidakSah("filter guru tidak sah")
    bahan = _siap(kon, akun_mentah, mentah, path_admin=path_admin, kini=_kini_baku(sekarang))
    baris = []
    for akun in bahan["les"]:
        baris.append(_baris(
            akun, bahan["peta_lembaga"], bahan["teks_jadwal"], bahan["menunggu"],
            bahan["peta_pemakaian"], bahan["pemilik_anak"], bahan["siswa"], bahan["penempatan"],
            bahan["wa_map"], bahan["mandiri"], bahan["kelas_map"], bahan["aktivitas"], bahan["terakhir"],
            jenis=bahan["jenis"],
        ))
    baris.sort(key=lambda g: (g.pengguna.casefold(), g.pengguna, g.id_akun))
    jumlah = []
    for kode in FILTER:
        if kode == "jadwal_belum" and not bahan["jadwal_tersedia"]:
            continue
        jumlah.append((kode, sum(1 for g in baris if _cocok(g, kode))))
    tampil = [g for g in baris if _cocok(g, saring)]
    bintang = admin_guru_bintang.ringkas(
        kon, [(g.id_akun, g.pengguna, g.nonaktif) for g in baris], _kini_baku(sekarang), path_admin=path_admin)
    return HalamanGuru(
        tuple(tampil), saring, tuple(jumlah), len(tampil), bahan["jumlah_lama"],
        bahan["jadwal_tersedia"], bahan["gagal_pemakaian"], bintang, bahan["gagal_terakhir"],
    )


def _ruang_kelas(id_akun: str) -> Optional[str]:
    try:
        return ruang_guru.tautan_guru(id_akun)
    except _GALAT_BACA:
        return None


BATAS_RIWAYAT_TETAP = 50  # usulan jadwal tetap terbaru yang dibaca untuk Riwayat guru


def _teks_blok(blok: str) -> Optional[str]:
    try:
        return tetap_pages.ringkas_blok(blok)
    except (ValueError, KeyError):
        return None


def _epoch_baku_utc(baku: str) -> Optional[int]:
    """Waktu baku UTC naif (jadwal tetap) sebagai epoch detik; tak sah = None."""
    try:
        return int(datetime.fromisoformat(baku).replace(tzinfo=timezone.utc).timestamp())
    except (TypeError, ValueError):
        return None


def _entri_tetap(baris: Mapping) -> Optional[Mapping]:
    """Satu usulan jadwal tetap sebagai entri Riwayat bila sudah disetujui dan teksnya sah; selain itu None."""
    if baris.get("putusan") != "setuju":
        return None
    pada = _epoch_baku_utc(baris.get("diputus") or "")
    teks = _teks_blok(baris.get("blok") or "")
    if pada is None or not teks:
        return None
    return {"pada": pada, "judul": "Jadwal tetap disetujui", "isi": teks,
            "oleh": baris.get("diputus_oleh") or ""}


def _riwayat_tetap(id_akun: str) -> List[Mapping]:
    """Jadwal tetap yang disetujui (baca saja); galat baca = tanpa entri."""
    try:
        rincian = tetap.riwayat(id_akun, batas=BATAS_RIWAYAT_TETAP)
    except (tetap.GalatTetap,) + _GALAT_BACA:
        return []
    return [entri for entri in (_entri_tetap(baris) for baris in rincian) if entri]


def _riwayat_lembaga(kon, pengguna: str, peta_lembaga: Mapping) -> List[Mapping]:
    """Tanggal masuk lembaga sebagai anggota (baca saja); pemilik lembaga tidak punya tanggal anggota."""
    try:
        dibuat = lembaga_baca.tanggal_anggota(kon).get(pengguna)
    except sqlite3.Error:
        return []
    waktu = L.waktu(dibuat) if dibuat else None  # anggota_lembaga.dibuat = WIB naif (DEFAULT datetime +7 hours)
    if waktu is None:
        return []
    nama_lembaga = peta_lembaga.get(pengguna, ("", ""))[0]
    judul = "Masuk lembaga %s" % nama_lembaga if nama_lembaga else "Masuk lembaga"
    return [{"pada": int(waktu.timestamp()), "judul": judul, "isi": "", "oleh": ""}]


def _riwayat_tambahan(kon, guru: G.GuruRingkas, peta_lembaga: Mapping) -> Tuple[Mapping, ...]:
    """Entri Riwayat di luar jurnal status: jadwal tetap yang disetujui dan tanggal masuk lembaga."""
    return tuple(_riwayat_tetap(guru.id_akun)) + tuple(_riwayat_lembaga(kon, guru.pengguna, peta_lembaga))


def _jurnal(id_akun: str) -> Tuple[Tuple[guru_status_jurnal.EntriJurnal, ...], bool]:
    try:
        return tuple(guru_status_jurnal.daftar(id_akun=id_akun).item), False
    except (guru_status_jurnal.GalatJurnal, ValueError):
        return (), True


def _kini_baku(sekarang) -> str:
    """Waktu baku UTC naif untuk hitungan honor; nilai tak terbaca = sekarang UTC."""
    if type(sekarang) is str and len(sekarang) >= 19:
        return sekarang[:19]
    if isinstance(sekarang, datetime):
        nilai = sekarang
        if nilai.tzinfo is not None:
            nilai = nilai.astimezone(timezone.utc).replace(tzinfo=None)
        return nilai.strftime("%Y-%m-%dT%H:%M:%S")
    return datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%S")


def _honor(id_akun: str, sekarang) -> Tuple[bool, Optional[Mapping], Tuple[Mapping, ...], Optional[Mapping]]:
    """(sakelar hidup, rekap periode berjalan, riwayat bayar, rekening penuh). Tanpa angka baru."""
    if not honor_dasar.aktif():
        return False, None, (), None
    try:
        rekening = honor_dasar.ambil_rekening(id_akun)
        periode = honor_hitung.periode_kini(_kini_baku(sekarang))
        with jadwal_store.buka(admin_store.BAWAAN) as kon_j, kelas_store.buka(admin_store.BAWAAN) as kon_k:
            rekap = honor_hitung.hitung_guru(kon_j, kon_k, id_akun, periode)
        riwayat = tuple(honor_dasar.riwayat_bayar_guru(id_akun))
    except _GALAT_BACA + (honor_dasar.GalatHonor,):
        return True, None, (), None
    return True, rekap, riwayat, rekening


def baca_detail(
    kon,
    guru: G.GuruRingkas,
    akun_mentah: Iterable[Mapping],
    mentah,
    *,
    path_admin,
    sekarang,
) -> DetailGuru:
    """Detail satu guru: baris daftar, anak yang dipegang, jadwal tetap, kelas, pemakaian, honor, jurnal."""
    bahan = _siap(kon, akun_mentah, mentah, path_admin=path_admin, kini=_kini_baku(sekarang))
    akun = next((a for a in bahan["akun_mentah"] if a.get("id_akun") == guru.id_akun), None)
    if akun is None:  # akun hilang di antara dua bacaan: pakai proyeksi lama
        baris = BarisGuru(
            guru.id_akun, guru.pengguna, guru.asal, guru.lembaga, guru.peran_lembaga, None,
            guru.jumlah_siswa, None, False, None, guru.aktivitas_terakhir, guru.nonaktif,
            guru.nonaktif_oleh, guru.nonaktif_pada, guru.wa,
        )
        ids: Tuple[int, ...] = ()
    else:
        baris = _baris(
            akun, bahan["peta_lembaga"], bahan["teks_jadwal"], bahan["menunggu"],
            bahan["peta_pemakaian"], bahan["pemilik_anak"], bahan["siswa"], bahan["penempatan"],
            bahan["wa_map"], bahan["mandiri"], bahan["kelas_map"], bahan["aktivitas"], bahan["terakhir"],
            jenis=bahan["jenis"],
        )
        ids = _id_dipegang(akun, bahan["siswa"], bahan["penempatan"], bahan["pemilik_anak"])
    placement = bahan["penempatan"].get(guru.id_akun, {})
    anak = tuple(
        AnakGuru(siswa_id, bahan["siswa"][siswa_id][0], bahan["siswa"][siswa_id][1],
                 _nama_paket(placement.get(siswa_id)))
        for siswa_id in ids[:BATAS_ANAK_DETAIL]
    )
    pemakaian = bahan["peta_pemakaian"].get(baris.pengguna)
    jurnal, gagal_jurnal = _jurnal(guru.id_akun)
    honor_aktif, honor, riwayat, rekening = _honor(guru.id_akun, sekarang)
    return DetailGuru(
        guru=guru,
        baris=baris,
        anak=anak,
        total_anak=len(ids),
        pemakaian=pemakaian,
        sinyal=_sinyal(pemakaian),
        jadwal=bahan["teks_jadwal"].get(guru.id_akun),
        jadwal_menunggu=guru.id_akun in bahan["menunggu"],
        jadwal_tersedia=bahan["jadwal_tersedia"],
        kelas=bahan["kelas_map"].get(guru.id_akun),
        kelas_tersedia=bahan["jadwal_tersedia"],
        honor_aktif=honor_aktif,
        honor=honor,
        honor_riwayat=riwayat,
        rekening=rekening,
        jurnal=jurnal,
        gagal_jurnal=gagal_jurnal,
        ruang_kelas=_ruang_kelas(guru.id_akun),
        pekan=guru_pekan.baca(guru.id_akun, _kini_baku(sekarang)),
        riwayat_tambahan=_riwayat_tambahan(kon, guru, bahan["peta_lembaga"]),
    )

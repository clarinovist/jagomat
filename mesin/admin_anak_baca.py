"""Pembaca baca-saja halaman "Anak & orang tua" (P11): daftar anak, akun lama, dan detail anak.

Entitas utama adalah anak, bukan akun orang tua: kontak WhatsApp orang tua dibaca dari
``kontak_akun`` milik **akun murid aktif** anak (aturan sama dengan ``wa_antrean._akun_anak``), bukan
dari akun pemiliknya — untuk pendaftar publik pemilik bisa koordinator lembaga. Nomor hanya
dikembalikan mentah ke renderer untuk disamarkan; modul ini tidak menulis apa pun.

Semua kueri baru di sini adalah SELECT:

- identitas anak, sesi, dan kelas sekolah dari DB belajar (koneksi pemanggil),
- paket dan tagihan dari ledger Paket Belajar (``kelas_store``) bila sudah terpasang,
- guru/kelompok terakhir dari ``jadwal_penempatan`` bila tabel jadwal sudah terpasang,
- tautan orang tua aktif dari ``tautan_ortu`` (tanpa kunci server, tanpa membuat berkas),
- akun orang tua lama = akun peran guru yang tidak terikat lembaga dan bukan guru daftar sendiri
  (``admin_antrean_guru.id_guru_mandiri``). Tidak ada definisi baru.

Bila salah satu sumber tidak terbaca, halaman tetap tampil dan bendera ``gagal_*`` membuat renderer
menulis peringatan; daftar tidak pernah diam-diam dianggap kosong.
"""
from __future__ import annotations

import logging
import math
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Dict, Iterable, Mapping, Optional, Sequence, Tuple

import admin_anak_belajar as AB
import admin_anak_perangkat as AP
import admin_antrean_guru
import admin_queries as Q
import admin_store
import guru_murid_baca
import guru_status
import kelas_masa as km
import kelas_status as ks
import kelas_store
import kontak_akun
import kontak_nama
import kode_murid
import lembaga_store
import paket_belajar_katalog as katalog
import pin_orang_tua_store as pin_store
import students
import tautan_ortu_dasar as tautan

BATAS_BARIS = 10
BATAS_BILL = 25
BATAS_SESI_RINGKAS = 5
BATAS_IN = 400
FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
ZONA_WIB = timezone(timedelta(hours=7))
HARI_PENGINGAT = 7
PANJANG_DIGIT_WA = 4  # cari tepat sepanjang ini (digit) = 4 digit akhir WA orang tua

FILTER = ("semua", "paket_aktif", "habis_7", "belum_lunas", "tanpa_paket", "tautan_belum", "akun_lama")
LABEL_FILTER = {
    "semua": "Semua",
    "paket_aktif": "Paket aktif",
    "habis_7": "Habis \u2264 7 hari",
    "belum_lunas": "Belum lunas",
    "tanpa_paket": "Tanpa paket",
    "tautan_belum": "Tautan orang tua belum ada",
    "akun_lama": "Akun lama",
}
PAKET_AKTIF = "aktif"
PAKET_SEGERA = "segera"
PAKET_BELUM_LUNAS = "belum_lunas"
PAKET_TANPA = "tanpa"
LABEL_STATUS_TAGIHAN = {
    "aktif": "Lunas",
    "menunggu": "Menunggu pembayaran",
    "belum_bayar": "Belum lunas",
    "ditolak": "Perlu unggah ulang",
    "kedaluwarsa": "Kedaluwarsa",
    "dibatalkan": "Dibatalkan",
}
_GALAT_BACA = (admin_store.StoreBelumSiap, sqlite3.Error, OSError, ValueError)


@dataclass(frozen=True)
class BarisAnak:
    id: int
    nama: str
    kode: Optional[str]
    kelas_sekolah: Optional[int]
    tingkat: str
    pemilik: str
    jumlah_sesi: int
    status_paket: str
    paket_kode: Optional[str]
    paket_nama: Optional[str]
    paket_berakhir: Optional[str]
    sisa_hari: Optional[int]
    guru: Optional[str]
    wa: Optional[str]
    tautan_dibuat: Optional[str]
    status_lama: Tuple[str, ...] = ()
    login: Optional[str] = None
    nama_ortu: Optional[str] = None
    aktivitas: Optional[str] = None  # sesi terakhir anak (waktu naif); None = belum ada sesi


@dataclass(frozen=True)
class AkunLamaBaris:
    id_akun: str
    alias: str
    jumlah_anak: int
    dibuat: Optional[int]
    aktivitas: Optional[str] = None  # sesi terakhir anak-anaknya (waktu naif); None = belum ada sesi


@dataclass(frozen=True)
class HalamanAnak:
    item: Tuple[BarisAnak, ...]
    total: int
    halaman: int
    per_halaman: int
    jumlah_halaman: int
    cari: str
    filter: str
    jumlah_filter: Tuple[Tuple[str, int], ...]
    akun_lama: Tuple[AkunLamaBaris, ...]
    akun_lama_total: int
    akun_lama_halaman: int
    akun_lama_jumlah_halaman: int
    status_lama: str = ""
    gagal_paket: bool = False
    gagal_tautan: bool = False
    gagal_daftar: bool = False


@dataclass(frozen=True)
class TagihanAnak:
    order_id: str
    paket_nama: str
    status: str
    nominal: Optional[int]
    dibuat: str
    kedaluwarsa: str


@dataclass(frozen=True)
class DetailAnak:
    anak: Q.SiswaRingkas
    kode: Optional[str]
    sesi: Tuple[Q.SesiRingkas, ...]
    masa: Tuple[km.MasaPaket, ...]
    tagihan: Tuple[TagihanAnak, ...]
    guru: Optional[str]
    wa: Optional[str]
    tautan_dibuat: Optional[str]
    status_paket: str
    paket_nama: Optional[str]
    paket_berakhir: Optional[str]
    sisa_hari: Optional[int]
    gagal_paket: bool = False
    gagal_tautan: bool = False
    pin_terpasang: Optional[bool] = None  # None = status PIN tirai tidak terbaca
    pin_dihapus_terakhir: Optional[str] = None  # `dibuat` (UTC) jejak hapus admin terakhir
    belajar: Optional[AB.RingkasanBelajar] = None  # tab Belajar (P9-4); None = tidak dibaca (tab lain tidak memakainya)
    nama_ortu: Optional[str] = None  # admin saja; None = belum diisi
    perangkat: Optional[AP.RingkasPerangkat] = None  # tab Login; None = akun murid tidak ada
    guru_id: Optional[str] = None  # id_akun guru pengampu (tautan ke detail guru); None = bukan akun guru


def _bagian(nilai: Iterable) -> Iterable[list]:
    daftar = list(nilai)
    for awal in range(0, len(daftar), BATAS_IN):
        yield daftar[awal:awal + BATAS_IN]


def _tanda(potong: Sequence) -> str:
    return ",".join("?" * len(potong))


def _ke_datetime(baku: str) -> Optional[datetime]:
    try:
        return datetime.strptime(baku, FORMAT_WAKTU)
    except (TypeError, ValueError):
        return None


def _kini_baku(sekarang) -> str:
    """Waktu baku UTC naif yang sama dengan ledger Paket Belajar (naif = UTC)."""
    if isinstance(sekarang, datetime):
        nilai = sekarang
        if nilai.tzinfo is not None:
            nilai = nilai.astimezone(timezone.utc).replace(tzinfo=None)
        return nilai.strftime(FORMAT_WAKTU)
    if type(sekarang) in (int, float):
        return datetime.fromtimestamp(sekarang, timezone.utc).replace(tzinfo=None).strftime(FORMAT_WAKTU)
    if type(sekarang) is str and sekarang:
        nilai = _ke_datetime(sekarang[:19])
        if nilai is not None:
            return nilai.strftime(FORMAT_WAKTU)
    return datetime.now(timezone.utc).replace(tzinfo=None).strftime(FORMAT_WAKTU)


def _sisa_hari(berakhir: str, kini: str) -> int:
    akhir, sekarang = _ke_datetime(berakhir), _ke_datetime(kini)
    if akhir is None or sekarang is None:
        return 0
    selisih = (akhir - sekarang).total_seconds()
    return 0 if selisih <= 0 else max(1, int(math.ceil(selisih / 86400.0)))


def _nama_paket(kode: str) -> str:
    try:
        return katalog.ambil(kode).nama
    except ValueError:
        return kode


def _peta_kontak(kon, akun_ids: Iterable[str]) -> Dict[str, str]:
    """{id_akun: nomor WhatsApp} dari kontak_akun; tabel/berkas tidak ada = kosong."""
    ids = sorted({str(a) for a in akun_ids if type(a) is str and a})
    if not ids:
        return {}
    try:
        if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kontak_akun'").fetchone() is None:
            return {}
    except sqlite3.Error:
        return {}
    hasil = {}
    for id_akun in ids:
        try:
            baris = kontak_akun.ambil(kon, id_akun)
        except (ValueError, sqlite3.Error):
            continue
        if baris and type(baris.get("wa")) is str and baris["wa"]:
            hasil[id_akun] = baris["wa"]
    return hasil


def _peta_nama(kon, akun_ids: Iterable[str]) -> Dict[str, str]:
    """{id_akun: nama orang tua} dari kontak_nama (admin saja); tabel/berkas tidak ada = kosong."""
    hasil = {}
    for id_akun in sorted({str(a) for a in akun_ids if type(a) is str and a}):
        try:
            nama = kontak_nama.ambil(kon, id_akun)
        except (ValueError, sqlite3.Error):
            continue
        if nama:
            hasil[id_akun] = nama
    return hasil


def _peta_akun(konteks: Q.KonteksAdmin) -> Dict[str, Q.AkunPublik]:
    return {akun.pengguna: akun for akun in konteks.akun}


def _identitas_anak(kon, konteks: Q.KonteksAdmin) -> Tuple[list, Dict[int, Tuple[str, ...]]]:
    """Baris identitas semua anak + kondisi lama per id (untuk URL ``?status=`` warisan)."""
    kondisi = {identitas.id: status for identitas, status in Q.status_per_siswa(konteks)}
    baris = kon.execute(
        """SELECT w.id,w.nama,w.tingkat,w.pemilik,
                  COUNT(s.id) AS jumlah_sesi,
                  MAX(COALESCE(s.selesai,s.mulai,s.dibuat,s.tanggal)) AS aktivitas,
                  p.kelas_sekolah
           FROM siswa w LEFT JOIN sesi s ON s.siswa_id=w.id
           LEFT JOIN profil_belajar p ON p.siswa_id=w.id
           GROUP BY w.id,w.nama,w.tingkat,w.pemilik
           ORDER BY lower(w.nama),w.nama,w.id"""
    ).fetchall()
    return [dict(item) for item in baris], kondisi


def _kode_semua(kon, siswa_ids: Sequence[int]) -> Dict[int, str]:
    try:
        return dict(kode_murid.ambil_banyak(kon, list(siswa_ids)))
    except sqlite3.Error:
        return {}


def _order_semua(kon_admin, siswa_ids: Sequence[int], kini: str) -> Tuple[Dict[int, list], bool]:
    """{siswa_id: [order...]} untuk semua anak; galat baca = ({}, True)."""
    ids = sorted({int(i) for i in siswa_ids})
    if not ids:
        return {}, False
    hasil: Dict[int, list] = {i: [] for i in ids}
    try:
        batal = {}
        try:
            for item in kon_admin.execute("SELECT order_id, aksi FROM tagihan_catatan ORDER BY id"):
                batal[item["order_id"]] = item["aksi"]
        except sqlite3.OperationalError:
            batal = {}
        for potong in _bagian(ids):
            for item in kon_admin.execute(
                "SELECT o.rowid AS urut,o.id,o.akun_id,o.siswa_id,o.paket,o.dibuat,o.kedaluwarsa,"
                "a.berakhir,a.mulai,"
                "EXISTS(SELECT 1 FROM kelas_verifikasi v WHERE v.order_id=o.id AND v.keputusan='setuju') AS lunas "
                "FROM kelas_order o LEFT JOIN kelas_akses a ON a.order_id=o.id "
                "WHERE o.siswa_id IN (%s) ORDER BY o.rowid" % _tanda(potong), potong,
            ):
                data = dict(item)
                data["batal"] = data["id"] in batal and batal[data["id"]] == "batal"
                data["terbuka"] = bool(
                    not data["lunas"] and not data["batal"] and data["kedaluwarsa"] > kini
                )
                hasil[int(data["siswa_id"])].append(data)
    except _GALAT_BACA:
        return {}, True
    return hasil, False


def _ringkas_paket(orders: Sequence[Mapping], kini: str) -> dict:
    """Status paket satu anak: belum lunas > aktif/segera > tanpa."""
    if not orders:
        return {"status": PAKET_TANPA, "kode": None, "nama": None, "berakhir": None, "sisa": None}
    aktif = [o for o in orders if o["berakhir"] and o["mulai"] and o["mulai"] <= kini <= o["berakhir"]]
    if aktif:
        terbaru = max(aktif, key=lambda o: o["berakhir"])
        sisa = _sisa_hari(terbaru["berakhir"], kini)
        return {"status": PAKET_SEGERA if 0 <= sisa <= HARI_PENGINGAT else PAKET_AKTIF,
                "kode": terbaru["paket"], "nama": _nama_paket(terbaru["paket"]),
                "berakhir": terbaru["berakhir"], "sisa": sisa}
    terbuka = [o for o in orders if o["terbuka"]]
    if terbuka:
        terbaru = max(terbuka, key=lambda o: o["urut"])
        return {"status": PAKET_BELUM_LUNAS, "kode": terbaru["paket"],
                "nama": _nama_paket(terbaru["paket"]), "berakhir": None, "sisa": None}
    terakhir = max(orders, key=lambda o: o["urut"])
    return {"status": PAKET_TANPA, "kode": terakhir["paket"], "nama": _nama_paket(terakhir["paket"]),
            "berakhir": terakhir["berakhir"], "sisa": None}


def _guru_ref_semua(kon_admin, siswa_ids: Sequence[int], akun_mentah: Iterable[Mapping]) -> Dict[int, Tuple[str, Optional[str]]]:
    """{siswa_id: (label guru/kelompok, id_akun guru bila akunnya ada)} dari penempatan terakhir; tabel jadwal tidak ada = kosong.

    Private memakai guru pemegang SEKARANG (sesudah ganti guru); riwayat ganti guru tak terbaca = anak itu tanpa label guru.
    """
    ids = sorted({int(i) for i in siswa_ids})
    if not ids:
        return {}
    nama_guru = {
        a.get("id_akun"): (a.get("pengguna") or "")
        for a in akun_mentah
        if a.get("peran", guru_status.PERAN_GURU) == guru_status.PERAN_GURU and a.get("id_akun")
    }
    hasil: Dict[int, Tuple[str, Optional[str]]] = {}
    try:
        ganti = guru_murid_baca.guru_ganti_per_order(kon_admin)
        for potong in _bagian(ids):
            for item in kon_admin.execute(
                "SELECT o.siswa_id,p.order_id,p.guru_id,p.kelompok_id,p.dibuat,k.nama AS nama_kelompok "
                "FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id "
                "LEFT JOIN jadwal_kelompok k ON k.id=p.kelompok_id "
                "WHERE o.siswa_id IN (%s) ORDER BY p.dibuat,p.order_id" % _tanda(potong), potong,
            ):
                if item["kelompok_id"]:
                    hasil[int(item["siswa_id"])] = ("Mini: %s" % (item["nama_kelompok"] or "kelompok"), None)
                elif ganti is None:
                    hasil.pop(int(item["siswa_id"]), None)
                else:
                    guru_id = ganti.get(item["order_id"], item["guru_id"])
                    nama = nama_guru.get(guru_id) or ""
                    hasil[int(item["siswa_id"])] = (nama or "Guru tidak aktif", guru_id if nama else None)
    except sqlite3.Error:
        return {}
    return hasil


def _guru_semua(kon_admin, siswa_ids: Sequence[int], akun_mentah: Iterable[Mapping]) -> Dict[int, str]:
    """{siswa_id: label guru/kelompok} (lihat `_guru_ref_semua`)."""
    return {sid: label for sid, (label, _guru_id) in _guru_ref_semua(kon_admin, siswa_ids, akun_mentah).items()}


def _tautan_semua(siswa_ids: Sequence[int]) -> Tuple[Dict[int, str], bool]:
    try:
        return dict(tautan.tautan_aktif_banyak(siswa_ids)), False
    except (sqlite3.Error, OSError, ValueError):
        return {}, True


def _dibuat_akun(mentah) -> Dict[str, int]:
    """{id_akun: epoch dibuat} dari receipt pendaftaran publik, bila ada."""
    if not isinstance(mentah, Mapping):
        return {}
    receipts = mentah.get("operasi_registrasi")
    if not isinstance(receipts, Mapping):
        return {}
    hasil = {}
    for r in receipts.values():
        if not isinstance(r, Mapping):
            continue
        if r.get("hasil_kode") != admin_antrean_guru.KODE_GURU:
            continue
        if type(r.get("hasil_id")) is not str or type(r.get("dibuat")) is not int:
            continue
        hasil.setdefault(r["hasil_id"], r["dibuat"])
    return hasil


def _akun_lama(kon, konteks: Q.KonteksAdmin, akun_mentah: Iterable[Mapping], mentah,
                aktivitas: Optional[Mapping[str, str]] = None) -> Tuple[AkunLamaBaris, ...]:
    """Akun peran guru tanpa lembaga dan bukan guru daftar sendiri (definisi brief P11)."""
    mandiri = admin_antrean_guru.id_guru_mandiri(mentah)
    try:
        terikat = lembaga_store.guru_terikat(kon)
    except sqlite3.Error:
        terikat = frozenset()
    jumlah = {}
    for item in konteks.siswa:
        jumlah[item.pemilik] = jumlah.get(item.pemilik, 0) + 1
    dibuat = _dibuat_akun(mentah)
    hasil = []
    for akun in akun_mentah:
        if akun.get("peran") != guru_status.PERAN_GURU or not akun.get("id_akun"):
            continue
        pengguna = akun.get("pengguna") or ""
        if akun["id_akun"] in mandiri or pengguna in terikat:
            continue
        if pengguna.startswith(guru_status.AWALAN_TOMBSTONE):
            continue
        hasil.append(AkunLamaBaris(akun["id_akun"], pengguna, jumlah.get(pengguna, 0), dibuat.get(akun["id_akun"]),
                                   (aktivitas or {}).get(pengguna)))
    hasil.sort(key=lambda item: (item.alias.casefold(), item.alias))
    return tuple(hasil)


def _wa_empat_digit(cari: str) -> bool:
    """True bila `cari` tepat empat digit ASCII (bentuk pencarian 4 digit akhir WA orang tua)."""
    return len(cari) == PANJANG_DIGIT_WA and cari.isascii() and cari.isdigit()


def _siswa_cocok_wa(kon, siswa_ids: Sequence[int], akun_mentah: Iterable[Mapping], cari: str) -> frozenset:
    """Anak yang nomor WA akun murid aktifnya berakhiran `cari`; kosong bila `cari` bukan 4 digit.

    Sumber = akun murid anak (bukan pemilik). Nomor tidak keluar dari fungsi ini: hanya id anak yang cocok.
    """
    if not _wa_empat_digit(cari):
        return frozenset()
    murid = students.id_akun_murid_banyak(kon, siswa_ids, akun=akun_mentah)
    wa = _peta_kontak(kon, murid.values())
    return frozenset(sid for sid, akun in murid.items()
                     if "".join(c for c in wa.get(akun, "") if c.isdigit()).endswith(cari))


def _aktivitas_per_pemilik(identitas: Sequence[Mapping]) -> Dict[str, str]:
    """{pemilik: aktivitas terakhir anak-anaknya}; anak tanpa sesi tidak menambah entri."""
    hasil: Dict[str, str] = {}
    for item in identitas:
        waktu = item.get("aktivitas")
        if not waktu:
            continue
        pemilik = item.get("pemilik") or ""
        if waktu > hasil.get(pemilik, ""):
            hasil[pemilik] = waktu
    return hasil


def _cocok_filter(item: BarisAnak, nama_filter: str) -> bool:
    if nama_filter == "paket_aktif":
        return item.status_paket in (PAKET_AKTIF, PAKET_SEGERA)
    if nama_filter == "habis_7":
        return item.status_paket == PAKET_SEGERA
    if nama_filter == "belum_lunas":
        return item.status_paket == PAKET_BELUM_LUNAS
    if nama_filter == "tanpa_paket":
        return item.status_paket == PAKET_TANPA
    if nama_filter == "tautan_belum":
        return item.tautan_dibuat is None
    return True


def _halaman(jumlah: int, halaman: int, per_halaman: int) -> Tuple[int, int]:
    total_halaman = max(1, int(math.ceil(jumlah / float(per_halaman))))
    return min(halaman, total_halaman), total_halaman


_log = logging.getLogger(__name__)


def _halaman_gagal(*, per_halaman: int, cari: str, filter: str, status_lama: str) -> HalamanAnak:
    """Daftar yang tidak terbaca: kosong dan ditandai gagal, supaya halaman tidak menyamar sebagai "belum ada anak"."""
    return HalamanAnak(
        item=(), total=0, halaman=1, per_halaman=per_halaman, jumlah_halaman=1, cari=cari, filter=filter,
        jumlah_filter=(), akun_lama=(), akun_lama_total=0, akun_lama_halaman=1, akun_lama_jumlah_halaman=1,
        status_lama=status_lama, gagal_daftar=True,
    )


def baca_daftar(
    kon,
    konteks: Q.KonteksAdmin,
    akun_mentah: Iterable[Mapping],
    mentah,
    *,
    path_admin,
    filter: str = "semua",
    cari: str = "",
    status_lama: str = "semua",
    halaman: int = 1,
    per_halaman: int = BATAS_BARIS,
    sekarang=None,
) -> HalamanAnak:
    """Daftar anak (dan halaman akun lama) baca-saja. Filter/pencarian tidak sah = InputQueryTidakSah."""
    if filter not in FILTER:
        raise Q.InputQueryTidakSah("filter anak tidak sah")
    if status_lama not in Q.STATUS_FILTER_SISWA and status_lama not in Q.STATUS_SISWA:
        raise Q.InputQueryTidakSah("filter status siswa tidak sah")
    cari = Q._cari(cari)
    halaman, per_halaman = Q._paginasi(halaman, per_halaman)
    kini = _kini_baku(sekarang)
    mentah_akun = list(akun_mentah)
    try:
        identitas, kondisi = _identitas_anak(kon, konteks)
    except _GALAT_BACA as galat:
        _log.warning("Anak: daftar tidak terbaca (%s)", type(galat).__name__)
        return _halaman_gagal(per_halaman=per_halaman, cari=cari, filter=filter, status_lama=status_lama)
    siswa_ids = [int(item["id"]) for item in identitas]

    gagal_paket = False
    orders: Dict[int, list] = {}
    try:
        with kelas_store.buka(path_admin) as kon_admin:
            orders, gagal_paket = _order_semua(kon_admin, siswa_ids, kini)
            guru = _guru_semua(kon_admin, siswa_ids, mentah_akun)
    except _GALAT_BACA:
        gagal_paket, guru = True, {}

    tautan_peta, gagal_tautan = _tautan_semua(siswa_ids)
    login_peta = {
        akun["siswa_id"]: akun.get("pengguna")
        for akun in mentah_akun
        if akun.get("peran") == "murid" and type(akun.get("siswa_id")) is int
    }
    kode_peta = _kode_semua(kon, siswa_ids)

    baris = []
    for item in identitas:
        siswa_id = int(item["id"])
        paket = _ringkas_paket(orders.get(siswa_id, ()), kini)
        baris.append(BarisAnak(
            siswa_id,
            item["nama"],
            kode_peta.get(siswa_id),
            item["kelas_sekolah"],
            item["tingkat"],
            item["pemilik"] or "",
            int(item["jumlah_sesi"] or 0),
            paket["status"],
            paket["kode"],
            paket["nama"],
            paket["berakhir"],
            paket["sisa"],
            guru.get(siswa_id),
            None,
            tautan_peta.get(siswa_id),
            kondisi.get(siswa_id, ()),
            login_peta.get(siswa_id),
            aktivitas=item.get("aktivitas"),
        ))

    cocok_wa = _siswa_cocok_wa(kon, siswa_ids, mentah_akun, cari)
    populasi = baris
    if cari:
        jarum = cari.casefold()
        populasi = [
            item for item in populasi
            if item.id in cocok_wa or any(jarum in nilai.casefold()
                                          for nilai in (item.nama, item.pemilik, item.kode or "", item.login or ""))
        ]
    jumlah_filter = [("semua", len(populasi))]
    jumlah_filter.extend(
        (nama, sum(1 for item in populasi if _cocok_filter(item, nama)))
        for nama in FILTER[1:-1]
    )
    akun_lama = _akun_lama(kon, konteks, mentah_akun, mentah, _aktivitas_per_pemilik(identitas))
    if cari:
        akun_lama = tuple(item for item in akun_lama if cari.casefold() in item.alias.casefold())
    jumlah_filter.append(("akun_lama", len(akun_lama)))

    tampil = populasi
    if status_lama != "semua":
        tampil = [item for item in tampil if status_lama in item.status_lama]
    if filter != "akun_lama":
        tampil = [item for item in tampil if _cocok_filter(item, filter)]
    tampil.sort(key=lambda item: (item.nama.casefold(), item.nama, item.id))
    total = len(tampil)
    nomor, total_halaman = _halaman(total, halaman, per_halaman)
    awal = (nomor - 1) * per_halaman
    halaman_item = tuple(tampil[awal:awal + per_halaman])
    if halaman_item:
        # Kontak orang tua hanya untuk baris yang tampil: satu snapshot akun + satu bacaan
        # kontak per anak di halaman ini, bukan per seluruh populasi.
        murid_peta = students.id_akun_murid_banyak(kon, [item.id for item in halaman_item], akun=mentah_akun)
        wa_peta = _peta_kontak(kon, murid_peta.values())
        nama_peta = _peta_nama(kon, murid_peta.values())
        halaman_item = tuple(
            replace(item, wa=wa_peta.get(murid_peta.get(item.id, "")),
                    nama_ortu=nama_peta.get(murid_peta.get(item.id, "")))
            for item in halaman_item
        )
    akun_halaman, akun_total_halaman = _halaman(len(akun_lama), halaman, per_halaman)
    awal_akun = (akun_halaman - 1) * per_halaman
    akun_lama_total = len(akun_lama)
    akun_lama = akun_lama[awal_akun:awal_akun + per_halaman]
    return HalamanAnak(
        halaman_item,
        total,
        nomor,
        per_halaman,
        total_halaman,
        cari,
        filter,
        tuple(jumlah_filter),
        akun_lama,
        akun_lama_total,
        akun_halaman,
        akun_total_halaman,
        status_lama,
        gagal_paket,
        gagal_tautan,
    )


def _tagihan(kon_admin, siswa_id: int, kini: str) -> Tuple[TagihanAnak, ...]:
    hasil = []
    for order in kon_admin.execute(
        "SELECT o.id,o.paket,o.dibuat,o.kedaluwarsa,t.total_transfer "
        "FROM kelas_order o LEFT JOIN kelas_tagihan t ON t.order_id=o.id "
        "WHERE o.siswa_id=? ORDER BY o.rowid DESC LIMIT ?", (siswa_id, BATAS_BILL),
    ).fetchall():
        fakta = ks.fakta_order(kon_admin, order["id"])
        status = ks.status_dari(order, fakta, kini)
        hasil.append(TagihanAnak(
            order["id"], _nama_paket(order["paket"]), status,
            None if order["total_transfer"] is None else int(order["total_transfer"]),
            order["dibuat"], order["kedaluwarsa"],
        ))
    return tuple(hasil)


def _status_pin(kon, siswa_id: int) -> Tuple[Optional[bool], Optional[str]]:
    """(PIN tirai terpasang?, waktu hapus admin terakhir); (None, None) bila tidak terbaca."""
    try:
        jejak = pin_store.daftar_jejak(kon, siswa_id, batas=1)
        return pin_store.ada_pin(kon, siswa_id), (jejak[0][2] if jejak else None)
    except sqlite3.Error:
        return None, None


def _perangkat_akun(akun_mentah: Sequence[Mapping], id_akun: Optional[str]) -> Optional[AP.RingkasPerangkat]:
    """Perangkat aktif akun murid anak (baca-saja); tanpa akun murid = None."""
    akun = next((a for a in akun_mentah if id_akun and a.get("id_akun") == id_akun), None)
    return AP.baca(akun) if akun is not None else None


def baca_detail(
    kon,
    konteks: Q.KonteksAdmin,
    detail: Q.DetailSiswa,
    akun_mentah: Iterable[Mapping],
    *,
    path_admin,
    sekarang=None,
    tab_belajar: bool = False,
) -> DetailAnak:
    """Detail satu anak: masa paket (via ``kelas_masa``), tagihan, guru/kelompok, kontak, tautan.

    `tab_belajar` = tab "Belajar" dibuka: baru saat itu ringkasan Peta/kehadiran/tugas/Latihan Harian dibaca (P9-4)."""
    anak = detail.siswa
    akun_mentah = list(akun_mentah)
    kini = _kini_baku(sekarang)
    try:
        kode = kode_murid.ambil(kon, anak.id)
    except sqlite3.Error:
        kode = None
    akun = _peta_akun(konteks).get(anak.pemilik or "")
    akun_pembeli = None if akun is None else akun.id_akun
    akun_murid = students.id_akun_murid_banyak(kon, [anak.id], akun=list(akun_mentah)).get(anak.id)
    wa = _peta_kontak(kon, [akun_murid]).get(akun_murid) if akun_murid else None
    nama_ortu = _peta_nama(kon, [akun_murid]).get(akun_murid) if akun_murid else None
    tautan_peta, gagal_tautan = _tautan_semua([anak.id])
    tautan_dibuat = tautan_peta.get(anak.id)
    pin_terpasang, pin_dihapus_terakhir = _status_pin(kon, anak.id)
    perangkat = _perangkat_akun(akun_mentah, akun_murid)

    masa: Tuple[km.MasaPaket, ...] = ()
    tagihan: Tuple[TagihanAnak, ...] = ()
    guru = None
    guru_id = None
    belajar = None
    gagal_paket = False
    paket = {"status": PAKET_TANPA, "kode": None, "nama": None, "berakhir": None, "sisa": None}
    try:
        with kelas_store.buka(path_admin) as kon_admin:
            orders, gagal_paket = _order_semua(kon_admin, [anak.id], kini)
            paket = _ringkas_paket(orders.get(anak.id, ()), kini)
            guru, guru_id = _guru_ref_semua(kon_admin, [anak.id], akun_mentah).get(anak.id, (None, None))
            tagihan = _tagihan(kon_admin, anak.id, kini)
            if akun_pembeli:
                try:
                    masa = km.masa_paket_anak(kon_admin, akun_pembeli, anak.id, kini)
                except (ValueError, sqlite3.Error):
                    masa = ()
            if tab_belajar:
                belajar = AB.baca(kon, kon_admin, akun_pembeli, anak.id, kini)
    except _GALAT_BACA:
        gagal_paket = True
    if tab_belajar and belajar is None:  # ledger admin tak terbaca: kartu lain tetap dibaca, kehadiran jadi "tidak terbaca"
        belajar = AB.baca(kon, None, akun_pembeli, anak.id, kini)
    return DetailAnak(
        anak, kode, detail.sesi_terbaru, masa, tagihan, guru, wa, tautan_dibuat,
        paket["status"], paket["nama"], paket["berakhir"], paket["sisa"],
        gagal_paket, gagal_tautan, pin_terpasang, pin_dihapus_terakhir, belajar,
        nama_ortu=nama_ortu, perangkat=perangkat, guru_id=guru_id,
    )


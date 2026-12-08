"""Pembaca riwayat admin gabungan: delapan jurnal yang sudah ada, dibaca saja.

Sumbernya: ``operasi_admin`` (lewat pembaca riwayat yang aman), ``audit_sakelar``,
``harga_riwayat``, keputusan bukti pembayaran (transfer / Latihan Harian / Paket
Belajar), ``guru_status_jurnal``, ``tetap_putusan`` (jadwal tetap guru), audit batch
(``admin_batch_store``), dan riwayat operasi AI (``ai_admin_operations``).
Tiap sumber dibatasi ``BATAS_PER_SUMBER`` baris terbaru. Galat baca satu sumber
hanya membuat sumber itu dilewati dan namanya dicatat; halaman tetap 200.

Modul ini TIDAK menulis ke jurnal mana pun, tidak memakai kolom kontak, sandi,
token, atau nominal bukti per anak, dan tidak mengubah pembaca lama. Semua
waktu dikumpulkan sebagai epoch UTC, lalu diurutkan dan disaring di Python.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
import sqlite3
from typing import Callable, Mapping, Optional, Tuple
from urllib.parse import urlencode

import admin_labels as L
import admin_riwayat_pages as tampilan_riwayat
import admin_store
import database
import feature_switch
import guru_jadwal_tetap_dasar
import guru_status_jurnal
import harga
import nama_akun
import sakelar_registry

_log = logging.getLogger(__name__)

BATAS_PER_SUMBER = 200
PER_HALAMAN = 25
MAKS_PER_HALAMAN_BACA = 100  # batas per_halaman pembaca admin_store / ai_admin_operations
JENIS_STATUS_GURU = "Status guru"
JENIS = ("Akun", "Pembayaran", "Sakelar", "Harga", "Jadwal", JENIS_STATUS_GURU, "Batch", "AI")
# Tab lama `sumber=...` -> nilai Jenis yang setara. `batch` dan `guru` dengan `id` tetap detail (lihat alamat_lama).
SUMBER_LAMA = {"panel": "Akun", "batch": "Batch", "ai": "AI", "guru": JENIS_STATUS_GURU}
SUMBER_DETAIL = frozenset(("batch", "guru"))
KUNCI_LAMA_TANPA_SUMBER = ("aksi", "actor_id", "status", "mulai", "selesai")
LABEL_HARGA = {"private": "Private", "mini": "Mini Class", "peta": "Peta Kemampuan"}
LABEL_BUKTI = {
    "transfer_verifikasi": "Bukti transfer",
    "harian_verifikasi": "Bukti Latihan Harian",
    "kelas_verifikasi": "Bukti Paket Belajar",
}
WIB = L.WIB


class GalatSumber(Exception):
    """Sumber ditandai gagal dibaca supaya namanya tampil sebagai catatan kecil."""


@dataclass(frozen=True)
class EntriGabungan:
    """Satu baris ringkas: waktu epoch UTC, jenis, tindakan manusiawi, dan pelaku."""

    waktu: int
    jenis: str
    tindakan: str
    oleh: str
    oleh_id: str = ""   # nilai pelaku mentah (id akun) sebelum diganti nama; saringan Pengelola cocok ke keduanya
    order_id: str = ""  # hanya entri Pembayaran: kode tagihan untuk tautan ke halaman Tagihan (bukti bisa dibuka)


@dataclass(frozen=True)
class HasilBacaan:
    item: Tuple[EntriGabungan, ...]
    dilewati: Tuple[str, ...]


@dataclass(frozen=True)
class HasilGabungan:
    item: Tuple[EntriGabungan, ...]
    total: int
    halaman: int
    per_halaman: int
    jumlah_halaman: int
    dilewati: Tuple[str, ...] = ()
    hitung: Tuple[Tuple[str, int], ...] = ()
    pengelola: Tuple[str, ...] = ()  # pilihan saringan Pengelola (nama tampil), dari seluruh bacaan


def _epoch(nilai) -> int:
    """Waktu epoch UTC dari epoch maupun teks ISO (naif = UTC, seperti jurnal)."""
    if isinstance(nilai, (int, float)):
        return int(nilai)
    teks = str(nilai or "").strip()
    if not teks:
        raise ValueError("waktu riwayat kosong")
    try:
        detik = datetime.fromisoformat(teks.replace("Z", "+00:00"))
    except ValueError as galat:
        raise ValueError("waktu riwayat tidak sah") from galat
    if detik.tzinfo is None:
        detik = detik.replace(tzinfo=timezone.utc)
    return int(detik.timestamp())


def _rupiah(nilai: int) -> str:
    return "Rp" + format(int(nilai), ",").replace(",", ".")


def _halaman_berurutan(ambil: Callable[[int, int], Tuple[tuple, int]], batas: int) -> tuple:
    """Kumpulkan hingga `batas` entri dari pembaca berhalaman; `ambil(halaman, per_halaman)` -> (item, jumlah)."""
    hasil, halaman = [], 1
    while len(hasil) < batas:
        item, jumlah_halaman = ambil(halaman, min(MAKS_PER_HALAMAN_BACA, batas - len(hasil)))
        hasil.extend(item)
        if not item or halaman >= jumlah_halaman:
            break
        halaman += 1
    return tuple(hasil[:batas])


def _entri_akun(entri) -> EntriGabungan:
    aksi = tampilan_riwayat.LABEL_AKSI.get(
        entri.aksi, tampilan_riwayat.LABEL_AKSI_AI.get(entri.aksi, entri.aksi.replace("_", " ")))
    target = tampilan_riwayat.LABEL_TARGET.get(entri.jenis_target, entri.jenis_target.replace("_", " "))
    return EntriGabungan(int(entri.dibuat), "Akun", "%s pada %s" % (aksi, target), entri.actor_id)


def baca_akun(path_admin, batas: int) -> Tuple[EntriGabungan, ...]:
    """Jurnal tindakan akun/siswa lewat proyeksi aman ``admin_store``."""
    def _ambil(halaman: int, per_halaman: int):
        data = admin_store.daftar_riwayat(path_admin, halaman=halaman, per_halaman=per_halaman)
        return tuple(_entri_akun(entri) for entri in data.item), data.jumlah_halaman

    return _halaman_berurutan(_ambil, batas)


def _entri_batch(entri) -> EntriGabungan:
    aksi = tampilan_riwayat.LABEL_AKSI_BATCH.get(entri.aksi, entri.aksi.replace("_", " "))
    return EntriGabungan(
        _epoch(entri.dibuat), "Batch", "%s · %d item" % (aksi, entri.jumlah_total), entri.actor_id)


def baca_batch(path_admin, batas: int) -> Tuple[EntriGabungan, ...]:
    """Audit batch admin lewat pembaca durable yang ada (tanpa alias, sandi, atau isi draf)."""
    def _ambil(halaman: int, per_halaman: int):
        data = admin_store.daftar_batch_durable(path_admin, halaman=halaman, per_halaman=per_halaman)
        return tuple(_entri_batch(entri) for entri in data.item), data.jumlah_halaman

    return _halaman_berurutan(_ambil, batas)


def _entri_ai(entri) -> EntriGabungan:
    aksi = tampilan_riwayat.LABEL_AKSI_AI.get(entri.aksi, entri.aksi.replace("_", " "))
    return EntriGabungan(
        _epoch(entri.dibuat), "AI", "%s (%s)" % (aksi, L.label_status(entri.status)),
        entri.actor_id or "Tidak tercatat")


def baca_ai(batas: int) -> Tuple[EntriGabungan, ...]:
    """Riwayat operasi AI admin lewat pembaca yang ada; kolom kunci dan isi tes tidak dibaca."""
    import ai_service

    if not ai_service.path_store().exists():
        return ()  # belum pernah ada operasi AI: bukan galat, dan berkas tidak boleh dibuat di sini

    def _ambil(halaman: int, per_halaman: int):
        data = ai_service.riwayat_admin(halaman=halaman, per_halaman=per_halaman)
        return tuple(_entri_ai(entri) for entri in data.item), data.jumlah_halaman

    return _halaman_berurutan(_ambil, batas)


def _baca_sql_ro(tujuan: Path, sql: str, batas: int) -> tuple:
    """SELECT read-only pada SQLite yang sudah ada; tak pernah membuat berkas."""
    if not tujuan.exists():
        return ()
    with closing(sqlite3.connect(
            tujuan.resolve().as_uri() + "?mode=ro", uri=True, timeout=2.0)) as kon:
        kon.execute("PRAGMA query_only=ON")
        return kon.execute(sql, (batas,)).fetchall()


def baca_sakelar(batas: int) -> Tuple[EntriGabungan, ...]:
    """Audit perubahan sakelar fitur dari DB sakelar yang sudah ada."""
    baris = _baca_sql_ro(
        feature_switch._path_db(None),
        "SELECT nama, baru, actor_id, dibuat FROM audit_sakelar ORDER BY id DESC LIMIT ?", batas)
    hasil = []
    for nama, baru, oleh, dibuat in baris:
        try:
            label = sakelar_registry.info(nama).label
        except (KeyError, RuntimeError):
            label = nama
        keadaan = "dinyalakan" if int(baru) else "dimatikan"
        hasil.append(EntriGabungan(_epoch(dibuat), "Sakelar", '"%s" %s' % (label, keadaan), oleh))
    return tuple(hasil)


def baca_harga(path_admin, batas: int) -> Tuple[EntriGabungan, ...]:
    """Riwayat perubahan harga produk (skema belum terpasang = tanpa baris)."""
    with admin_store.buka_baca(path_admin) as kon:
        baris = harga.riwayat(kon, batas)
    hasil = []
    for entri in baris:
        lama = "nilai awal" if entri.lama is None else _rupiah(entri.lama)
        nama = LABEL_HARGA.get(entri.kode, entri.kode)
        tindakan = "Harga %s %s → %s" % (nama, lama, _rupiah(entri.baru))
        hasil.append(EntriGabungan(_epoch(entri.waktu), "Harga", tindakan, entri.oleh))
    return tuple(hasil)


def baca_bukti(path_admin, batas: int) -> Tuple[EntriGabungan, ...]:
    """Keputusan admin atas bukti pembayaran: transfer, Latihan Harian, dan Paket Belajar.

    Hanya keputusan, pelaku, waktu, dan kode tagihan (untuk tautan ke halaman Tagihan) yang dipakai.
    Kolom alasan, berkas bukti, nominal per anak, dan identitas anak tidak pernah dibaca.
    """
    hasil, berhasil, gagal = [], 0, 0

    def _tambah(baris, sumber):
        nonlocal berhasil
        for keputusan, oleh, dibuat, order_id in baris:
            kata = "disetujui" if keputusan == "setuju" else "ditolak"
            hasil.append(EntriGabungan(
                _epoch(dibuat), "Pembayaran", "%s %s" % (LABEL_BUKTI[sumber], kata), oleh,
                order_id=str(order_id or "")))
        berhasil += 1

    with admin_store.buka_baca(path_admin) as kon:
        for sumber in ("transfer_verifikasi", "kelas_verifikasi"):
            try:
                baris = kon.execute(
                    "SELECT keputusan, admin_id, dibuat, order_id FROM %s ORDER BY id DESC LIMIT ?" % sumber,
                    (batas,)).fetchall()
            except sqlite3.Error as galat:
                gagal += 1
                _log.warning("riwayat %s dilewati: %s", sumber, type(galat).__name__)
                continue
            _tambah(baris, sumber)
    try:
        baris = _baca_sql_ro(
            Path(database.BAWAAN),
            "SELECT keputusan, admin_id, dibuat, order_id FROM harian_verifikasi ORDER BY id DESC LIMIT ?", batas)
        _tambah(baris, "harian_verifikasi")
    except (sqlite3.Error, OSError) as galat:
        gagal += 1
        _log.warning("riwayat harian_verifikasi dilewati: %s", type(galat).__name__)
    if not berhasil and gagal:
        raise GalatSumber("Bukti pembayaran")
    return tuple(sorted(hasil, key=lambda x: x.waktu, reverse=True)[:batas])


def _tindakan_guru(aksi: str, nama: Optional[str]) -> str:
    subjek = "Guru %s" % nama if nama else "Guru"
    if aksi == guru_status_jurnal.AKSI_NONAKTIFKAN:
        return subjek + " dinonaktifkan"
    return subjek + " diaktifkan kembali"


def baca_guru(batas: int, nama_guru: Optional[Mapping[str, str]] = None) -> Tuple[EntriGabungan, ...]:
    """Jurnal nonaktifkan / aktifkan guru. Nama hanya dari `nama_guru` (akun yang masih ada); tanpa nomor."""
    peta = nama_guru or {}
    data = guru_status_jurnal.daftar(halaman=1, per_halaman=batas)
    return tuple(EntriGabungan(
        int(entri.pada), JENIS_STATUS_GURU, _tindakan_guru(entri.aksi, peta.get(entri.id_akun)), entri.oleh)
        for entri in data.item)


def baca_jadwal(batas: int) -> Tuple[EntriGabungan, ...]:
    """Putusan jadwal tetap guru lewat pembaca jurnal yang ada (tanpa isi blok jadwal)."""
    tujuan = guru_jadwal_tetap_dasar._path_db(None)

    def _putusan(kon):
        return kon.execute(
            "SELECT putusan, oleh, dibuat FROM tetap_putusan ORDER BY id DESC LIMIT ?", (batas,)).fetchall()

    baris = guru_jadwal_tetap_dasar._baca_berkas(tujuan, [], _putusan)
    return tuple(EntriGabungan(
        _epoch(dibuat), "Jadwal",
        "Jadwal guru disetujui" if putusan == "setuju" else "Jadwal guru ditolak", oleh)
        for putusan, oleh, dibuat in baris)


def _beri_nama(entri: Tuple[EntriGabungan, ...], peta_nama: Optional[Mapping[str, str]]) -> list:
    """Kolom Oleh memakai nama login; id mentah disimpan di `oleh_id` untuk saringan dan tautan lama."""
    if peta_nama is None:
        return list(entri)
    return [replace(x, oleh=nama_akun.nama(x.oleh, peta_nama), oleh_id=x.oleh_id or str(x.oleh or ""))
            for x in entri]


def kumpulkan(path_admin=None, batas_per_sumber: int = BATAS_PER_SUMBER,
              nama_guru: Optional[Mapping[str, str]] = None,
              peta_nama: Optional[Mapping[str, str]] = None) -> HasilBacaan:
    """Baca semua sumber; satu sumber gagal tidak menggagalkan yang lain.

    `peta_nama` (id_akun -> nama login, lihat `nama_akun.peta`) mengganti id pelaku dengan nama; None = id apa adanya.
    """
    if type(batas_per_sumber) is not int or batas_per_sumber < 1:
        raise ValueError("batas per sumber harus bilangan bulat positif")
    sumber: Tuple[Tuple[str, Callable[[], Tuple[EntriGabungan, ...]]], ...] = (
        ("Akun", lambda: baca_akun(path_admin, batas_per_sumber)),
        ("Sakelar", lambda: baca_sakelar(batas_per_sumber)),
        ("Harga", lambda: baca_harga(path_admin, batas_per_sumber)),
        ("Bukti pembayaran", lambda: baca_bukti(path_admin, batas_per_sumber)),
        ("Status guru", lambda: baca_guru(batas_per_sumber, nama_guru)),
        ("Jadwal", lambda: baca_jadwal(batas_per_sumber)),
        ("Batch", lambda: baca_batch(path_admin, batas_per_sumber)),
        ("AI", lambda: baca_ai(batas_per_sumber)),
    )
    hasil, dilewati = [], []
    for nama, baca in sumber:
        try:
            hasil.extend(_beri_nama(baca()[:batas_per_sumber], peta_nama))
        except Exception as galat:  # noqa: BLE001  baca-saja: galat satu jurnal tak boleh mematahkan halaman
            _log.warning("riwayat %s dilewati: %s", nama, type(galat).__name__)
            dilewati.append(nama)
    return HasilBacaan(
        tuple(sorted(hasil, key=lambda x: (x.waktu, x.tindakan), reverse=True)), tuple(dilewati))


def _batas_wib(teks: str, akhir: bool = False) -> Optional[int]:
    """Tanggal WIB `YYYY-MM-DD` jadi epoch; masukan tak sah diabaikan."""
    if not teks or len(str(teks)) != 10:
        return None
    try:
        hari = datetime.strptime(str(teks), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    jam = timedelta(days=1, seconds=-1) if akhir else timedelta()
    return int((datetime(hari.year, hari.month, hari.day, tzinfo=WIB) + jam).timestamp())


def _pilihan_pengelola(hasil_bacaan: HasilBacaan) -> Tuple[str, ...]:
    """Pilihan saringan Pengelola dari SELURUH bacaan (bukan hanya halaman ini): nama tampil, urut huruf."""
    return tuple(sorted({str(x.oleh) for x in hasil_bacaan.item if x.oleh}, key=str.casefold))


def _pengelola_pilihan(oleh: str, hasil_bacaan: HasilBacaan) -> str:
    """Allow-list: nama pilihan, atau id mentah dari tautan lama (actor_id); nilai lain diabaikan seperti Jenis asing."""
    izin = {nama.casefold() for nama in _pilihan_pengelola(hasil_bacaan)}
    izin |= {str(x.oleh_id).casefold() for x in hasil_bacaan.item if x.oleh_id}
    return oleh.casefold() if oleh.casefold() in izin else ""


def _cocok_pengelola_tanggal(x: EntriGabungan, oleh: str, awal: Optional[int], akhir: Optional[int]) -> bool:
    """Filter pengelola (nama atau id persis) dan rentang WIB saja; chip Jenis menghitung dari hasil filter ini."""
    return ((not oleh or oleh in (str(x.oleh).casefold(), str(x.oleh_id).casefold()))
            and (awal is None or x.waktu >= awal)
            and (akhir is None or x.waktu <= akhir))


def _hitung_chip(sesuai) -> Tuple[Tuple[str, int], ...]:
    """Jumlah per chip Jenis, "Semua" dulu, dari entri yang lolos filter selain Jenis (tanpa kueri baru)."""
    per_jenis = tuple((jenis, sum(1 for x in sesuai if x.jenis == jenis)) for jenis in JENIS)
    return (("Semua", len(sesuai)),) + per_jenis


def saring(
   hasil_bacaan: HasilBacaan, *, jenis: str = "", mulai: str = "", selesai: str = "",
   oleh: str = "", halaman: int = 1, per_halaman: int = PER_HALAMAN,
) -> HasilGabungan:
    """Saring jenis, pengelola (pilihan saja), dan rentang tanggal WIB di Python, lalu paginasi sederhana."""
    if type(per_halaman) is not int or per_halaman < 1:
        raise ValueError("per_halaman tidak sah")
    try:
        halaman = max(1, int(halaman))
    except (TypeError, ValueError):
        halaman = 1
    jenis = jenis if jenis in JENIS else ""
    oleh = _pengelola_pilihan(str(oleh or "")[:80].strip(), hasil_bacaan)
    awal, akhir = _batas_wib(mulai), _batas_wib(selesai, True)
    if awal is not None and akhir is not None and awal > akhir:
        awal = akhir = None
    sesuai = tuple(x for x in hasil_bacaan.item if _cocok_pengelola_tanggal(x, oleh, awal, akhir))
    item = tuple(x for x in sesuai if not jenis or x.jenis == jenis)
    total = len(item)
    jumlah = max(1, (total + per_halaman - 1) // per_halaman)
    halaman = min(halaman, jumlah)
    return HasilGabungan(
        item[(halaman - 1) * per_halaman:halaman * per_halaman],
        total, halaman, per_halaman, jumlah, hasil_bacaan.dilewati, _hitung_chip(sesuai),
        _pilihan_pengelola(hasil_bacaan))


def alamat_lama(query: dict) -> Optional[str]:
    """Lokasi 303 untuk URL tab riwayat yang lama; None bila URL dilayani biasa.

    Tanpa `sumber` tetapi dengan kunci filter tab lama (`aksi`, `actor_id`, `status`, `mulai`, `selesai`)
    dianggap tab Tindakan lama. `batch` dan `guru` dengan `id` tetap detail. Filter yang tak punya padanan
    di daftar gabungan (aksi, status) dibuang; `actor_id` menjadi `oleh`. Kode `sumber` tak dikenal = None.
    """
    sumber = query.get("sumber")
    if sumber is None:
        if not any(kunci in query for kunci in KUNCI_LAMA_TANPA_SUMBER):
            return None
        sumber = "panel"
    jenis = SUMBER_LAMA.get(sumber)
    if jenis is None or (sumber in SUMBER_DETAIL and query.get("id")):
        return None
    teruskan = [("section", "riwayat"), ("sumber", "gabungan"), ("jenis", jenis)] + [
        (kunci, query[asal]) for kunci, asal in (("mulai", "mulai"), ("selesai", "selesai"), ("oleh", "actor_id"))
        if query.get(asal)
    ]
    return "/admin?" + urlencode(teruskan)

"""Pemetaan, kiriman, dan putusan contoh soal Lomba (P7g-3b): append-only di DB contoh lomba.

Tulis lewat `dasar._transaksi` (BEGIN IMMEDIATE); berkas harus masih aktif di dalam transaksi yang sama. Baca lewat
`dasar._baca`. Validasi semantik (katalog jenis, status, nomor, terkirim, putusan) ada di sini, bukan di HTTP.
Baris berlaku = baris pemetaan id terbesar per nomor; putusan berlaku = putusan id terbesar per pemetaan_id.
"""
import secrets
import sqlite3
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import contest_bank as BANK
import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
import lomba_contoh_status as status

COPY_NOMOR = "Nomor contoh harus angka 1 sampai 200."
COPY_RINGKAS = "Ringkasan 1 sampai 160 karakter, satu baris, tanpa karakter kontrol."
COPY_TOPIK = "Topik tidak dikenal."
COPY_STATUS = "Status harus Ada, Varian, Baru, atau Luar."
COPY_JENIS_WAJIB = "Status Ada dan Varian wajib memilih jenis Jagomat."
COPY_JENIS_TERLARANG = "Jenis Jagomat hanya untuk status Ada atau Varian."
COPY_JENIS_KATALOG = "Jenis Jagomat tidak ada di katalog."
COPY_NOMOR_GANDA = "Nomor contoh tidak boleh ganda dalam satu simpanan."
COPY_PEMETAAN_KOSONG = "Isi minimal satu baris pemetaan."
COPY_KIRIM_KOSONG = "Belum ada jenis baru atau varian yang perlu dikirim."
COPY_PUTUSAN_KOSONG = "Pilih Buat atau Tidak untuk minimal satu jenis."
COPY_PUTUSAN_NILAI = "Putusan harus Buat atau Tidak."
COPY_PUTUSAN_BELUM = "Nomor %d belum berstatus baru atau varian yang sudah dikirim ke Pemilik."
COPY_NAMA_DRAF = "Nama bank baru 1 sampai 80 karakter, satu baris."
COPY_NAMA_BANK_KODE = "Nama itu sudah dipakai bank soal bawaan."
KOLOM_BERUBAH = ("ringkas", "topik", "status", "jenis_id")

SQL_BERLAKU = (
    "SELECT p.id, p.berkas_id, p.nomor, p.ringkas, p.topik, p.status, p.jenis_id FROM pemetaan p "
    "WHERE p.id IN (SELECT MAX(id) FROM pemetaan GROUP BY berkas_id, nomor) "
    "AND (? IS NULL OR p.berkas_id = ?) ORDER BY p.berkas_id, p.nomor"
)
SQL_MAKS = (
    "SELECT k.berkas_id, k.pemetaan_maks FROM kiriman k "
    "WHERE k.id IN (SELECT MAX(id) FROM kiriman GROUP BY berkas_id) AND (? IS NULL OR k.berkas_id = ?)"
)
SQL_PUTUSAN = (
    "SELECT u.berkas_id, u.pemetaan_id, u.putusan FROM putusan u "
    "WHERE u.id IN (SELECT MAX(id) FROM putusan GROUP BY pemetaan_id) AND (? IS NULL OR u.berkas_id = ?)"
)
SQL_TULIS_PEMETAAN = (
    "INSERT INTO pemetaan(berkas_id, nomor, ringkas, topik, status, jenis_id, dibuat, oleh) "
    "VALUES (:berkas_id, :nomor, :ringkas, :topik, :status, :jenis_id, :dibuat, :oleh)"
)
SQL_PEMETAAN_MAKS = "SELECT MAX(id) FROM pemetaan WHERE berkas_id = ?"
SQL_TULIS_KIRIMAN = "INSERT INTO kiriman(berkas_id, pemetaan_maks, dikirim, oleh) VALUES (?, ?, ?, ?)"
SQL_TULIS_PUTUSAN = (
    "INSERT INTO putusan(berkas_id, pemetaan_id, putusan, diputus, oleh) VALUES (?, ?, ?, ?, ?)"
)


SQL_DIPUTUS_PEMETAAN = (
    "SELECT u.pemetaan_id, u.diputus FROM putusan u "
    "WHERE u.id IN (SELECT MAX(id) FROM putusan GROUP BY pemetaan_id)"
)
SQL_KIRIMAN_TERAKHIR = "SELECT berkas_id, MAX(dikirim) FROM kiriman GROUP BY berkas_id"
SQL_PUTUSAN_TERAKHIR = "SELECT berkas_id, MAX(diputus) FROM putusan GROUP BY berkas_id"


class PetaTolak(ValueError):
    """Isian pemetaan, kiriman, atau putusan tidak sah; pesannya sudah Bahasa Indonesia untuk pengguna."""


class BerkasTidakAda(LookupError):
    """Berkas tidak ada atau sudah dihapus di dalam transaksi: 404 identik di HTTP, tanpa tulis."""


# --- baca -------------------------------------------------------------------------------------

def _muat(kon, berkas_id: Optional[str]) -> Dict[str, dict]:
    """Peta per berkas (berkas tanpa pemetaan tidak muncul). `berkas_id` None = semua berkas."""
    parameter = (berkas_id, berkas_id)
    berlaku: Dict[str, List[dict]] = {}
    for baris in kon.execute(SQL_BERLAKU, parameter):
        berlaku.setdefault(baris["berkas_id"], []).append(dict(baris))
    maks = {baris["berkas_id"]: baris["pemetaan_maks"] for baris in kon.execute(SQL_MAKS, parameter)}
    putusan: Dict[str, Dict[int, str]] = {}
    for baris in kon.execute(SQL_PUTUSAN, parameter):
        putusan.setdefault(baris["berkas_id"], {})[baris["pemetaan_id"]] = baris["putusan"]
    return {
        bid: {"berlaku": tuple(daftar), "maks": maks.get(bid), "putusan": putusan.get(bid, {})}
        for bid, daftar in berlaku.items()
    }


def muatan(berkas_id: Optional[str] = None) -> Dict[str, dict]:
    """Peta semua berkas (atau satu berkas). DB belum ada / skema lain = kosong."""
    return dasar._baca(lambda kon: _muat(kon, berkas_id), {}, versi_min=B.VERSI_SKEMA)  # v2 = tabel peta belum ada


def peta_berkas(berkas_id: str) -> dict:
    return muatan(berkas_id).get(berkas_id, status.PETA_KOSONG)


def _versi_dalam(kon: sqlite3.Connection) -> int:
    return kon.execute("PRAGMA user_version").fetchone()[0]


def _peta_dua_kolom(kon: sqlite3.Connection, sql: str) -> dict:
    return {baris[0]: baris[1] for baris in kon.execute(sql)}


def muatan_dalam(kon: sqlite3.Connection) -> Dict[str, dict]:
    """Peta semua berkas dalam koneksi yang sudah dibuka (sapuan retensi). Skema sebelum v3 belum punya pemetaan."""
    if _versi_dalam(kon) < B.VERSI_SKEMA:
        return {}
    return _muat(kon, None)


def waktu_dalam(kon: sqlite3.Connection) -> Dict[str, dict]:
    """Waktu review dalam koneksi yang sudah dibuka: putusan berlaku per pemetaan, kiriman dan putusan terakhir per berkas."""
    if _versi_dalam(kon) < B.VERSI_SKEMA:
        return {"pemetaan": {}, "kiriman": {}, "putusan": {}}
    return {
        "pemetaan": _peta_dua_kolom(kon, SQL_DIPUTUS_PEMETAAN),
        "kiriman": _peta_dua_kolom(kon, SQL_KIRIMAN_TERAKHIR),
        "putusan": _peta_dua_kolom(kon, SQL_PUTUSAN_TERAKHIR),
    }


def katalog_jenis() -> Tuple[Tuple[str, str], ...]:
    """(id, topik) setiap jenis di katalog Jagomat; katalog dibaca, tidak diubah."""
    import contest_templates  # lazy: katalog berat, sama seperti contest_bank
    return tuple((t.id, t.topik) for t in contest_templates.semua_template())


def _id_katalog() -> frozenset:
    return frozenset(id_jenis for id_jenis, _topik in katalog_jenis())


# --- validasi semantik -------------------------------------------------------------------------

def _ringkas_sah(mentah) -> str:
    teks = mentah.strip() if type(mentah) is str else ""
    if not 1 <= len(teks) <= B.MAKS_RINGKAS_PETA or not teks.isprintable():
        raise PetaTolak(COPY_RINGKAS)
    return teks


def _periksa_jenis(status_baris: str, jenis: Optional[str]) -> None:
    if status_baris in B.STATUS_DENGAN_JENIS:
        if jenis is None:
            raise PetaTolak(COPY_JENIS_WAJIB)
        if jenis not in _id_katalog():
            raise PetaTolak(COPY_JENIS_KATALOG)
    elif jenis is not None:
        raise PetaTolak(COPY_JENIS_TERLARANG)


def periksa_baris(satu: Mapping) -> dict:
    """Satu baris usulan (nomor int; topik/jenis_id boleh kosong = None). Mengembalikan baris bersih."""
    nomor = satu.get("nomor")
    if type(nomor) is not int or not 1 <= nomor <= B.MAKS_NOMOR_PETA:
        raise PetaTolak(COPY_NOMOR)
    topik = satu.get("topik") or None
    if topik is not None and topik not in B.TOPIK_PETA:
        raise PetaTolak(COPY_TOPIK)
    status_baris = satu.get("status")
    if status_baris not in B.STATUS_PETA:
        raise PetaTolak(COPY_STATUS)
    jenis = satu.get("jenis_id") or None
    _periksa_jenis(status_baris, jenis)
    return {"nomor": nomor, "ringkas": _ringkas_sah(satu.get("ringkas")), "topik": topik,
            "status": status_baris, "jenis_id": jenis}


def _pastikan_nomor_unik(bersih: Sequence[Mapping]) -> None:
    if len({b["nomor"] for b in bersih}) != len(bersih):
        raise PetaTolak(COPY_NOMOR_GANDA)


def _pastikan_aktif(kon, berkas_id: str) -> None:
    if kon.execute(dasar.SQL_ADA_AKTIF, (berkas_id,)).fetchone() is None:
        raise BerkasTidakAda()


def _peta_dalam(kon, berkas_id: str) -> dict:
    return _muat(kon, berkas_id).get(berkas_id, status.PETA_KOSONG)


# --- tulis: pemetaan ---------------------------------------------------------------------------

def _berubah(satu: Mapping, lama: Optional[Mapping]) -> bool:
    if lama is None:
        return True
    return any(satu[kolom] != lama[kolom] for kolom in KOLOM_BERUBAH)


def _tulis_pemetaan(kon, berkas_id: str, bersih: Sequence[dict], oleh: str, kini: int) -> int:
    _pastikan_aktif(kon, berkas_id)
    lama = {b["nomor"]: b for b in _peta_dalam(kon, berkas_id)["berlaku"]}
    berubah = [satu for satu in bersih if _berubah(satu, lama.get(satu["nomor"]))]
    dibuat = dasar.iso_dari_detik(kini)
    for satu in berubah:
        kon.execute(SQL_TULIS_PEMETAAN, {**satu, "berkas_id": berkas_id, "dibuat": dibuat, "oleh": oleh})
    return len(berubah)


def simpan_pemetaan(berkas_id: str, usulan: Sequence[Mapping], oleh: str, kini: int) -> int:
    """Tulis hanya baris yang berbeda dari yang berlaku, dalam satu transaksi. Mengembalikan jumlah baris ditulis."""
    if not usulan:
        raise PetaTolak(COPY_PEMETAAN_KOSONG)
    bersih = [periksa_baris(satu) for satu in usulan]
    _pastikan_nomor_unik(bersih)
    return dasar._transaksi(lambda kon: _tulis_pemetaan(kon, berkas_id, bersih, oleh, kini))


# --- tulis: kiriman ----------------------------------------------------------------------------

def _tulis_kiriman(kon, berkas_id: str, oleh: str, kini: int) -> None:
    _pastikan_aktif(kon, berkas_id)
    peta = _peta_dalam(kon, berkas_id)
    if not status.belum_terkirim(peta):
        raise PetaTolak(COPY_KIRIM_KOSONG)
    pemetaan_maks = kon.execute(SQL_PEMETAAN_MAKS, (berkas_id,)).fetchone()[0]
    kon.execute(SQL_TULIS_KIRIMAN, (berkas_id, pemetaan_maks, dasar.iso_dari_detik(kini), oleh))


def kirim(berkas_id: str, oleh: str, kini: int) -> None:
    """Kirim semua baru/varian berlaku yang belum terkirim ke Pemilik. Tanpa notifikasi apa pun."""
    dasar._transaksi(lambda kon: _tulis_kiriman(kon, berkas_id, oleh, kini))


# --- tulis: putusan ----------------------------------------------------------------------------

def _pastikan_bisa_diputus(peta: Mapping, nomor_terpilih: Sequence[int]) -> List[dict]:
    """Baris berlaku untuk tiap nomor: wajib baru/varian dan sudah terkirim."""
    berlaku = {b["nomor"]: b for b in peta["berlaku"]}
    terpilih = []
    for nomor in nomor_terpilih:
        baris = berlaku.get(nomor)
        if baris is None or not status.perlu_keputusan(baris) or not status.terkirim(baris, peta["maks"]):
            raise PetaTolak(COPY_PUTUSAN_BELUM % nomor)
        terpilih.append(baris)
    return terpilih


def _tulis_putusan(kon, berkas_id: str, pilihan: Mapping[int, str], oleh: str, kini: int) -> int:
    _pastikan_aktif(kon, berkas_id)
    peta = _peta_dalam(kon, berkas_id)
    baris = _pastikan_bisa_diputus(peta, sorted(pilihan))
    berubah = [(b["id"], pilihan[b["nomor"]]) for b in baris if peta["putusan"].get(b["id"]) != pilihan[b["nomor"]]]
    for pemetaan_id, nilai in berubah:
        kon.execute(SQL_TULIS_PUTUSAN, (berkas_id, pemetaan_id, nilai, dasar.iso_dari_detik(kini), oleh))
    return len(berubah)


def simpan_putusan(berkas_id: str, usulan: Mapping[int, str], oleh: str, kini: int) -> int:
    """Putusan Buat/Tidak per nomor; kosong diabaikan. Semua atau tidak sama sekali."""
    pilihan = {nomor: nilai for nomor, nilai in usulan.items() if nilai}
    if not pilihan:
        raise PetaTolak(COPY_PUTUSAN_KOSONG)
    if any(nilai not in B.PUTUSAN_PETA for nilai in pilihan.values()):
        raise PetaTolak(COPY_PUTUSAN_NILAI)
    return dasar._transaksi(lambda kon: _tulis_putusan(kon, berkas_id, pilihan, oleh, kini))


# --- bank draf ---------------------------------------------------------------------------------

def bersihkan_nama_draf(mentah) -> str:
    teks = mentah.strip() if type(mentah) is str else ""
    if not 1 <= len(teks) <= B.MAKS_NAMA_DRAF or not teks.isprintable():
        raise PetaTolak(COPY_NAMA_DRAF)
    if teks.casefold() in {nama.casefold() for nama in BANK.BANK_LOMBA.values()}:
        raise PetaTolak(COPY_NAMA_BANK_KODE)
    return teks


def id_draf_baru() -> str:
    return B.AWALAN_DRAF + secrets.token_hex(B.PANJANG_HEX_DRAF // 2)


def draf_dict(draf_id: str, nama: str, oleh: str, kini: int) -> dict:
    return {"id": draf_id, "nama": nama, "dibuat": dasar.iso_dari_detik(kini), "oleh": oleh}


def bank_tujuan_sah(bank_id: str) -> bool:
    return BANK.bank_sah(bank_id) or dasar.ambil_draf(bank_id) is not None

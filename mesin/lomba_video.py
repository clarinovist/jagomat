"""Video "Tonton caranya" per jenis soal Lomba (keputusan Pemilik 17 Des 2026, Tahap 2): satu ID video per template, dari
YouTube atau berkas sendiri di `video.jagomat.id` (25 Des 2026).

Tabel aditif append-only `lomba_video` di latihan.db, pola `pengaturan_les`: satu baris per perubahan (template, ID video,
waktu, admin); baris terbaru per template berlaku, ID kosong = video dicabut. Tabel dibuat HANYA oleh `simpan` (CREATE
TABLE IF NOT EXISTS) saat ada perubahan nyata; jalur baca (`peta`) tidak pernah menulis dan tidak pernah membuat tabel:
berkas/tabel tidak ada atau galat baca = tanpa video (halaman seperti sebelum fitur ini). Namanya sengaja tanpa kata
schema/migrat/database/store dan modul ini tidak mengubah berkas sidik kontrak rilis, supaya rilisnya tetap rutin.

Yang disimpan hanya ID 11 karakter hasil `urai_id`: ID YouTube (`[A-Za-z0-9_-]{11}`) atau `jgm.NNN.vVV` untuk berkas
`https://video.jagomat.id/NNN-vVV.mp4` (versi baru = nama baru, jadi cache tidak basi). Titik tidak ada di alfabet YouTube,
jadi kedua jenis tidak tertukar, dan image lama mengabaikan ID bertitik (tombol tidak tampil). URL pemutar dan tautan dirakit
server (`tautan`, `lomba_video_pemutar`). Tidak ada URL bebas dari admin yang sampai ke halaman.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Dict, Mapping, Optional
from urllib.parse import parse_qs, urlsplit

_log = logging.getLogger(__name__)
TABEL = "lomba_video"
DDL = (
    "CREATE TABLE IF NOT EXISTS lomba_video (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    template_id TEXT NOT NULL CHECK(length(template_id) BETWEEN 1 AND 80),\n"
    "    video_id TEXT NOT NULL CHECK(video_id = '' OR length(video_id) = 11),\n"
    "    dibuat TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL CHECK(length(oleh) BETWEEN 1 AND 64)\n"
    ")"
)
PANJANG_ID = 11
HOST_VIDEO = "video.jagomat.id"
ASAL_VIDEO = "https://" + HOST_VIDEO
FORMAT_BERKAS = ASAL_VIDEO + "/{nomor}-v{versi}.mp4"
# Teks pola ID sengaja sah juga sebagai regex JavaScript (skrip pemutar memakainya ulang). Angka ditulis `[0-9]`,
# bukan `\d`, supaya angka Unicode ditolak. Nomor 000 dan versi 00 tidak ada.
SUMBER_ID_YOUTUBE = r"[A-Za-z0-9_-]{%d}" % PANJANG_ID
SUMBER_ID_SENDIRI = r"jgm\.(?!000)([0-9]{3})\.v(?!00)([0-9]{2})"
POLA_ID_YOUTUBE = re.compile(SUMBER_ID_YOUTUBE)
POLA_ID_SENDIRI = re.compile(SUMBER_ID_SENDIRI)
POLA_JALUR_VIDEO = re.compile(r"/(?!000)([0-9]{3})-v(?!00)([0-9]{2})\.mp4")
MAKS_PANJANG_LINK = 200
MAKS_PANJANG_PELAKU = 64
HOST_PENDEK = "youtu.be"
HOST_LENGKAP = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com"})
AWALAN_JALUR_ID = frozenset({"shorts", "embed"})
COPY_LINK_KOSONG = "Link kosong. Tempel link YouTube atau video.jagomat.id, atau pakai tombol Hapus video."
COPY_LINK_PANJANG = "Link terlalu panjang untuk link video."
COPY_LINK_HOST = "Link harus dari YouTube (youtu.be atau youtube.com) atau video.jagomat.id."
COPY_LINK_BENTUK = ("Link tidak dikenali. Pakai bentuk https://youtu.be/ID, https://www.youtube.com/watch?v=ID, "
                    "https://www.youtube.com/shorts/ID, atau https://video.jagomat.id/041-v01.mp4.")
COPY_LINK_ID = "ID video di link YouTube harus 11 karakter huruf, angka, strip, atau garis bawah."
COPY_LINK_VIDEO = "Link video Jagomat harus persis seperti https://video.jagomat.id/041-v01.mp4."


class LinkTidakSah(ValueError):
    """Link video ditolak; pesannya menyebut sebab dan tidak memuat isian."""


class VideoTidakSah(ValueError):
    """Isian penyimpanan ditolak (template asing, ID salah, pelaku salah); pesan tanpa gema isian."""


def id_youtube_sah(teks) -> bool:
    return type(teks) is str and POLA_ID_YOUTUBE.fullmatch(teks) is not None


def id_sendiri_sah(teks) -> bool:
    return type(teks) is str and POLA_ID_SENDIRI.fullmatch(teks) is not None


def id_sah(teks) -> bool:
    return id_youtube_sah(teks) or id_sendiri_sah(teks)


def tautan(video_id) -> str:
    """Tautan tonton dari ID tersimpan (youtu.be atau berkas video.jagomat.id); "" bila ID tidak sah."""
    if id_youtube_sah(video_id):
        return "https://%s/%s" % (HOST_PENDEK, video_id)
    if not id_sendiri_sah(video_id):
        return ""
    nomor, versi = POLA_ID_SENDIRI.fullmatch(video_id).groups()
    return FORMAT_BERKAS.format(nomor=nomor, versi=versi)


def _id_dari_jalur(parts, host: str) -> Optional[str]:
    """Teks calon ID dari jalur; None bila bentuk jalur host itu tidak dikenal."""
    bagian = [b for b in parts.path.split("/") if b != ""]
    if host == HOST_PENDEK:
        return bagian[0] if len(bagian) == 1 else None
    if len(bagian) == 1 and bagian[0] == "watch":
        nilai = parse_qs(parts.query, keep_blank_values=True).get("v", [])
        return nilai[0] if len(nilai) == 1 else None
    if len(bagian) == 2 and bagian[0] in AWALAN_JALUR_ID:
        return bagian[1]
    return None


def _pecah(teks: str):
    """urlsplit dengan galat ValueError dipetakan ke LinkTidakSah; skema wajib http/https (tanpa skema = https)."""
    mentah = teks if "://" in teks else "https://" + teks
    try:
        parts = urlsplit(mentah)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise LinkTidakSah(COPY_LINK_BENTUK) from None
    if parts.scheme not in ("http", "https") or not host:
        raise LinkTidakSah(COPY_LINK_BENTUK)
    if parts.username is not None or parts.password is not None or port is not None:
        raise LinkTidakSah(COPY_LINK_HOST)
    return parts, host


def _id_video_sendiri(teks: str, parts) -> str:
    """ID `jgm.NNN.vVV` dari link berkas sendiri: https (atau tanpa skema), host dan jalur persis, tanpa tambahan apa pun."""
    cocok = POLA_JALUR_VIDEO.fullmatch(parts.path)
    if parts.scheme != "https" or parts.netloc.lower() != HOST_VIDEO or "?" in teks or "#" in teks or cocok is None:
        raise LinkTidakSah(COPY_LINK_VIDEO)
    return "jgm.%s.v%s" % cocok.groups()


def urai_id(teks) -> str:
    """ID video dari link YouTube resmi (youtu.be/ID, watch?v=ID, /shorts/ID, /embed/ID) atau berkas
    video.jagomat.id/NNN-vVV.mp4; selain itu LinkTidakSah."""
    if type(teks) is not str:
        raise LinkTidakSah(COPY_LINK_BENTUK)
    bersih = teks.strip()
    if not bersih:
        raise LinkTidakSah(COPY_LINK_KOSONG)
    if len(bersih) > MAKS_PANJANG_LINK:
        raise LinkTidakSah(COPY_LINK_PANJANG)
    if not bersih.isprintable() or any(c.isspace() for c in bersih):
        raise LinkTidakSah(COPY_LINK_BENTUK)
    parts, host = _pecah(bersih)
    if host == HOST_VIDEO:
        return _id_video_sendiri(bersih, parts)
    if host != HOST_PENDEK and host not in HOST_LENGKAP:
        raise LinkTidakSah(COPY_LINK_HOST)
    calon = _id_dari_jalur(parts, host)
    if calon is None:
        raise LinkTidakSah(COPY_LINK_BENTUK)
    if not id_youtube_sah(calon):
        raise LinkTidakSah(COPY_LINK_ID)
    return calon


def _path() -> Path:
    import database
    return Path(database.BAWAAN)


def _tabel_ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _tersimpan(kon) -> Dict[str, str]:
    """{template_id: video_id} baris terbaru per template, hanya yang ID-nya sah (cabut/rusak dilewati). Hanya SELECT."""
    if not _tabel_ada(kon):
        return {}
    baris = kon.execute("SELECT v.template_id, v.video_id FROM lomba_video v JOIN (SELECT template_id, MAX(id) AS id "
                        "FROM lomba_video GROUP BY template_id) t ON t.id = v.id").fetchall()
    return {b[0]: b[1] for b in baris if id_sah(b[1])}


def baca(kon) -> Dict[str, str]:
    """Video berlaku dari koneksi `kon`; BEDA dengan `peta`, galat baca dilempar (alat admin tidak boleh menampilkan kosong palsu)."""
    return _tersimpan(kon)


def peta(kon=None) -> Dict[str, str]:
    """Video berlaku (template_id -> video_id). `kon` diberi = baca dari koneksi itu; selain itu latihan.db baca-saja.

    Tidak pernah menulis atau membuat tabel. Galat baca = {} dan satu peringatan (tombol tambahan tidak boleh
    menjatuhkan halaman).
    """
    try:
        if kon is not None:
            return _tersimpan(kon)
        path = _path()
        if not path.exists():
            return {}
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as k:
            k.execute("PRAGMA query_only = ON")
            return _tersimpan(k)
    except sqlite3.Error as galat:
        _log.warning("video cara mengerjakan tidak terbaca, dilewati: %s", type(galat).__name__)
        return {}


def video_untuk(daftar: Mapping[str, str], template_id: str) -> str:
    """ID video untuk template; "" bila tidak ada."""
    return daftar.get(template_id, "")


def template_dikenal() -> frozenset:
    """Semua id template yang ada di pool salah satu bank yang bisa dipilih admin sekarang (`daftar_bank`)."""
    import contest_bank
    return frozenset(t.id for bank in contest_bank.daftar_bank() for t in contest_bank.pool(bank))


def _periksa(isian: Mapping[str, str], oleh, kini) -> None:
    if type(oleh) is not str or not 1 <= len(oleh) <= MAKS_PANJANG_PELAKU or type(kini) is not str or not kini:
        raise VideoTidakSah("Pelaku atau waktu tidak sah.")
    dikenal = template_dikenal()
    for template_id, video_id in isian.items():
        if type(template_id) is not str or template_id not in dikenal:
            raise VideoTidakSah("Jenis soal tidak dikenal.")
        if video_id != "" and not id_sah(video_id):
            raise VideoTidakSah(COPY_LINK_ID)


def simpan(kon, isian: Mapping[str, str], oleh: str, kini: str) -> int:
    """Catat template yang videonya BERUBAH (append-only); mengembalikan jumlah baris baru.

    `isian` = {template_id: video_id atau ""}; "" mencabut. Isian tak sah = tanpa tulis sama sekali (semua atau tidak
    sama sekali). Tabel baru dibuat hanya bila ada baris yang ditulis; commit milik pemanggil (satu transaksi).
    """
    _periksa(isian, oleh, kini)
    sekarang = _tersimpan(kon)
    berubah = [(t, v) for t, v in isian.items() if sekarang.get(t, "") != v]
    if not berubah:
        return 0
    kon.execute(DDL)
    for template_id, video_id in berubah:
        kon.execute("INSERT INTO lomba_video (template_id, video_id, dibuat, oleh) VALUES (?, ?, ?, ?)",
                    (template_id, video_id, kini, oleh))
    return len(berubah)

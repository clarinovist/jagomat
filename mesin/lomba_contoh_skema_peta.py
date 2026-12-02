"""Skema pemetaan contoh soal Lomba (P7g-3b): SQL saja, dipasang `lomba_contoh_dasar._pasang_skema`.

Empat tabel append-only (trigger menolak UPDATE dan DELETE). CHECK di sini hanya lapis kedua; aturan semantik
(katalog, terkirim, nomor berlaku) dijaga `lomba_contoh_peta` di dalam transaksi.
"""
import lomba_contoh_bentuk as B


def _daftar(nilai) -> str:
    return ", ".join("'%s'" % satu for satu in nilai)


_TOLAK = "BEGIN SELECT RAISE(ABORT, '%s'); END" % B.PESAN_TOLAK_UBAH
_TABEL_PETA = ("pemetaan", "kiriman", "putusan", "bank_draf")

_PEMETAAN = """CREATE TABLE IF NOT EXISTS pemetaan(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    berkas_id TEXT NOT NULL REFERENCES contoh_berkas(id),
    nomor INTEGER NOT NULL CHECK (nomor BETWEEN 1 AND {nomor}),
    ringkas TEXT NOT NULL CHECK (length(ringkas) BETWEEN 1 AND {ringkas}),
    topik TEXT CHECK (topik IS NULL OR topik IN ({topik})),
    status TEXT NOT NULL CHECK (status IN ({status})),
    jenis_id TEXT CHECK (jenis_id IS NULL OR length(jenis_id) BETWEEN 1 AND {jenis}),
    dibuat TEXT NOT NULL,
    oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64),
    CHECK ((status IN ({dengan}) AND jenis_id IS NOT NULL) OR (status IN ({tanpa}) AND jenis_id IS NULL)))""".format(
    nomor=B.MAKS_NOMOR_PETA, ringkas=B.MAKS_RINGKAS_PETA, jenis=B.MAKS_JENIS_ID, topik=_daftar(B.TOPIK_PETA),
    status=_daftar(B.STATUS_PETA), dengan=_daftar(B.STATUS_DENGAN_JENIS), tanpa=_daftar(B.STATUS_TANPA_JENIS))

_KIRIMAN = """CREATE TABLE IF NOT EXISTS kiriman(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    berkas_id TEXT NOT NULL REFERENCES contoh_berkas(id),
    pemetaan_maks INTEGER NOT NULL CHECK (pemetaan_maks >= 1),
    dikirim TEXT NOT NULL,
    oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64))"""

_PUTUSAN = """CREATE TABLE IF NOT EXISTS putusan(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    berkas_id TEXT NOT NULL REFERENCES contoh_berkas(id),
    pemetaan_id INTEGER NOT NULL REFERENCES pemetaan(id),
    putusan TEXT NOT NULL CHECK (putusan IN ({putusan})),
    diputus TEXT NOT NULL,
    oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64))""".format(putusan=_daftar(B.PUTUSAN_PETA))

_BANK_DRAF = """CREATE TABLE IF NOT EXISTS bank_draf(
    id TEXT PRIMARY KEY CHECK (length(id) = {panjang} AND substr(id, 1, {awalan}) = '{awalan_teks}'
        AND substr(id, {awal_hex}) NOT GLOB '*[^0-9a-f]*'),
    nama TEXT NOT NULL CHECK (length(nama) BETWEEN 1 AND {nama}),
    dibuat TEXT NOT NULL,
    oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64))""".format(
    panjang=len(B.AWALAN_DRAF) + B.PANJANG_HEX_DRAF, awalan=len(B.AWALAN_DRAF), awalan_teks=B.AWALAN_DRAF,
    awal_hex=len(B.AWALAN_DRAF) + 1, nama=B.MAKS_NAMA_DRAF)

_INDEKS = (
    "CREATE INDEX IF NOT EXISTS pemetaan_berkas ON pemetaan(berkas_id, nomor, id)",
    "CREATE INDEX IF NOT EXISTS kiriman_berkas ON kiriman(berkas_id, id)",
    "CREATE INDEX IF NOT EXISTS putusan_pemetaan ON putusan(pemetaan_id, id)",
)

_TRIGGER = tuple(
    "CREATE TRIGGER IF NOT EXISTS %s_tolak_%s BEFORE %s ON %s %s" % (tabel, nama, aksi, tabel, _TOLAK)
    for tabel in _TABEL_PETA for nama, aksi in (("ubah", "UPDATE"), ("hapus", "DELETE"))
)

SKEMA_PETA = (_PEMETAAN, _KIRIMAN, _PUTUSAN, _BANK_DRAF) + _INDEKS + _TRIGGER

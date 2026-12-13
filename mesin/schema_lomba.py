"""Skema Latihan Lomba (Grand Final Corexis): lima tabel aditif, terpisah dari tabel sesi guru.

`lomba_sesi` menyimpan batas waktu sebagai epoch detik dari jam server; indeks unik parsial
menjamin satu sesi berjalan per anak walau dua permintaan "Mulai" datang bersamaan.
`lomba_soal` menyimpan soal yang sudah dirender (utuh, termasuk kunci dan pembahasan) supaya
mengubah template kelak tidak mengubah riwayat; halaman anak hanya boleh membaca kolom aman.
`lomba_jawaban` menyimpan jawaban terakhir per nomor. Semua milik siswa dan ikut terhapus
bersama siswa (ON DELETE CASCADE), seperti `laporan_ortu`.
`lomba_penugasan` mencatat Mode Lomba per anak per event yang diaktifkan Guru (tanpa baris = tidak aktif);
`target_harian`, `tampil_hitung_mundur`, dan durasi per mode NULL berarti ikut nilai paket.

Simulasi Lomba (22 Nov 2026): `lomba_sesi.mode` ('latihan'/'simulasi') dan dua kolom durasi di `lomba_penugasan`
ditambahkan lewat `schema.MIGRASI`; batas nomor soal diperlebar 10 -> 35 lewat `perlebar_nomor_soal` (SQLite tidak bisa
mengubah CHECK di tempat, jadi tabel dibangun ulang dengan isi yang sama).

Tanggal dan nama lomba per anak (23 Nov 2026): `lomba_penugasan.tanggal_lomba` (YYYY-MM-DD, NULL = tanpa hitung mundur)
dan `nama_lomba` (<= 60 karakter, hanya tampil ke Guru). Di DDL migrasi (`schema.MIGRASI`) kedua kolom ber-DEFAULT
'2026-12-12' / 'Grand Final Corexis' supaya baris lama mempertahankan perilaku lama; di DDL di bawah ini TANPA DEFAULT
(DB baru: NULL). `contest_assignment_store.atur` selalu menulis keduanya secara eksplisit.

Multi-event (7a, 2 Des 2026): `lomba_event` (satu baris per event; `id` = `paket_id` yang dipakai sesi dan penugasan)
dan PK `lomba_penugasan` (siswa_id, paket_id) dengan FK `paket_id` -> `lomba_event(id)` ON DELETE RESTRICT. Event
yang masih dirujuk tidak bisa dihapus (diarsipkan saja). `perlebar_penugasan_event` menyiapkan event (seed Corexis,
placeholder arsip untuk paket tak dikenal) lalu membangun ulang penugasan dari PK lama `siswa_id`.

Hasil resmi (7f, 2 Des 2026): tabel aditif `lomba_hasil_resmi`, satu baris per (event, anak), dicatat Guru. Tidak
menyentuh tabel lain. Anak dihapus lewat `family_deletion` (siswa hanya dianonimkan, jadi FK cascade tidak berlaku).

Tahap D (4 Des 2026): `lomba_hasil_resmi.hasil` menerima 'tidak_ikut' (catatan guru/admin, disaring dari pembaca anak
dan orang tua) dan `lomba_event.keterangan` (opsional, <= 80, tidak tampil ke anak). Tabel hasil dibangun ulang lewat
`perlebar_hasil_resmi` (CHECK tidak bisa diubah di tempat); kolom keterangan lewat `schema.MIGRASI`.
"""
import re
import sqlite3

_CHECK_NOMOR_LAMA = "BETWEEN 1 AND 10)"
# CHECK posisi kunci lama (4 pilihan, A-D). Dicocokkan tanpa bergantung spasi; DDL produksi 13 Des 2026:
# "posisi_kunci         INTEGER NOT NULL CHECK (posisi_kunci BETWEEN -1 AND 3)".
POLA_POSISI_LAMA = re.compile(r"posisi_kunci\s+BETWEEN\s+-1\s+AND\s+3\s*\)", re.IGNORECASE)
_KOLOM_SOAL = ("sesi_id, nomor, template_id, topik, jenis, tingkat, tanda_tangan, parameter, inggris, teks, svg, "
               "kunci, pilihan_json, gambar_pilihan_json, posisi_kunci, pengecoh_json, pembahasan_json")
_KOLOM_PENUGASAN = ("siswa_id, paket_id, aktif, target_harian, tampil_hitung_mundur, diubah_epoch, diubah_oleh, "
                    "durasi_latihan_detik, durasi_simulasi_detik, tanggal_lomba, nama_lomba")
_KOLOM_EVENT = ("id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, jumlah_isian, "
                "isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
                "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh")

INDEKS_HASIL_SISWA = "CREATE INDEX IF NOT EXISTS idx_lomba_hasil_resmi_siswa ON lomba_hasil_resmi(siswa_id);"

_DDL_LOMBA = """
CREATE TABLE IF NOT EXISTS lomba_event (
    id                    TEXT    PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
    nama                  TEXT    NOT NULL CHECK (length(nama) BETWEEN 1 AND 80),
    nama_pendek           TEXT    NOT NULL CHECK (length(nama_pendek) BETWEEN 1 AND 40),
    tanggal               TEXT    CHECK (tanggal IS NULL OR (length(tanggal) = 10 AND tanggal GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND date(tanggal) IS tanggal)),
    status                TEXT    NOT NULL CHECK (status IN ('draf', 'aktif', 'arsip')),
    kelas_min             INTEGER NOT NULL CHECK (kelas_min BETWEEN 1 AND 9),
    kelas_maks            INTEGER NOT NULL CHECK (kelas_maks BETWEEN 1 AND 9),
    jumlah_soal           INTEGER NOT NULL CHECK (jumlah_soal = 10),
    jumlah_isian          INTEGER NOT NULL CHECK (jumlah_isian BETWEEN 0 AND 3),
    isian_simulasi        INTEGER NOT NULL CHECK (isian_simulasi BETWEEN 3 AND 5),
    durasi_latihan_detik  INTEGER NOT NULL CHECK (durasi_latihan_detik BETWEEN 300 AND 10800),
    durasi_simulasi_detik INTEGER NOT NULL CHECK (durasi_simulasi_detik BETWEEN 300 AND 10800),
    target_harian         INTEGER NOT NULL CHECK (target_harian BETWEEN 0 AND 5),
    tampil_hitung_mundur  INTEGER NOT NULL CHECK (tampil_hitung_mundur IN (0, 1)),
    bank_id               TEXT    CHECK (bank_id IS NULL OR length(bank_id) BETWEEN 1 AND 64),
    diubah_epoch          INTEGER NOT NULL,
    diubah_oleh           TEXT    NOT NULL DEFAULT '' CHECK (length(diubah_oleh) <= 64),
    keterangan            TEXT    CHECK (keterangan IS NULL OR length(keterangan) BETWEEN 1 AND 80),
    CHECK (kelas_min <= kelas_maks)
);

CREATE TABLE IF NOT EXISTS lomba_sesi (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    siswa_id      INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    paket_id      TEXT    NOT NULL,
    seed          INTEGER NOT NULL,
    mulai_epoch   INTEGER NOT NULL,
    batas_epoch   INTEGER NOT NULL,
    selesai_epoch INTEGER,
    status        TEXT    NOT NULL CHECK (status IN ('berjalan', 'dikumpul', 'waktu_habis')),
    mode          TEXT    NOT NULL DEFAULT 'latihan' CHECK (mode IN ('latihan', 'simulasi')),
    CHECK (batas_epoch > mulai_epoch),
    CHECK ((status = 'berjalan') = (selesai_epoch IS NULL)),
    CHECK (selesai_epoch IS NULL
           OR (selesai_epoch >= mulai_epoch AND selesai_epoch <= batas_epoch))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_lomba_sesi_berjalan ON lomba_sesi(siswa_id) WHERE status = 'berjalan';
CREATE INDEX IF NOT EXISTS idx_lomba_sesi_siswa ON lomba_sesi(siswa_id, id);

CREATE TABLE IF NOT EXISTS lomba_soal (
    sesi_id              INTEGER NOT NULL REFERENCES lomba_sesi(id) ON DELETE CASCADE,
    nomor                INTEGER NOT NULL CHECK (nomor BETWEEN 1 AND 35),
    template_id          TEXT    NOT NULL,
    topik                TEXT    NOT NULL,
    jenis                TEXT    NOT NULL CHECK (jenis IN ('pg', 'isian')),
    tingkat              INTEGER NOT NULL CHECK (tingkat BETWEEN 1 AND 3),
    tanda_tangan         TEXT    NOT NULL,
    parameter            TEXT    NOT NULL,
    inggris              INTEGER NOT NULL DEFAULT 0 CHECK (inggris IN (0, 1)),
    teks                 TEXT    NOT NULL,
    svg                  TEXT    NOT NULL DEFAULT '',
    kunci                TEXT    NOT NULL,
    pilihan_json         TEXT    NOT NULL DEFAULT '[]',
    gambar_pilihan_json  TEXT    NOT NULL DEFAULT '[]',
    posisi_kunci         INTEGER NOT NULL CHECK (posisi_kunci BETWEEN -1 AND 4),
    pengecoh_json        TEXT    NOT NULL DEFAULT '[]',
    pembahasan_json      TEXT    NOT NULL,
    PRIMARY KEY (sesi_id, nomor)
);

CREATE TABLE IF NOT EXISTS lomba_jawaban (
    sesi_id      INTEGER NOT NULL,
    nomor        INTEGER NOT NULL,
    jawaban      TEXT    NOT NULL CHECK (length(jawaban) BETWEEN 1 AND 6),
    diubah_epoch INTEGER NOT NULL,
    PRIMARY KEY (sesi_id, nomor),
    FOREIGN KEY (sesi_id, nomor) REFERENCES lomba_soal(sesi_id, nomor) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lomba_penugasan (
    siswa_id             INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    paket_id             TEXT    NOT NULL CHECK (length(paket_id) BETWEEN 1 AND 64),
    aktif                INTEGER NOT NULL CHECK (aktif IN (0, 1)),
    target_harian        INTEGER CHECK (target_harian IS NULL OR target_harian BETWEEN 0 AND 5),
    tampil_hitung_mundur INTEGER CHECK (tampil_hitung_mundur IS NULL OR tampil_hitung_mundur IN (0, 1)),
    diubah_epoch         INTEGER NOT NULL,
    diubah_oleh          TEXT    NOT NULL DEFAULT '' CHECK (length(diubah_oleh) <= 64),
    durasi_latihan_detik  INTEGER CHECK (durasi_latihan_detik IS NULL OR durasi_latihan_detik BETWEEN 300 AND 10800),
    durasi_simulasi_detik INTEGER CHECK (durasi_simulasi_detik IS NULL OR durasi_simulasi_detik BETWEEN 300 AND 10800),
    tanggal_lomba         TEXT    CHECK (tanggal_lomba IS NULL OR (length(tanggal_lomba) = 10 AND tanggal_lomba GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND date(tanggal_lomba) IS tanggal_lomba)),
    nama_lomba            TEXT    CHECK (nama_lomba IS NULL OR length(nama_lomba) BETWEEN 1 AND 60),
    PRIMARY KEY (siswa_id, paket_id),
    FOREIGN KEY (paket_id) REFERENCES lomba_event(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS lomba_hasil_resmi (
    id            INTEGER PRIMARY KEY,
    event_id      TEXT    NOT NULL REFERENCES lomba_event(id),
    siswa_id      INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    hasil         TEXT    NOT NULL CHECK (hasil IN ('emas', 'perak', 'perunggu', 'peserta', 'tidak_ikut')),
    catatan       TEXT    CHECK (catatan IS NULL OR length(catatan) <= 200),
    dicatat_oleh  TEXT    NOT NULL DEFAULT '' CHECK (length(dicatat_oleh) <= 64),
    dicatat_epoch INTEGER NOT NULL,
    UNIQUE (event_id, siswa_id)
);
""" + INDEKS_HASIL_SISWA + "\n"

# Seed event Corexis = nilai `contest_paket.COREXIS_2026_L1` saat migrasi ini ditulis. Dibekukan sebagai SQL literal
# supaya migrasi tidak ikut berubah bila konstanta kode berubah; `test_lomba_event_schema` mengunci kesamaannya.
# INSERT OR IGNORE: perubahan admin (mis. status Arsip) tidak ditimpa oleh siapkan berikutnya.
SEED_EVENT_COREXIS = f"""
INSERT OR IGNORE INTO lomba_event ({_KOLOM_EVENT}, keterangan) VALUES (
    'corexis_l1_matematika', 'Grand Final Corexis 2026 · Matematika Level 1', 'Grand Final Corexis',
    '2026-12-12', 'aktif', 1, 2, 10, 2, 5, 900, 3600, 2, 1, NULL, 0, 'migrasi', 'Penyelenggara Corexis');
"""

# Placeholder arsip untuk paket_id penugasan yang tidak punya event (tidak dibuang; FK baru butuh induknya).
PLACEHOLDER_EVENT_ARSIP = f"""
INSERT OR IGNORE INTO lomba_event ({_KOLOM_EVENT})
SELECT DISTINCT paket_id, paket_id, substr(paket_id, 1, 40), NULL, 'arsip', 1, 2, 10, 2, 5, 900, 3600, 2, 1, NULL, 0,
       'migrasi'
FROM lomba_penugasan WHERE paket_id NOT IN (SELECT id FROM lomba_event);
"""

SKEMA_LOMBA = _DDL_LOMBA + SEED_EVENT_COREXIS


def _ddl(tabel: str) -> str:
    """DDL `CREATE TABLE IF NOT EXISTS <tabel>` dari SKEMA_LOMBA (satu sumber)."""
    header = f"CREATE TABLE IF NOT EXISTS {tabel} ("
    awal = SKEMA_LOMBA.index(header)
    return SKEMA_LOMBA[awal:SKEMA_LOMBA.index(");", awal) + 2]


def _ddl_salinan(tabel: str, nama: str) -> str:
    """DDL `tabel` dari SKEMA_LOMBA dengan nama tabel `nama` (untuk tabel bangunan ulang)."""
    return _ddl(tabel).replace(f"CREATE TABLE IF NOT EXISTS {tabel} (", f"CREATE TABLE {nama} (", 1)


def _ada_tabel(kon: sqlite3.Connection, nama: str) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (nama,)).fetchone() is not None


def _periksa_transaksi(kon: sqlite3.Connection) -> None:
    if not kon.in_transaction or kon.execute("PRAGMA foreign_keys").fetchone()[0]:
        raise sqlite3.IntegrityError("migrasi lomba_event membutuhkan transaksi migrasi dengan FK nonaktif")


def _jumlah_kolom_pk(kon: sqlite3.Connection) -> int:
    """Jumlah kolom PK `lomba_penugasan` (1 = bentuk lama `siswa_id` saja; 2 = bentuk per event)."""
    return sum(1 for kolom in kon.execute("PRAGMA table_info(lomba_penugasan)") if kolom[5] > 0)


def _ddl_soal(nama: str) -> str:
    """DDL `lomba_soal` dari SKEMA_LOMBA (satu sumber), dengan nama tabel `nama`."""
    return _ddl_salinan("lomba_soal", nama)


def _soal_perlu_diperlebar(sql: str) -> bool:
    """True bila DDL `lomba_soal` masih CHECK nomor 1..10 ATAU posisi kunci -1..3 (sebelum 5 pilihan SASMO)."""
    return _CHECK_NOMOR_LAMA in sql or POLA_POSISI_LAMA.search(sql) is not None


def perlebar_nomor_soal(kon: sqlite3.Connection) -> bool:
    """Bangun ulang `lomba_soal` bila CHECK nomor masih 1..10 atau posisi kunci masih -1..3; True bila dibangun ulang.

    Idempoten. Satu rebuild membawa DDL terbaru (nomor 1..35, posisi -1..4) untuk kedua keadaan lama.

    Wajib dipanggil di dalam transaksi migrasi dengan foreign key NONAKTIF (`database.siapkan`): `lomba_jawaban`
    punya FK ON DELETE CASCADE ke tabel ini, jadi DROP dengan FK hidup akan menghapus semua jawaban. Urutan: buat
    tabel baru, salin semua baris dengan kolom eksplisit, DROP lama, RENAME baru (bukan rename lama lebih dulu,
    karena SQLite modern menulis ulang FK anak ke tabel yang di-rename). Jumlah baris dan `foreign_key_check`
    diperiksa sebelum kembali; gagal di mana pun -> exception, pemanggil menggulung balik seluruh transaksi.
    """
    baris = kon.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'lomba_soal'").fetchone()
    if baris is None or not _soal_perlu_diperlebar(baris[0]):
        return False
    if not kon.in_transaction or kon.execute("PRAGMA foreign_keys").fetchone()[0]:
        raise sqlite3.IntegrityError("perlebar lomba_soal membutuhkan transaksi migrasi dengan FK nonaktif")
    jumlah_soal = kon.execute("SELECT COUNT(*) FROM lomba_soal").fetchone()[0]
    jumlah_jawaban = kon.execute("SELECT COUNT(*) FROM lomba_jawaban").fetchone()[0]
    kon.execute(_ddl_soal("lomba_soal_baru"))
    kon.execute(f"INSERT INTO lomba_soal_baru ({_KOLOM_SOAL}) SELECT {_KOLOM_SOAL} FROM lomba_soal")
    kon.execute("DROP TABLE lomba_soal")
    kon.execute("ALTER TABLE lomba_soal_baru RENAME TO lomba_soal")
    if (kon.execute("SELECT COUNT(*) FROM lomba_soal").fetchone()[0] != jumlah_soal
            or kon.execute("SELECT COUNT(*) FROM lomba_jawaban").fetchone()[0] != jumlah_jawaban):
        raise sqlite3.IntegrityError("perlebar lomba_soal mengubah jumlah baris")
    if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise sqlite3.IntegrityError("perlebar lomba_soal meninggalkan foreign key rusak")
    return True


def perlebar_penugasan_event(kon: sqlite3.Connection) -> bool:
    """Siapkan `lomba_event` lalu bangun ulang `lomba_penugasan` ke PK (siswa_id, paket_id); True bila dibangun ulang.

    Idempoten. Wajib dipanggil di dalam transaksi migrasi dengan FK nonaktif, setelah `migrasi` (kolom penugasan
    sudah lengkap) dan `perlebar_nomor_soal`. Dipanggil juga untuk DB baru (tabel belum ada): seed dan
    `lomba_event` tetap dibuat sebelum SKEMA. Urutan: tabel event + seed Corexis, placeholder arsip untuk paket tak
    dikenal (FK baru membutuhkan induknya), lalu rebuild hanya bila PK masih satu kolom. Jumlah baris dan
    `foreign_key_check` diperiksa; gagal -> exception, pemanggil menggulung balik transaksi.
    """
    _periksa_transaksi(kon)
    kon.execute(_ddl("lomba_event"))
    kon.execute(SEED_EVENT_COREXIS)
    if not _ada_tabel(kon, "lomba_penugasan"):
        return False
    kon.execute(PLACEHOLDER_EVENT_ARSIP)
    if _jumlah_kolom_pk(kon) != 1:
        return False
    jumlah = kon.execute("SELECT COUNT(*) FROM lomba_penugasan").fetchone()[0]
    kon.execute(_ddl_salinan("lomba_penugasan", "lomba_penugasan_baru"))
    kon.execute(f"INSERT INTO lomba_penugasan_baru ({_KOLOM_PENUGASAN}) SELECT {_KOLOM_PENUGASAN} FROM lomba_penugasan")
    kon.execute("DROP TABLE lomba_penugasan")
    kon.execute("ALTER TABLE lomba_penugasan_baru RENAME TO lomba_penugasan")
    if kon.execute("SELECT COUNT(*) FROM lomba_penugasan").fetchone()[0] != jumlah:
        raise sqlite3.IntegrityError("perlebar lomba_penugasan mengubah jumlah baris")
    if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise sqlite3.IntegrityError("perlebar lomba_penugasan meninggalkan foreign key rusak")
    return True


PENANDA_TIDAK_IKUT = "'tidak_ikut'"
SQL_SKEMA_HASIL = "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'lomba_hasil_resmi'"
_KOLOM_HASIL = "id, event_id, siswa_id, hasil, catatan, dicatat_oleh, dicatat_epoch"


def hasil_menerima_tidak_ikut(kon: sqlite3.Connection) -> bool:
    """True bila CHECK `lomba_hasil_resmi.hasil` sudah memuat 'tidak_ikut' (bentuk setelah `perlebar_hasil_resmi`)."""
    baris = kon.execute(SQL_SKEMA_HASIL).fetchone()
    return baris is not None and PENANDA_TIDAK_IKUT in baris[0]


def perlebar_hasil_resmi(kon: sqlite3.Connection) -> bool:
    """Bangun ulang `lomba_hasil_resmi` agar CHECK `hasil` menerima 'tidak_ikut'; True bila dibangun ulang. Idempoten.

    Wajib dipanggil di dalam transaksi migrasi dengan FK nonaktif, seperti `perlebar_penugasan_event`. Isi dan `id`
    baris dipertahankan; indeks siswa dibuat ulang. Jumlah baris dan `foreign_key_check` diperiksa; gagal -> exception.
    """
    baris = kon.execute(SQL_SKEMA_HASIL).fetchone()
    if baris is None or PENANDA_TIDAK_IKUT in baris[0]:
        return False
    _periksa_transaksi(kon)
    jumlah = kon.execute("SELECT COUNT(*) FROM lomba_hasil_resmi").fetchone()[0]
    kon.execute(_ddl_salinan("lomba_hasil_resmi", "lomba_hasil_resmi_baru"))
    kon.execute(f"INSERT INTO lomba_hasil_resmi_baru ({_KOLOM_HASIL}) SELECT {_KOLOM_HASIL} FROM lomba_hasil_resmi")
    kon.execute("DROP TABLE lomba_hasil_resmi")
    kon.execute("ALTER TABLE lomba_hasil_resmi_baru RENAME TO lomba_hasil_resmi")
    kon.execute(INDEKS_HASIL_SISWA)
    if kon.execute("SELECT COUNT(*) FROM lomba_hasil_resmi").fetchone()[0] != jumlah:
        raise sqlite3.IntegrityError("perlebar lomba_hasil_resmi mengubah jumlah baris")
    if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise sqlite3.IntegrityError("perlebar lomba_hasil_resmi meninggalkan foreign key rusak")
    return True

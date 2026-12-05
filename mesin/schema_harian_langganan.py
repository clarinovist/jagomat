"""Skema langganan Latihan Harian (F5): enam tabel aditif dan idempoten di DB belajar, tanpa migrasi.

Namespace `harian_` (di luar `lomba_`, `langganan_`, `paket_`, `pesanan_`, `transfer_`; F4 memakai
`harian_sesi/soal/jawaban`). Dijalankan tiap `database.siapkan`, jadi semuanya `IF NOT EXISTS`.

Semua tabel append-only (trigger ABORT atas UPDATE/DELETE dan replace-guard); koreksi hanya lewat baris baru.
Status TIDAK disimpan, diturunkan dari fakta:

* `harian_order`      satu pembelian paket oleh satu anak (nominal paket dikunci CHECK, bukan dari klien);
* `harian_tagihan`    kode unik + nominal transfer order (1:1);
* `harian_bukti`      metadata berkas bukti (isi berkas di folder khusus, di luar DB);
* `harian_verifikasi` keputusan admin setuju/tolak atas bukti terbaru;
* `harian_akses`      masa aktif langganan; baris hanya sah bila ada verifikasi setuju untuk order yang sama;
* `harian_bukti_hapus` penanda berkas bukti sudah dihapus retensi 30 hari (`harian_bukti_retensi`); tabel
  terpisah supaya `harian_bukti` tetap tak berubah, dan hanya bukti yang sudah diputuskan yang bisa ditandai.
* `harian_refund`   catatan uang kembali (satu per order lunas); `berlaku` = waktu dicatat. Akses order itu
  berakhir di `min(berakhir, berlaku)` (`harian_langganan_akses`). Nominal NULL = penuh, 1..tagihan-1 = sebagian.

Ledger keuangan ini dipertahankan saat keluarga dihapus (siswa hanya dianonimkan); FK ke `siswa` RESTRICT.
Dua trigger penting lapis kedua: tepat satu order terbuka per anak, dan akses tanpa verifikasi setuju ditolak DB.
"""
import sqlite3

import harian_langganan_dasar as h
import harga_aturan as _harga
import schema_pesanan as _sp
from schema_transfer import BATAS_ALASAN, BATAS_UKURAN_BUKTI, MIME_BUKTI

_WAKTU = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'"
_HEX = "NOT GLOB '*[^0-9a-f]*'"
_PELAKU = "NOT GLOB '*[^A-Za-z0-9_.-]*'"
_PAKET = ",".join("'%s'" % k for k in h.PAKET)
# Harga order: rentang dan kelipatan saja (harga paket bisa diatur admin lewat Pengaturan les; keputusan Pemilik 30 Nov 2026).
# Harga yang berlaku dibaca server saat order dibuat dan dikunci di baris order (snapshot); CHECK ini hanya batas kewajaran.
_HARGA = "rupiah BETWEEN %d AND %d AND rupiah %% %d = 0" % (_harga.HARGA_MIN, _harga.HARGA_MAKS, _harga.KELIPATAN)
_MIME = ",".join("'%s'" % m for m in MIME_BUKTI)
_CATATAN = ",".join("'%s'" % k for k in _sp.CATATAN_REFUND)
REFUND_KODE_TEKS = "lainnya"
REFUND_TEKS_MIN = 3
REFUND_TEKS_MAKS = 200

_TABEL = """
CREATE TABLE IF NOT EXISTS harian_order (
    id TEXT PRIMARY KEY CHECK(length(id)=36 AND substr(id,1,4)='hor_' AND substr(id,5) {hex}),
    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE RESTRICT,
    paket TEXT NOT NULL CHECK(paket IN ({paket})),
    rupiah INTEGER NOT NULL,
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),
    kedaluwarsa TEXT NOT NULL CHECK(kedaluwarsa GLOB {waktu} AND kedaluwarsa>dibuat),
    CHECK({harga})
);
CREATE TABLE IF NOT EXISTS harian_tagihan (
    order_id TEXT PRIMARY KEY REFERENCES harian_order(id) ON DELETE RESTRICT,
    kode_unik INTEGER NOT NULL CHECK(kode_unik BETWEEN {kode_min} AND {kode_maks}),
    nominal_transfer INTEGER NOT NULL,
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS harian_bukti (
    id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES harian_tagihan(order_id) ON DELETE RESTRICT,
    berkas TEXT NOT NULL UNIQUE CHECK(length(berkas)=32 AND berkas {hex}),
    mime TEXT NOT NULL CHECK(mime IN ({mime})),
    ukuran INTEGER NOT NULL CHECK(ukuran BETWEEN 1 AND {ukuran_maks}),
    sha256 TEXT NOT NULL CHECK(length(sha256)=64 AND sha256 {hex}),
    diunggah TEXT NOT NULL CHECK(diunggah GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS harian_verifikasi (
    id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES harian_tagihan(order_id) ON DELETE RESTRICT,
    keputusan TEXT NOT NULL CHECK(keputusan IN ('setuju','tolak')),
    admin_id TEXT NOT NULL CHECK(length(admin_id) BETWEEN 1 AND 64 AND admin_id {pelaku}),
    alasan TEXT CHECK(alasan IS NULL OR length(alasan) BETWEEN 1 AND {alasan_maks}),
    bukti_hingga_id INTEGER NOT NULL REFERENCES harian_bukti(id) ON DELETE RESTRICT,
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),
    CHECK((keputusan='tolak')=(alasan IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS harian_akses (
    id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL UNIQUE REFERENCES harian_order(id) ON DELETE RESTRICT,
    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE RESTRICT,
    verifikasi_id INTEGER NOT NULL UNIQUE REFERENCES harian_verifikasi(id) ON DELETE RESTRICT,
    mulai TEXT NOT NULL CHECK(mulai GLOB {waktu}),
    berakhir TEXT NOT NULL CHECK(berakhir GLOB {waktu} AND berakhir>mulai),
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS harian_bukti_hapus (
    bukti_id INTEGER PRIMARY KEY REFERENCES harian_bukti(id) ON DELETE RESTRICT,
    dihapus TEXT NOT NULL CHECK(dihapus GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS harian_refund (
    id INTEGER PRIMARY KEY,
    order_id TEXT NOT NULL UNIQUE REFERENCES harian_order(id) ON DELETE RESTRICT,
    operasi_id TEXT NOT NULL UNIQUE CHECK(length(operasi_id) BETWEEN 8 AND 64 AND operasi_id {pelaku}),
    catatan_kode TEXT NOT NULL CHECK(catatan_kode IN ({catatan})),
    keterangan TEXT CHECK(keterangan IS NULL OR length(keterangan) BETWEEN {alasan_teks_min} AND {alasan_teks_maks}),
    nominal INTEGER CHECK(nominal IS NULL OR nominal >= 1),
    berlaku TEXT NOT NULL CHECK(berlaku GLOB {waktu}),
    dicatat_oleh TEXT NOT NULL CHECK(length(dicatat_oleh) BETWEEN 1 AND 64 AND dicatat_oleh {pelaku}),
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),
    CHECK((catatan_kode='lainnya')=(keterangan IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_harian_order_siswa ON harian_order(siswa_id, dibuat);
CREATE INDEX IF NOT EXISTS idx_harian_bukti_order ON harian_bukti(order_id, id);
CREATE INDEX IF NOT EXISTS idx_harian_akses_siswa ON harian_akses(siswa_id, berakhir);
""".format(hex=_HEX, waktu=_WAKTU, paket=_PAKET, harga=_HARGA, kode_min=h.KODE_MIN, kode_maks=h.KODE_MAKS,
           mime=_MIME, ukuran_maks=BATAS_UKURAN_BUKTI, pelaku=_PELAKU, alasan_maks=BATAS_ALASAN,
           catatan=_CATATAN, alasan_teks_min=REFUND_TEKS_MIN, alasan_teks_maks=REFUND_TEKS_MAKS)

TABEL = ("harian_order", "harian_tagihan", "harian_bukti", "harian_verifikasi", "harian_akses", "harian_bukti_hapus",
         "harian_refund")

# Kunci unik per tabel untuk replace-guard (INSERT OR REPLACE menghapus baris lama tanpa memicu trigger DELETE).
_KUNCI = {
    "harian_order": ("id=NEW.id",),
    "harian_tagihan": ("order_id=NEW.order_id",),
    "harian_bukti": ("(NEW.id IS NOT NULL AND id=NEW.id)", "berkas=NEW.berkas"),
    "harian_verifikasi": ("(NEW.id IS NOT NULL AND id=NEW.id)",),
    "harian_akses": ("(NEW.id IS NOT NULL AND id=NEW.id)", "order_id=NEW.order_id",
                     "verifikasi_id=NEW.verifikasi_id"),
    "harian_bukti_hapus": ("bukti_id=NEW.bukti_id",),
    "harian_refund": ("(NEW.id IS NOT NULL AND id=NEW.id)", "order_id=NEW.order_id", "operasi_id=NEW.operasi_id"),
}

# Bukti terbaru yang belum diputuskan: id bukti lebih besar dari keputusan terakhir untuk order itu.
SQL_BELUM_DIPUTUSKAN = ("EXISTS(SELECT 1 FROM harian_bukti b WHERE b.order_id=o.id AND b.id>COALESCE("
                     "(SELECT MAX(v.bukti_hingga_id) FROM harian_verifikasi v WHERE v.order_id=o.id),0))")
SQL_SUDAH_LUNAS = "EXISTS(SELECT 1 FROM harian_verifikasi v WHERE v.order_id=o.id AND v.keputusan='setuju')"

# (nama trigger, tabel, kondisi abort, pesan)
_ATURAN = (
    ("harian_tagihan_nominal", "harian_tagihan",
     "NEW.nominal_transfer IS NOT (SELECT rupiah FROM harian_order WHERE id=NEW.order_id)+NEW.kode_unik",
     "nominal tagihan langganan tidak cocok dengan order"),
    ("harian_order_satu_terbuka", "harian_order",
     "EXISTS(SELECT 1 FROM harian_order o WHERE o.siswa_id=NEW.siswa_id AND NOT %s AND (o.kedaluwarsa>NEW.dibuat OR %s))"
     % (SQL_SUDAH_LUNAS, SQL_BELUM_DIPUTUSKAN), "anak sudah punya tagihan langganan yang masih terbuka"),
    ("harian_bukti_batas", "harian_bukti",
     "(SELECT COUNT(*) FROM harian_bukti WHERE order_id=NEW.order_id)>=5", "batas bukti langganan tercapai"),
    ("harian_bukti_jendela", "harian_bukti",
     "NEW.diunggah>=(SELECT kedaluwarsa FROM harian_order WHERE id=NEW.order_id)",
     "bukti langganan di luar jendela bayar"),
    ("harian_bukti_setelah_lunas", "harian_bukti",
     "EXISTS(SELECT 1 FROM harian_verifikasi WHERE order_id=NEW.order_id AND keputusan='setuju')",
     "bukti langganan setelah lunas"),
    ("harian_verifikasi_bukti_terbaru", "harian_verifikasi",
     "NEW.bukti_hingga_id IS NOT (SELECT MAX(id) FROM harian_bukti WHERE order_id=NEW.order_id)",
     "keputusan langganan harus atas bukti terbaru"),
    ("harian_verifikasi_bukti_baru", "harian_verifikasi",
     "NEW.bukti_hingga_id<=COALESCE((SELECT MAX(bukti_hingga_id) FROM harian_verifikasi "
     "WHERE order_id=NEW.order_id),0)", "keputusan langganan tanpa bukti baru"),
    ("harian_verifikasi_satu_setuju", "harian_verifikasi",
     "EXISTS(SELECT 1 FROM harian_verifikasi WHERE order_id=NEW.order_id AND keputusan='setuju')",
     "order langganan sudah punya keputusan setuju"),
    ("harian_akses_verifikasi", "harian_akses",
     "NOT EXISTS(SELECT 1 FROM harian_verifikasi WHERE id=NEW.verifikasi_id AND order_id=NEW.order_id "
     "AND keputusan='setuju')", "akses langganan tanpa verifikasi setuju"),
    ("harian_bukti_hapus_putusan", "harian_bukti_hapus",
     "NOT EXISTS(SELECT 1 FROM harian_verifikasi v WHERE v.bukti_hingga_id>=NEW.bukti_id "
     "AND v.order_id=(SELECT order_id FROM harian_bukti WHERE id=NEW.bukti_id))",
     "bukti langganan belum diputuskan"),
    ("harian_akses_siswa", "harian_akses",
     "NEW.siswa_id IS NOT (SELECT siswa_id FROM harian_order WHERE id=NEW.order_id)",
     "akses langganan bukan untuk anak pemilik order"),
    ("harian_refund_wajib_akses", "harian_refund",
     "NOT EXISTS(SELECT 1 FROM harian_akses WHERE order_id=NEW.order_id)",
     "refund langganan tanpa akses lunas"),
    ("harian_refund_nominal_tagihan", "harian_refund",
     "NEW.nominal IS NOT NULL AND NEW.nominal>=(SELECT rupiah FROM harian_order WHERE id=NEW.order_id)",
     "nominal refund langganan tidak kurang dari tagihan"),
)


def _trigger(nama, tabel, kondisi, pesan):
    return ("CREATE TRIGGER IF NOT EXISTS {nama} BEFORE INSERT ON {tabel}\nWHEN {kondisi}\n"
            "BEGIN SELECT RAISE(ABORT, '{pesan}'); END;\n").format(
                nama=nama, tabel=tabel, kondisi=kondisi, pesan=pesan)


def _ledger(tabel):
    ddl = ""
    for aksi in ("update", "delete"):
        ddl += ("CREATE TRIGGER IF NOT EXISTS {t}_tolak_{a} BEFORE {A} ON {t}\n"
                "BEGIN SELECT RAISE(ABORT, 'ledger langganan immutable'); END;\n").format(
                    t=tabel, a=aksi, A=aksi.upper())
    cocok = " OR ".join(_KUNCI[tabel])
    return ddl + _trigger(tabel + "_tolak_replace", tabel,
                          "EXISTS(SELECT 1 FROM %s WHERE %s)" % (tabel, cocok), "ledger langganan duplikat")


def _bangun():
    ddl = _TABEL
    for tabel in TABEL:
        ddl += _ledger(tabel)
    for aturan in _ATURAN:
        ddl += _trigger(*aturan)
    return ddl


SKEMA_HARIAN_LANGGANAN = _bangun()


# --- melonggarkan CHECK harga `harian_order` pada DB lama -------------------------------------------------------
_KOLOM_ORDER = "id, siswa_id, paket, rupiah, dibuat, kedaluwarsa"
# Hanya trigger milik skema langganan ini (bukan semua `harian_*`: tabel sesi Latihan Harian punya trigger sendiri).
_NAMA_TRIGGER = tuple("%s_tolak_%s" % (t, a) for t in TABEL for a in ("update", "delete", "replace")) + tuple(
    aturan[0] for aturan in _ATURAN)
_PENANDA_HARGA_BARU = "rupiah BETWEEN"


def _ddl_order(nama):
    awal = _TABEL.index("CREATE TABLE IF NOT EXISTS harian_order (")
    akhir = _TABEL.index(");", awal) + 2
    return _TABEL[awal:akhir].replace("CREATE TABLE IF NOT EXISTS harian_order (", "CREATE TABLE %s (" % nama, 1)


def perlebar_harga_order(kon):
    """Bangun ulang `harian_order` bila CHECK harganya masih pasangan (paket, rupiah) tetap; True bila dibangun ulang.

    DB produksi dibuat dengan CHECK lama, dan `CREATE TABLE IF NOT EXISTS` tidak mengubahnya, padahal harga paket kini
    bisa diatur admin (Pengaturan les). Idempoten: tabel yang sudah memakai rentang harga dilewati.

    Wajib dipanggil di dalam transaksi migrasi dengan foreign key NONAKTIF (`database.siapkan`), sama dengan
    `schema_lomba.perlebar_nomor_soal`: `harian_tagihan` dan `harian_akses` punya FK ke tabel ini. Urutan: buang trigger
    `harian_*` (SQLite menolak RENAME bila trigger memuat tabel yang sedang tidak ada; hanya trigger skema ini, lihat `_NAMA_TRIGGER`; semuanya dibuat ulang oleh
    SKEMA yang dijalankan `siapkan` sesudahnya, `IF NOT EXISTS`), buat tabel baru, salin semua baris dengan kolom
    eksplisit, DROP lama, RENAME baru. Jumlah baris tiga tabel dan `foreign_key_check` diperiksa sebelum kembali;
    gagal di mana pun -> exception dan pemanggil menggulung balik seluruh transaksi. Baris lama tidak berubah.
    """
    baris = kon.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'harian_order'").fetchone()
    if baris is None or _PENANDA_HARGA_BARU in baris[0]:
        return False
    if not kon.in_transaction or kon.execute("PRAGMA foreign_keys").fetchone()[0]:
        raise sqlite3.IntegrityError("perlebar harian_order membutuhkan transaksi migrasi dengan FK nonaktif")
    sebelum = tuple(kon.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
                    for t in ("harian_order", "harian_tagihan", "harian_akses"))
    for nama in _NAMA_TRIGGER:
        kon.execute('DROP TRIGGER IF EXISTS "%s"' % nama)
    kon.execute(_ddl_order("harian_order_baru"))
    kon.execute("INSERT INTO harian_order_baru (%s) SELECT %s FROM harian_order" % (_KOLOM_ORDER, _KOLOM_ORDER))
    kon.execute("DROP TABLE harian_order")
    kon.execute("ALTER TABLE harian_order_baru RENAME TO harian_order")
    sesudah = tuple(kon.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
                    for t in ("harian_order", "harian_tagihan", "harian_akses"))
    if sesudah != sebelum:
        raise sqlite3.IntegrityError("perlebar harian_order mengubah jumlah baris")
    if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise sqlite3.IntegrityError("perlebar harian_order meninggalkan foreign key rusak")
    return True

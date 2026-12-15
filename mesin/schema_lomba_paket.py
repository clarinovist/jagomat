"""Skema Paket Lomba (Lomba berbayar): tabel `lombapaket_*` aditif dan idempoten di DB belajar, tanpa migrasi.

Awalan `lombapaket_` disengaja: `paket_*` dipakai namespace langganan lama (preflight deploy menolaknya di DB belajar),
sedangkan `lomba_*` adalah data belajar anak yang dihapus bersama keluarga. Di DB belajar, bukan admin-control.db, supaya
persetujuan bayar dan `lomba_penugasan` bisa ditulis dalam SATU transaksi. Dijalankan tiap `database.siapkan`, jadi semua
objek `IF NOT EXISTS`.

* `lombapaket_katalog`  paket per event yang diisi admin: nama, jumlah pertemuan, harga penuh, harga upgrade. Baris boleh
  diubah (pembelian menyimpan salinan nilainya sendiri), tetapi tidak dihapus dan tidak pindah event; paket yang tidak
  dijual lagi diarsipkan. `revisi` naik tiap perubahan supaya form lama tidak menimpa harga baru.
* Ledger pembelian append-only (`lombapaket_order/tagihan/bukti/verifikasi/bukti_hapus/refund`): order menyimpan salinan
  nama, jumlah pertemuan, dan harga katalog saat dibuat (dicocokkan trigger). Lunas = ada verifikasi setuju; tidak ada
  kolom status. Dipertahankan saat keluarga dihapus (FK `siswa` RESTRICT; siswa hanya dianonimkan).
* `lomba_akses_manual`  akses gratis yang diberikan admin: alasan, pemberi, waktu, dan pencabutan. Terhapus bersama anak.
"""
import harga_aturan as _harga
import schema_pesanan as _sp
import schema_transfer as _tr

PERTEMUAN_MIN = 1
PERTEMUAN_MAKS = 24
NAMA_MAKS = 60
STATUS_AKTIF = "aktif"
STATUS_ARSIP = "arsip"
STATUS_SAH = (STATUS_AKTIF, STATUS_ARSIP)

_WAKTU = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'"


def _cek_harga(kolom):
    return "typeof({k})='integer' AND {k} BETWEEN {a} AND {b} AND {k} % {c} = 0".format(
        k=kolom, a=_harga.HARGA_MIN, b=_harga.HARGA_MAKS, c=_harga.KELIPATAN)


_KATALOG = """
CREATE TABLE IF NOT EXISTS lombapaket_katalog (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT    NOT NULL REFERENCES lomba_event(id) ON DELETE RESTRICT,
    nama          TEXT    NOT NULL COLLATE NOCASE CHECK (length(nama) BETWEEN 1 AND {nama}),
    pertemuan     INTEGER NOT NULL CHECK (typeof(pertemuan)='integer' AND pertemuan BETWEEN {pmin} AND {pmaks}),
    harga         INTEGER NOT NULL CHECK ({harga}),
    harga_upgrade INTEGER NOT NULL CHECK ({upgrade}),
    status        TEXT    NOT NULL CHECK (status IN ('aktif','arsip')),
    revisi        INTEGER NOT NULL DEFAULT 1 CHECK (revisi >= 1),
    diubah        TEXT    NOT NULL CHECK (diubah GLOB {waktu}),
    diubah_oleh   TEXT    NOT NULL CHECK (length(diubah_oleh) BETWEEN 1 AND 64),
    CHECK (harga_upgrade <= harga),
    UNIQUE (event_id, nama)
);
CREATE TRIGGER IF NOT EXISTS lombapaket_katalog_tolak_delete BEFORE DELETE ON lombapaket_katalog
BEGIN SELECT RAISE(ABORT, 'paket lomba tidak dihapus; arsipkan'); END;
CREATE TRIGGER IF NOT EXISTS lombapaket_katalog_event_tetap BEFORE UPDATE OF id, event_id ON lombapaket_katalog
BEGIN SELECT RAISE(ABORT, 'paket lomba tidak pindah event'); END;
""".format(nama=NAMA_MAKS, pmin=PERTEMUAN_MIN, pmaks=PERTEMUAN_MAKS, harga=_cek_harga("harga"),
           upgrade=_cek_harga("harga_upgrade"), waktu=_WAKTU)

# --- ledger pembelian (append-only, pola `schema_harian_langganan`) ------------------------------------------------
JENIS_PENUH = "penuh"
JENIS_UPGRADE = "upgrade"
TABEL = ("lombapaket_order", "lombapaket_tagihan", "lombapaket_bukti", "lombapaket_verifikasi",
         "lombapaket_bukti_hapus", "lombapaket_refund")
_HEX = "NOT GLOB '*[^0-9a-f]*'"
_PELAKU = "NOT GLOB '*[^A-Za-z0-9_.-]*'"

_LEDGER = """
CREATE TABLE IF NOT EXISTS lombapaket_order (
    id          TEXT    PRIMARY KEY CHECK (length(id)=36 AND substr(id,1,4)='lor_' AND substr(id,5) {hex}),
    siswa_id    INTEGER NOT NULL REFERENCES siswa(id) ON DELETE RESTRICT,
    event_id    TEXT    NOT NULL REFERENCES lomba_event(id) ON DELETE RESTRICT,
    katalog_id  INTEGER NOT NULL REFERENCES lombapaket_katalog(id) ON DELETE RESTRICT,
    jenis       TEXT    NOT NULL CHECK (jenis IN ('penuh','upgrade')),
    nama        TEXT    NOT NULL CHECK (length(nama) BETWEEN 1 AND {nama}),
    pertemuan   INTEGER NOT NULL CHECK (typeof(pertemuan)='integer' AND pertemuan BETWEEN {pmin} AND {pmaks}),
    rupiah      INTEGER NOT NULL CHECK ({rupiah}),
    les_order   TEXT    CHECK (les_order IS NULL OR length(les_order) BETWEEN 1 AND 64),
    dibuat      TEXT    NOT NULL CHECK (dibuat GLOB {waktu}),
    kedaluwarsa TEXT    NOT NULL CHECK (kedaluwarsa GLOB {waktu} AND kedaluwarsa > dibuat),
    CHECK ((jenis='upgrade') = (les_order IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS lombapaket_tagihan (
    order_id         TEXT    PRIMARY KEY REFERENCES lombapaket_order(id) ON DELETE RESTRICT,
    kode_unik        INTEGER NOT NULL CHECK (typeof(kode_unik)='integer' AND kode_unik BETWEEN {kode_min} AND {kode_maks}),
    nominal_transfer INTEGER NOT NULL,
    dibuat           TEXT    NOT NULL CHECK (dibuat GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS lombapaket_bukti (
    id       INTEGER PRIMARY KEY,
    order_id TEXT    NOT NULL REFERENCES lombapaket_tagihan(order_id) ON DELETE RESTRICT,
    berkas   TEXT    NOT NULL UNIQUE CHECK (length(berkas)=32 AND berkas {hex}),
    mime     TEXT    NOT NULL CHECK (mime IN ({mime})),
    ukuran   INTEGER NOT NULL CHECK (ukuran BETWEEN 1 AND {ukuran}),
    sha256   TEXT    NOT NULL CHECK (length(sha256)=64 AND sha256 {hex}),
    diunggah TEXT    NOT NULL CHECK (diunggah GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS lombapaket_verifikasi (
    id              INTEGER PRIMARY KEY,
    order_id        TEXT    NOT NULL REFERENCES lombapaket_tagihan(order_id) ON DELETE RESTRICT,
    keputusan       TEXT    NOT NULL CHECK (keputusan IN ('setuju','tolak')),
    admin_id        TEXT    NOT NULL CHECK (length(admin_id) BETWEEN 1 AND 64 AND admin_id {pelaku}),
    alasan          TEXT    CHECK (alasan IS NULL OR length(alasan) BETWEEN 1 AND {alasan}),
    bukti_hingga_id INTEGER NOT NULL REFERENCES lombapaket_bukti(id) ON DELETE RESTRICT,
    dibuat          TEXT    NOT NULL CHECK (dibuat GLOB {waktu}),
    CHECK ((keputusan='tolak') = (alasan IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS lombapaket_bukti_hapus (
    bukti_id INTEGER PRIMARY KEY REFERENCES lombapaket_bukti(id) ON DELETE RESTRICT,
    dihapus  TEXT    NOT NULL CHECK (dihapus GLOB {waktu})
);
CREATE TABLE IF NOT EXISTS lombapaket_refund (
    id           INTEGER PRIMARY KEY,
    order_id     TEXT    NOT NULL UNIQUE REFERENCES lombapaket_order(id) ON DELETE RESTRICT,
    operasi_id   TEXT    NOT NULL UNIQUE CHECK (length(operasi_id) BETWEEN 8 AND 64 AND operasi_id {pelaku}),
    catatan_kode TEXT    NOT NULL CHECK (catatan_kode IN ({catatan})),
    keterangan   TEXT    CHECK (keterangan IS NULL OR length(keterangan) BETWEEN 3 AND 200),
    nominal      INTEGER CHECK (nominal IS NULL OR nominal >= 1),
    dicatat_oleh TEXT    NOT NULL CHECK (length(dicatat_oleh) BETWEEN 1 AND 64 AND dicatat_oleh {pelaku}),
    dibuat       TEXT    NOT NULL CHECK (dibuat GLOB {waktu}),
    CHECK ((catatan_kode='lainnya') = (keterangan IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_lombapaket_order_siswa ON lombapaket_order(siswa_id, dibuat);
CREATE INDEX IF NOT EXISTS idx_lombapaket_bukti_order ON lombapaket_bukti(order_id, id);
CREATE INDEX IF NOT EXISTS idx_lombapaket_verifikasi_order ON lombapaket_verifikasi(order_id, id);
""".format(hex=_HEX, pelaku=_PELAKU, waktu=_WAKTU, nama=NAMA_MAKS, pmin=PERTEMUAN_MIN, pmaks=PERTEMUAN_MAKS,
           rupiah=_cek_harga("rupiah"), kode_min=_tr.KODE_MIN, kode_maks=_tr.KODE_MAKS,
           mime=",".join("'%s'" % m for m in _tr.MIME_BUKTI), ukuran=_tr.BATAS_UKURAN_BUKTI, alasan=_tr.BATAS_ALASAN,
           catatan=",".join("'%s'" % k for k in _sp.CATATAN_REFUND))

# Kunci unik per tabel untuk replace-guard (INSERT OR REPLACE menghapus baris lama tanpa memicu trigger DELETE).
_KUNCI = {
    "lombapaket_order": ("id=NEW.id",),
    "lombapaket_tagihan": ("order_id=NEW.order_id",),
    "lombapaket_bukti": ("(NEW.id IS NOT NULL AND id=NEW.id)", "berkas=NEW.berkas"),
    "lombapaket_verifikasi": ("(NEW.id IS NOT NULL AND id=NEW.id)",),
    "lombapaket_bukti_hapus": ("bukti_id=NEW.bukti_id",),
    "lombapaket_refund": ("(NEW.id IS NOT NULL AND id=NEW.id)", "order_id=NEW.order_id", "operasi_id=NEW.operasi_id"),
}

# Predikat atas alias `o` (lombapaket_order); dipakai store, antrean admin, dan trigger supaya aturannya satu.
SQL_BELUM_DIPUTUSKAN = ("EXISTS(SELECT 1 FROM lombapaket_bukti b WHERE b.order_id=o.id AND b.id>COALESCE("
                        "(SELECT MAX(v.bukti_hingga_id) FROM lombapaket_verifikasi v WHERE v.order_id=o.id),0))")
SQL_SUDAH_LUNAS = "EXISTS(SELECT 1 FROM lombapaket_verifikasi v WHERE v.order_id=o.id AND v.keputusan='setuju')"
SQL_DIREFUND = "EXISTS(SELECT 1 FROM lombapaket_refund r WHERE r.order_id=o.id)"

# (nama trigger, tabel, kondisi abort, pesan)
_ATURAN = (
    ("lombapaket_order_katalog", "lombapaket_order",
     "NOT EXISTS(SELECT 1 FROM lombapaket_katalog k WHERE k.id=NEW.katalog_id AND k.event_id=NEW.event_id "
     "AND k.status='aktif' AND k.nama=NEW.nama AND k.pertemuan=NEW.pertemuan "
     "AND NEW.rupiah=CASE NEW.jenis WHEN 'upgrade' THEN k.harga_upgrade ELSE k.harga END)",
     "order paket lomba tidak cocok dengan katalog"),
    ("lombapaket_order_satu_terbuka", "lombapaket_order",
     "EXISTS(SELECT 1 FROM lombapaket_order o WHERE o.siswa_id=NEW.siswa_id AND NOT %s AND (o.kedaluwarsa>NEW.dibuat OR %s))"
     % (SQL_SUDAH_LUNAS, SQL_BELUM_DIPUTUSKAN), "anak sudah punya tagihan paket lomba yang terbuka"),
    ("lombapaket_tagihan_nominal", "lombapaket_tagihan",
     "NEW.nominal_transfer IS NOT (SELECT rupiah FROM lombapaket_order WHERE id=NEW.order_id)+NEW.kode_unik",
     "nominal tagihan paket lomba tidak cocok dengan order"),
    ("lombapaket_bukti_batas", "lombapaket_bukti",
     "(SELECT COUNT(*) FROM lombapaket_bukti WHERE order_id=NEW.order_id)>=%d" % _tr.MAKS_BUKTI,
     "batas bukti paket lomba tercapai"),
    ("lombapaket_bukti_jendela", "lombapaket_bukti",
     "NEW.diunggah>=(SELECT kedaluwarsa FROM lombapaket_order WHERE id=NEW.order_id)",
     "bukti paket lomba di luar jendela bayar"),
    ("lombapaket_bukti_setelah_lunas", "lombapaket_bukti",
     "EXISTS(SELECT 1 FROM lombapaket_verifikasi WHERE order_id=NEW.order_id AND keputusan='setuju')",
     "bukti paket lomba setelah lunas"),
    ("lombapaket_verifikasi_bukti_terbaru", "lombapaket_verifikasi",
     "NEW.bukti_hingga_id IS NOT (SELECT MAX(id) FROM lombapaket_bukti WHERE order_id=NEW.order_id)",
     "keputusan paket lomba harus atas bukti terbaru"),
    ("lombapaket_verifikasi_bukti_baru", "lombapaket_verifikasi",
     "NEW.bukti_hingga_id<=COALESCE((SELECT MAX(bukti_hingga_id) FROM lombapaket_verifikasi "
     "WHERE order_id=NEW.order_id),0)", "keputusan paket lomba tanpa bukti baru"),
    ("lombapaket_verifikasi_satu_setuju", "lombapaket_verifikasi",
     "EXISTS(SELECT 1 FROM lombapaket_verifikasi WHERE order_id=NEW.order_id AND keputusan='setuju')",
     "order paket lomba sudah disetujui"),
    ("lombapaket_bukti_hapus_putusan", "lombapaket_bukti_hapus",
     "NOT EXISTS(SELECT 1 FROM lombapaket_verifikasi v WHERE v.bukti_hingga_id>=NEW.bukti_id "
     "AND v.order_id=(SELECT order_id FROM lombapaket_bukti WHERE id=NEW.bukti_id))",
     "bukti paket lomba belum diputuskan"),
    ("lombapaket_refund_wajib_lunas", "lombapaket_refund",
     "NOT EXISTS(SELECT 1 FROM lombapaket_verifikasi WHERE order_id=NEW.order_id AND keputusan='setuju')",
     "refund paket lomba tanpa pelunasan"),
    ("lombapaket_refund_nominal_tagihan", "lombapaket_refund",
     "NEW.nominal IS NOT NULL AND NEW.nominal>=(SELECT rupiah FROM lombapaket_order WHERE id=NEW.order_id)",
     "nominal refund paket lomba tidak kurang dari tagihan"),
)


def _trigger(nama, tabel, kondisi, pesan):
    return ("CREATE TRIGGER IF NOT EXISTS %s BEFORE INSERT ON %s\nWHEN %s\nBEGIN SELECT RAISE(ABORT, '%s'); END;\n"
            % (nama, tabel, kondisi, pesan))


def _tetap(tabel):
    """Trigger tolak UPDATE, DELETE, dan replace untuk satu tabel ledger."""
    ddl = "".join("CREATE TRIGGER IF NOT EXISTS %s_tolak_%s BEFORE %s ON %s\n"
                  "BEGIN SELECT RAISE(ABORT, 'ledger paket lomba immutable'); END;\n" % (tabel, a, a.upper(), tabel)
                  for a in ("update", "delete"))
    return ddl + _trigger(tabel + "_tolak_replace", tabel, "EXISTS(SELECT 1 FROM %s WHERE %s)"
                          % (tabel, " OR ".join(_KUNCI[tabel])), "ledger paket lomba duplikat")


# Akses gratis dari admin (P-b). Awalan `lomba_`: ikut terhapus bersama anak (alasan adalah teks bebas). Isi tidak berubah
# sesudah dicatat; satu-satunya perubahan = dicabut sekali. Satu akses berjalan per anak per event.
ALASAN_MIN = 3
ALASAN_MAKS = 200
_MANUAL = """
CREATE TABLE IF NOT EXISTS lomba_akses_manual (
    id           INTEGER PRIMARY KEY,
    siswa_id     INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    event_id     TEXT    NOT NULL REFERENCES lomba_event(id) ON DELETE RESTRICT,
    alasan       TEXT    NOT NULL CHECK (length(trim(alasan)) BETWEEN {amin} AND {amaks}),
    oleh         TEXT    NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64 AND oleh {pelaku}),
    dibuat       TEXT    NOT NULL CHECK (dibuat GLOB {waktu}),
    dicabut      TEXT    CHECK (dicabut IS NULL OR dicabut GLOB {waktu}),
    dicabut_oleh TEXT    CHECK (dicabut_oleh IS NULL OR (length(dicabut_oleh) BETWEEN 1 AND 64 AND dicabut_oleh {pelaku})),
    CHECK ((dicabut IS NULL) = (dicabut_oleh IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_lomba_akses_manual_berjalan ON lomba_akses_manual(siswa_id, event_id) WHERE dicabut IS NULL;
CREATE TRIGGER IF NOT EXISTS lomba_akses_manual_tetap BEFORE UPDATE ON lomba_akses_manual
WHEN OLD.dicabut IS NOT NULL OR NEW.dicabut IS NULL OR NEW.id IS NOT OLD.id OR NEW.siswa_id IS NOT OLD.siswa_id
  OR NEW.event_id IS NOT OLD.event_id OR NEW.alasan IS NOT OLD.alasan OR NEW.oleh IS NOT OLD.oleh OR NEW.dibuat IS NOT OLD.dibuat
BEGIN SELECT RAISE(ABORT, 'akses lomba manual hanya bisa dicabut sekali'); END;
""".format(amin=ALASAN_MIN, amaks=ALASAN_MAKS, pelaku=_PELAKU, waktu=_WAKTU)

SKEMA_LOMBA_PAKET = (_KATALOG + _LEDGER + _MANUAL + "".join(_tetap(t) for t in TABEL)
                     + "".join(_trigger(*aturan) for aturan in _ATURAN))

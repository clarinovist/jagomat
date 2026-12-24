"""Skema akun orang tua: empat tabel aditif dan idempoten, tanpa migrasi (plan 24 Des 2026, tahap F1 dan F5b).

`ortu_login`: nomor WhatsApp untuk masuk, satu nomor satu akun. Kuncinya `id_akun` dari `sandi.json`. Berbeda dari
`kontak_akun` (nomor tidak unik dan disapu retensi), baris ini mengikuti umur akun.

`ortu_pin`: hash PIN untuk keluar dari mode anak (format `auth.buat_hash`; PIN mentah tidak pernah disimpan) dan
hitungan gagal beruntun. Hitungannya di basis supaya restart tidak mengulangnya.

`wali_anak`: sambungan akun orang tua ke anak, sekaligus jejaknya. Satu anak maksimal satu wali aktif (satu akun per
keluarga). Pencabutan mengisi tiga kolom `dicabut*` sekali; sesudah itu barisnya beku. Hapus langsung ditolak selama
anaknya masih ada; hapus berantai karena baris `siswa` dihapus diizinkan (pola `pin_orang_tua_jejak`).

`wali_anak.id_akun` sengaja tanpa FK supaya permintaan hapus data bisa dipenuhi: sesudah semua sambungannya dicabut,
baris `ortu_login` (nomor WhatsApp) dan PIN-nya boleh dihapus, sedangkan jejak tinggal menyimpan id acak. Dua trigger
menggantikan FK: menyambungkan butuh akun terdaftar, dan akun yang masih tersambung tidak bisa dihapus.

`ortu_jejak`: jejak append-only tindakan atas akun (setel ulang sandi, ganti nomor, hapus akun). Sambung dan lepas
berjejak di `wali_anak`. Tanpa FK supaya tetap ada sesudah akun dihapus; isinya hanya id acak, pelaku, alasan, dan
waktu, tidak pernah nomor atau sandi.
"""

SKEMA_AKUN_ORTU = """
CREATE TABLE IF NOT EXISTS ortu_login (
    id_akun    TEXT PRIMARY KEY,
    wa         TEXT NOT NULL UNIQUE
        CHECK (length(wa) BETWEEN 11 AND 15
               AND wa GLOB '628*'
               AND wa NOT GLOB '*[^0-9]*'),
    dibuat     TEXT NOT NULL,
    diperbarui TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ortu_pin (
    id_akun        TEXT PRIMARY KEY REFERENCES ortu_login(id_akun) ON DELETE CASCADE,
    garam          TEXT    NOT NULL CHECK (length(garam) > 0),
    kunci          TEXT    NOT NULL CHECK (length(kunci) > 0),
    iterasi        INTEGER NOT NULL CHECK (iterasi >= 1),
    gagal_beruntun INTEGER NOT NULL DEFAULT 0 CHECK (gagal_beruntun BETWEEN 0 AND 5),
    dibuat         TEXT    NOT NULL,
    diperbarui     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS wali_anak (
    id             INTEGER PRIMARY KEY,
    id_akun        TEXT    NOT NULL,
    siswa_id       INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    dibuat         TEXT    NOT NULL,
    oleh           TEXT    NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64),
    alasan         TEXT    NOT NULL CHECK (length(alasan) BETWEEN 1 AND 200),
    dicabut        TEXT,
    dicabut_oleh   TEXT    CHECK (length(dicabut_oleh) BETWEEN 1 AND 64),
    dicabut_alasan TEXT    CHECK (length(dicabut_alasan) BETWEEN 1 AND 200),
    CHECK ((dicabut IS NULL) = (dicabut_oleh IS NULL) AND (dicabut IS NULL) = (dicabut_alasan IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_wali_anak_aktif ON wali_anak(siswa_id) WHERE dicabut IS NULL;
CREATE INDEX IF NOT EXISTS idx_wali_anak_akun ON wali_anak(id_akun);

CREATE TRIGGER IF NOT EXISTS wali_anak_wajib_akun
BEFORE INSERT ON wali_anak
WHEN NOT EXISTS (SELECT 1 FROM ortu_login WHERE id_akun = NEW.id_akun) BEGIN
    SELECT RAISE(ABORT, 'wali_anak: akun orang tua tidak terdaftar');
END;
CREATE TRIGGER IF NOT EXISTS ortu_login_tolak_hapus_tersambung
BEFORE DELETE ON ortu_login
WHEN EXISTS (SELECT 1 FROM wali_anak WHERE id_akun = OLD.id_akun AND dicabut IS NULL) BEGIN
    SELECT RAISE(ABORT, 'ortu_login masih tersambung ke anak');
END;
CREATE TRIGGER IF NOT EXISTS ortu_login_tolak_ubah_id
BEFORE UPDATE OF id_akun ON ortu_login
WHEN NEW.id_akun IS NOT OLD.id_akun BEGIN
    SELECT RAISE(ABORT, 'ortu_login: id_akun tidak bisa diubah');
END;
CREATE TRIGGER IF NOT EXISTS wali_anak_tolak_ubah_inti
BEFORE UPDATE ON wali_anak
WHEN NEW.id IS NOT OLD.id OR NEW.id_akun IS NOT OLD.id_akun OR NEW.siswa_id IS NOT OLD.siswa_id
  OR NEW.dibuat IS NOT OLD.dibuat OR NEW.oleh IS NOT OLD.oleh OR NEW.alasan IS NOT OLD.alasan BEGIN
    SELECT RAISE(ABORT, 'wali_anak: identitas tidak bisa diubah');
END;
CREATE TRIGGER IF NOT EXISTS wali_anak_tolak_ubah_dicabut
BEFORE UPDATE ON wali_anak
WHEN OLD.dicabut IS NOT NULL BEGIN
    SELECT RAISE(ABORT, 'wali_anak: baris yang sudah dicabut tidak bisa diubah');
END;
CREATE TRIGGER IF NOT EXISTS wali_anak_tolak_delete
BEFORE DELETE ON wali_anak
WHEN EXISTS (SELECT 1 FROM siswa WHERE id = OLD.siswa_id) BEGIN
    SELECT RAISE(ABORT, 'wali_anak tidak bisa dihapus selama anaknya ada');
END;

CREATE TABLE IF NOT EXISTS ortu_jejak (
    id      INTEGER PRIMARY KEY,
    id_akun TEXT NOT NULL CHECK (length(id_akun) BETWEEN 1 AND 64),
    aksi    TEXT NOT NULL CHECK (aksi IN ('reset_sandi', 'ganti_wa', 'hapus_akun')),
    oleh    TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64),
    alasan  TEXT NOT NULL CHECK (length(alasan) BETWEEN 1 AND 200),
    dibuat  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ortu_jejak_akun ON ortu_jejak(id_akun);

CREATE TRIGGER IF NOT EXISTS ortu_jejak_tolak_ubah
BEFORE UPDATE ON ortu_jejak BEGIN
    SELECT RAISE(ABORT, 'ortu_jejak hanya boleh ditambah');
END;
CREATE TRIGGER IF NOT EXISTS ortu_jejak_tolak_delete
BEFORE DELETE ON ortu_jejak BEGIN
    SELECT RAISE(ABORT, 'ortu_jejak hanya boleh ditambah');
END;
"""

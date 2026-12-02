"""Skema pendaftaran akun anak: dua tabel aditif dan idempoten, tanpa migrasi.

`persetujuan_daftar_anak`: bukti orang tua/wali menyetujui saat mendaftarkan anak (satu baris per anak;
`versi_notice` = versi notice yang sama dengan `cek_gratis.versi_notice`). Ditulis di transaksi DB yang sama
dengan baris `siswa`. `pin_orang_tua`: hash PIN tirai halaman orang tua (format `auth.buat_hash`: garam,
kunci, iterasi); PIN mentah tidak pernah disimpan. PIN tirai bukan batas keamanan data. Keduanya terikat anak
(`siswa_id`, CASCADE) dan tanpa kolom kontak.

`pin_orang_tua_jejak`: jejak append-only saat admin menghapus PIN tirai (lupa PIN; plan 2 Des 2026). `oleh` = id akun
admin. Hapus langsung ditolak selama anaknya masih ada; hapus berantai karena anaknya dihapus diizinkan (pola
`pindah_siswa`), sehingga hapus anak/keluarga tetap berjalan. Ubah baris selalu ditolak.
"""

SKEMA_DAFTAR_ANAK = """
CREATE TABLE IF NOT EXISTS persetujuan_daftar_anak (
    siswa_id     INTEGER PRIMARY KEY REFERENCES siswa(id) ON DELETE CASCADE,
    versi_notice TEXT NOT NULL CHECK (length(versi_notice) BETWEEN 1 AND 20),
    setuju_pada  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pin_orang_tua (
    siswa_id   INTEGER PRIMARY KEY REFERENCES siswa(id) ON DELETE CASCADE,
    garam      TEXT    NOT NULL CHECK (length(garam) > 0),
    kunci      TEXT    NOT NULL CHECK (length(kunci) > 0),
    iterasi    INTEGER NOT NULL CHECK (iterasi >= 1),
    dibuat     TEXT    NOT NULL,
    diperbarui TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS pin_orang_tua_jejak (
    id       INTEGER PRIMARY KEY,
    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    aksi     TEXT    NOT NULL CHECK (aksi IN ('hapus_admin')),
    oleh     TEXT    NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64),
    dibuat   TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pin_orang_tua_jejak_siswa ON pin_orang_tua_jejak(siswa_id, id);

CREATE TRIGGER IF NOT EXISTS pin_orang_tua_jejak_tolak_delete
BEFORE DELETE ON pin_orang_tua_jejak
WHEN EXISTS (SELECT 1 FROM siswa WHERE id = OLD.siswa_id) BEGIN
    SELECT RAISE(ABORT, 'pin_orang_tua_jejak append-only');
END;
CREATE TRIGGER IF NOT EXISTS pin_orang_tua_jejak_tolak_ubah
BEFORE UPDATE ON pin_orang_tua_jejak BEGIN
    SELECT RAISE(ABORT, 'pin_orang_tua_jejak append-only');
END;
"""

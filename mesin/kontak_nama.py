"""Nama orang tua (admin saja): validasi, simpan, ambil, hapus, dan tampilan samar.

Tabel `kontak_nama` (skema di `schema_contact.SKEMA_KONTAK_NAMA`) menyimpan paling banyak satu nama
per akun pembayar yang punya kontak WhatsApp di `kontak_akun`. Nama hanya diisi admin lewat form
`/admin/siswa/kontak`; tidak pernah tampil ke murid, guru, tautan orang tua, CSV, log, atau layanan AI.

Penulisan memakai transaksi pemanggil dan tidak commit sendiri, supaya nama ikut atomik bersama nomor
WhatsApp atau penghapusan akun. Modul ini tidak mengimpor `kontak_akun` (`kontak_akun` yang memanggil
modul ini saat menghapus), jadi tidak ada siklus impor.
"""
from __future__ import annotations

from auth import id_akun_sah

NAMA_MIN = 2
NAMA_MAKS = 60
DIGIT_MAKS = 5  # enam angka atau lebih (dengan pemisah apa pun) = bentuk nomor, bukan nama
_KARAKTER_ARAH_KONTROL = frozenset(
    chr(kode) for kode in (0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069)
)
_TANDA_SAMAR = "••••"
_TABEL = "kontak_nama"


def _karakter_wajar(nama: str) -> bool:
    return nama.isprintable() and not any(c in _KARAKTER_ARAH_KONTROL for c in nama)


def nama_sah(mentah) -> str:
    """Nama yang sudah dirapikan (spasi tepi dibuang); selain itu ValueError tanpa menggemakan isian.

    Aturan: 2..60 karakter, dapat dicetak, tanpa karakter arah/kontrol, tanpa '@' (bukan email),
    dan paling banyak lima angka di seluruh nama (nomor bersela "0812-3456" tetap ditolak).
    """
    if type(mentah) is not str:
        raise ValueError("nama tidak sah")
    nama = mentah.strip()
    if not NAMA_MIN <= len(nama) <= NAMA_MAKS or "@" in nama or not _karakter_wajar(nama):
        raise ValueError("nama tidak sah")
    if sum(c.isdigit() for c in nama) > DIGIT_MAKS:
        raise ValueError("nama tidak sah")
    return nama


def _periksa_id_akun(id_akun) -> None:
    if not id_akun_sah(id_akun):
        raise ValueError("id_akun tidak sah")


def _tabel_ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (_TABEL,)).fetchone() is not None


def simpan(kon, id_akun, nama, sekarang) -> None:
    """Upsert nama di transaksi pemanggil (tanpa commit). `nama` harus sudah lolos `nama_sah`."""
    _periksa_id_akun(id_akun)
    if type(nama) is not str or nama_sah(nama) != nama:
        raise ValueError("nama belum dirapikan")
    kon.execute(
        """INSERT INTO kontak_nama(id_akun, nama, dibuat, diperbarui) VALUES (?, ?, ?, ?)
           ON CONFLICT(id_akun) DO UPDATE SET
               nama = excluded.nama,
               diperbarui = excluded.diperbarui""",
        (id_akun, nama, sekarang, sekarang),
    )


def ambil(kon, id_akun) -> str | None:
    """Nama orang tua akun, atau None bila belum diisi atau tabel belum ada."""
    _periksa_id_akun(id_akun)
    if not _tabel_ada(kon):
        return None
    baris = kon.execute("SELECT nama FROM kontak_nama WHERE id_akun = ?", (id_akun,)).fetchone()
    return None if baris is None else baris[0]


def hapus(kon, id_akun) -> bool:
    """Hapus nama akun di transaksi pemanggil; True bila ada baris terhapus. Tabel belum ada = False."""
    _periksa_id_akun(id_akun)
    if not _tabel_ada(kon):
        return False
    return kon.execute("DELETE FROM kontak_nama WHERE id_akun = ?", (id_akun,)).rowcount > 0


def hapus_tanpa_kontak(kon) -> int:
    """Sapuan: hapus nama yang tidak lagi punya baris `kontak_akun`. Tabel belum ada = 0."""
    if not _tabel_ada(kon):
        return 0
    return kon.execute(
        "DELETE FROM kontak_nama WHERE id_akun NOT IN (SELECT id_akun FROM kontak_akun)"
    ).rowcount


def samar_nama_wa(nama: str, wa: str) -> str:
    """'Nama · ••••1234': nama orang tua dan empat digit akhir WhatsApp (tampilan admin saja)."""
    angka = "".join(c for c in str(wa) if c.isdigit())
    return "%s · %s%s" % (nama, _TANDA_SAMAR, angka[-4:])

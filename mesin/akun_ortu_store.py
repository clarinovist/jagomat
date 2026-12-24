"""Akun orang tua di `latihan.db`: nomor login, sambungan wali-anak, dan PIN keluar mode anak.

Semua fungsi bekerja di transaksi pemanggil dan tidak commit sendiri. `kon` harus koneksi dengan foreign key aktif
(`database.buka`). PIN mentah dan nomor WhatsApp tidak pernah masuk pesan galat atau log.

Sambungan hanya terbentuk lewat `sambungkan` dengan pelaku dan alasan; nomor WhatsApp yang sama tidak pernah
menyambungkan apa pun, karena nomor belum diverifikasi.

PENTING untuk `periksa_pin`: hitungan salah ikut transaksi pemanggil. Pemanggil harus commit juga saat PIN ditolak;
melempar galat di dalam blok transaksi menggulung hitungan dan membuka tebakan tanpa batas.
"""
from __future__ import annotations

import sqlite3

import auth
import kontak_akun
import pin_orang_tua_store
from daftar_anak_store import waktu_utc

PIN_COCOK = "cocok"
PIN_SALAH = "salah"
PIN_TERKUNCI = "terkunci"
BATAS_GAGAL_PIN = 5

PESAN_NOMOR_TIDAK_SAH = "Nomor WhatsApp tidak sah."
_MAKS_OLEH = 64
_MAKS_ALASAN = 200
_PENGGUNA_PIN = "pin"
JEJAK_RESET_SANDI = "reset_sandi"
JEJAK_GANTI_WA = "ganti_wa"
JEJAK_HAPUS_AKUN = "hapus_akun"


class PenolakanAkunOrtu(ValueError):
    """Permintaan sah bentuknya tetapi ditolak aturan akun orang tua."""


class NomorSudahTerdaftar(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Nomor WhatsApp sudah terdaftar.")


class AkunSudahTerdaftar(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Akun sudah punya nomor login.")


class AkunTidakTerdaftar(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Akun orang tua tidak terdaftar.")


class AkunMasihTersambung(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Akun masih tersambung ke anak.")


class AnakTidakAda(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Data anak tidak ada.")


class AnakSudahPunyaWali(PenolakanAkunOrtu):
    def __init__(self):
        super().__init__("Anak sudah tersambung ke akun orang tua lain.")


def _periksa_id_akun(id_akun) -> None:
    if not auth.id_akun_sah(id_akun):
        raise ValueError("id_akun tidak sah")


def _periksa_siswa_id(siswa_id) -> None:
    if type(siswa_id) is not int or siswa_id <= 0:
        raise ValueError("siswa_id tidak sah")


def _periksa_jejak(oleh, alasan) -> str:
    """Validasi pelaku dan alasan; kembalikan alasan tanpa spasi tepi."""
    if type(oleh) is not str or not 1 <= len(oleh) <= _MAKS_OLEH:
        raise ValueError("pelaku tidak sah")
    bersih = alasan.strip() if type(alasan) is str else ""
    if not 1 <= len(bersih) <= _MAKS_ALASAN:
        raise ValueError("alasan wajib diisi, maksimal %d karakter" % _MAKS_ALASAN)
    return bersih


def _wa_wajib(wa_mentah) -> str:
    wa = kontak_akun.normalisasi_wa(wa_mentah)
    if wa is None:
        raise ValueError(PESAN_NOMOR_TIDAK_SAH)
    return wa


def _login_ada(kon, id_akun: str) -> bool:
    return kon.execute("SELECT 1 FROM ortu_login WHERE id_akun = ?", (id_akun,)).fetchone() is not None


# ── Nomor login ─────────────────────────────────────────────────────────


def daftarkan_login(kon, id_akun: str, wa_mentah, kini: int) -> None:
    """Catat nomor login akun orang tua. Pasangan yang sama persis = tanpa efek (aman diulang)."""
    _periksa_id_akun(id_akun)
    wa = _wa_wajib(wa_mentah)
    waktu = waktu_utc(kini)
    try:
        kon.execute(
            "INSERT INTO ortu_login(id_akun, wa, dibuat, diperbarui) VALUES (?, ?, ?, ?)",
            (id_akun, wa, waktu, waktu),
        )
    except sqlite3.IntegrityError:
        _tolak_pendaftaran(kon, id_akun, wa)


def _tolak_pendaftaran(kon, id_akun: str, wa: str) -> None:
    """Terjemahkan INSERT `ortu_login` yang gagal; diam hanya bila pasangannya sudah tercatat persis."""
    pemegang = id_akun_dari_wa(kon, wa)
    if pemegang == id_akun:
        return
    if pemegang is not None:
        raise NomorSudahTerdaftar() from None
    if _login_ada(kon, id_akun):
        raise AkunSudahTerdaftar() from None
    raise sqlite3.IntegrityError("ortu_login menolak baris") from None


def ganti_wa(kon, id_akun: str, wa_mentah, kini: int) -> None:
    """Ganti nomor login. `kontak_akun` anak diperbarui pemanggil di transaksi yang sama."""
    _periksa_id_akun(id_akun)
    wa = _wa_wajib(wa_mentah)
    try:
        ubah = kon.execute(
            "UPDATE ortu_login SET wa = ?, diperbarui = ? WHERE id_akun = ?",
            (wa, waktu_utc(kini), id_akun),
        )
    except sqlite3.IntegrityError:
        raise NomorSudahTerdaftar() from None
    if ubah.rowcount == 0:
        raise AkunTidakTerdaftar()


def id_akun_dari_wa(kon, wa_mentah) -> str | None:
    """Akun pemegang nomor ini, atau None (termasuk bila isiannya bukan nomor)."""
    wa = kontak_akun.normalisasi_wa(wa_mentah)
    if wa is None:
        return None
    baris = kon.execute("SELECT id_akun FROM ortu_login WHERE wa = ?", (wa,)).fetchone()
    return None if baris is None else baris[0]


def nomor_dari(kon, id_akun: str) -> str | None:
    """Nomor login akun ini, atau None. Hanya untuk pemilik akun dan admin, tidak pernah ke sisi anak."""
    _periksa_id_akun(id_akun)
    baris = kon.execute("SELECT wa FROM ortu_login WHERE id_akun = ?", (id_akun,)).fetchone()
    return None if baris is None else baris[0]


def hapus_login(kon, id_akun: str) -> bool:
    """Hapus nomor login dan PIN. Akun yang masih tersambung ke anak ditolak (`AkunMasihTersambung`)."""
    if anak_dari(kon, id_akun):
        raise AkunMasihTersambung()
    return kon.execute("DELETE FROM ortu_login WHERE id_akun = ?", (id_akun,)).rowcount > 0


# ── Sambungan wali-anak ─────────────────────────────────────────────────


def wali_dari(kon, siswa_id: int) -> str | None:
    """`id_akun` wali aktif anak ini, atau None."""
    _periksa_siswa_id(siswa_id)
    baris = kon.execute(
        "SELECT id_akun FROM wali_anak WHERE siswa_id = ? AND dicabut IS NULL",
        (siswa_id,),
    ).fetchone()
    return None if baris is None else baris[0]


def tersambung(kon, id_akun: str, siswa_id: int) -> bool:
    """True hanya bila akun ini wali aktif anak ini."""
    _periksa_id_akun(id_akun)
    return wali_dari(kon, siswa_id) == id_akun


def anak_dari(kon, id_akun: str) -> list:
    """`siswa_id` yang tersambung aktif ke akun ini, urut waktu disambungkan."""
    _periksa_id_akun(id_akun)
    return [b[0] for b in kon.execute(
        "SELECT siswa_id FROM wali_anak WHERE id_akun = ? AND dicabut IS NULL ORDER BY id",
        (id_akun,),
    )]


def sambungkan(kon, id_akun: str, siswa_id: int, oleh: str, alasan: str, kini: int) -> bool:
    """Sambungkan anak ke akun orang tua. True bila baris baru dibuat, False bila sudah tersambung ke akun ini."""
    _periksa_id_akun(id_akun)
    alasan_bersih = _periksa_jejak(oleh, alasan)
    waktu = waktu_utc(kini)
    if tersambung(kon, id_akun, siswa_id):
        return False
    try:
        kon.execute(
            "INSERT INTO wali_anak(id_akun, siswa_id, dibuat, oleh, alasan) VALUES (?, ?, ?, ?, ?)",
            (id_akun, siswa_id, waktu, oleh, alasan_bersih),
        )
    except sqlite3.IntegrityError:
        return _tolak_sambungan(kon, id_akun, siswa_id)
    return True


def _tolak_sambungan(kon, id_akun: str, siswa_id: int) -> bool:
    """Terjemahkan INSERT `wali_anak` yang gagal; False bila permintaan lain sudah menyambungkan pasangan ini."""
    pemegang = wali_dari(kon, siswa_id)
    if pemegang == id_akun:
        return False
    if pemegang is not None:
        raise AnakSudahPunyaWali() from None
    if not _login_ada(kon, id_akun):
        raise AkunTidakTerdaftar() from None
    if kon.execute("SELECT 1 FROM siswa WHERE id = ?", (siswa_id,)).fetchone() is None:
        raise AnakTidakAda() from None
    raise sqlite3.IntegrityError("wali_anak menolak baris") from None


def cabut(kon, id_akun: str, siswa_id: int, oleh: str, alasan: str, kini: int) -> bool:
    """Cabut sambungan aktif pasangan ini; True bila ada yang dicabut. Barisnya tetap sebagai jejak."""
    _periksa_id_akun(id_akun)
    _periksa_siswa_id(siswa_id)
    alasan_bersih = _periksa_jejak(oleh, alasan)
    ubah = kon.execute(
        """UPDATE wali_anak SET dicabut = ?, dicabut_oleh = ?, dicabut_alasan = ?
           WHERE id_akun = ? AND siswa_id = ? AND dicabut IS NULL""",
        (waktu_utc(kini), oleh, alasan_bersih, id_akun, siswa_id),
    )
    return ubah.rowcount > 0


# ── Jejak tindakan admin ────────────────────────────────────────────────


def alasan_sah(oleh: str, alasan: str) -> str:
    """Alasan yang akan diterima jejak (tanpa spasi tepi); ValueError bila pelaku atau alasan tidak sah."""
    return _periksa_jejak(oleh, alasan)


def catat_jejak(kon, id_akun: str, aksi: str, oleh: str, alasan: str, kini: int) -> None:
    """Tambah satu baris `ortu_jejak` di transaksi pemanggil; tanpa nomor dan tanpa sandi."""
    _periksa_id_akun(id_akun)
    kon.execute(
        "INSERT INTO ortu_jejak(id_akun, aksi, oleh, alasan, dibuat) VALUES (?, ?, ?, ?, ?)",
        (id_akun, aksi, oleh, _periksa_jejak(oleh, alasan), waktu_utc(kini)),
    )


def ada_jejak_hapus(kon, id_akun: str) -> bool:
    """True bila penghapusan akun ini sudah pernah dicatat."""
    _periksa_id_akun(id_akun)
    return kon.execute(
        "SELECT 1 FROM ortu_jejak WHERE id_akun = ? AND aksi = ?", (id_akun, JEJAK_HAPUS_AKUN),
    ).fetchone() is not None


def nomor_terbukti(kon, id_akun: str) -> bool:
    """True bila sandi akun pernah disetel admin sesudah nomornya terakhir diganti.

    Pendaftaran tidak memeriksa pemilik nomor. Sandi dari admin dikirim ke nomor itu, jadi pemegangnya pemilik nomor.
    """
    _periksa_id_akun(id_akun)
    baris = kon.execute(
        "SELECT aksi FROM ortu_jejak WHERE id_akun = ? AND aksi IN (?, ?) ORDER BY id DESC LIMIT 1",
        (id_akun, JEJAK_RESET_SANDI, JEJAK_GANTI_WA),
    ).fetchone()
    return baris is not None and baris[0] == JEJAK_RESET_SANDI


def bekas_wali(kon, siswa_id: int) -> list:
    """`id_akun` yang sambungannya ke anak ini sudah dicabut, terbaru dulu, tanpa ulangan."""
    _periksa_siswa_id(siswa_id)
    baris = kon.execute(
        "SELECT id_akun FROM wali_anak WHERE siswa_id = ? AND dicabut IS NOT NULL ORDER BY id DESC",
        (siswa_id,),
    )
    return list(dict.fromkeys(b[0] for b in baris))


# ── PIN keluar mode anak ────────────────────────────────────────────────


def pasang_pin(kon, id_akun: str, pin: str, kini: int) -> None:
    """Pasang atau ganti PIN; hitungan gagal kembali 0, jadi pemanggil wajib sudah memverifikasi sandi."""
    _periksa_id_akun(id_akun)
    hash_pin = pin_orang_tua_store.buat_hash_pin(pin)
    waktu = waktu_utc(kini)
    try:
        kon.execute(
            """INSERT INTO ortu_pin(id_akun, garam, kunci, iterasi, gagal_beruntun, dibuat, diperbarui)
               VALUES (?, ?, ?, ?, 0, ?, ?)
               ON CONFLICT(id_akun) DO UPDATE SET
                   garam = excluded.garam, kunci = excluded.kunci, iterasi = excluded.iterasi,
                   gagal_beruntun = 0, diperbarui = excluded.diperbarui""",
            (id_akun, hash_pin["garam"], hash_pin["kunci"], hash_pin["iterasi"], waktu, waktu),
        )
    except sqlite3.IntegrityError:
        if not _login_ada(kon, id_akun):
            raise AkunTidakTerdaftar() from None
        raise


def ada_pin(kon, id_akun: str) -> bool:
    _periksa_id_akun(id_akun)
    return kon.execute("SELECT 1 FROM ortu_pin WHERE id_akun = ?", (id_akun,)).fetchone() is not None


def _klaim_percobaan(kon, id_akun: str, waktu: str) -> bool:
    """Ambil satu jatah percobaan secara atomik (dihitung gagal dulu); False bila terkunci atau tanpa PIN.

    Satu UPDATE bersyarat, bukan baca lalu tulis: kunci tulis SQLite membuat permintaan serentak antre, sehingga
    tidak ada kenaikan yang tertimpa dan verifikasi tidak pernah melewati batas.
    """
    return kon.execute(
        """UPDATE ortu_pin SET gagal_beruntun = gagal_beruntun + 1, diperbarui = ?
           WHERE id_akun = ? AND gagal_beruntun < ?""",
        (waktu, id_akun, BATAS_GAGAL_PIN),
    ).rowcount > 0


def periksa_pin(kon, id_akun: str, pin, kini: int) -> str:
    """`PIN_COCOK`, `PIN_SALAH`, atau `PIN_TERKUNCI`. Percobaan salah ke-5 langsung `PIN_TERKUNCI`.

    Tanpa PIN tersimpan = `PIN_SALAH`. Masukan yang bukan 4 angka tetap dihitung salah. Lihat catatan modul:
    pemanggil harus commit juga saat hasilnya bukan cocok.
    """
    _periksa_id_akun(id_akun)
    waktu = waktu_utc(kini)
    if not _klaim_percobaan(kon, id_akun, waktu):
        return PIN_TERKUNCI if ada_pin(kon, id_akun) else PIN_SALAH
    garam, kunci, iterasi, gagal = kon.execute(
        "SELECT garam, kunci, iterasi, gagal_beruntun FROM ortu_pin WHERE id_akun = ?", (id_akun,)
    ).fetchone()
    data = {"pengguna": _PENGGUNA_PIN, "garam": garam, "kunci": kunci, "iterasi": iterasi}
    if pin_orang_tua_store.pin_sah(pin) and auth.periksa(_PENGGUNA_PIN, pin, data):
        buka_kunci_pin(kon, id_akun, kini)
        return PIN_COCOK
    return PIN_TERKUNCI if gagal >= BATAS_GAGAL_PIN else PIN_SALAH


def buka_kunci_pin(kon, id_akun: str, kini: int) -> bool:
    """Nolkan hitungan gagal; True bila akun punya PIN. Dipakai pemanggil setelah sandi terverifikasi."""
    _periksa_id_akun(id_akun)
    return kon.execute(
        "UPDATE ortu_pin SET gagal_beruntun = 0, diperbarui = ? WHERE id_akun = ?",
        (waktu_utc(kini), id_akun),
    ).rowcount > 0

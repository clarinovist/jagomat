"""Alat admin akun orang tua: aturan domain (plan 24 Des 2026, tahap F5b, jalur Kritis).

Semua fungsi bekerja di transaksi pemanggil dan tidak commit sendiri. Sasaran hanya akun berperan orang_tua
(`akun_ortu`): akun pengelola, guru, dan murid tidak pernah bisa disentuh lewat sini. Sambung dan lepas berjejak di
`wali_anak`; sisanya di `ortu_jejak`, dalam transaksi yang sama dengan perubahannya. Nomor WhatsApp tidak pernah
masuk pesan galat, jejak, atau log.

Menyetel sandi akun orang tua menghapus alamat email dan kirimannya lebih dulu (`surel_ortu_alamat.hapus`):
pendaftaran tidak memeriksa pemilik nomor, jadi email pendaftar lama tidak boleh bisa merebut lagi akun yang sudah
diserahkan admin. Gagal menghapus = `GalatSurelOrtu` dan seluruh aksi batal.
"""
from __future__ import annotations

from typing import Optional

import admin_accounts
import akun_ortu_store as ortu
import auth
import kontak_akun
import schema_contact
import students
import surel_ortu_alamat
from daftar_anak_store import waktu_utc

PESAN_TAK_TERDAFTAR = ("Nomor WhatsApp ini belum terdaftar sebagai akun orang tua. "
                       "Minta orang tua mendaftar dulu, lalu sambungkan.")
PESAN_NOMOR_TIDAK_SAH = "Nomor WhatsApp tidak sah. Tulis 08…, +628…, atau 628…."
PESAN_NOMOR_SAMA = "Nomor baru sama dengan nomor sekarang."
PESAN_NOMOR_TERPAKAI = "Nomor itu sudah dipakai akun lain."
PESAN_SUDAH_TERSAMBUNG = "Anak ini sudah tersambung ke akun orang tua. Muat ulang halaman."
PESAN_BERUBAH = "Sambungan atau akun orang tua berubah. Muat ulang halaman."


class Penolakan(Exception):
    """Ditolak aturan. `pesan` aman ditampilkan (tanpa nomor dan nama); `kode` = status HTTP."""

    def __init__(self, pesan: str, kode: int = 409):
        super().__init__(pesan)
        self.pesan = pesan
        self.kode = kode


def akun_ortu(id_akun, revisi: Optional[int] = None) -> dict:
    """Akun berperan orang_tua ber-id ini. Tidak ada atau peran lain = LookupError; revisi beda = ditolak."""
    akun = auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)
    if akun is None:
        raise LookupError("akun orang tua tidak ada")
    if revisi is not None and auth.revisi_auth(akun) != revisi:
        raise Penolakan(PESAN_BERUBAH)
    return akun


def _nomor_sah(teks) -> str:
    wa = kontak_akun.normalisasi_wa(teks)
    if wa is None:
        raise Penolakan(PESAN_NOMOR_TIDAK_SAH, 400)
    return wa


def cari_dari_nomor(kon, teks) -> str:
    """`id_akun` akun orang tua pemegang nomor ini. Nomor yang belum terdaftar ditolak; tidak ada yang disambung."""
    id_akun = ortu.id_akun_dari_wa(kon, _nomor_sah(teks))
    if id_akun is None or auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA) is None:
        raise Penolakan(PESAN_TAK_TERDAFTAR, 400)
    return id_akun


def pastikan_belum_tersambung(kon, siswa_id: int) -> str:
    """Nama anak yang ada dan belum punya wali aktif."""
    baris = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    if baris is None:
        raise LookupError("anak tidak ada")
    if ortu.wali_dari(kon, siswa_id) is not None:
        raise Penolakan(PESAN_SUDAH_TERSAMBUNG)
    return baris[0]


def _wajib_wali(kon, id_akun: str, siswa_id: int, revisi: int) -> None:
    """Palang bersama aksi atas akun tersambung: peran orang_tua, revisi sama, dan masih wali anak ini."""
    akun_ortu(id_akun, revisi)
    if ortu.wali_dari(kon, siswa_id) != id_akun:
        raise Penolakan(PESAN_BERUBAH)


def _setel_sandi_acak(kon, id_akun: str, oleh: str, alasan: str, kini: int) -> str:
    surel_ortu_alamat.hapus(id_akun)  # sebelum sandi berubah; galatnya menggulung transaksi pemanggil
    ortu.catat_jejak(kon, id_akun, ortu.JEJAK_RESET_SANDI, oleh, alasan, kini)
    sandi = admin_accounts.buat_sandi_awal()
    if auth.setel_sandi_orang_tua(id_akun, sandi) is None:
        raise LookupError("akun orang tua tidak ada")
    surel_ortu_alamat.hapus(id_akun)  # sekali lagi: alamat yang sempat disimpan selagi sandi lama masih berlaku
    return sandi


def _matikan_sesi_anak(kon, siswa_ids) -> None:
    """Keluarkan akun murid anak-anak ini dari semua perangkat, termasuk mode anak di HP orang tua yang dilepas.

    Dipanggil sebelum commit: gagal menulis berarti sambungan tidak jadi dilepas.
    """
    for id_murid in sorted(students.id_akun_murid_banyak(kon, siswa_ids).values()):
        auth.naikkan_revisi_auth(id_murid)


def sambung(kon, id_akun: str, revisi: int, siswa_id: int, oleh: str, alasan: str, kini: int) -> Optional[str]:
    """Sambungkan anak. Nomor yang belum terbukti milik pemegang akun: sandi disetel ulang dan dikembalikan sekali."""
    akun_ortu(id_akun, revisi)
    if ortu.nomor_dari(kon, id_akun) is None:
        raise Penolakan(PESAN_TAK_TERDAFTAR, 400)
    try:
        ortu.sambungkan(kon, id_akun, siswa_id, oleh, alasan, kini)
    except ortu.AnakSudahPunyaWali:
        raise Penolakan(PESAN_SUDAH_TERSAMBUNG) from None
    except ortu.AnakTidakAda:
        raise LookupError("anak tidak ada") from None
    if ortu.nomor_terbukti(kon, id_akun):
        return None
    return _setel_sandi_acak(kon, id_akun, oleh, alasan, kini)


def lepas(kon, id_akun: str, revisi: int, siswa_id: int, oleh: str, alasan: str, kini: int) -> None:
    _wajib_wali(kon, id_akun, siswa_id, revisi)
    ortu.cabut(kon, id_akun, siswa_id, oleh, alasan, kini)
    _matikan_sesi_anak(kon, [siswa_id])


def setel_sandi(kon, id_akun: str, revisi: int, siswa_id: int, oleh: str, alasan: str, kini: int) -> str:
    """Catat jejak lalu setel sandi acak; gagal menulis sandi menggulung jejak. Sandi dikembalikan sekali."""
    _wajib_wali(kon, id_akun, siswa_id, revisi)
    return _setel_sandi_acak(kon, id_akun, oleh, alasan, kini)


def _salin_kontak(kon, id_akun: str, wa: str, kini: int) -> None:
    """Nomor kontak akun murid semua anak tersambung mengikuti nomor login yang baru."""
    kon.execute(schema_contact.SKEMA_KONTAK_AKUN)
    murid = students.id_akun_murid_banyak(kon, ortu.anak_dari(kon, id_akun))
    for id_murid in sorted(murid.values()):
        kontak_akun.simpan(kon, id_murid, wa, waktu_utc(kini))


def ganti_nomor(kon, id_akun: str, revisi: int, siswa_id: int, teks_wa, oleh: str, alasan: str,
                kini: int) -> None:
    _wajib_wali(kon, id_akun, siswa_id, revisi)
    wa = _nomor_sah(teks_wa)
    if wa == ortu.nomor_dari(kon, id_akun):
        raise Penolakan(PESAN_NOMOR_SAMA, 400)
    try:
        ortu.ganti_wa(kon, id_akun, wa, kini)
    except ortu.NomorSudahTerdaftar:
        raise Penolakan(PESAN_NOMOR_TERPAKAI) from None
    _salin_kontak(kon, id_akun, wa, kini)
    ortu.catat_jejak(kon, id_akun, ortu.JEJAK_GANTI_WA, oleh, alasan, kini)


def hapus_data(kon, id_akun: str, revisi: int, oleh: str, alasan: str, kini: int) -> None:
    """Cabut semua sambungan, hapus nomor login dan PIN, catat jejak. Aman diulang sesudah commit.

    Akun di `sandi.json` dihapus pemanggil SESUDAH commit (`auth.hapus_akun_orang_tua`). Bila terputus di antaranya,
    akun yatim itu tidak bisa masuk (tanpa nomor) dan pengulangan menuntaskannya tanpa jejak ganda.
    """
    akun_ortu(id_akun, revisi)
    alasan_bersih = ortu.alasan_sah(oleh, alasan)
    anak = ortu.anak_dari(kon, id_akun)
    for siswa_id in anak:
        ortu.cabut(kon, id_akun, siswa_id, oleh, alasan_bersih, kini)
    if ortu.hapus_login(kon, id_akun) or not ortu.ada_jejak_hapus(kon, id_akun):
        ortu.catat_jejak(kon, id_akun, ortu.JEJAK_HAPUS_AKUN, oleh, alasan_bersih, kini)
    _matikan_sesi_anak(kon, anak)


# --- hapus data keluarga (`family_deletion`) ------------------------------------------------------------


def _ada_tabel(kon, nama: str) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


def _hapus_login_yatim(kon, id_akun: str, oleh: str, alasan: str, kini: int) -> None:
    """Akun tanpa anak lain kehilangan nomor dan PIN; basis lama tanpa `ortu_jejak` tetap bisa diproses."""
    if ortu.anak_dari(kon, id_akun):
        return
    ortu.hapus_login(kon, id_akun)
    if _ada_tabel(kon, "ortu_jejak"):
        ortu.catat_jejak(kon, id_akun, ortu.JEJAK_HAPUS_AKUN, oleh, alasan, kini)


def lepas_anak(kon, siswa_ids, oleh: str, alasan: str, kini: int) -> None:
    """Cabut sambungan anak-anak yang dianonimkan, lalu buang data login akun yang jadi tanpa anak."""
    if not siswa_ids or not _ada_tabel(kon, "wali_anak"):
        return
    terlepas = set()
    for siswa_id in siswa_ids:
        id_akun = ortu.wali_dari(kon, siswa_id)
        if id_akun is not None:
            ortu.cabut(kon, id_akun, siswa_id, oleh, alasan, kini)
            terlepas.add(id_akun)
    for id_akun in sorted(terlepas):
        _hapus_login_yatim(kon, id_akun, oleh, alasan, kini)


def dilepas_oleh(kon, siswa_ids, oleh: str) -> tuple:
    """(jumlah sambungan anak-anak ini yang dicabut `oleh`, id akun yang data login-nya ikut hilang)."""
    if not siswa_ids or not _ada_tabel(kon, "wali_anak"):
        return 0, ()
    q = ",".join("?" for _ in siswa_ids)
    dicabut = [b[0] for b in kon.execute(
        "SELECT id_akun FROM wali_anak WHERE dicabut_oleh = ? AND siswa_id IN (%s)" % q, (oleh, *siswa_ids))]
    dihapus = tuple(sorted(a for a in set(dicabut) if ortu.nomor_dari(kon, a) is None))
    return len(dicabut), dihapus


# --- tampilan --------------------------------------------------------------------------------------------


def hapus_belum_tuntas(kon, siswa_id: int) -> Optional[str]:
    """Akun bekas wali anak ini yang datanya sudah dihapus tetapi akunnya masih ada di `sandi.json`."""
    for id_akun in ortu.bekas_wali(kon, siswa_id):
        if (ortu.nomor_dari(kon, id_akun) is None and ortu.ada_jejak_hapus(kon, id_akun)
                and auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA) is not None):
            return id_akun
    return None

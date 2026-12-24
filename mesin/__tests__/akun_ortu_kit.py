"""Pabrik data sintetis akun orang tua untuk tes layanan dan HTTP. Bukan berkas tes."""
import hashlib

import admin_registration as reg
import admin_store
import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import lembaga_store
import sessions

WA = "6281200000001"
WA_LAIN = "6281200000002"
SANDI = "sandi-ortu-sintetis"
PIN = "4826"
KINI = 1800000000
KOORDINATOR = "koordinator-jagomat"


def siapkan(tmp_path, monkeypatch) -> int:
    """Arahkan semua penyimpanan ke tmp_path; mengembalikan id lembaga antrean."""
    for modul, nama, berkas in ((admin_store, "BAWAAN", "admin.db"), (database, "BAWAAN", "belajar.db"),
                                (auth, "BERKAS_SANDI", "sandi.json"), (sessions, "BERKAS_SESI", "sesi.json")):
        monkeypatch.setattr(modul, nama, tmp_path / berkas)
    admin_store.siapkan(admin_store.BAWAAN)
    database.siapkan(database.BAWAAN)
    return siapkan_lembaga()


def siapkan_lembaga() -> int:
    """Akun admin, koordinator, dan lembaga antrean di penyimpanan yang sedang aktif."""
    reg.migrasikan_profil_registrasi(database.BAWAAN)
    auth.tambah_akun("admin-sintetis", "sandi-admin-sintetis", "admin")
    auth.tambah_akun(KOORDINATOR, "sandi-koordinator-sintetis", "guru")
    with database.buka() as kon:
        return lembaga_store.buat_lembaga(kon, nama="Jagomat", pemilik=KOORDINATOR)


def permintaan(lembaga_id, nomor=1, **ubah) -> layanan.PermintaanDaftar:
    dasar = dict(operasi_id=f"daftar_ortu_{nomor:06d}", wa=WA, sandi=SANDI, nama_anak="Raka Sintetis",
                 token_domain=hashlib.sha256(f"token-{nomor}".encode()).hexdigest(), kelas_sekolah=4,
                 lembaga_id=lembaga_id)
    return layanan.PermintaanDaftar(**{**dasar, **ubah})


def daftarkan(lembaga_id, nomor=1, **ubah) -> layanan.HasilDaftar:
    return layanan.daftar(permintaan(lembaga_id, nomor, **ubah), KINI)


def pasang_pin(hasil, pin=PIN) -> None:
    with database.buka() as kon:
        ortu.pasang_pin(kon, hasil.principal.id_akun, pin, KINI)


def mulai(hasil) -> tuple:
    """(token orang tua yang lama, token mode anak)."""
    token = sessions.buat_dari_principal(hasil.principal)
    with database.buka() as kon:
        return token, layanan.mulai_mode_anak(kon, hasil.principal, token, hasil.siswa_id)

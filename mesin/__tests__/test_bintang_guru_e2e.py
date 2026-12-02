"""Bintang guru ujung ke ujung (KP-32): pembaca ASLI (tanpa monkeypatch pembaca) lewat halaman admin Guru.

Satu guru lembaga dengan satu izin disetujui, satu tawaran pengganti yang diterima, dan satu paket Private yang berakhir
lalu diperpanjang, semuanya di DB sintetis; pembuktian bahwa path_admin -> kelas_store -> kueri lanjut paket benar-benar
tersambung ke halaman, bukan hanya ke pembaca.
"""
from __future__ import annotations

import admin_store
import auth
import database
import guru_izin
import guru_izin_aturan
import guru_pengganti_tawar as tawar
import jadwal_store as js
import kelas_kit as kk
import lembaga_store
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401

RUTE = "/admin?section=guru"
GURU = "guru-e2e-bintang"
KINI = "2026-12-20T03:00:00"
ADMIN = "admin_sintetis_a"
LOKASI = "https://zoom.us/j/123456789"


def _siapkan(kidup, jam, tmp_path, monkeypatch):  # noqa: F811
    jam.nilai = KINI
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv("GURU_PENGGANTI_DB", str(tmp_path / "guru-pengganti.db"))
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(tawar, "aktif", lambda: True)
    auth.tambah_akun(GURU, "sandi-e2e-bintang-123", "guru")
    with database.buka() as kon:
        lembaga_store.buat_lembaga(kon, nama="Lembaga E2E", pemilik=GURU)
    return auth.cari_akun(GURU)["id_akun"]


def _akses(n, mulai, berakhir, guru=None):
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oid = kk.sisip_order(kon, n, siswa=1, paket="private")
        kk.sisip_tagihan(kon, oid)
        vid = kk.sisip_verifikasi(kon, oid, kk.sisip_bukti(kon, oid, n))
        kon.execute("INSERT INTO kelas_akses(order_id,siswa_id,verifikasi_id,mulai,berakhir,dibuat) VALUES(?,?,?,?,?,?)",
                    (oid, 1, vid, mulai, berakhir, mulai))
        if guru:
            kon.execute("INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,dibuat_oleh,"
                        "diubah_oleh) VALUES(?,NULL,?,?,?,?,?,?)", (oid, guru, LOKASI, mulai, mulai, ADMIN, ADMIN))
        kon.commit()


def test_halaman_guru_menampilkan_bintang_dari_pembaca_asli(kidup, jam, tmp_path, monkeypatch):  # noqa: F811
    gid = _siapkan(kidup, jam, tmp_path, monkeypatch)
    nomor = guru_izin.ajukan(gid, "2026-12-22", "alasan sintetis", kini="2026-11-01T00:00:00", hari_minimal=0)
    guru_izin.putus(nomor, "ditolak", oleh=ADMIN, kini="2026-11-01T00:00:00")          # ditolak: tidak mengurangi bintang
    tawaran = tawar.tawarkan(1, None, "akun_" + "c" * 32, gid, ADMIN, "2026-12-10T03:00:00")
    tawar.respons_guru(tawaran, gid, True, "2026-12-10T03:00:00")
    _akses(1, "2026-11-10T03:00:00", "2026-12-01T03:00:00", guru=gid)
    _akses(2, "2026-12-03T03:00:00", "2027-01-03T03:00:00")

    kode, isi, _ = minta_admin(kidup, RUTE, login_admin(kidup))

    assert kode == 200 and "Belum terbaca sekarang" not in isi
    kartu = isi.split('id="guru-terbaik"', 1)[1].split("</section>", 1)[0]
    assert "Desember 2026 (berjalan)" in kartu and GURU in kartu and "★ 5,0" in kartu
    assert "dihitung dari 3 dari 6 hal" in kartu and "Selalu siap jadi pengganti" in kartu
    assert "★ 5,0</strong>" in isi.split("Daftar guru", 1)[1]


def test_tanpa_perpanjangan_lanjut_nol_dan_bintang_turun(kidup, jam, tmp_path, monkeypatch):  # noqa: F811
    gid = _siapkan(kidup, jam, tmp_path, monkeypatch)
    tawaran = tawar.tawarkan(1, None, "akun_" + "c" * 32, gid, ADMIN, "2026-12-10T03:00:00")
    tawar.respons_guru(tawaran, gid, True, "2026-12-10T03:00:00")
    _akses(1, "2026-11-10T03:00:00", "2026-12-01T03:00:00", guru=gid)               # berakhir, tidak lanjut

    kode, isi, _ = minta_admin(kidup, RUTE, login_admin(kidup))

    assert kode == 200
    # izin 100 (bobot 15), pengganti 100 (10), lanjut 0 dari 1 anak (20): (1500 + 1000 + 0) / 45 / 20 = 2,78 -> 2,8
    assert "★ 2,8" in isi.split("Daftar guru", 1)[1]

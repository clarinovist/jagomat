"""Pantauan email orang tua untuk admin: pembaca baca-saja, halaman, dan butir antrean (plan 31 Des 2026, B).

Semua data sintetis di tmp_path; tanpa jaringan. Jendela waktu diuji tepat di batasnya.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import datetime, timezone

import pytest

import admin_antrean as A
import admin_antrean_surel as antre_surel
import admin_hari_ini
import admin_queries as Q
import admin_surel_ortu as baca
import admin_surel_ortu_pages as hal
import admin_store
import akun_ortu_store as ortu
import database
import surel_ortu_dasar as dasar
from surel_ortu_kit import AKUN_A, KINI, lingkungan, isolasi_surel, waktu  # noqa: F401

SEKARANG = datetime.strptime(KINI, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
KONTEKS_KOSONG = Q.KonteksAdmin((), (), ())
AKUN_UNIK = "akun_" + "9f" * 16
SUREL_UNIK = "rahasia.uji9@kotak-unik.contoh.test"
WA_UNIK = "6281298765432"
TOKEN_KONFIRMASI = "ab12" * 16
TOKEN_BERHENTI = "cd34" * 16
TOKEN_SANDI = "ef56" * 16
KUNCI_SANDI = "sandi:" + hashlib.sha256(TOKEN_SANDI.encode()).hexdigest()
DATA_UNIK = json.dumps({"rev": 7, "token": TOKEN_SANDI})
EPOCH = 1800000000
_URUT = [0]


def akun(n: int) -> str:
    return "akun_%032x" % (n + 0x5000)


def _hex(teks: str) -> str:
    return hashlib.sha256(teks.encode()).hexdigest()


def _alamat(id_akun=AKUN_A, status=dasar.STATUS_MENUNGGU, surel=None, token_konfirmasi=None, token_berhenti=None):
    with dasar.buka_tulis() as kon:
        kon.execute(
            "INSERT INTO alamat(id_akun, alamat, status, token_konfirmasi, token_berhenti, aktivitas_terakhir, "
            "dibuat, diperbarui) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (id_akun, surel or (id_akun[-8:] + "@contoh.test"), status, token_konfirmasi,
             token_berhenti or _hex("berhenti" + id_akun), KINI, KINI, KINI))


def _kiriman(jenis=dasar.JENIS_KONFIRMASI, status=dasar.KIRIM_TERKIRIM, selesai=KINI, id_akun=AKUN_A, *,
             data="{}", kunci=None):
    _URUT[0] += 1
    selesai = None if status == dasar.KIRIM_ANTRE else selesai
    with dasar.buka_tulis() as kon:
        kon.execute(
            "INSERT INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, status, berikut, "
            "dibuat, selesai) VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?)",
            (kunci or "%s:%d" % (jenis, _URUT[0]), id_akun, jenis, data, _hex("a"), _hex("k"), status, KINI,
             KINI, selesai))


def _belajar(*pasangan):
    """(id_akun, nomor WA, nama anak atau None) di DB belajar sintetis; kembalikan id siswa per akun."""
    database.siapkan(database.BAWAAN)
    hasil = {}
    with database.buka() as kon:
        for id_akun, wa, nama in pasangan:
            ortu.daftarkan_login(kon, id_akun, wa, EPOCH)
            if nama is not None:
                siswa = database.tambah_siswa(kon, nama, "P3", pemilik="guru")
                ortu.sambungkan(kon, id_akun, siswa, "admin-sintetis", "uji sintetis", EPOCH)
                hasil[id_akun] = siswa
    return hasil


def _isi_halaman(sekarang=SEKARANG) -> str:
    return hal.halaman(baca.baca(sekarang))


# ── Angka ───────────────────────────────────────────────────────────────


def test_db_belum_ada_semua_nol_dan_tidak_membuat_berkas(lingkungan):
    pantauan = baca.baca(SEKARANG)

    assert pantauan.angka is not None
    assert (pantauan.angka.terkirim, pantauan.angka.antre, pantauan.angka.gagal_pekan) == (0, 0, 0)
    assert pantauan.angka.alamat_tersimpan == 0
    assert (pantauan.belum_konfirmasi.total, pantauan.gagal_dikirim.total) == (0, 0)
    assert not lingkungan.db.exists()


def test_db_berberkas_tanpa_skema_dibaca_sebagai_nol(lingkungan):
    lingkungan.db.write_bytes(b"")

    assert baca.baca(SEKARANG).angka.alamat_tersimpan == 0
    assert lingkungan.db.read_bytes() == b""


@pytest.mark.parametrize("rusak", ["sampah", "versi", "symlink"])
def test_db_tidak_terbaca_bukan_nol(lingkungan, rusak):
    if rusak == "sampah":
        lingkungan.db.write_bytes(b"bukan basis data " * 100)
    elif rusak == "versi":
        with dasar.buka_tulis() as kon:
            kon.execute("PRAGMA user_version = 99")
    else:
        os.symlink(lingkungan.tmp / "lain.db", lingkungan.db)

    pantauan = baca.baca(SEKARANG)

    assert pantauan.angka is None
    isi = hal.halaman(pantauan)
    assert "belum terbaca" in isi
    assert "Terkirim 24 jam" not in isi and "Pengiriman berjalan" not in isi


def test_batas_jendela_24_jam_terkirim_per_jatah(lingkungan):
    for jenis in ("konfirmasi", "sandi", "tagihan"):
        _kiriman(jenis, selesai=waktu(jam=-24))  # tepat 24 jam: sudah di luar
        _kiriman(jenis, selesai=dasar.geser(waktu(jam=-24), menit=1))
    _kiriman("konfirmasi", dasar.KIRIM_GAGAL, selesai=KINI)
    _kiriman("konfirmasi", dasar.KIRIM_BATAL, selesai=KINI)

    angka = baca.baca_angka(SEKARANG)

    assert (angka.terkirim, angka.terkirim_konfirmasi, angka.terkirim_sandi) == (3, 1, 1)


def test_batas_jatah_mengikuti_env(lingkungan, monkeypatch):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "60")

    angka = baca.baca_angka(SEKARANG)

    assert (angka.batas, angka.batas_konfirmasi, angka.batas_sandi) == (60, 20, 20)


def test_antre_dan_gagal_dirinci_per_jenis_dengan_label(lingkungan):
    _kiriman("konfirmasi", dasar.KIRIM_ANTRE)
    _kiriman("sandi", dasar.KIRIM_ANTRE)
    _kiriman("tagihan", dasar.KIRIM_ANTRE)
    jenis_label = ("konfirmasi", "sandi", "tagihan", "bukti_setuju", "bukti_tolak", "segera_habis", "habis",
                   "pengganti", "guru_baru", "kelompok", "catatan", "jenis_aneh", "lain_lagi")
    for jenis in jenis_label:
        _kiriman(jenis, dasar.KIRIM_GAGAL, selesai=KINI)
    _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=dasar.geser(waktu(hari=-7), menit=1))
    _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=waktu(hari=-7))  # tepat 7 hari: di luar

    angka = baca.baca_angka(SEKARANG)

    assert (angka.antre, angka.antre_konfirmasi, angka.antre_sandi) == (3, 1, 1)
    assert dict(angka.gagal_per_jenis) == {
        "Konfirmasi": 1, "Ganti sandi": 1, "Tagihan": 2, "Bukti diterima": 1, "Bukti ditolak": 1,
        "Paket hampir habis": 1, "Paket habis": 1, "Guru pengganti": 1, "Guru baru": 1, "Kelompok baru": 1,
        "Catatan les": 1, "Lainnya": 2}
    assert angka.gagal_pekan == 14


def test_jumlah_alamat_per_status(lingkungan):
    for n, status in enumerate((dasar.STATUS_AKTIF, dasar.STATUS_AKTIF, dasar.STATUS_MENUNGGU,
                                dasar.STATUS_BERHENTI)):
        _alamat(akun(n), status)

    angka = baca.baca_angka(SEKARANG)

    assert (angka.alamat_aktif, angka.alamat_menunggu, angka.alamat_berhenti) == (2, 1, 1)


# ── Daftar akun ─────────────────────────────────────────────────────────


def test_belum_konfirmasi_hanya_yang_lewat_24_jam_sejak_terkirim_terakhir(lingkungan):
    for n in range(1, 8):
        _alamat(akun(n), dasar.STATUS_AKTIF if n == 4 else
                (dasar.STATUS_BERHENTI if n == 7 else dasar.STATUS_MENUNGGU))
    _kiriman(id_akun=akun(1), selesai=waktu(jam=-25))
    _kiriman(id_akun=akun(2), selesai=waktu(jam=-24))  # tepat 24 jam: belum "lebih dari"
    _kiriman(id_akun=akun(3), selesai=waktu(jam=-30))
    _kiriman(id_akun=akun(3), selesai=waktu(jam=-1))  # yang terakhir masih baru
    _kiriman(id_akun=akun(4), selesai=waktu(jam=-40))  # sudah aktif
    _kiriman(id_akun=akun(5), status=dasar.KIRIM_ANTRE)  # belum terkirim
    _kiriman(id_akun=akun(6), selesai=waktu(jam=-50))
    _kiriman(id_akun=akun(7), selesai=waktu(jam=-50))  # berhenti
    _belajar((akun(1), "6281200000111", "Anak Satu"), (akun(6), "6281200000666", "Anak Enam"))

    daftar = baca.baca(SEKARANG).belum_konfirmasi

    assert daftar.total == 2
    assert [(b.nomor_samar[-4:], b.waktu) for b in daftar.baris] == [
        ("0666", waktu(jam=-50)), ("0111", waktu(jam=-25))]


def test_belum_konfirmasi_maksimal_20_terlama_dulu_dengan_total(lingkungan):
    for n in range(23):
        _alamat(akun(n))
        _kiriman(id_akun=akun(n), selesai=waktu(jam=-25 - n))

    daftar = baca.baca(SEKARANG).belum_konfirmasi

    assert daftar.total == 23 and len(daftar.baris) == 20
    assert daftar.baris[0].waktu == waktu(jam=-47)
    assert [b.waktu for b in daftar.baris] == sorted(b.waktu for b in daftar.baris)


def test_akun_gagal_7_hari_terbaru_dulu_maksimal_20(lingkungan):
    for n in range(22):
        _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=waktu(jam=-n - 1), id_akun=akun(n))
    _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=waktu(jam=-100), id_akun=akun(0))  # akun sama: sekali
    _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=waktu(hari=-7), id_akun=akun(40))  # di luar jendela

    daftar = baca.baca(SEKARANG).gagal_dikirim

    assert daftar.total == 22 and len(daftar.baris) == 20
    assert daftar.baris[0].waktu == waktu(jam=-1)
    assert [b.waktu for b in daftar.baris] == sorted((b.waktu for b in daftar.baris), reverse=True)


def test_tautan_ke_detail_anak_hanya_bila_ada_anak(lingkungan):
    _alamat(akun(1))
    _alamat(akun(2))
    _kiriman(id_akun=akun(1), selesai=waktu(jam=-30))
    _kiriman(id_akun=akun(2), selesai=waktu(jam=-29))
    siswa = _belajar((akun(1), "6281200000111", "Anak Satu"), (akun(2), "6281200000222", None))

    pantauan = baca.baca(SEKARANG)
    isi = hal.halaman(pantauan)

    assert [b.siswa_id for b in pantauan.belum_konfirmasi.baris] == [siswa[akun(1)], None]
    assert 'href="/admin?section=siswa&amp;id=%d&amp;tab=orang_tua"' % siswa[akun(1)] in isi
    assert isi.count("tab=orang_tua") == 1
    assert "Belum tersambung ke anak" in isi


def test_db_belajar_belum_ada_tidak_dibuat_dan_nomor_ditandai_belum_terbaca(lingkungan):
    _alamat(akun(1))
    _kiriman(id_akun=akun(1), selesai=waktu(jam=-30))

    pantauan = baca.baca(SEKARANG)

    assert not database.BAWAAN.exists()
    assert pantauan.kontak_terbaca is False
    assert pantauan.belum_konfirmasi.total == 1
    assert "Nomor dan data anak belum terbaca" in hal.halaman(pantauan)


def test_db_belajar_rusak_tidak_menggagalkan_angka(lingkungan):
    _alamat(akun(1))
    _kiriman(id_akun=akun(1), selesai=waktu(jam=-30))
    database.BAWAAN.write_bytes(b"rusak " * 100)

    pantauan = baca.baca(SEKARANG)

    assert pantauan.angka.alamat_menunggu == 1 and pantauan.kontak_terbaca is False


# ── Halaman ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("kunci,batas,kalimat", [
    (True, None, "Pengiriman berjalan"),
    (False, None, "Pengiriman mati: kunci Resend belum dipasang"),
    (True, "1", "Jatah hari ini habis"),
])
def test_baris_status(lingkungan, monkeypatch, kunci, batas, kalimat):
    _kiriman("tagihan")
    if not kunci:
        monkeypatch.delenv("RESEND_API_KEY")
    if batas:
        monkeypatch.setenv("SUREL_BATAS_HARIAN", batas)

    assert kalimat in _isi_halaman()


def test_halaman_memuat_keterangan_dan_tanpa_form(lingkungan):
    isi = _isi_halaman()

    assert hal.JUDUL == "Email orang tua"
    assert "Terkirim berarti diterima layanan email. Alamat yang salah ketik tetap terhitung terkirim" in isi
    assert "Mungkin alamatnya salah atau emailnya masuk Spam." in isi
    assert "<form" not in isi and "<button" not in isi


def test_halaman_meng_escape_nilai():
    angka = baca.Angka(gagal_per_jenis=(("<img src=x>", 1),))
    baris = baca.AkunBaris(nomor_samar="<script>x</script>", waktu="<b>", siswa_id=None)
    daftar = baca.DaftarAkun((baris,), 1)

    isi = hal.halaman(baca.Pantauan(True, angka, daftar, daftar))

    assert "<script>" not in isi and "<img" not in isi and "<b>" not in isi
    assert "&lt;script&gt;" in isi and "&lt;img src=x&gt;" in isi


def test_s10_tanpa_alamat_token_id_akun_data_dan_nomor_lengkap(lingkungan):
    _alamat(AKUN_UNIK, surel=SUREL_UNIK, token_konfirmasi=TOKEN_KONFIRMASI, token_berhenti=TOKEN_BERHENTI)
    _kiriman(id_akun=AKUN_UNIK, selesai=waktu(jam=-30))
    _kiriman("sandi", dasar.KIRIM_GAGAL, selesai=waktu(jam=-2), id_akun=AKUN_UNIK, data=DATA_UNIK,
             kunci=KUNCI_SANDI)
    _belajar((AKUN_UNIK, WA_UNIK, "Anak Unik"))

    pantauan = baca.baca(SEKARANG)
    isi = hal.halaman(pantauan)
    terlarang = (SUREL_UNIK, "rahasia.uji9", "kotak-unik", TOKEN_KONFIRMASI, TOKEN_BERHENTI, TOKEN_SANDI,
                 KUNCI_SANDI[6:], AKUN_UNIK, "9f9f9f9f", WA_UNIK, WA_UNIK[2:], '"rev"')

    assert "5432" in isi  # barisnya memang ada
    for nilai in terlarang:
        assert nilai not in isi, nilai
        assert nilai not in repr(pantauan), nilai


def test_membaca_tidak_mengubah_byte_kedua_db(lingkungan):
    _alamat(akun(1))
    _kiriman(id_akun=akun(1), selesai=waktu(jam=-30))
    _belajar((akun(1), "6281200000111", "Anak Satu"))
    sebelum = (lingkungan.db.read_bytes(), database.BAWAAN.read_bytes())

    _isi_halaman()
    antre_surel.butir(SEKARANG)

    assert (lingkungan.db.read_bytes(), database.BAWAAN.read_bytes()) == sebelum


# ── Butir antrean ───────────────────────────────────────────────────────


def _butir():
    return antre_surel.butir(SEKARANG)


def _satu():
    (item,) = _butir()
    return item


def test_butir_kosong_bila_db_belum_ada_walau_kunci_kosong(lingkungan, monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY")

    assert _butir() == ()
    assert not lingkungan.db.exists()


def test_butir_kosong_bila_tidak_ada_alamat_dan_antrean(lingkungan, monkeypatch):
    with dasar.buka_tulis():
        pass
    monkeypatch.delenv("RESEND_API_KEY")

    assert _butir() == ()


@pytest.mark.parametrize("isi", ["antre", "alamat"])
def test_butir_tidak_terkirim_bila_kunci_kosong(lingkungan, monkeypatch, isi):
    if isi == "antre":
        _kiriman("tagihan", dasar.KIRIM_ANTRE)
    else:
        _alamat(status=dasar.STATUS_BERHENTI)
    monkeypatch.delenv("RESEND_API_KEY")

    item = _satu()

    assert (item.tingkat, item.judul, item.jalur) == ("penting", "Email orang tua tidak terkirim", "/admin/email")


def test_kunci_terpasang_dengan_alamat_saja_tidak_ada_butir(lingkungan):
    _alamat()

    assert _butir() == ()


def test_butir_jatah_total_habis(lingkungan, monkeypatch):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "3")
    for _ in range(3):
        _kiriman("tagihan")

    item = _satu()

    assert (item.tingkat, item.judul) == ("penting", "Jatah email hari ini habis")


@pytest.mark.parametrize("jenis", ["konfirmasi", "sandi"])
def test_butir_jatah_jenis_habis_dengan_antrean_jenis_itu(lingkungan, monkeypatch, jenis):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "3")  # konfirmasi dan sandi masing-masing 1
    _kiriman(jenis)
    _kiriman(jenis, dasar.KIRIM_ANTRE)

    item = _satu()

    assert (item.tingkat, item.judul) == ("penting", "Jatah email hari ini habis")


@pytest.mark.parametrize("jenis", ["konfirmasi", "sandi"])
def test_jatah_jenis_habis_tanpa_antrean_jenis_itu_bukan_butir(lingkungan, monkeypatch, jenis):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "3")
    _kiriman(jenis)
    _kiriman("tagihan", dasar.KIRIM_ANTRE)

    assert _butir() == ()


def test_di_bawah_batas_total_bukan_butir(lingkungan, monkeypatch):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "3")
    _kiriman("tagihan")
    _kiriman("tagihan")
    _kiriman("tagihan", selesai=waktu(jam=-24))  # di luar jendela

    assert _butir() == ()


def test_butir_gagal_24_jam_dengan_jumlah(lingkungan):
    _kiriman("tagihan", dasar.KIRIM_GAGAL, selesai=waktu(jam=-1))
    _kiriman("habis", dasar.KIRIM_GAGAL, selesai=dasar.geser(waktu(jam=-24), menit=1))
    _kiriman("habis", dasar.KIRIM_GAGAL, selesai=waktu(jam=-24))

    item = _satu()

    assert (item.tingkat, item.judul) == ("tinjau", "2 email orang tua gagal dikirim")


def test_paling_banyak_satu_butir_yang_terparah(lingkungan, monkeypatch):
    monkeypatch.setenv("SUREL_BATAS_HARIAN", "1")
    _kiriman("tagihan")
    _kiriman("tagihan", dasar.KIRIM_GAGAL)
    assert _satu().judul == "Jatah email hari ini habis"

    monkeypatch.delenv("RESEND_API_KEY")
    _alamat()
    assert _satu().judul == "Email orang tua tidak terkirim"


def test_galat_baca_tanpa_butir_dan_hanya_log_jenis_galat(lingkungan, caplog):
    lingkungan.db.write_bytes(b"sampah " * 100)

    with caplog.at_level(logging.WARNING, logger=antre_surel.__name__):
        assert _butir() == ()

    assert "GalatSurelOrtu" in caplog.text
    assert str(lingkungan.tmp) not in caplog.text


def test_galat_tak_terduga_tidak_menggagalkan_antrean(lingkungan, monkeypatch, caplog):
    def meledak(*_args, **_kwargs):
        raise RuntimeError("rahasia " + SUREL_UNIK)

    monkeypatch.setattr(baca, "baca_angka", meledak)

    assert _butir() == ()
    assert SUREL_UNIK not in caplog.text


def _kumpulkan(path_admin):
    return A.kumpulkan(KONTEKS_KOSONG, path_admin, sekarang=SEKARANG)


@pytest.mark.parametrize("status,tambah_keputusan", [(dasar.KIRIM_ANTRE, 1), (dasar.KIRIM_GAGAL, 0)])
def test_kumpulkan_menghitung_butir_dengan_konsisten(lingkungan, monkeypatch, status, tambah_keputusan):
    admin_store.siapkan(admin_store.BAWAAN)
    database.siapkan(database.BAWAAN)
    sebelum = _kumpulkan(admin_store.BAWAAN)
    _kiriman("tagihan", status)
    if status == dasar.KIRIM_ANTRE:
        monkeypatch.delenv("RESEND_API_KEY")

    sesudah = _kumpulkan(admin_store.BAWAAN)

    (item,) = [i for i in sesudah.semua if i.jalur == "/admin/email"]
    assert sesudah.total == sebelum.total + 1
    assert sesudah.perlu_keputusan == sebelum.perlu_keputusan + tambah_keputusan
    assert sesudah.mendesak == sebelum.mendesak
    assert admin_hari_ini.grup_item(item) == "sistem"

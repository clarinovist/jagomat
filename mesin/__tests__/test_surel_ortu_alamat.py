"""Alamat email orang tua: DB terpisah, normalisasi, konfirmasi, berhenti, batas kirim, hapus, dan sapuan."""
import hashlib
import json
import logging
import os
import stat

import pytest

import auth
import surel_ortu_alamat as alamat
import surel_ortu_dasar as dasar
import surel_ortu_sapu as sapu
from surel_ortu_kit import (AKUN_A, AKUN_B, AKUN_C, KINI, SUREL_A, SUREL_B, aktifkan,  # noqa: F401
                            akun_ke, baca_semua, daftar_alamat, isolasi_surel, keadaan_db, kiriman,
                            lingkungan, waktu)


def hidup(tmp_path, *id_akun):
    path = tmp_path / "sandi.json"
    akun = [{"pengguna": "ortu_%d" % i, "peran": "orang_tua", "id_akun": a, "garam": "00", "kunci": "00",
             "iterasi": 1000, "revisi_auth": 1} for i, a in enumerate(id_akun)]
    path.write_text(json.dumps({"akun": akun}))
    return path


# ── Berkas DB ───────────────────────────────────────────────────────────


def test_berkas_baru_dibuat_privat(lingkungan):
    daftar_alamat()
    assert stat.S_IMODE(os.stat(lingkungan.db).st_mode) == 0o600


def test_baca_tidak_pernah_membuat_berkas(lingkungan):
    assert alamat.ambil(AKUN_A) is None
    assert alamat.konfirmasi("a" * 64, KINI) is False
    assert alamat.berhenti("a" * 64, KINI) is False
    assert alamat.hapus(AKUN_A) is False
    assert alamat.sentuh_aktivitas(AKUN_A, KINI) is False
    assert not lingkungan.db.exists()


def test_symlink_ditolak_untuk_tulis_dan_baca(lingkungan):
    sasaran = lingkungan.tmp / "sasaran.db"
    lingkungan.db.symlink_to(sasaran)
    with pytest.raises(dasar.GalatSurelOrtu):
        alamat.simpan(AKUN_A, SUREL_A, KINI)
    with pytest.raises(dasar.GalatSurelOrtu):
        alamat.ambil(AKUN_A)
    assert not sasaran.exists()


def test_galat_db_tidak_memuat_path_atau_alamat(lingkungan):
    lingkungan.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    with pytest.raises(dasar.GalatSurelOrtu) as tangkap:
        alamat.simpan(AKUN_A, SUREL_A, KINI)
    assert SUREL_A not in str(tangkap.value) and str(lingkungan.tmp) not in str(tangkap.value)


# ── Normalisasi dan samar ───────────────────────────────────────────────


@pytest.mark.parametrize("mentah, hasil", [
    ("  Bunda.A@Contoh.TEST  ", "Bunda.A@contoh.test"),
    (SUREL_A, SUREL_A),
    ("tanpa-at", None),
    ("a@b", None),
    ("a@contoh.test, b@contoh.test", None),
    ("a@contoh.test\r\nBcc: x@contoh.test", None),
    ("a" * 260 + "@contoh.test", None),
    (None, None),
])
def test_normalisasi(mentah, hasil):
    assert alamat.normalisasi(mentah) == hasil


def test_samar_hanya_huruf_pertama_dan_domain():
    assert alamat.samar("bunda.a@contoh.test") == "b•••@contoh.test"


def test_alamat_tidak_sah_ditolak_tanpa_menggemakan(lingkungan):
    with pytest.raises(alamat.AlamatTidakSah) as tangkap:
        alamat.simpan(AKUN_A, "rahasia-tanpa-at", KINI)
    assert "rahasia" not in str(tangkap.value)
    assert not lingkungan.db.exists()


def test_id_akun_tidak_sah_ditolak(lingkungan):
    with pytest.raises(ValueError):
        alamat.simpan("akun_x", SUREL_A, KINI)


def test_repr_tidak_memuat_alamat_atau_token(lingkungan):
    baris = daftar_alamat()
    teks = repr(baris)
    assert SUREL_A not in teks
    assert baris.token_berhenti not in teks and baris.token_konfirmasi not in teks


# ── Simpan dan konfirmasi ───────────────────────────────────────────────


def test_alamat_baru_menunggu_dan_konfirmasi_diantrekan(lingkungan):
    hasil = alamat.simpan(AKUN_A, SUREL_A, KINI)
    baris = alamat.ambil(AKUN_A)
    assert (hasil.status, hasil.diantrekan, hasil.dibatasi) == ("menunggu", True, False)
    assert baris.status == "menunggu" and baris.aktif_pada is None
    assert baris.konfirmasi_hingga == waktu(hari=3)
    assert alamat.token_sah(baris.token_konfirmasi) and alamat.token_sah(baris.token_berhenti)
    assert baris.token_konfirmasi != baris.token_berhenti
    assert kiriman("jenis", "id_akun", "status") == [("konfirmasi", AKUN_A, "antre")]


def test_konfirmasi_mengaktifkan_sekali_saja(lingkungan):
    token = daftar_alamat().token_konfirmasi
    assert alamat.konfirmasi(token, waktu(jam=1)) is True
    baris = alamat.ambil(AKUN_A)
    assert baris.status == "aktif" and baris.aktif_pada == waktu(jam=1) and baris.token_konfirmasi is None
    assert alamat.konfirmasi(token, waktu(jam=2)) is False


def test_token_kedaluwarsa_ditolak(lingkungan):
    token = daftar_alamat().token_konfirmasi
    sebelum = keadaan_db()
    assert alamat.konfirmasi(token, waktu(hari=3)) is False
    assert keadaan_db() == sebelum


@pytest.mark.parametrize("token", ["", "a" * 63, "A" * 64, "g" * 64, "a" * 64 + "\n", None, "' OR 1=1 --"])
def test_token_bentuk_salah_ditolak(lingkungan, token):
    daftar_alamat()
    sebelum = keadaan_db()
    assert alamat.konfirmasi(token, KINI) is False
    assert alamat.berhenti(token, KINI) is False
    assert keadaan_db() == sebelum


def test_alamat_sama_yang_aktif_tidak_berubah(lingkungan):
    aktifkan()
    sebelum = alamat.ambil(AKUN_A)
    hasil = alamat.simpan(AKUN_A, SUREL_A, waktu(jam=5))
    assert (hasil.status, hasil.diantrekan) == ("aktif", False)
    assert alamat.ambil(AKUN_A) == sebelum
    assert kiriman("jenis") == []


def test_kirim_ulang_memakai_token_yang_sama_dan_membatalkan_antrean_lama(lingkungan):
    awal = daftar_alamat()
    hasil = alamat.ulang(AKUN_A, waktu(jam=1))
    baris = alamat.ambil(AKUN_A)
    assert hasil.diantrekan and baris.token_konfirmasi == awal.token_konfirmasi
    assert baris.konfirmasi_hingga == waktu(hari=3, jam=1)
    assert [b[0] for b in kiriman("status")] == ["batal", "antre"]
    assert len({b[0] for b in kiriman("kunci")}) == 2


def test_alamat_berbeda_mengganti_kedua_token(lingkungan):
    awal = aktifkan()
    alamat.simpan(AKUN_A, SUREL_B, waktu(jam=1))
    baris = alamat.ambil(AKUN_A)
    assert baris.status == "menunggu" and baris.aktif_pada is None
    assert baris.token_berhenti != awal.token_berhenti
    assert alamat.berhenti(awal.token_berhenti, waktu(jam=2)) is False
    assert alamat.ambil(AKUN_A).status == "menunggu"


def test_ulang_tanpa_alamat_tidak_membuat_apa_pun(lingkungan):
    assert alamat.ulang(AKUN_A, KINI) is None
    daftar_alamat(AKUN_B, SUREL_B)
    assert alamat.ulang(AKUN_A, KINI) is None
    assert baca_semua("SELECT id_akun FROM alamat") == [(AKUN_B,)]


# ── Berhenti ────────────────────────────────────────────────────────────


def test_berhenti_idempoten_dan_membatalkan_antrean(lingkungan):
    baris = daftar_alamat()
    assert alamat.berhenti(baris.token_berhenti, waktu(jam=1)) is True
    assert alamat.berhenti(baris.token_berhenti, waktu(jam=2)) is True
    sesudah = alamat.ambil(AKUN_A)
    assert sesudah.status == "berhenti" and sesudah.token_konfirmasi is None and sesudah.aktif_pada is None
    assert kiriman("status") == [("batal",)]
    assert alamat.konfirmasi(baris.token_konfirmasi, waktu(jam=3)) is False


def test_berhenti_lewat_akun_tidak_menyentuh_akun_lain(lingkungan):
    aktifkan()
    aktifkan(AKUN_B, SUREL_B)
    assert alamat.berhenti_akun(AKUN_A, waktu(jam=1)) is True
    assert alamat.ambil(AKUN_A).status == "berhenti"
    assert alamat.ambil(AKUN_B).status == "aktif"
    assert alamat.berhenti_akun(AKUN_C, KINI) is False


def test_aktifkan_lagi_kembali_menunggu_dengan_konfirmasi_baru(lingkungan):
    baris = aktifkan()
    alamat.berhenti(baris.token_berhenti, waktu(jam=1))
    hasil = alamat.simpan(AKUN_A, SUREL_A, waktu(jam=2))
    sesudah = alamat.ambil(AKUN_A)
    assert hasil.diantrekan and sesudah.status == "menunggu"
    assert sesudah.token_berhenti == baris.token_berhenti
    assert alamat.token_sah(sesudah.token_konfirmasi)


# ── Batas email konfirmasi ──────────────────────────────────────────────


def test_batas_tiga_konfirmasi_per_akun_dalam_24_jam(lingkungan):
    for n in range(3):
        assert alamat.simpan(AKUN_A, "alamat%d@contoh.test" % n, waktu(menit=n)).diantrekan
    hasil = alamat.simpan(AKUN_A, "alamat3@contoh.test", waktu(menit=3))
    assert (hasil.diantrekan, hasil.dibatasi) == (False, True)
    assert alamat.ambil(AKUN_A).alamat == "alamat3@contoh.test"
    assert len(kiriman("kunci")) == 3
    assert alamat.simpan(AKUN_A, "alamat3@contoh.test", waktu(jam=25)).diantrekan


def test_batas_tiga_konfirmasi_per_alamat_lintas_akun(lingkungan):
    for n in range(3):
        assert alamat.simpan(akun_ke(n), SUREL_A, waktu(menit=n)).diantrekan
    hasil = alamat.simpan(akun_ke(3), "BUNDA.A@contoh.test", waktu(menit=3))
    assert hasil.dibatasi and not hasil.diantrekan
    assert len(kiriman("kunci")) == 3


# ── Kotak surat (anti banjir) ───────────────────────────────────────────


@pytest.mark.parametrize("surel, kotak", [
    ("Bunda.A+promo@contoh.test", "bunda.a@contoh.test"),
    ("b.u.n.da+x+y@gmail.com", "bunda@gmail.com"),
    ("Bun.Da@googlemail.com", "bunda@gmail.com"),
    ("bun.da@contoh.test", "bun.da@contoh.test"),
])
def test_kotak_menyatukan_variasi_satu_kotak_surat(surel, kotak):
    assert alamat.kotak(surel) == kotak


def test_batas_tiga_konfirmasi_per_kotak_surat_lintas_akun_dan_variasi(lingkungan):
    for n, surel in enumerate(("korban+1@gmail.com", "kor.ban@gmail.com", "Korban@googlemail.com")):
        assert alamat.simpan(akun_ke(n), surel, waktu(menit=n)).diantrekan
    hasil = alamat.simpan(akun_ke(3), "k.orban+z@gmail.com", waktu(menit=3))
    assert (hasil.diantrekan, hasil.dibatasi) == (False, True)
    assert alamat.ambil(akun_ke(3)).alamat == "k.orban+z@gmail.com"  # yang dikirimi tetap seperti diketik
    sidik_kotak = hashlib.sha256(b"korban@gmail.com").hexdigest()
    assert kiriman("kotak_sidik") == [(sidik_kotak,)] * 3


def test_tanpa_kirim_konfirmasi_alamat_tersimpan_tanpa_antrean(lingkungan):
    hasil = alamat.simpan(AKUN_A, SUREL_A, KINI, kirim_konfirmasi=False)
    assert (hasil.status, hasil.diantrekan, hasil.dibatasi) == ("menunggu", False, True)
    assert alamat.ambil(AKUN_A).status == "menunggu" and kiriman("kunci") == []


def test_ada_konfirmasi_hanya_untuk_alamat_sekarang_yang_antre_atau_terkirim(lingkungan):
    assert alamat.ada_konfirmasi(AKUN_A, KINI) is False and not lingkungan.db.exists()
    alamat.simpan(AKUN_A, SUREL_A, KINI)
    assert alamat.ada_konfirmasi(AKUN_A, KINI) is True
    assert alamat.ada_konfirmasi(AKUN_A, waktu(hari=3, menit=1)) is False  # tautannya sudah habis
    for status, harap in (("terkirim", True), ("gagal", False), ("batal", False)):
        with dasar.buka_tulis() as kon:
            kon.execute("UPDATE kiriman SET status = ?", (status,))
        assert alamat.ada_konfirmasi(AKUN_A, KINI) is harap
    alamat.simpan(AKUN_A, SUREL_B, waktu(menit=1), kirim_konfirmasi=False)
    assert alamat.ada_konfirmasi(AKUN_A, waktu(menit=1)) is False


# ── Hapus dan aktivitas ─────────────────────────────────────────────────


def test_hapus_membuang_alamat_dan_antrean_akun_itu_saja(lingkungan):
    daftar_alamat()
    daftar_alamat(AKUN_B, SUREL_B)
    assert alamat.hapus(AKUN_A) is True
    assert baca_semua("SELECT id_akun FROM alamat") == [(AKUN_B,)]
    assert kiriman("id_akun") == [(AKUN_B,)]


def test_sentuh_aktivitas_maksimal_sekali_sehari(lingkungan):
    daftar_alamat()
    assert alamat.sentuh_aktivitas(AKUN_A, waktu(jam=2)) is False
    assert alamat.sentuh_aktivitas(AKUN_A, waktu(hari=2)) is True
    assert baca_semua("SELECT aktivitas_terakhir FROM alamat") == [(waktu(hari=2),)]
    assert alamat.sentuh_aktivitas(AKUN_B, waktu(hari=2)) is False


# ── Sapuan ──────────────────────────────────────────────────────────────


def test_sapu_retensi_365_hari(lingkungan):
    aktifkan()
    aktifkan(AKUN_B, SUREL_B, kini=waktu(hari=200))
    path_auth = hidup(lingkungan.tmp, AKUN_A, AKUN_B)
    hasil = sapu.sapu_terjadwal(waktu(hari=366), path_auth=path_auth)
    assert hasil == {"kedaluwarsa": 1, "yatim": 0}
    assert baca_semua("SELECT id_akun FROM alamat") == [(AKUN_B,)]


def test_sapu_yatim_menghapus_alamat_dan_antrean(lingkungan):
    daftar_alamat()
    daftar_alamat(AKUN_B, SUREL_B)
    path_auth = hidup(lingkungan.tmp, AKUN_B)
    assert sapu.sapu_terjadwal(waktu(hari=2), path_auth=path_auth) == {"kedaluwarsa": 0, "yatim": 1}
    assert baca_semua("SELECT id_akun FROM alamat") == [(AKUN_B,)]
    assert kiriman("id_akun") == [(AKUN_B,)]


def test_sapu_yatim_menunggu_tenggang_sehari(lingkungan):
    daftar_alamat()
    path_auth = hidup(lingkungan.tmp, AKUN_B)
    assert sapu.sapu_terjadwal(waktu(jam=2), path_auth=path_auth) == {"kedaluwarsa": 0, "yatim": 0}


def test_sapu_daftar_akun_kosong_tidak_menghapus(lingkungan):
    daftar_alamat()
    with pytest.raises(ValueError):
        sapu.sapu_terjadwal(waktu(hari=2), path_auth=lingkungan.tmp / "tidak-ada.json")
    assert len(baca_semua("SELECT 1 FROM alamat")) == 1


def test_sapu_yatim_melewati_batas_dibatalkan_utuh(lingkungan, caplog):
    for n in range(8):
        daftar_alamat(akun_ke(n), "a%d@contoh.test" % n)
    path_auth = hidup(lingkungan.tmp, akun_ke(0))
    with caplog.at_level(logging.WARNING):
        assert sapu.sapu_terjadwal(waktu(hari=2), path_auth=path_auth) is None
    assert len(baca_semua("SELECT 1 FROM alamat")) == 8
    assert "contoh.test" not in caplog.text and "akun_" not in caplog.text


def test_sapu_ditahan_throttle_enam_jam(lingkungan):
    daftar_alamat()
    path_auth = hidup(lingkungan.tmp, AKUN_A)
    assert sapu.sapu_terjadwal(KINI, path_auth=path_auth) is not None
    assert sapu.sapu_terjadwal(waktu(jam=5), path_auth=path_auth) is None
    assert sapu.sapu_terjadwal(waktu(jam=6), path_auth=path_auth) is not None


def test_sapu_tanpa_berkas_tidak_membuat_apa_pun(lingkungan):
    assert sapu.sapu_terjadwal(KINI, path_auth=lingkungan.tmp / "sandi.json") is None
    assert not lingkungan.db.exists()


def test_akun_hidup_dibaca_dari_berkas_sandi_bawaan(lingkungan):
    daftar_alamat()
    hidup(lingkungan.tmp, AKUN_B)
    assert auth.BERKAS_SANDI == lingkungan.tmp / "sandi.json"
    assert sapu.sapu_terjadwal(waktu(hari=2))["yatim"] == 1


# ── Sambutan pendaftaran ────────────────────────────────────────────────


@pytest.mark.parametrize("sambutan, data", [
    (None, {}), ({"baru": 1}, {"baru": 1}), ({"baru": 1, "tka": 1}, {"baru": 1, "tka": 1}),
    ({"baru": 1, "tka": 0, "nama": "Raka Sintetis"}, {"baru": 1}),
])
def test_sambutan_tersimpan_di_data_konfirmasi(lingkungan, sambutan, data):
    alamat.simpan(AKUN_A, SUREL_A, KINI, sambutan=sambutan)
    assert [json.loads(b[0]) for b in kiriman("data")] == [data]


def test_kirim_ulang_dan_ganti_alamat_memakai_teks_lama(lingkungan):
    alamat.simpan(AKUN_A, SUREL_A, KINI, sambutan={"baru": 1})
    alamat.ulang(AKUN_A, waktu(menit=1))
    alamat.simpan(AKUN_A, SUREL_B, waktu(menit=2))
    assert [b[0] for b in kiriman("data")][1:] == ["{}", "{}"]

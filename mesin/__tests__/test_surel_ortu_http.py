"""Rute /orang-tua/email dan tautan publik /surel/...: peran, isian, GET tanpa efek, dan batas tebakan."""
import logging
import re
from types import SimpleNamespace

import pytest

import akun_ortu_http
import akun_ortu_kelola_http
import laju_masuk
import surel_ortu_alamat as alamat
import surel_ortu_http as http
from surel_ortu_kit import (AKUN_A, AKUN_B, SANDI_LAMA, SUREL_A, SUREL_B, WA_B, Penangan, aktifkan,  # noqa: F401
                            daftar_alamat, daftarkan_ortu, isolasi_surel, keadaan_db, kiriman, lingkungan, ortu,
                            peran_lain, waktu)

RUTE = "/orang-tua/email"


@pytest.fixture(autouse=True)
def jam_dan_laju(monkeypatch):
    """Jam rute dipaku ke KINI; hitungan tebakan dikosongkan."""
    jam = SimpleNamespace(kini=waktu())
    monkeypatch.setattr(http, "_kini", lambda: jam.kini)
    laju_masuk._reset()
    yield jam
    laju_masuk._reset()


def isian(surel=SUREL_A, sandi=SANDI_LAMA) -> dict:
    return {"email": surel, "sandi": sandi}


@pytest.fixture
def akun(lingkungan):
    """Mengisi alamat butuh sandi, jadi akunnya harus ada."""
    daftarkan_ortu()
    return lingkungan


def get(principal=None, jalur=RUTE, **opsi):
    p = Penangan(principal, **opsi)
    assert http.tangani_get(p, jalur) is True
    return p


def post(principal=None, jalur=RUTE, form=None, **opsi):
    p = Penangan(principal, {} if form is None else form, **opsi)
    assert http.tangani_post(p, jalur) is True
    return p


# ── /orang-tua/email ────────────────────────────────────────────────────


def test_belum_ada_alamat_menampilkan_form(lingkungan):
    p = get(ortu())
    assert p.kode == 200 and 'type="email"' in p.teks and 'name="email"' in p.teks
    assert 'value="berhenti"' not in p.teks and not lingkungan.db.exists()


def test_simpan_lalu_menunggu_dengan_alamat_samar(akun):
    p = post(ortu(), form=isian("  Bunda.A@Contoh.TEST "))
    assert (p.kode, p.tujuan) == (303, RUTE)
    assert kiriman("jenis", "status") == [("konfirmasi", "antre")]
    hal = get(ortu())
    assert "Cek email Ayah/Bunda" in hal.teks and "B•••@contoh.test" in hal.teks
    assert "Bunda.A@" not in hal.teks and 'value="ulang"' in hal.teks
    assert alamat.ambil(AKUN_A).token_konfirmasi not in hal.teks


def test_aktif_menampilkan_tombol_berhenti_lalu_berhenti(lingkungan):
    aktifkan()
    hal = get(ortu())
    assert 'value="berhenti"' in hal.teks and SUREL_A not in hal.teks
    assert alamat.ambil(AKUN_A).token_berhenti not in hal.teks
    assert post(ortu(), form={"aksi": "berhenti"}).kode == 303
    assert alamat.ambil(AKUN_A).status == "berhenti"
    hal = get(ortu())
    assert 'value="ulang"' in hal.teks and "Aktifkan lagi" in hal.teks
    assert post(ortu(), form={"aksi": "ulang"}).kode == 303
    assert alamat.ambil(AKUN_A).status == "menunggu"


@pytest.mark.parametrize("form", [
    {}, {"aksi": "hapus"}, {"aksi": ""}, {"email": SUREL_A, "aksi": "ulang"}, {"email": SUREL_A, "id_akun": AKUN_B},
    {"status": "aktif"}, [("email", SUREL_A), ("email", SUREL_B)], {"email": SUREL_A}, {"sandi": SANDI_LAMA},
    {"aksi": "ulang", "sandi": SANDI_LAMA}, {"email": SUREL_A, "sandi": SANDI_LAMA, "id_akun": AKUN_B},
])
def test_kolom_asing_atau_ganda_ditolak_tanpa_efek(lingkungan, form):
    assert post(ortu(), form=form).kode == 400
    assert not lingkungan.db.exists()


def test_alamat_tidak_sah_tidak_dipantulkan(akun):
    p = post(ortu(), form=isian('"><script>x</script>'))
    assert p.kode == 400 and "Alamat email belum sah" in p.teks
    assert "<script>x" not in p.teks and "&lt;script" not in p.teks
    assert not akun.db.exists()


def test_batas_konfirmasi_memberi_pesan_coba_besok(akun):
    for _ in range(2):
        post(ortu(), form=isian())
    assert post(ortu(), form={"aksi": "ulang"}).kode == 303
    p = post(ortu(), form={"aksi": "ulang"})
    assert p.kode == 429 and "Coba lagi besok" in p.teks and SUREL_A not in p.teks
    assert len(kiriman("kunci")) == 3


def test_menunggu_tanpa_konfirmasi_tidak_menyuruh_menekan_tautan(lingkungan, jam_dan_laju):
    alamat.simpan(AKUN_A, SUREL_A, jam_dan_laju.kini, kirim_konfirmasi=False)
    teks = get(ortu()).teks
    assert "sudah tersimpan. Tekan Kirim ulang untuk mendapat email konfirmasi." in teks
    assert "Tekan tautan konfirmasi" not in teks
    assert post(ortu(), form={"aksi": "ulang"}).kode == 303
    assert "Tekan tautan konfirmasi di email b•••@contoh.test" in get(ortu()).teks


def test_post_tautan_melewati_batas_tubuh_ditolak_tanpa_efek(lingkungan):
    baik = "/surel/konfirmasi/" + daftar_alamat().token_konfirmasi
    sebelum = keadaan_db()
    p = post(jalur=baik, form={"isi": "x" * 100_000})
    assert p.kode == 400 and p.jalur_kirim == "tautan" and keadaan_db() == sebelum


def test_db_rusak_503_tanpa_bocor(akun, caplog):
    akun.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    with caplog.at_level(logging.WARNING):
        for p in (get(ortu()), post(ortu(), form=isian())):
            assert p.kode == 503 and SUREL_A not in p.teks
    assert "GalatSurelOrtu" in caplog.text and SUREL_A not in caplog.text


# ── Mengisi atau mengganti alamat wajib sandi akun ──────────────────────


@pytest.mark.parametrize("awal", ["belum", "menunggu", "aktif", "berhenti"])
def test_form_alamat_memuat_medan_sandi(akun, awal):
    if awal == "menunggu":
        daftar_alamat()
    elif awal != "belum":
        baris = aktifkan()
        if awal == "berhenti":
            alamat.berhenti(baris.token_berhenti, waktu())
    teks = get(ortu()).teks
    assert "Sandi akun" in teks and teks.count('name="sandi"') == 1 and teks.count('type="password"') == 1


@pytest.mark.parametrize("sandi, pesan", [("salah-sintetis", "Sandi akun belum cocok. Email belum diubah."),
                                          ("", "Isi sandi akun Ayah/Bunda.")])
def test_sandi_salah_atau_kosong_tidak_menyimpan_apa_pun(akun, sandi, pesan):
    aktifkan()
    sebelum = keadaan_db()
    p = post(ortu(), form=isian(SUREL_B, sandi))
    assert p.kode == 200 and pesan in p.teks and SUREL_B not in p.teks
    assert keadaan_db() == sebelum


def test_sandi_salah_untuk_alamat_pertama_tidak_membuat_db_email(akun):
    assert post(ortu(), form=isian(sandi="salah-sintetis")).kode == 200
    assert not akun.db.exists()


def test_tebakan_sandi_sekeranjang_dengan_ganti_pin(akun):
    for _ in range(laju_masuk.BATAS_GAGAL):
        post(ortu(), form=isian(sandi="salah-sintetis"))
    p = post(ortu(), form=isian())
    assert p.kode == 429 and akun_ortu_http.PESAN_LAJU in p.teks and not akun.db.exists()
    ganti_pin = Penangan(ortu(), {})
    assert laju_masuk.sedang_diblokir(*akun_ortu_http._kunci_laju(ganti_pin, ortu()))


def test_tebakan_dari_login_anak_ikut_menahan_email(akun):
    penangan = Penangan(ortu(), {})
    for _ in range(laju_masuk.BATAS_GAGAL):
        akun_ortu_kelola_http._tolak_sandi(penangan, ortu(), "salah-sintetis", "x")
    assert post(ortu(), form=isian()).kode == 429


def test_ulang_dan_berhenti_tetap_tanpa_sandi(akun):
    aktifkan()
    assert post(ortu(), form={"aksi": "berhenti"}).kode == 303
    assert post(ortu(), form={"aksi": "ulang"}).kode == 303
    assert alamat.ambil(AKUN_A).status == "menunggu"


# ── Peran ───────────────────────────────────────────────────────────────

BUKAN_ORTU = [peran_lain("murid"), peran_lain("guru"), peran_lain("admin"), peran_lain("orang_tua", "basic", AKUN_A)]


@pytest.mark.parametrize("principal", BUKAN_ORTU, ids=["murid", "guru", "admin", "ortu-basic"])
def test_peran_lain_404_tanpa_efek(lingkungan, principal):
    aktifkan()
    sebelum = keadaan_db()
    halaman_get = get(principal)
    assert halaman_get.kode == 404 and "•••" not in halaman_get.teks
    for form in ({"email": SUREL_B}, {"aksi": "berhenti"}, {"aksi": "ulang"}):
        assert post(principal, form=form).kode == 404
    assert keadaan_db() == sebelum


def test_anonim_diarahkan_masuk_tanpa_efek(lingkungan):
    for p in (get(None), post(None, form={"email": SUREL_A})):
        assert (p.kode, p.tujuan) == (303, "/masuk")
    assert not lingkungan.db.exists()


def test_anak_dalam_mode_anak_diantar_ke_layar_kunci(lingkungan, monkeypatch):
    aktifkan()
    monkeypatch.setattr(akun_ortu_http, "mode_anak_aktif", lambda penangan: True)
    p = get(peran_lain("murid"))
    assert (p.kode, p.tujuan) == (303, "/orang-tua/kunci") and p.isi == b""
    assert post(peran_lain("murid"), form={"aksi": "berhenti"}).kode == 404
    assert alamat.ambil(AKUN_A).status == "aktif"


def test_akun_lain_tidak_tersentuh_dan_tidak_terlihat(akun):
    daftarkan_ortu(AKUN_B, WA_B)
    aktifkan()
    aktifkan(AKUN_B, SUREL_B)
    lama = alamat.ambil(AKUN_A)
    assert "b•••@" not in get(ortu(AKUN_B)).teks
    post(ortu(AKUN_B), form={"aksi": "berhenti"})
    assert post(ortu(AKUN_B), form=isian("lain@contoh.test")).kode == 303
    assert alamat.ambil(AKUN_A) == lama


# ── Tautan publik ───────────────────────────────────────────────────────


@pytest.mark.parametrize("jalur", ["/orang-tua", "/orang-tua/email/x", "/surel", "/surel/", "/surel/lain/x",
                                   "/surel/konfirmasi/a/b"])
def test_jalur_lain_bukan_milik_modul_ini(lingkungan, jalur):
    assert http.tangani_get(Penangan(), jalur) is False
    assert http.tangani_post(Penangan(form={}), jalur) is False


def test_get_tautan_tidak_mengubah_apa_pun(lingkungan):
    baris = daftar_alamat()
    sebelum = keadaan_db()
    for jalur in ("/surel/konfirmasi/" + baris.token_konfirmasi, "/surel/berhenti/" + baris.token_berhenti):
        p = get(jalur=jalur)
        assert p.kode == 200 and p.jalur_kirim == "tautan"
        assert 'method="post" action="%s"' % jalur in p.teks
    assert keadaan_db() == sebelum


def test_get_tautan_tidak_membuka_db(lingkungan):
    lingkungan.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    assert get(jalur="/surel/konfirmasi/" + "a" * 64).kode == 200
    assert not lingkungan.db.read_bytes().startswith(b"SQLite")


@pytest.mark.parametrize("token", ["", "abc", "A" * 64, '"><script>'])
def test_token_bentuk_salah_404_tanpa_dipantulkan(lingkungan, token):
    for p in (get(jalur="/surel/konfirmasi/" + token), post(jalur="/surel/berhenti/" + token)):
        assert p.kode == 404 and "Tautan ini sudah tidak berlaku" in p.teks
        assert "<script>\"" not in p.teks and "A" * 64 not in p.teks


def test_konfirmasi_lewat_post_lalu_bekas(lingkungan):
    jalur = "/surel/konfirmasi/" + daftar_alamat().token_konfirmasi
    p = post(jalur=jalur)
    assert p.kode == 200 and p.jalur_kirim == "tautan" and "sudah dikonfirmasi" in p.teks
    assert alamat.ambil(AKUN_A).status == "aktif"
    ulang = post(jalur=jalur)
    assert ulang.kode == 404 and "Tautan ini sudah tidak berlaku" in ulang.teks


def test_token_kedaluwarsa_sama_dengan_token_salah(lingkungan, jam_dan_laju):
    token = daftar_alamat().token_konfirmasi
    jam_dan_laju.kini = waktu(hari=4)
    lama, asing = post(jalur="/surel/konfirmasi/" + token), post(jalur="/surel/konfirmasi/" + "a" * 64)
    assert (lama.kode, lama.isi) == (asing.kode, asing.isi) and lama.kode == 404


def test_berhenti_lewat_post_idempoten_tanpa_masuk(lingkungan):
    baris = aktifkan()
    jalur = "/surel/berhenti/" + baris.token_berhenti
    for _ in range(2):
        p = post(jalur=jalur)
        assert p.kode == 200 and "sudah dihentikan" in p.teks
    assert alamat.ambil(AKUN_A).status == "berhenti"


def test_token_konfirmasi_tidak_bisa_dipakai_untuk_berhenti_dan_sebaliknya(lingkungan):
    baris = daftar_alamat()
    assert post(jalur="/surel/berhenti/" + baris.token_konfirmasi).kode == 404
    assert post(jalur="/surel/konfirmasi/" + baris.token_berhenti).kode == 404
    assert alamat.ambil(AKUN_A).status == "menunggu"


def test_halaman_tautan_tanpa_data_akun(lingkungan):
    baris = daftar_alamat()
    jalur = "/surel/konfirmasi/" + baris.token_konfirmasi
    for p in (get(jalur=jalur), post(jalur=jalur), post(jalur="/surel/berhenti/" + baris.token_berhenti)):
        markup = re.sub(r"<style>.*?</style>", "", p.teks, flags=re.S)  # CSS bersama berkomentar nama rute
        for bocor in (SUREL_A, "b•••@", "contoh.test", AKUN_A, "/murid", "<a "):
            assert bocor not in markup
        assert 'src="http' not in markup and "fbq(" not in p.teks  # URL bertoken: tanpa sumber luar


def test_lima_token_salah_memblokir_per_ip(lingkungan):
    baik = "/surel/konfirmasi/" + daftar_alamat().token_konfirmasi
    for n in range(5):
        assert post(jalur="/surel/konfirmasi/" + ("%064x" % n)).kode == 404
    assert post(jalur=baik).kode == 429
    assert alamat.ambil(AKUN_A).status == "menunggu"
    assert post(jalur=baik, ip="198.51.100.7").kode == 200


def test_post_tautan_db_rusak_503_tidak_dihitung(lingkungan, caplog):
    lingkungan.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    jalur = "/surel/berhenti/" + "c" * 64
    with caplog.at_level(logging.WARNING):
        for _ in range(7):
            assert post(jalur=jalur).kode == 503
    assert "c" * 64 not in caplog.text


def test_log_rute_tanpa_alamat_dan_token(akun, caplog):
    with caplog.at_level(logging.DEBUG):
        post(ortu(), form=isian())
        token = alamat.ambil(AKUN_A).token_konfirmasi
        get(jalur="/surel/konfirmasi/" + token)
        post(jalur="/surel/konfirmasi/" + token)
        post(jalur="/surel/konfirmasi/" + token)
    assert SUREL_A not in caplog.text and token not in caplog.text

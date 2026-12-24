"""Alat admin akun orang tua lewat HTTP nyata (plan 24 Des 2026, F5b, Kritis). Data sintetis."""
import re

import pytest

import akun_ortu_store as ortu
import auth
import database
import kontak_akun
import laju_masuk
import sessions
from admin_ortu_kit import (ALASAN, POLA_FORM, RUTE, SANDI_ADMIN, WA_BARU, aksi, alamat, baris, halaman, id_admin,
                            isian, jejak, keadaan, kirim, kontak_anak, masuk, minta, potret_anak, sambung,
                            semua_isian, tanpa_nomor, tinjau, token_dari)
from akun_ortu_kit import (KINI, KOORDINATOR, PIN, SANDI, WA, WA_LAIN, daftarkan, mulai, pasang_pin,
                            siapkan_lembaga)
from http_test_kit import SANDI_GURU, ServerUji

ID_ORTU_LAIN = "akun_" + "e" * 32
POLA_SANDI = re.compile(r'readonly value="([^"]+)"')


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        uji.lembaga = siapkan_lembaga()
        yield uji
    finally:
        uji.berhenti()


@pytest.fixture
def admin(server):
    return token_dari("admin-sintetis", SANDI_ADMIN)


@pytest.fixture
def anak_lama(server):
    """Anak warisan: punya login murid dan kontak, belum tersambung ke akun orang tua."""
    with server.buka() as kon:
        siswa_id = database.tambah_siswa(kon, "Sinta Sintetis", "P3", pemilik=KOORDINATOR)
    auth.tambah_akun("anak-sinta", SANDI, "murid", siswa_id=siswa_id)
    return siswa_id


@pytest.fixture
def ortu_lain(server):
    """Akun orang tua terdaftar tanpa anak."""
    principal = auth.terbitkan_akun_orang_tua(ID_ORTU_LAIN, SANDI)
    with server.buka() as kon:
        ortu.daftarkan_login(kon, ID_ORTU_LAIN, WA_LAIN, KINI)
    return principal


@pytest.fixture
def keluarga(server):
    hasil = daftarkan(server.lembaga)
    pasang_pin(hasil)
    return hasil


@pytest.fixture
def dua_anak(server, keluarga):
    """Akun `keluarga` memegang dua anak; mengembalikan (hasil, siswa_id kedua)."""
    with server.buka() as kon:
        siswa_id = database.tambah_siswa(kon, "Adik Sintetis", "P3", pemilik=KOORDINATOR)
        ortu.sambungkan(kon, keluarga.principal.id_akun, siswa_id, id_admin(), ALASAN, KINI)
    auth.tambah_akun("anak-adik", SANDI, "murid", siswa_id=siswa_id)
    return keluarga, siswa_id


# --- sambungkan ------------------------------------------------------------------------------------------


def test_belum_tersambung_hanya_menawarkan_tinjau(server, admin, anak_lama, ortu_lain):
    isi = halaman(server, admin, anak_lama)
    assert "Akun orang tua" in isi
    assert [aksi_ for aksi_, _ in POLA_FORM.findall(isi)] == [RUTE + "tinjau"]


def test_tinjau_menampilkan_ringkasan_tanpa_efek(server, admin, anak_lama, dua_anak):
    sebelum = keadaan(server)
    kode, isi, tajuk = tinjau(server, admin, anak_lama, wa="0812-0000-0001")
    assert kode == 200
    assert keadaan(server) == sebelum
    assert "Sinta Sintetis" in isi and "••• 0001" in isi
    assert "2 anak lain" in isi
    assert tajuk["Cache-Control"] == "no-store"
    tanpa_nomor(isi)


def test_sambung_dua_langkah_mencatat_jejak(server, admin, anak_lama, ortu_lain):
    assert sambung(server, admin, anak_lama)[0] == 200
    assert baris(server, "SELECT id_akun, siswa_id, oleh, alasan, dicabut FROM wali_anak") == [
        (ID_ORTU_LAIN, anak_lama, id_admin(), ALASAN, None)]
    isi = halaman(server, admin, anak_lama)
    assert "••• 0002" in isi and "tersambung" in isi.lower()


def test_sambung_ke_nomor_belum_terbukti_menyetel_ulang_sandi(server, admin, anak_lama, ortu_lain):
    """Pendaftar nomor belum tentu pemiliknya: sandi buatannya mati, sandi baru dikirim admin ke nomor itu."""
    pendaftar = sessions.buat_dari_principal(ortu_lain)
    _, tinjauan, _ = tinjau(server, admin, anak_lama)
    assert "Sandi akun ini akan disetel ulang" in tinjauan
    kode, isi, tajuk = sambung(server, admin, anak_lama)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    (baru,) = POLA_SANDI.findall(isi)
    tanpa_nomor(isi)
    assert minta(server, "/orang-tua", token=pendaftar)[0] == 303
    assert masuk(server, WA_LAIN, SANDI)[0] != 303
    assert masuk(server, WA_LAIN, baru) == (303, "/orang-tua")
    assert jejak(server) == [(ID_ORTU_LAIN, "reset_sandi", id_admin(), ALASAN)]


def test_sambung_berikutnya_tidak_menyetel_ulang_sampai_nomor_diganti(server, admin, anak_lama, ortu_lain):
    sambung(server, admin, anak_lama)
    with server.buka() as kon:
        kedua, ketiga = (database.tambah_siswa(kon, nama, "P3", pemilik=KOORDINATOR)
                         for nama in ("Adik Sintetis", "Bungsu Sintetis"))
    _, tinjauan, _ = tinjau(server, admin, kedua)
    assert "akan disetel ulang" not in tinjauan
    akun = auth.cari_akun_id(ID_ORTU_LAIN, "orang_tua")
    kode, _, tajuk = sambung(server, admin, kedua)
    assert (kode, tajuk["Location"]) == (303, alamat(kedua) + "&pesan=ortu-sambung")
    assert auth.cari_akun_id(ID_ORTU_LAIN, "orang_tua") == akun
    assert aksi(server, admin, anak_lama, "nomor", wa=WA_BARU)[0] == 303
    assert sambung(server, admin, ketiga, wa=WA_BARU)[0] == 200


def test_sambung_gagal_tulis_sandi_tidak_menyambung(server, admin, anak_lama, ortu_lain, monkeypatch):
    def gagal(*_argumen, **_kata):
        raise OSError("disk penuh")

    monkeypatch.setattr(auth, "setel_sandi_orang_tua", gagal)
    assert sambung(server, admin, anak_lama)[0] == 503
    assert jejak(server) == baris(server, "SELECT id FROM wali_anak") == []


def test_nomor_sama_tidak_pernah_menyambung_sendiri(server, admin, anak_lama, ortu_lain):
    with server.buka() as kon:
        kontak_akun.simpan(kon, auth.cari_akun("anak-sinta")["id_akun"], WA_LAIN, "2026-12-01T00:00:00")
    halaman(server, admin, anak_lama)
    assert baris(server, "SELECT COUNT(*) FROM wali_anak") == [(0,)]


def test_nomor_tak_terdaftar_ditolak_jelas(server, admin, anak_lama):
    sebelum = keadaan(server)
    kode, isi, _ = tinjau(server, admin, anak_lama, wa=WA_BARU)
    assert kode == 400 and "belum terdaftar sebagai akun orang tua" in isi
    tanpa_nomor(isi)
    assert keadaan(server) == sebelum


@pytest.mark.parametrize("wa, alasan", [("12345", ALASAN), ("", ALASAN), (WA_LAIN, "   "), (WA_LAIN, "a" * 201)])
def test_isian_tinjau_tak_sah_ditolak(server, admin, anak_lama, ortu_lain, wa, alasan):
    sebelum = keadaan(server)
    kode, isi, _ = tinjau(server, admin, anak_lama, wa=wa, alasan=alasan)
    assert kode == 400
    tanpa_nomor(isi)
    assert keadaan(server) == sebelum


def test_field_asing_ditolak(server, admin, anak_lama, ortu_lain):
    data = {**isian(halaman(server, admin, anak_lama), "tinjau"), "wa": WA_LAIN, "alasan": ALASAN, "siswa_id": "1"}
    sebelum = keadaan(server)
    assert kirim(server, admin, "tinjau", data)[0] == 400
    _, isi, _ = tinjau(server, admin, anak_lama)
    data = {**isian(isi, "sambung"), "reauth": SANDI_ADMIN, "id_akun": ID_ORTU_LAIN}
    assert kirim(server, admin, "sambung", data)[0] == 400
    assert keadaan(server)[2] == sebelum[2]


def test_sandi_admin_salah_tanpa_efek(server, admin, anak_lama, ortu_lain):
    _, isi, _ = tinjau(server, admin, anak_lama)
    sebelum = keadaan(server)
    assert kirim(server, admin, "sambung", {**isian(isi, "sambung"), "reauth": "salah-sintetis"})[0] == 403
    assert keadaan(server) == sebelum


def test_anak_yang_sudah_punya_wali_tidak_disambung_ulang(server, admin, anak_lama, ortu_lain, keluarga):
    _, isi, _ = tinjau(server, admin, anak_lama)
    with server.buka() as kon:
        ortu.sambungkan(kon, keluarga.principal.id_akun, anak_lama, id_admin(), ALASAN, KINI)
    sebelum = keadaan(server)
    assert kirim(server, admin, "sambung", {**isian(isi, "sambung"), "reauth": SANDI_ADMIN})[0] == 409
    assert keadaan(server)[2] == sebelum[2]


def test_anak_tanpa_login_murid_diberi_peringatan(server, admin, ortu_lain):
    with server.buka() as kon:
        siswa_id = database.tambah_siswa(kon, "Tanpa Login", "P3", pemilik=KOORDINATOR)
    assert "belum punya login murid aktif" in halaman(server, admin, siswa_id)


# --- lepas -----------------------------------------------------------------------------------------------


def test_lepas_mencabut_satu_anak_saja(server, admin, dua_anak):
    hasil, adik = dua_anak
    isi = halaman(server, admin, adik)
    assert "data-konfirmasi=" in isi and "Data belajar" in isi and "••• 0001" in isi
    assert re.search(r"<dt>Anak di akun ini</dt><dd>2</dd>", isi)
    tanpa_nomor(isi.split("Akun orang tua", 1)[1])
    kode, _, tajuk = aksi(server, admin, adik, "lepas")
    assert kode == 303 and tajuk["Location"].endswith("&pesan=ortu-lepas")
    assert baris(server, "SELECT siswa_id, dicabut_oleh, dicabut_alasan FROM wali_anak WHERE dicabut IS NOT NULL") == [
        (adik, id_admin(), ALASAN)]
    assert baris(server, "SELECT siswa_id FROM wali_anak WHERE dicabut IS NULL") == [(hasil.siswa_id,)]
    assert baris(server, "SELECT COUNT(*) FROM siswa WHERE id = ?", (adik,)) == [(1,)]


def test_lepas_diulang_tidak_berefek(server, admin, keluarga):
    data = {**isian(halaman(server, admin, keluarga.siswa_id), "lepas"), "reauth": SANDI_ADMIN, "alasan": ALASAN}
    assert kirim(server, admin, "lepas", data)[0] == 303
    sebelum = keadaan(server)
    assert kirim(server, admin, "lepas", data)[0] == 409
    assert keadaan(server)[2] == sebelum[2]


@pytest.mark.parametrize("rute", ["lepas", "hapus"])
def test_dilepas_mematikan_sesi_anak_yang_dibuka_orang_tua_lama(server, admin, dua_anak, rute):
    hasil, adik = dua_anak
    _, mode_anak = mulai(hasil)
    sesi_adik = token_dari("anak-adik", SANDI)
    assert minta(server, "/murid", token=mode_anak)[0] == minta(server, "/murid", token=sesi_adik)[0] == 200
    kode, _, tajuk = aksi(server, admin, hasil.siswa_id, rute)
    assert kode == 303
    for jalur in ("/murid", "/murid/orang-tua"):
        kode, _, lokasi = minta(server, jalur, token=mode_anak)
        assert kode == 303 and lokasi["Location"].split("?")[0] == "/masuk", jalur
    assert (sessions.ambil_principal(sesi_adik) is None) is (rute == "hapus")  # lepas hanya menyentuh anak itu
    assert "setel ulang sandi login anak" in minta(server, tajuk["Location"], token=admin)[1]


def test_lepas_gagal_mematikan_sesi_tidak_melepas(server, admin, keluarga, monkeypatch):
    def gagal(*_argumen, **_kata):
        raise OSError("disk penuh")

    monkeypatch.setattr(auth, "naikkan_revisi_auth", gagal)
    assert aksi(server, admin, keluarga.siswa_id, "lepas")[0] == 503
    assert baris(server, "SELECT COUNT(*) FROM wali_anak WHERE dicabut IS NULL") == [(1,)]


@pytest.mark.parametrize("rute", ["lepas", "sandi", "nomor", "hapus"])
def test_alasan_wajib_di_tiap_aksi(server, admin, keluarga, rute):
    tambahan = {"wa": WA_BARU} if rute == "nomor" else {}
    data = {**isian(halaman(server, admin, keluarga.siswa_id), rute), "reauth": SANDI_ADMIN, **tambahan}
    sebelum = keadaan(server)
    assert kirim(server, admin, rute, data)[0] == 400
    assert kirim(server, admin, rute, {**data, "alasan": "  "})[0] == 400
    assert kirim(server, admin, rute, {**data, "alasan": ALASAN, "asing": "1"})[0] == 400
    assert keadaan(server)[2] == sebelum[2] and keadaan(server)[0] == sebelum[0]


# --- reset sandi -----------------------------------------------------------------------------------------


def test_setel_ulang_sandi_tampil_sekali_dan_mematikan_sesi_lama(server, admin, keluarga):
    lama = sessions.buat_dari_principal(keluarga.principal)
    assert minta(server, "/orang-tua", token=lama)[0] == 200
    data = {**isian(halaman(server, admin, keluarga.siswa_id), "sandi"), "reauth": SANDI_ADMIN, "alasan": ALASAN}
    kode, isi, tajuk = kirim(server, admin, "sandi", data)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store" and "Location" not in tajuk
    (baru,) = POLA_SANDI.findall(isi)
    assert isi.count(baru) == 1
    tanpa_nomor(isi)
    assert minta(server, "/orang-tua", token=lama)[0] == 303
    assert masuk(server, WA, SANDI)[0] != 303
    assert masuk(server, WA, baru) == (303, "/orang-tua")
    assert jejak(server) == [(keluarga.principal.id_akun, "reset_sandi", id_admin(), ALASAN)]
    assert baru not in halaman(server, admin, keluarga.siswa_id)
    sebelum = keadaan(server)
    assert kirim(server, admin, "sandi", data)[0] == 409
    assert keadaan(server)[0] == sebelum[0]


def test_setel_ulang_sandi_menutup_jalan_pin_dari_mode_anak(server, admin, keluarga):
    _, token_anak = mulai(keluarga)
    assert aksi(server, admin, keluarga.siswa_id, "sandi")[0] == 200
    kode, _, tajuk = minta(server, "/orang-tua/kunci", token=token_anak, data={"pin": PIN})
    assert kode != 303 and "Set-Cookie" not in tajuk


def test_setel_ulang_gagal_tulis_sandi_tidak_menyisakan_jejak(server, admin, keluarga, monkeypatch):
    def gagal(*_argumen, **_kata):
        raise OSError("disk penuh")

    monkeypatch.setattr(auth, "setel_sandi_orang_tua", gagal)
    assert aksi(server, admin, keluarga.siswa_id, "sandi")[0] == 503
    assert jejak(server) == []


# --- ganti nomor -----------------------------------------------------------------------------------------


def test_ganti_nomor_memperbarui_login_dan_kontak_semua_anak(server, admin, dua_anak):
    hasil, adik = dua_anak
    kode, _, tajuk = aksi(server, admin, adik, "nomor", wa="0812-0000-0009")
    assert kode == 303 and tajuk["Location"] == alamat(adik) + "&pesan=ortu-nomor"
    assert baris(server, "SELECT wa FROM ortu_login") == [(WA_BARU,)]
    assert kontak_anak(server, hasil.siswa_id) == kontak_anak(server, adik) == WA_BARU
    assert jejak(server) == [(hasil.principal.id_akun, "ganti_wa", id_admin(), ALASAN)]
    assert masuk(server, WA_BARU, SANDI) == (303, "/orang-tua")
    assert masuk(server, WA, SANDI)[0] != 303


@pytest.mark.parametrize("wa, kode_harap, pesan", [
    (WA_LAIN, 409, "sudah dipakai akun lain"), (WA, 400, "sama dengan nomor sekarang"), ("123", 400, "Nomor WhatsApp")])
def test_nomor_ditolak_tanpa_efek(server, admin, keluarga, ortu_lain, wa, kode_harap, pesan):
    sebelum = keadaan(server)
    kode, isi, _ = aksi(server, admin, keluarga.siswa_id, "nomor", wa=wa)
    assert kode == kode_harap and pesan in isi
    tanpa_nomor(isi)
    assert keadaan(server)[2] == sebelum[2]


# --- hapus akun ------------------------------------------------------------------------------------------


def test_hapus_akun_mencabut_semua_dan_menjaga_data_anak(server, admin, dua_anak):
    hasil, adik = dua_anak
    lama = sessions.buat_dari_principal(hasil.principal)
    id_ortu = hasil.principal.id_akun
    sebelum = potret_anak(server)
    isi = halaman(server, admin, adik)
    assert "2 anak dilepas" in isi and "Tidak bisa dibatalkan" in isi
    kode, _, tajuk = aksi(server, admin, adik, "hapus")
    assert kode == 303 and tajuk["Location"].endswith("&pesan=ortu-hapus")
    assert baris(server, "SELECT COUNT(*) FROM wali_anak WHERE dicabut IS NULL") == [(0,)]
    assert baris(server, "SELECT COUNT(*) FROM ortu_login") == [(0,)]
    assert baris(server, "SELECT COUNT(*) FROM ortu_pin") == [(0,)]
    assert auth.cari_akun_id(id_ortu, auth.PERAN_ORANG_TUA) is None
    assert jejak(server) == [(id_ortu, "hapus_akun", id_admin(), ALASAN)]
    assert potret_anak(server) == sebelum
    assert minta(server, "/orang-tua", token=lama)[0] == 303
    assert masuk(server, WA, SANDI)[0] != 303


def test_hapus_terputus_bisa_dituntaskan(server, admin, keluarga, monkeypatch):
    id_ortu = keluarga.principal.id_akun
    asli = auth.hapus_akun_orang_tua

    def gagal(*_argumen, **_kata):
        raise OSError("putus")

    data = {**isian(halaman(server, admin, keluarga.siswa_id), "hapus"), "reauth": SANDI_ADMIN, "alasan": ALASAN}
    monkeypatch.setattr(auth, "hapus_akun_orang_tua", gagal)
    assert kirim(server, admin, "hapus", data)[0] == 503
    assert baris(server, "SELECT COUNT(*) FROM ortu_login") == [(0,)]
    assert auth.cari_akun_id(id_ortu, auth.PERAN_ORANG_TUA) is not None
    assert masuk(server, WA, SANDI)[0] != 303
    monkeypatch.setattr(auth, "hapus_akun_orang_tua", asli)
    isi = halaman(server, admin, keluarga.siswa_id)
    assert "belum tuntas" in isi
    assert aksi(server, admin, keluarga.siswa_id, "hapus")[0] == 303
    assert auth.cari_akun_id(id_ortu, auth.PERAN_ORANG_TUA) is None
    assert len(jejak(server)) == 1
    assert "belum tuntas" not in halaman(server, admin, keluarga.siswa_id)


def test_hapus_terputus_bisa_diulang_dengan_form_yang_sama(server, admin, keluarga, monkeypatch):
    asli = auth.hapus_akun_orang_tua
    panggilan = []

    def sekali_gagal(*argumen, **kata):
        panggilan.append(1)
        if len(panggilan) == 1:
            raise OSError("putus")
        return asli(*argumen, **kata)

    monkeypatch.setattr(auth, "hapus_akun_orang_tua", sekali_gagal)
    data = {**isian(halaman(server, admin, keluarga.siswa_id), "hapus"), "reauth": SANDI_ADMIN, "alasan": ALASAN}
    assert kirim(server, admin, "hapus", data)[0] == 503
    assert kirim(server, admin, "hapus", data)[0] == 303
    assert auth.cari_akun_id(keluarga.principal.id_akun, auth.PERAN_ORANG_TUA) is None


# --- palang ----------------------------------------------------------------------------------------------


def test_peran_lain_404_tanpa_efek(server, admin, keluarga, anak_lama, ortu_lain):
    data = semua_isian(server, admin, keluarga, anak_lama)
    token = {"anonim": None, "guru": token_dari("guru", SANDI_GURU), "murid": token_dari("anak-sinta", SANDI),
             "ortu": sessions.buat_dari_principal(keluarga.principal)}
    sebelum = keadaan(server)
    for peran, kuki in token.items():
        pembanding = minta(server, "/admin/siswa/kontak", token=kuki, data={"x": "1"})[0]
        for nama, isi_form in data.items():
            kode, isi, _ = kirim(server, kuki, nama, isi_form)
            assert kode == pembanding and kode in (401, 404), (peran, nama, kode)
            assert "Sintetis" not in isi, (peran, nama)
    assert keadaan(server)[0] == sebelum[0] and keadaan(server)[2] == sebelum[2]


def test_lintas_situs_ditolak(server, admin, keluarga, anak_lama, ortu_lain):
    data = semua_isian(server, admin, keluarga, anak_lama)
    sebelum = keadaan(server)
    for nama, isi_form in data.items():
        for tajuk in ({"Sec-Fetch-Site": "cross-site"}, {"Origin": "https://jahat.example"}):
            assert kirim(server, admin, nama, isi_form, header=tajuk)[0] == 403, nama
    assert keadaan(server)[0] == sebelum[0] and keadaan(server)[2] == sebelum[2]


def test_token_aksi_lain_dan_csrf_salah_ditolak(server, admin, keluarga, anak_lama, ortu_lain):
    data = semua_isian(server, admin, keluarga, anak_lama)
    sebelum = keadaan(server)
    assert kirim(server, admin, "hapus", {**data["lepas"]})[0] == 403
    assert kirim(server, admin, "lepas", {**data["lepas"], "csrf": "x"})[0] == 403
    assert kirim(server, admin, "tinjau", {**data["tinjau"], "tinjauan": data["lepas"]["tinjauan"]})[0] == 403
    assert keadaan(server)[2] == sebelum[2]


def test_admin_basic_tanpa_kartu(server, keluarga):
    kode, isi, _ = minta(server, alamat(keluarga.siswa_id), basic=("admin-sintetis", SANDI_ADMIN))
    assert kode == 200 and not POLA_FORM.findall(isi)


# --- hanya akun berperan orang_tua ----------------------------------------------------------------------


@pytest.fixture
def admin_menyamar(server, anak_lama):
    """Basis rusak: id admin tercatat sebagai login orang tua dan wali anak."""
    with server.buka() as kon:
        ortu.daftarkan_login(kon, id_admin(), WA_BARU, KINI)
    return anak_lama


def test_nomor_milik_akun_bukan_orang_tua_tidak_bisa_disambung(server, admin, admin_menyamar):
    sebelum = keadaan(server)
    assert tinjau(server, admin, admin_menyamar, wa=WA_BARU)[0] == 400
    assert keadaan(server)[2] == sebelum[2]


@pytest.mark.parametrize("rute", ["lepas", "sandi", "nomor", "hapus"])
def test_target_bukan_orang_tua_ditolak(server, admin, admin_menyamar, rute):
    with server.buka() as kon:
        ortu.sambungkan(kon, id_admin(), admin_menyamar, id_admin(), ALASAN, KINI)
    akun = auth.cari_akun("admin-sintetis")
    meta = {"siswa_id": admin_menyamar, "target_id": akun["id_akun"], "target_revisi": auth.revisi_auth(akun),
            "target_peran": "orang_tua", "section": "siswa"}
    import admin_http
    import admin_security
    data = {"csrf": admin_http._csrf(akun, admin), "reauth": SANDI_ADMIN, "alasan": ALASAN,
            "tinjauan": admin_security.buat_tinjauan(akun, admin, "admin_ortu_" + rute, meta)}
    if rute == "nomor":
        data["wa"] = "6281200000077"
    sebelum = keadaan(server)
    kode = kirim(server, admin, rute, data)[0]
    assert kode == 404, kode
    assert keadaan(server)[0] == sebelum[0] and keadaan(server)[2] == sebelum[2]

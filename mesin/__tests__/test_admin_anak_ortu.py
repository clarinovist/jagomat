"""Halaman Anak & orang tua (P11): filter + jumlah chip, WA disamarkan, form yang dipindah, tab, URL lama.

Data SINTETIS di tmp_path: akun orang tua lama, guru lembaga, guru daftar sendiri, dan lima anak dengan
keadaan paket berbeda. Ledger Paket Belajar diisi langsung dengan baris yang lolos trigger skema kelas.
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3

import pytest

import admin_pages
import admin_queries as Q
import admin_store
import auth
import database
import kontak_akun
import lembaga_store
import tautan_ortu_dasar as tautan
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import SANDI_ADMIN, AKUN_ADMIN, minta_mentah  # noqa: F401
from harian_kit import AWAL, jam  # noqa: F401
from kelas_http_kit import baca_admin, kidup, kmati, server  # noqa: F401

SANDI = "sandi-ortu-sintetis-123"
RUTE_DAFTAR = "/admin?section=siswa"
RUTE_AKUN_LAMA = "/admin?section=siswa&filter=akun_lama"
POLA_CHIP = re.compile(r'<a class="admin-chip"[^>]*>([^<]+)<span class="admin-cnt">(\d+)</span></a>')
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_ISIAN = re.compile(r'<input\b[^>]*name="(\w+)"', re.S)


def _akun(nama):
    akun = auth.cari_akun(nama)
    assert akun is not None, nama
    return akun


def _order(kon, akun_id, siswa_id, paket, *, mulai, berakhir, terbuka=False):
    """Satu order kelas sintetis; `terbuka` = tagihan belum dibayar dalam jendela (belum lunas)."""
    order_id = "kor_" + secrets.token_hex(16)
    dibuat = "2026-11-01T00:00:00"
    kedaluwarsa = "2026-11-24T00:00:00" if terbuka else "2026-12-31T00:00:00"
    kon.execute("INSERT INTO kelas_order VALUES(?,?,?,?,?,?)",
                (order_id, akun_id, siswa_id, paket, dibuat, kedaluwarsa))
    kon.execute("INSERT INTO kelas_tagihan VALUES(?,?,?,?,?,?,?,?,?)",
                (order_id, 100000, 0, 0, None, 100000, 1, 100001, dibuat))
    if terbuka:
        return order_id
    kon.execute("INSERT INTO kelas_bukti(order_id,berkas,mime,ukuran,sha256,diunggah) VALUES(?,?,?,?,?,?)",
                (order_id, secrets.token_hex(16), "image/jpeg", 10, secrets.token_hex(32), "2026-11-02T00:00:00"))
    bukti = kon.execute("SELECT MAX(id) FROM kelas_bukti WHERE order_id=?", (order_id,)).fetchone()[0]
    kon.execute("INSERT INTO kelas_verifikasi(order_id,keputusan,admin_id,alasan,bukti_hingga_id,dibuat) "
                "VALUES(?,?,?,?,?,?)", (order_id, "setuju", "admin_sintetis", None, bukti, "2026-11-02T00:00:00"))
    verifikasi = kon.execute("SELECT MAX(id) FROM kelas_verifikasi WHERE order_id=?", (order_id,)).fetchone()[0]
    kon.execute("INSERT INTO kelas_akses(order_id,siswa_id,verifikasi_id,mulai,berakhir,dibuat) VALUES(?,?,?,?,?,?)",
                (order_id, siswa_id, verifikasi, mulai, berakhir, dibuat))
    return order_id


@pytest.fixture()
def data(kidup, tmp_path, monkeypatch):
    monkeypatch.setenv("TAUTAN_ORTU_KUNCI", "ab" * 32)
    monkeypatch.setenv("TAUTAN_ORTU_DB", str(tmp_path / "tautan-uji.db"))
    auth.tambah_akun("ortu-lama-01", SANDI, "guru")
    auth.tambah_akun("guru-lembaga", SANDI, "guru")
    auth.tambah_akun("guru-mandiri", SANDI, "guru")
    with kidup.buka() as kon:
        lembaga = lembaga_store.buat_lembaga(kon, nama="Les Contoh", pemilik="guru-lembaga")
        lembaga_store.tambah_anggota(kon, lembaga_id=lembaga, guru="guru")
    mentah = auth.muat_sandi()
    receipts = mentah.setdefault("operasi_registrasi", {})
    receipts["op_mandiri"] = {
        "hasil_kode": "teacher_created", "hasil_id": _akun("guru-mandiri")["id_akun"], "dibuat": 1763000000,
    }
    receipts["op_guru_b"] = {
        "hasil_kode": "teacher_created", "hasil_id": _akun("guru-b")["id_akun"], "dibuat": 1763000001,
    }
    receipts["op_ortu_lama"] = {
        "hasil_kode": "teacher_created", "hasil_id": _akun("ortu-lama-01")["id_akun"], "dibuat": 1762000000,
    }
    mentah.setdefault("registrasi_profil", {})["op_ortu_lama"] = {"nama": "Anak Lama"}
    auth.BERKAS_SANDI.write_text(json.dumps(mentah), encoding="utf-8")

    with kidup.buka() as kon:
        anak = {
            "aktif": database.tambah_siswa(kon, "Anak Aktif", "P3", pemilik="ortu-lama-01"),
            "segera": database.tambah_siswa(kon, "Anak Segera", "P3", pemilik="ortu-lama-01"),
            "belum": database.tambah_siswa(kon, "Anak Belum Lunas", "P3", pemilik="guru-lembaga"),
            "tanpa": database.tambah_siswa(kon, "Anak Tanpa Paket", "P3", pemilik="guru-mandiri"),
            "lain": database.tambah_siswa(kon, "Anak Lain", "P3", pemilik="guru-mandiri"),
        }
        # Nomor pemilik/koordinator (Y) bukan sumber kontak orang tua; sumber = akun murid anak.
        kontak_akun.simpan(kon, _akun("ortu-lama-01")["id_akun"], "6289999000077", AWAL)
        kontak_akun.simpan(kon, _akun("guru-lembaga")["id_akun"], "6289999000077", AWAL)
    for nama, siswa_id, nomor in (
        ("login-anak-aktif", anak["aktif"], "6281234000003"),
        ("login-anak-belum", anak["belum"], "6281234000042"),
    ):
        principal = auth.tambah_akun_dan_principal(nama, SANDI, "murid", siswa_id=siswa_id)
        with kidup.buka() as kon:
            kontak_akun.simpan(kon, principal.id_akun, nomor, AWAL)
    with sqlite3.connect(admin_store.BAWAAN) as kon:
        order_aktif = _order(kon, _akun("ortu-lama-01")["id_akun"], anak["aktif"], "private",
                             mulai="2026-11-01T00:00:00", berakhir="2026-12-20T00:00:00")
        _order(kon, _akun("ortu-lama-01")["id_akun"], anak["segera"], "mini",
               mulai="2026-11-01T00:00:00", berakhir="2026-11-26T00:00:00")
        _order(kon, _akun("guru-lembaga")["id_akun"], anak["belum"], "private",
               mulai="2026-11-01T00:00:00", berakhir="2026-12-20T00:00:00", terbuka=True)
    import schema_jadwal
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    with sqlite3.connect(admin_store.BAWAAN) as kon:
        kon.execute("INSERT INTO jadwal_penempatan VALUES(?,?,?,?,?,?,?,?)",
                    (order_aktif, None, _akun("guru-lembaga")["id_akun"], "Ruang 1",
                     "2026-11-05T00:00:00", "2026-11-05T00:00:00", "admin_sintetis", "admin_sintetis"))
    tautan.pastikan_tautan(anak["aktif"], "admin-uji")
    kidup.anak = anak
    kidup.cookie = login_admin(kidup)
    return kidup


def _chip(isi):
    return {label.strip(): int(jumlah) for label, jumlah in POLA_CHIP.findall(isi)}


def _halaman(data, jalur):
    kode, isi, _tajuk = minta_admin(data, jalur, data.cookie)
    assert kode == 200, (jalur, kode)
    return isi


# --- daftar, filter, dan jumlah chip -----------------------------------------------------------


def test_daftar_anak_menampilkan_kolom_baru_dan_chip_terhitung(data):
    isi = _halaman(data, RUTE_DAFTAR)
    assert "Anak &amp; orang tua" in isi and "Setiap anak dengan kontak orang tua" in isi
    for judul in ("Anak", "Kelas", "Paket", "Guru / kelompok", "Orang tua", "Aksi"):
        assert '>%s</th>' % judul in isi, judul
    assert "Keluarga" not in isi and "Cara masuk" not in isi
    assert "admin-tabel admin-tabel-kartu" in isi
    assert 'href="/admin?section=siswa&amp;id=%d"' % data.anak["aktif"] in isi
    assert "guru-lembaga" in isi  # guru/kelompok dari jadwal_penempatan
    assert _chip(isi) == {
        "Semua": 5, "Paket aktif": 2, "Habis \u2264 7 hari": 1, "Belum lunas": 1,
        "Tanpa paket": 2, "Tautan orang tua belum ada": 4, "Akun lama": 1,
    }


@pytest.mark.parametrize("nama_filter,ada,tidak_ada", [
    ("paket_aktif", ("Anak Aktif", "Anak Segera"), ("Anak Belum Lunas", "Anak Tanpa Paket")),
    ("habis_7", ("Anak Segera",), ("Anak Aktif", "Anak Belum Lunas")),
    ("belum_lunas", ("Anak Belum Lunas",), ("Anak Aktif", "Anak Tanpa Paket")),
    ("tanpa_paket", ("Anak Tanpa Paket", "Anak Lain"), ("Anak Aktif", "Anak Belum Lunas")),
    ("tautan_belum", ("Anak Segera", "Anak Belum Lunas", "Anak Tanpa Paket", "Anak Lain"), ("Anak Aktif",)),
])
def test_setiap_filter_menampilkan_baris_yang_tepat(data, nama_filter, ada, tidak_ada):
    isi = _halaman(data, RUTE_DAFTAR + "&filter=" + nama_filter)
    for nama in ada:
        assert nama in isi, (nama_filter, nama)
    for nama in tidak_ada:
        assert nama not in isi, (nama_filter, nama)
    assert 'aria-current="true"' in isi


def test_cari_tetap_post_dan_tidak_menaruh_kata_kunci_di_url(data):
    isi = _halaman(data, RUTE_DAFTAR)
    csrf = re.search(r'name="csrf" value="([^"]+)"', isi).group(1)
    kode, hasil, _tajuk = minta_mentah(data, "/admin", None, {
        "mode": "cari", "section": "siswa", "csrf": csrf, "cari": "Anak Segera",
        "filter": "semua", "status": "semua",
    }, {"Cookie": "osn_sesi=" + data.cookie})
    assert kode == 200 and "Anak Segera" in hasil and "Anak Aktif" not in hasil
    assert "?cari=" not in hasil


def test_status_lama_tetap_menghasilkan_daftar_setara(data):
    isi = _halaman(data, RUTE_DAFTAR + "&status=student_without_login")
    assert all(nama in isi for nama in ("Anak Segera", "Anak Tanpa Paket", "Anak Lain"))
    assert "Anak Aktif" not in isi and "Anak Belum Lunas" not in isi  # sudah punya login murid
    assert "Menampilkan filter lama" in isi
    assert "Tampilkan semua anak" in isi


def test_ringkasan_menampilkan_peringatan_dengan_tautan_tab(data):
    segera = _halaman(data, "%s&id=%d" % (RUTE_DAFTAR, data.anak["segera"]))
    assert "Paket habis \u2264 7 hari" in segera
    assert 'href="/admin?section=siswa&amp;id=%d&amp;tab=paket"' % data.anak["segera"] in segera
    belum = _halaman(data, "%s&id=%d" % (RUTE_DAFTAR, data.anak["tanpa"]))
    assert "Tautan orang tua belum dibuat" in belum
    assert 'href="/admin?section=siswa&amp;id=%d&amp;tab=orang_tua"' % data.anak["tanpa"] in belum


def test_daftar_tanpa_store_admin_tetap_200_tanpa_membuat_berkas(data):
    admin_store.BAWAAN.unlink()
    isi = _halaman(data, RUTE_DAFTAR)
    assert "Anak Aktif" in isi
    assert "Paket dan tagihan belum terbaca" in isi
    assert not admin_store.BAWAAN.exists()


# --- kontak orang tua disamarkan ----------------------------------------------------------------


def test_wa_diambil_dari_akun_murid_bukan_akun_koordinator(data):
    """Anak milik koordinator: yang tampil 4 digit akhir akun murid, bukan nomor koordinator."""
    daftar = _halaman(data, RUTE_DAFTAR)
    assert "+62 \u2022\u2022\u2022 0042" in daftar and "+62 \u2022\u2022\u2022 0077" not in daftar
    detail = _halaman(data, "%s&id=%d&tab=orang_tua" % (RUTE_DAFTAR, data.anak["belum"]))
    assert re.search(r"\+62\d*0042", detail) and "0077" not in detail


def test_wa_orang_tua_utuh_hanya_di_detail_admin_dan_daftar_tetap_disamarkan(data):
    """Keputusan 8 Des: nomor lengkap + Salin hanya di detail; daftar tetap 4 digit akhir."""
    daftar = _halaman(data, RUTE_DAFTAR)
    assert "+62 \u2022\u2022\u2022 0003" in daftar
    detail = _halaman(data, "%s&id=%d&tab=orang_tua" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert "+6281234000003" in detail and 'data-salin="+6281234000003"' in detail
    assert "(disamarkan)" not in detail
    for potongan in ("812340", "1234000", "6281234000003"):
        assert potongan not in daftar, potongan


NOMOR_UTUH_FIXTURE = ("6281234000003", "6281234000042", "6289999000077")
RUTE_HARI_INI = "/admin"
RUTE_ANTREAN_WA = "/admin/kelas/pesan-wa"


def test_hari_ini_dan_antrean_wa_tidak_memuat_nomor_lengkap(data):
    """Keputusan 8 Des: nomor lengkap hanya di detail anak; papan Hari ini dan antrean WA tetap disamarkan."""
    for jalur in (RUTE_HARI_INI, RUTE_ANTREAN_WA):
        isi = _halaman(data, jalur)
        angka = re.sub(r"\D", "", isi)
        for nomor in NOMOR_UTUH_FIXTURE:
            assert nomor not in isi, (jalur, nomor)
            assert nomor[:-4] not in angka, (jalur, nomor)


# --- akun lama: hanya guru tanpa lembaga dan bukan daftar sendiri --------------------------------


def test_filter_akun_lama_hanya_berisi_akun_orang_tua_lama(data):
    isi = _halaman(data, RUTE_AKUN_LAMA)
    assert "Akun ini tidak dimigrasi (keputusan 23 Nov)" in isi
    assert "ortu-lama-01" in isi
    assert "guru-lembaga" not in isi and "guru-mandiri" not in isi
    akun = _akun("ortu-lama-01")["id_akun"]
    assert 'href="/admin?section=keluarga&amp;id=%s"' % akun in isi
    assert 'href="/admin/tinjau?aksi=account_password_reset&amp;id=%s"' % akun in isi
    assert 'href="/admin/tinjau?aksi=account_login_delete&amp;id=%s"' % akun in isi
    assert 'action="/admin/akun"' not in isi and "Hapus anak" not in isi


# --- form yang dipindah identik dengan fungsi form yang sudah ada --------------------------------


def _badan_form(isi, aksi):
    for action, badan in POLA_FORM.findall(isi):
        if action == aksi:
            return badan
    raise AssertionError(aksi)


def _isian_form(isi, aksi):
    return set(POLA_ISIAN.findall(_badan_form(isi, aksi)))


def _nilai(isi, nama):
    return re.search(r'name="%s" value="([^"]*)"' % re.escape(nama), isi).group(1)


def test_form_kelas_sekolah_dan_tautan_orang_tua_pindah_tanpa_mengubah_isian(data):
    isi = _halaman(data, "%s&id=%d" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert 'aria-label="Kelas sekolah"' in isi and "Ubah kelas sekolah" not in isi and "guru-lembaga" in isi
    assert _isian_form(isi, "/admin/siswa") == {"csrf", "tinjauan", "aksi", "revisi_profil", "reauth"}
    assert 'name="kelas_sekolah"' in isi and 'name="reauth"' in isi
    badan = _badan_form(isi, "/admin/siswa")
    with data.buka() as kon:
        detail = Q.detail_siswa(kon, Q.buat_konteks(kon, auth.muat_akun()), data.anak["aktif"])
    assert admin_pages.form_kelas_sekolah(detail, _nilai(badan, "csrf"), _nilai(badan, "tinjauan")) in isi

    tab = _halaman(data, "%s&id=%d&tab=orang_tua" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert _isian_form(tab, "/admin/tautan-ortu/putar") == {"siswa_id", "token", "konfirmasi"}
    assert 'name="token"' in tab and 'name="konfirmasi" value="1" required' in tab


def test_tab_login_tanpa_form_reset_ketik_dan_memuat_sandi_sementara(data):
    auth.tambah_akun_dan_principal("login-segera-xyz", SANDI, "murid", siswa_id=data.anak["segera"])
    isi = _halaman(data, "%s&id=%d&tab=login" % (RUTE_DAFTAR, data.anak["segera"]))
    assert "login-segera-xyz" in isi and isi.count('action="/admin/akun"') == 1
    assert 'value="account_session_revoke"' in isi and 'value="account_password_reset"' not in isi
    assert 'name="sandi_baru"' not in isi  # keputusan 3: reset ketik lama diganti sandi sementara
    assert 'action="/admin/siswa/sandi-sementara"' in isi
    for nama in ("konfirmasi", "reauth", "tinjauan", "csrf"):
        assert 'name="%s"' % nama in isi, nama
    daftar = _halaman(data, RUTE_DAFTAR)
    csrf = re.search(r'name="csrf" value="([^"]+)"', daftar).group(1)
    kode, hasil, _tajuk = minta_mentah(data, "/admin", None, {
        "mode": "cari", "section": "siswa", "csrf": csrf, "cari": "login-segera-xyz",
        "filter": "semua", "status": "semua",
    }, {"Cookie": "osn_sesi=" + data.cookie})
    assert kode == 200 and "Anak Segera" in hasil and "Anak Aktif" not in hasil


def test_halaman_tinjau_hapus_dan_kelas_tetap_memakai_form_yang_sama(data):
    hapus = _halaman(data, "/admin/tinjau?aksi=student_delete&id=%d" % data.anak["tanpa"])
    assert _isian_form(hapus, "/admin/siswa") == {"csrf", "tinjauan", "aksi", "reauth", "konfirmasi"}
    assert "student_delete" in hapus and "data-konfirmasi" in hapus
    badan = _badan_form(hapus, "/admin/siswa")
    assert admin_pages.form_hapus_siswa(_nilai(badan, "csrf"), _nilai(badan, "tinjauan")) in hapus
    kelas = _halaman(data, "/admin/tinjau?aksi=student_school_grade_update&id=%d" % data.anak["aktif"])
    assert _isian_form(kelas, "/admin/siswa") == {"csrf", "tinjauan", "aksi", "revisi_profil", "reauth"}


# --- tab dan URL lama ---------------------------------------------------------------------------


def test_tab_tidak_dikenal_jatuh_ke_ringkasan(data):
    isi = _halaman(data, "%s&id=%d&tab=asing" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert "Ringkasan anak" in isi and "Aktivitas sesi terbaru" not in isi
    login = _halaman(data, "%s&id=%d&tab=login" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert "Ringkasan anak" not in login and "Login anak" in login
    paket = _halaman(data, "%s&id=%d&tab=paket" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert "Paket berjalan" in paket and "Private" in paket
    assert 'href="/admin/pesanan/tagihan?kode=' in paket
    belajar = _halaman(data, "%s&id=%d&tab=belajar" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert "Aktivitas sesi terbaru" in belajar and "bukan status belajar atau kelulusan" in belajar


def test_detail_anak_tidak_ada_tetap_404_identik(data):
    asing = "/admin/tidak-ada"
    kode, isi, _tajuk = minta_admin(data, asing, data.cookie)
    kode_siswa, isi_siswa, _tajuk = minta_admin(data, RUTE_DAFTAR + "&id=999999", data.cookie)
    kode_keluarga, isi_keluarga, _tajuk = minta_admin(
        data, "/admin?section=keluarga&id=akun_" + "f" * 32, data.cookie)
    assert kode_siswa == kode_keluarga == 404
    assert isi_siswa == isi_keluarga and "Halaman tidak ada" in isi_siswa


def test_daftar_keluarga_dialihkan_303_dan_detail_akun_lama_tetap_200(data):
    kode, _isi, tajuk = minta_admin(data, "/admin?section=keluarga", data.cookie)
    assert kode == 303 and tajuk["Location"] == RUTE_AKUN_LAMA
    akun = _akun("ortu-lama-01")["id_akun"]
    detail = _halaman(data, "/admin?section=keluarga&id=" + akun)
    assert "Identitas keluarga" in detail and "Siswa dalam keluarga" in detail
    assert "Akun lama" in detail and "Zona bahaya" in detail
    assert 'href="/admin?section=siswa&amp;id=%d"' % data.anak["aktif"] in detail


def test_admin_basic_melihat_konten_tanpa_form(data):
    for jalur in (RUTE_DAFTAR, "%s&id=%d&tab=orang_tua" % (RUTE_DAFTAR, data.anak["aktif"]), RUTE_AKUN_LAMA):
        kode, isi, _tajuk = minta_mentah(data, jalur, AKUN_ADMIN)
        assert kode == 200, jalur
        konten = isi.split('<main id="konten-admin"', 1)[1]
        assert "<form" not in konten and 'type="password"' not in konten, jalur


def test_non_admin_404_identik_untuk_url_baru_dan_lama(data):
    acuan = minta_mentah(data, "/admin/tidak-ada", None)[:2]
    for jalur in (RUTE_DAFTAR, RUTE_AKUN_LAMA, "/admin?section=keluarga"):
        for akun in (None, ("guru", "sandi-guru-panjang-123"), ("feby", "sandi-feby-12345")):
            assert minta_mentah(data, jalur, akun)[:2] == acuan, (jalur, akun)


def test_cari_empat_digit_wa_akun_murid_mencocokkan_anak_tanpa_menampilkan_nomor(data):
    csrf = re.search(r'name="csrf" value="([^"]+)"', _halaman(data, RUTE_DAFTAR)).group(1)
    kode, hasil, _tajuk = minta_admin(data, "/admin", data.cookie, {
        "mode": "cari", "section": "siswa", "csrf": csrf, "cari": "0042",
        "filter": "semua", "status": "semua",
    })
    assert kode == 200 and "Anak Belum Lunas" in hasil and "Anak Aktif" not in hasil
    assert "6281234000042" not in hasil


def test_cari_empat_digit_wa_pemilik_tanpa_akun_murid_tidak_cocok(data):
    csrf = re.search(r'name="csrf" value="([^"]+)"', _halaman(data, RUTE_DAFTAR)).group(1)
    kode, hasil, _tajuk = minta_admin(data, "/admin", data.cookie, {
        "mode": "cari", "section": "siswa", "csrf": csrf, "cari": "0077",
        "filter": "semua", "status": "semua",
    })
    assert kode == 200 and "Anak Segera" not in hasil and "Anak Aktif" not in hasil
    assert "6289999000077" not in hasil


def test_akun_lama_punya_kolom_aktivitas_dari_sesi_terakhir_anak(data):
    with data.buka() as kon:
        kon.execute("INSERT INTO sesi(siswa_id, seed, tanggal, mulai) VALUES(?,?,?,?)",
                    (data.anak["aktif"], 7, "2026-11-20", "2026-11-20T08:00:00"))
        kon.commit()
    isi = _halaman(data, RUTE_AKUN_LAMA)
    assert '<th scope="col">Aktivitas</th>' in isi
    baris = next(b for b in isi.split("<tr>") if "ortu-lama-01" in b)
    assert 'data-l="Aktivitas"' in baris and "20 Nov 2026" in baris


# --- Anak & Guru ikut mockup (pencarian di badan, kotak pilih, kaki tabel) ----------------------

POLA_TABEL_ANAK_MOCKUP = re.compile(r'<section class="admin-kartu admin-kartu-tabel">(.*?)</section>', re.S)
POLA_KAKI_ANAK_MOCKUP = re.compile(r'<div class="admin-kartu-kaki anak-kaki">(.*?)</div></section>', re.S)


def test_pencarian_anak_di_badan_halaman_bukan_di_kepala(data):
    # Arrange
    halaman = _halaman(data, RUTE_DAFTAR)
    # Act
    kepala = re.search(r'<header class="admin-kepala[^"]*">.*?</header>', halaman, re.S).group(0)
    # Assert
    assert 'id="form-cari-anak"' not in kepala and 'name="cari"' not in kepala
    assert 'id="form-cari-anak"' in halaman
    assert '<label class="admin-cari"><span>Cari nama, kode murid, atau 4 angka akhir WhatsApp</span>' in halaman


def test_anak_tanpa_akun_murid_hanya_kotak_nonaktif_tanpa_teks_terlihat(data):
    halaman = _halaman(data, RUTE_DAFTAR)
    assert 'type="checkbox" disabled aria-label="' in halaman and 'title="Belum ada akun murid"' in halaman
    assert '<span class="admin-sr">Belum ada akun murid</span>' in halaman
    assert '<span class="admin-meta">Belum ada akun murid</span>' not in halaman


def test_tabel_anak_tanpa_kepala_kartu_dan_form_pilih_di_kaki(data):
    halaman = _halaman(data, RUTE_DAFTAR)
    tabel = POLA_TABEL_ANAK_MOCKUP.search(halaman).group(1)
    kaki = POLA_KAKI_ANAK_MOCKUP.search(halaman).group(1)
    assert "admin-kartu-kepala" not in tabel and "<table" in tabel
    assert 'id="form-pilih-anak"' in kaki
    for nama in ("csrf", "pilihan", "halaman_token", "mode", "halaman"):
        assert 'name="%s"' % nama in kaki


def test_tautan_belum_dibuat_memakai_penanda_perhatian(data):
    halaman = _halaman(data, RUTE_DAFTAR)
    assert '<span class="admin-sel-sub anak-tautan-belum">tautan belum dibuat</span>' in halaman
    assert 'admin-redup">tautan belum dibuat' not in halaman


# --- S3 (5 Des 2026): tampilan detail dan daftar anak ikut mockup -------------------------------


def test_tab_detail_anak_memakai_tablist_dengan_riwayat_di_akhir(data):
    isi = _halaman(data, "%s&id=%d&tab=belajar" % (RUTE_DAFTAR, data.anak["aktif"]))
    assert 'role="tablist" aria-label="Bagian detail anak"' in isi
    assert 'role="group"' not in isi
    tab = isi.split('role="tablist" aria-label="Bagian detail anak"', 1)[1].split("</div>", 1)[0]
    label = ("Ringkasan", "Paket &amp; tagihan", "Belajar", "Orang tua", "Login", "Riwayat")
    urutan = [tab.index(nama) for nama in label]
    assert urutan == sorted(urutan)
    assert 'aria-selected="true" aria-current="page"' in tab


def test_daftar_anak_memakai_tombol_buka_dengan_label_aria(data):
    isi = _halaman(data, RUTE_DAFTAR)
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=siswa&amp;id=' in isi
    assert 'aria-label="Buka anak ' in isi

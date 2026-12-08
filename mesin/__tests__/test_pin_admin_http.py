"""Admin menghapus PIN tirai orang tua (POST /admin/siswa/pin-hapus): gerbang, jejak, atomisitas, skema, dan render.

Data SINTETIS: anak "Raka Sintetis", "Sari Sintetis", "Dimas Sintetis"; admin "admin-uji". Penangan palsu memakai
email.message dan rfile asli, sehingga admin_security.baca_form (asal sama, Content-Type, batas isian) ikut diuji.
Sandi ulang lewat h._reauth yang asli; yang dipalsukan hanya auth.autentikasi (akun uji).
"""

import dataclasses
import email.message
import io
import re
import sqlite3
import types
import urllib.parse

import pytest

import admin_anak_baca as B
import admin_anak_pages
import admin_anak_riwayat as riwayat
import admin_http as h
import admin_queries as Q
import auth
import database
import form_token
import orang_tua_pages
import pin_admin_http as pin
import pin_orang_tua_store as pin_store
import tautan_ortu_admin as tautan_adm
import tirai_orang_tua as tirai
from daftar_anak_store import waktu_utc

HOST = "uji.local"
ALAMAT_KLIEN = ("203.0.113.9", 4000)
SESI_ADMIN = "sesi-admin-sintetis-pin"
SESI_ORTU_1 = "sesi-ortu-sintetis-1"
SESI_ORTU_2 = "sesi-ortu-sintetis-2"
SANDI_BENAR = "sandi-admin-sintetis-benar"
PIN_RAKA = "4821"
PIN_SARI = "1357"
KINI = 1_800_000_000
KUNCI_AKUN_ADMIN = "ab" * 32
AKUN_ADMIN = "akun_" + "2" * 32
AKUN_ORTU_A = "akun_" + "a1" * 16
AKUN_ORTU_B = "akun_" + "b2" * 16
JEJAK_GAGAL = ("CREATE TRIGGER uji_jejak_gagal BEFORE INSERT ON pin_orang_tua_jejak "
               "BEGIN SELECT RAISE(ABORT, 'jejak gagal sintetis'); END")
ADMIN = types.SimpleNamespace(id_akun=AKUN_ADMIN, pengguna="admin-uji", peran="admin",
                              revisi_auth=1, metode="cookie")


def _autentikasi_sintetis(pengguna, sandi_diberikan, path=None):
    """Akun admin uji: hanya SANDI_BENAR yang lolos; selain itu None seperti auth.autentikasi."""
    if pengguna != ADMIN.pengguna or sandi_diberikan != SANDI_BENAR:
        return None
    return types.SimpleNamespace(id_akun=AKUN_ADMIN, revisi_auth=1, peran="admin")


@pytest.fixture(autouse=True)
def isolasi_tirai_dan_akun(monkeypatch):
    tirai._reset()
    monkeypatch.setattr(auth, "cari_akun", lambda pengguna, path=None: {"kunci": KUNCI_AKUN_ADMIN})
    yield
    tirai._reset()


@pytest.fixture
def anak(tmp_path, monkeypatch):
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    monkeypatch.setattr(database, "BAWAAN", utama)
    with database.buka(utama) as kon:
        raka = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
        sari = database.tambah_siswa(kon, "Sari Sintetis", pemilik="guru-uji")
        dimas = database.tambah_siswa(kon, "Dimas Sintetis", pemilik="guru-uji")
        pin_store.simpan(kon, raka, PIN_RAKA, KINI)
        pin_store.simpan(kon, sari, PIN_SARI, KINI)
    monkeypatch.setattr(auth, "autentikasi", _autentikasi_sintetis)
    monkeypatch.setattr(h, "_wajib_cookie", lambda penangan, principal: SESI_ADMIN)
    return types.SimpleNamespace(a=raka, b=sari, c=dimas)


@pytest.fixture
def respons(monkeypatch):
    catatan = []
    monkeypatch.setattr(h, "_kirim_privat", lambda penangan, isi, kode=200, **kw: catatan.append((kode, isi)))
    return catatan


@pytest.fixture
def dialihkan(monkeypatch):
    catatan = []
    monkeypatch.setattr(h, "_redirect", lambda penangan, lokasi: catatan.append(lokasi))
    return catatan


@pytest.fixture
def sandi_dipanggil(monkeypatch):
    """Mencatat argumen sandi tiap pemanggilan h._reauth; hasilnya tetap dari fungsi asli."""
    catatan = []
    asli = h._reauth

    def catat(principal, sandi, sekarang=None):
        catatan.append(sandi)
        return asli(principal, sandi, sekarang)

    monkeypatch.setattr(h, "_reauth", catat)
    return catatan


def _token(siswa_id):
    return form_token.buat_token(ADMIN, SESI_ADMIN, domain=pin.DOMAIN_TOKEN, aksi=pin._aksi(siswa_id))


def _isi(siswa_id, ubah=None):
    """Isian form hapus PIN yang sah; nilai None di ubah menghapus kunci dari isian."""
    data = {"siswa_id": str(siswa_id), "token": _token(siswa_id), "verifikasi_wa": "1", "reauth": SANDI_BENAR}
    data.update(ubah or {})
    return {nama: nilai for nama, nilai in data.items() if nilai is not None}


def _penangan(data, *, origin=None, sec_fetch=None):
    tubuh = urllib.parse.urlencode(data).encode("utf-8")
    headers = email.message.Message()
    headers["Host"] = HOST
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    headers["Content-Length"] = str(len(tubuh))
    if origin is not None:
        headers["Origin"] = origin
    if sec_fetch is not None:
        headers["Sec-Fetch-Site"] = sec_fetch
    return types.SimpleNamespace(headers=headers, rfile=io.BytesIO(tubuh), client_address=ALAMAT_KLIEN)


def _kirim(monkeypatch, penangan):
    monkeypatch.setattr(h, "_principal_admin", lambda _penangan: ADMIN)
    return pin.tangani_post(penangan, pin.RUTE)


def _tujuan(siswa_id, kode):
    return "/admin?section=siswa&id=%d&tab=orang_tua&pesan=%s" % (siswa_id, kode)


def _acuan_tidak_ada(respons):
    """Respons 404 generik yang dihasilkan h._tidak_ada; dipakai sebagai pembanding identik."""
    h._tidak_ada(_penangan({}))
    return respons.pop()


def _assert_status(respons, kode, pesan):
    assert len(respons) == 1
    kode_dapat, isi = respons[-1]
    assert kode_dapat == kode
    assert pesan in isi.decode("utf-8")


def _pin_ada(siswa_id):
    with database.buka() as kon:
        return pin_store.ada_pin(kon, siswa_id)


def _jejak(siswa_id):
    with database.buka() as kon:
        return pin_store.daftar_jejak(kon, siswa_id)


def _buka_tirai_sintetis(anak):
    """Tirai anak A dibuka di dua sesi; tirai anak B juga dibuka di kedua sesi (harus tetap terbuka)."""
    tirai.buka(SESI_ORTU_1, AKUN_ORTU_A, anak.a)
    tirai.buka(SESI_ORTU_2, AKUN_ORTU_A, anak.a)
    tirai.buka(SESI_ORTU_1, AKUN_ORTU_B, anak.b)
    tirai.buka(SESI_ORTU_2, AKUN_ORTU_B, anak.b)


def _tirai_a_terbuka(anak):
    return tirai.terbuka(SESI_ORTU_1, AKUN_ORTU_A, anak.a) and tirai.terbuka(SESI_ORTU_2, AKUN_ORTU_A, anak.a)


def _tirai_b_terbuka(anak):
    return tirai.terbuka(SESI_ORTU_1, AKUN_ORTU_B, anak.b) and tirai.terbuka(SESI_ORTU_2, AKUN_ORTU_B, anak.b)


def _assert_tanpa_efek(anak, dialihkan):
    assert dialihkan == []
    assert _pin_ada(anak.a) is True and _pin_ada(anak.b) is True
    assert _jejak(anak.a) == [] and _jejak(anak.b) == []
    assert _tirai_a_terbuka(anak) is True
    assert _tirai_b_terbuka(anak) is True


# --- sukses ---------------------------------------------------------------------------------------

def test_sukses_menghapus_pin_mencatat_satu_jejak_dan_menutup_tirai_semua_sesi(anak, dialihkan, respons, monkeypatch):
    # Arrange
    _buka_tirai_sintetis(anak)
    penangan = _penangan(_isi(anak.a))

    # Act
    diproses = _kirim(monkeypatch, penangan)

    # Assert
    assert diproses is True
    assert respons == []
    assert dialihkan == [_tujuan(anak.a, "pin-dihapus")]
    assert _pin_ada(anak.a) is False
    assert _pin_ada(anak.b) is True
    jejak = _jejak(anak.a)
    assert len(jejak) == 1
    assert jejak[0][0] == "hapus_admin" and jejak[0][1] == AKUN_ADMIN
    assert _tirai_a_terbuka(anak) is False
    assert _tirai_b_terbuka(anak) is True


def test_sukses_memanggil_sandi_ulang_sekali_dengan_isian_form(anak, dialihkan, sandi_dipanggil, monkeypatch):
    _kirim(monkeypatch, _penangan(_isi(anak.a)))
    assert dialihkan == [_tujuan(anak.a, "pin-dihapus")]
    assert sandi_dipanggil == [SANDI_BENAR]


# --- gerbang gagal: tanpa efek ----------------------------------------------------------------------

def test_tanpa_centang_menjawab_400_tanpa_efek(anak, dialihkan, respons, monkeypatch):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"verifikasi_wa": None})))
    _assert_status(respons, 400, pin.COPY_ISIAN)
    _assert_tanpa_efek(anak, dialihkan)


@pytest.mark.parametrize("nilai", ["0", "on", "true"])
def test_centang_selain_satu_menjawab_400_tanpa_efek(anak, dialihkan, respons, monkeypatch, nilai):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"verifikasi_wa": nilai})))
    _assert_status(respons, 400, pin.COPY_ISIAN)
    _assert_tanpa_efek(anak, dialihkan)


def test_sandi_salah_menjawab_403_tanpa_efek(anak, dialihkan, respons, monkeypatch):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"reauth": "sandi-salah-sintetis"})))
    _assert_status(respons, 403, pin.COPY_SANDI)
    _assert_tanpa_efek(anak, dialihkan)


@pytest.mark.parametrize("token", ["salah.token", None], ids=["token_salah", "token_hilang"])
def test_token_salah_menjawab_403_tanpa_efek(anak, dialihkan, respons, monkeypatch, token):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"token": token})))
    _assert_status(respons, 403, pin.COPY_TOKEN)
    _assert_tanpa_efek(anak, dialihkan)


def test_token_untuk_anak_lain_menjawab_403_tanpa_efek(anak, dialihkan, respons, monkeypatch):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"token": _token(anak.b)})))
    _assert_status(respons, 403, pin.COPY_TOKEN)
    _assert_tanpa_efek(anak, dialihkan)


def test_token_domain_lain_menjawab_403_tanpa_efek(anak, dialihkan, respons, monkeypatch):
    # Aksi dibuat sama dengan aksi PIN; hanya domain token yang berbeda (tautan orang tua).
    _buka_tirai_sintetis(anak)
    token_tautan = form_token.buat_token(ADMIN, SESI_ADMIN, domain=tautan_adm.DOMAIN_TOKEN,
                                         aksi=pin._aksi(anak.a))
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"token": token_tautan})))
    _assert_status(respons, 403, pin.COPY_TOKEN)
    _assert_tanpa_efek(anak, dialihkan)


@pytest.mark.parametrize("origin, sec_fetch", [
    (None, "cross-site"),
    ("https://situs-lain.example", None),
    ("null", None),
], ids=["sec_fetch_lintas_situs", "origin_situs_lain", "origin_null_tanpa_same_origin"])
def test_asal_lintas_situs_menjawab_403_tanpa_efek(anak, dialihkan, respons, sandi_dipanggil, monkeypatch,
                                                   origin, sec_fetch):
    _buka_tirai_sintetis(anak)
    penangan = _penangan(_isi(anak.a), origin=origin, sec_fetch=sec_fetch)
    _kirim(monkeypatch, penangan)
    _assert_status(respons, 403, pin.COPY_TOKEN)
    assert sandi_dipanggil == []
    _assert_tanpa_efek(anak, dialihkan)


@pytest.mark.parametrize("siswa_id", ["07", "0", "-1", "abc", ""])
def test_siswa_id_tidak_kanonis_menjawab_400_tanpa_efek(anak, dialihkan, respons, monkeypatch, siswa_id):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"siswa_id": siswa_id})))
    _assert_status(respons, 400, pin.COPY_ISIAN)
    _assert_tanpa_efek(anak, dialihkan)


def test_siswa_tidak_ada_menjawab_404_identik_tanpa_efek(anak, dialihkan, respons, monkeypatch):
    # Token sah untuk id yang tidak ada: gerbang token, centang, dan sandi lolos, baru anak tidak ditemukan.
    _buka_tirai_sintetis(anak)
    acuan = _acuan_tidak_ada(respons)
    tidak_ada = anak.c + 999
    _kirim(monkeypatch, _penangan(_isi(tidak_ada)))
    assert respons == [acuan]
    _assert_tanpa_efek(anak, dialihkan)


@pytest.mark.parametrize("peran", ["murid", "guru"])
def test_bukan_admin_menjawab_404_identik_tanpa_efek(anak, dialihkan, respons, peran):
    # Tidak memakai monkeypatch _principal_admin: principal asli dengan peran non-admin harus ditolak di sana.
    _buka_tirai_sintetis(anak)
    acuan = _acuan_tidak_ada(respons)
    penangan = _penangan(_isi(anak.a))
    penangan._principal = lambda: types.SimpleNamespace(peran=peran)
    assert pin.tangani_post(penangan, pin.RUTE) is True
    assert respons == [acuan]
    _assert_tanpa_efek(anak, dialihkan)


# --- sandi ulang hanya setelah token dan centang ----------------------------------------------------

def test_token_salah_tidak_memanggil_sandi_ulang(anak, respons, sandi_dipanggil, monkeypatch):
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"token": "salah.token"})))
    assert sandi_dipanggil == []
    _assert_status(respons, 403, pin.COPY_TOKEN)


def test_tanpa_centang_tidak_memanggil_sandi_ulang(anak, respons, sandi_dipanggil, monkeypatch):
    _kirim(monkeypatch, _penangan(_isi(anak.a, {"verifikasi_wa": None})))
    assert sandi_dipanggil == []
    _assert_status(respons, 400, pin.COPY_ISIAN)


# --- anak tanpa PIN, replay, atomisitas --------------------------------------------------------------

def test_anak_tanpa_pin_menjawab_pin_tidak_ada_tanpa_jejak(anak, dialihkan, respons, monkeypatch):
    _buka_tirai_sintetis(anak)
    _kirim(monkeypatch, _penangan(_isi(anak.c)))
    assert respons == []
    assert dialihkan == [_tujuan(anak.c, "pin-tidak-ada")]
    assert _jejak(anak.c) == []
    assert _tirai_a_terbuka(anak) is True
    assert _pin_ada(anak.a) is True


def test_pemanggilan_ulang_dengan_token_sama_menjawab_pin_tidak_ada(anak, dialihkan, respons, monkeypatch):
    data = _isi(anak.a)
    _kirim(monkeypatch, _penangan(data))
    _kirim(monkeypatch, _penangan(data))
    assert respons == []
    assert dialihkan == [_tujuan(anak.a, "pin-dihapus"), _tujuan(anak.a, "pin-tidak-ada")]
    assert len(_jejak(anak.a)) == 1


def test_jejak_gagal_ditulis_menjawab_503_dan_pin_tetap_ada(anak, dialihkan, respons, monkeypatch):
    _buka_tirai_sintetis(anak)
    with database.buka() as kon:
        kon.execute(JEJAK_GAGAL)
    _kirim(monkeypatch, _penangan(_isi(anak.a)))
    _assert_status(respons, 503, pin.COPY_LAYANAN)
    _assert_tanpa_efek(anak, dialihkan)


# --- skema pin_orang_tua_jejak -----------------------------------------------------------------------

def _catat_jejak(siswa_id):
    with database.buka() as kon:
        assert pin_store.hapus_oleh_admin(kon, siswa_id, AKUN_ADMIN, KINI) is True


def test_jejak_tidak_bisa_dihapus_langsung_selama_anak_ada(anak):
    _catat_jejak(anak.a)
    with database.buka() as kon:
        with pytest.raises(sqlite3.DatabaseError):
            kon.execute("DELETE FROM pin_orang_tua_jejak WHERE siswa_id = ?", (anak.a,))
    assert len(_jejak(anak.a)) == 1


def test_jejak_tidak_bisa_diubah(anak):
    _catat_jejak(anak.a)
    with database.buka() as kon:
        with pytest.raises(sqlite3.DatabaseError):
            kon.execute("UPDATE pin_orang_tua_jejak SET oleh = ? WHERE siswa_id = ?", ("pelaku-lain", anak.a))
    assert _jejak(anak.a)[0][1] == AKUN_ADMIN


def test_hapus_anak_menghapus_jejaknya_berantai_tanpa_galat(anak):
    _catat_jejak(anak.a)
    with database.buka() as kon:
        kon.execute("DELETE FROM siswa WHERE id = ?", (anak.a,))
    with database.buka() as kon:
        sisa_jejak = kon.execute(
            "SELECT COUNT(*) FROM pin_orang_tua_jejak WHERE siswa_id = ?", (anak.a,)).fetchone()[0]
    assert sisa_jejak == 0


# --- render tab Orang tua ---------------------------------------------------------------------------

_DETAIL_DASAR = B.DetailAnak(
    anak=Q.SiswaRingkas(id=7, nama="Raka Sintetis", tingkat="P3", pemilik="guru-uji", keluarga_id=None,
                        keluarga_kategori="", login_id=None, login_pengguna=None, jumlah_sesi=0,
                        aktivitas_terakhir=None, status=()),
    kode="RS-7", sesi=(), masa=(), tagihan=(), guru="guru-uji", wa="6281234000001", tautan_dibuat=None,
    status_paket="tanpa", paket_nama=None, paket_berakhir=None, sisa_hari=None, pin_terpasang=True,
)


def _detail(**ubah):
    return dataclasses.replace(_DETAIL_DASAR, **ubah)


def _form_pin():
    return pin.form_hapus(ADMIN, SESI_ADMIN, 7)


def test_tab_orang_tua_dengan_pin_menampilkan_form_hapus_admin():
    # Arrange
    form = _form_pin()

    # Act
    isi = admin_anak_pages.render_detail(_detail(), tab="orang_tua", form_pin=form, boleh_aksi=True)

    # Assert
    assert "<dt>PIN tirai</dt><dd>Terpasang</dd>" in isi
    assert form in isi
    assert f'<form method="post" action="{pin.RUTE}"' in isi
    assert '<input type="password" name="reauth" required' in isi
    assert '<input type="checkbox" name="verifikasi_wa" value="1" required>' in isi
    assert 'data-konfirmasi="' in isi


def test_tab_orang_tua_tanpa_pin_tidak_menampilkan_form_hapus():
    form = _form_pin()
    isi = admin_anak_pages.render_detail(_detail(pin_terpasang=False), tab="orang_tua",
                                         form_pin=form, boleh_aksi=True)
    assert "<dt>PIN tirai</dt><dd>Tidak ada</dd>" in isi
    assert f'action="{pin.RUTE}"' not in isi


def test_tab_orang_tua_tanpa_hak_aksi_tidak_menampilkan_form_hapus():
    form = _form_pin()
    isi = admin_anak_pages.render_detail(_detail(), tab="orang_tua", form_pin=form, boleh_aksi=False)
    assert "<dt>PIN tirai</dt><dd>Terpasang</dd>" in isi
    assert f'action="{pin.RUTE}"' not in isi
    assert "Hapus PIN tirai" not in isi


def test_pesan_pin_dihapus_menampilkan_teks_resmi():
    form = _form_pin()
    isi = admin_anak_pages.render_detail(_detail(pin_terpasang=False), tab="orang_tua",
                                         form_pin=form, pesan="pin-dihapus", boleh_aksi=True)
    assert admin_anak_pages.PESAN_PIN["pin-dihapus"] in isi


def test_pesan_tak_dikenal_tidak_dipantulkan():
    form = _form_pin()
    tanpa = admin_anak_pages.render_detail(_detail(), tab="orang_tua", form_pin=form, pesan="", boleh_aksi=True)
    dengan = admin_anak_pages.render_detail(_detail(), tab="orang_tua", form_pin=form,
                                            pesan="<script>alert('x')</script>", boleh_aksi=True)
    assert dengan == tanpa


# --- gabung jejak ke riwayat ------------------------------------------------------------------------

def test_gabung_jejak_terbaru_dulu_bersama_baris_jurnal():
    # Arrange
    jurnal = riwayat.HasilRiwayat((riwayat.BarisRiwayat(KINI, "Ubah tingkat", "admin-lain"),), dipindai=1)
    jejak = [("hapus_admin", AKUN_ADMIN, waktu_utc(KINI + 500))]

    # Act
    hasil = riwayat.gabung_jejak_pin(jurnal, jejak)

    # Assert
    assert [(baris.waktu, baris.aksi) for baris in hasil.baris] == [
        (KINI + 500, "PIN tirai dihapus admin"), (KINI, "Ubah tingkat")]
    assert hasil.dipindai == 1 and hasil.gagal is False


def test_gabung_memotong_hasil_di_batas_baris_terbaru():
    jurnal = riwayat.HasilRiwayat(
        tuple(riwayat.BarisRiwayat(KINI + i, "Ubah tingkat", "admin-lain") for i in range(riwayat.BATAS)),
        dipindai=riwayat.BATAS)
    jejak = [("hapus_admin", AKUN_ADMIN, waktu_utc(KINI + riwayat.BATAS + 1)),
             ("hapus_admin", AKUN_ADMIN, waktu_utc(KINI + riwayat.BATAS + 2))]

    hasil = riwayat.gabung_jejak_pin(jurnal, jejak)

    assert len(hasil.baris) == riwayat.BATAS
    assert [baris.waktu for baris in hasil.baris[:2]] == [KINI + riwayat.BATAS + 2, KINI + riwayat.BATAS + 1]
    assert hasil.baris[-1].waktu == KINI + 2


@pytest.mark.parametrize("nama_akun, oleh_tampil", [
    ({AKUN_ADMIN: "admin-uji"}, "admin-uji"),
    (None, "Akun terhapus (akun_22222222)"),
], ids=["dengan_nama_akun", "tanpa_nama_akun"])
def test_gabung_memetakan_pelaku_ke_nama_akun_bila_ada(nama_akun, oleh_tampil):
    jurnal = riwayat.HasilRiwayat((), dipindai=0)
    hasil = riwayat.gabung_jejak_pin(jurnal, [("hapus_admin", AKUN_ADMIN, waktu_utc(KINI))], nama_akun=nama_akun)
    assert [baris.oleh for baris in hasil.baris] == [oleh_tampil]


def test_gabung_jurnal_gagal_tetap_membawa_jejak_pin():
    jurnal = riwayat.HasilRiwayat((), dipindai=0, gagal=True)
    hasil = riwayat.gabung_jejak_pin(jurnal, [("hapus_admin", AKUN_ADMIN, waktu_utc(KINI))])
    assert hasil.gagal is True
    assert [baris.aksi for baris in hasil.baris] == ["PIN tirai dihapus admin"]


def test_riwayat_gagal_dengan_baris_menampilkan_rincian_dan_galat_sebagian():
    hasil = riwayat.HasilRiwayat((riwayat.BarisRiwayat(KINI, "PIN tirai dihapus admin", "admin-uji"),),
                                 dipindai=0, gagal=True)
    isi = admin_anak_pages.render_detail(_detail(), tab="riwayat", riwayat=hasil)
    # Ikut mockup 7 Des 2026: riwayat anak jadi daftar rincian, bukan tabel.
    assert '<ol class="admin-entri-daftar" aria-label="Riwayat anak">' in isi
    assert "PIN tirai dihapus admin" in isi
    assert "Jurnal admin belum bisa dibaca sekarang" in isi


# --- halaman PIN orang tua --------------------------------------------------------------------------

def test_halaman_pin_memuat_copy_lupa_pin_tanpa_nomor_telepon():
    teks = orang_tua_pages.halaman_pin().decode("utf-8")
    assert orang_tua_pages.COPY_PIN_LUPA in teks
    assert "Admin bisa menghapus PIN, lalu Ayah/Bunda memasang PIN baru." in teks
    assert not re.search(r"(?<![\d.])08\d{8,}|\+62\d{8,}", teks)

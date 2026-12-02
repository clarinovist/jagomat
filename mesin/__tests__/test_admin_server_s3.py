"""S3 (jalur A): perilaku server baru admin — simpan sakelar per area, tab Riwayat anak, kolom Pilih, refund.

Data SINTETIS. DB sakelar diarahkan ke tmp_path. Semua aksi memakai token bertanda tangan, CSRF, dan sandi ulang
seperti handler lama; tidak ada JS baru.
"""
from __future__ import annotations

import base64
import hashlib
import html
import re
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_pages as anak_ui  # noqa: E402
import admin_anak_riwayat as riwayat_ui  # noqa: E402
import admin_anak_baca as anak_baca  # noqa: E402
import admin_http  # noqa: E402
import admin_pages  # noqa: E402
import admin_sakelar_http  # noqa: E402
import admin_sakelar_pages as sak  # noqa: E402
import admin_security  # noqa: E402
import admin_store  # noqa: E402
import admin_tagihan_browser  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import feature_switch as fs  # noqa: E402
import sakelar_registry  # noqa: E402
from admin_pesanan_kit import order_lunas  # noqa: E402
from admin_transfer_kit import TAK_ADA, login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID  # noqa: E402
from kelas_http_kit import kidup, kmati  # noqa: E402,F401
from pesanan_http_kit import bayar, jam, keluarga, server, tertutup  # noqa: E402,F401
from teacher_style import SKRIP_MATA_SANDI  # noqa: E402

RUTE = "/admin/sakelar"
AKUN_GURU = ("guru", SANDI_GURU)
AKUN_MURID = ("feby", SANDI_MURID)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')


# --- sakelar: simpan per area ---------------------------------------------------------------

@pytest.fixture()
def db_sakelar(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield tmp_path / "sakelar.db"
    fs.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _db_path() -> Path:
    return Path(fs._path_db(None))


def _stempel():
    if not _db_path().exists():
        return [], []
    with sqlite3.connect(_db_path()) as kon:
        kon.row_factory = sqlite3.Row
        return ([dict(r) for r in kon.execute("SELECT * FROM sakelar ORDER BY nama")],
                [dict(r) for r in kon.execute("SELECT * FROM audit_sakelar ORDER BY id")])


def _kondisi(nama):
    return next(s for s in fs.daftar(seed=sakelar_registry.seed_env()) if s.nama == nama)


def _akun_admin():
    return auth.cari_akun(AKUN_ADMIN[0])


def _csrf(cookie):
    return admin_http._csrf(_akun_admin(), cookie)


def _token_area(cookie, id_area, item):
    return admin_security.buat_tinjauan(_akun_admin(), cookie, sak.AKSI_AREA, {
        "section": id_area,
        "item_ids": ",".join("%s:%d" % (nama, revisi) for nama, revisi in item),
    })


def _kirim_area(server, cookie, id_area, item, *, nyala=(), ganti=None, hapus=(), aksi=sak.AKSI_AREA):
    data = {"csrf": _csrf(cookie), "tinjauan": _token_area(cookie, id_area, item),
            "reauth": SANDI_ADMIN, "aksi": aksi}
    for nama in nyala:
        data[nama] = "1"
    data.update(ganti or {})
    for kunci in hapus:
        data.pop(kunci, None)
    return minta_mentah(server, RUTE, None, data, {"Cookie": "osn_sesi=" + cookie})


def test_simpan_area_dua_sakelar_sekaligus_menulis_hanya_yang_berubah(tertutup, admin, db_sakelar):
    item = (("OSN_BANK_KALIMAT", 1), ("OSN_LOMBA", 1))
    kode, isi, tajuk = _kirim_area(tertutup, admin, "belajar", item,
                                   nyala=("OSN_BANK_KALIMAT", "OSN_LOMBA"))
    assert kode == 303 and tajuk["Location"] == RUTE + "?hasil=tersimpan"
    bank, lomba = _kondisi("OSN_BANK_KALIMAT"), _kondisi("OSN_LOMBA")
    assert (bank.aktif, bank.sumber, bank.revisi) == (True, "db", 2)
    assert (lomba.aktif, lomba.sumber, lomba.revisi) == (True, "db", 2)
    _baris, audit = _stempel()
    assert [(a["nama"], a["lama"], a["baru"]) for a in audit] == [
        ("OSN_BANK_KALIMAT", 0, 1), ("OSN_LOMBA", 0, 1)]  # urutan tetap sesuai area


def test_revisi_basi_menolak_seluruh_kiriman_tanpa_perubahan_sebagian(tertutup, admin, db_sakelar):
    fs.ubah("OSN_BANK_KALIMAT", True, actor_id="admin_lain", revisi_diharapkan=1,
            seed=sakelar_registry.seed_env())
    sebelum = _stempel()
    kode, isi, _t = _kirim_area(tertutup, admin, "belajar",
                                (("OSN_BANK_KALIMAT", 1), ("OSN_LOMBA", 1)),
                                nyala=("OSN_BANK_KALIMAT", "OSN_LOMBA"))
    assert kode == 409 and "Buka ulang" in isi and "Traceback" not in isi
    assert _stempel() == sebelum
    assert _kondisi("OSN_LOMBA").aktif is False  # tidak ada perubahan sebagian


def test_nama_asing_atau_area_lain_ditolak_tanpa_menulis(tertutup, admin, db_sakelar):
    # Field di luar daftar area.
    kode, _i, _t = _kirim_area(tertutup, admin, "belajar", (("OSN_LOMBA", 1),),
                               nyala=("OSN_LOMBA",), ganti={"FUNNEL_AKTIF": "1"})
    assert kode == 400 and _stempel() == ([], [])
    # Tinjauan mengaku area penjualan tetapi memuat nama area belajar.
    token = _token_area(admin, "penjualan", (("OSN_LOMBA", 1),))
    kode, _i, _t = minta_mentah(tertutup, RUTE, None,
                                {"csrf": _csrf(admin), "tinjauan": token, "reauth": SANDI_ADMIN,
                                 "aksi": sak.AKSI_AREA, "OSN_LOMBA": "1"},
                                {"Cookie": "osn_sesi=" + admin})
    assert kode == 400 and _stempel() == ([], [])
    # Aksi asing juga ditolak, bukan jatuh ke jalur lama.
    kode, _i, _t = _kirim_area(tertutup, admin, "belajar", (("OSN_LOMBA", 1),),
                               nyala=("OSN_LOMBA",), aksi="aksi_asing")
    assert kode == 400 and _stempel() == ([], [])


@pytest.mark.parametrize("kasus", ["tanpa_csrf", "csrf_salah", "tinjauan_palsu", "tanpa_tinjauan",
                                   "reauth_salah", "tanpa_reauth", "tanpa_aksi"])
def test_token_area_cacat_403_tanpa_mengubah_db(tertutup, admin, db_sakelar, kasus):
    ganti, hapus = {
        "tanpa_csrf": ({}, ("csrf",)), "csrf_salah": ({"csrf": "rusak"}, ()),
        "tinjauan_palsu": ({"tinjauan": "palsu.palsu"}, ()), "tanpa_tinjauan": ({}, ("tinjauan",)),
        "reauth_salah": ({"reauth": "salah-sandi"}, ()), "tanpa_reauth": ({}, ("reauth",)),
        "tanpa_aksi": ({}, ("aksi",)),
    }[kasus]
    kode, _i, _t = _kirim_area(tertutup, admin, "belajar", (("OSN_LOMBA", 1),),
                               nyala=("OSN_LOMBA",), ganti=ganti, hapus=hapus)
    assert kode == 403
    assert _stempel() == ([], [])


def test_tanpa_perubahan_tidak_menulis_apa_pun(tertutup, admin, db_sakelar):
    kode, _i, tajuk = _kirim_area(tertutup, admin, "belajar", (("OSN_LOMBA", 1),))
    assert kode == 303 and tajuk["Location"] == RUTE + "?hasil=tetap"
    assert _stempel() == ([], [])


@pytest.mark.parametrize("akun", [None, AKUN_GURU, AKUN_MURID], ids=["anonim", "guru", "murid"])
def test_nonadmin_404_identik_rute_area(tertutup, admin, db_sakelar, akun):
    acuan = minta_mentah(tertutup, TAK_ADA, akun)
    data = {"csrf": _csrf(admin), "tinjauan": _token_area(admin, "belajar", (("OSN_LOMBA", 1),)),
            "reauth": SANDI_ADMIN, "aksi": sak.AKSI_AREA, "OSN_LOMBA": "1"}
    jawab = minta_mentah(tertutup, RUTE, akun, data)
    assert jawab[:2] == acuan[:2] and jawab[0] == 404
    assert _stempel() == ([], [])


def test_halaman_menyediakan_satu_form_area_dan_centang_terhubung_atribut_form(tertutup, admin, db_sakelar):
    isi = minta_admin(tertutup, RUTE, admin)[1]
    for id_area, _judul, anggota in sak.AREA:
        if not any(nama in fs.NAMA_SAKELAR for nama in anggota):
            continue
        assert 'id="%s"' % sak.id_form_area(id_area) in isi
        assert 'action="%s"' % RUTE in isi
    assert ('<input type="checkbox" form="%s" name="OSN_LOMBA" value="1">'
            % sak.id_form_area("belajar")) in isi
    # Sakelar yang hidup tetap lewat form baris lama (konfirmasi mematikan), bukan centang area.
    assert 'name="OSN_CEK_BLUEPRINT"' not in isi or _kondisi("OSN_CEK_BLUEPRINT").aktif is False


# --- 4. Detail tagihan: skrip konfirmasi ----------------------------------------------------

def _hash_csp(teks):
    return base64.b64encode(hashlib.sha256(teks.encode()).digest()).decode()


def test_tagihan_refund_memuat_skrip_konfirmasi_dan_hash_csp_cocok(bayar, tertutup):
    admin = login_admin(bayar)
    order, _trx = order_lunas(bayar, admin)
    kode, isi, tajuk = minta_admin(
        bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)
    assert kode == 200 and 'data-konfirmasi="' in isi and "<script" in isi
    # Skrip salin kode (P9-2) ikut digabung ke skrip berhash yang sama, jadi hash mencakup ketiganya.
    harap = "'sha256-%s'" % _hash_csp(SKRIP_MATA_SANDI + admin_pages.SKRIP_KONFIRMASI_LOGIN
                                      + admin_tagihan_browser.SKRIP_SALIN_KODE)
    assert harap in tajuk["Content-Security-Policy"]


def test_tagihan_tanpa_form_refund_tetap_tanpa_skrip_konfirmasi(bayar, tertutup):
    from admin_pesanan_kit import order_bayar
    admin = login_admin(bayar)
    order, _trx = order_bayar(bayar)  # belum lunas: tidak ada form refund
    kode, isi, tajuk = minta_admin(
        bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)
    # Skrip konfirmasi refund tidak dimuat; satu-satunya skrip adalah skrip salin kode (P9-2).
    assert kode == 200 and "data-konfirmasi=" not in isi
    assert isi.count("<script") == 1 and admin_tagihan_browser.SKRIP_SALIN_KODE in isi
    harap = "'sha256-%s'" % _hash_csp(admin_tagihan_browser.SKRIP_SALIN_KODE)
    assert harap in tajuk["Content-Security-Policy"] and "script-src 'none'" not in tajuk["Content-Security-Policy"]


# --- 2. Detail anak: tab Riwayat ------------------------------------------------------------

def _entri(**ganti):
    dasar = {"target_id": "lain", "hasil_id": None, "aksi": "student_level_update", "jenis_target": "student",
             "actor_id": "akun_" + "a" * 32, "dibuat": 1764000000, "perubahan": ()}
    dasar.update(ganti)
    return SimpleNamespace(**dasar)


def _halaman_riwayat(item, jumlah=1):
    return SimpleNamespace(item=tuple(item), jumlah_halaman=jumlah)


def test_riwayat_menyaring_id_siswa_dan_akun_murid_di_python(monkeypatch):
    item = [
        _entri(target_id="student_7"),
        _entri(target_id="akun_" + "m" * 32),
        # Nilai perubahan ("7") TIDAK boleh menarik entri anak/akun lain (S5: id polos hanya untuk target siswa).
        _entri(target_id="lain", perubahan=(SimpleNamespace(nilai_lama="x", nilai_baru="7"),)),
        _entri(target_id="lain", actor_id="akun_" + "b" * 32),
    ]
    panggilan = []

    def palsu(path, **kw):
        panggilan.append(kw)
        return _halaman_riwayat(item)

    monkeypatch.setattr(riwayat_ui.admin_store, "daftar_riwayat", palsu)
    hasil = riwayat_ui.baca("/tidak/dibaca", 7, ["akun_" + "m" * 32],
                            nama_akun={"akun_" + "b" * 32: "Pengelola"})
    assert not hasil.gagal
    assert [(b.aksi, b.oleh) for b in hasil.baris] == [
        ("Ubah tingkat", "akun_" + "a" * 32), ("Ubah tingkat", "akun_" + "a" * 32)]
    assert panggilan[0]["per_halaman"] == riwayat_ui.PER_HALAMAN


def test_riwayat_dibatasi_50_baris_terbaru(monkeypatch):
    item = [_entri(target_id="student_7", dibuat=1764000000 - i) for i in range(120)]
    monkeypatch.setattr(riwayat_ui.admin_store, "daftar_riwayat",
                        lambda path, **kw: _halaman_riwayat(item))
    hasil = riwayat_ui.baca("/tidak/dibaca", 7)
    assert len(hasil.baris) == riwayat_ui.BATAS == 50
    assert hasil.baris[0].waktu == 1764000000


def test_riwayat_gagal_baca_jujur_bukan_daftar_kosong(monkeypatch):
    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("belum siap")

    monkeypatch.setattr(riwayat_ui.admin_store, "daftar_riwayat", gagal)
    hasil = riwayat_ui.baca("/tidak/dibaca", 7)
    assert hasil.gagal is True and hasil.baris == ()
    isi = anak_ui._riwayat(hasil)
    assert 'role="alert"' in isi and anak_ui.COPY_RIWAYAT_GAGAL in isi


def test_tab_riwayat_menampilkan_waktu_tindakan_oleh_tanpa_kontak(monkeypatch):
    assert ("riwayat", "Riwayat") in anak_ui.TAB and "riwayat" in anak_ui.TAB_DIKENAL
    hasil = riwayat_ui.HasilRiwayat((
        riwayat_ui.BarisRiwayat(1764000000, "Ubah kelas sekolah", "Pengelola"),
    ), 1)
    isi = anak_ui._riwayat(hasil)
    assert "admin-tabel-kartu" in isi
    assert 'data-l="Waktu"' in isi and 'data-l="Tindakan"' in isi and 'data-l="Oleh"' in isi
    assert "Ubah kelas sekolah" in isi and "Pengelola" in isi
    assert "WIB" in isi and "6281234567890" not in isi and "sandi" not in isi.lower()


# --- 3. Daftar anak: kolom Pilih ------------------------------------------------------------

def _baris(siswa_id, nama):
    return anak_baca.BarisAnak(
        siswa_id, nama, "JM-%d" % siswa_id, 3, "P3", "ortu", 1, anak_baca.PAKET_TANPA,
        None, None, None, None, None, None, None, ())


def _halaman_anak(item):
    return anak_baca.HalamanAnak(
        tuple(item), len(item), 1, 25, 1, "", "semua", (("semua", len(item)),), (), 0, 1, 1)


def test_daftar_anak_kolom_pilih_membawa_token_bulk_yang_sudah_ada():
    isi = anak_ui.render_daftar(
        _halaman_anak([_baris(1, "Anak Satu"), _baris(2, "Anak Dua")]),
        csrf="csrf-uji", token_pilih="pilihan-uji", token_halaman="halaman-uji",
        akun_murid={1: "akun_" + "m" * 32})
    assert 'action="/admin/bulk/pilih"' in isi and anak_ui.ID_FORM_PILIH in isi
    assert ('<input type="checkbox" form="%s" name="target" value="akun_%s"'
            % (anak_ui.ID_FORM_PILIH, "m" * 32)) in isi
    assert 'name="halaman_token" value="halaman-uji"' in isi
    assert 'name="pilihan" value="pilihan-uji"' in isi
    assert 'name="mode" value="tambah"' in isi
    assert "Anak Dua tidak bisa dipilih" in isi and anak_ui.COPY_PILIH_KOSONG in isi


def test_daftar_anak_http_pilihan_masuk_alur_bulk(kidup):
    with kidup.buka() as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Pilih", "P3", pemilik="guru")
    principal = auth.tambah_akun_dan_principal("murid-pilih", SANDI_GURU, "murid", siswa_id=siswa_id)
    cookie = login_admin(kidup)
    kode, isi, _t = minta_admin(kidup, "/admin?section=siswa", cookie)
    assert kode == 200
    form = re.search(r'<form class="admin-area-simpan" id="%s".*?</form>' % anak_ui.ID_FORM_PILIH,
                     isi, re.S).group(0)
    data = {k: html.unescape(v) for k, v in POLA_HIDDEN.findall(form)}
    assert set(data) == {"csrf", "pilihan", "halaman_token", "mode", "halaman"}
    data["target"] = [principal.id_akun]
    kode, isi2, _t = minta_admin(kidup, "/admin/bulk/pilih", cookie, data)
    assert kode == 200 and "Pilihan: 1 akun" in isi2

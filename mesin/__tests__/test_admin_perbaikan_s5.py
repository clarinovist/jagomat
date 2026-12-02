"""S5: perbaikan temuan review keamanan (riwayat anak, bentrok 8 pertemuan, sakelar, WA tertahan, kolom Pilih)
dan data S1 yang hilang (penanda bukti dihapus, lencana status Latihan Harian).

Data sintetis lewat kit HTTP yang sudah dipakai tes admin lain; tanpa kontak, tanpa berkas produksi.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

import admin_http
import admin_sakelar_http
import admin_sakelar_pages as sak
import admin_security
import admin_store
import admin_verifikasi_pages as vp
import admin_anak_baca as anak_baca
import admin_anak_riwayat as riwayat_ui
import auth
import database
import feature_switch as fs
import harian_langganan_admin_pages as harian_ui
import harian_langganan_dasar as h
import jadwal_admin_http as jah
import jadwal_private as jp
import jadwal_private_admin_pages as pv
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import pesanan
import sakelar_registry
import schema_jadwal
import students
import wa_antrean_admin_http as wa_http
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from pesanan_http_kit import keluarga, tertutup  # noqa: F401
from pesanan_kit import AKUN_A as AKUN_ORANG_TUA

RUTE_SAKELAR = "/admin/sakelar"
SEKARANG = "2026-11-23T03:00:00"
TANGGAL = "2026-11-27"       # Jumat: pertemuan ke-2 Private jatuh Senin 30 Nov
PUKUL_PRIVATE = "16:00"
TANGGAL_MINI = "2026-11-30"  # Senin 16.00 WIB, guru sama


# --- A1. Riwayat anak tidak salah atribusi ------------------------------------------------

def _entri(**ganti):
    dasar = {"target_id": "lain", "hasil_id": None, "jenis_target": "student",
             "aksi": "student_level_update", "actor_id": "akun_" + "a" * 32,
             "dibuat": 1764000000, "perubahan": ()}
    dasar.update(ganti)
    return SimpleNamespace(**dasar)


def _halaman_riwayat(item):
    return SimpleNamespace(item=tuple(item), jumlah_halaman=1)


def _baca_riwayat(monkeypatch, item, siswa_id, akun_ids=()):
    monkeypatch.setattr(riwayat_ui.admin_store, "daftar_riwayat",
                        lambda path, **kw: _halaman_riwayat(item))
    return riwayat_ui.baca("/tidak/dibaca", siswa_id, akun_ids)


def test_riwayat_anak_1_abaikan_nilai_perubahan_dan_akun_lain(monkeypatch):
    item = [
        # Ubah pendaftaran mandiri: nilai 0 -> 1 tidak boleh menarik anak mana pun.
        _entri(aksi="registration_config_update", jenis_target="registration_config",
               target_id="registration_config",
               perubahan=(SimpleNamespace(nilai_lama="0", nilai_baru="1"),)),
        # Reset sandi akun lain dengan revisi 1.
        _entri(aksi="account_password_reset", jenis_target="account",
               target_id="akun_" + "z" * 32, hasil_id="akun_" + "z" * 32,
               perubahan=(SimpleNamespace(nilai_lama="0", nilai_baru="1"),)),
        # Ubah kelas anak lain tidak boleh ikut.
        _entri(aksi="student_school_grade_update", target_id="student_3"),
        # Milik anak #1 sendiri: target siswa dan akun muridnya.
        _entri(aksi="student_level_update", target_id="student_1"),
        _entri(aksi="account_session_revoke", jenis_target="account",
               target_id="akun_" + "m" * 32),
    ]
    hasil = _baca_riwayat(monkeypatch, item, 1, ["akun_" + "m" * 32])
    aksi = [b.aksi for b in hasil.baris]
    assert aksi == ["Ubah tingkat", "Keluarkan perangkat"]
    for asing in ("Ubah pendaftaran mandiri", "Setel ulang sandi", "Ubah kelas sekolah"):
        assert asing not in aksi


def test_riwayat_anak_3_tidak_memuat_ubah_kelas_anak_lain(monkeypatch):
    item = [
        _entri(aksi="student_school_grade_update", target_id="student_1"),
        _entri(aksi="student_level_update", target_id="student_3"),
    ]
    hasil = _baca_riwayat(monkeypatch, item, 3)
    assert [b.aksi for b in hasil.baris] == ["Ubah tingkat"]


def test_riwayat_id_polos_hanya_untuk_target_berjenis_siswa(monkeypatch):
    item = [
        _entri(target_id="1", jenis_target="student", aksi="student_level_update"),
        _entri(target_id="1", jenis_target="account", aksi="account_session_revoke"),
        _entri(target_id="lain", hasil_id="student_1", jenis_target="account",
               aksi="student_login_create"),
    ]
    hasil = _baca_riwayat(monkeypatch, item, 1)
    assert [b.aksi for b in hasil.baris] == ["Ubah tingkat", "Buat login murid"]


# --- A2. Bentrok Private memeriksa SEMUA delapan pertemuan --------------------------------

@pytest.fixture()
def siap(kidup):
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    return kidup


@pytest.fixture()
def admin_jadwal(siap):
    return login_admin(siap)


def _token(cookie, aksi, isi):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi)}


def _guru_id() -> str:
    return auth.cari_akun("guru-b")["id_akun"]


def _guru_sah() -> frozenset:
    return frozenset(jah.guru_map())


def _baris_privat(sql, args=()) -> list:
    import os
    from contextlib import closing
    berkas = Path(os.environ["JADWAL_PRIVATE_DB"])
    if not berkas.exists():
        return []
    with closing(sqlite3.connect(str(berkas))) as kon:
        kon.row_factory = sqlite3.Row
        return [dict(b) for b in kon.execute(sql, args).fetchall()]


def _slot(srv, cookie) -> int:
    data = _token(cookie, "jadwal_private_slot_buat", {"section": "kelas_belajar"})
    data.update({"guru_id": _guru_id(), "tanggal": TANGGAL, "jam": PUKUL_PRIVATE})
    assert minta_admin(srv, pv.RUTE_SLOT, cookie, data)[0] == 303
    return _baris_privat("SELECT id FROM private_slot ORDER BY id DESC LIMIT 1")[0]["id"]


def _aktif(siswa) -> str:
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return kelas_kit.lunas(kon, siswa, "private", n=siswa, sekarang=SEKARANG,
                               putus=SEKARANG).order_id


def _mini_senin_16() -> str:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return js.buat_kelompok(kon, kelas_kit.ADMIN, nama="Mini Senin Sore", lokasi="Ruang A",
                                guru_id=_guru_id(), kuota=5, tanggal=TANGGAL_MINI, jam=PUKUL_PRIVATE,
                                sekarang=SEKARANG)


def _ajukan(siswa, slot_id) -> int:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return jp.ajukan(kon, AKUN_ORANG_TUA, siswa, slot_id, SEKARANG, _guru_sah())


def _setujui(srv, cookie, pid):
    data = _token(cookie, "jadwal_private_setujui", {"target_id": pid})
    data["id"] = str(pid)
    return minta_admin(srv, pv.RUTE_SETUJUI, cookie, data)


def _status(pid) -> str:
    return _baris_privat("SELECT status FROM private_pengajuan WHERE id=?", (pid,))[0]["status"]


def _penempatan(order_id) -> int:
    from contextlib import closing
    with closing(sqlite3.connect(admin_store.BAWAAN)) as kon:
        return kon.execute("SELECT COUNT(*) FROM jadwal_penempatan WHERE order_id=?", (order_id,)).fetchone()[0]


def test_bentrok_private_pertemuan_kedua_terdeteksi_di_render_dan_post_409(siap, admin_jadwal):
    """Private Jumat 16.00 vs Mini Senin 16.00 guru sama: pertemuan ke-2 (Senin) harus ikut diperiksa."""
    _mini_senin_16()
    _aktif(1)
    pid = _ajukan(1, _slot(siap, admin_jadwal))
    order_id = _baris_privat("SELECT order_id FROM private_pengajuan WHERE id=?", (pid,))[0]["order_id"]
    # Pertemuan pertama (Jumat) tidak beririsan, tetapi pertemuan kedua (Senin 30 Nov 16.00) bentrok.
    slot = dsr.BarisSlot(99, _guru_id(), "2026-11-27T09:00:00", 60, False)
    with js.buka(admin_store.BAWAAN) as kon:
        assert bc.bentrok_slot(kon, slot) == ("Mini Senin Sore",)
    kode, isi, tajuk = _setujui(siap, admin_jadwal, pid)
    assert kode == 409 and "Location" not in tajuk and "bentrok" in isi.lower()
    assert _status(pid) == "diajukan" and _penempatan(order_id) == 0
    halaman = minta_admin(siap, pv.RUTE, admin_jadwal)[1]
    assert "bentrok dengan Mini Senin Sore" in halaman and "disabled" in halaman


# --- A3. MAKS_FIELD memberi ruang untuk semua centang area --------------------------------

@pytest.fixture()
def db_sakelar(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield tmp_path / "sakelar.db"
    fs.bersihkan_cache()


@pytest.fixture()
def admin_sakelar(tertutup):
    return login_admin(tertutup)


def _akun_admin():
    return auth.cari_akun(AKUN_ADMIN[0])


def _csrf(cookie):
    return admin_http._csrf(_akun_admin(), cookie)


def _token_area(cookie, id_area, item):
    return admin_security.buat_tinjauan(_akun_admin(), cookie, sak.AKSI_AREA, {
        "section": id_area,
        "item_ids": ",".join("%s:%d" % (nama, revisi) for nama, revisi in item),
    })


def _kirim_area(server, cookie, id_area, item, *, nyala=()):
    data = {"csrf": _csrf(cookie), "tinjauan": _token_area(cookie, id_area, item),
            "reauth": SANDI_ADMIN, "aksi": sak.AKSI_AREA}
    for nama in nyala:
        data[nama] = "1"
    return minta_mentah(server, RUTE_SAKELAR, None, data, {"Cookie": "osn_sesi=" + cookie})


def _kondisi(nama):
    return next(s for s in fs.daftar(seed=sakelar_registry.seed_env()) if s.nama == nama)


def _revisi(s) -> int:
    return s.revisi if s.sumber == "db" else 1


def _matikan_semua_area(db_sakelar, anggota):
    for nama in anggota:
        s = _kondisi(nama)
        if s.aktif:
            fs.ubah(nama, False, actor_id="uji_s5", revisi_diharapkan=_revisi(s),
                    seed=sakelar_registry.seed_env())


def test_centang_semua_delapan_sakelar_area_belajar_sekaligus_sukses(tertutup, admin_sakelar, db_sakelar):
    anggota = dict((i, a) for i, _j, a in sak.AREA)["belajar"]
    assert len(anggota) == 8
    _matikan_semua_area(db_sakelar, anggota)
    item = tuple((nama, _revisi(_kondisi(nama))) for nama in anggota)
    kode, isi, tajuk = _kirim_area(tertutup, admin_sakelar, "belajar", item, nyala=anggota)
    assert kode == 303 and tajuk["Location"] == RUTE_SAKELAR + "?hasil=tersimpan", isi
    assert all(_kondisi(nama).aktif for nama in anggota)


# --- A4. Galat baca/tulis sakelar area = 503, bukan 500 -----------------------------------

def test_galat_baca_daftar_sakelar_area_503_tanpa_500(tertutup, admin_sakelar, db_sakelar, monkeypatch):
    item = (("OSN_LOMBA", 1),)
    token = _token_area(admin_sakelar, "belajar", item)
    sebelum = _kondisi("OSN_LOMBA").aktif

    def gagal(*_a, **_k):
        raise OSError("berkas sakelar tidak terbaca")

    monkeypatch.setattr(admin_sakelar_http.feature_switch, "daftar", gagal)
    data = {"csrf": _csrf(admin_sakelar), "tinjauan": token, "reauth": SANDI_ADMIN,
            "aksi": sak.AKSI_AREA, "OSN_LOMBA": "1"}
    kode, isi, _t = minta_mentah(tertutup, RUTE_SAKELAR, None, data,
                                 {"Cookie": "osn_sesi=" + admin_sakelar})
    assert kode == 503 and "Traceback" not in isi and sebelum is False


# --- A5. Tandai pesan WA menolak butir yang tertahan --------------------------------------

def _siapkan_antrean(monkeypatch, daftar):
    import guru_notifikasi_dasar as nd
    monkeypatch.setattr(nd, "aktif", lambda: False)
    monkeypatch.setattr(wa_http, "_antrean", lambda kini: daftar)
    dipanggil = []
    import wa_tanda
    monkeypatch.setattr(wa_tanda, "tandai", lambda *a, **k: dipanggil.append((a, k)))
    return dipanggil


def test_tandai_pesan_wa_butir_tertahan_ditolak_tanpa_menulis(siap, admin_jadwal, monkeypatch):
    kunci = "catatan:2"
    item = {"kunci": kunci, "momen": "catatan", "siswa_id": 1, "akun": None,
            "waktu": "2026-12-18T01:00:00", "nama": "Anak Tanpa Tautan", "wa": "6281234567890",
            "url": None, "teks": None, "tautan_wa": None}
    dipanggil = _siapkan_antrean(monkeypatch, [item])
    akun = auth.cari_akun(AKUN_ADMIN[0])
    data = {"csrf": admin_http._csrf(akun, admin_jadwal),
            "tinjauan": admin_security.buat_tinjauan(akun, admin_jadwal, wa_http.AKSI_TANDAI,
                                                     {"target_id": kunci})}
    kode, _isi, tajuk = minta_admin(siap, wa_http.RUTE, admin_jadwal, data)
    assert kode == 404 and "Location" not in tajuk and dipanggil == []


# --- A6. Kolom Pilih gagal baca = nonaktif, halaman tetap tampil ---------------------------

def _halaman_satu_anak(nama):
    baris = anak_baca.BarisAnak(
        1, nama, "JM-1", 3, "P3", "ortu", 1, anak_baca.PAKET_TANPA,
        None, None, None, None, None, None, None, ())
    return anak_baca.HalamanAnak(
        (baris,), 1, 1, 25, 1, "", "semua", (("semua", 1),), (), 0, 1, 1)


def test_daftar_anak_gagal_baca_akun_murid_tetap_200_dengan_pilih_nonaktif(kidup, monkeypatch):
    monkeypatch.setattr(anak_baca, "baca_daftar",
                        lambda *a, **k: _halaman_satu_anak("Anak Uji"))

    def gagal(*_a, **_k):
        raise OSError("akun murid tidak terbaca")

    monkeypatch.setattr(students, "id_akun_murid_banyak", gagal)
    cookie = login_admin(kidup)
    kode, isi, _t = minta_admin(kidup, "/admin?section=siswa", cookie)
    assert kode == 200 and "Anak Uji" in isi
    assert 'disabled aria-label="Anak Uji tidak bisa dipilih"' in isi
    assert 'name="target" value="akun_' not in isi  # tidak ada centang aktif saat peta akun gagal


# --- B7/B8. Data S1 yang hilang -----------------------------------------------------------

def test_bukti_ditandai_dihapus_tetap_disebut_di_kolom_bukti():
    detail = {"order_id": "ord_" + "0" * 32, "akun": "akun_sintetis", "siswa_id": 7,
              "status": "menunggu_verifikasi", "dibuat": "2026-12-01T01:00:00", "nominal": 49_007,
              "bukti": [{"id": 4, "diunggah": "2026-12-01T02:00:00", "mime": "image/jpeg",
                         "ukuran": 2048, "keadaan": "dihapus"}], "keputusan": []}
    isi = vp.halaman(detail, None)
    assert "Dihapus (retensi 30 hari)" in isi
    assert vp.COPY_BUKTI_DIHAPUS in isi


def test_detail_latihan_harian_menampilkan_lencana_menunggu_verifikasi():
    detail = {"order_id": "hor_" + "b" * 32, "siswa_id": 7, "paket": next(iter(h.PAKET)),
              "status": h.STATUS_MENUNGGU, "nominal": 55_007,
              "bukti": [{"id": 3, "diunggah": "2026-12-01T02:00:00", "mime": "image/jpeg",
                         "ukuran": 2048, "keadaan": "menunggu"}], "keputusan": []}
    forms = {"setujui": ("csrf-s", "tinjauan-s"), "tolak": ("csrf-t", "tinjauan-t")}
    isi = harian_ui.halaman_detail(detail, forms)
    assert "Menunggu verifikasi" in isi and "admin-badge" in isi

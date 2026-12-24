"""Guru efektif di peta pemilik, cek jam sibuk, dan peringatan bentrok (follow-up audit P5, G1/G2/G5/G6).

Pemegang = guru hasil ganti guru permanen terbaru, selain itu guru kelompok/penempatan. Efektif = pengganti izin terbaru
bila sakelar izin hidup, selain itu pemegang. Data sepenuhnya sintetis (kit `test_guru_akses`): order "ganti" milik
guru B, order Private guru A di jam yang sama, guru C dan D tanpa sesi.
"""
from __future__ import annotations

import pytest

import admin_store
import guru_izin
import guru_izin_aturan
import guru_pengganti
import guru_pengganti_tawar as gpt
import jadwal_admin_pages
import jadwal_admin_sibuk as sibuk
import jadwal_bentrok_baca as bentrok_baca
import jadwal_mini_aksi
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_store as js
import kapasitas_baca as kb
import kelas_kit
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_akses import (ADMIN, KINI_AKTIF, LOGIN_C, LOGIN_D, LOKASI, _ganti_guru_permanen, _id_akun,
                             _pengganti_izin, _pertemuan_order, berkas_ekstra, dunia)  # noqa: F401

LOGIN_A = AKUN_A[0]
LOGIN_B = AKUN_B[0]
SEMUA_GURU = (LOGIN_A, LOGIN_B, LOGIN_C, LOGIN_D)
TANGGAL_BERIRISAN = "2026-11-25"
JAM_BERIRISAN = "16:30"
PERTEMUAN_PENUH = 8


def _izin_hidup(monkeypatch, nilai: bool) -> None:
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: nilai)


def _mulai(pertemuan_id: int) -> str:
    with js.buka(admin_store.BAWAAN) as kon:
        return kon.execute("SELECT mulai FROM jadwal_pertemuan WHERE id=?", (pertemuan_id,)).fetchone()[0]


def _kelompok(login: str, nama: str = "", jam_wib: str = JAM_BERIRISAN) -> str:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kid = js.buat_kelompok(kon, ADMIN, nama=nama or "Mini " + login, lokasi=LOKASI, guru_id=_id_akun(login),
                               kuota=5, tanggal=TANGGAL_BERIRISAN, jam=jam_wib, sekarang=kelas_kit.KINI)
        kon.commit()
    return kid


def _jadwal_ulang(pertemuan_id: int) -> None:
    guru_izin.tetapkan_pengganti(pertemuan_id, izin_id=None, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh=_id_akun(AKUN_ADMIN[0]), kini=KINI_AKTIF)


def _milik(login: str, pertemuan_id: int):
    with js.buka(admin_store.BAWAAN) as kon:
        return guru_pengganti.pertemuan_milik(kon, _id_akun(login), pertemuan_id, KINI_AKTIF)


# --- G1: peta() -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("izin", [True, False], ids=["izin_hidup", "izin_mati"])
def test_jadwal_ulang_sesudah_ganti_guru_tetap_milik_guru_baru(server, dunia, monkeypatch, izin):  # noqa: F811
    _izin_hidup(monkeypatch, izin)
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _jadwal_ulang(pid)
    assert guru_pengganti.peta()[pid] == _id_akun(LOGIN_C)
    assert _milik(LOGIN_B, pid) is None
    assert _milik(LOGIN_C, pid) is not None


@pytest.mark.parametrize("izin,efektif", [(True, LOGIN_D), (False, LOGIN_C)], ids=["izin_hidup", "izin_mati"])
def test_pengganti_izin_sesudah_ganti_guru(server, dunia, monkeypatch, izin, efektif):  # noqa: F811
    _izin_hidup(monkeypatch, izin)
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _pengganti_izin(pid, LOGIN_D)
    assert guru_pengganti.peta()[pid] == _id_akun(efektif)
    assert _milik(LOGIN_B, pid) is None
    assert _milik(efektif, pid) is not None


def test_peta_kosong_bila_riwayat_ganti_guru_tak_terbaca(server, dunia, monkeypatch):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    assert guru_pengganti.peta() == {}


# --- G2: sesi_dari_kon ------------------------------------------------------------------------------------

def _sesi(pertemuan_id: int) -> dict:
    with js.buka(admin_store.BAWAAN) as kon:
        return next(s for s in kb.sesi_dari_kon(kon, "", "9999") if s["id"] == pertemuan_id)


def test_sesi_memuat_pemegang_nama_kelompok_dan_nomor(server, dunia, monkeypatch):  # noqa: F811
    _izin_hidup(monkeypatch, True)
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _pengganti_izin(pid, LOGIN_D)
    s = _sesi(pid)
    assert (s["guru_asal"], s["pemegang"], s["guru"]) == (
        _id_akun(LOGIN_B), _id_akun(LOGIN_C), _id_akun(LOGIN_D))
    assert (s["ke"], s["nama_kelompok"]) == (1, None)
    kid = _kelompok(LOGIN_D, "Mini Sintetis D")
    with js.buka(admin_store.BAWAAN) as kon:
        mini = [x for x in kb.sesi_dari_kon(kon, "", "9999") if x["kelompok_id"] == kid]
    assert {(x["nama_kelompok"], x["pemegang"]) for x in mini} == {("Mini Sintetis D", _id_akun(LOGIN_D))}


def test_pemegang_guru_asal_bila_riwayat_ganti_guru_tak_terbaca(server, dunia, monkeypatch):  # noqa: F811
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)

    def _gagal(*_a, **_k):
        raise dsr.GalatJadwalPrivate("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    assert (_sesi(pid)["pemegang"], _sesi(pid)["guru"]) == (_id_akun(LOGIN_B), _id_akun(LOGIN_B))


# --- G5: jam sibuk, bentrok slot, calon pengganti ---------------------------------------------------------

def _sibuk() -> set:
    with js.buka(admin_store.BAWAAN) as kon:
        peta = sibuk.sesi_guru(kon, [_id_akun(x) for x in SEMUA_GURU], KINI_AKTIF)
    return {login for login in SEMUA_GURU if peta.get(_id_akun(login))}


def _slot_bentrok(login: str, mulai: str) -> bool:
    slot = dsr.BarisSlot(1, _id_akun(login), mulai, 60, False)
    with js.buka(admin_store.BAWAAN) as kon:
        return bool(bc.bentrok_slot(kon, slot))


def _calon(pertemuan_id: int, guru_asal: str) -> dict:
    with js.buka(admin_store.BAWAAN) as kon:
        calon = gpt.calon_pengganti(kon, pertemuan_id, _id_akun(guru_asal), KINI_AKTIF)
    return {c["id_akun"]: c["beban"] for c in calon}


def test_jam_sibuk_dan_bentrok_slot_mengikuti_guru_baru(server, dunia):  # noqa: F811
    mulai = _mulai(_pertemuan_order(dunia.order_ganti)[0])
    assert _sibuk() == {LOGIN_A, LOGIN_B}  # kontrol sebelum ganti
    assert _slot_bentrok(LOGIN_B, mulai) and not _slot_bentrok(LOGIN_C, mulai)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _sibuk() == {LOGIN_A, LOGIN_C}
    assert _slot_bentrok(LOGIN_C, mulai) and not _slot_bentrok(LOGIN_B, mulai)


def test_calon_pengganti_mengikuti_guru_baru(server, dunia):  # noqa: F811
    pid = _pertemuan_order(dunia.order_privat)[0]  # sejam dengan order ganti
    sebelum = _calon(pid, LOGIN_A)
    assert set(sebelum) == {_id_akun(LOGIN_C), _id_akun(LOGIN_D)}
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    sesudah = _calon(pid, LOGIN_A)
    assert set(sesudah) == {_id_akun(LOGIN_B), _id_akun(LOGIN_D)}
    assert sesudah[_id_akun(LOGIN_B)] == 0


def _mini_pertemuan(kelompok_id: str) -> int:
    with js.buka(admin_store.BAWAAN) as kon:
        return int(kon.execute("SELECT id FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY mulai LIMIT 1",
                               (kelompok_id,)).fetchone()[0])


def test_calon_pengganti_menghitung_beban_guru_efektif(server, dunia):  # noqa: F811
    pid = _pertemuan_order(dunia.order_privat)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    lain = _kelompok(LOGIN_D, jam_wib="09:00")  # tidak sejam: D tetap calon, berbeban 8
    assert _calon(pid, LOGIN_A)[_id_akun(LOGIN_D)] == PERTEMUAN_PENUH
    milik_c = _calon(_mini_pertemuan(lain), LOGIN_D)
    assert milik_c[_id_akun(LOGIN_C)] == len(_pertemuan_order(dunia.order_ganti))



# --- G6: peringatan bentrok Mini dan detail order ---------------------------------------------------------

def _jumlah_bentrok(kelompok_id: str) -> int:
    with js.buka(admin_store.BAWAAN) as kon:
        daftar = jadwal_mini_aksi.daftar_kelompok(kon, KINI_AKTIF)
    return next(k["bentrok"] for k in daftar if k["id"] == kelompok_id)


def _halaman_bentrok(server, kelompok_id: str, order_id: str) -> tuple:
    """(chip bentrok di detail kelompok, chip bentrok di detail order)."""
    cookie = login_admin(server)
    hasil = []
    for jalur in ("/admin/kelas/kelompok?id=" + kelompok_id, "/admin/kelas/verifikasi?order=" + order_id):
        kode, isi, _ = minta_admin(server, jalur, cookie)
        assert kode == 200, jalur
        assert "Delapan pertemuan" in isi, jalur
        hasil.append(jadwal_admin_pages.COPY_BENTROK_SESI in isi)
    return tuple(hasil)


@pytest.mark.parametrize("login,sebelum,sesudah", [(LOGIN_C, 0, PERTEMUAN_PENUH), (LOGIN_B, PERTEMUAN_PENUH, 0)],
                         ids=["guru_baru", "guru_lama"])
def test_tanda_bentrok_mengikuti_guru_baru(server, dunia, login, sebelum, sesudah):  # noqa: F811
    kid = _kelompok(login)
    assert _jumlah_bentrok(kid) == sebelum
    assert _halaman_bentrok(server, kid, dunia.order_ganti) == (bool(sebelum), bool(sebelum))
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _jumlah_bentrok(kid) == sesudah
    assert _halaman_bentrok(server, kid, dunia.order_ganti) == (bool(sesudah), bool(sesudah))


def test_tanpa_ganti_guru_tanda_bentrok_sama_dengan_jadwal_store(server, dunia):  # noqa: F811
    pertama = _kelompok(LOGIN_A)  # sejam dengan Private guru A
    _kelompok(LOGIN_A, "Mini Kedua", "17:00")  # beririsan dengan kelompok pertama
    with js.buka(admin_store.BAWAAN) as kon:
        lama = js.daftar_kelompok(kon, KINI_AKTIF)
        baru = jadwal_mini_aksi.daftar_kelompok(kon, KINI_AKTIF)
        detail = js.detail_kelompok(kon, pertama)["sesi"]
        ringkas = js.ringkas_order(kon, dunia.order_privat)["sesi"]
        assert bentrok_baca.tandai_sesi(kon, detail) == detail
        assert bentrok_baca.tandai_sesi(kon, ringkas) == ringkas
    assert {k["id"]: k["bentrok"] for k in baru} == {k["id"]: k["bentrok"] for k in lama}
    assert sum(k["bentrok"] for k in lama) > 0 and any(s["bentrok"] for s in ringkas)


def test_bersentuhan_tepat_dan_tanpa_guru_bukan_bentrok():
    def _s(sid, mulai, guru="g"):
        return {"id": sid, "mulai": "2026-11-25T%s:00" % mulai, "menit": 60, "guru": guru}

    assert bentrok_baca.id_bentrok([_s(1, "09:00"), _s(2, "10:00")]) == frozenset()
    assert bentrok_baca.id_bentrok([_s(1, "09:00", None), _s(2, "09:00", None)]) == frozenset()
    assert bentrok_baca.id_bentrok([_s(1, "09:00"), _s(2, "09:30", "lain")]) == frozenset()
    assert bentrok_baca.id_bentrok([_s(2, "09:30"), _s(3, "12:00"), _s(1, "09:00")]) == frozenset({1, 2})

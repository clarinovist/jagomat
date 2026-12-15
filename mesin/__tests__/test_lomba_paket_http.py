"""Paket Lomba lewat HTTP nyata: kartu orang tua (U2/U3), Pembayaran, unggah bukti, dan keputusan admin (U4).

Data sintetis. Token selalu diambil dari halaman yang dirender, jadi jalurnya sama dengan yang dipakai orang tua.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

import admin_http
import admin_security
import admin_store
import auth
import jadwal_store
import lomba_paket_kit as K
import lomba_paket_les as les
import pin_orang_tua_store as pin_store
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from bukti_kit import JPEG, bukti
from cek_http_kit import AKUN_A, AKUN_ADMIN, SANDI_ADMIN
from kelas_http_kit import (buat_murid, jam, kidup, kmati, minta_mentah, minta_multipart, semua_berkas, server,  # noqa: F401
                            token)

ORTU = "/murid/orang-tua"
M = "/murid/paket-lomba"
ADMIN = "/admin/bukti-lomba"
KOTAK = "/admin/pesanan?jenis=lomba"
TAK_ADA = "/admin/tidak-ada"


@pytest.fixture()
def lomba(kidup, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    with kidup.buka() as kon:
        K.siapkan_event(kon)
        kidup.paket = K.paket(kon)
    kidup.murid = buat_murid(kidup, "murid-a", "Anak Alfa")
    return kidup


def _les(monkeypatch, status):
    monkeypatch.setattr(les, "baca", lambda *_a, **_k: status)


def _isi(server, jalur, akun):
    kode, isi, _ = minta_mentah(server, jalur, akun)
    assert kode == 200, (jalur, kode)
    return isi


def _form(isi, aksi) -> str:
    return re.search(r'<form method="post" action="%s".*?</form>' % re.escape(aksi), isi, re.S).group(0)


def _token(potongan) -> str:
    return html.unescape(re.search(r'name="token" value="([^"]+)"', potongan).group(1))


def _beli(server, murid=None, **ubah):
    murid = murid or server.murid
    data = {"token": _token(_form(_isi(server, ORTU, murid.akun), M + "/buat")), "paket": str(server.paket), **ubah}
    return minta_mentah(server, M + "/buat", murid.akun, data)


def _unggah(server, isi=JPEG, tok=None, murid=None):
    murid = murid or server.murid
    return minta_multipart(server, M + "/bukti", murid.akun, bukti(tok or token(murid.akun, "lombapaket_bukti"), isi))


def _keadaan(server):
    with server.buka() as kon:
        return K.isi_tabel(kon)


def _order(server):
    with server.buka() as kon:
        return dict(kon.execute("SELECT o.*,t.nominal_transfer FROM lombapaket_order o JOIN lombapaket_tagihan t "
                                "ON t.order_id=o.id").fetchone())


def _aktif(server, murid=None):
    with server.buka() as kon:
        return K.aktif(kon, (murid or server.murid).siswa_id)


def _putus(server, cookie, aksi, *, bukti_id=1, hapus=(), **ubah):
    akun, kode = auth.cari_akun(AKUN_ADMIN[0]), {"setujui": "setujui_paket_lomba", "tolak": "tolak_paket_lomba"}[aksi]
    data = {"csrf": admin_http._csrf(akun, cookie), "reauth": SANDI_ADMIN,
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, kode, {"target_id": _order(server)["id"],
                                                                          "target_revisi": bukti_id}),
            **({"alasan_kode": "nominal"} if aksi == "tolak" else {}), **ubah}
    return minta_mentah(server, "%s/%s" % (ADMIN, aksi), None, {k: v for k, v in data.items() if k not in hapus},
                        {"Cookie": "osn_sesi=" + cookie})


# --- alur utama -------------------------------------------------------------------------------------------

def test_alur_lengkap_pilih_bayar_unggah_setujui_aktif(lomba):
    isi = _isi(lomba, ORTU, lomba.murid.akun)
    kartu = isi.split('id="ortu-paket-lomba-%s"' % K.EVENT)[1].split("</section>")[0]
    assert "Persiapan OSN-K" in kartu and "8 pertemuan" in kartu and "Rp900.000" in kartu and ">Bayar<" in kartu
    assert "250.000" not in kartu
    kode, _i, tajuk = _beli(lomba)
    assert (kode, tajuk["Location"]) == (303, M)
    order = _order(lomba)
    assert (order["siswa_id"], order["jenis"], order["rupiah"]) == (lomba.murid.siswa_id, "penuh", 900_000)
    bayar = _isi(lomba, M, lomba.murid.akun)
    nominal = "{:,}".format(order["nominal_transfer"]).replace(",", ".")
    assert nominal in re.sub(r"<[^>]+>", "", bayar) and "8 pertemuan Private" in bayar
    assert _isi(lomba, "/pembayaran?produk=lomba", lomba.murid.akun) == bayar
    assert "Buka pembayaran" in _isi(lomba, ORTU, lomba.murid.akun)
    assert _unggah(lomba)[0] == 303
    assert len(semua_berkas(lomba)) == 1 and not _aktif(lomba)

    cookie = login_admin(lomba)
    kode, kotak, _ = minta_admin(lomba, KOTAK, cookie)
    assert kode == 200 and "Anak Alfa" in kotak and "Persiapan OSN-K · Persiapan 8x" in html.unescape(kotak)
    kode, detail, _ = minta_admin(lomba, "%s/verifikasi?order=%s" % (ADMIN, order["id"]), cookie)
    assert kode == 200 and "Anak Alfa" in detail and "Setujui transfer" in detail
    assert "Mode Lomba aktif sampai Minggu, 20 Des" in detail
    assert "15 menit" not in detail and "Sandi admin saat ini" in detail  # sandi diminta tiap keputusan
    kode, _i, tajuk = minta_admin(lomba, ADMIN + "/bukti?id=1", cookie)
    assert kode == 200 and tajuk["Content-Type"] == "image/jpeg"
    kode, _i, tajuk = _putus(lomba, cookie, "setujui")
    assert (kode, tajuk["Location"]) == (303, KOTAK + "&hasil=verifikasi_setuju")
    assert _aktif(lomba) and "Mode Lomba sudah aktif" in _isi(lomba, M, lomba.murid.akun)
    ortu = _isi(lomba, ORTU, lomba.murid.akun)
    assert M + "/buat" not in ortu and "Paket Lomba Persiapan OSN-K" in ortu  # riwayat pembayaran
    assert minta_admin(lomba, "/admin/pesanan/tagihan?kode=" + order["id"], cookie)[0] == 200


def test_upgrade_menampilkan_sisa_dan_harga_upgrade_tanpa_id_internal(lomba, monkeypatch):
    _les(monkeypatch, K.UPGRADE)
    isi = _isi(lomba, ORTU, lomba.murid.akun)
    assert "Upgrade ke Persiapan OSN-K" in isi and "Sisa 5 pertemuan" in isi and "Bayar upgrade" in isi
    assert "Rp250.000" in isi and K.UPGRADE.les_order not in isi and K.UPGRADE.guru_id not in isi
    assert _beli(lomba)[0] == 303
    assert (_order(lomba)["jenis"], _order(lomba)["rupiah"]) == ("upgrade", 250_000)
    bayar = _isi(lomba, M, lomba.murid.akun)
    assert "Lanjut les Private" in bayar and K.UPGRADE.les_order not in bayar


def test_les_mini_hanya_keterangan_tanpa_tombol(lomba, monkeypatch):
    _les(monkeypatch, K.MINI)
    isi = _isi(lomba, ORTU, lomba.murid.akun)
    assert "setelah masa Mini Class selesai" in isi and M + "/buat" not in isi


# --- ditolak tanpa tulis ------------------------------------------------------------------------------------

def test_harga_atau_status_les_berubah_sejak_dibuka_409(lomba, monkeypatch):
    tok = _token(_form(_isi(lomba, ORTU, lomba.murid.akun), M + "/buat"))
    data = {"token": tok, "paket": str(lomba.paket)}
    _les(monkeypatch, K.UPGRADE)
    awal = _keadaan(lomba)
    assert minta_mentah(lomba, M + "/buat", lomba.murid.akun, data)[0] == 409
    monkeypatch.undo()
    assert _keadaan(lomba) == awal


@pytest.mark.parametrize("ubah,kode", [({"token": "1.rusak"}, 409), ({"paket": "999"}, 409), ({"paket": "x"}, 400),
                                       ({"rupiah": "1000"}, 400), ({"siswa_id": "1"}, 400), ({"jenis": "upgrade"}, 400)])
def test_form_buat_tidak_sah_tanpa_tulis(lomba, ubah, kode):
    awal = _keadaan(lomba)
    assert _beli(lomba, **ubah)[0] == kode
    assert _keadaan(lomba) == awal


def test_status_les_tidak_terbaca_menutup_penawaran(lomba, monkeypatch):
    tok = _token(_form(_isi(lomba, ORTU, lomba.murid.akun), M + "/buat"))

    def galat(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(les, "baca", galat)
    awal = _keadaan(lomba)
    assert M + "/buat" not in _isi(lomba, ORTU, lomba.murid.akun)
    assert minta_mentah(lomba, M + "/buat", lomba.murid.akun, {"token": tok, "paket": str(lomba.paket)})[0] == 503
    assert _keadaan(lomba) == awal


def test_klik_ganda_tidak_membuat_tagihan_kedua(lomba):
    tok = _token(_form(_isi(lomba, ORTU, lomba.murid.akun), M + "/buat"))
    data = {"token": tok, "paket": str(lomba.paket)}
    for _ in range(2):
        assert minta_mentah(lomba, M + "/buat", lomba.murid.akun, data)[0] == 303
    assert len(_keadaan(lomba)["lombapaket_order"]) == 1


def test_sakelar_mati_identik_rute_murid_tak_dikenal(lomba, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "0")
    asing = minta_mentah(lomba, "/murid/tidak-ada", lomba.murid.akun)[:2]
    assert minta_mentah(lomba, M, lomba.murid.akun)[:2] == asing
    assert 'id="ortu-paket-lomba' not in _isi(lomba, ORTU, lomba.murid.akun)
    awal = _keadaan(lomba)
    for jalur in ("/buat", "/bukti"):
        assert minta_mentah(lomba, M + jalur, lomba.murid.akun, {"x": "1"})[:2] == minta_mentah(
            lomba, "/murid/tidak-ada", lomba.murid.akun, {"x": "1"})[:2]
    assert _keadaan(lomba) == awal


def test_anak_lain_tidak_melihat_tagihan_dan_buktinya_tidak_tercampur(lomba):
    lain = buat_murid(lomba, "murid-b", "Anak Beta")
    assert _beli(lomba)[0] == 303
    kode, _i, tajuk = minta_mentah(lomba, M, lain.akun)
    assert (kode, tajuk["Location"]) == (303, ORTU)
    awal = _keadaan(lomba)
    assert _unggah(lomba, murid=lain)[0] == 409
    assert _keadaan(lomba) == awal and semua_berkas(lomba) == []


def test_pin_tirai_tertutup_tidak_membeli_atau_mengunggah(lomba):
    tok = _token(_form(_isi(lomba, ORTU, lomba.murid.akun), M + "/buat"))
    assert minta_mentah(lomba, M + "/buat", lomba.murid.akun, {"token": tok, "paket": str(lomba.paket)})[0] == 303
    with lomba.buka() as kon:
        pin_store.simpan(kon, lomba.murid.siswa_id, "1357", 1_764_000_000)
    awal = _keadaan(lomba)
    assert _unggah(lomba)[0] == 403
    assert minta_mentah(lomba, M + "/buat", lomba.murid.akun, {"token": tok, "paket": str(lomba.paket)})[0] == 403
    assert _keadaan(lomba) == awal and semua_berkas(lomba) == []


@pytest.mark.parametrize("isi,tok,kode", [(b"bukan gambar", None, 415), (b"", None, 400), (JPEG, "1.rusak", 403)])
def test_bukti_tidak_sah_tanpa_berkas(lomba, isi, tok, kode):
    _beli(lomba)
    awal = _keadaan(lomba)
    assert _unggah(lomba, isi, tok)[0] == kode
    assert _keadaan(lomba) == awal and semua_berkas(lomba) == []


# --- admin ----------------------------------------------------------------------------------------------

def test_selain_admin_404_identik_tanpa_putusan(lomba):
    _beli(lomba)
    _unggah(lomba)
    awal = _keadaan(lomba)
    for akun in (None, AKUN_A, lomba.murid.akun):
        acuan = minta_mentah(lomba, TAK_ADA, akun)[:2]
        for jalur in ("/verifikasi?order=" + _order(lomba)["id"], "/bukti?id=1"):
            assert minta_mentah(lomba, ADMIN + jalur, akun)[:2] == acuan
        for jalur in ("/setujui", "/tolak"):
            assert minta_mentah(lomba, ADMIN + jalur, akun, {"x": "1"})[:2] == minta_mentah(
                lomba, TAK_ADA, akun, {"x": "1"})[:2]
    assert _keadaan(lomba) == awal


@pytest.mark.parametrize("opsi", [{"reauth": "salah"}, {"hapus": ("csrf",)}, {"csrf": "rusak"}, {"tinjauan": "rusak"},
                                  {"bukti_id": 99}, {"rupiah": "1"}])
def test_setujui_tidak_sah_tanpa_tulis(lomba, opsi):
    _beli(lomba)
    _unggah(lomba)
    cookie, awal = login_admin(lomba), _keadaan(lomba)
    assert _putus(lomba, cookie, "setujui", **opsi)[0] in (400, 403, 409)
    assert _keadaan(lomba) == awal and not _aktif(lomba)


def test_tinjauan_setujui_tidak_bisa_dipakai_menolak(lomba):
    _beli(lomba)
    _unggah(lomba)
    cookie, awal = login_admin(lomba), _keadaan(lomba)
    akun = auth.cari_akun(AKUN_ADMIN[0])
    tinjauan = admin_security.buat_tinjauan(akun, cookie, "setujui_langganan",
                                            {"target_id": _order(lomba)["id"], "target_revisi": 1})
    assert _putus(lomba, cookie, "setujui", tinjauan=tinjauan)[0] in (400, 403, 409)
    assert _keadaan(lomba) == awal


def test_tolak_menampilkan_alasan_dan_boleh_unggah_ulang(lomba):
    _beli(lomba)
    _unggah(lomba)
    cookie = login_admin(lomba)
    assert _putus(lomba, cookie, "tolak")[0] == 303
    assert "Unggah ulang" in _isi(lomba, M, lomba.murid.akun) and not _aktif(lomba)


@pytest.mark.parametrize("rusak,kode", [(True, 503), (False, 404)])
def test_berkas_bukti_rusak_atau_hilang_tidak_menjatuhkan_halaman_periksa(lomba, rusak, kode):
    _beli(lomba)
    _unggah(lomba)
    berkas = Path(lomba.folder) / semua_berkas(lomba)[0]
    berkas.write_bytes(b"rusak") if rusak else berkas.unlink()
    cookie = login_admin(lomba)
    assert minta_admin(lomba, ADMIN + "/bukti?id=1", cookie)[0] == kode
    assert minta_admin(lomba, "%s/verifikasi?order=%s" % (ADMIN, _order(lomba)["id"]), cookie)[0] == 200


def test_refund_dari_detail_tagihan_menghentikan_mode_lomba(lomba):
    import admin_pesanan_http as aph
    _beli(lomba)
    _unggah(lomba)
    cookie, order_id = login_admin(lomba), _order(lomba)["id"]
    _putus(lomba, cookie, "setujui")
    isi = minta_admin(lomba, "/admin/pesanan/tagihan?kode=" + order_id, cookie)[1]
    assert "Mode Lomba anak berhenti saat ini juga" in isi
    akun = auth.cari_akun(AKUN_ADMIN[0])
    data = {"csrf": admin_http._csrf(akun, cookie), "reauth": SANDI_ADMIN, "nominal": "", "keterangan": "",
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aph.AKSI_REFUND, {"target_id": order_id}),
            "catatan_kode": sorted(set(aph.CATATAN_REFUND) - {"lainnya"})[0]}
    kepala = {"Cookie": "osn_sesi=" + cookie}
    assert minta_mentah(lomba, aph.RUTE_REFUND, None, data, kepala)[0] != 303 and _aktif(lomba)
    kode, _i, tajuk = minta_mentah(lomba, aph.RUTE_REFUND, None, {**data, "transfer_balik": "1"}, kepala)
    assert kode == 303 and tajuk["Location"].endswith("hasil=refund_dicatat") and not _aktif(lomba)
    assert "Dana dikembalikan" in minta_admin(lomba, "/admin/pesanan/tagihan?kode=" + order_id, cookie)[1]


def test_jadwal_store_tidak_ditulis_oleh_pembelian(lomba):
    sebelum = Path(admin_store.BAWAAN).read_bytes()
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        assert kon.execute("SELECT COUNT(*) FROM kelas_order").fetchone()[0] == 0
    _beli(lomba)
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        assert kon.execute("SELECT COUNT(*) FROM kelas_order").fetchone()[0] == 0
    assert len(sebelum) > 0

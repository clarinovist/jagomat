"""P9-3 lanjutan: Konfirmasi admin dan terima guru atomik terhadap penetapan pengganti (status 'dikonfirmasi' hanya bila
penanganan berhasil), dan pemulihan idempoten bila kegagalan terjadi tepat setelah penetapan."""
from __future__ import annotations

import pytest

import guru_izin
import guru_pengganti
import guru_pengganti_tawar as gpt
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_pengganti_tawar_p93 import AKUN_TAK_ADA, _ditawari, _status, skenario, tawar_hidup  # noqa: F401
from test_sisa_mockup_admin_http import guru_a_luas, jam_tetap, siap  # noqa: F401


def _gagal(*_a, **_k):
    raise OSError("disk penuh")


def _diterima_menunggu(s) -> int:
    """Tawaran berstatus diterima tanpa penerapan otomatis (pemeriksa gagal), sisa jalur ulang."""
    tid = _ditawari(s)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=_gagal)["status"] == gpt.STATUS_DITERIMA
    return tid


def _gagal_separuh(kon, b, pelaku, kini):
    """Penandaan yang mati SETELAH mengubah status tawaran ini (separuh jalan)."""
    kon.execute("UPDATE pengganti_tawaran SET status=? WHERE id=?", (gpt.STATUS_DIKONFIRMASI, b["id"]))
    raise OSError("mati di tengah")


@pytest.fixture()
def hitung_tetapkan(monkeypatch):
    """Daftar panggilan guru_izin.tetapkan_pengganti yang BERHASIL (id pertemuan)."""
    berhasil = []
    asli = guru_izin.tetapkan_pengganti

    def bungkus(pertemuan_id, **kw):
        asli(pertemuan_id, **kw)
        berhasil.append(pertemuan_id)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", bungkus)
    return berhasil


def _konfirmasi(s, tid, **kw):
    return gpt.konfirmasi_admin(tid, "admin-uji", s["jam"].nilai, pemeriksa=gpt._pemeriksa_bawaan, **kw)


def test_konfirmasi_admin_penetapan_gagal_tetap_diterima_tanpa_efek(skenario, monkeypatch):
    s = skenario
    tid = _diterima_menunggu(s)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", _gagal)
    with pytest.raises(OSError):
        _konfirmasi(s, tid)
    assert _status(tid) == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan() == {} and guru_pengganti.peta() == {}


def test_konfirmasi_admin_penetapan_gagal_tidak_membatalkan_tawaran_lain(skenario, monkeypatch):
    s = skenario
    lain = gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], AKUN_TAK_ADA, "admin-uji", s["jam"].nilai)
    tid = _diterima_menunggu(s)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", _gagal)
    with pytest.raises(OSError):
        _konfirmasi(s, tid)
    assert _status(lain) == gpt.STATUS_DITAWARKAN and _status(tid) == gpt.STATUS_DITERIMA


def test_konfirmasi_admin_sukses_menandai_membatalkan_tawaran_lain_dan_mencatat_admin(skenario):
    s = skenario
    lain = gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], AKUN_TAK_ADA, "admin-uji", s["jam"].nilai)
    tid = _diterima_menunggu(s)
    b = _konfirmasi(s, tid)
    assert b["status"] == gpt.STATUS_DIKONFIRMASI and b["oleh"] == "admin-uji"
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI and _status(lain) == gpt.STATUS_BATAL
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"]


def test_konfirmasi_admin_gagal_menandai_setelah_penetapan_bisa_diulang_tanpa_tulis_ganda(skenario, monkeypatch, hitung_tetapkan):
    s = skenario
    tid = _diterima_menunggu(s)
    with monkeypatch.context() as m:
        m.setattr(gpt, "_tandai_dikonfirmasi", _gagal)
        with pytest.raises(OSError):
            _konfirmasi(s, tid)
    assert _status(tid) == gpt.STATUS_DITERIMA            # transaksi tawaran batal utuh
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"] and hitung_tetapkan == [s["pid"]]
    assert _konfirmasi(s, tid)["status"] == gpt.STATUS_DIKONFIRMASI   # pemulihan: tidak dianggap "sudah ditangani"
    assert hitung_tetapkan == [s["pid"]]                  # penetapan tidak ditulis dua kali


def test_terima_guru_gagal_menandai_setelah_penetapan_tetap_diterima_bukan_ditawarkan(skenario, monkeypatch, hitung_tetapkan):
    s = skenario
    tid = _ditawari(s)
    lain = gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], AKUN_TAK_ADA, "admin-uji", s["jam"].nilai)
    with monkeypatch.context() as m:
        m.setattr(gpt, "_tandai_dikonfirmasi", _gagal_separuh)
        b = gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)
    assert b["status"] == gpt.STATUS_DITERIMA and _status(tid) == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"] and hitung_tetapkan == [s["pid"]]
    assert _status(lain) == gpt.STATUS_DITAWARKAN         # penandaan separuh jalan tidak bocor ke tawaran lain
    assert _konfirmasi(s, tid)["status"] == gpt.STATUS_DIKONFIRMASI and hitung_tetapkan == [s["pid"]]


def test_terima_ulang_setelah_penetapan_sudah_ada_hanya_menandai(skenario, hitung_tetapkan):
    # keadaan sisa kegagalan COMMIT: penanganan sudah ada untuk guru ini tetapi tawaran kembali "ditawarkan"
    s = skenario
    tid = _ditawari(s)
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_PENGGANTI, guru_id=s["guru_a"],
                                 oleh=s["guru_a"], kini=s["jam"].nilai)
    hitung_tetapkan.clear()
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DIKONFIRMASI
    assert hitung_tetapkan == []


@pytest.mark.parametrize("varian", ["izin_lain", "jadwal_ulang", "ganti_guru"])
def test_penanganan_yang_bukan_untuk_tawaran_ini_tidak_dianggap_sudah_diterapkan(skenario, varian):
    s = skenario
    tid = _ditawari(s)
    kw = {"izin_id": s["izin"], "cara": guru_izin.CARA_PENGGANTI, "guru_id": s["guru_a"]}
    if varian == "izin_lain":
        kw["izin_id"] = None
    elif varian == "ganti_guru":
        kw["cara"] = guru_izin.CARA_GANTI_GURU
    else:
        kw.update(cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None)
    guru_izin.tetapkan_pengganti(s["pid"], oleh="admin-uji", kini=s["jam"].nilai, **kw)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DITERIMA
    assert guru_izin.penanganan()[s["pid"]]["izin_id"] == kw["izin_id"]   # tidak ada penetapan baru dari tawaran ini


def test_konfirmasi_admin_tanpa_pemeriksa_tetap_atomik(skenario, monkeypatch):
    s = skenario
    tid = _diterima_menunggu(s)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", _gagal)
    with pytest.raises(OSError):
        gpt.konfirmasi_admin(tid, "admin-uji", s["jam"].nilai)
    assert _status(tid) == gpt.STATUS_DITERIMA and guru_izin.penanganan() == {}


def test_penanganan_dipulihkan_ke_guru_asal_tidak_dianggap_sudah_diterapkan_untuk_penerima_baru(skenario):
    # baris terbaru = pengganti guru asal (hasil Batalkan) untuk izin yang sama: tawaran baru ke guru lain tetap WAJIB
    # menulis penetapannya sendiri, bukan hanya ditandai dikonfirmasi.
    s = skenario
    tid = _ditawari(s)
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_PENGGANTI, guru_id=s["guru_b"],
                                 oleh="admin-uji", kini=s["jam"].nilai)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DIKONFIRMASI
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_a"]

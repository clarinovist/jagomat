"""P9-3 lanjutan: batalkan_admin atomik terhadap pemulihan kepemilikan ke guru asal (tawaran yang tadinya
'dikonfirmasi' hanya menjadi 'batal' bila pemulihan berhasil; pemulihan tidak ditulis ganda pada ulangan)."""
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


def _dikonfirmasi(s) -> int:
    """Tawaran terkonfirmasi lewat terima otomatis: pengganti = guru A, guru asal = guru B."""
    tid = _ditawari(s)
    assert gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai)["status"] == gpt.STATUS_DIKONFIRMASI
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]
    return tid


@pytest.fixture()
def hitung_tetapkan(monkeypatch):
    class Catatan(list):
        panggilan: list

    berhasil = Catatan()
    berhasil.panggilan = []
    asli = guru_izin.tetapkan_pengganti

    def bungkus(pertemuan_id, **kw):
        asli(pertemuan_id, **kw)
        berhasil.append(kw.get("guru_id"))
        berhasil.panggilan.append(kw)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", bungkus)
    return berhasil


def _batal(s, tid):
    return gpt.batalkan_admin(tid, "admin-uji", s["jam"].nilai)


def test_batal_terkonfirmasi_pemulihan_gagal_tetap_dikonfirmasi_tanpa_efek(skenario, monkeypatch):
    s = skenario
    tid = _dikonfirmasi(s)
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", _gagal)
    with pytest.raises(OSError):
        _batal(s, tid)
    assert _status(tid) == gpt.STATUS_DIKONFIRMASI
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]      # pengganti tetap terpasang, konsisten dengan tawaran


def test_batal_terkonfirmasi_sukses_memulihkan_guru_asal_dan_mencatat_admin(skenario, hitung_tetapkan):
    s = skenario
    tid = _dikonfirmasi(s)
    hitung_tetapkan.clear()
    hitung_tetapkan.panggilan.clear()
    b = _batal(s, tid)
    assert b["status"] == gpt.STATUS_BATAL and b["oleh"] == "admin-uji"
    assert _status(tid) == gpt.STATUS_BATAL and hitung_tetapkan == [s["guru_b"]]
    assert [p["oleh"] for p in hitung_tetapkan.panggilan] == ["admin-uji"]      # pemulihan dicatat atas nama admin
    assert guru_pengganti.peta()[s["pid"]] == s["guru_b"]         # kembali ke guru asal
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_b"]


@pytest.mark.parametrize("terima", [False, True])
def test_batal_sebelum_dikonfirmasi_tidak_menulis_penanganan_dan_tidak_bergantung_pada_berkas_jadwal(
        skenario, monkeypatch, hitung_tetapkan, terima):
    s = skenario
    tid = _ditawari(s)
    if terima:
        gpt.respons_guru(tid, s["guru_a"], True, s["jam"].nilai, pemeriksa=_gagal)
        assert _status(tid) == gpt.STATUS_DITERIMA
    monkeypatch.setattr(guru_izin, "tetapkan_pengganti", _gagal)  # tidak boleh dipanggil
    assert _batal(s, tid)["status"] == gpt.STATUS_BATAL
    assert guru_izin.penanganan() == {} and hitung_tetapkan == []


def test_batal_ulang_setelah_pemulihan_sudah_tertulis_hanya_menandai(skenario, hitung_tetapkan):
    # keadaan sisa kegagalan COMMIT: pemulihan ke guru asal sudah tertulis tetapi tawaran masih "dikonfirmasi"
    s = skenario
    tid = _dikonfirmasi(s)
    guru_izin.tetapkan_pengganti(s["pid"], izin_id=s["izin"], cara=guru_izin.CARA_PENGGANTI, guru_id=s["guru_b"],
                                 oleh="admin-uji", kini=s["jam"].nilai)
    hitung_tetapkan.clear()
    assert _batal(s, tid)["status"] == gpt.STATUS_BATAL
    assert hitung_tetapkan == []                                  # tidak ditulis dua kali
    assert guru_izin.penanganan()[s["pid"]]["guru_id"] == s["guru_b"]


@pytest.mark.parametrize("varian", ["izin_lain", "jadwal_ulang", "ganti_guru"])
def test_penanganan_lain_tidak_dianggap_sudah_dipulihkan(skenario, hitung_tetapkan, varian):
    s = skenario
    tid = _dikonfirmasi(s)
    if varian == "izin_lain":
        kw = {"izin_id": None, "cara": guru_izin.CARA_PENGGANTI, "guru_id": s["guru_b"]}
    elif varian == "ganti_guru":
        kw = {"izin_id": s["izin"], "cara": guru_izin.CARA_GANTI_GURU, "guru_id": s["guru_b"]}
    else:
        kw = {"izin_id": s["izin"], "cara": guru_izin.CARA_JADWAL_ULANG, "guru_id": None}
    guru_izin.tetapkan_pengganti(s["pid"], oleh="admin-uji", kini=s["jam"].nilai, **kw)
    hitung_tetapkan.clear()
    assert _batal(s, tid)["status"] == gpt.STATUS_BATAL
    assert hitung_tetapkan == [s["guru_b"]]                       # pemulihan tetap ditulis
    assert guru_izin.penanganan()[s["pid"]]["cara"] == guru_izin.CARA_PENGGANTI


def test_batal_terkonfirmasi_lalu_tawarkan_ulang_sesi_boleh_ditawarkan_lagi(skenario):
    s = skenario
    tid = _dikonfirmasi(s)
    _batal(s, tid)
    baru = gpt.tawarkan(s["pid"], s["izin"], s["guru_b"], s["guru_a"], "admin-uji", s["jam"].nilai)
    assert _status(baru) == gpt.STATUS_DITAWARKAN


def test_batal_tawaran_tidak_aktif_409_dan_tidak_ada_tulis(skenario, hitung_tetapkan):
    s = skenario
    tid = _dikonfirmasi(s)
    _batal(s, tid)
    hitung_tetapkan.clear()
    with pytest.raises(gpt.jd.JadwalKonflik):
        _batal(s, tid)
    assert hitung_tetapkan == []

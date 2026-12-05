"""HTTP refund Latihan Harian (5 Des 2026): centang dan sandi diperiksa server sebelum tulisan, nominal 1..tagihan,
PRG ke Detail tagihan, dan akses anak berhenti pada saat refund dicatat (data sintetis, sakelar hidup)."""
import html
import urllib.parse

import pytest

import admin_http
import admin_pesanan_detail_pages as dui
import admin_pesanan_http as ap
import admin_security
import auth
import harian_langganan_akses as akses
import harian_langganan_putusan as putusan
import harian_refund as hr
from admin_pesanan_kit import login_admin
from bukti_kit import JPEG
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah
from harian_kit import AWAL, buat, buat_murid, hidup, jam, mati, server, unggah  # noqa: F401

TAGIHAN = "/admin/pesanan/tagihan"
REFUND = "/admin/pesanan/refund"
ORDER_ASING = "hor_" + "0" * 32
ORDER_KOR = "kor_" + "0" * 32
SEBELUM_REFUND = "2026-11-25T02:59:59"
SAAT_REFUND = "2026-11-25T03:00:00"


def _escape(teks: str) -> str:
    return html.escape(teks, quote=True)


@pytest.fixture()
def admin(hidup):
    return login_admin(hidup)


def _order_id(server_) -> str:
    with server_.buka() as kon:
        return kon.execute("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC").fetchone()[0]


def _siswa(server_, oid) -> int:
    with server_.buka() as kon:
        return kon.execute("SELECT siswa_id FROM harian_order WHERE id=?", (oid,)).fetchone()[0]


def lunaskan(server_, murid) -> str:
    """Order bulanan lunas lewat jalur HTTP (buat, unggah bukti) lalu disetujui admin sintetis."""
    assert buat(server_, murid)[0] == 303
    oid = _order_id(server_)
    assert unggah(server_, murid, JPEG)[0] == 303
    with server_.buka() as kon:
        bukti = kon.execute("SELECT MAX(id) FROM harian_bukti WHERE order_id=?", (oid,)).fetchone()[0]
        putusan.setujui(kon, oid, "admin_sintetis", AWAL, bukti_dilihat=bukti)
    return oid


@pytest.fixture()
def lunas(hidup):
    return lunaskan(hidup, buat_murid(hidup, "murid-refund", "Anak Refund"))


def _data(cookie, oid, *, ekstra=None, ganti=None, hapus=(), sandi=SANDI_ADMIN):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    data = {"csrf": admin_http._csrf(akun, cookie), "reauth": sandi,
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, ap.AKSI_REFUND, {"target_id": oid}),
            "catatan_kode": "permintaan_pembeli", "transfer_balik": "1"}
    data.update(ekstra or {})
    data.update(ganti or {})
    for kunci in hapus:
        data.pop(kunci, None)
    return data


def kirim(server_, cookie, oid, **opsi):
    return minta_mentah(server_, REFUND, None, _data(cookie, oid, **opsi), {"Cookie": "osn_sesi=" + cookie})


def _refund_tercatat(server_) -> int:
    with server_.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM harian_refund").fetchone()[0]


def _aktif_pada(server_, siswa, waktu) -> bool:
    with server_.buka() as kon:
        return akses.berakhir_aktif(kon, siswa, waktu) is not None


def _tagihan(server_, cookie, oid, hasil=""):
    jalur = "%s?kode=%s%s" % (TAGIHAN, oid, "&hasil=" + hasil if hasil else "")
    return minta_mentah(server_, jalur, None, None, {"Cookie": "osn_sesi=" + cookie})


def test_form_refund_harian_memuat_centang_nominal_dan_konfirmasi(server, admin, lunas):
    kode, isi, _t = _tagihan(server, admin, lunas)
    assert kode == 200
    assert 'name="transfer_balik"' in isi and 'name="nominal"' in isi
    assert _escape(dui.COPY_KONFIRMASI_REFUND_HARIAN) in isi
    assert _escape(dui.COPY_KEBIJAKAN_REFUND_HARIAN) in isi


def test_centang_tidak_ada_ditolak_400_tanpa_tulis(server, admin, lunas):
    kode, isi, _t = kirim(server, admin, lunas, hapus=("transfer_balik",))
    assert kode == 400 and _escape(dui.COPY_GALAT_TRANSFER_BALIK) in isi
    assert _refund_tercatat(server) == 0


def test_sandi_salah_ditolak_403_tanpa_tulis(server, admin, lunas):
    kode, _isi, _t = kirim(server, admin, lunas, sandi="sandi-salah-sintetis")
    assert kode == 403
    assert _refund_tercatat(server) == 0


def test_nominal_melebihi_tagihan_ditolak_400_tanpa_tulis(server, admin, lunas):
    with server.buka() as kon:
        tagihan = hr.rupiah_order(kon, lunas)
    kode, isi, _t = kirim(server, admin, lunas, ganti={"nominal": str(tagihan + 1)})
    assert kode == 400 and _escape(dui.COPY_GALAT_NOMINAL) in isi
    assert _refund_tercatat(server) == 0


@pytest.mark.parametrize("nominal", ["0", "-5", "1.000", "1,5", "1 000", "abc"])
def test_nominal_bukan_bilangan_bulat_ditolak_400_tanpa_tulis(server, admin, lunas, nominal):
    kode, isi, _t = kirim(server, admin, lunas, ganti={"nominal": nominal})
    assert kode == 400 and _escape(dui.COPY_GALAT_NOMINAL) in isi
    assert _refund_tercatat(server) == 0


def test_field_asing_ditolak_400_tanpa_tulis(server, admin, lunas):
    kode, _isi, _t = kirim(server, admin, lunas, ekstra={"akun_id": "1"})
    assert kode == 400 and _refund_tercatat(server) == 0


def test_lainnya_tanpa_keterangan_ditolak_400_tanpa_tulis(server, admin, lunas):
    kode, isi, _t = kirim(server, admin, lunas, ganti={"catatan_kode": "lainnya", "keterangan": ""})
    assert kode == 400 and _escape(dui.COPY_GALAT_ALASAN_REFUND) in isi
    assert _refund_tercatat(server) == 0


def test_order_asing_404_tanpa_tulis(server, admin, lunas):
    kode, _isi, _t = kirim(server, admin, ORDER_ASING)
    assert kode == 404 and _refund_tercatat(server) == 0


def test_kor_tanpa_skema_kelas_503_tanpa_tulis(server, admin, lunas):
    """Paket Belajar (kor_) kini lewat domain kelas (5 Des 2026); skema kelas tak ada di DB uji ini = 503, tanpa tulis."""
    kode, _isi, _t = kirim(server, admin, ORDER_KOR)
    assert kode == 503 and _refund_tercatat(server) == 0


def test_order_belum_lunas_409_tanpa_tulis(server, admin, hidup):
    assert buat(hidup, buat_murid(hidup, "murid-belum", "Anak Belum"))[0] == 303
    kode, _isi, _t = kirim(server, admin, _order_id(hidup))
    assert kode == 409 and _refund_tercatat(server) == 0


def test_refund_penuh_303_menulis_baris_dan_akses_berhenti_saat_dicatat(server, admin, lunas, jam):
    siswa = _siswa(server, lunas)
    jam.maju_jam(48)  # refund dicatat 25 Nov 03:00 UTC
    assert _aktif_pada(server, siswa, SEBELUM_REFUND)
    kode, _isi, tajuk = kirim(server, admin, lunas)
    assert kode == 303
    assert tajuk["Location"] == "%s?kode=%s&hasil=refund_dicatat" % (TAGIHAN, lunas)
    assert _refund_tercatat(server) == 1
    assert not _aktif_pada(server, siswa, SAAT_REFUND)


def test_replay_identik_303_sudah_ada_tanpa_baris_baru(server, admin, lunas):
    assert kirim(server, admin, lunas)[0] == 303
    kode, _isi, tajuk = kirim(server, admin, lunas)
    assert kode == 303 and tajuk["Location"].endswith("hasil=refund_sudah_ada")
    assert _refund_tercatat(server) == 1


def test_refund_sebagian_tampil_di_detail_tagihan(server, admin, lunas):
    with server.buka() as kon:
        tagihan = hr.rupiah_order(kon, lunas)
    kode, _isi, _tajuk = kirim(server, admin, lunas, ganti={"nominal": str(tagihan - 1)})
    assert kode == 303
    _kode, isi, _t = _tagihan(server, admin, lunas, "refund_dicatat")
    assert "Catatan refund tersimpan" in isi
    assert "(sebagian)" in isi and "Uang kembali" in isi
    assert _refund_tercatat(server) == 1


def test_hasil_tak_dikenal_tidak_dipantulkan_ke_halaman_tagihan(server, admin, lunas):
    kode, isi, _t = _tagihan(server, admin, lunas, urllib.parse.quote("<b>x</b>"))
    assert kode == 200 and "<b>x</b>" not in isi


def test_detail_tagihan_setelah_refund_tanpa_form_dan_tanpa_keterangan_admin(server, admin, lunas):
    kirim(server, admin, lunas, ganti={"catatan_kode": "lainnya", "keterangan": "rahasia admin sintetis"})
    kode, isi, _t = _tagihan(server, admin, lunas)
    assert kode == 200 and "Dikembalikan penuh" in isi
    assert 'name="transfer_balik"' not in isi

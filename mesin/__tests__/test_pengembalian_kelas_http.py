"""HTTP refund Paket Belajar (kelas, 5 Des 2026): centang, sandi setiap kali, nominal 1..tagihan, replay, galat tanpa
tulis, dan refund hanya catatan uang: paket dan jadwal tidak berubah (data sintetis; server loopback dan DB admin sintetis)."""
import html
import sqlite3

import pytest

import admin_http
import admin_pesanan_detail_pages as dui
import admin_pesanan_http as ap
import admin_pesanan_pages as ui
import admin_security
import admin_store
import auth
import pengembalian_kelas as pk
import admin_pembayaran_semua as semua
import kelas_dasar as kd
import kelas_status
import pesanan
import schema_jadwal
import schema_pengembalian_kelas as spk
from admin_pesanan_kit import login_admin
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah
from kelas_http_kit import jam, kmati, server  # noqa: F401
from kelas_kit import tagih
from kelas_kit import lunas as lunas_kelas
from pengembalian_kelas_kit import REFUND, nominal_tagihan, pertemuan, privat_berjalan

TAGIHAN = "/admin/pesanan/tagihan"
REFUND_JALUR = "/admin/pesanan/refund"
ORDER_ASING = "kor_" + "0" * 32


@pytest.fixture()
def admin(kmati):
    return login_admin(kmati)


@pytest.fixture()
def kref(kmati):
    """Jadwal dan ledger refund terpasang di DB admin sintetis; refund kelas bisa dicatat."""
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    spk.migrasikan(admin_store.BAWAAN)
    return kmati


def _kon():
    return pesanan.buka(admin_store.BAWAAN, tulis_data=True)


def _escape(teks: str) -> str:
    return html.escape(teks, quote=True)


def _lunas(siswa: int) -> str:
    with _kon() as kon:
        return lunas_kelas(kon, siswa=siswa, paket="mini", n=siswa).order_id  # berkas unik per order


def _baris(kon, tabel: str, oid: str) -> list:
    return [tuple(b) for b in kon.execute("SELECT * FROM %s WHERE order_id=? ORDER BY rowid" % tabel, (oid,))]


def _jumlah_ledger() -> int:
    with sqlite3.connect(admin_store.BAWAAN) as kon:
        return kon.execute("SELECT COUNT(*) FROM pengembalian_kelas").fetchone()[0]


def _tabel_ada(nama: str) -> bool:
    with sqlite3.connect(admin_store.BAWAAN) as kon:
        return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


def _nominal_tercatat(oid: str):
    with _kon() as kon:
        return pk.baca_refund_kelas(kon, oid)["nominal"]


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
    return minta_mentah(server_, REFUND_JALUR, None, _data(cookie, oid, **opsi), {"Cookie": "osn_sesi=" + cookie})


def _tagihan(server_, cookie, oid, hasil=""):
    jalur = "%s?kode=%s%s" % (TAGIHAN, oid, "&hasil=" + hasil if hasil else "")
    return minta_mentah(server_, jalur, None, None, {"Cookie": "osn_sesi=" + cookie})


def test_form_refund_kelas_memuat_konfirmasi_dan_kebijakan(kref, admin):
    oid = _lunas(siswa=1)
    kode, isi, _t = _tagihan(kref, admin, oid)
    assert kode == 200
    assert 'name="transfer_balik"' in isi and 'name="nominal"' in isi
    assert _escape(dui.COPY_KONFIRMASI_REFUND_KELAS) in isi
    assert _escape(dui.COPY_KEBIJAKAN_REFUND_KELAS) in isi
    assert "belum didukung" not in isi


def test_konfirmasi_kelas_menyebut_hanya_mencatat_uang(kref, admin):
    konfirmasi = dui.COPY_KONFIRMASI_REFUND_KELAS
    assert "Hanya uang yang dicatat" in konfirmasi
    assert "paket, akses, jadwal, kursi, dan honor tidak berubah" in konfirmasi
    assert "menu Jadwal" in konfirmasi
    assert "Paket dihentikan" not in konfirmasi and "pertemuan mendatang dibatalkan" not in konfirmasi


def test_refund_penuh_hanya_mencatat_tanpa_menyentuh_paket_dan_jadwal(kref, admin, jam):
    with _kon() as kon:
        oid = privat_berjalan(kon)
        sebelum = (pertemuan(kon, oid), _baris(kon, "jadwal_penempatan", oid), _baris(kon, "kelas_akses", oid))
    jam.nilai = REFUND
    kode, _isi, tajuk = kirim(kref, admin, oid)
    assert kode == 303
    assert tajuk["Location"] == "%s?kode=%s&hasil=refund_dicatat" % (TAGIHAN, oid)
    with _kon() as kon:
        sesudah = (pertemuan(kon, oid), _baris(kon, "jadwal_penempatan", oid), _baris(kon, "kelas_akses", oid))
        status = kelas_status.status_dari(kelas_status.baris_order(kon, oid), kelas_status.fakta_order(kon, oid), REFUND)
    assert sebelum[1] and sesudah == sebelum
    assert status == kd.STATUS_AKTIF
    assert _nominal_tercatat(oid) is None
    assert _jumlah_ledger() == 1


def test_pembayaran_memisahkan_kelas_direfund_dari_lunas_dan_pemasukan(kref, admin):
    lain = _lunas(siswa=17)
    oid = _lunas(siswa=18)
    assert kirim(kref, admin, oid)[0] == 303
    daftar, _gagal = semua.baca(admin_store.BAWAAN, REFUND)
    baris = {b.order_id: b.status for b in daftar}
    assert baris[oid] == semua.S_DIREFUND
    assert baris[lain] == semua.S_LUNAS


def test_refund_sebagian_tercatat_dan_tampil_sebagian(kref, admin):
    oid = _lunas(siswa=2)
    with _kon() as kon:
        tagihan = nominal_tagihan(kon, oid)
    kode, _isi, _t = kirim(kref, admin, oid, ganti={"nominal": str(tagihan - 1)})
    assert kode == 303
    assert _nominal_tercatat(oid) == tagihan - 1
    kode, isi, _t = _tagihan(kref, admin, oid, "refund_dicatat")
    assert kode == 200 and "Catatan refund tersimpan" in isi
    assert "(sebagian)" in isi and "Uang kembali" in isi


def test_nominal_sama_tagihan_dicatat_sebagai_penuh(kref, admin):
    oid = _lunas(siswa=3)
    with _kon() as kon:
        tagihan = nominal_tagihan(kon, oid)
    kode, _isi, _t = kirim(kref, admin, oid, ganti={"nominal": str(tagihan)})
    assert kode == 303
    assert _nominal_tercatat(oid) is None


def test_centang_tidak_ada_ditolak_400_tanpa_tulis(kref, admin):
    oid = _lunas(siswa=4)
    kode, isi, _t = kirim(kref, admin, oid, hapus=("transfer_balik",))
    assert kode == 400 and _escape(dui.COPY_GALAT_TRANSFER_BALIK) in isi
    assert _jumlah_ledger() == 0


@pytest.mark.parametrize("sandi", ["sandi-salah-sintetis", ""])
def test_sandi_salah_atau_kosong_ditolak_403_tanpa_tulis(kref, admin, sandi):
    oid = _lunas(siswa=5)
    kode, _isi, _t = kirim(kref, admin, oid, sandi=sandi)
    assert kode == 403
    assert _jumlah_ledger() == 0


def test_sandi_diminta_setiap_kali_meski_baru_dipakai(kref, admin):
    oid_a, oid_b = _lunas(siswa=6), _lunas(siswa=7)
    assert kirim(kref, admin, oid_a)[0] == 303
    kode, _isi, _t = kirim(kref, admin, oid_b, sandi="")
    assert kode == 403
    assert _jumlah_ledger() == 1


@pytest.mark.parametrize("nominal", ["0", "-5", "1.000", "1,5", "abc"])
def test_nominal_tidak_sah_ditolak_400_tanpa_tulis(kref, admin, nominal):
    oid = _lunas(siswa=8)
    kode, isi, _t = kirim(kref, admin, oid, ganti={"nominal": nominal})
    assert kode == 400 and _escape(dui.COPY_GALAT_NOMINAL) in isi
    assert _jumlah_ledger() == 0


def test_nominal_melebihi_tagihan_ditolak_400_tanpa_tulis(kref, admin):
    oid = _lunas(siswa=9)
    with _kon() as kon:
        tagihan = nominal_tagihan(kon, oid)
    kode, isi, _t = kirim(kref, admin, oid, ganti={"nominal": str(tagihan + 1)})
    assert kode == 400 and _escape(dui.COPY_GALAT_NOMINAL) in isi
    assert _jumlah_ledger() == 0


def test_order_id_dari_form_ditolak_400_tanpa_tulis(kref, admin):
    oid = _lunas(siswa=10)
    kode, _isi, _t = kirim(kref, admin, oid, ekstra={"order_id": _lunas(siswa=11)})
    assert kode == 400
    assert _jumlah_ledger() == 0


def test_order_tak_ada_404_tanpa_tulis(kref, admin):
    kode, _isi, _t = kirim(kref, admin, ORDER_ASING)
    assert kode == 404
    assert _jumlah_ledger() == 0


def test_order_belum_lunas_409_tanpa_tulis(kref, admin):
    with _kon() as kon:
        oid = tagih(kon, siswa=12, paket="mini").order_id
    kode, isi, _t = kirim(kref, admin, oid)
    assert kode == 409 and _escape(ui.COPY_GALAT_KONFLIK) in isi
    assert _jumlah_ledger() == 0


def test_replay_identik_303_sudah_ada_tanpa_baris_baru(kref, admin):
    oid = _lunas(siswa=13)
    assert kirim(kref, admin, oid)[0] == 303
    kode, _isi, tajuk = kirim(kref, admin, oid)
    assert kode == 303 and tajuk["Location"].endswith("hasil=refund_sudah_ada")
    assert _jumlah_ledger() == 1


def test_replay_beda_isi_409_tanpa_baris_baru(kref, admin):
    oid = _lunas(siswa=14)
    assert kirim(kref, admin, oid)[0] == 303
    kode, _isi, _t = kirim(kref, admin, oid, ganti={"catatan_kode": "kebijakan"})
    assert kode == 409
    assert _jumlah_ledger() == 1


def test_tabel_belum_dimigrasikan_503_tanpa_tulis(kmati, admin):
    oid = _lunas(siswa=15)
    kode, isi, _t = kirim(kmati, admin, oid)
    assert kode == 503 and _escape(ui.COPY_GALAT_LAYANAN) in isi
    assert not _tabel_ada("pengembalian_kelas")


def test_detail_tagihan_setelah_refund_menampilkan_uang_kembali_tanpa_form(kref, admin):
    oid = _lunas(siswa=16)
    assert kirim(kref, admin, oid)[0] == 303
    kode, isi, _t = _tagihan(kref, admin, oid)
    assert kode == 200 and "Uang kembali" in isi and "Dikembalikan penuh" in isi
    assert 'name="transfer_balik"' not in isi

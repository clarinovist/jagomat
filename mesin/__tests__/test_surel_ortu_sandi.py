"""Ganti sandi lewat tautan email: siapa yang dikirimi, masa berlaku token, sekali pakai, dan antreannya."""
import hashlib
import json
import logging
import threading

import pytest

import akun_ortu_store as ortu
import auth
import database
import surel_ortu_alamat as alamat
import surel_ortu_batas as batas
import surel_ortu_dasar as dasar
import surel_ortu_kirim as kirim
import surel_ortu_sandi as sandi
from surel_ortu_kit import (AKUN_A, AKUN_B, AKUN_C, KINI, SANDI_BARU, SANDI_LAMA, SUREL_A, SUREL_B,  # noqa: F401
                            WA_A, WA_B, TransportPalsu, akun_ke, aktifkan, baca_semua, daftar_alamat, daftarkan_ortu,
                            isolasi_surel, keadaan_db, kiriman, lingkungan, waktu)


@pytest.fixture
def keluarga(lingkungan):
    """Orang tua A dengan email aktif sejak kemarin."""
    daftarkan_ortu()
    aktifkan(kini=waktu(hari=-1))
    return lingkungan


def _data_sandi() -> list:
    return [(kunci, json.loads(data), status)
            for kunci, data, status in baca_semua("SELECT kunci, data, status FROM kiriman WHERE jenis = 'sandi' "
                                                  "ORDER BY rowid")]


def _minta(kini=KINI, wa=WA_A) -> str:
    """Minta lalu kembalikan token utuh yang antre."""
    assert sandi.minta(wa, kini) is True
    return _data_sandi()[-1][1]["token"]


def _masuk(kata: str, id_akun=AKUN_A):
    return auth.autentikasi(auth.nama_akun_orang_tua(id_akun), kata)


def _token_hilang(lingkungan, token: str) -> None:
    assert all("token" not in data for _kunci, data, _status in _data_sandi())
    assert token.encode() not in lingkungan.db.read_bytes()


# ── Permintaan ──────────────────────────────────────────────────────────


def test_minta_mengantrekan_satu_tautan(keluarga):
    token = _minta()
    assert alamat.token_sah(token)
    assert _data_sandi() == [("sandi:" + hashlib.sha256(token.encode()).hexdigest(), {"rev": 1, "token": token},
                              "antre")]
    assert kiriman("jenis", "produk", "siswa_id", "alamat_sidik") == [("sandi", "", None, alamat.sidik(SUREL_A))]


@pytest.mark.parametrize("tulisan", ["081200000001", "+62 812-0000-0001", "6281200000001"])
def test_minta_menerima_berbagai_tulisan_nomor(keluarga, tulisan):
    assert sandi.minta(tulisan, KINI) is True


@pytest.mark.parametrize("keadaan", ["menunggu", "berhenti", "tanpa-email", "nomor-asing", "tanpa-akun-sandi"])
def test_hanya_alamat_aktif_dan_akun_yang_ada(lingkungan, keadaan):
    daftarkan_ortu()
    wa = WA_A
    if keadaan == "menunggu":
        daftar_alamat()
    elif keadaan == "berhenti":
        baris = aktifkan(kini=waktu(hari=-1))
        alamat.berhenti(baris.token_berhenti, KINI)
    else:
        aktifkan(kini=waktu(hari=-1))
        if keadaan == "tanpa-email":
            alamat.hapus(AKUN_A)
            daftar_alamat(AKUN_B, SUREL_B)
        elif keadaan == "nomor-asing":
            wa = WA_B
        else:
            auth.hapus_akun_orang_tua(AKUN_A)
    assert sandi.minta(wa, KINI) is False
    assert _data_sandi() == []


def test_tanpa_berkas_email_tidak_membuat_apa_pun(lingkungan):
    daftarkan_ortu()
    assert sandi.minta(WA_A, KINI) is False and not lingkungan.db.exists()


@pytest.mark.parametrize("wa", [WA_A, WA_B])
def test_db_email_rusak_melempar_sama_untuk_nomor_dikenal_dan_asing(lingkungan, wa):
    daftarkan_ortu()
    lingkungan.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    with pytest.raises(dasar.GalatSurelOrtu):
        sandi.minta(wa, KINI)


def test_permintaan_baru_membatalkan_yang_antre_dan_membuang_tokennya(keluarga):
    lama = _minta()
    baru = _minta(waktu(menit=1))
    assert [(data, status) for _k, data, status in _data_sandi()] == [
        ({"rev": 1}, "batal"), ({"rev": 1, "token": baru}, "antre")]
    assert not sandi.periksa(lama, waktu(menit=2)) and sandi.periksa(baru, waktu(menit=2))


def test_batas_tiga_permintaan_per_akun_per_24_jam(keluarga):
    for menit in range(3):
        _minta(waktu(menit=menit))
    assert sandi.minta(WA_A, waktu(jam=23)) is False
    assert len(_data_sandi()) == 3
    assert sandi.minta(WA_A, waktu(jam=24, menit=3)) is True


def test_batas_per_kotak_surat_melintasi_akun(keluarga):
    daftarkan_ortu(AKUN_B, WA_B)
    aktifkan(AKUN_B, "Bunda.A+anak@contoh.test", kini=waktu(hari=-1))
    for menit in range(3):
        _minta(waktu(menit=menit))
    assert sandi.minta(WA_B, waktu(menit=5)) is False


# ── Token ───────────────────────────────────────────────────────────────


def test_berlaku_antre_atau_terkirim_sampai_60_menit(keluarga):
    token = _minta()
    assert sandi.periksa(token, waktu(menit=59))
    assert not sandi.periksa(token, waktu(menit=60)) and not sandi.periksa(token, waktu(menit=61))
    assert not sandi.ganti(token, SANDI_BARU, waktu(menit=60)) and _masuk(SANDI_LAMA)


@pytest.mark.parametrize("token", [None, "", "abc", "A" * 64, "a" * 64])
def test_token_asing_ditolak(keluarga, token):
    _minta()
    assert not sandi.periksa(token, KINI) and not sandi.ganti(token, SANDI_BARU, KINI)


def _ubah_keadaan(kejadian: str) -> None:
    baris = alamat.ambil(AKUN_A)
    if kejadian == "sandi-diganti":
        auth.setel_sandi_orang_tua(AKUN_A, "sandi-lain-sintetis")
    elif kejadian == "sesi-dicabut":
        auth.naikkan_revisi_auth(AKUN_A)
    elif kejadian == "ganti-alamat":
        alamat.simpan(AKUN_A, SUREL_B, waktu(menit=1))
    elif kejadian == "ganti-alamat-lalu-konfirmasi":
        aktifkan(AKUN_A, SUREL_B, kini=waktu(menit=1))
    elif kejadian == "ganti-lalu-kembali":
        aktifkan(AKUN_A, SUREL_B, kini=waktu(menit=1))
        aktifkan(AKUN_A, SUREL_A, kini=waktu(menit=2))
    elif kejadian == "berhenti":
        alamat.berhenti(baris.token_berhenti, waktu(menit=1))
    elif kejadian == "berhenti-lalu-aktif-lagi":
        alamat.berhenti(baris.token_berhenti, waktu(menit=1))
        alamat.ulang(AKUN_A, waktu(menit=2))
        alamat.konfirmasi(alamat.ambil(AKUN_A).token_konfirmasi, waktu(menit=3))
    elif kejadian == "alamat-dihapus":
        alamat.hapus(AKUN_A)
    else:
        auth.hapus_akun_orang_tua(AKUN_A)


@pytest.mark.parametrize("terkirim", [False, True], ids=["antre", "terkirim"])
@pytest.mark.parametrize("kejadian", [
    "sandi-diganti", "sesi-dicabut", "ganti-alamat", "ganti-alamat-lalu-konfirmasi", "ganti-lalu-kembali",
    "berhenti", "berhenti-lalu-aktif-lagi", "alamat-dihapus", "akun-dihapus"])
def test_token_mati_sesudah_keadaan_berubah(keluarga, kejadian, terkirim):
    token = _minta()
    if terkirim:
        kirim.putaran(KINI, transport=TransportPalsu(), sumber_momen=lambda _k: ())
    assert sandi.periksa(token, KINI)
    _ubah_keadaan(kejadian)
    assert not sandi.periksa(token, waktu(menit=4))
    assert not sandi.ganti(token, SANDI_BARU, waktu(menit=4)) and not _masuk(SANDI_BARU)


def test_ganti_sekali_pakai_tanpa_jejak_admin(keluarga):
    token = _minta()
    assert sandi.ganti(token, SANDI_BARU, waktu(menit=1)) is True
    assert _masuk(SANDI_BARU).revisi_auth == 2 and not _masuk(SANDI_LAMA)
    assert sandi.ganti(token, "sandi-ketiga-sintetis", waktu(menit=2)) is False
    assert not sandi.periksa(token, waktu(menit=2)) and _masuk(SANDI_BARU)
    with database.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM ortu_jejak").fetchone()[0] == 0
        assert ortu.nomor_terbukti(kon, AKUN_A) is False


def test_dua_ganti_serempak_hanya_satu_berhasil(keluarga):
    token = _minta()
    mulai, hasil = threading.Barrier(4), []

    def jalan(n):
        mulai.wait()
        hasil.append(sandi.ganti(token, "sandi-serempak-%d" % n, waktu(menit=1)))

    benang = [threading.Thread(target=jalan, args=(n,)) for n in range(4)]
    for t in benang:
        t.start()
    for t in benang:
        t.join(20)
    assert sorted(hasil) == [False, False, False, True]
    assert auth.revisi_auth(auth.cari_akun_id(AKUN_A, auth.PERAN_ORANG_TUA)) == 2


def test_periksa_tidak_mengubah_byte_db(keluarga):
    token = _minta()
    sebelum = keluarga.db.read_bytes()
    assert sandi.periksa(token, KINI) and not sandi.periksa("a" * 64, KINI)
    assert keluarga.db.read_bytes() == sebelum


def test_log_tanpa_token_nomor_alamat_atau_id(keluarga, caplog):
    with caplog.at_level(logging.DEBUG):
        token = _minta()
        kirim.putaran(KINI, transport=TransportPalsu(), sumber_momen=lambda _k: ())
        sandi.periksa(token, KINI)
        sandi.ganti(token, SANDI_BARU, waktu(menit=1))
    assert caplog.text
    for rahasia in (token, WA_A, WA_A[2:], SUREL_A, AKUN_A, SANDI_BARU):
        assert rahasia not in caplog.text


# ── Antrean kirim ───────────────────────────────────────────────────────


def _putaran(kini=KINI, transport=None):
    transport = transport or TransportPalsu()
    hasil = kirim.putaran(kini, transport=transport, sumber_momen=lambda _k: ())
    return hasil, transport


def _muatan(transport, ke=0):
    return json.loads(transport.panggilan[ke]["badan"])


def test_tautan_terkirim_lalu_token_dibuang(keluarga):
    token = _minta()
    hasil, transport = _putaran()
    assert hasil.terkirim == 1 and _muatan(transport)["to"] == [SUREL_A]
    assert _muatan(transport)["subject"] == "Ganti sandi akun Jagomat"
    assert "https://jagomat.id/surel/sandi/" + token in _muatan(transport)["text"]
    assert [(d, s) for _k, d, s in _data_sandi()] == [({"rev": 1}, "terkirim")]
    _token_hilang(keluarga, token)
    assert sandi.periksa(token, waktu(menit=30))


def test_coba_ulang_memakai_token_dan_kunci_idempotensi_sama(keluarga):
    token = _minta()
    _hasil, putus = _putaran(transport=TransportPalsu(galat=TimeoutError("waktu habis")))
    assert _data_sandi()[0][1:] == ({"rev": 1, "token": token}, "antre")
    _hasil, lancar = _putaran(waktu(menit=10))
    assert lancar.panggilan[0]["headers"]["Idempotency-Key"] == putus.panggilan[0]["headers"]["Idempotency-Key"]
    assert lancar.panggilan[0]["badan"] == putus.panggilan[0]["badan"]
    _token_hilang(keluarga, token)


def test_gagal_permanen_membuang_token(keluarga):
    token = _minta()
    hasil, _t = _putaran(transport=TransportPalsu(kode=422, badan=b""))
    assert hasil.gagal == 1 and _data_sandi()[0][1:] == ({"rev": 1}, "gagal")
    _token_hilang(keluarga, token)


def test_kedaluwarsa_di_antrean_tidak_dikirim_dan_token_dibuang(keluarga):
    token = _minta()
    hasil, transport = _putaran(waktu(menit=60))
    assert transport.panggilan == [] and _data_sandi()[0][1:] == ({"rev": 1}, "gagal")
    _token_hilang(keluarga, token)


def test_percobaan_ulang_yang_lewat_masa_berlaku_dihentikan(keluarga):
    token = _minta()
    _putaran(transport=TransportPalsu(kode=500, badan=b""))
    _putaran(waktu(menit=10), TransportPalsu(kode=500, badan=b""))  # berikutnya baru 1 jam lagi
    _hasil, transport = _putaran(waktu(menit=60))
    assert transport.panggilan == [] and _data_sandi()[0][2] == "gagal"
    _token_hilang(keluarga, token)


def test_kedaluwarsa_saat_jatah_habis_tetap_membuang_token(keluarga, monkeypatch):
    monkeypatch.setattr(batas, "sandi", lambda: 0)
    token = _minta()
    _hasil, transport = _putaran(waktu(menit=1))
    assert transport.panggilan == [] and _data_sandi()[0][2] == "antre"
    _putaran(waktu(menit=61))
    assert _data_sandi()[0][2] == "gagal"
    _token_hilang(keluarga, token)


@pytest.mark.parametrize("kejadian", ["berhenti", "ganti-alamat"])
def test_berhenti_atau_ganti_alamat_tidak_dikirimi_dan_token_dibuang(keluarga, kejadian):
    token = _minta()
    _ubah_keadaan(kejadian)
    _hasil, transport = _putaran(waktu(menit=2))
    assert all(_muatan(transport, i)["subject"] != "Ganti sandi akun Jagomat" for i in range(len(transport.panggilan)))
    assert _data_sandi()[0][2] == "batal"
    _token_hilang(keluarga, token)


def test_baris_antre_ke_alamat_menunggu_tidak_dikirim(keluarga):
    """Balapan: baris lolos pembatalan antrean, tetapi alamatnya sudah tidak aktif saat diperiksa sebelum kirim."""
    token = _minta()
    with dasar.buka_tulis() as kon:
        kon.execute("UPDATE alamat SET status = 'menunggu'")
    _hasil, transport = _putaran()
    assert transport.panggilan == [] and _data_sandi()[0][2] == "batal"
    _token_hilang(keluarga, token)


def test_sandi_didahulukan_lalu_konfirmasi_lalu_kabar(keluarga, monkeypatch):
    from types import MappingProxyType
    daftar_alamat(AKUN_C, "c@contoh.test", kini=waktu(menit=-5))
    momen = dasar.Momen("tagihan:kelas:kor_1", "tagihan", "kelas", 7, waktu(menit=-10), MappingProxyType({}))
    _minta()
    transport = TransportPalsu()
    kirim.putaran(KINI, transport=transport, sumber_momen=lambda _k: [(AKUN_A, momen)], masih_wali=lambda *_a: True)
    assert [_muatan(transport, i)["subject"] for i in range(3)] == [
        "Ganti sandi akun Jagomat", "Konfirmasi email Jagomat", "Tagihan Jagomat belum dibayar"]


def test_jatah_sandi_terpisah_dari_konfirmasi(lingkungan, monkeypatch):
    monkeypatch.setenv(batas.ENV_BATAS, "6")  # sandi 2, konfirmasi 2
    for n in range(3):
        daftarkan_ortu(akun_ke(n), "62812000001%02d" % n)
        aktifkan(akun_ke(n), "s%d@contoh.test" % n, kini=waktu(hari=-1))
        assert sandi.minta("62812000001%02d" % n, KINI)
    for n in range(3):
        daftar_alamat(akun_ke(100 + n), "k%d@contoh.test" % n)
    hasil, transport = _putaran()
    subjek = [_muatan(transport, i)["subject"] for i in range(hasil.terkirim)]
    assert subjek == ["Ganti sandi akun Jagomat"] * 2 + ["Konfirmasi email Jagomat"] * 2
    assert kiriman("jenis", "status").count(("sandi", "antre")) == 1


def test_repr_klaim_tanpa_token():
    klaim = kirim._Klaim("sandi:x", AKUN_A, "sandi", "", '{"token":"rahasia-sintetis"}', "s", None, KINI, 1)
    assert "rahasia-sintetis" not in repr(klaim) and AKUN_A not in repr(klaim)


def test_alamat_diganti_dan_dikonfirmasi_pada_detik_yang_sama_tetap_mematikan_tautan(keluarga):
    """`aktif_pada` berketelitian detik, jadi sidik alamat yang harus menahan kasus ini."""
    token = _minta()
    alamat.simpan(AKUN_A, SUREL_B, KINI)
    assert alamat.konfirmasi(alamat.ambil(AKUN_A).token_konfirmasi, KINI)
    assert not sandi.periksa(token, KINI)
    assert not sandi.ganti(token, SANDI_BARU, KINI) and not _masuk(SANDI_BARU)


@pytest.mark.parametrize("menit, boleh", [(59, True), (60, False)])
def test_cek_sebelum_kirim_menolak_tautan_lewat_masa(keluarga, menit, boleh):
    """Lapis kedua di bawah `_bereskan`: dibaca tepat sebelum email berangkat."""
    klaim = kirim._Klaim("sandi:x", AKUN_A, "sandi", "", "{}", alamat.sidik(SUREL_A), None, dasar.ke_baku(KINI), 1)
    assert kirim._boleh(alamat.ambil(AKUN_A), klaim, dasar.ke_baku(waktu(menit=menit))) is boleh


def test_koneksi_tulis_menimpa_data_yang_dibuang(keluarga):
    """Tanpa `secure_delete`, token yang sudah dibuang bisa tertinggal di halaman bebas berkas DB."""
    with dasar.buka_tulis() as kon:
        assert kon.execute("PRAGMA secure_delete").fetchone()[0] == 1

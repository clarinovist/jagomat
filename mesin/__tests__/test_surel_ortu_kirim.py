"""Satu putaran kirim: siapa yang boleh menerima, sekali saja, coba ulang, batas, latar, dan log."""
import json
import logging
import threading
from types import MappingProxyType

import pytest

import surel_ortu_alamat as alamat
import surel_ortu_batas as batas
import surel_ortu_dasar as dasar
import surel_ortu_kirim as kirim
from surel_ortu_dasar import Momen
from surel_ortu_kit import (AKUN_A, AKUN_B, KINI, SUREL_A, SUREL_B, TransportPalsu, aktifkan,  # noqa: F401
                            akun_ke, baca_semua, daftar_alamat, isolasi_surel, kiriman, lingkungan, waktu)


def momen(kunci="tagihan:kelas:kor_1", jenis="tagihan", produk="kelas", pada=None, **data):
    return Momen(kunci, jenis, produk, 7, pada or waktu(menit=-10), MappingProxyType(data))


def sumber(*pasangan):
    return lambda _kini: pasangan


def wali_cocok(_id_akun, _siswa_id):
    return True


def putaran(kini=KINI, *, transport=None, momen_=(), masih_wali=wali_cocok, **opsi):
    return kirim.putaran(kini, transport=transport or TransportPalsu(), sumber_momen=sumber(*momen_),
                         masih_wali=masih_wali, **opsi)


def aktif_sejak_kemarin(id_akun=AKUN_A, surel=SUREL_A):
    return aktifkan(id_akun, surel, kini=waktu(hari=-1))


def muatan(transport, ke=0):
    return json.loads(transport.panggilan[ke]["badan"])


def kunci_idempotensi(transport, ke=0):
    return transport.panggilan[ke]["headers"]["Idempotency-Key"]


# ── Invariant 1: gagal tertutup tanpa kunci ─────────────────────────────


@pytest.mark.parametrize("kunci", [None, "", "   "])
def test_tanpa_kunci_api_nol_antrean_dan_nol_kiriman(lingkungan, monkeypatch, kunci):
    aktif_sejak_kemarin()
    daftar_alamat(AKUN_B, SUREL_B)
    if kunci is None:
        monkeypatch.delenv("RESEND_API_KEY")
    else:
        monkeypatch.setenv("RESEND_API_KEY", kunci)
    transport = TransportPalsu()
    hasil = putaran(transport=transport, momen_=[(AKUN_A, momen())])
    assert transport.panggilan == [] and (hasil.diantrekan, hasil.terkirim) == (0, 0)
    assert kiriman("jenis", "status") == [("konfirmasi", "antre")]


def test_tanpa_berkas_db_tidak_membuat_apa_pun(lingkungan):
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_A, momen())])
    assert transport.panggilan == [] and not lingkungan.db.exists()


# ── Invariant 2: hanya alamat aktif ─────────────────────────────────────


def test_alamat_menunggu_hanya_menerima_konfirmasi(lingkungan):
    baris = daftar_alamat()
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_A, momen(pada=KINI))])
    assert [muatan(transport, i)["subject"] for i in range(len(transport.panggilan))] == ["Konfirmasi email Jagomat"]
    assert muatan(transport)["to"] == [SUREL_A]
    assert "/surel/konfirmasi/" + baris.token_konfirmasi in muatan(transport)["text"]


def test_alamat_berhenti_tidak_menerima_apa_pun(lingkungan):
    baris = daftar_alamat()
    alamat.berhenti(baris.token_berhenti, KINI)
    transport = TransportPalsu()
    putaran(waktu(menit=1), transport=transport, momen_=[(AKUN_A, momen(pada=KINI))])
    assert transport.panggilan == []


def test_alamat_aktif_menerima_kabar_sekali(lingkungan):
    baris = aktif_sejak_kemarin()
    transport = TransportPalsu()
    hasil = putaran(transport=transport, momen_=[(AKUN_A, momen())])
    assert (hasil.diantrekan, hasil.terkirim) == (1, 1)
    assert muatan(transport)["subject"] == "Tagihan Jagomat belum dibayar"
    assert "/surel/berhenti/" + baris.token_berhenti in muatan(transport)["text"]
    assert kiriman("status", "percobaan", "selesai") == [("terkirim", 1, KINI)]


def test_akun_tanpa_alamat_dilewati(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_B, momen())])
    assert transport.panggilan == []


@pytest.mark.parametrize("keadaan", ["menunggu", "berhenti"])
def test_momen_akun_tidak_aktif_tidak_diantrekan_walau_ada_akun_aktif_lain(lingkungan, keadaan):
    baris = daftar_alamat()
    if keadaan == "berhenti":
        alamat.berhenti(baris.token_berhenti, KINI)
    aktif_sejak_kemarin(AKUN_B, SUREL_B)
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_A, momen(pada=KINI)), (AKUN_B, momen("tagihan:kelas:kor_2"))])
    assert [b for b in kiriman("id_akun", "jenis") if b[1] == "tagihan"] == [(AKUN_B, "tagihan")]


# ── Invariant 5: sekali saja, hanya momen segar ─────────────────────────


def test_momen_yang_sama_tidak_dikirim_dua_kali(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    for menit in (0, 1, 2):
        putaran(waktu(menit=menit), transport=transport, momen_=[(AKUN_A, momen())])
    assert len(transport.panggilan) == 1


@pytest.mark.parametrize("pada", [
    "2026-12-19T02:59:59",  # sebelum aktif_pada
    "2026-12-18T02:59:59",  # lebih tua dari 2 hari
    "2026-12-20T03:00:01",  # masa depan
])
def test_momen_di_luar_jendela_tidak_diantrekan(lingkungan, pada):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    assert putaran(transport=transport, momen_=[(AKUN_A, momen(pada=pada))]).diantrekan == 0
    assert transport.panggilan == []


def test_momen_lebih_tua_dari_dua_hari_ditolak_walau_alamat_lama_aktif(lingkungan):
    aktifkan(kini=waktu(hari=-30))
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_A, momen(pada=waktu(hari=-2, menit=-1)))])
    assert transport.panggilan == []
    putaran(transport=transport, momen_=[(AKUN_A, momen(pada=waktu(hari=-2, menit=1)))])
    assert len(transport.panggilan) == 1


def test_timeout_lalu_sukses_memakai_idempotency_key_sama(lingkungan):
    aktif_sejak_kemarin()
    putus = TransportPalsu(galat=TimeoutError("waktu habis"))
    putaran(transport=putus, momen_=[(AKUN_A, momen())])
    assert kiriman("status", "percobaan", "berikut") == [("antre", 1, waktu(menit=10))]
    lancar = TransportPalsu()
    putaran(waktu(menit=9), transport=lancar, momen_=[(AKUN_A, momen())])
    assert lancar.panggilan == []
    putaran(waktu(menit=10), transport=lancar, momen_=[(AKUN_A, momen())])
    assert kunci_idempotensi(lancar) == kunci_idempotensi(putus)
    assert kiriman("status", "percobaan") == [("terkirim", 2)]


def test_idempotency_key_tanpa_id_mentah(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    putaran(transport=transport, momen_=[(AKUN_A, momen())])
    kunci = kunci_idempotensi(transport)
    assert len(kunci) == 64 and "kor_1" not in kunci and AKUN_A not in kunci


@pytest.mark.parametrize("kode", [429, 500, 503])
def test_galat_sementara_diantrekan_lagi_berjeda(lingkungan, kode):
    aktif_sejak_kemarin()
    transport = TransportPalsu(kode=kode, badan=b"")
    saat = KINI
    for jeda, percobaan in (({"menit": 10}, 1), ({"jam": 1}, 2), ({"jam": 6}, 3)):
        putaran(saat, transport=transport, momen_=[(AKUN_A, momen())])
        berikut = dasar.geser(saat, **jeda)
        assert kiriman("status", "percobaan", "berikut") == [("antre", percobaan, berikut)]
        saat = berikut
    putaran(saat, transport=transport, momen_=[(AKUN_A, momen())])
    assert kiriman("status", "percobaan") == [("gagal", 4)] and len(transport.panggilan) == 4


@pytest.mark.parametrize("kode", [400, 401, 403, 422])
def test_kode_4xx_lain_langsung_gagal(lingkungan, kode):
    aktif_sejak_kemarin()
    transport = TransportPalsu(kode=kode, badan=b"")
    assert putaran(transport=transport, momen_=[(AKUN_A, momen())]).gagal == 1
    putaran(waktu(jam=1), transport=transport, momen_=[(AKUN_A, momen())])
    assert kiriman("status") == [("gagal",)] and len(transport.panggilan) == 1


def test_antrean_lebih_dari_72_jam_digugurkan(lingkungan):
    aktif_sejak_kemarin()
    monkey = TransportPalsu()
    with dasar.buka_tulis() as kon:
        kon.execute("INSERT INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, siswa_id, "
                    "status, berikut, dibuat) VALUES ('tagihan:x', ?, 'tagihan', 'kelas', '{}', ?, ?, 7, 'antre', ?, ?)",
                    (AKUN_A, alamat.sidik(SUREL_A), alamat.sidik(SUREL_A), KINI, KINI))
    putaran(waktu(jam=72, menit=1), transport=monkey)
    assert monkey.panggilan == [] and kiriman("status") == [("gagal",)]


def test_kabar_tertunda_kuota_tidak_hilang_di_hari_yang_sama(lingkungan, monkeypatch):
    monkeypatch.setattr(batas, "harian", lambda: 1)
    pasangan = _banyak_akun(3)
    transport = TransportPalsu()
    for jam in (0, 25, 50):
        putaran(waktu(jam=jam), transport=transport, momen_=pasangan)
    assert len(transport.panggilan) == 3 and kiriman("status") == [("terkirim",)] * 3


def test_konfirmasi_yang_tokennya_kedaluwarsa_batal(lingkungan, monkeypatch):
    monkeypatch.setattr(alamat, "KONFIRMASI_HARI", 0)
    daftar_alamat()
    transport = TransportPalsu()
    putaran(waktu(menit=1), transport=transport)
    assert transport.panggilan == [] and kiriman("status") == [("batal",)]


@pytest.mark.parametrize("ubah", [
    lambda baris: alamat.berhenti(baris.token_berhenti, KINI),
    lambda _baris: alamat.simpan(AKUN_A, SUREL_B, KINI),
])
def test_berhenti_atau_ganti_alamat_setelah_diantrekan_batal(lingkungan, monkeypatch, ubah):
    baris = aktif_sejak_kemarin()
    monkeypatch.setattr(kirim, "BATAS_PER_PUTARAN", 0)
    putaran(momen_=[(AKUN_A, momen())])
    ubah(baris)
    monkeypatch.setattr(kirim, "BATAS_PER_PUTARAN", 5)
    transport = TransportPalsu()
    putaran(waktu(menit=1), transport=transport)
    assert all(muatan(transport, i)["subject"] == "Konfirmasi email Jagomat" for i in range(len(transport.panggilan)))
    assert kiriman("jenis", "status")[0] == ("tagihan", "batal")


def test_status_dibaca_ulang_tepat_sebelum_kirim(lingkungan):
    """Baris antre yang tidak ikut dibatalkan (balapan) tetap tidak boleh terkirim ke alamat yang bukan aktif."""
    aktif_sejak_kemarin()
    with dasar.buka_tulis() as kon:
        kon.execute("UPDATE alamat SET status = 'berhenti'")
        kon.execute("INSERT INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, siswa_id, "
                    "status, berikut, dibuat) VALUES ('tagihan:x', ?, 'tagihan', 'kelas', '{}', ?, ?, 7, 'antre', ?, ?)",
                    (AKUN_A, alamat.sidik(SUREL_A), alamat.sidik(SUREL_A), KINI, KINI))
    transport = TransportPalsu()
    putaran(transport=transport)
    assert transport.panggilan == [] and kiriman("status") == [("batal",)]


def test_dua_putaran_bersamaan_tidak_mengirim_ganda(lingkungan):
    for n in range(4):
        aktifkan(akun_ke(n), "a%d@contoh.test" % n, kini=waktu(hari=-1))
    pasangan = [(akun_ke(n), momen("tagihan:kelas:%d" % n)) for n in range(4)]
    transport = TransportPalsu()
    mulai = threading.Barrier(2)

    def jalan():
        mulai.wait()
        kirim.putaran(KINI, transport=transport, sumber_momen=sumber(*pasangan), masih_wali=wali_cocok)

    benang = [threading.Thread(target=jalan) for _ in range(2)]
    for t in benang:
        t.start()
    for t in benang:
        t.join(20)
    kunci = [p["headers"]["Idempotency-Key"] for p in transport.panggilan]
    assert len(kunci) == 4 and len(set(kunci)) == 4


def test_putaran_kedua_di_tengah_pengiriman_tidak_mengambil_baris_yang_sama(lingkungan):
    aktif_sejak_kemarin()
    dalam = TransportPalsu()

    def transport(url, headers, badan, timeout):
        putaran(transport=dalam, momen_=[(AKUN_A, momen())])  # tidak ada transaksi terbuka saat kirim
        return 200, b'{"id":"email_tes_2"}'

    assert putaran(transport=transport, momen_=[(AKUN_A, momen())]).terkirim == 1
    assert dalam.panggilan == []


# ── Batas kirim ─────────────────────────────────────────────────────────


def _banyak_akun(jumlah):
    for n in range(jumlah):
        aktifkan(akun_ke(n), "a%d@contoh.test" % n, kini=waktu(hari=-1))
    return [(akun_ke(n), momen("tagihan:kelas:%d" % n)) for n in range(jumlah)]


def test_maksimal_lima_per_putaran(lingkungan):
    pasangan = _banyak_akun(7)
    transport = TransportPalsu()
    assert putaran(transport=transport, momen_=pasangan).terkirim == 5
    assert putaran(waktu(menit=1), transport=transport, momen_=pasangan).terkirim == 2


def test_maksimal_harian_bergulir_24_jam(lingkungan, monkeypatch):
    monkeypatch.setattr(batas, "harian", lambda: 3)
    pasangan = _banyak_akun(5)
    transport = TransportPalsu()
    assert putaran(transport=transport, momen_=pasangan).terkirim == 3
    assert putaran(waktu(jam=23), transport=transport, momen_=pasangan).terkirim == 0
    assert putaran(waktu(jam=24, menit=1), transport=transport, momen_=pasangan).terkirim == 2
    assert [b[0] for b in kiriman("status")] == ["terkirim"] * 5


def _antre_konfirmasi_banyak(jumlah):
    for n in range(jumlah):
        daftar_alamat(akun_ke(100 + n), "k%d@contoh.test" % n)


def test_kuota_konfirmasi_harian_tidak_menahan_kabar(lingkungan, monkeypatch):
    assert batas.konfirmasi() == 30 < batas.harian()
    monkeypatch.setattr(batas, "konfirmasi", lambda: 2)
    pasangan = _banyak_akun(1)
    _antre_konfirmasi_banyak(3)
    transport = TransportPalsu()
    assert putaran(transport=transport, momen_=pasangan).terkirim == 3
    subjek = [muatan(transport, i)["subject"] for i in range(3)]
    assert subjek == ["Konfirmasi email Jagomat"] * 2 + ["Tagihan Jagomat belum dibayar"]
    assert sorted(kiriman("jenis", "status")).count(("konfirmasi", "antre")) == 1
    assert putaran(waktu(jam=23), transport=transport, momen_=pasangan).terkirim == 0
    assert putaran(waktu(jam=24, menit=1), transport=transport, momen_=pasangan).terkirim == 1


# ── Wali diperiksa tepat sebelum kirim ──────────────────────────────────


def test_kabar_anak_yang_walinya_berubah_batal(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    ditanya = []

    def bukan_wali(id_akun, siswa_id):
        ditanya.append((id_akun, siswa_id))
        return False

    putaran(transport=transport, momen_=[(AKUN_A, momen())], masih_wali=bukan_wali)
    assert transport.panggilan == [] and kiriman("status", "siswa_id") == [("batal", 7)]
    assert ditanya == [(AKUN_A, 7)]


def test_wali_tidak_terbaca_tidak_mengirim_dan_tetap_antre(lingkungan, caplog):
    aktif_sejak_kemarin()
    transport = TransportPalsu()

    def rusak(_id_akun, _siswa_id):
        raise OSError("rahasia " + SUREL_A)

    with caplog.at_level(logging.WARNING):
        putaran(transport=transport, momen_=[(AKUN_A, momen())], masih_wali=rusak)
    assert transport.panggilan == [] and kiriman("status", "percobaan") == [("antre", 0)]
    assert SUREL_A not in caplog.text
    putaran(waktu(menit=10), transport=transport, momen_=[(AKUN_A, momen())])
    assert len(transport.panggilan) == 1


@pytest.mark.parametrize("sambutan, subjek, ada_tka", [
    (None, "Konfirmasi email Jagomat", False),
    ({"baru": 1}, "Akun Jagomat sudah jadi, konfirmasi email ini", False),
    ({"baru": 1, "tka": 1}, "Akun Jagomat sudah jadi, konfirmasi email ini", True),
])
def test_konfirmasi_pendaftaran_memakai_teks_sambutan(lingkungan, sambutan, subjek, ada_tka):
    alamat.simpan(AKUN_A, SUREL_A, KINI, sambutan=sambutan)
    transport = TransportPalsu()
    putaran(transport=transport)
    assert len(transport.panggilan) == 1 and muatan(transport)["subject"] == subjek
    assert ("/tka/bahan" in muatan(transport)["text"]) is ada_tka


def test_konfirmasi_tidak_bergantung_pada_wali(lingkungan):
    daftar_alamat()
    transport = TransportPalsu()

    def tidak_boleh(_id_akun, _siswa_id):
        raise AssertionError("konfirmasi tidak punya anak")

    putaran(transport=transport, masih_wali=tidak_boleh)
    assert len(transport.panggilan) == 1 and kiriman("siswa_id") == [(None,)]


@pytest.mark.parametrize("keadaan, harap", [("wali", 1), ("dicabut", 0), ("db_hilang", 0)])
def test_pembaca_wali_bawaan_membaca_db_belajar(lingkungan, keadaan, harap):
    import akun_ortu_store as ortu
    import database

    aktif_sejak_kemarin()
    if keadaan != "db_hilang":
        database.siapkan(database.BAWAAN)
        with database.buka() as kon:
            siswa_id = database.tambah_siswa(kon, "Anak Sintetis", "P4", pemilik="guru")
            ortu.daftarkan_login(kon, AKUN_A, "6281200000001", 1800000000)
            ortu.sambungkan(kon, AKUN_A, siswa_id, AKUN_B, "uji sintetis", 1800000000)
            if keadaan == "dicabut":
                ortu.cabut(kon, AKUN_A, siswa_id, AKUN_B, "uji sintetis", 1800000001)
    else:
        siswa_id = 1
    transport = TransportPalsu()
    kabar = Momen("tagihan:kelas:kor_1", "tagihan", "kelas", siswa_id, waktu(menit=-10), MappingProxyType({}))
    kirim.putaran(KINI, transport=transport, sumber_momen=sumber((AKUN_A, kabar)))
    assert len(transport.panggilan) == harap
    assert not (keadaan == "db_hilang" and database.BAWAAN.exists())


def test_konfirmasi_diutamakan(lingkungan, monkeypatch):
    pasangan = _banyak_akun(2)
    daftar_alamat(AKUN_B, SUREL_B, kini=waktu(menit=-1))
    monkeypatch.setattr(kirim, "BATAS_PER_PUTARAN", 1)
    transport = TransportPalsu()
    putaran(transport=transport, momen_=pasangan)
    assert muatan(transport)["subject"] == "Konfirmasi email Jagomat"


def test_batas_dari_env_dibaca_tiap_putaran(lingkungan, monkeypatch):
    pasangan = _banyak_akun(3)
    transport = TransportPalsu()
    monkeypatch.setenv(batas.ENV_BATAS, "1")
    assert putaran(transport=transport, momen_=pasangan).terkirim == 1
    monkeypatch.setenv(batas.ENV_BATAS, "3")
    assert putaran(waktu(menit=1), transport=transport, momen_=pasangan).terkirim == 2


def test_baris_selesai_dibuang_setelah_60_hari_tanpa_kirim_ulang(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    lama = momen()
    putaran(transport=transport, momen_=[(AKUN_A, lama)])
    putaran(waktu(hari=59), transport=transport, momen_=[(AKUN_A, lama)])
    assert len(kiriman("kunci")) == 1
    putaran(waktu(hari=61), transport=transport, momen_=[(AKUN_A, lama)])
    assert kiriman("kunci") == [] and len(transport.panggilan) == 1


# ── Sapuan, galat, latar, dan log ───────────────────────────────────────


def test_sapuan_tetap_jalan_tanpa_kunci_api(lingkungan, monkeypatch):
    daftar_alamat(kini=waktu(hari=-400))
    (lingkungan.tmp / "sandi.json").write_text(json.dumps({"akun": [
        {"pengguna": "ortu_x", "peran": "orang_tua", "id_akun": AKUN_A, "garam": "00", "kunci": "00",
         "iterasi": 1000, "revisi_auth": 1}]}))
    monkeypatch.delenv("RESEND_API_KEY")
    putaran(transport=TransportPalsu())
    assert baca_semua("SELECT 1 FROM alamat") == []


def test_sapuan_gagal_tidak_menghentikan_kirim(lingkungan):
    daftar_alamat()  # sandi.json tidak ada: sapuan menolak
    transport = TransportPalsu()
    assert putaran(transport=transport).terkirim == 1


def test_sumber_momen_rusak_tidak_menggagalkan_putaran(lingkungan, caplog):
    daftar_alamat()

    def rusak(_kini):
        raise ValueError("isi rahasia " + SUREL_A)

    transport = TransportPalsu()
    aktifkan(AKUN_B, SUREL_B)
    with caplog.at_level(logging.WARNING):
        kirim.putaran(KINI, transport=transport, sumber_momen=rusak)
    assert len(transport.panggilan) == 1 and SUREL_A not in caplog.text


def test_db_rusak_tidak_melempar(lingkungan, caplog):
    lingkungan.db.write_bytes(b"bukan sqlite sama sekali" * 8)
    with caplog.at_level(logging.WARNING):
        hasil = putaran()
    assert hasil.terkirim == 0 and "GalatSurelOrtu" in caplog.text


def test_log_tanpa_alamat_dan_token(lingkungan, caplog):
    baris = daftar_alamat()
    aktif = aktif_sejak_kemarin(AKUN_B, SUREL_B)
    with caplog.at_level(logging.DEBUG):
        putaran(transport=TransportPalsu(kode=422, badan=b'{"message":"' + SUREL_A.encode() + b'"}'),
                momen_=[(AKUN_B, momen())])
        putaran(waktu(menit=1), transport=TransportPalsu(galat=OSError("gagal " + SUREL_A)),
                momen_=[(AKUN_B, momen("tagihan:kelas:2"))])
    for rahasia in (SUREL_A, SUREL_B, baris.token_konfirmasi, baris.token_berhenti, aktif.token_berhenti):
        assert rahasia not in caplog.text


def test_jalankan_latar_satu_putaran_saja(lingkungan, monkeypatch):
    tahan, mulai = threading.Event(), threading.Event()
    jalan = []

    def putaran_lambat(kini):
        jalan.append(kini)
        mulai.set()
        tahan.wait(10)

    monkeypatch.setattr(kirim, "putaran", putaran_lambat)
    assert kirim.jalankan_latar(KINI) is True
    assert mulai.wait(10)
    assert kirim.jalankan_latar(KINI) is False
    tahan.set()
    kirim._benang.join(10)
    assert jalan == [KINI] and kirim.jalankan_latar(KINI) is True
    kirim._benang.join(10)


def test_jalankan_latar_menelan_galat_dan_hanya_mencatat_jenisnya(lingkungan, monkeypatch, caplog):
    def meledak(_kini):
        raise RuntimeError("rahasia " + SUREL_A)

    monkeypatch.setattr(kirim, "putaran", meledak)
    with caplog.at_level(logging.WARNING):
        assert kirim.jalankan_latar() is True
        kirim._benang.join(10)
    assert "RuntimeError" in caplog.text and SUREL_A not in caplog.text
    assert kirim.jalankan_latar() is True
    kirim._benang.join(10)


def test_kabar_berdata_rusak_gagal_tanpa_dikirim(lingkungan):
    aktif_sejak_kemarin()
    transport = TransportPalsu()
    hasil = putaran(transport=transport, momen_=[(AKUN_A, momen("habis:kelas:1", "habis"))])
    assert hasil.gagal == 1 and transport.panggilan == [] and kiriman("status") == [("gagal",)]

"""Lupa sandi lewat server nyata: alur penuh, pendaftar palsu vs reset admin (S2), dan halaman /lupa-sandi.

Data sintetis; kunci Resend sintetis, pengiriman latar dimatikan, dan putaran kirim memakai transport palsu.
"""
from __future__ import annotations

import json
import re
import time

import pytest

import admin_ortu_http
import auth
import database
import surel_ortu_alamat as alamat
import surel_ortu_dasar as dasar
import surel_ortu_kirim
import surel_resend
from admin_ortu_kit import SANDI_ADMIN, aksi, jejak, masuk, minta, sambung, token_dari
from akun_ortu_kit import SANDI, WA
from surel_kit import KUNCI_SINTETIS, LarangJaringan, TransportPalsu
from surel_ortu_kit import baca_semua, keadaan_db, kiriman
from test_surel_ortu_sambungan import (SUREL, _daftar, _form, _simpan_aktif, _token_konfirmasi,  # noqa: F401
                                       keluarga, mulai_token, uji)

SANDI_BARU = "sandi-baru-sintetis"


@pytest.fixture(autouse=True)
def email_terpasang(monkeypatch):
    """Transport nyata dipalang (bukan `urlopen`, yang dipakai klien tes) dan pengiriman latar hanya dihitung."""
    def larang(*_a, **_k):
        raise LarangJaringan("tes surel dilarang membuka jaringan")

    monkeypatch.setattr(surel_resend, "_transport_bawaan", larang)
    monkeypatch.setenv("RESEND_API_KEY", KUNCI_SINTETIS)
    latar = []
    monkeypatch.setattr(surel_ortu_kirim, "jalankan_latar", lambda *_a: latar.append(1))
    return latar


def _id_ortu() -> str:
    (id_akun,) = [a["id_akun"] for a in auth.muat_akun() if a.get("peran") == auth.PERAN_ORANG_TUA]
    return id_akun


def _anak(uji) -> int:
    with uji.buka() as kon:
        return kon.execute("SELECT siswa_id FROM wali_anak WHERE dicabut IS NULL").fetchone()[0]


def _minta_tautan(uji):
    return minta(uji, "/surel/lupa-sandi", data={"wa": WA}, header={"Origin": "null"})


def _tautan_dari_email() -> str:
    """Jalankan satu putaran kirim dan ambil jalur ganti sandi dari email yang terkirim."""
    transport = TransportPalsu()
    surel_ortu_kirim.putaran(time.time(), transport=transport, sumber_momen=lambda _k: ())
    teks = [json.loads(p["badan"])["text"] for p in transport.panggilan]
    (jalur,) = re.findall(r"https://jagomat\.id(/surel/sandi/[0-9a-f]{64})", "\n".join(teks))
    return jalur


def _ganti(uji, jalur, sandi=SANDI_BARU):
    return minta(uji, jalur, data={"sandi_baru": sandi, "sandi_ulang": sandi}, header={"Origin": "null"})


def _bisa_masuk(uji, sandi) -> bool:
    return masuk(uji, WA, sandi) == (303, "/orang-tua")


# ── Alur penuh ──────────────────────────────────────────────────────────


def test_alur_penuh_dari_daftar_sampai_masuk_dengan_sandi_baru(uji, email_terpasang):
    assert _daftar(uji, _form(uji))[0] == 303
    assert minta(uji, "/surel/konfirmasi/" + _token_konfirmasi(), data={})[0] == 200
    sesi_lama = token_dari(WA_NAMA(), SANDI)
    assert minta(uji, "/orang-tua/pin", token=sesi_lama)[0] == 200
    kode, isi, _ = _minta_tautan(uji)
    assert kode == 200 and "Cek email Ayah/Bunda" in isi and email_terpasang == [1]
    jalur = _tautan_dari_email()
    sebelum = keadaan_db()
    kode, isi, tajuk = minta(uji, jalur)
    assert kode == 200 and 'name="sandi_ulang"' in isi and keadaan_db() == sebelum
    assert tajuk["Cache-Control"] == "no-store" and tajuk["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in tajuk["Content-Security-Policy"]
    assert "script-src 'sha256-" in tajuk["Content-Security-Policy"]
    kode, isi, tajuk = _ganti(uji, jalur)
    assert kode == 200 and "Sandi sudah diganti" in isi and "Set-Cookie" not in tajuk
    assert minta(uji, "/orang-tua/pin", token=sesi_lama)[2].get("Location") == "/masuk"
    assert _bisa_masuk(uji, SANDI_BARU) and not _bisa_masuk(uji, SANDI)
    assert _ganti(uji, jalur, "sandi-ketiga-sintetis")[0] == 404
    with uji.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM ortu_jejak WHERE aksi = 'reset_sandi'").fetchone()[0] == 0


def WA_NAMA() -> str:
    return auth.nama_akun_orang_tua(_id_ortu())


# ── Pendaftar palsu vs reset admin ──────────────────────────────────────


def _admin(uji) -> str:
    return token_dari("admin-sintetis", SANDI_ADMIN)


def _siap_setel_sandi(uji):
    """Pemanggil yang menyetel sandi akun yang masih tersambung."""
    admin, siswa_id = _admin(uji), _anak(uji)
    return lambda: aksi(uji, admin, siswa_id, "sandi")


def _siap_sambung(uji):
    """Anak dilepas dulu; menyambungkan lagi menyetel sandi karena nomornya belum terbukti."""
    admin, siswa_id = _admin(uji), _anak(uji)
    assert aksi(uji, admin, siswa_id, "lepas")[0] == 303
    return lambda: sambung(uji, admin, siswa_id, WA)


RESET = pytest.mark.parametrize("siapkan", [_siap_setel_sandi, _siap_sambung], ids=["setel-sandi", "sambung"])


@RESET
def test_reset_admin_mematikan_email_dan_tautan_pendaftar_palsu(uji, siapkan):
    """Penyerang mendaftar dengan nomor korban dan email sendiri yang terkonfirmasi."""
    assert _daftar(uji, _form(uji))[0] == 303
    assert minta(uji, "/surel/konfirmasi/" + _token_konfirmasi(), data={})[0] == 200
    assert _minta_tautan(uji)[0] == 200
    jalur = _tautan_dari_email()
    reset = siapkan(uji)
    sesi_penyerang = token_dari(WA_NAMA(), SANDI)
    kode, isi, _ = reset()
    assert kode == 200 and "Sandi baru" in isi
    assert keadaan_db() == ([], [])
    assert minta(uji, jalur)[0] == 404 and _ganti(uji, jalur, "sandi-penyerang-sintetis")[0] == 404
    assert _minta_tautan(uji)[0] == 200 and keadaan_db() == ([], [])
    assert not _bisa_masuk(uji, "sandi-penyerang-sintetis") and not _bisa_masuk(uji, SANDI)
    data = {"email": SUREL, "sandi": SANDI}
    assert minta(uji, "/orang-tua/email", token=sesi_penyerang, data=data)[2].get("Location") == "/masuk"
    assert keadaan_db() == ([], [])


def test_alamat_yang_tersimpan_selagi_admin_menyetel_sandi_ikut_terhapus(uji, monkeypatch):
    """Celah balapan: penyerang menyimpan alamat sesudah penghapusan pertama, sebelum sandi berubah."""
    assert _daftar(uji, _form(uji))[0] == 303
    reset, asli, terselip = _siap_setel_sandi(uji), auth.setel_sandi_orang_tua, []

    def selipkan(id_akun, *sisa, **opsi):
        alamat.simpan(id_akun, SUREL, time.time(), revisi=auth.revisi_auth(
            auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)))
        terselip.append(len(keadaan_db()[0]))
        return asli(id_akun, *sisa, **opsi)

    monkeypatch.setattr(auth, "setel_sandi_orang_tua", selipkan)
    assert reset()[0] == 200
    assert terselip == [1] and keadaan_db() == ([], [])


def test_permintaan_email_yang_didahului_reset_admin_tidak_tersimpan(uji, monkeypatch):
    """Sandi lama lolos pemeriksaan, lalu admin selesai menyetel sandi sebelum alamat ditulis."""
    assert _daftar(uji, _form(uji))[0] == 303
    reset, asli, sesi = _siap_setel_sandi(uji), alamat.simpan, token_dari(WA_NAMA(), SANDI)

    def didahului(*isi, **opsi):
        assert reset()[0] == 200
        return asli(*isi, **opsi)

    monkeypatch.setattr(alamat, "simpan", didahului)
    kode, _, kepala = minta(uji, "/orang-tua/email", token=sesi, data={"email": SUREL, "sandi": SANDI})
    assert kode == 303 and kepala.get("Location") == "/masuk"
    assert keadaan_db() == ([], [])


def test_form_daftar_yang_dikirim_ulang_saat_admin_menyetel_sandi_tidak_menyimpan_alamat(uji, monkeypatch):
    """Kirim ulang form lolos selama sandi lama berlaku; admin selesai menyetel sandi sebelum alamat ditulis."""
    form = _form(uji)
    assert _daftar(uji, form)[0] == 303
    reset, asli = _siap_setel_sandi(uji), alamat.simpan

    def didahului(*isi, **opsi):
        assert reset()[0] == 200
        return asli(*isi, **opsi)

    monkeypatch.setattr(alamat, "simpan", didahului)
    assert _daftar(uji, form)[0] == 409
    assert keadaan_db() == ([], [])


def test_konfirmasi_yang_masih_menunggu_tidak_bisa_dipakai_sesudah_reset_admin(uji):
    assert _daftar(uji, _form(uji))[0] == 303
    jalur_konfirmasi = "/surel/konfirmasi/" + _token_konfirmasi()
    assert _siap_setel_sandi(uji)()[0] == 200
    assert minta(uji, jalur_konfirmasi, data={})[0] == 404
    assert _minta_tautan(uji)[0] == 200
    assert keadaan_db() == ([], [])


@RESET
def test_gagal_menghapus_alamat_membatalkan_reset_admin(uji, monkeypatch, caplog, siapkan):
    assert _daftar(uji, _form(uji))[0] == 303
    _simpan_aktif(_id_ortu())

    def rusak(*_a, **_k):
        raise dasar.GalatSurelOrtu("rahasia-sintetis")

    reset = siapkan(uji)
    monkeypatch.setattr(alamat, "hapus", rusak)
    sebelum, sandi_lama = keadaan_db(), auth.BERKAS_SANDI.read_bytes()
    kode, isi, _ = reset()
    assert kode == 503 and admin_ortu_http.COPY_LAYANAN in isi and "rahasia" not in isi
    assert keadaan_db() == sebelum and auth.BERKAS_SANDI.read_bytes() == sandi_lama
    assert [b[1] for b in jejak(uji) if b[1] == "reset_sandi"] == []
    assert _bisa_masuk(uji, SANDI) and "GalatSurelOrtu" in caplog.text and "rahasia" not in caplog.text
    if siapkan is _siap_sambung:  # sambungan ikut digulung: anak tetap tidak tersambung
        with uji.buka() as kon:
            assert kon.execute("SELECT COUNT(*) FROM wali_anak WHERE dicabut IS NULL").fetchone()[0] == 0


def test_reset_admin_tanpa_db_email_berjalan_biasa(uji, keluarga):
    with database.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM ortu_login").fetchone()[0] == 1
    assert _siap_setel_sandi(uji)()[0] == 200
    assert not dasar.ada_berkas() and kiriman() == []


# ── Halaman /lupa-sandi ─────────────────────────────────────────────────


@pytest.mark.parametrize("kunci", [True, False], ids=["ada-kunci", "tanpa-kunci"])
def test_halaman_lupa_sandi_menampilkan_form_hanya_bila_kunci_terpasang(uji, monkeypatch, kunci):
    if not kunci:
        monkeypatch.delenv("RESEND_API_KEY")
    kode, isi, _ = minta(uji, "/lupa-sandi")
    assert kode == 200 and "Untuk akun Ayah/Bunda" in isi
    assert ('action="/surel/lupa-sandi"' in isi) is kunci
    assert baca_semua("SELECT 1 FROM alamat") == []

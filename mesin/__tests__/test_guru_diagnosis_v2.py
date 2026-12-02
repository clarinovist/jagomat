"""Tab "Latihan & Diagnosis" Panel Guru v2 (P3 tahap 3c): daftar sesi, POST buat sesi, dan kode bulan ini.

Data sintetis dari fixture `dunia` (`test_guru_anak_v2`). Akses, token, origin, dan allow-list `kembali` diuji lewat
HTTP sungguhan. Setiap POST yang ditolak harus 404/403/303/400 tanpa menambah baris `sesi`.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import urllib.parse
from datetime import date

import pytest

import database
import diagnosis_bulanan
import form_token
import guru_diagnosis_baca as diag
import guru_murid_http
import guru_sesi_v2_http as sesi_http
import guru_v2_shell as S
import learning_cycle_http
import sessions
import template_labels
from cek_http_kit import AKUN_A, AKUN_B, AKUN_MURID, jumlah, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_anak_v2 import (  # noqa: F401
    AKUN_C, LOGIN_C, NAMA_RUMAH, NAMA_TITIPAN, _ganti_guru_permanen, _jalur, _pengganti_izin, _pertemuan_order,
    berkas_ekstra, dunia, v2_hidup,
)

TOPIK = "pola-bilangan"
_TOKEN = re.compile(r'name="token" value="([^"]+)"')
_JALUR_SESI = "/guru/anak/%d/sesi"


@pytest.fixture(autouse=True)
def laju_lega(monkeypatch):
    monkeypatch.setattr(learning_cycle_http, "_riwayat", {})


@pytest.fixture()
def db_uji(tmp_path):
    path = tmp_path / "uji-diagnosis.db"
    database.siapkan(path)
    return path


def _hdr(server) -> dict:
    return {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}


def _token_tab(server, sid: int, akun=AKUN_A) -> str:
    kode, isi, _ = server.minta(_jalur(sid) + "?tab=diagnosis", auth=akun)
    assert kode == 200, isi[:200]
    cocok = _TOKEN.search(isi)
    assert cocok, "token form tidak ada di tab"
    return cocok.group(1)


def _isian(token: str, **ubah) -> dict:
    isian = {"token": token, "jenis": "campuran", "topik": TOPIK, "jumlah_soal": "", "durasi_menit": "",
             "kembali": ""}
    return {**isian, **ubah}


def _kirim(server, jalur: str, akun, isian: dict, headers=None):
    return minta_mentah(server, jalur, akun=akun, data=isian, headers=_hdr(server) if headers is None else headers)


def _sesi_uji(kon, siswa_id: int, *, seed: int, selesai: bool = False) -> int:
    sesi_id = database.buat_sesi(kon, siswa_id, seed, topik=TOPIK)
    if selesai:
        kon.execute("UPDATE sesi SET selesai='2026-11-20 10:00:00' WHERE id=?", (sesi_id,))
    return sesi_id


def _sesi_berbukti(kon, siswa_id: int, kode_per_butir, *, seed: int, tanggal: str = "2026-11-10 09:00:00") -> int:
    """Sesi terkirim dengan satu butir per kode (None = benar), jawaban dicatat `tanggal`, lalu dikonfirmasi guru."""
    urutan = tuple("deret_aritmetika" for _ in kode_per_butir)
    sesi_id = database.buat_sesi_dari_urutan(kon, siswa_id, seed, urutan, level="P3")
    for butir, kode in zip(database.isi_sesi(kon, sesi_id), kode_per_butir):
        jid = database.simpan_jawaban(kon, butir["sesi_soal_id"], butir["kunci"], "cara contoh")
        kon.execute("UPDATE jawaban SET dicatat=? WHERE id=?", (tanggal, jid))
        database.simpan_diagnosis(kon, jid, kode is None, kode, kode)
    database.tandai_selesai(kon, sesi_id)
    database.konfirmasi_hasil(kon, sesi_id, "guru")
    return sesi_id


# --- tab: yang boleh melihat ------------------------------------------------------------------------------------


def test_pemilik_melihat_kartu_buat_sesi_dan_kartu_kosong(server, dunia):
    kode, isi, _ = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200
    assert "Buat sesi untuk %s" % NAMA_RUMAH in isi
    assert 'action="/guru/anak/%d/sesi"' % dunia.rumah in isi
    assert "Belum ada sesi" in isi
    assert "Belum ada fokus putaran." in isi
    assert "Belum ada butir dengan kode di November 2026" in isi
    assert 'href="/anak/%d"' % dunia.rumah in isi  # ruang kerja lama tetap terjangkau
    for terlarang in ("siswa_id", "kunci-tingkat", "Beri tugas", "kor_"):
        assert terlarang not in isi, terlarang


def test_guru_penugasan_non_pemilik_melihat_tab(server, dunia):
    kode, isi, _ = server.minta(_jalur(dunia.titipan) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200 and "Buat sesi untuk %s" % NAMA_TITIPAN in isi


def test_profil_private_memakai_order_sebagai_kembali_dan_chip_perlu_tinjauan(server, dunia):
    with server.buka() as kon:
        _sesi_uji(kon, dunia.beta, seed=201, selesai=True)
    kode, isi, _ = server.minta("/guru/murid/%s?tab=diagnosis" % dunia.ord_beta, auth=AKUN_A)
    assert kode == 200
    assert 'action="/guru/anak/%d/sesi"' % dunia.beta in isi
    assert 'value="/guru/murid/%s"' % dunia.ord_beta in isi
    assert "1 perlu ditinjau" in isi
    assert "Perlu ditinjau" in isi


def test_daftar_sesi_hapus_hanya_sesi_yang_memenuhi_syarat_dan_kode_bulan_ini_tampil(server, dunia):
    with server.buka() as kon:
        biasa = _sesi_uji(kon, dunia.rumah, seed=301)
        batal = _sesi_uji(kon, dunia.rumah, seed=302)
        kon.execute("UPDATE sesi SET dibatalkan='2026-11-20 09:00:00' WHERE id=?", (batal,))
        terkonfirmasi = _sesi_berbukti(kon, dunia.rumah, ("K",), seed=303)
    kode, isi, _ = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200
    assert 'href="/sesi/%d/hapus"' % biasa in isi
    assert ('href="/sesi/%d/hapus"' % batal) not in isi
    assert ('href="/sesi/%d/hapus"' % terkonfirmasi) not in isi
    assert 'href="/sesi/%d/cetak"' % biasa in isi
    assert 'action="/sesi/%d/bagikan"' % biasa in isi
    assert "Dibatalkan" in isi and "✓ Selesai" in isi
    assert "K · 1" in isi and "Perlu memahami konsep" in isi


def test_pesan_dan_sorot_dari_redirect_tampil(server, dunia):
    with server.buka() as kon:
        sesi_baru = _sesi_uji(kon, dunia.beta, seed=401)
    kode, isi, _ = server.minta(
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat&sorot=%d" % (dunia.beta, sesi_baru), auth=AKUN_A)
    assert kode == 200
    assert "Sesi baru sudah dibuat" in isi
    assert '<tr class="%ssorot">' % S.P in isi


def test_fokus_putaran_memakai_nama_template_dan_label_kode_yang_sama(server, dunia, monkeypatch):
    fokus = [{"kunci": ("deret_aritmetika", "K", None), "sesi": 2}]
    monkeypatch.setattr(diag, "fokus_putaran", lambda kon, siswa_id: (fokus, True))
    kode, isi, _ = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200
    nama = S._e(template_labels.nama_tipe_soal("deret_aritmetika"))
    assert "<strong>%s</strong> — Perlu memahami konsep" % nama in isi
    assert "muncul di 2 latihan yang sudah diperiksa" in isi


def test_fokus_gagal_dibaca_menjadi_kartu_netral_dan_dicatat(db_uji, monkeypatch, caplog):
    def gagal(kon, siswa_id, hari_ini=None):
        raise sqlite3.OperationalError("uji")

    monkeypatch.setattr(diag.learning_cycle, "rencana_berikutnya", gagal)
    with database.buka(db_uji) as kon:
        sid = database.tambah_siswa(kon, "Bukti Gagal")
        with caplog.at_level(logging.WARNING):
            hasil = diag.fokus_putaran(kon, sid)
    assert hasil == ([], False)
    assert "fokus putaran tidak terbaca" in caplog.text


# --- kode bulan ini ---------------------------------------------------------------------------------------------


def test_kode_bulan_hanya_konfirmasi_aktif_dan_tidak_ganda(db_uji):
    with database.buka(db_uji) as kon:
        sid = database.tambah_siswa(kon, "Kode Aktif")
        ses = _sesi_berbukti(kon, sid, ("K",), seed=11)
        butir = database.isi_sesi(kon, ses)[0]
        database.simpan_diagnosis(kon, butir["jawaban_id"], False, "H", "H")
        database.konfirmasi_hasil(kon, ses, "guru")
        hasil = diagnosis_bulanan.kode_bulan_ini(kon, sid, date(2026, 11, 24))
    assert hasil == {"B": 0, "K": 0, "H": 1, "E": 0, "N": 0, "T": 0}


def test_kode_bulan_mengabaikan_bulan_lain_sesi_batal_dan_butir_dilewati(db_uji):
    with database.buka(db_uji) as kon:
        sid = database.tambah_siswa(kon, "Kode Pilah")
        _sesi_berbukti(kon, sid, ("K", "B"), seed=21, tanggal="2026-10-05 09:00:00")
        batal = _sesi_berbukti(kon, sid, ("E",), seed=22)
        kon.execute("UPDATE sesi SET dibatalkan='2026-11-20 09:00:00' WHERE id=?", (batal,))
        ses = _sesi_berbukti(kon, sid, ("N", "H"), seed=23)
        butir = database.isi_sesi(kon, ses)
        database.konfirmasi_hasil(kon, ses, "guru", dilewati={butir[0]["sesi_soal_id"]})
        hasil = diagnosis_bulanan.kode_bulan_ini(kon, sid, date(2026, 11, 24))
    assert hasil == {"B": 0, "K": 0, "H": 1, "E": 0, "N": 0, "T": 0}


def test_kode_bulan_ini_tanpa_tulis(db_uji):
    with database.buka(db_uji) as kon:
        sid = database.tambah_siswa(kon, "Baca Saja")
        _sesi_berbukti(kon, sid, ("H",), seed=31)
        awal, perubahan = tuple(kon.iterdump()), kon.total_changes
        diagnosis_bulanan.kode_bulan_ini(kon, sid, date(2026, 11, 24))
        assert tuple(kon.iterdump()) == awal
        assert kon.total_changes == perubahan


# --- POST buat sesi: sukses ---------------------------------------------------------------------------------------


def test_post_tiga_jenis_sesi_membuat_pengaturan_benar_dan_redirect_sorot(server, dunia):
    jalur = _JALUR_SESI % dunia.beta
    token = _token_tab(server, dunia.beta)
    kasus = (
        (_isian(token, jenis="diagnostik"), {"mode": "diagnostik", "timer_mode": "tanpa"}),
        (_isian(token, jenis="campuran", jumlah_soal="15"), {"mode": "diagnostik", "timer_mode": "tanpa", "soal": 15}),
        (_isian(token, jenis="cepat", jumlah_soal="10", durasi_menit="20"),
         {"mode": "drill", "timer_mode": "sesi", "durasi_menit": 20, "soal": 10}),
        (_isian(token, jenis="cepat"), {"mode": "drill", "timer_mode": "tanpa"}),
    )
    for isian, harap in kasus:
        kode, _isi, tajuk = _kirim(server, jalur, AKUN_A, isian)
        lokasi = tajuk.get("Location", "")
        assert kode == 303, (isian, kode)
        assert lokasi.startswith("/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat&sorot=" % dunia.beta), lokasi
        sesi_id = int(lokasi.split("sorot=")[1])
        with server.buka() as kon:
            baris = kon.execute(
                "SELECT siswa_id, mode, timer_mode, durasi_menit FROM sesi WHERE id=?", (sesi_id,)).fetchone()
            soal = kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id=?", (sesi_id,)).fetchone()[0]
        assert baris["siswa_id"] == dunia.beta
        assert (baris["mode"], baris["timer_mode"]) == (harap["mode"], harap["timer_mode"])
        if "durasi_menit" in harap:
            assert baris["durasi_menit"] == harap["durasi_menit"]
        if "soal" in harap:
            assert soal == harap["soal"]


def test_post_kembali_ke_order_sendiri_diterima(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A,
                               _isian(token, kembali="/guru/murid/%s" % dunia.ord_beta))
    assert kode == 303
    assert tajuk.get("Location", "").startswith(
        "/guru/murid/%s?tab=diagnosis&pesan=sesi-dibuat&sorot=" % dunia.ord_beta)


def test_post_kembali_jahat_jatuh_ke_profil_anak(server, dunia):
    token = _token_tab(server, dunia.beta)
    bawaan = "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat&sorot=" % dunia.beta
    jahat = (
        "//evil.example/x", "https://evil.example", "/guru/murid/%s" % dunia.ord_delta,
        "/guru/anak/%d" % dunia.delta, "/guru/murid/kor_" + "0" * 32,
        "/guru/murid/%s?x=1" % dunia.ord_beta, "/guru/anak/%d?tab=x" % dunia.beta,
    )
    for nilai in jahat:
        kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, kembali=nilai))
        assert kode == 303, nilai
        assert tajuk.get("Location", "").startswith(bawaan), nilai


# --- POST ditolak: tanpa efek --------------------------------------------------------------------------------------


def test_post_guru_lain_404_identik_tanpa_efek(server, dunia):
    token_b = form_token.buat_token(sessions.principal_basic(*AKUN_B), None, domain=sesi_http.DOMAIN,
                                    aksi="sesi:%d" % dunia.beta)
    acuan = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_B)
    sebelum = jumlah(server, "sesi")
    kode, isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_B, _isian(token_b))
    assert (kode, isi) == acuan[:2]
    assert jumlah(server, "sesi") == sebelum


def test_guru_asal_setelah_ganti_guru_dan_pengganti_izin_404_identik(server, dunia):
    _ganti_guru_permanen(dunia.ord_titipan, LOGIN_C)
    token_a = form_token.buat_token(sessions.principal_basic(*AKUN_A), None, domain=sesi_http.DOMAIN,
                                    aksi="sesi:%d" % dunia.titipan)
    acuan_a = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_A)
    sebelum = jumlah(server, "sesi")
    assert _kirim(server, _JALUR_SESI % dunia.titipan, AKUN_A, _isian(token_a))[:2] == acuan_a[:2]
    _pengganti_izin(_pertemuan_order(dunia.ord_beta)[0], LOGIN_C)
    token_c = form_token.buat_token(sessions.principal_basic(*AKUN_C), None, domain=sesi_http.DOMAIN,
                                    aksi="sesi:%d" % dunia.beta)
    acuan_c = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_C)
    assert _kirim(server, _JALUR_SESI % dunia.beta, AKUN_C, _isian(token_c))[:2] == acuan_c[:2]
    assert jumlah(server, "sesi") == sebelum


def test_murid_dan_anonim_ditolak_tanpa_efek(server, dunia):
    sebelum = jumlah(server, "sesi")
    isian = _isian("tidak-dipakai")
    kode_murid, _isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_MURID, isian)
    kode_anon, _isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, None, isian)
    assert (kode_murid, kode_anon) == (401, 401)
    assert jumlah(server, "sesi") == sebelum


def test_sakelar_v2_mati_404_identik_tanpa_efek(server, dunia, monkeypatch):
    token = _token_tab(server, dunia.beta)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: False)
    acuan = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_A)
    sebelum = jumlah(server, "sesi")
    assert _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token))[:2] == acuan[:2]
    assert jumlah(server, "sesi") == sebelum


@pytest.mark.parametrize("sid_teks", ["0", "01", "abc", "-1", "9999999999999", "999999"])
def test_sid_cacat_dan_tak_dikenal_404_identik(server, dunia, sid_teks):
    token = _token_tab(server, dunia.beta)
    acuan = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_A)
    sebelum = jumlah(server, "sesi")
    assert _kirim(server, "/guru/anak/%s/sesi" % sid_teks, AKUN_A, _isian(token))[:2] == acuan[:2]
    assert jumlah(server, "sesi") == sebelum


def test_token_salah_kedaluwarsa_atau_aksi_sid_lain_403_tanpa_efek(server, dunia):
    milik_titipan = _token_tab(server, dunia.titipan)
    kedaluwarsa = form_token.buat_token(sessions.principal_basic(*AKUN_A), None, domain=sesi_http.DOMAIN,
                                        aksi="sesi:%d" % dunia.beta, umur=-1)
    sebelum = jumlah(server, "sesi")
    for token in ("bukan-token", milik_titipan, kedaluwarsa):
        kode, _isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token))
        assert kode == 403, token
    assert jumlah(server, "sesi") == sebelum


def test_isian_bentuk_salah_ditolak_400_dan_nilai_salah_303_tanpa_sesi(server, dunia):
    token = _token_tab(server, dunia.beta)
    jalur = _JALUR_SESI % dunia.beta
    sebelum = jumlah(server, "sesi")
    bentuk_salah = {k: v for k, v in _isian(token).items() if k != "durasi_menit"}
    for isian in ({**_isian(token), "ekstra": "1"}, bentuk_salah):
        assert _kirim(server, jalur, AKUN_A, isian)[0] == 400
    nilai_salah = (
        {"topik": "tidak-ada"}, {"jenis": "lain"}, {"jumlah_soal": "7"}, {"jumlah_soal": "12"},
        {"jenis": "cepat", "durasi_menit": "4"}, {"jenis": "cepat", "durasi_menit": "181"},
        {"jenis": "campuran", "durasi_menit": "15"}, {"jenis": "diagnostik", "level": "P99"},
        {"jenis": "campuran", "level": "P3"},
    )
    for ubah in nilai_salah:
        kode, _isi, tajuk = _kirim(server, jalur, AKUN_A, _isian(token, **ubah))
        assert kode == 303, ubah
        assert "pesan=input-tidak-sah" in tajuk.get("Location", ""), ubah
    assert jumlah(server, "sesi") == sebelum


def test_origin_asing_ditolak_sebelum_dispatch(server, dunia):
    token = _token_tab(server, dunia.beta)
    sebelum = jumlah(server, "sesi")
    kode, _isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token),
                           headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"})
    assert kode == 403
    assert jumlah(server, "sesi") == sebelum

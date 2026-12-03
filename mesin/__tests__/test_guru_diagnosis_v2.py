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
    isian = {"token": token, "jenis": "campuran", "topik": TOPIK, "jumlah_soal": "10", "durasi_menit": "",
             "level": "sesuai", "cara": "akun", "kembali": ""}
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
    assert "Ruang kerja lama" not in isi
    assert 'href="/anak/%d/persiapan"' % dunia.rumah in isi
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
    assert 'href="/lembar/%d"' % biasa in isi
    assert 'href="/lembar/%d/penilaian"' % biasa in isi
    assert 'action="/sesi/%d/bagikan"' % biasa in isi
    assert "Dibatalkan" in isi and ">Dikonfirmasi<" in isi and "✓ Selesai" not in isi  # label v2 mockup
    assert "<b>K</b>1<small>salah konsep</small>" in isi and 'title="Perlu memahami konsep"' in isi


def test_pesan_dan_sorot_dari_redirect_tampil(server, dunia):
    with server.buka() as kon:
        sesi_baru = _sesi_uji(kon, dunia.beta, seed=401)
    kode, isi, _ = server.minta(
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat&sorot=%d" % (dunia.beta, sesi_baru), auth=AKUN_A)
    assert kode == 200
    assert "Sesi baru sudah dibuat" in isi
    assert 'id="sesi-%d" class="%ssesi-r %ssorot"' % (sesi_baru, S.P, S.P) in isi


def test_fokus_putaran_memakai_nama_template_dan_label_kode_yang_sama(server, dunia, monkeypatch):
    fokus = [{"kunci": ("deret_aritmetika", "K", None), "sesi": 2}]
    monkeypatch.setattr(diag, "fokus_putaran", lambda kon, siswa_id: (fokus, True))
    kode, isi, _ = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)
    assert kode == 200
    nama = S._e(template_labels.nama_tipe_soal("deret_aritmetika"))
    assert '<span title="Perlu memahami konsep">%s</span>' % nama in isi
    assert "Muncul di 2 sesi dikonfirmasi" in isi and 'c-koral">K</span>' in isi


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


def test_isian_bentuk_dan_nilai_salah_ditolak_400_tanpa_sesi(server, dunia):
    token = _token_tab(server, dunia.beta)
    jalur = _JALUR_SESI % dunia.beta
    sebelum = jumlah(server, "sesi")
    bentuk_salah = {k: v for k, v in _isian(token).items() if k != "durasi_menit"}
    for isian in ({**_isian(token), "ekstra": "1"}, bentuk_salah):
        assert _kirim(server, jalur, AKUN_A, isian)[0] == 400
    nilai_salah = (
        {"topik": "tidak-ada"}, {"jenis": "lain"}, {"jumlah_soal": "7"}, {"jumlah_soal": "12"},
        {"jumlah_soal": "25"}, {"jumlah_soal": ""}, {"jenis": "cepat", "durasi_menit": "4"},
        {"jenis": "cepat", "durasi_menit": "30"}, {"jenis": "campuran", "durasi_menit": "15"},
        {"jenis": "diagnostik", "durasi_menit": "15"}, {"level": "P3"}, {"level": "P99"},
        {"level": "naik", "topik": "tidak-ada"}, {"cara": "pdf"}, {"cara": ""},
    )
    for ubah in nilai_salah:
        kode, _isi, _tajuk = _kirim(server, jalur, AKUN_A, _isian(token, **ubah))
        assert kode == 400, ubah
    assert jumlah(server, "sesi") == sebelum


def test_origin_asing_ditolak_sebelum_dispatch(server, dunia):
    token = _token_tab(server, dunia.beta)
    sebelum = jumlah(server, "sesi")
    kode, _isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token),
                           headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"})
    assert kode == 403
    assert jumlah(server, "sesi") == sebelum



# --- tab Buat sesi: form tiga jenis, level relatif, jumlah, waktu, dan cara ------------------------------------------


def _select(isi: str, nama: str) -> str:
    cocok = re.search(r'<select name="%s">(.*?)</select>' % nama, isi)
    return cocok.group(1) if cocok else ""


def _nilai_radio(isi: str, nama: str) -> list:
    """Nilai pilihan sebuah field: radio (jenis, cara) atau option di select (level, jumlah, waktu)."""
    radio = re.findall(r'name="%s" value="([^"]*)"' % nama, isi)
    return radio or re.findall(r'<option value="([^"]*)"', _select(isi, nama))


def _radio_terpilih(isi: str) -> dict:
    """Nilai bawaan form: radio checked dan option selected per select."""
    terpilih = {nama: nilai for nama, nilai in re.findall(r'name="(\w+)" value="([^"]*)" checked', isi)}
    for nama in re.findall(r'<select name="(\w+)">', isi):
        cocok = re.search(r'<option value="([^"]*)" selected', _select(isi, nama))
        if cocok:
            terpilih[nama] = cocok.group(1)
    return terpilih


def _sesi_terbaru(server, siswa_id: int) -> int:
    with server.buka() as kon:
        return kon.execute("SELECT MAX(id) FROM sesi WHERE siswa_id = ?", (siswa_id,)).fetchone()[0]


def _baris_sesi(server, sid: int):
    with server.buka() as kon:
        return kon.execute("SELECT mode, timer_mode, durasi_menit, level FROM sesi WHERE id = ?", (sid,)).fetchone()


def test_panel_buat_sesi_terbuka_hanya_dengan_buat_satu(server, dunia):
    terbuka = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis&buat=1", auth=AKUN_A)[1]
    lainnya = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis&buat=2", auth=AKUN_A)[1]
    assert 'class="%sbuat-sesi" open>' % S.P in terbuka
    assert 'class="%sbuat-sesi">' % S.P in lainnya


def test_form_buat_sesi_menampilkan_pilihan_sesuai_mockup(server, dunia):
    isi = server.minta(_jalur(dunia.beta) + "?tab=diagnosis&buat=1", auth=AKUN_A)[1]
    for teks in ("Diagnostik", "Latihan cepat", "Diagnostik baku", "Pilihan ganda, dinilai otomatis, tanpa kode.",
                 "Anak menulis cara dan alasan. Kamu memberi kode kesalahan tiap soal.",
                 "Paket tetap lintas materi. Tidak memakai materi, jumlah, atau waktu.",
                 "Lembar cetak: jawaban dari kertas kamu masukkan di layar Tinjau, lalu foto kertasnya bisa dilampirkan.",
                 "Kelas 2", "Kelas 4", "Tanpa batas waktu", "20 menit untuk satu sesi",
                 "Tautan sekali pakai"):
        assert teks in isi, teks
    for lama in ("Latihan campuran", "Tes diagnostik baku"):
        assert lama not in isi, lama
    assert _nilai_radio(isi, "jenis") == ["campuran", "cepat", "diagnostik"]
    assert _nilai_radio(isi, "jumlah_soal") == ["5", "8", "10", "15", "20", "30"]
    assert _nilai_radio(isi, "durasi_menit") == ["", "20"]
    assert _nilai_radio(isi, "cara") == ["akun", "tautan", "cetak"]
    assert _nilai_radio(isi, "level") == ["sesuai", "turun", "naik"]
    assert _radio_terpilih(isi) == {"jenis": "campuran", "jumlah_soal": "10", "durasi_menit": "",
                                    "level": "sesuai", "cara": "akun"}


def test_tombol_buat_sesi_di_kepala_profil_anak_dan_murid(server, dunia):
    anak = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)[1]
    murid = server.minta("/guru/murid/%s?tab=diagnosis" % dunia.ord_beta, auth=AKUN_A)[1]
    assert 'href="/guru/anak/%d?tab=diagnosis&amp;buat=1#buat-sesi"' % dunia.rumah in anak
    assert 'href="/guru/murid/%s?tab=diagnosis&amp;buat=1#buat-sesi"' % dunia.ord_beta in murid


def test_post_guru_lain_dengan_isian_salah_tetap_404_identik(server, dunia):
    token_b = form_token.buat_token(sessions.principal_basic(*AKUN_B), None, domain=sesi_http.DOMAIN,
                                    aksi="sesi:%d" % dunia.beta)
    acuan = minta_mentah(server, "/guru/tidak-ada", akun=AKUN_B)
    sebelum = jumlah(server, "sesi")
    kode, isi, _ = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_B, _isian(token_b, jumlah_soal="25"))
    assert (kode, isi) == acuan[:2]
    assert jumlah(server, "sesi") == sebelum


def test_baku_dengan_nilai_bawaan_form_diterima(server, dunia):
    isi = server.minta(_jalur(dunia.beta) + "?tab=diagnosis&buat=1", auth=AKUN_A)[1]
    token = _TOKEN.search(isi).group(1)
    bawaan = dict(_radio_terpilih(isi), token=token, kembali="", topik=TOPIK, jenis="diagnostik")
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, bawaan)
    assert kode == 303
    assert _baris_sesi(server, _sesi_terbaru(server, dunia.beta))["mode"] == "diagnostik"


@pytest.mark.parametrize("jumlah_teks", ("5", "8"))
def test_latihan_cepat_jumlah_5_dan_8_membuat_soal_sesuai(server, dunia, jumlah_teks):
    token = _token_tab(server, dunia.beta)
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A,
                                _isian(token, jenis="cepat", jumlah_soal=jumlah_teks))
    assert kode == 303
    sid = _sesi_terbaru(server, dunia.beta)
    with server.buka() as kon:
        soal = kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id = ?", (sid,)).fetchone()[0]
    assert soal == int(jumlah_teks)


def test_diagnostik_dengan_waktu_20_menit_dibuat_tanpa_timer(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, durasi_menit="20"))
    assert kode == 303
    assert _baris_sesi(server, _sesi_terbaru(server, dunia.beta))["timer_mode"] == "tanpa"


def test_level_naik_dihitung_server_dari_tingkat_anak(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, level="naik"))
    assert kode == 303
    assert _baris_sesi(server, _sesi_terbaru(server, dunia.beta))["level"] == "P4"


@pytest.mark.parametrize("level", ("P6", "P3"))
def test_level_literal_dari_klien_ditolak_tanpa_sesi(server, dunia, level):
    token = _token_tab(server, dunia.beta)
    sebelum = jumlah(server, "sesi")
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, level=level))
    assert kode == 400, level
    assert jumlah(server, "sesi") == sebelum


def test_level_p2_didukung_materi_dipakai_apa_adanya(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A,
                               _isian(token, topik="matematika-awal", level="turun"))
    sid = _sesi_terbaru(server, dunia.beta)
    assert kode == 303
    assert _baris_sesi(server, sid)["level"] == "P2"
    assert tajuk.get("Location", "") == (
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat&sorot=%d" % (dunia.beta, sid))


def test_level_tak_didukung_materi_memakai_profil_terdekat(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, level="turun"))
    sid = _sesi_terbaru(server, dunia.beta)
    assert kode == 303
    assert _baris_sesi(server, sid)["level"] == "P3"
    assert tajuk.get("Location", "") == (
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-kelas-3&sorot=%d" % (dunia.beta, sid))


def test_cara_tautan_kembali_ke_tab_dengan_pesan_dan_jangkar_sesi(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, cara="tautan"))
    sid = _sesi_terbaru(server, dunia.beta)
    assert kode == 303
    assert tajuk.get("Location", "") == (
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-tautan&sorot=%d#sesi-%d" % (dunia.beta, sid, sid))


def test_cara_tautan_level_terdekat_menyebut_kelas_yang_dipakai(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A,
                               _isian(token, cara="tautan", level="turun"))
    sid = _sesi_terbaru(server, dunia.beta)
    assert kode == 303
    assert tajuk.get("Location", "") == (
        "/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-tautan-kelas-3&sorot=%d#sesi-%d" % (dunia.beta, sid, sid))


def test_cara_cetak_membuka_lembar_soal(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A, _isian(token, cara="cetak"))
    sid = _sesi_terbaru(server, dunia.beta)
    assert kode == 303
    assert tajuk.get("Location", "") == "/lembar/%d" % sid
    assert server.minta("/lembar/%d" % sid, auth=AKUN_A)[0] == 200


def test_baku_level_naik_dihitung_server_dari_tingkat_anak(server, dunia):
    token = _token_tab(server, dunia.beta)
    kode, _isi, _tajuk = _kirim(server, _JALUR_SESI % dunia.beta, AKUN_A,
                                _isian(token, jenis="diagnostik", level="naik"))
    assert kode == 303
    baris = _baris_sesi(server, _sesi_terbaru(server, dunia.beta))
    assert (baris["mode"], baris["level"]) == ("diagnostik", "P4")


def test_pesan_level_terdekat_menyebut_kelas_yang_dipakai(server, dunia):
    with server.buka() as kon:
        sesi_baru = _sesi_uji(kon, dunia.beta, seed=502)
    isi = server.minta("/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-kelas-3&sorot=%d"
                       % (dunia.beta, sesi_baru), auth=AKUN_A)[1]
    assert "Sesi dibuat di Kelas 3, level terdekat yang tersedia untuk materi ini." in isi
    isi_tautan = server.minta("/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-tautan-kelas-3&sorot=%d"
                              % (dunia.beta, sesi_baru), auth=AKUN_A)[1]
    assert "Sesi dibuat di Kelas 3, level terdekat yang tersedia untuk materi ini. Tekan Salin tautan" in isi_tautan


def test_pesan_sesi_dibuat_tautan_tampil_dengan_baris_bersauh(server, dunia):
    with server.buka() as kon:
        sesi_baru = _sesi_uji(kon, dunia.beta, seed=501)
    isi = server.minta("/guru/anak/%d?tab=diagnosis&pesan=sesi-dibuat-tautan&sorot=%d"
                       % (dunia.beta, sesi_baru), auth=AKUN_A)[1]
    assert "Tekan Salin tautan di baris sesinya untuk membuat tautan sekali pakai (berlaku 12 jam)." in isi
    assert 'id="sesi-%d"' % sesi_baru in isi
    assert ">Salin tautan<" in isi

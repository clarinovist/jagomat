"""Ruang Anak les irisan 1a: data tugas anak, layar Kirim tugas, layar Terkirim, dan gerbang (data sintetis).

Tugas ditulis ke berkas sementara (`GURU_TUGAS_DB`, `GURU_CATATAN_DB`), sesi ke DB belajar sementara. Gerbang
dinyalakan dengan monkeypatch `guru_tugas_aturan.GURU_TUGAS_AKTIF`. Tanpa data anak nyata.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

import database
import domain_clock
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp
import attachments
import reports
import student_pages
import students
import tugas_anak_baca as tab
import tugas_anak_pages as halaman
from datetime import date
from http_test_kit import SANDI_MURID, ServerUji

GURU = "akun_" + "a" * 32
TOPIK = "pola-bilangan"
DIBUAT = "2026-12-01T09:00:00"
KUNCI = "klp_" + "e" * 32 + ":3"
MULAI = "2026-12-08T09:00:00"
TENGGAT = "2026-12-10T08:00:00"
HARI_INI = date(2026, 12, 9)
TIDAK_ADA = "Halaman tidak ada"
TERLARANG = ("kunci", "malrule", "diagnosis", "kode_final", "pembahasan", "Caranya:")


@pytest.fixture(autouse=True)
def berkas_sintetis(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setattr(domain_clock, "hari_wib", lambda: HARI_INI)


@pytest.fixture()
def gerbang(monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _siswa(kon, nama="Anak Alfa"):
    return database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")


def _sesi(kon, siswa_id, seed=11):
    return database.buat_sesi(kon, siswa_id, seed=seed, level="P4", jumlah_soal=4)


def _tugas(sesi_id, siswa_id, *, pertemuan=True):
    dasar.catat(sesi_id=sesi_id, siswa_id=siswa_id, guru_akun=GURU, topik=TOPIK, tenggat="2026-12-10",
                dibuat=DIBUAT)
    if pertemuan:
        gtp.tautkan(sesi_id=sesi_id, pertemuan_ref=KUNCI, mulai=MULAI, pertemuan_ke=3, siswa_id=siswa_id,
                    tenggat=TENGGAT, dibuat=DIBUAT)


CARA = students.PILIHAN_CARA[0][0]


def _jawab(kon, siswa_id, sesi_id, *, benar=(), salah=(), tanpa_cara=()):
    data = {}
    for b in database.isi_sesi(kon, sesi_id):
        ssid = b["sesi_soal_id"]
        if b["nomor"] in benar or b["nomor"] in tanpa_cara:
            data[f"jwb_{ssid}"] = b["kunci"]
        elif b["nomor"] in salah:
            data[f"jwb_{ssid}"] = "999999"
        if b["nomor"] in benar or b["nomor"] in salah:
            data[f"pilih_{ssid}"] = CARA
    students.simpan_jawaban_murid(kon, siswa_id, sesi_id, data)


def _kirim(kon, sesi_id):
    reports.diagnosa_murid(kon, sesi_id)
    database.tandai_selesai(kon, sesi_id)


def _hash(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --- data (tugas_anak_baca) --------------------------------------------------------------------

def test_bintang_ambang():
    assert [tab.jumlah_bintang(b, 8) for b in (8, 7, 6, 5, 4, 0)] == [3, 3, 2, 2, 1, 1]
    with pytest.raises(ValueError):
        tab.jumlah_bintang(9, 8)


def test_belum_dikirim_hanya_progres_tanpa_skor(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        _jawab(kon, siswa, sesi, benar=(1, 2), salah=(3,))
        reports.diagnosa_murid(kon, sesi)  # diagnosis sudah ada, tetapi sesi belum dikirim
        item = tab.tugas_satu(kon, siswa, sesi)
    assert item["pertemuan_ke"] == 3 and item["tenggat_waktu"] == TENGGAT
    assert (item["dijawab"], item["jumlah"]) == (3, 4)
    assert item["selesai"] is False
    assert item["benar"] is None and item["belum_tepat"] == () and item["bintang"] == 0


def test_terkirim_skor_bintang_dan_nomor_belum_tepat(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        _jawab(kon, siswa, sesi, benar=(1, 2, 4), salah=(3,))
        _kirim(kon, sesi)
        item = tab.tugas_satu(kon, siswa, sesi)
    assert item["selesai"] is True
    assert item["benar"] == 3 and item["jumlah"] == 4
    assert item["belum_tepat"] == (3,)
    assert item["bintang"] == 2


def test_bintang_mengikuti_ambang_pengaturan_les_admin(db, monkeypatch):
    monkeypatch.setattr(tab, "ambang_bintang", lambda: (0.7, 0.5))   # 3/4 = 75% -> tiga bintang
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        _jawab(kon, siswa, sesi, benar=(1, 2, 4), salah=(3,))
        _kirim(kon, sesi)
        assert tab.tugas_satu(kon, siswa, sesi)["bintang"] == 3


def test_jawaban_tanpa_cara_tidak_terhitung_benar_dan_diingatkan_di_kirim(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        _jawab(kon, siswa, sesi, benar=(1,), tanpa_cara=(2, 3))
        assert tab.nomor_tanpa_cara(kon, siswa, sesi) == [2, 3]
        isi = halaman.halaman_kirim(kon, siswa, sesi).decode()
        _kirim(kon, sesi)
        item = tab.tugas_satu(kon, siswa, sesi)
    assert "Soal nomor <b>2, 3</b> belum ada caranya" in isi
    assert f'href="/murid/kerjakan/{sesi}#soal-2"' in isi
    assert item["benar"] == 1 and item["belum_tepat"] == (2, 3, 4)


def test_tautan_pertemuan_anak_lain_tidak_terbaca(db):
    with database.buka(db) as kon:
        a = _siswa(kon, "Anak Alfa")
        b = _siswa(kon, "Anak Beta")
        sesi_b = _sesi(kon, b, seed=12)
        _tugas(sesi_b, b)
    assert gtp.pertemuan_untuk_sesi(a, [sesi_b]) == {}
    assert gtp.pertemuan_untuk_sesi(b, [sesi_b])[sesi_b]["pertemuan_ke"] == 3


def test_tugas_anak_lain_bukan_tugas_dan_tanpa_item(db):
    with database.buka(db) as kon:
        a = _siswa(kon, "Anak Alfa")
        b = _siswa(kon, "Anak Beta")
        sesi_b = _sesi(kon, b, seed=12)
        _tugas(sesi_b, b)
        assert tab.tugas_satu(kon, a, sesi_b) is None
    assert tab.adalah_tugas(a, sesi_b) is False and tab.adalah_tugas(b, sesi_b) is True


# --- halaman (tanpa HTTP) ----------------------------------------------------------------------

def test_kirim_merangkum_nomor_kosong_tanpa_kebenaran(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        _jawab(kon, siswa, sesi, benar=(1,), salah=(2, 3))
        reports.diagnosa_murid(kon, sesi)
        isi = halaman.halaman_kirim(kon, siswa, sesi).decode()
    badan = isi.split("</style>")[-1]
    assert "1 soal masih kosong" in isi
    assert f'href="/murid/kerjakan/{sesi}#soal-4"' in isi
    assert 'name="aksi" value="selesai"' in isi and 'name="revisi_pekerjaan"' in isi
    assert "Tugas pertemuan 3" in isi
    assert "benar" not in badan.lower() and re.search(r"[0-9]+/[0-9]+ soal", badan) is None
    for kata in TERLARANG:
        assert kata not in badan


def test_terkirim_none_sebelum_dikirim_dan_kirim_none_sesudah(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        assert halaman.halaman_terkirim(kon, siswa, sesi) is None
        _kirim(kon, sesi)
        assert halaman.halaman_kirim(kon, siswa, sesi) is None
        isi = halaman.halaman_terkirim(kon, siswa, sesi).decode()
    assert "<b>0/4</b><small>soal benar</small>" in isi
    assert "Soal nomor 1, 2, 3 dan 4 akan dibahas" in isi
    badan = isi.split("</style>")[-1]
    for kata in TERLARANG:
        assert kata not in badan


def test_halaman_kerja_tugas_memakai_tinjau_dan_tanpa_foto_ai(db):
    with database.buka(db) as kon:
        siswa = _siswa(kon)
        sesi = _sesi(kon, siswa)
        biasa = student_pages.halaman_kerja_baru(kon, siswa, sesi).decode()
        tugas = student_pages.halaman_kerja_baru(kon, siswa, sesi, tugas_kirim=True).decode()
        tanpa = student_pages.halaman_kerja_baru(kon, siswa, sesi, tugas_kirim=False)
    assert tanpa == biasa.encode()
    assert 'value="selesai"' in biasa and "/murid/foto/" in biasa and 'id="soal-1"' not in biasa
    assert 'value="tinjau"' in tugas and 'value="selesai"' not in tugas
    assert "/murid/foto/" not in tugas and 'id="soal-1"' in tugas


# --- HTTP -----------------------------------------------------------------------------------

def _server(tmp_path, monkeypatch):
    return ServerUji(tmp_path, monkeypatch)


def _minta(server, jalur, data=None):
    return server.minta(jalur, auth=("feby", SANDI_MURID), data=data)


def _siapkan(server, *, lain=False):
    with server.buka() as kon:
        siswa = _siswa(kon, "feby")
        sesi = _sesi(kon, siswa)
        _tugas(sesi, siswa)
        hasil = {"siswa": siswa, "sesi": sesi}
        if lain:
            b = _siswa(kon, "Anak Beta")
            sesi_b = _sesi(kon, b, seed=12)
            _tugas(sesi_b, b)
            hasil["sesi_lain"] = sesi_b
    return hasil


def test_gerbang_mati_rute_tugas_404_identik_dan_alur_lama(tmp_path, monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        kirim = _minta(server, f"/murid/tugas/{d['sesi']}/kirim")
        terkirim = _minta(server, f"/murid/tugas/{d['sesi']}/terkirim")
        kerja = _minta(server, f"/murid/kerjakan/{d['sesi']}")
    finally:
        server.berhenti()
    assert kirim[0] == terkirim[0] == acuan[0] == 404
    assert kirim[1] == terkirim[1] == acuan[1]
    assert 'value="selesai"' in kerja[1] and 'value="tinjau"' not in kerja[1]


def test_alur_tinjau_kirim_terkirim(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        sesi = d["sesi"]
        kerja = _minta(server, f"/murid/kerjakan/{sesi}")
        revisi = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', kerja[1]).group(1)
        with server.buka() as kon:
            ssid = database.isi_sesi(kon, sesi)[0]["sesi_soal_id"]
        tinjau = _minta(server, f"/murid/kerjakan/{sesi}",
                        {"aksi": "tinjau", "flow_kosong": "1", "revisi_pekerjaan": revisi, f"jwb_{ssid}": "7"})
        revisi2 = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', tinjau[1]).group(1)
        refleksi = _minta(server, f"/murid/kerjakan/{sesi}",
                          {"aksi": "selesai", "flow_kosong": "1", "revisi_pekerjaan": revisi2})
        revisi3 = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', refleksi[1]).group(1)
        akhir = _minta(server, f"/murid/kerjakan/{sesi}",
                       {"aksi": "kirim_latihan", "flow_kosong": "1", "revisi_pekerjaan": revisi3})
    finally:
        server.berhenti()
    assert 'value="tinjau"' in kerja[1]
    assert tinjau[0] == 200 and "Kirim ke" in tinjau[1] and "3 soal masih kosong" in tinjau[1]
    # Soal kosong: rantai refleksi yang sudah ada tetap berlaku sebelum kirim final, lalu berakhir di Terkirim.
    assert refleksi[0] == 200 and 'value="kirim_latihan"' in refleksi[1]
    assert akhir[0] == 200 and "soal benar" in akhir[1] and "Mantap, Jagoan!" in akhir[1]


def test_kirim_semua_terisi_langsung_terkirim_dan_kirim_ulang_dialihkan(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        sesi = d["sesi"]
        with server.buka() as kon:
            _jawab(kon, d["siswa"], sesi, benar=(1, 2, 3), salah=(4,))
            kon.commit()
        halaman_kirim = _minta(server, f"/murid/tugas/{sesi}/kirim")
        revisi = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', halaman_kirim[1]).group(1)
        kirim = _minta(server, f"/murid/kerjakan/{sesi}",
                       {"aksi": "selesai", "flow_kosong": "1", "revisi_pekerjaan": revisi})
        ulang = _minta(server, f"/murid/tugas/{sesi}/kirim")
        beranda = _minta(server, "/murid")
    finally:
        server.berhenti()
    assert "Semua soal sudah dijawab!" in halaman_kirim[1]
    assert kirim[0] == 200 and "<b>3/4</b><small>soal benar</small>" in kirim[1] and "Soal nomor 4 akan dibahas" in kirim[1]
    assert ulang[0] == 200 and "<b>3/4</b><small>soal benar</small>" in ulang[1]
    assert "Terkirim · 3/4" in beranda[1]


def test_sesi_anak_lain_404_identik_tanpa_efek(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server, lain=True)
        lain = d["sesi_lain"]
        sebelum = _hash(server.db)
        acuan = _minta(server, "/murid/tidak-ada")
        hasil = [_minta(server, f"/murid/tugas/{lain}/{layar}") for layar in ("kirim", "terkirim")]
        hasil.append(_minta(server, f"/murid/tugas/{lain}/lain"))
        hasil.append(_minta(server, "/murid/tugas/abc/kirim"))
        tinjau = _minta(server, f"/murid/kerjakan/{lain}", {"aksi": "tinjau"})
        sesudah = _hash(server.db)
    finally:
        server.berhenti()
    for kode, isi, _ in hasil:
        assert (kode, isi) == (404, acuan[1])
    assert tinjau[0] == 404
    assert sebelum == sesudah


def test_terkirim_sebelum_kirim_404(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        terkirim = _minta(server, f"/murid/tugas/{d['sesi']}/terkirim")
    finally:
        server.berhenti()
    assert (terkirim[0], terkirim[1]) == (404, acuan[1])


def test_sesi_bukan_tugas_tetap_alur_lama_saat_gerbang_menyala(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        with server.buka() as kon:
            siswa = _siswa(kon, "feby")
            sesi = _sesi(kon, siswa)
        kerja = _minta(server, f"/murid/kerjakan/{sesi}")
        tinjau = _minta(server, f"/murid/kerjakan/{sesi}", {"aksi": "tinjau"})
    finally:
        server.berhenti()
    assert 'value="selesai"' in kerja[1] and 'value="tinjau"' not in kerja[1]
    assert tinjau[0] == 200 and "Kirim ke" not in tinjau[1]


def test_foto_jalur_ai_ditolak_untuk_sesi_tugas_saat_gerbang_menyala(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    dipanggil = []
    monkeypatch.setattr(attachments, "proses_upload_murid", lambda *a, **k: dipanggil.append(1) or (None, "x"))
    monkeypatch.setattr(attachments, "penegakan_foto", lambda: False)
    try:
        d = _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        foto = _minta(server, f"/murid/foto/{d['sesi']}", {"foto": "bukan-gambar"})
        with server.buka() as kon:
            lampiran = kon.execute("SELECT COUNT(*) FROM lampiran WHERE sesi_id=?", (d["sesi"],)).fetchone()[0]
    finally:
        server.berhenti()
    assert (foto[0], foto[1]) == (404, acuan[1])
    assert dipanggil == [] and lampiran == 0


def test_foto_sesi_tugas_saat_gerbang_mati_tetap_jalur_lama(tmp_path, monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
    server = _server(tmp_path, monkeypatch)
    dipanggil = []
    monkeypatch.setattr(attachments, "proses_upload_murid", lambda *a, **k: dipanggil.append(1) or (None, "x"))
    monkeypatch.setattr(attachments, "penegakan_foto", lambda: False)
    try:
        d = _siapkan(server)
        _minta(server, f"/murid/foto/{d['sesi']}", {"foto": "bukan-gambar"})
    finally:
        server.berhenti()
    assert dipanggil == [1]


def test_kirim_tanpa_field_soal_tidak_mengubah_isian_tersimpan(tmp_path, monkeypatch, gerbang):
    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        sesi = d["sesi"]
        with server.buka() as kon:
            ssid = database.isi_sesi(kon, sesi)[0]["sesi_soal_id"]
        kerja = _minta(server, f"/murid/kerjakan/{sesi}")
        revisi = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', kerja[1]).group(1)
        tinjau = _minta(server, f"/murid/kerjakan/{sesi}", {
            "aksi": "tinjau", "flow_kosong": "1", "revisi_pekerjaan": revisi, f"jwb_{ssid}": "12",
            f"pilih_{ssid}": CARA, f"cara_{ssid}": "dihitung", f"restate_{ssid}": "mencari jumlah",
            f"blm_{ssid}": "on", f"hadir_blm_{ssid}": "1"})
        with server.buka() as kon:
            sebelum = dict(kon.execute("SELECT jawaban, cara, restatement, belum_pernah FROM jawaban "
                                       "WHERE sesi_soal_id=?", (ssid,)).fetchone())
        revisi2 = re.search(r'name="revisi_pekerjaan" value="([0-9]+)"', tinjau[1]).group(1)
        _minta(server, f"/murid/kerjakan/{sesi}", {"aksi": "selesai", "flow_kosong": "1", "revisi_pekerjaan": revisi2})
        with server.buka() as kon:
            sesudah = dict(kon.execute("SELECT jawaban, cara, restatement, belum_pernah FROM jawaban "
                                       "WHERE sesi_soal_id=?", (ssid,)).fetchone())
    finally:
        server.berhenti()
    assert sebelum["belum_pernah"] and sebelum["restatement"] == "mencari jumlah" and sebelum["jawaban"] == "12"
    assert sesudah == sebelum


def test_kirim_foto_terunggah_saat_dipilih_dengan_tombol_cadangan(tmp_path, monkeypatch, gerbang):
    import base64
    import hashlib
    import tugas_anak_pages

    server = _server(tmp_path, monkeypatch)
    try:
        d = _siapkan(server)
        kode, isi, header = _minta(server, f"/murid/tugas/{d['sesi']}/kirim")
    finally:
        server.berhenti()
    assert kode == 200
    skrip = tugas_anak_pages.SKRIP_FOTO_LANGSUNG
    assert skrip in isi and "la-foto-unggah" in isi  # tombol tetap ada sebagai cadangan
    badan = skrip[len("<script>"):-len("</script>")]
    sha = base64.b64encode(hashlib.sha256(badan.encode()).digest()).decode("ascii")
    # Halaman murid login saat ini tanpa header CSP; bila kelak dipasang, skrip ini harus tetap diizinkan.
    csp = {k.lower(): v for k, v in header.items()}.get("content-security-policy")
    assert csp is None or f"'sha256-{sha}'" in csp

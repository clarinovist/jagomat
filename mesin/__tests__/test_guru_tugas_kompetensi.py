"""Kompetensi di form Buat tugas v2 (mockup): pilihan per topik, pratinjau sama dengan kirim, dan palang server.

Data sepenuhnya sintetis (fixture `jadwal` dari tes v2). Jalur lama (tanpa kompetensi) tetap diuji di tes v2 dan tes
pratinjau. Mutasi guard kebenaran soal dijalankan lewat `harian_mutasi_kit`: merah saat validasi topik dinonaktifkan,
lalu hijau setelah dipulihkan.
"""
from __future__ import annotations

import html
from pathlib import Path

import pytest

import database
import guru_panel_v2_browser as browser
import guru_tugas_aturan as aturan
import guru_tugas_buat as gtb
import guru_tugas_dasar as tugas_dasar
import guru_tugas_kompetensi as gkom
import guru_tugas_pratinjau as pratinjau
import question_views
import template_labels
import topics
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from harian_mutasi_kit import uji_mutasi
from test_guru_tugas_penilaian_v2 import _hidden, berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

JAM = "2026-11-24T01:55:00"
TOPIK = "berhitung-sekolah"  # kompetensi: perkalian_dasar, pembagian_dasar, pecahan_bagian_dasar, nilai_tempat_ribuan
TOPIK_LAIN = "geometri-datar"
KESULITAN = "sedang"
JUMLAH = 8
SEEDS = (11, 4242, 9_999_999)
TERSIMPAN_SESI = "SELECT mode, format_jawaban, timer_mode, durasi_menit, timer_auto, jenis, sumber_sesi_id, level, topik, tanggal FROM sesi WHERE id = ?"
SALIN_MUTASI = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_guru_tugas_penilaian_v2.py", "test_guru_tugas_http.py", Path(__file__).name)


def _isi_form(server):
    _, isi, _ = server.minta("/guru/tugas-penilaian?tab=buat", auth=AKUN_A)
    return isi


def _kirim(server, data):
    return server.minta("/guru/tugas-penilaian/buat", auth=AKUN_A, data=data,
                        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def _data(token, untuk, topik, kompetensi, jumlah=JUMLAH, **extra):
    return {"token": token, "untuk": untuk, "topik": topik, "kesulitan": KESULITAN, "jumlah": str(jumlah),
            "tenggat": "", "kompetensi": kompetensi, **extra}


def _privat(order_id: str) -> str:
    return "privat:" + order_id


def _pratinjau(server, jadwal, topik, kompetensi):
    isi = _isi_form(server)
    k, isi_p, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), topik, kompetensi,
                                       aksi="pratinjau"))
    assert k == 200 and "Pratinjau soal" in isi_p
    return isi_p


def _hitung_tulis(server, jadwal):
    with server.buka() as kon:
        hitung = [kon.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0] for tabel in ("sesi", "sesi_soal", "soal")]
    return (*hitung, len(tugas_dasar.daftar_siswa(jadwal["beta"])))


def _template_sesi(server, sesi_id: int):
    with server.buka() as kon:
        return [r[0] for r in kon.execute(
            "SELECT s.template_id FROM sesi_soal ss JOIN soal s ON s.id = ss.soal_id "
            "WHERE ss.sesi_id = ? ORDER BY ss.nomor", (sesi_id,)).fetchall()]


def _kompetensi_topik_lain() -> str:
    """Template dari TOPIK_LAIN yang tidak ada di daftar TOPIK: kompetensi milik topik lain."""
    milik_sini = {t for t, _ in gkom.daftar(TOPIK)}
    return next(t for t, _ in gkom.daftar(TOPIK_LAIN) if t not in milik_sini)


def _kombinasi_tersedia():
    for topik_id, _label in aturan.daftar_topik_tugas():
        for level in topics.ambil(topik_id).komposisi:
            for template_id, _nama in gkom.daftar(topik_id):
                if gkom.tersedia_di_level(topik_id, template_id, level):
                    yield topik_id, level, template_id


# --- a. katalog kompetensi ---------------------------------------------------------------------

def test_daftar_kompetensi_tiap_topik_tidak_kosong_milik_topik_dan_namanya_unik():
    for topik_id, _label in aturan.daftar_topik_tugas():
        daftar = gkom.daftar(topik_id)
        assert daftar, topik_id
        paket = topics.ambil(topik_id)
        for template_id, nama in daftar:
            assert template_id in paket.templates, (topik_id, template_id)
            assert nama.strip(), (topik_id, template_id)
        nama_semua = [nama for _, nama in daftar]
        assert len(set(nama_semua)) == len(nama_semua), topik_id


def test_nama_kembar_dalam_satu_topik_dibedakan_dengan_varian(monkeypatch):
    monkeypatch.setattr(template_labels, "nama_tipe_soal", lambda _tid: "Sama")
    assert gkom._beri_nama(["a", "b", "c"]) == [("a", "Sama"), ("b", "Sama · varian 2"), ("c", "Sama · varian 3")]


def test_tersedia_di_level_tidak_jatuh_ke_level_bawaan():
    assert gkom.tersedia_di_level(TOPIK, "perkalian_dasar", "P3") is True
    assert gkom.tersedia_di_level(TOPIK, "perkalian_dasar", "P5") is False  # P5 tak didukung topik ini
    assert gkom.tersedia_di_level(TOPIK, "satuan_konversi", "P3") is False  # template topik lain


def test_aksi_token_jalur_lama_tetap_format_lama_dan_kompetensi_ikut_diikat():
    isian = {"untuk": "privat:x", "topik": "t", "kesulitan": "sedang", "jumlah": 8, "kompetensi": ""}
    assert pratinjau.aksi_token(isian, 77) == "pratinjau:privat:x|t|sedang|8|77"
    assert pratinjau.aksi_token({**isian, "kompetensi": "perkalian_dasar"}, 77) == (
        "pratinjau:privat:x|t|sedang|8|77|perkalian_dasar")


# --- b. lintas level dan seed --------------------------------------------------------------------

def test_setiap_kompetensi_di_setiap_level_menghasilkan_soal_deterministik_dan_tepat_jumlah():
    kombinasi = list(_kombinasi_tersedia())
    assert kombinasi
    for topik_id, level, template_id in kombinasi:
        for seed in SEEDS:
            urutan = gkom.urutan(template_id, JUMLAH)
            lembar = database.buat_lembar(seed, urutan=urutan, level=level, topik=topik_id, jumlah_soal=JUMLAH)
            ulang = database.buat_lembar(seed, urutan=urutan, level=level, topik=topik_id, jumlah_soal=JUMLAH)
            assert len(lembar.soal) == JUMLAH, (topik_id, level, template_id, seed)
            assert {s.template_id for s in lembar.soal} == {template_id}, (topik_id, level, template_id)
            assert lembar.level == level, (topik_id, level, template_id)
            assert lembar.soal == ulang.soal, (topik_id, level, template_id, seed)


def test_jumlah_30_tidak_gagal_untuk_setiap_kompetensi_yang_tersedia():
    for topik_id, level, template_id in _kombinasi_tersedia():
        lembar = database.buat_lembar(4242, urutan=gkom.urutan(template_id, 30), level=level, topik=topik_id,
                                      jumlah_soal=30)
        assert len(lembar.soal) == 30, (topik_id, level, template_id)


def test_setiap_kompetensi_terdaftar_bisa_disimpan_sebagai_sesi_lewat_jalur_kirim(tmp_path):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="guru")
        seed = 0
        for topik_id, _label in aturan.daftar_topik_tugas():
            for template_id, _nama in gkom.daftar(topik_id):
                level = next(lv for lv in topics.ambil(topik_id).komposisi
                             if gkom.tersedia_di_level(topik_id, template_id, lv))
                seed += 1
                sesi_id = database.buat_sesi_dari_urutan(kon, siswa, seed, gkom.urutan(template_id, JUMLAH),
                                                         topik=topik_id, level=level)
                tersimpan = kon.execute(
                    "SELECT s.template_id FROM sesi_soal ss JOIN soal s ON s.id = ss.soal_id WHERE ss.sesi_id = ?",
                    (sesi_id,)).fetchall()
                assert [r[0] for r in tersimpan] == [template_id] * JUMLAH, (topik_id, template_id)


# --- c. kirim lewat HTTP ---------------------------------------------------------------------------

def test_kirim_dengan_kompetensi_membuat_satu_sesi_dengan_soal_dari_template_itu(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    tid = "perkalian_dasar"
    isi = _isi_form(server)
    k, isi_ok, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK, tid,
                                        aksi="kirim"))
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        sesi = kon.execute("SELECT id, level FROM sesi").fetchall()
    assert len(sesi) == 1
    sesi_id, level_db = sesi[0]
    assert level_db == gtb.tingkat_anak(jadwal["beta"])
    assert _template_sesi(server, sesi_id) == [tid] * JUMLAH
    assert [t["sesi_id"] for t in tugas_dasar.daftar_siswa(jadwal["beta"])] == [sesi_id]


def test_sesi_kompetensi_memakai_kolom_yang_sama_dengan_sesi_tugas_biasa(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    isi = _isi_form(server)
    _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK, "", aksi="kirim"))
    _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK, "perkalian_dasar", aksi="kirim"))
    with server.buka() as kon:
        biasa, kompetensi = [r[0] for r in kon.execute("SELECT id FROM sesi ORDER BY id").fetchall()]
        kolom_biasa = tuple(kon.execute(TERSIMPAN_SESI, (biasa,)).fetchone())
        kolom_kompetensi = tuple(kon.execute(TERSIMPAN_SESI, (kompetensi,)).fetchone())
    assert kolom_biasa == kolom_kompetensi


@pytest.mark.parametrize("ketentuan", ["milik_topik_lain", "ngawur"])
def test_kompetensi_tidak_sah_ditolak_400_dengan_pesan_dan_tanpa_efek(server, jadwal, jam, v2_hidup, ketentuan):
    jam.nilai = JAM
    kompetensi = _kompetensi_topik_lain() if ketentuan == "milik_topik_lain" else "tidak_ada_template"
    isi = _isi_form(server)
    sebelum = _hitung_tulis(server, jadwal)
    k, body, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK, kompetensi,
                                      aksi="kirim"))
    assert k == 400 and "Kompetensi tidak sah untuk topik ini." in body
    assert _hitung_tulis(server, jadwal) == sebelum


# --- e. pratinjau lalu kirim --------------------------------------------------------------------

def test_pratinjau_lalu_kirim_dengan_kompetensi_menyimpan_soal_yang_sama_dengan_pratinjau(
        server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    tid = "pembagian_dasar"
    isi_p = _pratinjau(server, jadwal, TOPIK, tid)
    seed = int(_hidden(isi_p, "seed"))
    data = _data(_hidden(isi_p, "token"), _privat(jadwal["ord_beta"]), TOPIK, tid, aksi="kirim",
                 seed=str(seed), token_pratinjau=_hidden(isi_p, "token_pratinjau"))
    k, isi_ok, _ = _kirim(server, data)
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        sesi_id, seed_db, level_db = kon.execute("SELECT id, seed, level FROM sesi ORDER BY id DESC LIMIT 1").fetchone()
        tersimpan = [tuple(r) for r in kon.execute(
            "SELECT ss.teks_soal, s.kunci FROM sesi_soal ss JOIN soal s ON s.id = ss.soal_id "
            "WHERE ss.sesi_id = ? ORDER BY ss.nomor", (sesi_id,)).fetchall()]
    lembar = database.buat_lembar(seed, urutan=gkom.urutan(tid, JUMLAH), level=level_db, topik=TOPIK,
                                  jumlah_soal=JUMLAH)
    harapan = [(question_views.penyajian_dari_soal(s).teks_soal, s.kunci) for s in lembar.soal]
    assert (seed_db, level_db) == (seed, lembar.level)
    assert tersimpan == harapan
    for soal in lembar.soal:
        assert html.escape(soal.kunci) in isi_p


def test_kirim_dengan_token_pratinjau_tetapi_kompetensi_diganti_ditolak_403_tanpa_efek(
        server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    isi_p = _pratinjau(server, jadwal, TOPIK, "perkalian_dasar")
    data = _data(_hidden(isi_p, "token"), _privat(jadwal["ord_beta"]), TOPIK, "pembagian_dasar", aksi="kirim",
                 seed=_hidden(isi_p, "seed"), token_pratinjau=_hidden(isi_p, "token_pratinjau"))
    sebelum = _hitung_tulis(server, jadwal)
    k, _, _ = _kirim(server, data)
    assert k == 403
    assert _hitung_tulis(server, jadwal) == sebelum


# --- f. jalur lama tanpa kompetensi --------------------------------------------------------------

@pytest.mark.parametrize("extra", [{}, {"kompetensi": ""}])
def test_tanpa_field_atau_kompetensi_kosong_tetap_jalur_lama(server, jadwal, jam, v2_hidup, extra):
    jam.nilai = JAM
    isi = _isi_form(server)
    data = {"token": _hidden(isi, "token"), "untuk": _privat(jadwal["ord_beta"]), "topik": TOPIK,
            "kesulitan": KESULITAN, "jumlah": "5", "tenggat": "", "aksi": "kirim", **extra}
    k, isi_ok, _ = _kirim(server, data)
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 1
        assert kon.execute("SELECT COUNT(*) FROM sesi_soal").fetchone()[0] == 5


def _kompetensi_belum_tersedia_untuk(tingkat) -> str:
    """Template TOPIK_LAIN yang tak ada di komposisi level `tingkat`: kompetensi yang tak tersedia untuk anak itu."""
    kandidat = next((t for t, _ in gkom.daftar(TOPIK_LAIN) if not gkom.tersedia_di_level(TOPIK_LAIN, t, tingkat)), None)
    assert kandidat is not None, "tak ada kompetensi TOPIK_LAIN yang tak tersedia untuk tingkat %s" % tingkat
    return kandidat


def test_kompetensi_tak_tersedia_untuk_tingkat_anak_ditolak_400_tanpa_efek(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    kompetensi = _kompetensi_belum_tersedia_untuk(gtb.tingkat_anak(jadwal["beta"]))
    isi = _isi_form(server)
    sebelum = _hitung_tulis(server, jadwal)
    for aksi in ("kirim", "pratinjau"):
        k, body, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK_LAIN, kompetensi,
                                          aksi=aksi))
        assert k == 400 and "Kompetensi ini belum tersedia untuk tingkat anak itu." in body, aksi
        assert _hitung_tulis(server, jadwal) == sebelum, aksi


def test_kelompok_dengan_kompetensi_memakai_seed_dan_urutan_yang_sama_untuk_anggota(
        server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    tid = "perkalian_dasar"
    untuk = "kelompok:" + jadwal["kid_a"]
    isi = _isi_form(server)
    k, isi_p, _ = _kirim(server, _data(_hidden(isi, "token"), untuk, TOPIK, tid, aksi="pratinjau"))
    assert k == 200 and "Pratinjau soal" in isi_p
    seed = int(_hidden(isi_p, "seed"))
    k2, isi_ok, _ = _kirim(server, _data(_hidden(isi_p, "token"), untuk, TOPIK, tid, aksi="kirim",
                                         seed=str(seed), token_pratinjau=_hidden(isi_p, "token_pratinjau")))
    assert k2 == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        sesi = [tuple(r) for r in kon.execute("SELECT siswa_id, id, seed FROM sesi").fetchall()]
    assert jadwal["alfa"] in [siswa for siswa, _, _ in sesi]
    assert {seed_sesi for _, _, seed_sesi in sesi} == {seed}
    for _, sesi_id, _ in sesi:
        assert _template_sesi(server, sesi_id) == [tid] * JUMLAH


# --- form ------------------------------------------------------------------------------------------

def test_form_kompetensi_tampil_per_topik_dengan_skrip_berhash_csp(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM
    kode, isi, hdr = minta_mentah(server, "/guru/tugas-penilaian?tab=buat", AKUN_A)
    assert kode == 200
    assert '<select id="bt-topik" name="topik" required>' in isi
    assert '<select name="kompetensi" data-topik-ke="bt-topik">' in isi
    assert '<option value="" selected>Semua kompetensi</option>' in isi
    assert '<option value="perkalian_dasar" data-topik="berhitung-sekolah">Perkalian bilangan dasar</option>' in isi
    assert browser.SKRIP_KOMPETENSI_TOPIK in isi
    assert "'sha256-%s'" % browser.HASH_KOMPETENSI_TOPIK in hdr.get("Content-Security-Policy", "")


# --- g. mutasi guard kebenaran soal --------------------------------------------------------------

def test_mutasi_validasi_topik_kompetensi_harus_merah_lalu_hijau(tmp_path):
    uji_mutasi(tmp_path, "guru_tugas_penilaian_http.py", [(
        "        if not gkom.kompetensi_sah(topik, kompetensi):",
        "        if False:",
    )], Path(__file__).name, "test_kompetensi_tidak_sah_ditolak_400_dengan_pesan_dan_tanpa_efek", SALIN_MUTASI)


def test_mutasi_kompetensi_tingkat_anak_harus_merah_lalu_hijau(tmp_path):
    uji_mutasi(tmp_path, "guru_tugas_penilaian_http.py", [(
        "            if teks is None and not _kompetensi_tersedia(topik, kompetensi, level, tingkat):",
        "            if False:",
    )], Path(__file__).name, "test_kompetensi_tak_tersedia_untuk_tingkat_anak_ditolak_400_tanpa_efek", SALIN_MUTASI)

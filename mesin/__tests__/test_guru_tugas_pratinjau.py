"""Pratinjau soal Buat tugas v2 (T4d-4): pratinjau tidak menulis, seed terikat token, dan soal sama dengan yang disimpan.

Data sepenuhnya sintetis (fixture `jadwal` dari tes v2); anak fixture bertingkat P3. Mutasi guard dijalankan tiga cara:
in-process (monkeypatch), sumber (harian_mutasi_kit: merah lalu hijau), dan pembuktian bahwa penghitung tulis menangkap
kebocoran. Tidak ada tes yang menulis ke DB nyata.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

import database
import guru_tugas_buat as gtb
import guru_tugas_dasar as tugas_dasar
import guru_tugas_kesulitan as gtk
import guru_tugas_penilaian_http as tp_http
import guru_tugas_pratinjau as pratinjau
import question_views
import teacher_pages
import visual_renderer
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from harian_mutasi_kit import uji_mutasi
from test_guru_tugas_penilaian_v2 import _hidden, berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

JAM_PRATINJAU = "2026-11-24T01:55:00"
TOPIK = "berhitung-sekolah"
TOPIK_LAIN = "geometri-datar"
TENGGAT_BARU = "2026-11-26"
SEDANG, SULIT, MUDAH = gtk.KODE_SEDANG, gtk.KODE_SULIT, gtk.KODE_MUDAH
COMBO_INVARIAN = [
    (SEDANG, TOPIK, 5), (SEDANG, TOPIK, 8), (SEDANG, TOPIK_LAIN, 5), (SEDANG, TOPIK_LAIN, 8),
    (SULIT, TOPIK, 5), (SULIT, TOPIK, 8), (SULIT, TOPIK_LAIN, 5), (SULIT, TOPIK_LAIN, 8),
    (MUDAH, "matematika-awal", 5),
]
UBAHAN = ["seed", "topik", "jumlah", "kesulitan", "token_pratinjau_kosong", "token_pratinjau_acak"]


def _isi_form(server):
    _, isi, _ = server.minta("/guru/tugas-penilaian?tab=buat", auth=AKUN_A)
    return isi


def _kirim(server, data):
    return server.minta("/guru/tugas-penilaian/buat", auth=AKUN_A, data=data,
                        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def _data(token, untuk, topik, kesulitan, jumlah, **extra):
    """Field form tugas. `untuk` = target lengkap ("privat:..." atau "kelompok:..."); `extra` menimpa default."""
    return {"token": token, "untuk": untuk, "topik": topik, "kesulitan": kesulitan,
            "jumlah": str(jumlah), "tenggat": "", **extra}


def _privat(order_id: str) -> str:
    return "privat:" + order_id


def _pratinjau(server, jadwal, topik, kesulitan, jumlah, tenggat=""):
    isi = _isi_form(server)
    k, isi_p, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), topik, kesulitan, jumlah,
                                       aksi="pratinjau", tenggat=tenggat))
    assert k == 200 and "Pratinjau soal" in isi_p
    return isi_p


def _hitung_tulis(server, jadwal):
    with server.buka() as kon:
        hitung = [kon.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0] for tabel in ("sesi", "sesi_soal", "soal")]
    return (*hitung, len(tugas_dasar.daftar_siswa(jadwal["beta"])))


def _ubahan(nama: str, seed: int) -> dict:
    return {
        "seed": {"seed": str(seed % pratinjau.SEED_MAKS + 1)},
        "topik": {"topik": TOPIK_LAIN},
        "jumlah": {"jumlah": "8"},
        "kesulitan": {"kesulitan": SULIT},
        "token_pratinjau_kosong": {"token_pratinjau": ""},
        "token_pratinjau_acak": {"token_pratinjau": "9999999999.deadbeef"},
    }[nama]


def _kirim_seed(isi_p, untuk, topik=TOPIK, kesulitan=SEDANG, jumlah=5, **ubah):
    """Field form Kirim ini (atau Ganti semua soal bila `ubah` berisi aksi=pratinjau) dari halaman pratinjau."""
    seed_form = {"aksi": "kirim", "seed": _hidden(isi_p, "seed"), "token_pratinjau": _hidden(isi_p, "token_pratinjau")}
    return _data(_hidden(isi_p, "token"), untuk, topik, kesulitan, jumlah, **{**seed_form, **ubah})


@pytest.mark.parametrize("kesulitan,topik,jumlah", COMBO_INVARIAN)
def test_pratinjau_lalu_kirim_menyimpan_soal_yang_sama_dengan_pratinjau(
        server, jadwal, jam, v2_hidup, kesulitan, topik, jumlah):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, topik, kesulitan, jumlah)
    seed = int(_hidden(isi_p, "seed"))
    data = _data(_hidden(isi_p, "token"), _privat(jadwal["ord_beta"]), topik, kesulitan, jumlah,
                 aksi="kirim", seed=str(seed), token_pratinjau=_hidden(isi_p, "token_pratinjau"))
    k, isi_ok, _ = _kirim(server, data)
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok

    with server.buka() as kon:
        sesi_id, seed_db, level_db = kon.execute("SELECT id, seed, level FROM sesi ORDER BY id DESC LIMIT 1").fetchone()
        tersimpan = [tuple(r) for r in kon.execute(
            "SELECT ss.teks_soal, s.kunci FROM sesi_soal ss JOIN soal s ON s.id = ss.soal_id "
            "WHERE ss.sesi_id = ? ORDER BY ss.nomor", (sesi_id,)).fetchall()]
    level_minta = gtk.level_target(gtb.tingkat_anak(jadwal["beta"]), kesulitan)
    lembar = database.buat_lembar(seed, level=level_minta, topik=topik, jumlah_soal=jumlah)
    harapan = [(question_views.penyajian_dari_soal(s).teks_soal, s.kunci) for s in lembar.soal]
    assert (seed_db, level_db) == (seed, lembar.level)
    assert tersimpan == harapan
    assert len(harapan) == jumlah
    for n, soal in enumerate(lembar.soal, 1):
        penyajian = question_views.penyajian_dari_soal(soal)
        badan = visual_renderer.render_pertanyaan(penyajian, gaya="guru", namespace=f"pratinjau-1-{n}")
        assert badan in isi_p
        assert html.escape(soal.kunci) in isi_p


def _uji_pratinjau_tanpa_tulis(server, jadwal):
    sebelum = _hitung_tulis(server, jadwal)
    _pratinjau(server, jadwal, TOPIK_LAIN, SEDANG, 5)
    assert _hitung_tulis(server, jadwal) == sebelum


def test_pratinjau_tidak_menulis_sesi_tugas_atau_bank_soal(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    _uji_pratinjau_tanpa_tulis(server, jadwal)


def test_mutasi_pratinjau_yang_menulis_harus_merah(server, jadwal, jam, v2_hidup, monkeypatch):
    jam.nilai = JAM_PRATINJAU
    asli = tp_http._tampil_pratinjau

    def bocor(penangan, principal, data, isian, sasaran, kini):
        for sid, level in sasaran:
            gtb.buat_sesi_dan_catat(principal.id_akun, sid, isian["topik"], isian["tenggat"], kini,
                                    jumlah_soal=isian["jumlah"], level=level)
        asli(penangan, principal, data, isian, sasaran, kini)

    monkeypatch.setattr(tp_http, "_tampil_pratinjau", bocor)
    sebelum = _hitung_tulis(server, jadwal)
    k, _, _ = _kirim(server, _data(_hidden(_isi_form(server), "token"), _privat(jadwal["ord_beta"]), TOPIK_LAIN,
                                   SEDANG, 5, aksi="pratinjau"))
    assert k == 200
    assert _hitung_tulis(server, jadwal)[0] > sebelum[0]


def test_ganti_semua_soal_memakai_bentuk_form_asli_dan_mengganti_seed(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK, SEDANG, 5)
    seed_lama = _hidden(isi_p, "seed")
    sebelum = _hitung_tulis(server, jadwal)
    data = _kirim_seed(isi_p, _privat(jadwal["ord_beta"]), aksi="pratinjau")
    k, isi_baru, _ = _kirim(server, data)
    assert k == 200 and "Pratinjau soal" in isi_baru
    assert _hidden(isi_baru, "seed") != seed_lama
    assert _hitung_tulis(server, jadwal) == sebelum


@pytest.mark.parametrize("ubah", UBAHAN)
def test_kirim_dengan_seed_atau_isian_diubah_ditolak_403_tanpa_efek(server, jadwal, jam, v2_hidup, ubah):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK, SEDANG, 5)
    seed = int(_hidden(isi_p, "seed"))
    data = _kirim_seed(isi_p, _privat(jadwal["ord_beta"]))
    data.update(_ubahan(ubah, seed))
    sebelum = _hitung_tulis(server, jadwal)
    k, _, _ = _kirim(server, data)
    assert k == 403
    assert _hitung_tulis(server, jadwal) == sebelum


def test_mutasi_tanpa_pemeriksaan_token_pratinjau_membuka_seed_palsu(server, jadwal, jam, v2_hidup, monkeypatch):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK, SEDANG, 5)
    data = _kirim_seed(isi_p, _privat(jadwal["ord_beta"]), seed="1234567",
                       token_pratinjau="9999999999.deadbeef")
    monkeypatch.setattr(pratinjau, "token_sah", lambda *a, **k: True)
    k, _, _ = _kirim(server, data)
    assert k == 200


def test_mutasi_sumber_token_pratinjau_harus_merah_lalu_hijau(tmp_path):
    salin = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
        "conftest.py", "test_guru_tugas_penilaian_v2.py", "test_guru_tugas_http.py", Path(__file__).name)
    ganti = [('    if not pratinjau.token_sah(principal, penangan._ambil_token(), data["token_pratinjau"], isian, seed):',
              '    if False and not pratinjau.token_sah(principal, penangan._ambil_token(), data["token_pratinjau"], isian, seed):')]
    uji_mutasi(tmp_path, "guru_tugas_penilaian_http.py", ganti, Path(__file__).name,
               "test_kirim_dengan_seed_atau_isian_diubah", salin)


def test_mutasi_sumber_seed_terpakai_harus_merah_lalu_hijau(tmp_path):
    salin = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
        "conftest.py", "test_guru_tugas_penilaian_v2.py", "test_guru_tugas_http.py", Path(__file__).name)
    ganti = [("    if seed in pratinjau.seed_terpakai([sid for sid, _ in sasaran]):",
              "    if False:")]
    uji_mutasi(tmp_path, "guru_tugas_penilaian_http.py", ganti, Path(__file__).name,
               "test_kirim_seed_yang_sudah_dipakai_ditolak_409", salin)


def test_kirim_seed_yang_sudah_dipakai_ditolak_409_tanpa_efek_kedua(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK, SEDANG, 5)
    data = _kirim_seed(isi_p, _privat(jadwal["ord_beta"]))
    k1, isi1, _ = _kirim(server, data)
    assert k1 == 200 and "Tugas berhasil dibuat." in isi1
    sebelum = _hitung_tulis(server, jadwal)
    k2, isi2, _ = _kirim(server, data)
    assert k2 == 409 and "Klik Ganti semua soal." in isi2
    assert _hitung_tulis(server, jadwal) == sebelum


def test_pratinjau_target_guru_lain_404_identik_tanpa_efek(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    isi = _isi_form(server)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    sebelum = _hitung_tulis(server, jadwal)
    k, body, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_delta"]), TOPIK, SEDANG, 5,
                                      aksi="pratinjau"))
    assert (k, body) == acuan[:2]
    assert _hitung_tulis(server, jadwal) == sebelum


def test_pratinjau_kelompok_lalu_kirim_memakai_seed_di_sesi_anggota(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    untuk = "kelompok:" + jadwal["kid_a"]
    isi = _isi_form(server)
    k, isi_p, _ = _kirim(server, _data(_hidden(isi, "token"), untuk, TOPIK, SEDANG, 5, aksi="pratinjau"))
    assert k == 200 and "Pratinjau soal" in isi_p
    seed = int(_hidden(isi_p, "seed"))
    k2, isi_ok, _ = _kirim(server, _kirim_seed(isi_p, untuk))
    assert k2 == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        seed_alfa = [r[0] for r in kon.execute("SELECT seed FROM sesi WHERE siswa_id = ?", (jadwal["alfa"],)).fetchall()]
    assert seed_alfa == [seed]


def test_prefill_setelah_pratinjau_mengisi_ulang_nilai_form(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK_LAIN, SULIT, 10, tenggat=TENGGAT_BARU)
    assert 'value="10" checked required>' in isi_p
    assert 'value="sulit" checked>' in isi_p
    assert '<option value="%s" selected>' % TOPIK_LAIN in isi_p
    assert 'value="%s">' % TENGGAT_BARU in isi_p
    assert re.search(r'<option value="privat:%s"[^>]* selected>' % jadwal["ord_beta"], isi_p)


def test_tenggat_tidak_diikat_token_pratinjau(server, jadwal, jam, v2_hidup):
    jam.nilai = JAM_PRATINJAU
    isi_p = _pratinjau(server, jadwal, TOPIK, SEDANG, 5)
    data = _kirim_seed(isi_p, _privat(jadwal["ord_beta"]), tenggat=TENGGAT_BARU)
    k, isi_ok, _ = _kirim(server, data)
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok
    assert TENGGAT_BARU in [t["tenggat"] for t in tugas_dasar.daftar_siswa(jadwal["beta"])]


@pytest.mark.parametrize("extra", [{}, {"aksi": "kirim"}])
def test_jalur_lama_tanpa_seed_tetap_membuat_tugas(server, jadwal, jam, v2_hidup, extra):
    jam.nilai = JAM_PRATINJAU
    isi = _isi_form(server)
    assert 'name="aksi" value="pratinjau"' in isi and 'name="aksi" value="kirim"' in isi
    k, isi_ok, _ = _kirim(server, _data(_hidden(isi, "token"), _privat(jadwal["ord_beta"]), TOPIK, SEDANG, 5, **extra))
    assert k == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 1
        assert kon.execute("SELECT COUNT(*) FROM sesi_soal").fetchone()[0] == 5


def test_buat_sesi_seed_baru_memakai_seed_dan_menolak_seed_terpakai(tmp_path):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="guru")
        sesi_id = teacher_pages.buat_sesi_seed_baru(kon, siswa_id, topik=TOPIK, seed=4242)
        assert kon.execute("SELECT seed FROM sesi WHERE id = ?", (sesi_id,)).fetchone()[0] == 4242
        with pytest.raises(ValueError):
            teacher_pages.buat_sesi_seed_baru(kon, siswa_id, topik=TOPIK, seed=4242)
        acak = teacher_pages.buat_sesi_seed_baru(kon, siswa_id, topik=TOPIK)
        assert kon.execute("SELECT seed FROM sesi WHERE id = ?", (acak,)).fetchone()[0] != 4242


def test_blok_per_level_sasaran_level_beda_memakai_seed_sama():
    blok = pratinjau.blok_per_level(777, TOPIK, 5, [(1, "P3"), (2, "P4"), (3, "P3")])
    assert [level for level, _ in blok] == ["P3", "P4"]
    assert all(lembar.seed == 777 for _, lembar in blok)
    dari_seed = database.buat_lembar(777, level="P3", topik=TOPIK, jumlah_soal=5)
    assert [s.kunci for s in blok[0][1].soal] == [s.kunci for s in dari_seed.soal]

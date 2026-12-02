"""Tahap 5 G3: guard kebocoran halaman orang tua (M1 authorizer, M3 teks terlarang, M4 tanpa tulis bukti)."""
import ast
import re
import sqlite3
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import parent_report_store as toko  # noqa: E402
from http_test_kit import ServerUji  # noqa: E402

MESIN = Path(__file__).resolve().parent.parent
MODUL_BARU = ("parent_report_links.py", "parent_report_store.py", "parent_report_page.py",
              "schema_parent_report.py")
SQLITE_READ, SQLITE_OK, SQLITE_DENY = 20, 0, 1
KOLOM_RAHASIA = {("soal", "kunci"), ("diagnosis", "kode_usulan"), ("diagnosis", "kode_final"),
                 ("diagnosis", "alasan"), ("diagnosis", "malrule_id"), ("malrule", "id"), ("malrule", "alasan"),
                 ("snapshot_outcome", "kode_final"), ("snapshot_outcome", "malrule_id"), ("jawaban", "jawaban")}
def _authorizer(aksi, tabel, kolom, *_):
    if aksi == SQLITE_READ and (tabel, kolom) in KOLOM_RAHASIA:
        return SQLITE_DENY
    return SQLITE_OK


@pytest.fixture()
def s(tmp_path, monkeypatch):
    server = ServerUji(tmp_path, monkeypatch)
    with server.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Bocor Uji", pemilik="guru")
        server.rahasia = {"alasan": "UJI_BOCOR_" + uuid.uuid4().hex, "jawaban": "JAWAB_" + uuid.uuid4().hex[:10]}
        sesi = database.buat_sesi(kon, anak, 77, jumlah_soal=3, topik="logika")
        butir = database.isi_sesi(kon, sesi)
        for b in butir:
            jid = database.simpan_jawaban(kon, b["sesi_soal_id"], jawaban=server.rahasia["jawaban"], cara="hitung")
            database.simpan_diagnosis(kon, jid, benar=False, kode_usulan="K", kode_final="K",
                                      alasan=server.rahasia["alasan"])
        database.tandai_selesai(kon, sesi)
        database.konfirmasi_hasil(kon, sesi, "guru", dilewati=set())
        server.sesi_id = sesi
    server.anak = anak
    yield server
    server.berhenti()


ISI_CONTOH = {"versi": 1, "topik": ["Pola Bilangan"], "tahap": {"nomor": 3, "label": "Latihan"},
              "langkah": "Coba sendiri beberapa soal pendek."}


def _terbit(s):
    with s.buka() as kon:
        lid = toko.buat_draf(kon, s.anak, "2026-11-01", "2026-11-30", ISI_CONTOH)
        toko.simpan_catatan(kon, s.anak, lid, "Catatan guru biasa.")
        token = toko.terbitkan(kon, s.anak, lid, "Guru Uji")
    return token


def test_kontrol_authorizer_memang_memblokir_kolom_rahasia(s):
    with s.buka() as kon:
        kon.set_authorizer(_authorizer)
        with pytest.raises(sqlite3.DatabaseError):
            kon.execute("SELECT kunci FROM soal").fetchall()
        with pytest.raises(sqlite3.DatabaseError):
            kon.execute("SELECT kode_final FROM diagnosis").fetchall()


def test_m1_store_token_tidak_membaca_kolom_rahasia(s):
    token = _terbit(s)
    with s.buka() as kon:
        kon.set_authorizer(_authorizer)
        assert toko.ambil_dengan_token(kon, token) is not None


def test_m4_statik_sql_modul_baru_hanya_menulis_tabel_laporan():
    boleh = {"laporan_ortu", "tautan_laporan"}
    for nama in MODUL_BARU:
        teks = (MESIN / nama).read_text(encoding="utf-8")
        for cocok in re.finditer(r"(INSERT INTO|UPDATE|DELETE FROM)\s+([a-z_]+)", teks):
            if nama == "schema_parent_report.py":
                continue
            assert cocok.group(2) in boleh, (nama, cocok.group(0))


def test_modul_baru_tidak_mengimpor_telemetri_atau_renderer_laporan_guru():
    terlarang = {"sensor_http", "product_analytics_http", "reports", "report_dashboard", "report_summary",
                 "mastery_report", "cycle_report", "report_store", "report_metrics_html"}
    # Modul pembangun snapshot/halaman guru boleh membaca domain; renderer sisi orang tua tidak.
    for nama in ("parent_report_page.py", "parent_report_links.py", "parent_report_store.py"):
        pohon = ast.parse((MESIN / nama).read_text(encoding="utf-8"))
        impor = {a.name.split(".")[0] for n in ast.walk(pohon) if isinstance(n, ast.Import) for a in n.names}
        impor |= {(n.module or "").split(".")[0] for n in ast.walk(pohon) if isinstance(n, ast.ImportFrom)}
        assert not (impor & terlarang), (nama, impor & terlarang)
    for nama in MODUL_BARU:
        sumber = (MESIN / nama).read_text(encoding="utf-8")
        assert "sensor_http" not in sumber and "product_analytics_http" not in sumber, nama

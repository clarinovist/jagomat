"""5d-ii (P5, Kritis: palang murid): layar "Soal dari Kak <guru>" satu soal per layar untuk sesi buatan guru (mockup layar 10).

Peningkatan tampilan: SATU form, semua isian tetap ada (POST tidak berubah); tanpa JS semua soal tampil. Tidak ada kunci, skor,
atau pembahasan di halaman ini. Tugas guru (O1) dan tautan berbagi tidak berubah.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import kerja_satu_soal  # noqa: E402
import student_pages  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402

CHROME = next((k for k in (
    os.environ.get("CETAK_CHROME", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "") if k and Path(k).exists()), None)
butuh_chrome = pytest.mark.skipif(CHROME is None, reason="Chrome/Chromium tidak tersedia")


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


def _sesi(server, nama="feby"):
    with server.buka() as kon:
        siswa_id = database.tambah_siswa(kon, nama, pemilik="guru")
    server.minta(f"/sesi-baru/{siswa_id}", auth=("guru", SANDI_GURU),
                 data={"topik": "pola-bilangan", "profil_parameter": "P3"})
    with server.buka() as kon:
        sesi_id = int(kon.execute("SELECT id FROM sesi WHERE siswa_id = ? ORDER BY id DESC LIMIT 1", (siswa_id,)).fetchone()["id"])
    return siswa_id, sesi_id


def _halaman(server, sesi_id):
    kode, isi, _ = server.minta(f"/murid/kerjakan/{sesi_id}", auth=("feby", SANDI_MURID))
    assert kode == 200
    return isi


def _jumlah_kartu(isi):
    return isi.count('class="kerja-soal-st')


def test_halaman_sesi_guru_memuat_judul_pager_dan_semua_isian(server):
    siswa_id, sesi_id = _sesi(server)
    isi = _halaman(server, sesi_id)

    assert "Soal dari gurumu" in isi                       # tanpa penempatan = sapaan netral
    assert 'id="kerja-posisi"' in isi and "kerja-nav-soal-st" in isi
    n = _jumlah_kartu(isi)
    assert n >= 2
    with server.buka() as kon:
        ids = [b["sesi_soal_id"] for b in database.isi_sesi(kon, sesi_id)]
    assert len(ids) == n and all(f"_{i}" in isi for i in ids)            # satu form, semua isian ada
    assert isi.count("<form method=\"post\" action=\"/murid/kerjakan/%d\"" % sesi_id) == 1
    assert 'value="selesai"' in isi and 'value="simpan"' in isi


def test_halaman_sesi_guru_tidak_membocorkan_kunci_skor_atau_pembahasan(server):
    siswa_id, sesi_id = _sesi(server)
    with server.buka() as kon:
        # Kunci yang memang tertulis di soal/penyajian (mis. warna pada pola-bilangan) tidak bisa jadi bukti bocor.
        kunci = [str(b["kunci"]) for b in database.isi_sesi(kon, sesi_id)
                 if str(b["kunci"]) not in "%s %s" % (b["teks_soal"] or "", b["penyajian_json"] or "")]
    isi = re.sub(r"<(style|script)\b.*?</\1>", "", _halaman(server, sesi_id), flags=re.S | re.I)

    for kata in ("Caranya:", "Jawaban benar", "pembahasan", "Pembahasan", "malrule", "diagnosis", "skor"):
        assert kata not in isi, kata
    for k in kunci:
        if len(k) >= 6:
            assert k not in isi


def test_tanpa_sapaan_tampilan_lama_tanpa_pager(server):
    siswa_id, sesi_id = _sesi(server)
    with server.buka() as kon:
        isi = student_pages.halaman_kerja_baru(kon, siswa_id, sesi_id).decode()

    assert "kerja-nav-soal-st" not in isi and 'id="kerja-posisi"' not in isi and "Soal dari" not in isi


def test_tugas_guru_dan_tautan_tidak_memakai_pager(server):
    siswa_id, sesi_id = _sesi(server)
    with server.buka() as kon:
        tugas = student_pages.halaman_kerja_baru(kon, siswa_id, sesi_id, tugas_kirim=True, sapaan="Kak Mutia").decode()
        tautan = student_pages.halaman_kerja_baru(kon, siswa_id, sesi_id, akses_tautan=True, sapaan="Kak Mutia").decode()

    for isi in (tugas, tautan):
        assert "kerja-nav-soal-st" not in isi and "Soal dari" not in isi


def test_sapaan_guru_di_judul_ter_escape(server):
    siswa_id, sesi_id = _sesi(server)
    with server.buka() as kon:
        isi = student_pages.halaman_kerja_baru(kon, siswa_id, sesi_id, sapaan="Kak <b>X</b>").decode()

    assert "Soal dari Kak &lt;b&gt;X&lt;/b&gt;" in isi and "Soal dari Kak <b>X</b>" not in isi


def test_judul_memakai_sapaan_atau_gurumu():
    assert kerja_satu_soal.judul("Kak Mutia") == "Soal dari Kak Mutia"
    assert kerja_satu_soal.judul("") == "Soal dari gurumu"


def test_sesi_sudah_dikirim_menyebut_sampai_ke_guru(server):
    siswa_id, sesi_id = _sesi(server)
    with server.buka() as kon:
        database.tandai_selesai(kon, sesi_id)
        isi = student_pages.halaman_kerja_baru(kon, siswa_id, sesi_id, sapaan="Kak Mutia").decode()

    assert "Sudah sampai ke Kak Mutia." in isi


def test_post_simpan_dan_kirim_tidak_berubah(server):
    """Pager hanya tampilan: POST simpan sementara tetap diterima seperti sebelumnya."""
    siswa_id, sesi_id = _sesi(server)

    kode, _, _ = server.minta(f"/murid/kerjakan/{sesi_id}", auth=("feby", SANDI_MURID),
                              data={"aksi": "simpan", "flow_kosong": "1"})

    assert kode in (200, 303)


# --- perilaku JS di browser nyata -----------------------------------------------------------------

def _dump(tmp_path, html, skrip_uji):
    tmp_path.mkdir(parents=True, exist_ok=True)
    berkas = tmp_path / "halaman.html"
    berkas.write_text(html.replace("</body>", f"<script>{skrip_uji}</script></body>"), encoding="utf-8")
    hasil = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp_path / 'profil'}", "--no-first-run",
         "--virtual-time-budget=3000", "--dump-dom", berkas.as_uri()],
        capture_output=True, text=True, timeout=60)
    assert hasil.returncode == 0, hasil.stderr[-500:]
    return hasil.stdout


@butuh_chrome
def test_pager_menampilkan_satu_soal_dan_bergerak_maju_mundur(server, tmp_path):
    siswa_id, sesi_id = _sesi(server)
    isi = _halaman(server, sesi_id)
    n = _jumlah_kartu(isi)

    awal = _dump(tmp_path / "a", isi, "")
    maju = _dump(tmp_path / "b", isi, "document.querySelector('.kerja-nav-soal-st button.utama').click();")
    ujung = _dump(tmp_path / "c", isi, "for (var i=0;i<%d;i++){var b=document.querySelector('.kerja-nav-soal-st button.utama'); if(b&&!b.hidden)b.click();}" % n)

    assert f"Soal 1 dari {n}" in awal and awal.count("kerja-soal-st aktif") == 1
    assert f"Soal 2 dari {n}" in maju and maju.count("kerja-soal-st aktif") == 1
    assert f"Soal {n} dari {n}" in ujung
    # tombol kirim hanya di soal terakhir
    assert re.search(r'<button[^>]*hidden[^>]*value="selesai"|<button[^>]*value="selesai"[^>]*hidden', awal)
    assert not re.search(r'<button[^>]*hidden[^>]*value="selesai"|<button[^>]*value="selesai"[^>]*hidden', ujung)

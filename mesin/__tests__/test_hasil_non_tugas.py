"""5d-i (P5, keputusan Pemilik 2 Des): hasil sesi NON-tugas tidak lagi menampilkan skor/pembahasan di sisi anak.

Palang murid: anak hanya melihat "jawabanmu sudah diperiksa" (rute ini hanya untuk sesi yang sudah direview); kunci, benar/salah, pembahasan tetap tertutup.
Tugas guru (O1) tidak diubah. Sesi anak lain dan sesi belum direview tetap 404 identik tanpa efek.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import reports  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402

KATA_TERLARANG = (
    "Caranya", "Jawabanmu:", "jawaban benar", "Pembahasan", "pembahasan", "<svg",
    "malrule", "Kunci", "kunci", "diagnosis",
)


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


def _sesi_direview(server, nama="feby", direview=True):
    with server.buka() as kon:
        siswa_id = database.tambah_siswa(kon, nama, pemilik="guru")
    server.minta(
        f"/sesi-baru/{siswa_id}",
        auth=("guru", SANDI_GURU),
        data={"topik": "pola-bilangan", "profil_parameter": "P3"},
    )
    with server.buka() as kon:
        sesi_id = int(kon.execute(
            "SELECT id FROM sesi WHERE siswa_id = ? ORDER BY id DESC LIMIT 1",
            (siswa_id,),
        ).fetchone()["id"])
        baris = database.isi_sesi(kon, sesi_id)
        database.simpan_jawaban(kon, baris[0]["sesi_soal_id"],
                                jawaban=baris[0]["kunci"], cara="aku hitung")
        reports.diagnosa_murid(kon, sesi_id)
        database.tandai_selesai(kon, sesi_id)
        if direview:
            kon.execute("UPDATE sesi SET direview = datetime('now') WHERE id = ?", (sesi_id,))
    return sesi_id


def _teks_terlihat(html):
    """HTML tanpa blok style/script: nama kelas CSS (mis. hasil-skor-st) bukan teks untuk anak."""
    return re.sub(r"<(style|script)\b.*?</\1>", "", html, flags=re.S | re.I)


def _jumlah_baris(server, tabel):
    with server.buka() as kon:
        return kon.execute(f"SELECT COUNT(*) AS n FROM {tabel}").fetchone()["n"]


def test_hasil_non_tugas_direview_hanya_pesan_sudah_diperiksa(server):
    sesi_id = _sesi_direview(server)
    kode, isi, _ = server.minta(f"/murid/hasil/{sesi_id}", auth=("feby", SANDI_MURID))
    assert kode == 200
    assert "Jawabanmu sudah diperiksa" in isi
    assert "dibahas" in isi
    # sesi sudah direview: tidak boleh berkata seolah belum diperiksa
    assert "Nanti" not in isi and "memeriksanya" not in isi
    assert "Kembali ke beranda" in isi
    isi = _teks_terlihat(isi)
    for kata in KATA_TERLARANG:
        assert kata not in isi, kata


def test_hasil_non_tugas_tidak_membocorkan_jawaban_benar_atau_skor(server):
    sesi_id = _sesi_direview(server)
    with server.buka() as kon:
        kunci = [str(b["kunci"]) for b in database.isi_sesi(kon, sesi_id)]
    _, isi, _ = server.minta(f"/murid/hasil/{sesi_id}", auth=("feby", SANDI_MURID))
    isi = _teks_terlihat(isi)
    assert "benar dari" not in isi.lower()
    assert "skor" not in isi.lower()
    # kunci yang cukup panjang tidak boleh muncul sebagai teks (angka pendek bisa kebetulan)
    for k in kunci:
        if len(k) >= 6:
            assert k not in isi


def test_hasil_belum_direview_tetap_404_tanpa_pesan_terkirim(server):
    sesi_id = _sesi_direview(server, direview=False)
    kode, isi, _ = server.minta(f"/murid/hasil/{sesi_id}", auth=("feby", SANDI_MURID))
    assert kode == 404
    assert "Jawabanmu sudah diperiksa" not in isi


def test_hasil_sesi_anak_lain_404_identik_dan_tanpa_efek(server):
    sesi_id = _sesi_direview(server, nama="feby")
    with server.buka() as kon:
        database.tambah_siswa(kon, "tono", pemilik="guru")
    auth.tambah_akun("tono", SANDI_MURID, "murid", path=auth.BERKAS_SANDI)
    sebelum = _jumlah_baris(server, "sesi")
    kode_lain, isi_lain, _ = server.minta(f"/murid/hasil/{sesi_id}", auth=("tono", SANDI_MURID))
    kode_asing, isi_asing, _ = server.minta("/murid/hasil/987654", auth=("tono", SANDI_MURID))
    assert kode_lain == kode_asing == 404
    assert isi_lain == isi_asing
    assert _jumlah_baris(server, "sesi") == sebelum


def test_hasil_sesi_non_tugas_tanpa_pemilik_tidak_membaca_kunci_di_klien(server):
    """Halaman kerjakan (sebelum dikirim) tidak boleh memuat kunci/jawaban benar di HTML."""
    sesi_id = _sesi_direview(server, direview=False)
    with server.buka() as kon:
        # Kunci yang memang tertulis di soal/penyajian (mis. warna pada pola-bilangan) tidak bisa jadi bukti bocor.
        kunci = [str(b["kunci"]) for b in database.isi_sesi(kon, sesi_id)
                 if str(b["kunci"]) not in "%s %s" % (b["teks_soal"] or "", b["penyajian_json"] or "")]
    kode, isi, _ = server.minta(f"/murid/kerjakan/{sesi_id}", auth=("feby", SANDI_MURID))
    assert kode == 200
    bawah = isi.lower()
    assert 'name="kunci"' not in bawah
    assert "data-kunci" not in bawah
    assert "data-jawaban-benar" not in bawah
    for k in kunci:
        if len(k) >= 6:
            assert k not in isi

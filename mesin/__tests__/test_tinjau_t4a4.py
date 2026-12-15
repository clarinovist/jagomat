"""T4a-4: layar Tinjau guru (/sesi/<id>): lipatan Arti kode, tautan Tambah foto, label tombol,
dan invariant simpan tinjauan versus konfirmasi lewat HTTP.

Data sintetis. Harness mengikuti test_teacher_corrections.py.
"""
from __future__ import annotations

import html
import re

import pytest

import database
import teacher_pages
from http_test_kit import SANDI_GURU, ServerUji
from reports import KAMUS_ORTU
from test_teacher_corrections import FormKoreksi

AKUN_GURU = ("guru", SANDI_GURU)
JAWABAN_UJI = "Aku menghitung."
JUMLAH_KARTU_UJI = 2
RE_ARTI_KODE = re.compile(r'<details class="[^"]*koreksi-arti-kode-st[^"]*">(.*?)</details>', re.S)
RE_KARTU = re.compile(r'<article class="koreksi-kartu-st.*?</article>', re.S)


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Contoh", "P3", pemilik="guru")
        s.sesi = database.buat_sesi(kon, anak, seed=71, level="P3", jumlah_soal=1, format_jawaban="isian")
        butir = dict(database.isi_sesi(kon, s.sesi)[0])
        s.sid, s.kunci = butir["sesi_soal_id"], butir["kunci"]
        database.tandai_selesai(kon, s.sesi)
        anak_dua = database.tambah_siswa(kon, "Anak Contoh Dua", "P3", pemilik="guru")
        s.sesi_dua = database.buat_sesi(
            kon, anak_dua, seed=72, level="P3", jumlah_soal=JUMLAH_KARTU_UJI, format_jawaban="isian",
        )
        database.tandai_selesai(kon, s.sesi_dua)
    yield s
    s.berhenti()


def _isi_jawaban_awal(s, cara):
    data = {f"jwb_{s.sid}": s.kunci, f"cara_{s.sid}": cara, f"kode_{s.sid}": ""}
    with s.buka() as kon:
        teacher_pages.simpan_sesi(kon, s.sesi, data)


def _formulir(s):
    status, isi, _ = s.minta(f"/sesi/{s.sesi}", auth=AKUN_GURU)
    assert status == 200
    return FormKoreksi(isi, s.sesi).data


def _halaman_tinjau(s, sesi):
    status, isi, _ = s.minta(f"/sesi/{sesi}", auth=AKUN_GURU)
    assert status == 200
    return isi


def _kirim(s, data, jalur="/konfirmasi"):
    return s.minta(f"/sesi/{s.sesi}{jalur}", data=data, auth=AKUN_GURU)[0]


def _cara_tersimpan(s):
    with s.buka() as kon:
        return dict(database.isi_sesi(kon, s.sesi)[0])["cara"]


def _jumlah_konfirmasi(s):
    with s.buka() as kon:
        return kon.execute(
            "SELECT COUNT(*) FROM konfirmasi_hasil WHERE sesi_id = ?", (s.sesi,),
        ).fetchone()[0]


def _fingerprint_terakhir(s):
    with s.buka() as kon:
        baris = kon.execute(
            "SELECT fingerprint FROM konfirmasi_hasil WHERE sesi_id = ? ORDER BY id DESC LIMIT 1",
            (s.sesi,),
        ).fetchone()
    return baris[0] if baris else None


def test_simpan_tinjauan_sebelum_konfirmasi_tidak_membuat_bukti(server):
    # Arrange
    s = server
    _isi_jawaban_awal(s, JAWABAN_UJI)
    data = _formulir(s)
    data[f"cara_{s.sid}"] += " — catatan simpan"

    # Act
    kode = _kirim(s, data, "/tinjauan")

    # Assert
    assert kode == 200
    assert _cara_tersimpan(s).endswith("catatan simpan")
    assert _jumlah_konfirmasi(s) == 0


def test_simpan_tinjauan_setelah_konfirmasi_tidak_mengubah_bukti(server):
    # Arrange
    s = server
    _isi_jawaban_awal(s, JAWABAN_UJI)
    assert _kirim(s, _formulir(s)) == 200
    sebelum = (_jumlah_konfirmasi(s), _fingerprint_terakhir(s))
    data = _formulir(s)
    data[f"cara_{s.sid}"] += " — catatan setelah konfirmasi"

    # Act
    kode = _kirim(s, data, "/tinjauan")

    # Assert
    assert sebelum[0] == 1 and sebelum[1] is not None
    assert kode == 200
    assert _cara_tersimpan(s).endswith("catatan setelah konfirmasi")
    assert (_jumlah_konfirmasi(s), _fingerprint_terakhir(s)) == sebelum


def test_konfirmasi_menambah_tepat_satu_baris(server):
    # Arrange
    s = server
    _isi_jawaban_awal(s, JAWABAN_UJI)

    # Act
    kode = _kirim(s, _formulir(s))

    # Assert
    assert kode == 200
    assert _jumlah_konfirmasi(s) == 1


def test_konfirmasi_ulang_setelah_perubahan_menambah_tepat_satu_baris(server):
    # Arrange
    s = server
    _isi_jawaban_awal(s, JAWABAN_UJI)
    assert _kirim(s, _formulir(s)) == 200
    data = _formulir(s)
    data[f"cara_{s.sid}"] += " — revisi"

    # Act
    kode = _kirim(s, data)

    # Assert
    assert kode == 200
    assert _jumlah_konfirmasi(s) == 2


@pytest.mark.usefixtures("tata_letak_guru_lama")
def test_arti_kode_memuat_ketujuh_kode_dari_kamus_ortu(server):
    # Arrange / Act
    isi = _halaman_tinjau(server, server.sesi_dua)

    # Assert
    blok = RE_ARTI_KODE.search(isi)
    assert blok, "lipatan Arti kode tidak ada di layar Tinjau guru"
    teks = blok.group(1)
    assert "<summary>Arti kode</summary>" in teks
    assert teks.count("<li>") == len(KAMUS_ORTU) == 7
    for kode, sebutan, arti in KAMUS_ORTU:
        assert f"<b>{html.escape(kode)}</b>" in teks
        assert html.escape(sebutan) in teks
        assert html.escape(arti) in teks


@pytest.mark.usefixtures("tata_letak_guru_lama")
def test_tambah_foto_satu_tautan_per_kartu_menuju_lampiran(server):
    # Arrange
    sesi = server.sesi_dua

    # Act
    kartu = RE_KARTU.findall(_halaman_tinjau(server, sesi))

    # Assert
    assert len(kartu) == JUMLAH_KARTU_UJI
    for k in kartu:
        assert k.count(">Tambah foto</a>") == 1
        assert k.count(f'href="/sesi/{sesi}/lampiran"') == 1
    assert "Minta foto cara" not in _halaman_tinjau(server, sesi)
    assert server.minta(f"/sesi/{sesi}/lampiran", auth=AKUN_GURU)[0] == 200


def test_label_tinjau_memakai_simpan_tinjauan_dan_konfirmasi_hasil(server):
    # Arrange
    sesi = server.sesi_dua

    # Act
    isi = _halaman_tinjau(server, sesi)

    # Assert
    assert f'formaction="/sesi/{sesi}/tinjauan">Simpan tinjauan</button>' in isi
    assert f'formaction="/sesi/{sesi}/konfirmasi">Konfirmasi hasil</button>' in isi
    assert "Simpan draf" not in isi
    assert "Konfirmasi hasil sesi" not in isi


def test_label_konfirmasi_ulang_setelah_hasil_dikonfirmasi(server):
    # Arrange
    s = server
    _isi_jawaban_awal(s, JAWABAN_UJI)
    assert _kirim(s, _formulir(s)) == 200

    # Act
    isi = _halaman_tinjau(s, s.sesi)

    # Assert
    assert f'formaction="/sesi/{s.sesi}/konfirmasi">Konfirmasi ulang hasil</button>' in isi
    assert "Konfirmasi ulang hasil sesi" not in isi

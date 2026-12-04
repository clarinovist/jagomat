"""Sesi berjalan lintas event (butir 6, opsi A, keputusan Pemilik 4 Des 2026).

Anak punya sesi Latihan berjalan di event lama X, lalu ditugaskan ke event baru Y (X diarsipkan). Layar event baru harus
bersih (tanpa "Lanjutkan" sesi X) tanpa menutup X saat sekadar dibuka, termasuk dari halaman orang tua. Saat anak menekan
Mulai, sesi X dikumpulkan dengan jawaban yang ada (tetap tercatat di X) lalu sesi Y dirakit; satu sesi berjalan per anak.
Data sintetis di tmp_path.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_anak as A  # noqa: E402
import contest_home  # noqa: E402
import contest_pages as P  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_store as K  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
from test_contest_event_terpilih import Y_ID, _tambah_event_baru, _tugaskan  # noqa: E402
from test_contest_simulasi_http import T0, _mulai, _sesi, raw, s  # noqa: E402,F401
from test_orang_tua_kartu_lomba import _jawaban  # noqa: E402

X_ID = PK.PAKET_AKTIF.id
JAWAB_NOMOR = (1, 2, 3)


def _jawaban_tersimpan(s, sesi_id):
    with s.buka() as kon:
        return [tuple(b) for b in kon.execute("SELECT * FROM lomba_jawaban WHERE sesi_id = ? ORDER BY nomor", (sesi_id,))]


def _berjalan(s):
    with s.buka() as kon:
        return [b["id"] for b in kon.execute(
            "SELECT id FROM lomba_sesi WHERE siswa_id = ? AND status = 'berjalan'", (s.anak,))]


def _x_berjalan_lalu_pindah_ke_y(s):
    """Sesi X berjalan dengan tiga jawaban, lalu anak ditugaskan ke Y dan X diarsipkan."""
    x = _mulai(s)
    with s.buka() as kon:
        soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                           (x,)).fetchall()
        for baris in soal[:len(JAWAB_NOMOR)]:
            K.simpan_jawaban(kon, s.anak, x, baris["nomor"], _jawaban(baris, True), T0 + 10)
        _tambah_event_baru(kon)
        _tugaskan(kon, s.anak, Y_ID, T0 + 20)
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (X_ID,))
    s.jam.t = T0 + 60
    return x


# --- membuka layar tidak menutup apa pun --------------------------------------------------------

def test_layar_awal_event_baru_bersih_dan_sesi_lama_tidak_ditutup(s):
    x = _x_berjalan_lalu_pindah_ke_y(s)
    sebelum = _sesi(s, x)

    kode, _, isi = raw(s, P.ALAMAT_AWAL)

    assert kode == 200
    assert P.alamat_sesi(x).encode() not in isi and b"Lanjutkan" not in isi
    assert _sesi(s, x) == sebelum and sebelum["status"] == K.BERJALAN


def test_muat_ringkas_dan_kartu_beranda_tidak_menampilkan_sesi_event_lain(s):
    x = _x_berjalan_lalu_pindah_ke_y(s)

    with s.buka() as kon:
        ringkas = A.muat_ringkas(kon, s.anak, s.jam.t)
        kartu = contest_home.kartu_beranda(ringkas)

    assert ringkas.paket.id == Y_ID and ringkas.berjalan is None and ringkas.terisi == frozenset()
    assert "Lanjutkan" not in kartu and P.alamat_sesi(x) not in kartu
    assert _sesi(s, x)["status"] == K.BERJALAN


def test_kartu_orang_tua_tidak_menutup_sesi_anak(s, monkeypatch):
    monkeypatch.setattr(kartu_lomba, "nama_guru_pengubah", lambda _pengubah: "")
    x = _x_berjalan_lalu_pindah_ke_y(s)

    with s.buka() as kon:
        for baca_saja in (False, True):
            kartu_lomba.baca(kon, s.anak, s.jam.t, baca_saja=baca_saja)

    assert _sesi(s, x)["status"] == K.BERJALAN


# --- Mulai di event baru: sesi lama dikumpulkan, sesi baru dirakit -------------------------------

def test_mulai_di_event_baru_mengumpulkan_sesi_lama_dengan_jawabannya(s):
    x = _x_berjalan_lalu_pindah_ke_y(s)
    jawaban_x = _jawaban_tersimpan(s, x)

    y = _mulai(s)

    lama, baru = _sesi(s, x), _sesi(s, y)
    assert y != x
    assert (lama["status"], lama["selesai_epoch"], lama["paket_id"]) == ("dikumpul", T0 + 60, X_ID)
    assert _jawaban_tersimpan(s, x) == jawaban_x and len(jawaban_x) == len(JAWAB_NOMOR)
    assert (baru["status"], baru["paket_id"]) == (K.BERJALAN, Y_ID)
    assert _berjalan(s) == [y]


def test_sesi_lama_yang_batasnya_lewat_tercatat_waktu_habis_pada_batas(s):
    x = _x_berjalan_lalu_pindah_ke_y(s)
    batas = _sesi(s, x)["batas_epoch"]
    s.jam.t = batas + 5

    y = _mulai(s)

    lama = _sesi(s, x)
    assert (lama["status"], lama["selesai_epoch"]) == ("waktu_habis", batas)
    assert _berjalan(s) == [y]


def test_sesi_berjalan_event_yang_sama_tetap_dilanjutkan(s):
    pertama = _mulai(s)
    s.jam.t = T0 + 60

    kedua = _mulai(s, PK.MODE_SIMULASI)

    assert kedua == pertama and _sesi(s, pertama)["status"] == K.BERJALAN

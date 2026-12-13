"""Pilihan ganda 5 opsi (bank kelas SASMO): huruf dibatasi banyak pilihan soal, Corexis/OSN tetap 4 (A-D).

Guard store: "E" pada soal 4 pilihan ditolak tanpa tulis; pada soal 5 pilihan diterima dan dinilai. Halaman anak dan hasil
menampilkan kelima huruf. Data sintetis di DB sementara.
"""
from __future__ import annotations

import dataclasses
import random
from collections import Counter

import pytest

import contest_core as C
import contest_pages as P
import contest_session as S
import contest_store as T
import contest_templates
import database

SASMO = C.BANK_SASMO_KELAS[0]
SEKARANG = 1_800_000_000


def _soal_pg_osn(banyak_pengecoh=3):
    soal = next(s for s in (C.buat_soal(t, random.Random(2)) for t in contest_templates.katalog(C.BANK_OSN)
                            if t.jenis == C.JENIS_PG)
                if s.nilai is not None and s.nilai < 1000 and all(int(p.nilai) < 1000 for p in s.pengecoh))
    tambahan = tuple(C.Pengecoh(str(9000 + i), "sintetis") for i in range(banyak_pengecoh - 3))
    return dataclasses.replace(soal, pengecoh=soal.pengecoh + tambahan)


def test_jumlah_pilihan_per_bank():
    assert C.jumlah_pilihan(None) == C.jumlah_pilihan(C.BANK_LEVEL_1) == C.jumlah_pilihan(C.BANK_OSN) == 4
    assert all(C.jumlah_pilihan(b) == 5 and C.jumlah_pengecoh(b) == 4 for b in C.BANK_SASMO_KELAS)
    assert C.huruf_pilihan(4) == ("A", "B", "C", "D") and C.huruf_pilihan(5) == ("A", "B", "C", "D", "E")
    with pytest.raises(ValueError):
        C.huruf_pilihan(6)


def test_validasi_pengecoh_mengikuti_bank():
    empat, lima = _soal_pg_osn(3), _soal_pg_osn(4)
    C.validasi_soal(empat, C.BANK_OSN)
    C.validasi_soal(lima, SASMO)
    with pytest.raises(ValueError):
        C.validasi_soal(lima, C.BANK_OSN)
    with pytest.raises(ValueError):
        C.validasi_soal(empat, SASMO)


def test_susun_pilihan_lima_dan_posisi_seimbang_a_sampai_e():
    soal = _soal_pg_osn(4)
    for posisi in range(5):
        pilihan = C.susun_pilihan(soal, posisi, random.Random(posisi))
        assert len(pilihan) == 5 and pilihan[posisi] == soal.kunci
    with pytest.raises(ValueError):
        C.susun_pilihan(soal, 5, random.Random(0))
    with pytest.raises(ValueError):
        C.susun_pilihan(_soal_pg_osn(3), 4, random.Random(0))
    hitung = Counter(C.posisi_seimbang(15, random.Random(1), 5))
    assert set(hitung) == {0, 1, 2, 3, 4} and set(hitung.values()) == {3}


def test_perakit_tidak_mencampur_empat_dan_lima_pilihan():
    assert S._banyak_pilihan([_soal_pg_osn(4)] * 3) == 5
    assert S._banyak_pilihan([_soal_pg_osn(3)]) == 4
    with pytest.raises(ValueError):
        S._banyak_pilihan([_soal_pg_osn(3), _soal_pg_osn(4)])


def test_fokus_lintas_bank_tidak_mencampur_empat_dan_lima_pilihan():
    osn_pg = [t for t in contest_templates.katalog(C.BANK_OSN) if t.jenis == C.JENIS_PG][:3]
    osn_isian = [t for t in contest_templates.katalog(C.BANK_OSN) if t.jenis == C.JENIS_ISIAN][:1]
    sasmo_pg = [dataclasses.replace(t, id="sasmo_p3_" + t.id, bank=SASMO) for t in osn_pg[:2]]
    urut = sasmo_pg[:1] + osn_pg + osn_isian + sasmo_pg[1:]
    tersaring = S._satu_banyak_pilihan(urut)
    assert [t.id for t in tersaring] == [sasmo_pg[0].id, osn_isian[0].id, sasmo_pg[1].id]
    assert S._satu_banyak_pilihan(osn_pg + sasmo_pg) == osn_pg


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "lima.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


def _sesi_dengan_pilihan(kon, banyak):
    siswa = database.tambah_siswa(kon, "Anak Sintetis Lima", pemilik="guru")
    sesi = kon.execute(
        "INSERT INTO lomba_sesi(siswa_id, paket_id, seed, mulai_epoch, batas_epoch, selesai_epoch, status) "
        "VALUES (?, 'corexis_l1_matematika', 1, ?, ?, NULL, 'berjalan')", (siswa, SEKARANG, SEKARANG + 3600)).lastrowid
    pilihan = ["10", "20", "30", "40", "50"][:banyak]
    kon.execute(
        "INSERT INTO lomba_soal(sesi_id, nomor, template_id, topik, jenis, tingkat, tanda_tangan, parameter, teks, "
        "kunci, pilihan_json, posisi_kunci, pembahasan_json) VALUES (?, 1, 'sasmo_p3_x', 'aritmetika', 'pg', 1, 't', "
        "'{}', 'Soal sintetis', ?, ?, ?, '[\"langkah\"]')",
        (sesi, pilihan[-1], "[" + ",".join('"%s"' % p for p in pilihan) + "]", banyak - 1))
    return siswa, sesi


def _jawaban(kon, sesi):
    baris = kon.execute("SELECT jawaban FROM lomba_jawaban WHERE sesi_id = ? AND nomor = 1", (sesi,)).fetchone()
    return None if baris is None else baris[0]


def test_e_ditolak_tanpa_tulis_pada_soal_empat_pilihan(kon):
    siswa, sesi = _sesi_dengan_pilihan(kon, 4)
    with pytest.raises(T.JawabanTidakSah):
        T.simpan_jawaban(kon, siswa, sesi, 1, "E", SEKARANG + 5)
    assert _jawaban(kon, sesi) is None
    T.simpan_jawaban(kon, siswa, sesi, 1, "d", SEKARANG + 6)
    assert _jawaban(kon, sesi) == "D"


def test_e_diterima_dan_dinilai_pada_soal_lima_pilihan(kon):
    siswa, sesi = _sesi_dengan_pilihan(kon, 5)
    T.simpan_jawaban(kon, siswa, sesi, 1, "e", SEKARANG + 5)
    assert _jawaban(kon, sesi) == "E"
    pilihan = ["10", "20", "30", "40", "50"]
    assert T.benar(C.JENIS_PG, "50", pilihan, "E")
    assert not T.benar(C.JENIS_PG, "50", pilihan, "A")
    assert not T.benar(C.JENIS_PG, "40", pilihan[:4], "E")       # tanpa IndexError


def test_halaman_anak_menampilkan_lima_huruf(kon):
    siswa, sesi = _sesi_dengan_pilihan(kon, 5)
    soal = T.soal_untuk_anak(kon, siswa, sesi, 1)
    blok = P._blok_pilihan(soal)
    assert all(f">{h}<" in blok or f'value="{h}"' in blok for h in "ABCDE")

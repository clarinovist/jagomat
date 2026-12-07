"""Soal contoh kartu "Sering salah": deterministik per anak, jenis, dan hari WIB; murni tanpa DB."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_contoh as CC  # noqa: E402
import contest_core as C  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_templates  # noqa: E402

SEKARANG = 1_795_000_000                  # Rabu 18 Nov 2026, 18.06 WIB
JENIS = contest_templates.katalog()[0].id
BANYAK_ANAK = 20
BANYAK_HARI = 5


def test_contoh_sama_untuk_anak_jenis_dan_hari_yang_sama():
    hari = CC.hari_contoh(SEKARANG)

    assert C.tanda_tangan(CC.contoh_soal(JENIS, 7, hari)) == C.tanda_tangan(CC.contoh_soal(JENIS, 7, hari))


def test_contoh_berbeda_antar_anak_pada_hari_yang_sama():
    hari = CC.hari_contoh(SEKARANG)

    tanda = {CC.tanda_contoh(JENIS, anak, hari) for anak in range(1, BANYAK_ANAK + 1)}

    assert len(tanda) > 1


def test_contoh_berbeda_antar_hari_untuk_anak_yang_sama():
    tanda = {CC.tanda_contoh(JENIS, 7, CC.hari_contoh(SEKARANG + i * PK.DETIK_PER_HARI)) for i in range(BANYAK_HARI)}

    assert len(tanda) > 1


def test_hari_contoh_sama_sepanjang_hari_wib_dan_berganti_di_tengah_malam():
    awal = PK.awal_hari_wib(SEKARANG)

    assert CC.hari_contoh(awal) == CC.hari_contoh(awal + PK.DETIK_PER_HARI - 1)
    assert CC.hari_contoh(awal) != CC.hari_contoh(awal + PK.DETIK_PER_HARI)


def test_jenis_tak_dikenal_tidak_menghasilkan_contoh():
    assert CC.contoh_soal("jenis-tidak-ada", 7, 0) is None
    assert CC.tanda_contoh("jenis-tidak-ada", 7, 0) is None


def test_tanda_contoh_sama_dengan_tanda_tangan_soal_contoh_yang_dibuat():
    hari = CC.hari_contoh(SEKARANG)
    soal = CC.contoh_soal(JENIS, 7, hari)

    assert isinstance(soal, C.SoalLomba)
    assert CC.tanda_contoh(JENIS, 7, hari) == C.tanda_tangan(soal)


def test_contoh_menghindari_tanda_tangan_yang_dilarang():
    hari = CC.hari_contoh(SEKARANG)
    pertama = CC.contoh_soal(JENIS, 7, hari)
    pengganti = CC.contoh_soal(JENIS, 7, hari, frozenset({C.tanda_tangan(pertama)}))
    assert pengganti is not None and C.tanda_tangan(pengganti) != C.tanda_tangan(pertama)
    assert CC.tanda_contoh(JENIS, 7, hari, frozenset({C.tanda_tangan(pertama)})) == C.tanda_tangan(pengganti)


def test_semua_percobaan_bertabrakan_berarti_tanpa_contoh():
    hari = CC.hari_contoh(SEKARANG)
    template = {t.id: t for t in contest_templates.katalog()}[JENIS]
    semua = frozenset(C.tanda_tangan(C.buat_soal(template, random.Random(CC._seed(JENIS, 7, hari, n))))
                      for n in range(CC.MAKS_PERCOBAAN_CONTOH))
    assert CC.contoh_soal(JENIS, 7, hari, semua) is None

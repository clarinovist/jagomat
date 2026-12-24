"""Nomor penagihan di akun anak tidak ikut tersapu retensi selama orang tuanya masih memakai akun."""
import pytest

import database
from akun_ortu_kit import SANDI, WA, WA_LAIN, daftarkan
from test_akun_ortu_http import akun_anak, keluarga, minta, server, token_ortu  # noqa: F401

LAMA = "2020-01-01T00:00:00"


@pytest.fixture
def lama(server, keluarga):  # noqa: F811
    """Dua keluarga; aktivitas semua kontak dimundurkan."""
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis", kelas_sekolah=2)
    with database.buka() as kon:
        assert kon.execute("UPDATE kontak_akun SET aktivitas_terakhir = ?", (LAMA,)).rowcount == 2
    return lain


def aktivitas(hasil) -> str:
    with database.buka() as kon:
        return kon.execute("SELECT aktivitas_terakhir FROM kontak_akun WHERE id_akun = ?",
                           (akun_anak(hasil).id_akun,)).fetchone()[0]


def test_masuk_orang_tua_memajukan_kontak_anaknya_saja(server, keluarga, lama):  # noqa: F811
    kode, _, tajuk = minta(server, "/masuk", data={"nama": WA, "sandi": SANDI})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua")
    assert aktivitas(keluarga) > LAMA and aktivitas(lama) == LAMA


def test_mulai_mode_anak_memajukan_kontak(server, keluarga, lama):  # noqa: F811
    """Kembali dengan PIN menerbitkan sesi baru, jadi keluarga aktif bisa tidak pernah login ulang."""
    jalur = "/orang-tua/anak/%d/mulai" % keluarga.siswa_id
    kode, _, tajuk = minta(server, jalur, token=token_ortu(keluarga), data={})
    assert (kode, tajuk["Location"]) == (303, "/murid")
    assert aktivitas(keluarga) > LAMA and aktivitas(lama) == LAMA


def test_mulai_yang_ditolak_tidak_memajukan(server, keluarga, lama):  # noqa: F811
    jalur = "/orang-tua/anak/%d/mulai" % lama.siswa_id
    assert minta(server, jalur, token=token_ortu(keluarga), data={})[0] == 404
    assert aktivitas(keluarga) == aktivitas(lama) == LAMA

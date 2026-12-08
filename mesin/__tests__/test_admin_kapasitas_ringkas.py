"""Sorotan jam sore peta kapasitas (B3) dan ringkasan usulan jadwal tetap: fungsi murni, data sintetis."""
from datetime import date

import admin_kapasitas_ringkas as ringkas
import kapasitas as k

SEN, SEL, RAB, KAM, JUM, SAB, MIN = range(1, 8)
JAM_10 = 600
JAM_15 = 900
JAM_15_30 = 930
JAM_16 = 960
JAM_18 = 1080
SORE_SATU = "Sore hari kerja hampir penuh. Jam 15.00 di beberapa hari tinggal 0–2 guru kosong."


def _pekan(kosong_per_sel):
    """Peta pekan dari {(hari ISO, menit): jumlah guru kosong}. Sel yang tidak ada = tidak ada guru berjadwal."""
    return {sel: k.Sel(tuple("akun_%02d" % i for i in range(jumlah)), ()) for sel, jumlah in kosong_per_sel.items()}


def test_tanpa_sel_padat_tidak_ada_sorotan():
    # Arrange
    pekan = _pekan({(SEN, JAM_15): 3, (SEL, JAM_15): 5, (RAB, JAM_15): 4})

    # Act
    kalimat = ringkas.kalimat_sorotan(pekan)

    # Assert
    assert kalimat is None


def test_tiga_hari_kerja_padat_memunculkan_kalimat_sore():
    # Arrange
    pekan = _pekan({(SEN, JAM_15): 2, (SEL, JAM_15): 1, (RAB, JAM_15): 0})

    # Act
    kalimat = ringkas.kalimat_sorotan(pekan)

    # Assert
    assert kalimat == SORE_SATU


def test_dua_hari_padat_belum_cukup_untuk_sorotan():
    pekan = _pekan({(SEN, JAM_15): 0, (SEL, JAM_15): 0})

    assert ringkas.kalimat_sorotan(pekan) is None


def test_batas_tepat_dua_guru_kosong_dihitung_dan_tiga_tidak():
    # Arrange: hanya dua hari dengan <= 2 guru kosong, sisanya tepat 3
    tiga_tidak = _pekan({(SEN, JAM_15): 2, (SEL, JAM_15): 2, (RAB, JAM_15): 3, (KAM, JAM_15): 3})
    # Arrange: tiga hari dengan tepat 2 guru kosong
    tiga_ya = _pekan({(SEN, JAM_15): 2, (SEL, JAM_15): 2, (RAB, JAM_15): 3, (KAM, JAM_15): 2})

    # Act / Assert
    assert ringkas.kalimat_sorotan(tiga_tidak) is None
    assert ringkas.kalimat_sorotan(tiga_ya) == (
        "Sore hari kerja hampir penuh. Jam 15.00 di beberapa hari tinggal 2 guru kosong.")


def test_sabtu_dan_minggu_tidak_dihitung():
    pekan = _pekan({(SEN, JAM_15): 0, (SEL, JAM_15): 0, (SAB, JAM_15): 0, (MIN, JAM_15): 0})

    assert ringkas.kalimat_sorotan(pekan) is None


def test_sel_yang_tidak_ada_tidak_dihitung_sebagai_nol():
    # Rabu 15.00 tidak punya guru berjadwal: bukan "0 guru kosong", jadi hanya dua hari terhitung
    pekan = _pekan({(SEN, JAM_15): 1, (SEL, JAM_15): 1})

    assert ringkas.kalimat_sorotan(pekan) is None


def test_jam_berurutan_dikelompokkan_dan_jam_terpisah_disebut_terpisah():
    # Arrange
    pekan = _pekan({(hari, menit): 1 for hari in (SEN, SEL, RAB) for menit in (JAM_15, JAM_15_30, JAM_16, JAM_18)})

    # Act
    kalimat = ringkas.kalimat_sorotan(pekan)

    # Assert
    assert kalimat == (
        "Sore hari kerja hampir penuh. Jam 15.00–16.00 dan 18.00 di beberapa hari tinggal 1 guru kosong.")


def test_kelompokkan_berurutan_memisahkan_jam_yang_tidak_bersambung():
    assert ringkas.kelompokkan_berurutan([JAM_18, JAM_15, JAM_15_30, JAM_16]) == [
        [JAM_15, JAM_15_30, JAM_16], [JAM_18]]
    assert ringkas.kelompokkan_berurutan([]) == []


def test_jam_pagi_memakai_kata_pagi_dan_campuran_memakai_kata_netral():
    pagi = _pekan({(hari, JAM_10): 2 for hari in (SEN, SEL, RAB)})
    campur = _pekan({(hari, menit): 2 for hari in (SEN, SEL, RAB) for menit in (JAM_10, JAM_15)})

    assert ringkas.kalimat_sorotan(pagi).startswith("Pagi hari kerja hampir penuh.")
    assert ringkas.kalimat_sorotan(campur).startswith("Hari kerja hampir penuh. Jam 10.00 dan 15.00 ")


def test_ringkas_ubah_menggabungkan_selisih_dan_tanggal_mulai():
    # Arrange
    usulan = {"guru": "akun_" + "a" * 32, "nama": "Kak Bayu", "selisih": ["Hapus Jumat 16.00–17.00"],
              "mulai": date(2027, 1, 4), "dampak": "1 sesi terdampak: Kelompok Data (Jumat 16.00)"}

    # Act
    hasil = ringkas.ringkas_ubah(usulan)

    # Assert
    assert hasil == {"guru": "akun_" + "a" * 32, "nama": "Kak Bayu", "selisih": "Hapus Jumat 16.00–17.00",
                     "mulai": "4 Jan", "diajukan": "", "dampak": "1 sesi terdampak: Kelompok Data (Jumat 16.00)"}


def test_ringkas_ubah_tanpa_selisih_dan_dampak_belum_terhitung():
    usulan = {"guru": "akun_" + "a" * 32, "nama": "Kak Bayu", "selisih": [], "mulai": None, "dampak": None}

    hasil = ringkas.ringkas_ubah(usulan)

    assert hasil["selisih"] == "Tanpa perubahan jam" and hasil["mulai"] == "" and hasil["dampak"] is None


def test_ringkas_ubah_memuat_tanggal_pengajuan_wib_seperti_mockup():
    # Arrange: diajukan 30 Nov 2026 18.00 UTC = 1 Des 2026 01.00 WIB
    usulan = {"guru": "g1", "nama": "Guru Contoh", "selisih": ["tambah Rabu 15.00-17.00"], "mulai": date(2026, 12, 10),
              "dampak": "", "dibuat": "2026-11-30T18:00:00"}

    # Act
    hasil = ringkas.ringkas_ubah(usulan)

    # Assert
    assert hasil["diajukan"] == "1 Des"


def test_ringkas_ubah_tanpa_tanggal_pengajuan_mengosongkan_diajukan():
    # Arrange
    usulan = {"guru": "g1", "nama": "Guru Contoh", "selisih": [], "mulai": None, "dampak": "", "dibuat": None}

    # Act
    hasil = ringkas.ringkas_ubah(usulan)

    # Assert
    assert hasil["diajukan"] == ""

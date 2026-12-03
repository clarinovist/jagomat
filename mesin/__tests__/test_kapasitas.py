"""Aturan kapasitas guru (Fase 1 sisa mockup): blok 30 menit, sesi 60 menit, lintas hari, izin, pilih guru."""
from datetime import date

import kapasitas as k

G1 = "akun_" + "1" * 32
G2 = "akun_" + "2" * 32
SENIN = date(2026, 12, 7)  # Senin


def _peta(sesi=(), izin=(), blok=None):
    blok = blok if blok is not None else {G1: ((1, 900, 1080),), G2: ((1, 960, 1140), (3, 900, 1020))}
    return k.bangun(blok, sesi, izin)


def test_hari_pola_ke_iso_batas():
    assert k.hari_iso_dari_pola(0) == 1
    assert k.hari_iso_dari_pola(5) == 6
    for salah in (-1, 7, "1", True):
        try:
            k.hari_iso_dari_pola(salah)
        except ValueError:
            continue
        raise AssertionError(salah)


def test_kosong_di_dalam_blok_dan_luar_blok():
    peta = _peta()
    jam15 = k.ke_baku_wib(SENIN, 900)          # 15.00 WIB = 08.00 UTC
    assert jam15 == "2026-12-07T08:00:00"
    assert k.guru_kosong(peta, jam15, 60) == {G1}
    assert k.guru_kosong(peta, k.ke_baku_wib(SENIN, 960), 60) == {G1, G2}
    # 17.30-18.30 melewati akhir blok G1 (18.00)
    assert k.guru_kosong(peta, k.ke_baku_wib(SENIN, 1050), 60) == {G2}


def test_sesi_terisi_dan_bersentuhan_tepat():
    sesi = [(G1, k.ke_baku_wib(SENIN, 960), 60)]
    peta = _peta(sesi)
    assert G1 not in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 930), 60)   # irisan 30 menit
    assert G1 in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 900), 60)       # berakhir tepat 16.00
    assert G1 in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 1020), 60)      # mulai tepat 17.00


def test_durasi_sesi_nyata_dipakai_bukan_60():
    sesi = [(G1, k.ke_baku_wib(SENIN, 900), 90)]
    peta = _peta(sesi)
    assert G1 not in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 960), 60)


def test_izin_seharian_dan_hari_lain_tetap():
    peta = _peta(izin=[(G2, SENIN)])
    assert G2 not in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 960), 60)
    rabu = date(2026, 12, 9)
    assert G2 in k.guru_kosong(peta, k.ke_baku_wib(rabu, 900), 60)


def test_guru_tanpa_jadwal_tetap_tidak_pernah_kosong():
    peta = _peta(blok={G1: ((1, 900, 1080),)})
    assert G2 not in k.guru_kosong(peta, k.ke_baku_wib(SENIN, 960), 60)


def test_lintas_tengah_malam_wib_bukan_kosong():
    peta = _peta(blok={G1: ((1, 1320, 1440),)})
    assert k.guru_kosong(peta, k.ke_baku_wib(SENIN, 1380), 60) == {G1}
    assert k.guru_kosong(peta, k.ke_baku_wib(SENIN, 1410), 60) == frozenset()


def test_pilih_guru_paling_padat_dan_semua_pertemuan():
    rencana = [k.ke_baku_wib(SENIN, 960), k.ke_baku_wib(date(2026, 12, 14), 960)]
    peta = _peta()
    # G1: 180 menit kosong pekan itu; G2: 180+120 -> G1 lebih padat
    assert k.pilih_guru(peta, rencana, 60) == G1
    sibuk = _peta(sesi=[(G1, k.ke_baku_wib(date(2026, 12, 14), 960), 60)])
    assert k.pilih_guru(sibuk, rencana, 60) == G2
    assert k.pilih_guru(_peta(blok={}), rencana, 60) is None


def test_peta_pekan_sel_kosong_dan_terisi():
    peta = _peta(sesi=[(G2, k.ke_baku_wib(SENIN, 960), 60)])
    isi = k.peta_pekan(peta, SENIN)
    assert isi[(1, 960)].kosong == (G1,)
    assert isi[(1, 960)].terisi == (G2,)
    assert isi[(1, 900)].kosong == (G1,) and isi[(1, 900)].terisi == ()
    assert (2, 900) not in isi
    assert isi[(3, 900)].kosong == (G2,)


def test_menit_pekan_hitung_irisan_sesi():
    peta = _peta(sesi=[(G1, k.ke_baku_wib(SENIN, 1050), 60)])  # 17.30-18.30, irisan 30 menit
    assert k.menit_pekan(peta, G1, SENIN) == (180, 30)


def test_urut_jam_kosong_tersedikit_dan_terbanyak_berlawanan(monkeypatch):
    sisa = {G1: 120, G2: 300, "akun_" + "3" * 32: 60}
    monkeypatch.setattr(k, "sisa_menit_pekan", lambda peta, guru, senin: sisa[guru])
    assert k.urut_jam_kosong(None, sisa, SENIN) == ("akun_" + "3" * 32, G1, G2)
    assert k.urut_jam_kosong_terbanyak(None, sisa, SENIN) == (G2, G1, "akun_" + "3" * 32)


def test_urut_jam_kosong_terbanyak_seri_dipecah_id_guru(monkeypatch):
    monkeypatch.setattr(k, "sisa_menit_pekan", lambda peta, guru, senin: 100)
    assert k.urut_jam_kosong_terbanyak(None, (G2, G1), SENIN) == (G1, G2)

"""Tampilan Ketersediaan ikut mockup (2 Des): pil cari, label jam penuh, satu baris ringkas, peta dua kolom. Data sintetis."""
import re
from datetime import date

import admin_kapasitas_cari as cari_mod
import admin_kapasitas_pages as halaman
import admin_kapasitas_perguru as perguru

POLA_RADIO = re.compile(r'<input type="radio" name="(cj_\w+)" value="([^"]*)"( checked)?')
SENIN = date(2026, 12, 7)
STAT = {"guru_berjadwal": 0, "guru_aktif": 2, "jam_kosong": 0, "sesi_terisi": 0, "perlu_tindakan": 0,
        "rincian": "0 izin, 0 perubahan jadwal"}
GRID = {"guru": "akun_" + "a" * 32, "nama": "Guru Contoh", "blok": None, "token": "tok", "terisi": frozenset()}


def _view():
    return {"senin": SENIN, "hari_ini": SENIN, "stat": STAT, "peta": {}, "pilih": None, "guru": {}, "kelas": {},
            "izin": frozenset(), "baris_guru": [], "izin_html": "", "ubah": [], "jumlah_tindakan": 0,
            "sorotan": None, "daftar_guru": [], "guru_pilih": None, "grid": GRID, "cari_html": ""}


def _tercentang(isi):
    return {nama: nilai for nama, nilai, centang in POLA_RADIO.findall(isi) if centang}


def test_cari_jam_kosong_memakai_pil_bukan_select():
    isi = cari_mod.kartu(None, None, False, {})

    assert "<select" not in isi
    assert "<legend>Kelas</legend>" in isi and "<legend>Hari pertama</legend>" in isi and "<legend>Hari kedua</legend>" in isi


def test_pil_cari_bawaan_sama_dengan_select_lama_dan_lolos_urai():
    tercentang = _tercentang(cari_mod.kartu(None, None, False, {}))

    assert tercentang == {"cj_kelas": "1", "cj_a": "0", "cj_b": "2"}
    assert cari_mod.urai(tercentang) == cari_mod.Cari(1, 0, 2)


def test_pil_cari_menampilkan_pilihan_terakhir_dan_membawa_kueri_tersembunyi():
    isi = cari_mod.kartu(cari_mod.Cari(4, 1, 3), None, False, {"guru": "akun_x"})

    assert _tercentang(isi) == {"cj_kelas": "4", "cj_a": "1", "cj_b": "3"}
    assert '<input type="hidden" name="guru" value="akun_x">' in isi


def test_pil_cari_nilai_kelas_1_sampai_9_dan_hari_senin_sabtu():
    radio = POLA_RADIO.findall(cari_mod.kartu(None, None, False, {}))

    assert [nilai for nama, nilai, _c in radio if nama == "cj_kelas"] == [str(k) for k in range(1, 10)]
    assert {nilai for nama, nilai, _c in radio if nama in ("cj_a", "cj_b")} == {"0", "1", "2", "3", "4", "5"}


def test_grid_hanya_jam_penuh_yang_terlihat_dan_setengah_jam_untuk_pembaca_layar():
    isi = halaman.tabel_grid(())

    assert '<th scope="row">08.00</th>' in isi
    assert '<span class="admin-sr">08.30</span>' in isi
    assert '<th scope="row">08.30</th>' not in isi


def test_angka_pekan_jadi_satu_baris_tanpa_empat_kartu_angka():
    isi = halaman.halaman(_view())

    assert "admin-grid-stat" not in isi and 'class="admin-stat"' not in isi
    assert isi.count('class="admin-meta kap-ringkas"') == 1 and "Perlu tindakan 0 (0 izin, 0 perubahan jadwal)" in isi


def test_mode_per_jam_jadwal_tetap_di_kiri_dan_peta_di_kolom_kanan():
    isi = halaman.halaman(_view())

    assert 'class="admin-dua-kolom kap-dua-kolom"' in isi and 'class="kap-kolom"' in isi
    assert isi.index('id="h-grid"') < isi.index('id="h-peta"')


def test_kartu_jadwal_dan_cari_memakai_kelas_kap_kartu_untuk_padding_kepala():
    assert 'class="admin-kartu kap-kartu" aria-labelledby="h-grid"' in halaman.halaman(_view())
    assert 'class="admin-kartu kap-kartu kap-cari" aria-labelledby="h-cari"' in cari_mod.kartu(None, None, False, {})


def test_tabel_guru_dilipat_di_bawah_dan_tetap_ada():
    isi = halaman.halaman(_view())

    assert '<details class="kap-lipat"><summary>Semua guru pekan ini (0)</summary>' in isi
    assert 'aria-label="Guru pekan ini"' in isi


def test_kepala_peta_memuat_chip_mode_sebaris_dengan_judul_dan_kelas_di_bawahnya():
    isi = halaman.halaman(_view())

    assert '<div class="admin-kartu-kepala kap-kepala"><h2 id="h-peta">Peta kapasitas</h2>' in isi
    assert isi.index('aria-label="Tampilan peta"') < isi.index('aria-label="Saring kelas"') < isi.index('class="kap-nav"')


def test_per_guru_chip_mode_dan_kelas_ada_di_dalam_kartu_jadwal_semua_guru():
    isi = halaman.halaman(dict(_view(), tampil=perguru.Tampil(guru=True)))

    assert isi.count('aria-label="Tampilan peta"') == 1 and isi.count('aria-label="Saring kelas"') == 1
    assert isi.index('aria-labelledby="h-peta"') < isi.index('aria-label="Tampilan peta"') < isi.index('aria-label="Hari"')


def test_tombol_cari_jam_kosong_kecil_dan_kartu_memakai_kap_cari():
    isi = cari_mod.kartu(None, None, False, {})

    assert 'class="admin-tombol admin-tombol-kecil" type="submit">Cari jam kosong</button>' in isi
    assert 'class="admin-kartu kap-kartu kap-cari"' in isi

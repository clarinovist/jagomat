"""Ketersediaan dan Kurikulum ikut mockup (4 Des): sel jadwal tetap, kartu Perlu keputusan, butir CP SD tanpa soal.
Data sintetis; tanpa server dan tanpa basis data."""
from datetime import date

import admin_kapasitas_keputusan as keputusan
import admin_kapasitas_pages as halaman
import admin_kurikulum_merdeka_pages as kurikulum_ui
import admin_kurikulum_pages as peta_ui
import kurikulum_cp as cp
from admin_style import GAYA_ADMIN

SENIN = date(2026, 12, 7)
UBAH = {"nama": "Guru Contoh Budi", "guru": "akun_budi", "mulai": "10 Des", "selisih": "tambah Rabu 15.00–17.00"}
SELEKTOR_SEL = ".admin-kartu .admin-grid-ketersediaan input[type=checkbox]"
SELEKTOR_TERISI = ".admin-kartu .admin-grid-ketersediaan td.admin-grid-terisi input[type=checkbox]"


def _aturan(selektor: str) -> str:
    return next(baris for baris in GAYA_ADMIN.splitlines() if baris.startswith(selektor + " {"))


def _view() -> dict:
    stat = {"guru_berjadwal": 0, "guru_aktif": 2, "jam_kosong": 0, "sesi_terisi": 0, "perlu_tindakan": 0,
            "rincian": "0 izin, 0 perubahan jadwal"}
    return {"senin": SENIN, "hari_ini": SENIN, "stat": stat, "peta": {}, "pilih": None, "guru": {}, "kelas": {},
            "izin": frozenset(), "baris_guru": [], "izin_html": "", "ubah": [], "jumlah_tindakan": 0,
            "sorotan": None, "daftar_guru": [], "guru_pilih": None, "grid": None, "cari_html": ""}


def test_sel_jadwal_tetap_berbentuk_kotak_dan_tercentang_teal_penuh():
    aturan = _aturan(SELEKTOR_SEL)

    assert "appearance: none" in aturan and "width: 100%" in aturan
    assert "background: var(--admin-aksen)" in _aturan(SELEKTOR_SEL + ":checked")


def test_sel_terisi_tampil_pola_bukan_teal_penuh():
    assert "background: transparent" in _aturan(SELEKTOR_TERISI)
    assert "outline: 2px solid" in _aturan(SELEKTOR_SEL + ":focus-visible")


def test_sel_tercentang_tetap_terlihat_saat_forced_colors():
    baris = [b for b in GAYA_ADMIN.splitlines() if b.startswith("@media (forced-colors: active)") and SELEKTOR_SEL + ":checked" in b]

    assert len(baris) == 1 and "background: Highlight" in baris[0]


def test_ringkas_pekan_dilipat_di_dalam_semua_guru_bukan_di_atas():
    isi = halaman.halaman(_view())

    lipat = isi.index('<details class="kap-lipat"><summary>Semua guru pekan ini (0)</summary>')
    assert isi.count('class="admin-meta kap-ringkas"') == 1
    assert isi.index('class="admin-meta kap-ringkas"') > lipat


def test_kartu_perlu_keputusan_memakai_chip_di_luar_judul_dan_baris_antre():
    isi = keputusan.kartu({"menunggu": [], "ubah": [UBAH], "sesi": [], "jumlah": 1})

    assert '<h2 id="h-keputusan">Perlu keputusan</h2><span class="kap-tanda">1</span>' in isi
    assert '<li class="kap-antre"><span class="kap-tanda kap-usulan">● Usulan</span>' in isi


def test_kartu_perlu_keputusan_tidak_muncul_tanpa_keputusan():
    assert keputusan.kartu({"menunggu": [], "ubah": [], "sesi": [], "jumlah": 0}) == ""


def test_kartu_perlu_keputusan_jalur_pengajuan_memakai_kepala_dengan_chip_terpisah():
    isi = halaman.kartu_pengajuan("", [UBAH], 1)

    assert ('<div class="admin-kartu-kepala"><h2 id="h-pengajuan">Perlu keputusan</h2>'
            '<span class="kap-tanda">1</span></div>') in isi


def test_kepala_kurikulum_menampilkan_butir_cp_sd_tanpa_soal_dan_soal_dibuat_sebagai_kartu():
    isi = kurikulum_ui._kepala([], True, celah_sd=3, total_soal=2)

    assert "<span>Butir CP SD tanpa soal</span><strong>3</strong>" in isi
    assert "Fase D (kelas 7–9) di luar pilot" in isi
    assert "<span>Soal sudah dibuat</span><strong>2</strong>" in isi
    assert "cetakan aktif" not in isi


def test_kepala_kurikulum_tampil_tanda_strip_bila_celah_belum_dihitung():
    assert "<strong>—</strong>" in kurikulum_ui._kepala([], True, celah_sd=None, total_soal=None)


def test_butir_sd_tanpa_soal_dari_pemetaan_kosong_hanya_fase_a_sampai_c():
    hasil = peta_ui.butir_sd_tanpa_soal(())

    assert all(b.fase in ("A", "B", "C") for b in hasil)
    assert len(hasil) == sum(1 for b in cp.CAPAIAN if b.fase in ("A", "B", "C"))


import admin_penempatan_http as penhttp
import kelas_admin_pages as kap
import kelas_peserta
import paket_belajar_katalog as katalog


def _peserta(order_id, guru_id=None, nama_kelompok=None):
    return kelas_peserta.PesertaAktif(order_id, 48, katalog.KODE_PRIVATE, "Private", "2026-12-25T16:59:59", True,
                                      guru_id, nama_kelompok)


def test_blok_peserta_dengan_tempat_menampilkan_kolom_guru_atau_kelompok():
    isi = kap.blok_peserta([_peserta("kor_a", guru_id="akun_budi"), _peserta("kor_b", nama_kelompok="Mini Kelas 3 Sore")],
                           tempat={"kor_a": "Guru Contoh Budi", "kor_b": "Mini Kelas 3 Sore"})

    assert "Guru / kelompok" in isi and "Guru Contoh Budi" in isi and "Mini Kelas 3 Sore" in isi


def test_blok_peserta_tanpa_tempat_tampil_kolom_belum_ditempatkan():
    isi = kap.blok_peserta([_peserta("kor_a")])

    assert "Guru / kelompok" in isi and "Belum ditempatkan" in isi


def test_blok_peserta_tempat_kosong_tampil_chip_belum_ditempatkan():
    isi = kap.blok_peserta([_peserta("kor_a")], tempat={})

    assert '<td data-l="Guru / kelompok"><span class="admin-chip admin-chip-perhatian">Belum ditempatkan</span></td>' in isi


def test_tempat_peserta_utamakan_kelompok_lalu_guru_per_order():
    peserta = [_peserta("kor_a", guru_id="akun_budi"), _peserta("kor_b", nama_kelompok="Mini Kelas 3 Sore")]

    hasil = penhttp._tempat_peserta(peserta, {"akun_budi": "Guru Contoh Budi"})

    assert hasil == {"kor_a": "Guru Contoh Budi", "kor_b": "Mini Kelas 3 Sore"}

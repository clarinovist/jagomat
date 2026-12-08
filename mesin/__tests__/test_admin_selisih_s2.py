"""S2 (jalur B): selisih admin live vs mockup v75 yang ditutup fase ini.

Butir yang diuji:
1. Kelompok Mini: kolom Jadwal + kotak kursi CSS, tombol "+ Buat kelompok" di kepala halaman, antrean bukti
   tidak lagi di halaman ini.
2. Sakelar: satu tabel per area, blok "Yang aktif sekarang"/langkah transfer/stepper QRIS dibuang, simpan
   tetap per baris karena handler POST hanya menerima satu sakelar per kiriman.
3. Detail guru: Reset sandi/Keluarkan perangkat tidak dobel, kartu "Perlu perhatian", dua teks rusak.
4. Kurikulum: bar tab lama hilang, tabel per kelas empat kolom.
5. Detail anak: kode murid memakai kode `JM-` yang sudah ada, bukan nomor anak.
6. Daftar anak: tidak ada checkbox "Pilih" palsu (alur bulk tidak menerima pilihan dari tabel ini).

Data sintetis/pure render; tidak ada berkas nyata yang dibaca.
"""
from __future__ import annotations

import dataclasses
import re

import pytest

import admin_anak_pages as anak_ui
import admin_guru_akun as G
import admin_guru_baca as B
import admin_anak_baca as AB
import admin_usage_heatmap as heat
import admin_guru_rumah_pages as guru_ui
import admin_kurikulum_merdeka_pages as kur_ui
import admin_launch_pages as launch_ui
import admin_sakelar_pages as sak
import feature_switch as fs
import jadwal_admin_pages as mini_ui
import jadwal_dasar as jd
import pengaturan_les as pl

GURU = {"akun_" + "9" * 32: "guru-satu"}
TOKEN = {"csrf": "c", "tinjauan": "t"}


# --- 1. Kelompok Mini ----------------------------------------------------------------------

def _kelompok(terisi=2, kuota=5, awal="2026-11-28T02:00:00", **tambahan):
    dasar = {"id": "klp_" + "a" * 32, "nama": "Mini A", "lokasi": "https://zoom.us/j/1",
             "guru_id": "akun_" + "9" * 32, "kuota": kuota, "terisi": terisi,
             "berikut": "2026-11-28T02:00:00", "mulai_awal": awal}
    return {**dasar, **tambahan}


def test_jadwal_ringkas_dari_pertemuan_pertama_yang_sudah_dibaca():
    # 28 Nov 2026 = Sabtu; pertemuan kedua selalu +3 hari (Selasa), jam WIB 09.00.
    assert mini_ui.jadwal_ringkas(_kelompok()) == "Sab &amp; Sel 09.00"
    assert jd.tanggal_jam_wib("2026-11-28T02:00:00")[1] == "09:00"
    assert mini_ui.jadwal_ringkas(_kelompok(awal=None)) == mini_ui.STRIP
    assert mini_ui.jadwal_ringkas(_kelompok(awal="bukan-waktu")) == mini_ui.STRIP


def test_kotak_kursi_visual_dengan_angka_terisi_dan_kapasitas():
    isi = mini_ui.kotak_kursi(2, 5)
    assert isi.count('class="admin-kursi admin-kursi-isi"') == 2
    assert isi.count('class="admin-kursi"') == 3
    assert '<span class="admin-kursi-angka">2/5</span>' in isi
    assert 'aria-hidden="true"' in isi  # kotak dekoratif; angka tetap terbaca
    assert mini_ui.kotak_kursi("x", 5) == mini_ui.STRIP


def test_tabel_kelompok_memuat_kolom_jadwal_dan_kursi():
    isi = mini_ui.blok_daftar([_kelompok()], GURU, TOKEN)
    assert '<th scope="col">Jadwal</th>' in isi and 'data-l="Jadwal"' in isi
    assert "Sab &amp; Sel 09.00" in isi
    assert 'class="admin-kursi admin-kursi-isi"' in isi and "2/5" in isi


def test_tombol_buat_kelompok_pindah_ke_kepala_dan_tidak_dobel():
    kepala = mini_ui.aksi_kepala(GURU)
    assert "+ Buat kelompok" in kepala and 'href="%s"' % mini_ui.RUTE_BUAT in kepala
    assert "<form" not in kepala and 'name="reauth"' not in kepala
    assert "Buat kelompok + 8 pertemuan" in mini_ui.halaman_buat(TOKEN, GURU)
    daftar = mini_ui.blok_daftar([_kelompok()], GURU, TOKEN)
    assert "+ Buat kelompok" not in daftar


def test_antrean_bukti_tidak_lagi_di_halaman_kelompok_mini():
    """Antrean bukti ada di Kotak masuk (`admin_pembayaran_semua`); rute ini tetap tujuan PRG Setujui/Tolak."""
    assert mini_ui.umpan_hasil("Bukti disetujui. Paket langsung aktif.").count('role="status"') == 1
    assert mini_ui.umpan_hasil("") == ""
    import admin_pembayaran_semua as bayar_semua
    assert bayar_semua.JENIS_KELAS == "kelas"  # sumber Kotak masuk yang memuat bukti Paket Belajar


# --- 2. Sakelar ----------------------------------------------------------------------------

def _daftar():
    return tuple(fs.Sakelar(nama, False, 0, "env") for nama in fs.NAMA_SAKELAR)


def _bagian(daftar=None):
    return sak.bagian(_daftar() if daftar is None else daftar,
                      boleh=frozenset(fs.NAMA_SAKELAR), token=("csrf", "tinjauan"))


def test_satu_kartu_per_area_dan_bukan_satu_tabel_panjang():
    isi = _bagian().tabel
    assert isi.count('class="admin-kartu admin-sakelar-area"') == len(sak.AREA) and "<table" not in isi
    for _id, judul, _anggota in sak.AREA:
        assert 'id="%s"' % _id in isi and judul.replace("&", "&amp;") in isi
    assert 'id="sakelar"' in isi


def test_satu_form_untuk_semua_area_dan_perintah_tanpa_bagian_simpan_ditolak():
    """KP-36: satu form #form-sakelar untuk semua area; tinjauan lama satu-sakelar atau bagian asing ditolak."""
    import admin_sakelar_http as http_ui
    assert len(re.findall(r'<form id="form-sakelar"', _bagian().tabel)) == 1
    tinjauan_lama = {"data": {"target_id": "FUNNEL_AKTIF", "aktif": 1, "target_revisi": 0}}
    with pytest.raises(ValueError):
        http_ui._perintah(tinjauan_lama)
    tinjauan = {"data": {"section": sak.AKSI_SIMPAN, "item_ids": "FUNNEL_AKTIF:0:1"}}
    assert http_ui._perintah(tinjauan) == (("FUNNEL_AKTIF", 0, True),)


def test_halaman_sakelar_tanpa_ringkasan_aktif_langkah_transfer_dan_stepper_qris():
    ringkas = {"admin": "Siap", "pembayaran": "Terkonfigurasi", "backup": "Belum terverifikasi",
               "backup_cutoff": None, "dukungan_config": None,
               "pembayaran_config": {"tahap": "checkout", "revisi": 3},
               "pembayaran_kesiapan": {"provider_produksi": True, "callback": False,
                                       "recovery": False, "kebijakan": False}}
    isi = launch_ui.operasional(ringkas, "", "", sakelar=_bagian(), status_rekening="terisi")
    for hilang in ("Yang aktif sekarang", 'id="ringkasan"', 'id="buka-transfer"',
                   'class="admin-stepper"', 'aria-current="step"'):
        assert hilang not in isi, hilang
    # Aksi yang dulu ada di blok itu tetap punya tempat: qris, rekening, baris sakelar, kesiapan.
    for masih in ('id="pembayaran"', 'id="kesiapan"', 'id="sakelar"', 'id="s-funnel_aktif"'):
        assert masih in isi, masih


# --- 3. Detail guru ------------------------------------------------------------------------

def _ringkas_lembaga(peran=None, lembaga=None):
    return G.GuruRingkas("akun_" + "9" * 32, "Guru Uji", G.ASAL_ADMIN, lembaga, peran, 1, 2, None)


def _detail(*, lembaga=None, peran=None, jadwal=None, jadwal_menunggu=False, sinyal=None,
            nonaktif=False):
    baris = B.BarisGuru("akun_" + "9" * 32, "Guru Uji", G.ASAL_ADMIN, lembaga, peran, None, 1,
                        jadwal, jadwal_menunggu, sinyal, None, nonaktif)
    return B.DetailGuru(
        guru=_ringkas_lembaga(peran, lembaga), baris=baris, anak=(), total_anak=0, pemakaian=None,
        sinyal=sinyal, jadwal=jadwal, jadwal_menunggu=jadwal_menunggu, jadwal_tersedia=True,
        kelas=None, kelas_tersedia=True, honor_aktif=False, honor=None, honor_riwayat=(),
        rekening=None, jurnal=(), gagal_jurnal=False, ruang_kelas=None,
    )


def test_chip_lembaga_inline_di_subjudul_kepala_bukan_baris_terpisah():
    """G3-36 (mockup): "[chip lembaga] · kelas … · aktif …" di subjudul; badan detail tanpa baris chip sendiri."""
    import admin_pages
    data = _detail(lembaga="Lembaga <Uji>", peran=G.PERAN_KOORDINATOR)
    sub = guru_ui.kepala_sub_html(data)
    assert sub.endswith(" · semua kelas · aktif —") and "Lembaga &lt;Uji&gt;" in sub and "<Uji>" not in sub
    badan = guru_ui.render_detail(data, boleh_aksi=False, peta_nama={})
    assert 'aria-label="Status guru"' not in badan
    halaman = admin_pages.halaman_admin("guru", badan, pengguna="admin-uji", judul="Guru Uji",
                                        subjudul="tidak dipakai", subjudul_html=sub).decode()
    assert '<p class="admin-sub">%s</p>' % sub in halaman and "tidak dipakai" not in halaman


def test_subjudul_teks_biasa_tetap_di_escape():
    import admin_pages
    halaman = admin_pages.halaman_admin("guru", "", pengguna="admin-uji", judul="J", subjudul="<b>x</b>").decode()
    assert "&lt;b&gt;x&lt;/b&gt;" in halaman


def test_perlu_perhatian_kosong_tampil_keadaan_tenang():
    isi = guru_ui.render_detail(_detail(lembaga="Lembaga Uji", peran=G.PERAN_KOORDINATOR,
                                        jadwal="Sen 16.00", sinyal="stabil"),
                                boleh_aksi=False, peta_nama={})
    kartu = isi.split("Perlu perhatian", 1)[1].split("</section>", 1)[0]
    # Mockup: kartu tetap tampil di sebelah Kontak, dengan satu kalimat bila tidak ada butir.
    assert "Tidak ada yang perlu ditangani" in kartu
    assert "admin-perjalanan" not in kartu


def test_perlu_perhatian_memuat_butir_yang_datanya_sudah_dibaca():
    isi = guru_ui.render_detail(_detail(sinyal=heat.SINYAL_TURUN), boleh_aksi=True,
                                lembaga=[(1, "Lembaga Uji", "c", "t")], peta_nama={})
    sebelum, kartu = isi.split("Perlu perhatian", 1)
    # Mockup: "Belum masuk lembaga" adalah banner di atas Ringkasan, bukan butir Perlu perhatian.
    assert B.COPY_TANPA_LEMBAGA in sebelum and B.COPY_TANPA_LEMBAGA not in kartu
    assert 'action="/admin/lembaga/anggota"' in sebelum
    assert 'name="csrf" value="c"' in sebelum and 'name="tinjauan" value="t"' in sebelum
    assert 'name="reauth"' in sebelum
    assert "Jadwal tetap belum diisi" in kartu
    assert "Pemakaian turun" in kartu


def test_reset_sandi_dan_keluarkan_perangkat_hanya_sekali():
    data = _detail(lembaga="Lembaga Uji", peran=G.PERAN_KOORDINATOR, jadwal="Sen 16.00")
    kepala = guru_ui.aksi_kepala(data, boleh_aksi=True)
    isi = guru_ui.render_detail(data, boleh_aksi=True, peta_nama={})
    halaman = kepala + isi
    assert halaman.count("Reset sandi") == 1 and halaman.count("Keluarkan perangkat") == 1
    # Satu tempat: aksi kepala (kanan atas), bukan juga di kartu Tindakan.
    assert "Reset sandi" in kepala and "Reset sandi" not in isi
    # Aksi lain di kartu Tindakan tidak hilang (guru pemilik lembaga: hapus login ditahan, nonaktif ditahan).
    assert "Hapus login tidak tersedia" in isi and "Nonaktifkan tidak tersedia" in isi
    assert "Lihat jurnal status" in isi


def test_teks_rusak_kelas_semua_kelas_dan_belum_diisi_berlaku():
    assert "kelas Semua kelas" not in guru_ui.ringkas_kepala(_detail(lembaga="Lembaga Uji"))
    assert guru_ui.ringkas_kepala(_detail(lembaga="Lembaga Uji")) == "semua kelas · aktif —"
    isi = guru_ui.render_detail(_detail(lembaga="Lembaga Uji", peran=G.PERAN_KOORDINATOR),
                                boleh_aksi=False, peta_nama={})
    assert "Belum diisi berlaku" not in isi
    assert re.search(r"Jadwal tetap</h2><div><strong>Belum diisi</strong><span>belum diatur</span>", isi)


# --- 4. Kurikulum --------------------------------------------------------------------------

def test_kurikulum_tanpa_bar_tab_lama_dan_tetap_menautkan_detail_cp():
    isi = kur_ui.halaman((), True, False, kelas_aktif=1)
    assert 'class="admin-tab"' not in isi and "admin-tab-baris" not in isi
    assert ('href="%s"' % kur_ui.RUTE_DETAIL_CP) in isi
    assert 'role="tablist"' in isi  # tab KELAS (1-6) tetap ada, bukan tab bagian lama


def test_kurikulum_tabel_empat_kolom():
    """S2 empat kolom, ditambah Variasi dan Dipakai atas keputusan Pemilik 6 Des."""
    assert kur_ui.KOLOM == ("Bab", "Jenis soal", "Variasi", "Dipakai", "Status", "Aksi")
    isi = kur_ui.halaman((), True, False, kelas_aktif=1)
    for kolom in kur_ui.KOLOM:
        assert '<th scope="col">%s</th>' % kolom in isi


# --- 5. Detail anak ------------------------------------------------------------------------

def _baris_anak(kode=None):
    return AB.BarisAnak(7, "Anak Uji", kode, 3, "P3", "orang-tua", 0, AB.PAKET_TANPA, None, None,
                        None, None, None, None, None)


def test_kode_murid_memakai_kode_jm_yang_sudah_ada_bukan_nomor_anak():
    import kode_murid
    contoh = kode_murid.buat_kode()
    assert kode_murid.kode_sah(contoh)
    assert anak_ui._kode_kelas(_baris_anak(contoh)) == contoh
    assert anak_ui._kode_kelas(_baris_anak(None)) == "Anak #7"
    assert anak_ui.COPY_KODE_BELUM == "Belum dibuat"


# --- 6. Daftar anak ------------------------------------------------------------------------

def test_daftar_anak_punya_kolom_pilih_yang_masuk_alur_bulk_yang_sama():
    """S3: kolom Pilih mengirim pilihan ke POST /admin/bulk/pilih lewat token halaman dari penerbit yang sama."""
    import inspect

    import admin_bulk_http
    sumber = inspect.getsource(admin_bulk_http)
    assert 'action="/admin/bulk/pilih"' in sumber and "halaman_token" in sumber
    baris = inspect.getsource(anak_ui._baris_anak)
    assert 'data-l="Pilih"' in baris and "_sel_pilih" in baris
    assert 'type="checkbox"' in inspect.getsource(anak_ui._sel_pilih)
    form = inspect.getsource(anak_ui._form_pilih)
    assert 'action="/admin/bulk/pilih"' in form and 'name="halaman_token"' in form
    assert 'name="mode" value="tambah"' in form


def test_kepala_detail_memuat_tanggal_aktif_terakhir():
    data = _detail(lembaga="Lembaga Uji")
    baris = dataclasses.replace(data.baris, aktivitas_terakhir="2026-12-04T10:05:00")
    aktif = dataclasses.replace(data, baris=baris)
    assert guru_ui.ringkas_kepala(aktif) == "semua kelas · aktif 4 Des 2026"

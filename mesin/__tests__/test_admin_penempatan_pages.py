"""Penempatan murid Fase A (sisa mockup): render murni, batas bulan WIB, persen otomatis, cari, dan aturan kode.

Data sintetis. Pembaca yang menyentuh berkas diuji dengan latihan.db sementara; render diuji dengan view-model buatan.
"""
import re
import sqlite3
from types import SimpleNamespace

import admin_penempatan_calon as calon
import admin_penempatan_pages as pages
import database
import jadwal_private_pola_aturan as pola
import kode_murid
import penempatan_baca as pb

TOKEN = {"csrf": "c", "tinjauan": "t"}


def _murid(**ubah) -> dict:
    murid = {"kode": "JM-K7P-4QX", "nama": "Raka", "kelas": "Kelas 4", "paket": "Private", "sesi": "",
             "guru": "", "guru_kelas": "", "jadwal": "", "riwayat": [], "token_kode": None, "ganti": None}
    murid.update(ubah)
    return murid


def _kasus(**ubah) -> dict:
    kasus = {"jenis_kelas": "belum", "jenis_label": "Belum berjadwal", "nama": "Anak", "kelas": "", "kode": None,
             "paket": "Private", "alasan": "Belum pilih jadwal", "batas": "", "pilihan": [], "tanpa_jam": False,
             "token_kunci": None, "href_kelompok": "", "token_tutup": None, "calon": []}
    kasus.update(ubah)
    return kasus


def _vm(**ubah) -> dict:
    vm = {"stat": {"total": 0, "otomatis": 0, "persen": 0, "antrean": 0, "ganti": 0, "sejak": "1 Des"},
          "cari": {"q": "", "hasil": []}, "kasus": [],
          "murid_baru": {"bulan": "November", "jumlah": 0, "baris": []},
          "log": {"asal": "semua", "baris": [], "tampil": 0, "jumlah": 0}}
    vm.update(ubah)
    return vm


def _latihan_sementara(tmp_path, monkeypatch, siswa) -> None:
    path = tmp_path / "latihan.db"
    kon = sqlite3.connect(path)
    kon.execute("CREATE TABLE siswa (id INTEGER PRIMARY KEY, nama TEXT)")
    kon.executemany("INSERT INTO siswa (id, nama) VALUES (?, ?)", siswa)
    kon.commit()
    kon.close()
    monkeypatch.setattr(database, "BAWAAN", str(path))


# --- persen dan batas bulan WIB ---------------------------------------------------------------------

def test_persen_otomatis_nol_saat_belum_ada_penempatan():
    # Arrange: belum ada penempatan bulan ini
    otomatis, total = 0, 0
    # Act
    persen = pb.persen_otomatis(otomatis, total)
    # Assert
    assert persen == 0


def test_persen_otomatis_dibulatkan_ke_bilangan_bulat():
    assert pb.persen_otomatis(1, 3) == 33
    assert pb.persen_otomatis(2, 3) == 67
    assert pb.persen_otomatis(9, 12) == 75


def test_awal_bulan_wib_sebelum_pukul_nol_nol_masih_bulan_lama():
    assert pb.awal_bulan_utc("2026-10-31T16:59:59") == "2026-09-30T17:00:00"


def test_awal_bulan_wib_tepat_pukul_nol_nol_sudah_bulan_baru():
    assert pb.awal_bulan_utc("2026-10-31T17:00:00") == "2026-10-31T17:00:00"


def test_awal_bulan_wib_di_tengah_bulan_jatuh_di_hari_satu_utc_sebelumnya():
    assert pb.awal_bulan_utc("2026-11-01T06:59:59") == "2026-10-31T17:00:00"


# --- label jadwal dan cari --------------------------------------------------------------------------

def test_teks_jadwal_sama_dengan_teks_pilihan_kunci_jadwal():
    # Arrange: Senin dan Rabu pukul 16.00 WIB (09.00 UTC)
    mulai = ["2026-11-02T09:00:00", "2026-11-04T09:00:00"]
    # Act
    teks = pb.teks_jadwal(mulai)
    # Assert
    assert teks == pola.teks_pola(0, 2, "16:00")


def test_teks_jadwal_kosong_bila_belum_ada_pertemuan():
    assert pb.teks_jadwal([]) == ""


def test_kode_contoh_pencarian_huruf_kecil_tanpa_strip_dikenali():
    assert kode_murid.normal("k7p4qx") == "JM-K7P-4QX"
    assert kode_murid.normal("JM-P2X-7KB") == "JM-P2X-7KB"
    assert kode_murid.normal("2290") is None
    assert kode_murid.normal("Tara") is None


def test_cari_nama_tetap_jalan_saat_kode_tidak_ada(tmp_path, monkeypatch):
    # Arrange: nama 6 huruf yang semuanya ada di alfabet kode, tanpa tabel kode murid
    _latihan_sementara(tmp_path, monkeypatch, [(1, "Rendra")])
    # Act
    hasil = pb.cari("Rendra", [])
    # Assert
    assert hasil == [1]


def test_identitas_hanya_memuat_nama_kode_dan_kelas(tmp_path, monkeypatch):
    _latihan_sementara(tmp_path, monkeypatch, [(1, "Anak Satu")])
    info = pb.identitas([1])
    assert set(info[1]) == {"nama", "kode", "kelas"}
    assert info[1]["nama"] == "Anak Satu" and info[1]["kode"] is None


# --- aturan kode dan tempat kode tertera -----------------------------------------------------------

def test_aturan_kode_memakai_alfabet_dan_panjang_nyata():
    aturan = pages.ringkas_aturan()
    assert aturan["jumlah_karakter"] == len(kode_murid.ALFABET) == 31
    assert aturan["tanpa"] == ["0", "1", "I", "L", "O"]
    assert aturan["kombinasi"] == 31 ** 6 == 887503681
    assert aturan["juta"] == 887


def test_kode_tertera_hanya_di_tempat_yang_menampilkan_kode():
    assert len(pages.KODE_TERTERA) == 5
    assert "Laporan Peta Kemampuan" not in pages.KODE_TERTERA


# --- render: escape, kartu, antrean, log -----------------------------------------------------------

def test_halaman_escape_nama_dan_isian_cari():
    murid = _murid(nama="<script>a</script>", token_kode=TOKEN)
    html = pages.halaman(_vm(cari={"q": "<b>x</b>", "hasil": [murid]}))
    assert "<script>a</script>" not in html and "&lt;script&gt;a&lt;/script&gt;" in html
    assert "<b>x</b>" not in html and "&lt;b&gt;x&lt;/b&gt;" in html


def test_riwayat_hanya_memuat_butir_yang_dikirim():
    murid = _murid(riwayat=["2 Nov 09.00 · Ditempatkan ke Kak Mutia"])
    html = pages.halaman(_vm(cari={"q": "JM-K7P-4QX", "hasil": [murid]}))
    assert "Ditempatkan ke Kak Mutia" in html and "Guru diganti admin" not in html


def test_usul_pindah_tidak_menampilkan_form_kunci_jadwal():
    usul = _kasus(jenis_kelas="usul", jenis_label="Usul pindah dari guru", alasan="Usul guru: pindah kelompok",
                  paket="Mini Class", href_kelompok=HREF_MINI, token_tutup=TOKEN)
    html = pages.halaman(_vm(kasus=[usul]))
    assert 'name="pilihan"' not in html
    assert "Tempatkan ke kelompok" in html and "Tandai selesai" in html


ORDER_MINI = "kor_" + "ab" * 16
HREF_MINI = "/admin/kelas/verifikasi?order=" + ORDER_MINI


def test_tempatkan_ke_kelompok_menaut_detail_order_mini():
    # Arrange: kasus Mini belum ditempatkan; view-model sudah membentuk tujuan dari order_id
    kasus = _kasus(paket="Mini Class", href_kelompok=HREF_MINI)
    # Act
    html = pages.halaman(_vm(kasus=[kasus]))
    # Assert: tautan ke detail order (yang memuat form kelompok), bukan rute daftar kelompok tanpa ?id=
    assert '<a class="admin-tombol admin-tombol-kecil" href="%s">Tempatkan ke kelompok</a>' % HREF_MINI in html
    assert "+ Buat kelompok" in html
    assert 'href="/admin/kelas/kelompok"' not in html


def test_tautan_tempatkan_ke_kelompok_meng_escape_tujuan():
    # Arrange: tujuan dengan karakter khusus tidak boleh keluar dari atribut href
    kasus = _kasus(paket="Mini Class", href_kelompok='/admin/kelas/verifikasi?order=x"><script>')
    # Act
    html = pages.halaman(_vm(kasus=[kasus]))
    # Assert
    assert "<script>" not in html and "&quot;&gt;&lt;script&gt;" in html


def test_kasus_private_tanpa_tautan_tempatkan_ke_kelompok():
    # Arrange: Private tidak punya kelompok; view-model memberi tujuan kosong
    kasus = _kasus(paket="Private", href_kelompok="")
    # Act
    html = pages.halaman(_vm(kasus=[kasus]))
    # Assert
    assert "Tempatkan ke kelompok" not in html


def test_jam_penuh_dicoret_dan_bertulisan_penuh_dan_tidak_di_pilihan():
    pilihan = [{"kode": "1-3-15:00", "label": "Senin & Rabu pukul 15.00 WIB", "penuh": True, "hampir": False},
               {"kode": "1-3-17:00", "label": "Senin & Rabu pukul 17.00 WIB", "penuh": False, "hampir": False}]
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=pilihan, token_kunci=TOKEN)]))
    assert "pen-pilihan-penuh" in html and "(penuh)" in html
    assert 'name="pilihan" value="1-3-17:00"' in html and 'name="pilihan" value="1-3-15:00"' not in html


def test_chip_jam_dibatasi_dan_menyebut_sisanya():
    pilihan = [{"kode": "0-2-%d:00" % (9 + i), "label": "Senin & Rabu pukul %d.00 WIB" % (9 + i), "penuh": False,
                "hampir": False} for i in range(12)]
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=pilihan, token_kunci=TOKEN)]))
    assert "+4 lainnya" in html


def test_tanpa_jam_menampilkan_pesan_dan_tanpa_form():
    html = pages.halaman(_vm(kasus=[_kasus(tanpa_jam=True)]))
    assert "Tidak ada jam guru kosong" in html and 'name="pilihan"' not in html


def test_caption_log_jujur_saat_dibatasi_maks_log():
    baris = [{"waktu": "2026-11-27T06:13:00", "kode": "JM-B4G-8WE", "nama": "Salsa", "kelas": "Kelas 3",
              "paket": "Private", "jadwal": "Senin & Kamis pukul 15.00 WIB", "guru": "Kak Dimas",
              "guru_kelas": "Kelas 3–6", "oleh_otomatis": True}]
    html = pages.halaman(_vm(log={"asal": "semua", "baris": baris, "tampil": 1, "jumlah": 12}))
    assert "Menampilkan 1 dari 12 penempatan bulan ini. CSV memuat semua baris sesuai tab." in html


def test_log_kosong_menyebut_asal_yang_dipilih():
    html = pages.halaman(_vm(log={"asal": "otomatis", "baris": [], "tampil": 0, "jumlah": 0}))
    assert "Tidak ada penempatan bulan ini dengan asal ini." in html


def test_tab_asal_mempertahankan_kueri_cari():
    murid = _murid(token_kode=TOKEN)
    html = pages.halaman(_vm(cari={"q": "Raka", "hasil": [murid]},
                             log={"asal": "semua", "baris": [], "tampil": 0, "jumlah": 0}))
    assert "?asal=otomatis&amp;q=Raka" in html


def test_tab_asal_hanya_tiga_nilai_dan_menandai_yang_aktif():
    assert pb.ASAL_TAB == ("semua", "otomatis", "admin")
    html = pages.halaman(_vm(log={"asal": "admin", "baris": [], "tampil": 0, "jumlah": 0}))
    assert 'href="/admin/kelas/penempatan-murid?asal=admin" aria-current="true"' in html


def test_waktu_pendek_tampil_dalam_wib():
    assert pages.waktu_pendek("2026-11-27T06:13:00") == "27 Nov 13.13"


def test_kartu_persen_nol_tanpa_bagi_nol():
    html = pages.halaman(_vm())
    assert "<strong>0%</strong><span>tanpa disentuh admin</span>" in html


def test_halaman_tanpa_pola_nomor_wa():
    html = pages.halaman(_vm(cari={"q": "2290", "hasil": [_murid(token_kode=TOKEN)]}))
    assert not re.search(r"\b0\d{9,12}\b|\+62|628\d{6,}", html)


def test_kartu_murid_baru_bulan_ini_tampil():
    html = pages.halaman(_vm(murid_baru={
        "bulan": "November", "jumlah": 1,
        "baris": [{"nama": "Raka", "kode": "JM-K7P-4QX", "paket": "Private", "jadwal": "Belum berjadwal"}]}))
    assert "Murid baru November, sudah bayar kelas" in html
    assert "JM-K7P-4QX" in html and "Belum berjadwal" in html


def test_tombol_kirim_pilihan_jam_penuh_lewat_wa():
    kasus = _kasus(wa_pilihan="https://wa.me/6281234567890?text=Halo")
    html = pages.halaman(_vm(kasus=[kasus]))
    assert "Kirim pilihan ke orang tua lewat WhatsApp" in html
    assert 'href="https://wa.me/6281234567890?text=Halo"' in html
    assert 'target="_blank"' in html and 'rel="noopener noreferrer"' in html


# --- form kunci: pilihan guru (urut jam kosong) dan tombol Tempatkan ---------------------------------------------

_PILIHAN_BISA = [{"kode": "0-2-16:00", "label": "Senin & Rabu pukul 16.00 WIB", "penuh": False, "hampir": False}]
_CALON = [{"id": "akun_" + "1" * 32, "nama": "Budi", "kosong_menit": 720},
          {"id": "akun_" + "2" * 32, "nama": "Sari", "kosong_menit": 1260}]


def test_form_kunci_menawarkan_pilihan_guru_dan_pilih_otomatis_sebagai_default():
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=_CALON)]))
    assert "<select" not in html and "required" not in html.split('name="guru_id"')[1].split(">")[0]
    assert '<input type="radio" name="guru_id" value="" checked>' in html
    assert html.index("Pilih otomatis") < html.index("Budi") < html.index("Sari")
    assert "Tempatkan + buat 8 pertemuan" in html and "guru dipilih sistem" not in html


def test_form_kunci_menampilkan_jam_kosong_per_guru():
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=_CALON)]))
    assert "Budi · 12 jam kosong pekan ini" in html and "Sari · 21 jam kosong pekan ini" in html


def test_form_kunci_tanpa_calon_hanya_pilih_otomatis():
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=[])]))
    assert '<input type="radio" name="guru_id" value="" checked>' in html and "jam kosong pekan ini" not in html


def test_calon_radio_menampilkan_nama_kelas_dan_jam_kosong():
    calon = [{"id": "akun_" + "4" * 32, "nama": "Budi", "kelas": "Kelas 1–6", "kosong_menit": 720}]
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=calon)]))
    assert "<b>Pilih otomatis</b>" in html
    assert "Budi · Kelas 1–6 · 12 jam kosong pekan ini" in html


def test_form_kunci_escape_nama_guru():
    calon = [{"id": "akun_" + "3" * 32, "nama": "<i>Dedi</i>", "kosong_menit": 600}]
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=calon)]))
    assert "<i>Dedi</i>" not in html and "&lt;i&gt;Dedi&lt;/i&gt;" in html


def test_tautan_kelompok_hanya_untuk_mini_yang_belum_ditempatkan():
    import admin_penempatan_http as aph
    import penempatan_baca as pb

    dasar = {"paket": "mini", "order_id": "kor_" + "a" * 32, "jenis": pb.JENIS_BELUM}
    assert aph._tautan_kelompok(dasar).endswith("?order=" + dasar["order_id"])
    assert aph._tautan_kelompok({**dasar, "jenis": pb.JENIS_USUL}) == ""
    assert aph._tautan_kelompok({**dasar, "paket": "private"}) == ""


# --- tata letak ikut mockup (Penempatan & peserta) ----------------------------------------------------------------

def test_tempatkan_manual_membungkus_form_kunci_di_balik_details():
    # Arrange: kasus belum berjadwal dengan satu jam pilihan dan calon guru
    pilihan = [{"kode": "0-2-16:00", "label": "Senin & Rabu pukul 16.00 WIB", "penuh": False, "hampir": False}]
    kasus = _kasus(pilihan=pilihan, token_kunci=TOKEN, calon=_CALON)
    # Act
    html = pages.halaman(_vm(kasus=[kasus]))
    # Assert: pil jam dan pilihan guru ada di dalam "Tempatkan manual" yang tertutup secara bawaan
    buka = html.index('<details class="pen-manual"><summary><span class="pen-buka">Tempatkan manual</span>')
    tutup = html.index("</details>", buka)
    assert buka < html.index('name="pilihan" value="0-2-16:00"') < tutup
    assert buka < html.index('name="guru_id"') < tutup
    assert "Tempatkan + buat 8 pertemuan" in html[buka:tutup]


def test_kasus_mini_memakai_panel_pilih_kelompok_tanpa_form_jam():
    # Arrange: Mini tidak punya token kunci dan tidak punya pilihan jam; tidak boleh ada pesan "jam penuh"
    kasus = _kasus(paket="Mini Class", href_kelompok=HREF_MINI)
    # Act
    html = pages.halaman(_vm(kasus=[kasus]))
    # Assert
    assert '<summary><span class="pen-buka">Pilih kelompok</span><span class="pen-tutup">Tutup</span></summary>' in html
    assert 'name="guru_id"' not in html and "Semua jam pilihan sudah penuh" not in html


def test_kasus_private_memakai_label_tempatkan_manual_dan_tutup():
    html = pages.halaman(_vm(kasus=[_kasus(pilihan=_PILIHAN_BISA, token_kunci=TOKEN, calon=_CALON)]))
    assert '<span class="pen-buka">Tempatkan manual</span><span class="pen-tutup">Tutup</span>' in html


def test_kartu_angka_tiga_dan_ganti_guru_pindah_ke_kaki_log():
    # Arrange
    stat = {"total": 11, "otomatis": 9, "persen": 82, "antrean": 1, "ganti": 2, "sejak": "1 Des"}
    # Act
    html = pages.halaman(_vm(stat=stat))
    # Assert
    assert html.count('<section class="pen-stat">') == 3
    assert "<strong>82%</strong><span>tanpa disentuh admin</span>" in html
    assert "Ganti guru bulan ini, oleh admin: <strong>2</strong>" in html


def test_log_lima_kolom_dengan_kode_di_kolom_anak():
    # Arrange
    baris = [{"waktu": "2026-11-27T06:13:00", "kode": "JM-B4G-8WE", "nama": "Salsa", "kelas": "Kelas 3",
              "paket": "Private", "jadwal": "Senin & Kamis pukul 15.00 WIB", "guru": "Kak Dimas",
              "guru_kelas": "Kelas 3–6", "oleh_otomatis": True}]
    # Act
    html = pages.halaman(_vm(log={"asal": "semua", "baris": baris, "tampil": 1, "jumlah": 1}))
    # Assert: kolom Ke menggabung guru dan jadwal; kode tetap tampil di kolom Anak
    assert '<th scope="col">Ke</th>' in html and 'data-l="Kode"' not in html
    assert '<span class="pen-kode">JM-B4G-8WE</span>' in html


def test_murid_baru_dan_masukkan_murid_lama_dilipat_dengan_details():
    # Arrange
    murid_baru = {"bulan": "November", "jumlah": 1,
                  "baris": [{"nama": "Raka", "kode": "JM-K7P-4QX", "paket": "Private", "jadwal": "Belum berjadwal"}]}
    # Act
    html = pages.halaman(_vm(murid_baru=murid_baru))
    # Assert
    assert '<details class="admin-kartu pen-kartu pen-lipat"><summary>Murid baru November, sudah bayar kelas (1)</summary>' in html
    assert '<details class="admin-kartu pen-kartu pen-lipat"><summary>Masukkan murid lama</summary>' in html


def test_masukkan_murid_lama_terbuka_saat_sedang_mencari():
    # Act
    html = pages.halaman(_vm(cari={"q": "Raka", "hasil": []}))
    # Assert
    assert 'pen-lipat" open><summary>Masukkan murid lama</summary>' in html


def test_css_pil_jam_tersusun_grid_di_kartu_kasus():
    import admin_style
    assert ".pen-kasus .pil-daftar {" in admin_style.GAYA_ADMIN
    assert "repeat(auto-fill, minmax(12rem, 1fr))" in admin_style.GAYA_ADMIN


def test_log_oleh_admin_dengan_tombol_serah_terima_bila_notifikasi_aktif(monkeypatch):
    # Arrange: notifikasi guru hidup, penempatan oleh admin
    import guru_notifikasi_dasar as nd
    monkeypatch.setattr(nd, "aktif", lambda: True)
    baris = [{"waktu": "2026-11-27T06:13:00", "kode": "JM-B4G-8WE", "nama": "Salsa", "kelas": "Kelas 3",
              "paket": "Private", "jadwal": "Senin & Kamis pukul 15.00 WIB", "guru": "Kak Dimas",
              "guru_kelas": "Kelas 3–6", "oleh_otomatis": False, "order_id": "kor_satu"}]
    # Act
    html = pages.halaman(_vm(log={"asal": "semua", "baris": baris, "tampil": 1, "jumlah": 1}))
    # Assert
    assert '<span class="pen-oleh pen-oleh-admin">Oleh admin</span>' in html
    assert ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" '
            'href="/admin/kelas/serah-terima?order_id=kor_satu">Serah terima</a>') in html


def test_label_awal_bulan_memakai_tanggal_1_wib_meski_utc_masih_bulan_lalu():
    # Arrange: 30 Nov 2026 18.00 UTC sudah 1 Des 2026 01.00 WIB
    kini = "2026-11-30T18:00:00"

    # Act
    label = pages.label_awal_bulan(kini)

    # Assert
    assert label == "1 Des"


def test_label_awal_bulan_sebelum_tengah_malam_wib_tetap_bulan_lalu():
    # Arrange: 30 Nov 2026 16.59 UTC = 30 Nov 2026 23.59 WIB
    kini = "2026-11-30T16:59:59"

    # Act
    label = pages.label_awal_bulan(kini)

    # Assert
    assert label == "1 Nov"


def test_kartu_ditempatkan_bulan_ini_menulis_sejak_tanggal_1_wib():
    # Arrange
    stat = {"total": 3, "otomatis": 2, "persen": 67, "antrean": 0, "ganti": 0, "sejak": "1 Des"}

    # Act
    html = pages._stat(stat)

    # Assert
    assert "sejak 1 Des (WIB)" in html
    assert "awal bulan" not in html


def test_baris_calon_menampilkan_jam_spesifik_seperti_mockup():
    # Arrange
    calon = {"id": "akun_ani", "nama": "Guru Contoh Ani", "kelas": "kelas 1–6", "kosong_menit": 240,
             "jam": ["Kam 16.00 & Sab 16.00"]}

    # Act
    html = pages._baris_calon(calon)

    # Assert
    assert 'value="akun_ani"' in html and "Guru Contoh Ani" in html
    assert "4 jam kosong pekan ini · Kam 16.00 &amp; Sab 16.00" in html


def test_baris_calon_tanpa_jam_tetap_tampil_tanpa_bagian_jam():
    # Arrange
    calon = {"id": "akun_budi", "nama": "Guru Contoh Budi", "kelas": "", "kosong_menit": 60}

    # Act
    html = pages._baris_calon(calon)

    # Assert
    assert "Guru Contoh Budi" in html and "&amp;" not in html


def test_label_jam_pendek_memakai_tiga_huruf_hari_dan_jam_bertitik():
    # Arrange: Kamis (3) dan Sabtu (5) pukul 16:00
    pilihan = SimpleNamespace(hari_a=3, hari_b=5, jam="16:00")

    # Act
    label = calon.label_jam_pendek(pilihan)

    # Assert
    assert label == "Kam 16.00 & Sab 16.00"


def test_baris_calon_meringkas_jam_lebih_dari_dua_dengan_sisa_lainnya():
    # Arrange
    calon = {"id": "akun_ani", "nama": "Guru Contoh Ani", "kelas": "", "kosong_menit": 720,
             "jam": ["Kam 16.00", "Sab 16.00", "Sen 16.00"]}

    # Act
    html = pages._baris_calon(calon)

    # Assert
    assert "Kam 16.00, Sab 16.00 +1 lainnya" in html
    assert "Sen 16.00" not in html

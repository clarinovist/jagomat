"""Render admin jadwal: teks kunci, form, escape, dan tidak ada sandi ulang."""
import re
from datetime import datetime, timedelta
from types import SimpleNamespace

import admin_style
import design_tokens as T
import jadwal_admin_pages as ui
import paket_belajar_katalog as katalog

GURU = {"akun_" + "9" * 32: "guru-satu"}
TOKEN = {"csrf": "c", "tinjauan": "t"}


def _kelompok(nama="Mini A", kuota=5, terisi=1, berikut="2026-11-28T02:00:00"):
    return {"id": "klp_" + "a" * 32, "nama": nama, "lokasi": "Ruang 1",
            "guru_id": "akun_" + "9" * 32, "kuota": kuota, "terisi": terisi, "berikut": berikut}


def test_blok_daftar_memuat_kelompok_dan_escape():
    isi = ui.blok_daftar([_kelompok(nama="<b>Mini</b>")], GURU, TOKEN)
    assert "&lt;b&gt;Mini&lt;/b&gt;" in isi and "<b>Mini</b>" not in isi
    assert "1/5" in isi and "guru-satu" in isi
    assert 'name="reauth"' not in isi


def test_aksi_kepala_hanya_tautan_ke_layar_buat_kelompok():
    """Mockup 7 Des: "+ Buat kelompok" di kepala = tautan ke layar buat (GET ?buat=1), tanpa form di kepala."""
    isi = ui.aksi_kepala(GURU)
    assert 'href="%s"' % ui.RUTE_BUAT in isi and ui.COPY_BUAT_TOMBOL in isi
    assert "<form" not in isi and 'name="nama"' not in isi
    assert ui.aksi_kepala({}) == ""
    assert "Buat kelompok" not in ui.blok_daftar([], {}, TOKEN)


def test_blok_daftar_tanpa_guru_tidak_menampilkan_form():
    isi = ui.blok_daftar([], {}, TOKEN)
    assert ui.COPY_TANPA_GURU in isi and "Buat kelompok" not in isi


def test_halaman_kelompok_memuat_anggota_dan_delapan_sesi_dengan_aksi():
    awal = datetime(2026, 11, 28, 2)
    sesi = [{"id": i, "ke": i, "menit": 60, "dibatalkan": 0,
             "mulai": (awal + timedelta(days=i - 1)).strftime("%Y-%m-%dT%H:%M:%S")} for i in range(1, 9)]
    detail = {"kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Mini A",
                           "lokasi": "Ruang 1", "guru_id": "akun_" + "9" * 32, "kuota": 5},
              "anggota": [{"order_id": "kor_" + "b" * 32, "siswa_id": 12, "paket": "mini",
                           "berakhir": "2026-12-20T10:00:00"}],
              "sesi": sesi, "terisi": 1}
    tokens = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    isi = ui.halaman_kelompok(detail, GURU, tokens)
    assert "Mini A" in isi and "Ruang 1" not in isi  # tautan hanya di form Ubah kelompok (kepala)
    assert isi.count('action="/admin/kelas/pertemuan"') == 8
    assert isi.count('action="/admin/kelas/pertemuan/batal"') == 8
    assert "Lepas" not in isi and "Ubah kelompok" not in isi  # Ubah pindah ke kepala (aksi_ubah_kelompok)
    assert 'name="reauth"' not in isi
    # Anggota punya tab sendiri sejak F6 (tab GET), jadi order anggota diambil dari tab Anggota.
    assert "kor_" + "b" * 32 in ui.halaman_kelompok(detail, GURU, tokens, tab="anggota")


def test_subjudul_kelompok_menyebut_guru_jadwal_lalu_terisi_kuota():
    """Mockup L.miniD: kepala memuat guru, jadwal, dan terisi/kuota; tautan tidak lagi diulang di badan halaman."""
    detail = {"kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Mini A",
                           "lokasi": "https://zoom.example/kelas-a", "guru_id": "akun_" + "9" * 32, "kuota": 5},
              "anggota": [], "sesi": [], "terisi": 1}
    tokens = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    subjudul = ui.subjudul_kelompok(detail["kelompok"], GURU, detail["terisi"], "Sen &amp; Kam 16.00")
    assert subjudul == "guru-satu · Sen &amp;amp; Kam 16.00 · 1/5 anak"
    assert "https://zoom.example/kelas-a" not in ui.halaman_kelompok(detail, GURU, tokens)

def test_subjudul_menyebut_delapan_pertemuan_dua_kali_seminggu_ikut_mockup():
    """Ikut mockup 5 Des: subjudul menyebut 8 pertemuan dua kali seminggu, tanpa tambahan "selama empat pekan"."""
    assert "8 pertemuan dua kali seminggu." in ui.SUBJUDUL_DAFTAR
    for teks in (ui.SUBJUDUL_DAFTAR, ui.blok_daftar([], GURU, TOKEN)):
        assert "mingguan" not in teks


def test_kursi_dan_chip_menunggu_dibungkus_agar_tidak_mendorong_kolom():
    """Blok kursi Mini (kotak + chip menunggu) berada di satu pembungkus yang boleh turun baris, bukan melebarkan tabel."""
    isi = ui.blok_daftar([_kelompok(kuota=5, terisi=1)], GURU, TOKEN, tunggu={"klp_" + "a" * 32: 2})
    assert '<span class="admin-kursi-sisa">' in isi
    sel = isi.split('<span class="admin-kursi-sisa">')[1].split("</span></td>")[0]
    assert "1/5" in sel and "2 menunggu" in sel


def test_css_kursi_sisa_membungkus_dan_nama_kelompok_tanpa_kotak_tautan():
    css = admin_style.GAYA_ADMIN
    badan = _aturan(css, ".admin-kursi-sisa", "display: flex")
    assert "flex-wrap: wrap" in badan and "max-width: 100%" in badan
    nama = _aturan(css, ".admin-kelompok-nama", "border: 0")
    assert "#" not in badan + nama


def test_penempatan_mini_menyembunyikan_kelompok_selesai():
    tokens = {"tempatkan": TOKEN, "lepas": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    selesai = _kelompok(nama="Sudah Selesai", terisi=1, berikut=None)
    jalan = _kelompok(nama="Masih Jalan", terisi=1)
    isi = ui.blok_penempatan({"paket": "mini"}, None, [selesai, jalan], GURU, True, tokens)
    assert "Masih Jalan" in isi and "Sudah Selesai" not in isi
    hanya_selesai = ui.blok_penempatan({"paket": "mini"}, None, [selesai], GURU, True, tokens)
    assert ui.COPY_KUOTA_PENUH in hanya_selesai and "Tempatkan ke kelompok" not in hanya_selesai


def _isi_sesi(dibatalkan):
    sesi = [{"id": 7, "ke": 1, "mulai": "2026-12-01T09:30:00", "menit": 60, "dibatalkan": dibatalkan}]
    ringkas = {"kelompok_id": None, "guru_id": "akun_" + "9" * 32, "lokasi": "Online", "sesi": sesi}
    tokens = {"tempatkan": TOKEN, "lepas": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    return ui.blok_penempatan({"paket": "private"}, ringkas, [], GURU, True, tokens)


def test_tombol_aktifkan_tidak_bergaya_bahaya_tetapi_batalkan_ya():
    aktif = _isi_sesi(0)
    assert '<button class="admin-tombol admin-bahaya" type="submit">Batalkan</button>' in aktif
    batal = _isi_sesi(1)
    assert '<button class="admin-tombol" type="submit">Aktifkan</button>' in batal
    pembatalan = batal.split("/admin/kelas/pertemuan/batal")[1].split("</form>")[0]
    assert "admin-bahaya" not in pembatalan


def test_kedua_form_aksi_pertemuan_dibungkus_satu_baris():
    isi = _isi_sesi(0)
    sel = isi.split('<td><div class="admin-aksi-sesi-baris">')[1].split("</td>")[0]
    assert sel.endswith("</div>") and sel.count("<form") == 2 and sel.count("</form>") == 2


def _aturan(css, pemilih, berisi):
    """Badan aturan CSS yang daftar pemilihnya memuat `pemilih` persis dan badannya memuat `berisi`."""
    for daftar, badan in re.findall(r"(?:^|\n)([^{}\n]+)\{([^}]*)\}", css):
        if pemilih in [p.strip() for p in daftar.split(",")] and berisi in badan:
            return badan
    raise AssertionError("aturan %s dengan %s tidak ada" % (pemilih, berisi))


def test_css_baris_form_sejajar_satu_baris_tanpa_hex_baru():
    css = admin_style.GAYA_ADMIN
    for pemilih in (".admin-form-baris", ".admin-aksi-sesi-baris"):
        badan = _aturan(css, pemilih, "display: flex")
        assert "flex-wrap: wrap" in badan and "align-items: center" in badan
        assert "gap:" in badan and "#" not in badan
    lebar = _aturan(css, ".admin-form-baris input:not([type=hidden])", "width: auto")
    assert "#" not in lebar


def test_penempatan_mini_hanya_kelompok_dengan_sisa_dan_hormati_status():
    tokens = {"tempatkan": TOKEN, "lepas": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    penuh = _kelompok(nama="Penuh", kuota=2, terisi=2)
    sisa = _kelompok(nama="Sisa", kuota=5, terisi=1)
    isi = ui.blok_penempatan({"paket": "mini"}, None, [penuh, sisa], GURU, True, tokens)
    assert "Sisa" in isi and "Penuh" not in isi and "sisa 4 anak" in isi
    assert "Tempatkan ke kelompok" in isi
    assert ui.COPY_KUOTA_PENUH in ui.blok_penempatan({"paket": "mini"}, None, [penuh], GURU, True, tokens)
    assert ui.COPY_BELUM_AKTIF in ui.blok_penempatan({"paket": "mini"}, None, [sisa], GURU, False, tokens)


def test_penempatan_private_dan_ringkasan_sesi():
    tokens = {"tempatkan": TOKEN, "lepas": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    isi = ui.blok_penempatan({"paket": "private"}, None, [], GURU, True, tokens)
    assert "Buat 8 pertemuan Private" in isi and 'name="tanggal"' in isi
    sesi = [{"id": 1, "ke": 1, "mulai": "2026-12-01T09:30:00", "menit": 60, "dibatalkan": 0}]
    ringkas = {"kelompok_id": None, "guru_id": "akun_" + "9" * 32, "lokasi": "Online", "sesi": sesi}
    isi = ui.blok_penempatan({"paket": "private"}, ringkas, [], GURU, True, tokens)
    assert "Private · Online" in isi and "Lepas penempatan" in isi
    assert 'action="/admin/kelas/pertemuan"' in isi


def test_penempatan_kelompok_read_only_dengan_tautan():
    tokens = {"lepas": TOKEN}
    sesi = [{"id": 1, "ke": 1, "mulai": "2026-11-28T02:00:00", "menit": 60, "dibatalkan": 0}]
    ringkas = {"kelompok_id": "klp_" + "a" * 32, "kelompok_nama": "Mini A", "kelompok_lokasi": "Ruang 1",
               "kelompok_guru": "akun_" + "9" * 32, "sesi": sesi}
    isi = ui.blok_penempatan({"paket": "mini"}, ringkas, [], GURU, True, tokens)
    assert 'href="/admin/kelas/kelompok?id=klp_' in isi
    assert 'action="/admin/kelas/pertemuan"' not in isi
    assert "Lepas penempatan" in isi


def test_konfirmasi_lepas_menjelaskan_aturan_private_mini_dan_perpanjangan():
    tokens = {"tempatkan": TOKEN, "lepas": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    ringkas = {"kelompok_id": None, "guru_id": "akun_" + "9" * 32, "lokasi": "Online", "sesi": []}
    isi = ui.blok_penempatan({"paket": "private"}, ringkas, [], GURU, True, tokens)
    assert "hanya bisa dilepas sebelum pertemuan pertama" in isi
    assert "Mini Class bisa dilepas kapan saja" in isi and "dipensiunkan otomatis" in isi


def test_dropdown_mini_tampilkan_rentang_tanggal_dan_penanda_lewat_akses():
    tokens = {"tempatkan": TOKEN}
    kelompok = [{
        "id": "klp_" + "a" * 32, "nama": "Minion", "kuota": 5, "terisi": 1,
        "berikut": "2026-12-07T09:00:00", "mulai_awal": "2026-12-07T09:00:00",
        "terakhir": "2026-12-31T09:00:00", "terbuka": True,
    }]
    isi = ui.blok_penempatan({"paket": "mini", "berakhir": "2026-12-25T16:59:59"}, None, kelompok, GURU, True, tokens)
    assert "Minion — sisa 4 anak (7 Des 2026 – 31 Des 2026) · selesai melewati masa akses" in isi


def test_halaman_kelompok_menampilkan_nama_anak_anggota_dan_fallback():
    detail = {
        "kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Minion",
                     "lokasi": "https://zoom.us/j/1", "guru_id": "akun_" + "9" * 32, "kuota": 5},
        "terisi": 2,
        "anggota": [
            {"order_id": "kor_" + "1" * 32, "siswa_id": 48, "paket": "mini", "berakhir": "2026-12-25T16:59:59"},
            {"order_id": "kor_" + "2" * 32, "siswa_id": 49, "paket": "mini", "berakhir": "2026-12-25T16:59:59"},
        ],
        "sesi": [],
    }
    tokens = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}
    isi = ui.halaman_kelompok(detail, GURU, tokens, nama_anak={48: "Budi <script>"}, tab="anggota")
    assert "Budi &lt;script&gt;" in isi and "(#48)" not in isi
    assert "<script>" not in isi
    assert "Anak #49" in isi


# --- Mockup 7 Des (L.mini, L.miniBaru, L.miniD): daftar 6 kolom, layar buat, detail ---------------

KINI_UJI = "2026-12-07T10:00:00"
TOKENS_UJI = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN}


def _sesi_uji(ke, mulai, dibatalkan=0):
    return {"id": 100 + ke, "ke": ke, "menit": 60, "dibatalkan": dibatalkan, "mulai": mulai}


def _detail_uji(sesi):
    return {"kelompok": {"id": "klp_" + "a" * 32, "paket": "mini", "nama": "Mini A", "lokasi": "Ruang 1",
                         "guru_id": "akun_" + "9" * 32, "kuota": 5},
            "anggota": [{"order_id": "kor_" + "b" * 32, "siswa_id": 12, "paket": "mini",
                         "berakhir": "2026-12-20T10:00:00"}],
            "sesi": sesi, "terisi": 1}


def _sel_kelompok(isi):
    return re.search(r'<td data-l="Kelompok">(.*?)</td>', isi, re.S).group(1)


def test_daftar_enam_kolom_tanpa_kolom_peringatan_geser_atau_judul_kartu():
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN)
    assert len(ui.KEPALA_DAFTAR) == 6 and "Peringatan" not in ui.KEPALA_DAFTAR
    assert 'data-l="Peringatan"' not in isi and "Geser tabel" not in isi
    assert "<h2>Kelompok Mini</h2>" not in isi and 'aria-label="Kelompok Mini"' in isi


def test_peringatan_bentrok_tampil_sebagai_chip_di_sel_nama():
    isi = ui.blok_daftar([{**_kelompok(), "bentrok": 2}], GURU, TOKEN)
    assert "Bentrok jadwal guru: 2 pertemuan" in _sel_kelompok(isi)


def test_tanpa_bentrok_sel_nama_tanpa_chip_peringatan():
    assert "Bentrok jadwal guru" not in ui.blok_daftar([_kelompok()], GURU, TOKEN)


def test_halaman_buat_dua_kolom_pratinjau_tampil_dan_kuota_pilihan_5_4_3():
    isi = ui.halaman_buat(TOKEN, GURU, KINI_UJI)
    assert 'class="admin-form-dua"' in isi
    assert '<section class="admin-kartu" data-kartu-pratinjau>' in isi
    assert ('<select name="kuota" required><option value="5" selected>5</option>'
            '<option value="4">4</option><option value="3">3</option></select>') in isi
    assert 'type="number" name="kuota"' not in isi


def test_halaman_buat_memuat_form_yang_sama_dan_jejak_ke_daftar():
    isi = ui.halaman_buat(TOKEN, GURU, KINI_UJI)
    assert 'action="%s"' % ui.RUTE_KELOMPOK in isi and 'name="reauth"' not in isi
    assert "Buat kelompok + 8 pertemuan" in isi and 'href="%s"' % ui.RUTE_DAFTAR in isi
    assert isi.count("<form") == 1


def test_halaman_buat_urutan_field_ikut_mockup():
    isi = ui.halaman_buat(TOKEN, GURU, KINI_UJI)
    urut = [isi.index('name="%s"' % nama) for nama in ("nama", "guru_id", "kuota", "lokasi", "hari1", "hari2",
                                                        "jam", "tanggal")]
    assert urut == sorted(urut)


def test_halaman_buat_tanpa_guru_tidak_menampilkan_form():
    isi = ui.halaman_buat(TOKEN, {}, KINI_UJI)
    assert ui.COPY_TANPA_GURU in isi and "<form" not in isi


def test_ubah_kelompok_ada_di_kepala_bukan_di_body():
    assert "Ubah kelompok" not in ui.halaman_kelompok(_detail_uji([]), GURU, TOKENS_UJI)
    kepala = ui.aksi_ubah_kelompok(TOKEN, _detail_uji([])["kelompok"], GURU, KINI_UJI)
    assert "Ubah kelompok" in kepala and 'action="%s/ubah"' % ui.RUTE_KELOMPOK in kepala


def _sesi_kemajuan():
    return [_sesi_uji(1, "2026-11-28T02:00:00"), _sesi_uji(2, "2026-11-30T02:00:00"),
            _sesi_uji(3, "2026-12-05T02:00:00"), _sesi_uji(4, "2026-12-09T02:00:00"),
            _sesi_uji(5, "2026-12-11T02:00:00"), _sesi_uji(6, "2026-12-12T02:00:00", dibatalkan=1)]


KEHADIRAN_UJI = {1: {"hadir": 3, "jumlah": 4, "laporan": True},
                 2: {"hadir": 2, "jumlah": 2, "laporan": False},
                 3: {"hadir": None, "jumlah": None, "laporan": None}}


def test_pertemuan_menampilkan_hadir_dan_kemajuan_sesuai_waktu():
    isi = ui.halaman_kelompok(_detail_uji(_sesi_kemajuan()), GURU, TOKENS_UJI, kini=KINI_UJI,
                              kehadiran=KEHADIRAN_UJI)
    assert '<td data-l="Hadir">3/4</td>' in isi and '<td data-l="Hadir">2/2</td>' in isi
    assert '<td data-l="Hadir">—</td>' in isi
    assert '<span class="admin-chip admin-chip-baik">selesai · laporan terkirim</span>' in isi
    assert '<span class="admin-chip admin-chip-baik">selesai</span>' in isi
    assert '<span class="admin-chip admin-chip-teal">berikutnya</span>' in isi and '<span class="admin-chip admin-chip-netral">terjadwal</span>' in isi
    assert '<span class="admin-chip admin-chip-netral">Dibatalkan</span>' in isi


def test_pertemuan_tanpa_kehadiran_terbaca_tidak_mengaku_laporan_terkirim():
    isi = ui.halaman_kelompok(_detail_uji(_sesi_kemajuan()), GURU, TOKENS_UJI, kini=KINI_UJI, kehadiran=None)
    assert "laporan terkirim" not in isi
    assert '<td data-l="Hadir">—</td>' in isi and '<span class="admin-chip admin-chip-baik">selesai</span>' in isi


def test_pertemuan_tanpa_waktu_sekarang_tetap_label_aktif():
    isi = ui.halaman_kelompok(_detail_uji(_sesi_kemajuan()), GURU, TOKENS_UJI, kini=None)
    assert "berikutnya" not in isi and '<span class="admin-chip admin-chip-netral">Aktif</span>' in isi


def test_daftar_tunggu_punya_tautan_tawarkan_kursi_lain_ke_antrean_wa():
    entri = SimpleNamespace(id=1, order_id="kor_" + "c" * 32, urutan=1, dibuat="2026-12-01T10:00:00",
                            sudah_ditempatkan=False)
    isi = ui.blok_tunggu([entri], {}, None)
    assert ui.COPY_TAWARKAN_KURSI in isi and 'href="%s"' % ui.RUTE_PESAN_WA in isi


def test_daftar_tunggu_sudah_ditempatkan_tanpa_tautan_tawarkan():
    entri = SimpleNamespace(id=1, order_id="kor_" + "c" * 32, urutan=1, dibuat="2026-12-01T10:00:00",
                            sudah_ditempatkan=True)
    assert ui.COPY_TAWARKAN_KURSI not in ui.blok_tunggu([entri], {}, None)


def test_daftar_tunggu_menulis_masuk_di_bawah_nama_tanpa_kolom_masuk():
    # Arrange: masuk 30 Nov 2026 18.00 UTC = 1 Des 2026 01.00 WIB
    entri = SimpleNamespace(id=1, order_id="kor_" + "1" * 32, dibuat="2026-11-30T18:00:00", urutan=1,
                            sudah_ditempatkan=False)

    # Act
    isi = ui.blok_tunggu([entri], {})

    # Assert
    assert "masuk 1 Des 2026" in isi
    assert 'data-l="Masuk"' not in isi
    assert "admin-tombol-kecil" in isi and "Tawarkan kursi lain" in isi


def test_css_pertemuan_ke_kecil_tampil_di_baris_sendiri_seperti_mockup():
    badan = _aturan(admin_style.GAYA_ADMIN, ".admin-tabel td small.admin-kelompok-kecil", "display: block")
    assert "color: %s" % T.ADMIN_REDUP in badan and "font-size: %s" % T.UKURAN_TEKS_META in badan


def test_css_nama_kelompok_rata_kiri_walau_tabel_memberi_lebar_minimum_tautan():
    """`.admin-tabel a` memberi min-width sentuh dan `.admin-tautan` memusatkan teks: tanpa aturan ini nama pendek menjorok."""
    badan = _aturan(admin_style.GAYA_ADMIN, ".admin-tabel .admin-kelompok-nama", "justify-content: flex-start")
    assert "min-width: 0" in badan

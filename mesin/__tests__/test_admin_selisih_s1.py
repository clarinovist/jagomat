"""S1: selisih admin live vs mockup — lencana menu, verifikasi bukti, Pesan WA, cari Kotak masuk, Penempatan.

Data sintetis dan render murni (kecuali satu saringan Kotak masuk yang memakai monkeypatch pembaca nama).
Yang dikunci: angka bukti Paket Belajar pindah ke lencana Kotak masuk, lencana Penempatan, kartu/tabel bukti
dobel hilang tanpa menghilangkan aksi, tab + chip GET Pesan WA, kotak cari GET Kotak masuk, dan judul
"Penempatan & peserta" tanpa banner/blok "Kenapa?".
"""
import admin_antrean_pages as AP
import admin_pages
import admin_pembayaran_pages as masuk
import admin_pembayaran_semua as bayar
import admin_penempatan_pages as tempat
import admin_verifikasi_pages as vp
import harian_langganan_admin_pages as harian_ui
import kelas_admin_pages as kelas_ui
import wa_antrean_admin_http as wa_http

FORMS = {"setujui": ("csrf-s", "tinjauan-s"), "tolak": ("csrf-t", "tinjauan-t")}
ORDER = "ord_" + "0" * 32


def _bukti_map(id_):
    return {"id": id_, "diunggah": "2026-12-01T02:00:00", "mime": "image/jpeg", "ukuran": 2048,
            "keadaan": "menunggu"}


def _peta(bukti):
    return {"order_id": ORDER, "akun": "akun_sintetis", "siswa_id": 7, "status": "menunggu_verifikasi",
            "dibuat": "2026-12-01T01:00:00", "nominal": 49_007, "bukti": bukti, "keputusan": []}


def _kelas_args():
    import paket_belajar_katalog as k

    r = k.hitung_rincian(k.KODE_PRIVATE, potongan_deposit=0)
    item = k.ItemAntrean("kls_" + "b" * 32, 7, k.KODE_PRIVATE, r.nominal + 427, "2026-12-01T03:00:00")
    tagihan = k.TagihanKelas(item.order_id, k.KODE_PRIVATE, r, 427, r.nominal + 427, k.STATUS_MENUNGGU,
                             "2026-12-04T03:00:00", 1, None)
    return item, tagihan


# --- 1. lencana menu ---------------------------------------------------------------------------

def test_bukti_paket_belajar_masuk_lencana_kotak_masuk_bukan_kelompok_mini():
    sinyal = AP.SinyalNav(total=4, transfer_menunggu=1, kelas_menunggu=2)
    kotak = admin_pages._badge_nav(sinyal, "pesanan")
    assert 'class="admin-nav-badge">3<' in kotak and "bukti menunggu verifikasi" in kotak
    assert kotak.count("admin-nav-badge") == 1
    assert admin_pages._badge_nav(sinyal, "kelompok_mini") == ""
    assert admin_pages._badge_nav(sinyal, "kelas_belajar") == ""


def test_lencana_penempatan_menampilkan_anak_menunggu_ditempatkan():
    butir = admin_pages._badge_nav(AP.SinyalNav(penempatan_menunggu=2), "penempatan")
    assert 'class="admin-nav-badge">2<' in butir and "anak menunggu ditempatkan" in butir
    assert admin_pages._badge_nav(AP.SinyalNav(), "penempatan") == ""


def test_sinyal_membawa_angka_penempatan_dari_antrean():
    antrean = AP.AntreanAdmin(belum_ditempatkan=3)
    assert AP.sinyal_dari(antrean).penempatan_menunggu == 3


# --- 2. verifikasi bukti -----------------------------------------------------------------------

def test_kartu_lama_paket_belajar_dan_tabel_bukti_dobel_hilang():
    item, tagihan = _kelas_args()
    bukti = [kelas_ui.BuktiView("4", "2026-12-01T02:00:00", 2048, "image/png", "menunggu")]
    html = kelas_ui.halaman_detail(item, tagihan, bukti, None)
    assert "Paket Belajar 1 Bulan</h2>" not in html
    assert 'class="admin-tabel-wrap"' not in html
    assert vp.COPY_KEMBALI_DAFTAR in html and 'href="/admin/kelas"' in html


def test_peta_riwayat_keputusan_garis_waktu_tanpa_tabel():
    html = vp.halaman(_peta([_bukti_map(4), _bukti_map(9)]), None)
    assert 'class="admin-tabel-wrap"' not in html
    assert "Riwayat keputusan" in html and "Bukti transfer</h2>" not in html
    assert "Kembali ke daftar menunggu verifikasi" in html


def test_tab_bukti_tampil_bila_lebih_dari_satu_bukti():
    html = vp.halaman(_peta([_bukti_map(4), _bukti_map(9)]), FORMS)
    assert 'role="tablist"' in html and "Bukti 1 ·" in html and "Bukti 2 ·" in html
    satu = vp.halaman(_peta([_bukti_map(9)]), FORMS)
    assert 'role="tablist"' not in satu


def test_form_keputusan_tidak_berubah_aksi_dan_field():
    item, tagihan = _kelas_args()
    bukti = [kelas_ui.BuktiView("9", "2026-12-01T04:00:00", 2048, "image/png", "menunggu")]
    html = kelas_ui.halaman_detail(item, tagihan, bukti, FORMS)
    assert 'action="%s"' % kelas_ui.RUTE_SETUJUI in html and 'action="%s"' % kelas_ui.RUTE_TOLAK in html
    assert vp._hidden(*FORMS["setujui"]) in html and 'name="reauth"' in html


# --- 3. Pesan WA -------------------------------------------------------------------------------

def _item(kunci="tagihan:1", momen="tagihan", nama="Anak Satu", wa="6281234567890", tautan="https://x/1"):
    return {"kunci": kunci, "momen": momen, "nama": nama, "wa": wa, "teks": "Halo", "tautan_wa": tautan,
            "waktu": "2026-12-18T01:00:00", "siswa_id": 1, "akun": None, "url": None}


def test_halaman_wa_tanpa_judul_dobel_dan_punya_tab_dan_chip_get():
    daftar = [_item(), _item("catatan:2", "catatan", "Anak Dua")]
    html = wa_http.halaman(daftar, {})
    assert "<h2>Pesan WhatsApp</h2>" not in html
    assert "tab=terkirim" in html and "tab=antrean" in html
    assert "momen=tagihan" in html and 'aria-current="true"' in html


def test_chip_momen_hanya_jenis_yang_ada_di_antrean():
    html = wa_http.halaman([_item()], {})
    assert "Tagihan terbit" in html and "Catatan les baru" not in html


def test_filter_momen_get_menyaring_daftar():
    daftar = [_item(), _item("catatan:2", "catatan", "Anak Dua")]
    html = wa_http.halaman(daftar, {}, momen="catatan")
    assert "Anak Dua" in html and "Anak Satu" not in html


def test_butir_tertahan_tidak_menampilkan_form_tandai_terkirim():
    tanpa = _item(wa=None, tautan=None)
    html = wa_http.halaman([tanpa], {})
    assert "Buka WhatsApp" not in html and "Tandai terkirim" not in html
    assert wa_http.COPY_TANPA_WA in html


def test_form_tandai_tetap_muncul_untuk_butir_siap():
    html = wa_http._form_tandai({"csrf": "c", "tinjauan": "t"}, True)
    assert "Tandai terkirim" in html and "disabled" not in html


def test_tab_terkirim_menampilkan_riwayat_tanpa_form():
    terkirim = [{"momen": "tagihan", "nama": "Anak Satu", "ditandai": "2026-12-18T01:00:00", "oleh": "admin"}]
    html = wa_http.halaman([], {}, tab="terkirim", terkirim=terkirim)
    assert "Anak Satu" in html and "18 Des 2026" in html and "Tandai terkirim" not in html


# --- 4. Kotak masuk: cari POST ------------------------------------------------------------------

def test_kotak_masuk_punya_kotak_cari_post_dan_nilai_ter_escape():
    html = masuk.form_cari('"><script>x', "kelas", "menunggu", "csrf-uji")
    assert 'method="post"' in html and 'method="get"' not in html and 'name="q"' in html
    assert 'name="csrf" value="csrf-uji"' in html
    assert "<script>" not in html and "&quot;&gt;&lt;script&gt;x" in html


def test_kotak_masuk_kosong_karena_cari_memakai_pola_kosong():
    html = masuk._kosong(None, "menunggu", q="tidak ada")
    assert "admin-kosong-kartu" in html and masuk.COPY_CARI_KOSONG_JUDUL in html
    assert masuk.COPY_CARI_HAPUS in html


def test_saring_cari_mencocokkan_nama_anak_dan_kode_tagihan(monkeypatch):
    import admin_pesanan_http as http
    baris = (bayar.BarisBayar(bayar.JENIS_KELAS, ORDER, 300_847, bayar.S_MENUNGGU, "2026-12-01T01:00:00", 2),
             bayar.BarisBayar(bayar.JENIS_PETA, "kor_" + "1" * 32, 49_007, bayar.S_MENUNGGU,
                              "2026-12-01T02:00:00", 3))
    monkeypatch.setattr(bayar, "lengkapi_anak_akun",
                        lambda rows, _path: tuple(bayar.BarisBayar(
                            b.jenis, b.order_id, b.nominal, b.status, b.dibuat, b.siswa_id,
                            "Anak Satu" if b.siswa_id == 2 else "Anak Dua") for b in rows))
    assert [b.siswa_id for b in http._saring_cari(baris, "anak dua")] == [3]
    assert [b.siswa_id for b in http._saring_cari(baris, "kor_111")] == [3]   # potongan kode tagihan
    assert [b.siswa_id for b in http._saring_cari(baris, "kor_" + "1" * 10)] == [3]
    assert http._saring_cari(baris, "") == baris


# --- 5. Penempatan -----------------------------------------------------------------------------

def _vm(**ubah):
    vm = {"stat": {"total": 0, "otomatis": 0, "persen": 0, "antrean": 0, "ganti": 0, "sejak": "1 Des"},
          "cari": {"q": "", "hasil": []}, "kasus": [],
          "murid_baru": {"bulan": "Desember", "jumlah": 0, "baris": []},
          "log": {"asal": "semua", "baris": [], "tampil": 0, "jumlah": 0}}
    vm.update(ubah)
    return vm


def test_penempatan_tanpa_banner_dan_tanpa_kenapa_tapi_aksi_murid_lama_ada():
    import admin_penempatan_http as http
    html = tempat.halaman(_vm())
    assert http.JUDUL == "Penempatan & peserta"
    assert 'class="pen-banner"' not in html and "Kenapa?" not in html
    assert "Masukkan murid lama" in html and "Aturan kode murid" in html


def test_penempatan_hasil_cari_membawa_aksi_kode_dan_ganti_guru():
    cari = {"q": "Raka", "hasil": [{"kode": "JM-K7P-4QX", "nama": "Raka", "kelas": "Kelas 4", "paket": "Private",
                                    "sesi": "", "guru": "", "guru_kelas": "", "jadwal": "", "riwayat": [],
                                    "token_kode": {"csrf": "c", "tinjauan": "t"}, "ganti": None}]}
    html = tempat.halaman(_vm(cari=cari))
    assert "Buat kode murid" in html and 'aksi="kode"' in html.replace("?aksi=", 'aksi="')

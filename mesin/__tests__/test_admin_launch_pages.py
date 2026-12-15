"""Markup daftar langganan admin: kontrak form tetap, tampilan mengikuti redesain."""
import re

import admin_launch_pages as ui
from test_admin_sakelar_kartu_baris import _baris_ubah


def _rows():
    return [
        dict(akun_id="akun_a", alias="Edi<x>", mulai=1790000000, peserta_promo=False, asal="transisi",
             tagihan=0, tagihan_terbuka=0, hak_akses=0),
        dict(akun_id="akun_b", alias="Lion", mulai=1790086400, peserta_promo=True, asal="transisi",
             tagihan=3, tagihan_terbuka=1, hak_akses=2),
    ]


def test_daftar_langganan_kontrak_form_cari_tetap():
    isi = ui.daftar_langganan(_rows(), 2, halaman=1, cari="", csrf="csrf<1>")

    assert isi.count("<form") == 1
    assert '<form class="admin-form-cari" method="post" action="/admin/layanan/cari">' in isi
    assert '<input type="hidden" name="csrf" value="csrf&lt;1&gt;">' in isi
    assert '<input name="cari" maxlength="80" value="">' in isi.replace(' placeholder="Cari akun orang tua"', "")
    assert "<script" not in isi


def test_daftar_langganan_tabel_pill_dan_angka_tercatat():
    isi = ui.daftar_langganan(_rows(), 2, halaman=1, cari="", csrf="x")

    assert isi.count('<th scope="col"') == 4
    assert '<div class="admin-stat"><h2>Keluarga tercatat</h2><div><strong>2</strong></div></div>' in isi
    assert 'href="/admin?section=langganan&amp;id=akun_a"' in isi
    assert "Edi&lt;x&gt;" in isi and "Edi<x>" not in isi
    # Kolom mockup: Akun / Mulai / Tagihan / Hak akses (bukan peserta promo/sumber).
    kepala = re.findall(r'<th scope="col">([^<]*)</th>', isi)
    assert kepala == ["Akun", "Mulai", "Tagihan", "Hak akses"]
    assert '<td data-l="Tagihan">3 · belum dibayar</td>' in isi
    assert '<td data-l="Hak akses">2 periode</td>' in isi
    assert '<td data-l="Tagihan">—</td><td data-l="Hak akses">—</td>' in isi
    assert "Peserta promo" not in isi
    assert "2 tercatat · Halaman 1" in isi
    assert "Diurutkan menurut nama" not in isi
    assert "Halaman ini tidak menagih dan tidak mengunci akun siapa pun." in isi


def test_langganan_mulai_bulan_tahun_tabel_utama_dan_kosong_ikut_mockup():
    from datetime import datetime, timedelta, timezone

    epoch = datetime(2026, 10, 1, 10, 0, tzinfo=timezone(timedelta(hours=7))).timestamp()
    isi = ui.daftar_langganan(_rows(), 2, halaman=1, cari="", csrf="x")
    kosong = ui.daftar_langganan([], 0, halaman=1, cari="", csrf="x")

    assert ui._bulan_tahun(epoch) == "Okt 2026"
    assert isi.index("<table") < isi.index('class="admin-stat"')
    assert "Halaman ini hilang dari menu dengan sendirinya." in kosong


def test_daftar_langganan_tanpa_csrf_tidak_menampilkan_form_cari():
    isi = ui.daftar_langganan(_rows(), 2, halaman=1, cari="", csrf="")

    assert "<form" not in isi


def test_daftar_langganan_pager_post_saat_mencari_dan_tidak_membocorkan_ke_url():
    isi = ui.daftar_langganan(_rows(), 60, halaman=1, cari="rahasia", csrf="c")

    assert 'name="halaman" value="2"' in isi
    assert "cari=" not in isi.replace('name="cari"', "")
    kandidat = [dict(akun_id="akun_z", alias="Siska")]
    dengan = ui.daftar_langganan(_rows(), 2, halaman=1, cari="si", csrf="c", kandidat=kandidat, forms={"akun_z": "<b>aksi</b>"})
    assert "Belum terdaftar di langganan · 1" in dengan and "<b>aksi</b>" in dengan


import re


# --- Operasional (jalur Kritis): kontrak form dikunci, tampilan boleh berubah ---
from html.parser import HTMLParser

import support_settings as ss


class _Form(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms, self._kini = [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._kini = {"action": a.get("action"), "method": a.get("method"), "fields": []}
        elif self._kini is not None and tag in ("input", "select", "textarea") and a.get("name"):
            self._kini["fields"].append((a["name"], a.get("type", tag), "required" in a))

    def handle_endtag(self, tag):
        if tag == "form":
            self._kini["fields"].sort()
            self.forms.append(self._kini)
            self._kini = None


def _forms(isi):
    p = _Form()
    p.feed(isi)
    return {f["action"]: f for f in p.forms}


def _config():
    return ss.KonfigurasiDukungan("082137111988", ss.JAM_AWAL, 1, 3, 4, 1790000000, "akun_x")


def _ringkas(tahap="checkout", dukungan=True, siap=True):
    return {
        "admin": "Siap", "pembayaran": "Terkonfigurasi", "backup": "Belum terverifikasi",
        "backup_cutoff": None, "dukungan_config": _config() if dukungan else None,
        "pembayaran_config": {"tahap": tahap, "revisi": 3},
        "pembayaran_kesiapan": {k: siap for k in ("provider_produksi", "callback", "recovery", "kebijakan")},
        "ai": (("pendamping", "Diizinkan oleh konfigurasi"), ("cerita", "Tertahan: kunci kosong")),
        "ai_gagal": 2,
    }


def _form_pembayaran():
    return ui.formulir(
        "pembayaran", "c", "t",
        '<label>Tahap tujuan<select name="tahap"><option value="checkout">Checkout</option></select></label>'
        '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya sudah meninjau.</label>',
        "Terapkan perubahan tahap",
    )


def test_operasional_kontrak_form_dukungan_dan_pembayaran_tidak_berubah():
    isi = ui.operasional(_ringkas(), _form_pembayaran(), ui.formulir_dukungan("c", "t", _config()))
    forms = _forms(isi)

    assert forms["/admin/layanan/dukungan"]["method"] == "post"
    assert forms["/admin/layanan/dukungan"]["fields"] == sorted([
        ("csrf_dukungan", "hidden", False), ("tinjauan_dukungan", "hidden", False),
        ("whatsapp", "input", True), ("jam_layanan", "select", False),
        ("sla_respons", "number", True), ("sla_status", "number", True),
        ("konfirmasi", "checkbox", True), ("reauth", "password", True),
    ])
    assert forms["/admin/layanan/pembayaran"]["fields"] == sorted([
        ("csrf", "hidden", False), ("tinjauan", "hidden", False), ("tahap", "select", False),
        ("konfirmasi", "checkbox", True), ("reauth", "password", True),
    ])
    assert len(forms) == 2
    assert "revisi" not in {n for f in forms.values() for n, _t, _r in f["fields"]}
    assert "<script" not in isi


def test_operasional_teks_keamanan_dan_konfirmasi_dipertahankan():
    isi = ui.operasional(_ringkas(), _form_pembayaran(), ui.formulir_dukungan("c", "t", _config()))

    for teks in (
        "Saya paham nomor dan janji ini langsung tampil ke semua orang.",
        "Contoh: 0821 3711 1988. Tulis nomornya saja, mulai dari 08, tanpa +62.",
        "Kunci Midtrans dipasang langsung di server dan isinya tidak pernah tampil di sini.",
        "Membuka harus berurutan, satu langkah setiap kali. Menutup boleh langsung.",
        "Chat WhatsApp bukan bukti bahwa pengirimnya pemilik akun.",
        "Kalau tidak bisa dipastikan, jangan diganti.",
        "Saya sudah meninjau.",
    ):
        assert teks in isi, teks


import admin_sakelar_pages as sak
import feature_switch as fs
import sakelar_registry as reg


def _bagian(aktif=(), hasil=None):
    """Bagian sakelar baca-saja (tanpa token): KP-36 hanya merender form bila token diberikan."""
    daftar = tuple(fs.Sakelar(n, n in aktif, 2 if n in aktif else 0, "db" if n in aktif else "env")
                   for n in fs.NAMA_SAKELAR)
    return sak.bagian(daftar, hasil=hasil)


def _kartu(isi, sid):
    return isi.split('id="%s"' % sid, 1)[1].split("</section>", 1)[0]


def test_operasional_ringkasan_qris_untuk_setiap_tahap_dengan_value_select_tetap():
    for tahap, teks in (("nonaktif", "Tutup"), ("rekonsiliasi", "Tutup untuk pesanan baru"), ("checkout", "Buka"),
                        ("penegakan", "Buka + batas baca foto")):
        isi = ui.operasional(_ringkas(tahap), "", "")
        assert re.sub(r"<[^>]+>", "", _kartu(isi, "pembayaran").split("</div>", 1)[0]).endswith(teks), tahap
    assert ui.LABEL_TAHAP == {"nonaktif": "Tutup",
                              "rekonsiliasi": "Tutup untuk pesanan baru (pesanan lama tetap diproses)",
                              "checkout": "Buka", "penegakan": "Buka + batas baca foto"}
    assert ui.TAHAP_PEMBAYARAN == ("nonaktif", "rekonsiliasi", "checkout", "penegakan")


def test_operasional_kartu_qris_awam_tanpa_jargon_dan_prasyarat_satu_kolom():
    isi = ui.operasional(_ringkas(siap=False), _form_pembayaran(), "")
    kartu = _kartu(isi, "pembayaran")

    assert "<h2>Pembayaran QRIS (Midtrans)</h2>" in kartu and "Sakelar pembayaran" not in isi
    # S2: stepper empat langkah dibuang; tahap saat ini tetap terbaca di badge kepala kartu.
    assert 'aria-current="step"' not in isi and 'class="admin-stepper"' not in isi
    assert '<span class="admin-badge admin-status-besar bien">Buka</span>' in kartu
    for jargon in ("Key/provider produksi", "Recovery exact-pair", "Kebijakan D8/D9", "Prasyarat tepercaya",
                   "Callback dan rekonsiliasi", "Penegakan", "Nonaktif"):
        assert jargon not in isi, jargon
    # Prasyarat = daftar satu kolom (bukan grid), tertutup walau ada yang belum siap, dengan hitungan.
    assert '<details class="admin-kesiapan-syarat"><summary class="admin-antrean-cta">Lihat syarat</summary>' in _kartu(isi, "kesiapan")
    assert "0 dari 4 syarat siap" in _kartu(isi, "kesiapan")
    assert _kartu(isi, "kesiapan").count('class="admin-baris-status perhatian"') == 4 and "admin-prasyarat-item" not in isi
    assert ui.COPY_SYARAT_MENUNGGU in isi
    lengkap = ui.operasional(_ringkas(siap=True), "", "")
    assert '<details class="admin-kesiapan-syarat"><summary class="admin-antrean-cta">Lihat syarat</summary>' in lengkap and "4 dari 4 syarat siap" in lengkap
    assert ui.COPY_SYARAT_MENUNGGU not in lengkap


def test_operasional_sandi_di_dalam_blok_ubah_untuk_qris_dan_dukungan():
    isi = ui.operasional(_ringkas(), _form_pembayaran(), ui.formulir_dukungan("c", "t", _config()))

    blok = _baris_ubah(isi)
    assert len(blok) == 2
    sisa = isi
    for potongan in blok:
        sisa = sisa.replace(potongan, "")
    assert 'name="reauth"' not in sisa and isi.count('name="reauth"') == 2
    assert '<span class="admin-ubah-tutup">Ubah status</span>' in blok[0]
    assert '<span class="admin-ubah-tutup">Ubah kontak</span>' in blok[1]
    assert 'action="/admin/layanan/dukungan"' in blok[1]


def test_operasional_urutan_bagian_dan_id_tetap_ada():
    bagian = _bagian()
    isi = ui.operasional(_ringkas(), _form_pembayaran(), "", sakelar=bagian,
                         pendaftaran='<section id="pendaftaran">P</section>', status_rekening="terisi",
                         pendaftaran_dibuka=True)

    # S2: panel Sakelar (satu kartu per area), lalu panel Pembayaran dan layanan. Blok "Yang aktif
    # sekarang", langkah buka transfer, dan stepper QRIS dibuang supaya halaman jauh lebih pendek.
    urutan = [isi.index(t) for t in ('id="sakelar"',
                                     'id="penjualan"', 'id="s-funnel_aktif"', 'id="s-pesanan_transfer_aktif"',
                                     'id="belajar"', 'id="kesiapan"', 'id="pembayaran"',
                                     'id="pendaftaran"', 'id="dukungan"')]
    assert urutan == sorted(urutan)
    tabel = isi.split('id="sakelar"', 1)[1].split('id="kesiapan"', 1)[0]
    assert 'class="admin-sakelar-daftar"' in tabel and "<table" not in tabel
    assert "<h2>Penjualan</h2>" in tabel and "Fitur belajar" in tabel
    for sid in ("kesiapan", "sakelar", "pembayaran", "pendaftaran", "dukungan"):
        assert isi.count('id="%s"' % sid) == 1
    for sid in ("ringkasan", "buka-transfer"):
        assert 'id="%s"' % sid not in isi and 'href="#%s"' % sid not in isi


def test_operasional_tanpa_bagian_isian_tidak_menautkan_bagian_kosong():
    isi = ui.operasional(_ringkas(), "", "")

    assert 'href="#sakelar"' not in isi and 'id="sakelar"' not in isi and 'id="buka-transfer"' not in isi
    assert 'href="#ringkasan"' not in isi
    assert 'href="#pendaftaran"' not in isi
    assert 'id="pembayaran"' in isi and 'id="kesiapan"' in isi and "Lompat ke" not in isi


def test_operasional_sakelar_galat_tetap_tampil_tanpa_ringkasan_sakelar_dan_checklist():
    isi = ui.operasional(_ringkas(), "", "", sakelar=sak.halaman_galat())

    assert 'role="alert"' in isi and 'id="buka-transfer"' not in isi and 'id="pembayaran"' in isi
    assert isi.index('role="alert"') < isi.index('id="pembayaran"')


def test_operasional_kesiapan_dan_dukungan_terbuka_dengan_badge_perlu_dilihat():
    isi = ui.operasional(_ringkas(), "", ui.formulir_dukungan("c", "t", _config()))

    # F12: kesiapan dipisah ke atas (bukan lagi terlipat di dalam Kesehatan sistem).
    kesiapan = isi.split('id="kesiapan"', 1)[1].split("</section>", 1)[0]
    dukungan = isi.split('id="dukungan"', 1)[1].split("</section>", 1)[0]
    assert "Kesiapan layanan" in kesiapan and "Kontak bantuan" in dukungan
    assert ui.COPY_CADANGAN_BELUM in kesiapan
    assert '<span class="admin-badge perhatian">1 perlu dilihat</span>' in kesiapan  # hanya cadangan
    assert isi.index('id="kesiapan"') < isi.index('id="sakelar"') if 'id="sakelar"' in isi else True
    terbuka = ui.operasional({**_ringkas(), "backup_cutoff": 1790000000}, "", "",
                             feedback="Kontak bantuan tersimpan.")
    assert 'role="status"' in terbuka and '<span class="admin-badge bien">Semua siap</span>' in terbuka


def test_operasional_tidak_ada_baris_ai_dan_tidak_ada_tautan_pengaturan_ai():
    isi = ui.operasional(_ringkas(), "", "")

    assert 'id="ai"' not in isi and 'href="#ai"' not in isi and 'href="/admin/ai"' not in isi
    assert "AI: tidak dipakai" not in isi and "akan dimatikan" not in isi


def test_operasional_backup_belum_tercatat_dan_prasyarat_belum_siap_tetap_teks():
    isi = ui.operasional(_ringkas(siap=False), "", "")

    assert ui.COPY_CADANGAN_BELUM in isi
    assert isi.count("Belum siap") >= 4
    assert 'admin-baris-status perhatian' in isi  # syarat QRIS yang belum siap disorot


def test_operasional_tanpa_config_dukungan_netral_bukan_kotak_merah():
    isi = ui.operasional(_ringkas(dukungan=False), "", "")

    kartu = _kartu(isi, "dukungan")
    assert "admin-galat" not in kartu and 'role="alert"' not in kartu
    assert '<span class="admin-badge admin-status-besar">Belum siap</span>' in kartu and "nomornya tidak ditampilkan di halaman mana pun" in kartu
    assert "migrator" not in isi and "<form" not in isi
    assert '<span class="admin-badge perhatian">2 perlu dilihat</span>' in isi  # cadangan + dukungan


def test_operasional_baca_saja_tanpa_form_walau_semua_bagian_ada():
    bagian = _bagian()
    isi = ui.operasional(_ringkas(), "", "", sakelar=bagian, pendaftaran=sak.halaman_pendaftaran_baca(True),
                         status_rekening="terisi", pendaftaran_dibuka=True)

    assert "<form" not in isi and 'name="reauth"' not in isi
    assert not re.findall(r'<button(?![^>]*type="button")', isi)  # filter dan tab hanya type=button
    assert "Tampilan baca-saja" in isi


def test_operasional_kesiapan_berbaris_dengan_label_status_dan_tanpa_lompat_ke():
    isi = ui.operasional(_ringkas(siap=False), "", "")
    kesiapan = _kartu(isi, "kesiapan")
    assert "Lompat ke" not in isi and "admin-navigasi-bagian" not in isi
    assert kesiapan.count('<li class="admin-kesiapan-baris">') == 2  # Cadangan dan QRIS; tanpa Penyimpanan admin
    assert '<span class="admin-pri perhatian">● Penting</span>' in kesiapan  # cadangan belum terverifikasi
    assert '<span class="admin-pri">● Siap</span>' not in kesiapan  # tahap QRIS terbuka, tetapi syaratnya belum lengkap


def test_qris_siap_hanya_bila_terbuka_dan_syaratnya_lengkap():
    def label(tahap, siap):
        kartu = _kartu(ui.operasional(_ringkas(tahap, siap=siap), "", ""), "kesiapan")
        return re.search(r'● (\w+)</span><div class="admin-kesiapan-isi"><strong>Pembayaran QRIS', kartu).group(1)

    assert label("checkout", True) == label("penegakan", True) == "Siap"
    assert label("checkout", False) == label("penegakan", False) == "Penting"
    assert label("nonaktif", False) == label("rekonsiliasi", True) == "Tutup"


def test_operasional_label_qris_tutup_saat_tahap_menutup_pesanan_baru():
    kesiapan = _kartu(ui.operasional(_ringkas("nonaktif"), "", ""), "kesiapan")
    assert '<span class="admin-pri">● Tutup</span>' in kesiapan


def test_baris_rekening_di_antara_cadangan_dan_qris_dengan_tombol_ke_harga():
    # Arrange
    kesiapan = ui._kartu_kesiapan(_ringkas(), (False, "Bank Contoh · ********0129"))

    # Act
    urutan = [kesiapan.index("<strong>%s</strong>" % judul)
              for judul in ("Cadangan data", "Rekening transfer", "Pembayaran QRIS (Midtrans)")]

    # Assert
    assert urutan == sorted(urutan)
    assert '<span class="admin-pri">● Siap</span><div class="admin-kesiapan-isi"><strong>Rekening transfer</strong>' in kesiapan
    assert '<a class="admin-antrean-cta admin-kesiapan-aksi" href="/admin/harga">Harga &amp; rekening</a>' in kesiapan
    assert "Bank Contoh · ********0129" in kesiapan


def test_baris_rekening_belum_diisi_menambah_hitungan_perlu_dilihat():
    # Arrange + Act: cadangan belum tercatat (penting) dan rekening kosong (penting); dukungan terisi
    kesiapan = ui._kartu_kesiapan(_ringkas(), (True, "Belum diisi"))

    # Assert
    assert '<span class="admin-badge perhatian">2 perlu dilihat</span>' in kesiapan
    assert '<span class="admin-pri perhatian">● Penting</span><div class="admin-kesiapan-isi"><strong>Rekening transfer</strong>' in kesiapan


def test_syarat_qris_selalu_tertutup_walau_belum_lengkap():
    isi = ui.operasional(_ringkas(siap=False), "", "")

    assert 'admin-kesiapan-syarat" open' not in isi
    assert "0 dari 4 syarat siap" in _kartu(isi, "kesiapan")


# Istilah yang dulu tampil di tab ini dan tidak dipahami Pemilik (15 Des 2026). Nilai form dan label sumber tidak berubah.
ISTILAH_TEKNIS = ("SLA", "URL", "wa.me", "rollback", "tahap internal", "revisi", "prasyarat", "nonaktif", "rekonsiliasi",
                  "checkout", "penegakan", "terkonfigurasi", "sandbox", "bundle", "cutoff", "restore", "provider",
                  "verifikasi", "konfigurasi", "kanal", "refund", "notifikasi", "panel", "operator", "detail teknis")


def _tanpa_tag(isi):
    return re.sub(r"<[^>]+>", " ", isi).lower()


def test_tab_layanan_tanpa_istilah_teknis_di_semua_keadaan():
    label_backup = (("Belum terverifikasi", None), ("Bukti backup tidak valid", None), ("Bundle valid", 1790000000),
                    ("Bundle valid; perlu rekonsiliasi sebelum restore", 1790000000))
    keadaan = [{**_ringkas(tahap, siap=siap), "pembayaran": sambungan, "backup": label, "backup_cutoff": cutoff}
               for tahap in ui.TAHAP_PEMBAYARAN for siap in (True, False)
               for sambungan in ("Nonaktif", "Tahap checkout", "Terkonfigurasi", "Sandbox terkonfigurasi", "Belum dikonfigurasi")
               for label, cutoff in label_backup]
    keadaan += [_ringkas(dukungan=False), {**_ringkas(), "pembayaran_config": None}]

    for ringkas in keadaan:
        tahap = (ringkas["pembayaran_config"] or {"tahap": "nonaktif"})["tahap"]
        form = ui.formulir("pembayaran", "c", "t", ui.stepper_tahap(tahap), "Simpan status QRIS")
        isi = ui.operasional(ringkas, form, ui.formulir_dukungan("c", "t", _config()))
        teks = _tanpa_tag(isi.split('id="panel-layanan"', 1)[1].split(">", 1)[1])
        for istilah in ISTILAH_TEKNIS:
            assert istilah.lower() not in teks, (istilah, ringkas["pembayaran"], ringkas["backup"])


def test_baris_cadangan_menyebut_keadaan_sebenarnya():
    def baris(label, cutoff):
        return _kartu(ui.operasional({**_ringkas(), "backup": label, "backup_cutoff": cutoff}, "", ""), "kesiapan")

    assert ui.COPY_CADANGAN_BELUM in baris("Belum terverifikasi", None)
    assert ui.COPY_CADANGAN_RUSAK in baris("Bukti backup tidak valid", None)
    assert "Cadangan lengkap. Isinya data sampai " in baris("Bundle valid", 1790000000)


def test_baris_qris_menyebut_sambungan_dan_jumlah_syarat():
    def teks(label, siap=False):
        return _kartu(ui.operasional({**_ringkas("nonaktif", siap=siap), "pembayaran": label}, "", ""), "kesiapan")

    assert "Belum tersambung ke Midtrans · 0 dari 4 syarat siap" in teks("Nonaktif")
    assert "Tersambung ke Midtrans mode uji coba · 0 dari 4 syarat siap" in teks("Sandbox terkonfigurasi")
    assert "Tersambung ke Midtrans · 4 dari 4 syarat siap" in teks("Terkonfigurasi", siap=True)


def test_penyimpanan_admin_tidak_tampil_dan_tidak_ikut_hitungan_perlu_dilihat():
    siap = ui.operasional({**_ringkas(), "admin": "Siap"}, "", "")
    belum = ui.operasional({**_ringkas(), "admin": "Perlu diperiksa"}, "", "")

    assert "Penyimpanan admin" not in belum
    assert _kartu(belum, "kesiapan") == _kartu(siap, "kesiapan")


def test_kesiapan_tanpa_kaki_cadangan_dan_tanpa_tombol_periksa_cadangan():
    isi = ui.operasional(_ringkas(), "", "")

    assert "Cadangan yang valid belum tentu" not in isi
    assert "Periksa cadangan" not in isi


def test_kartu_rekening_lama_tidak_ada_di_sakelar_dan_rekening_lewat_baris_kesiapan():
    isi = ui.operasional(_ringkas(), "", "", kesiapan_rekening=(False, "Bank Contoh · ****0129"))

    assert 'id="rekening"' not in isi
    assert "Rekening transfer" in _kartu(isi, "kesiapan") and "Bank Contoh · ****0129" in _kartu(isi, "kesiapan")

"""Kontrak renderer murni pusat kendali admin readonly."""

from dataclasses import asdict, replace
from datetime import datetime
import re
from pathlib import Path

import admin_labels as L
import admin_pages as pages
import admin_queries as q
import admin_style
from admin_antrean_pages import AntreanAdmin, ItemAntrean, SinyalNav


PENGGUNA_BERBAHAYA = 'admin"><script>RAHASIA-XSS</script>'


def _ringkasan():
    return q.RingkasanAdmin(
        2,
        3,
        2,
        4,
        2,
        4,
        1,
        (
            q.HitungPerhatian("student_without_login", 1),
            q.HitungPerhatian("orphan_login", 1),
        ),
        (
            q.LoginBermasalah(
                "akun_login_yatim", "login-yatim", 999, "orphan_login", 0
            ),
        ),
        (
            q.AktivitasSesi(
                9, 7, "Ari <b>", "keluarga&aman", "P4",
                "2026-09-13", "2026-09-13 09:00:00", False,
            ),
            q.AktivitasSesi(
                8, 6, "Bela", "keluarga-b", "P3",
                "2026-09-12", "2026-09-12 09:00:00", True,
            ),
        ),
    )


def _keluarga(cari=""):
    return q.HalamanKeluarga(
        (
            q.KeluargaRingkas(
                "akun_guru_demo", "keluarga<script>", "orang_tua",
                2, 3, "2026-09-13 09:00:00", (),
            ),
            q.KeluargaRingkas(
                None, "", "pemilik_kosong", 1, 0, None, ("owner_empty",),
            ),
        ),
        52,
        1,
        25,
        3,
        cari,
        "semua",
        "semua",
    )


def _siswa(cari=""):
    return q.HalamanSiswa(
        (
            q.SiswaRingkas(
                7, "Ari & <B>", "P4", "keluarga<script>",
                "akun_guru_demo", "orang_tua", None, None,
                3, "2026-09-13 09:00:00", ("student_without_login",),
            ),
        ),
        51,
        1,
        25,
        3,
        cari,
        "",
        "semua",
        "",
    )


def test_frame_enam_menu_privasi_dan_fallback_section():
    isi = pages.render_ringkasan(_ringkasan())
    html = pages.halaman_admin(
        "section-asing", isi, pengguna=PENGGUNA_BERBAHAYA
    ).decode()

    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="id">' in html
    assert '<main id="konten-admin" tabindex="-1" aria-labelledby="judul-admin">' in html
    assert '<aside class="admin-sidebar">' in html
    assert '<details class="admin-nav-mobile">' in html
    assert '<strong>Hari ini</strong>' in html
    assert 'aria-label="Bagian panel pengelola"' in html
    navigasi = html.split('<nav class="admin-nav admin-menu"', 1)[1].split("</nav>", 1)[0]
    assert navigasi.count('aria-current="page"') == 1
    assert '<a href="/admin" aria-current="page"><svg' in navigasi
    assert '<span class="admin-nav-label-menu">Hari ini</span></a>' in navigasi
    for label in (
        "Hari ini", "Anak &amp; orang tua", "Guru", "Riwayat admin"
    ):
        assert label in html
    for label_grup in ("Pembayaran", "Kelas &amp; jadwal", "Orang", "Konten", "Sistem", "Lainnya"):
        assert label_grup in navigasi
    for label_lama in ("Layanan", "Analitik", "Penjualan", "Pengguna"):  # grup lama sudah dibubarkan
        assert '<p class="admin-nav-label">%s</p>' % label_lama not in navigasi
    assert 'href="/admin/ai"' not in navigasi  # KPI/AI keluar dari menu (plan 20 Nov)
    assert '<meta name="robots" content="noindex,nofollow,noarchive">' in html
    assert '<meta name="referrer" content="no-referrer">' in html
    assert "https://" not in html
    assert "<script" not in html
    assert "onload=" not in html
    assert "onclick=" not in html
    assert PENGGUNA_BERBAHAYA not in html
    assert "&lt;script&gt;RAHASIA-XSS&lt;/script&gt;" in html


def test_ringkasan_hari_ini_tanpa_aktivitas_dan_teks_developer():
    isi = pages.render_ringkasan(_ringkasan(), antrean=AntreanAdmin())

    assert "Jumlah administratif" not in isi
    assert "Aktivitas sesi terbaru" not in isi
    assert "Tentang angka ringkasan" not in isi
    assert "Antrean beres" in isi
    assert "Tidak ada bukti, penempatan, atau pesan yang menunggu. Angka di menu ikut nol." in isi


_DEMO_BUTIR = (
    ItemAntrean("mendesak", "Pembayaran perlu diperiksa", "menunggu pemeriksaan sejak 26 Sep 2026.",
                "/admin?section=perhatian", "Periksa invoice", "Invoice", "inv_87e4…6dfec9", 23),
    ItemAntrean("penting", "Cadangan belum terverifikasi", "Belum ada cutoff.",
                "/admin?section=operasional", "Buka operasional"),
    ItemAntrean("tinjau", "Ari <b> belum punya login", "Keluarga keluarga&aman.",
                "/admin?section=siswa&id=7", "Tinjau siswa"),
)
ANTREAN_DEMO = AntreanAdmin(item=_DEMO_BUTIR, semua=_DEMO_BUTIR, total=3, mendesak=1)


def test_ringkasan_hierarki_grup_prioritas_dan_escape_nama():
    isi = pages.render_ringkasan(
        _ringkasan(), status_layanan={"Pendaftaran": ("Pendaftaran ditutup", "netral")}, antrean=ANTREAN_DEMO,
    )
    penempatan = isi.index('Penempatan <span class="admin-prioritas-jumlah">(1)</span>')
    sistem = isi.index('Sistem <span class="admin-prioritas-jumlah">(2)</span>')
    assert penempatan < sistem
    assert isi.count('<li class="admin-antrean-item">') == 3
    assert '<span aria-hidden="true">●</span> Mendesak' in isi
    assert '<span aria-hidden="true">●</span> Penting' in isi
    assert '<span aria-hidden="true">●</span> Ringan' in isi
    assert '<span class="admin-umur">23 hari</span>' in isi  # "lewat 24 jam" hanya untuk butir bukti transfer
    assert 'Ari &lt;b&gt; belum punya login' in isi and 'Ari <b> belum' not in isi
    assert 'href="/admin?section=siswa&amp;id=7"' in isi
    assert "Kondisi layanan" in isi and "Pendaftaran ditutup" in isi
    assert "Jumlah administratif" not in isi and "Aktivitas sesi terbaru" not in isi
    assert "Lihat semua" not in isi  # tiap grup masih <= 4 baris


def test_ringkasan_antrean_memotong_per_grup_dan_tombol_lihat_semua():
    butir = tuple(
        ItemAntrean("mendesak", "Bukti %d" % n, "Keterangan.", "/admin/pesanan/verifikasi?order=ord_%d" % n, "Periksa")
        for n in range(5)
    )
    banyak = AntreanAdmin(item=butir[:4], semua=butir, total=57, mendesak=5)
    isi = pages.render_ringkasan(_ringkasan(), antrean=banyak)
    assert 'Bukti transfer <span class="admin-prioritas-jumlah">(5)</span>' in isi
    assert isi.count('<li class="admin-antrean-item">') == 4
    assert "Lihat semua 5" in isi and "1 lainnya, terlama di atas." in isi


def test_ringkasan_kosong_tidak_mengarang_kasus_atau_panel_login():
    data = replace(_ringkasan(), perhatian=(), login_bermasalah=(), aktivitas_terbaru=())
    isi = pages.render_ringkasan(data, antrean=AntreanAdmin())
    assert 'Antrean beres' in isi
    assert 'id="login-perlu-perhatian"' not in isi
    assert 'Prioritas 1' not in isi
    assert 'Kondisi layanan' in isi


def test_ringkasan_layanan_nada_dan_escape_dan_sumber_hilang():
    isi = pages.render_ringkasan(
        _ringkasan(), status_layanan={'AI': '<belum siap>', 'Backup': ('belum terverifikasi', 'perhatian'),
                                      'Pendaftaran': ('dibuka', 'baik'), 'X': ('y', 'asing')},
        antrean=AntreanAdmin(layanan_tersedia=False),
    )
    assert '&lt;belum siap&gt;' in isi and '<belum siap>' not in isi
    assert 'admin-chip-perhatian' in isi and 'admin-chip-baik' in isi
    assert isi.count('admin-chip-netral') == 2  # '<belum siap>' tanpa nada + nada asing


def test_ringkasan_bagian_lama_diganti_grup_antrean_dan_sakelar_fitur():
    isi = pages.render_ringkasan(_ringkasan(), antrean=ANTREAN_DEMO)
    assert 'id="login-perlu-perhatian"' not in isi
    assert '<details class="admin-kartu admin-catatan admin-definisi">' not in isi
    assert 'href="/admin?section=operasional">Buka operasional' in isi  # jalur item berasal dari data
    assert 'href="/admin/sakelar">Sakelar fitur' in isi  # satu CTA kondisi layanan
    assert 'Maksimal 10 catatan' not in isi


def test_nav_badge_titik_dan_label_persis_mockup():
    isi = pages.halaman_admin('ringkasan', '', pengguna='Pengelola',
                              sinyal=SinyalNav(total=4, mendesak=1, operasional_perhatian=True)).decode()
    for label in ('Hari ini', 'Kotak masuk', 'Harga &amp; rekening', 'Penempatan &amp; peserta',
                  'Kelompok Mini', 'Jadwal Private', 'Ketersediaan guru', 'Pesan WhatsApp',
                  'Anak &amp; orang tua', 'Guru', 'Lembaga', 'Kurikulum',
                  'Topik Cek Kemampuan', 'Templat pesan', 'Profil guru publik',
                  'Sakelar fitur', 'Aturan les', 'Riwayat admin'):
        assert '<span class="admin-nav-label-menu">%s</span>' % label in isi
    assert '<span class="admin-nav-label-menu">Langganan lama</span>' in isi  # mockup: butir di grup Lainnya
    assert isi.count('<svg') >= 20  # ikon per menu, desktop + seluler
    assert 'admin-nav-badge">4<span class="admin-sr"> hal menunggu keputusan' in isi
    assert 'role="img" aria-label="Perlu perhatian"' in isi
    # Toggle seluler membawa badge total Hari ini (angka yang sama dengan butir menu Hari ini).
    toggle = isi.split('<details class="admin-nav-mobile">', 1)[1].split('</summary>', 1)[0]
    assert 'admin-nav-badge">4<span class="admin-sr"> hal menunggu keputusan' in toggle
    tanpa = pages.halaman_admin('ringkasan', '', pengguna='Pengelola').decode()
    assert 'admin-nav-badge"' not in tanpa and 'Perlu perhatian' not in tanpa


def test_nav_tanpa_total_tidak_menampilkan_badge_toggle():
    isi = pages.halaman_admin('ringkasan', '', pengguna='P', sinyal=SinyalNav(total=0, mendesak=2)).decode()
    toggle = isi.split('<details class="admin-nav-mobile">', 1)[1].split('</summary>', 1)[0]
    assert 'admin-nav-badge' not in toggle


def test_sidebar_dan_kartu_memakai_design_system_tanpa_js_baru():
    import design_tokens as T
    isi = pages.halaman_admin('ringkasan', '', pengguna='Pengelola Demo').decode()
    assert 'class="admin-alis">Pusat kendali' not in isi
    assert '/aset/mark-sederhana.svg' in isi
    assert 'admin-brand-mark' not in isi
    assert 'admin-antrean' in admin_style.GAYA_ADMIN
    assert T.FONT_HEADLINE in admin_style.GAYA_ADMIN
    assert T.FONT_BODY in admin_style.GAYA_ADMIN
    assert 'overflow-x: hidden' not in admin_style.GAYA_ADMIN
    # Palang specificity: judul prioritas tetap memakai aturan komponennya.
    assert '.admin-kartu.admin-prioritas h2 {' in admin_style.GAYA_ADMIN
    assert '.admin-prioritas .admin-antrean-item h3 {' in admin_style.GAYA_ADMIN
    assert '<script' not in isi


def test_daftar_keluarga_search_post_dan_pagination_post_tidak_ke_url():
    isi = pages.render_keluarga(_keluarga(cari="cari%rahasia<&"), csrf="csrf-sintetis")

    assert 'class="admin-form-cari" method="post" action="/admin">' in isi
    assert 'name="cari"' in isi
    assert "?cari=" not in isi
    assert 'method="post"' in isi
    assert isi.count('name="cari" value="cari%rahasia&lt;&amp;"') == 1
    assert "keluarga<script>" not in isi
    assert "keluarga&lt;script&gt;" in isi
    assert 'id=tidak-tersedia' not in isi
    assert "Pemilik kosong" in isi


def test_daftar_siswa_escape_label_filter_dan_tanpa_tombol_mutasi():
    keluarga = _keluarga().item
    isi = pages.render_siswa(_siswa(cari="Ari<&"), keluarga, csrf="csrf-sintetis")

    assert 'class="admin-form-cari admin-form-siswa" method="post"' in isi
    assert "Ari &amp; &lt;B&gt;" in isi
    assert "keluarga&lt;script&gt;" in isi
    assert 'href="/admin?section=siswa&amp;id=7"' in isi
    assert "QR / tautan HP" in isi  # label lama 'Belum ada login tertaut' diganti pil netral (D2)
    for terlarang in (
        "Hapus", "Reset sandi", "Buat akun", "Simpan", "Ubah kelas",
        'type="password"', "confirm(", "onsubmit=",
    ):
        assert terlarang not in isi


def test_detail_menyebut_keluarga_dan_hanya_tautan_existing():
    siswa = _siswa()
    detail_keluarga = q.DetailKeluarga(_keluarga().item[0], siswa)
    detail_siswa = q.DetailSiswa(
        siswa.item[0],
        (q.SesiRingkas(9, "2026-09-13", "2026-09-13 09:00:00", "P4", False),),
    )

    html_keluarga = pages.render_detail_keluarga(detail_keluarga)
    html_siswa = pages.render_detail_siswa(detail_siswa)

    assert "keluarga&lt;script&gt;" in html_keluarga
    assert "Ari &amp; &lt;B&gt;" in html_keluarga
    assert "keluarga&lt;script&gt;" in html_siswa
    assert 'href="/anak/7?section=rencana"' in html_siswa
    assert 'href="/anak/7?section=perkembangan"' in html_siswa
    assert 'href="/sesi/9"' in html_siswa
    assert "bukan status belajar atau kelulusan" in html_siswa
    assert '<form' not in html_keluarga
    assert '<form' not in html_siswa


def test_tindakan_tanpa_target_tidak_menyediakan_form_reset():
    """Panel aktif tidak lagi memiliki dropdown target kosong versi lama."""
    isi = pages.form_tindakan_akun("", "guru", "csrf-sintetis", {})
    assert "<form" not in isi
    assert 'name="sandi_baru"' not in isi
    assert '<button' not in isi
    admin = pages.form_tindakan_akun("admin-demo", "admin", "csrf", {
        "account_password_reset": "token-sintetis",
    })
    assert "hanya dapat dibaca" in admin and "<form" not in admin


def test_kelola_akun_satu_pintu_dan_konfirmasi_login_eksplisit():
    daftar = pages.render_keluarga(_keluarga(), csrf='sintetis')
    assert 'Kelola akun' not in daftar  # tombol per baris kini satu "Buka" (D1)
    assert daftar.count('>Buka</a>') == 1
    assert daftar.count('href="/admin?section=keluarga&amp;id=akun_guru_demo"') == 1
    detail = pages.render_detail_keluarga(q.DetailKeluarga(_keluarga().item[0], _siswa()))
    assert 'Tinjau penghapusan login' in detail
    assert 'Data siswa dan riwayat tetap tersimpan' in detail
    form = pages.form_tindakan_akun('keluarga<script>', 'guru', 'csrf', {'account_login_delete': 'token'})
    assert 'Hapus akun login orang tua' in form
    assert 'Akun login murid tidak ikut dihapus' in form
    assert 'keluarga&lt;script&gt;' in form
    assert 'name="konfirmasi" value="1" required' in form
    assert 'data-konfirmasi-login=' in form
    assert 'Batal' in form
    assert 'action="/admin/akun"' in form


def test_css_scoped_memakai_token_dan_responsif():
    css = admin_style.GAYA_ADMIN
    berkas = sorted(Path(admin_style.__file__).parent.glob("admin_style*.py"))
    assert len(berkas) >= 5  # façade + bagian tema/komponen/fitur/layar
    sumber = "".join(p.read_text(encoding="utf-8") for p in berkas)

    assert "body.admin-readonly" in css
    assert "@media (max-width: 51.25rem)" in css
    assert "@media (max-width: 32rem)" in css
    assert "min-height: 44px" in css
    assert ":focus-visible" in css
    assert "overflow-x: auto" in css
    assert "@media screen and (prefers-color-scheme: dark)" in css
    assert "color-scheme: dark" in css
    assert "var(--admin-latar)" in css
    assert "#" not in sumber
    assert "url(" not in css
    assert "@import" not in css


def test_renderer_hanya_menerima_dto_tanpa_credential_field():
    objek = [
        _ringkasan(),
        _keluarga(),
        _siswa(),
    ]
    gabung = repr([asdict(item) for item in objek])
    html = (
        pages.render_ringkasan(objek[0])
        + pages.render_keluarga(objek[1])
        + pages.render_siswa(objek[2], objek[1].item)
    )
    for nama in ("password", "sandi", "garam", "kunci", "token", "credential"):
        assert nama not in gabung.casefold()
        assert nama not in html.casefold()


def _riwayat_contoh():
    from admin_history_store import EntriRiwayat, HalamanRiwayat

    entri = EntriRiwayat(
        "op_1", "admin-demo", "account_password_reset", "akun", "akun_1",
        None, "ok", None, None, None, "ok", 1759488000, (),
    )
    return HalamanRiwayat((entri,), 1, 1, 25, 1)


SEKARANG_RIWAYAT = datetime(2025, 10, 3, 20, 0, tzinfo=L.WIB)  # 1759488000 = 3 Okt 2025 17.40 WIB


def _entri(aksi, dibuat, actor="admin-demo", target="akun_1", jenis="account"):
    from admin_history_store import EntriRiwayat
    return EntriRiwayat(
        "op_" + str(dibuat), actor, aksi, jenis, target, None, "ok", None, None, None, "ok", dibuat, (),
    )


def test_riwayat_filter_jenis_berupa_chip_get_tanpa_select_dan_lolos_xss():
    isi = pages.render_riwayat(
        _riwayat_contoh(),
        filter_data={"aksi": "account_password_reset", "actor_id": 'jahat"><script>'},
        sekarang=SEKARANG_RIWAYAT,
    )
    # F12: filter Jenis = chip GET (satu chip per jenis tindakan + Semua), bukan select.
    assert 'name="aksi"' not in isi.split("<form", 1)[0]
    assert "admin-jenis-riwayat" in isi and 'aria-label="Jenis tindakan"' in isi
    assert isi.count('class="admin-chip admin-chip-jenis"') == len(rw_label_aksi()) + 1
    assert '<option value="account_password_reset" selected>Reset sandi</option>' not in isi
    assert 'aria-current="true" href="/admin?section=riwayat&amp;aksi=account_password_reset' in isi
    assert re.search(r'&amp;aksi=account_password_reset[^"]*">Reset sandi</a>', isi)
    # Tiga chip rentang cepat tetap ada dan tidak tercampur chip jenis.
    assert isi.count('class="admin-chip"') == 3
    assert 'name="aksi" value="account_password_reset"' in isi  # filter jenis ikut tersimpan di form tanggal
    assert '<script>' not in isi
    assert '%3Cscript%3E' in isi  # actor_id lolos urlencode di tautan rentang
    assert 'class="admin-tombol admin-tombol-sekunder">Saring riwayat<' in isi


def rw_label_aksi():
    import admin_riwayat_pages as rw
    return tuple(rw.LABEL_AKSI)


def test_riwayat_satu_baris_filter_get_tanpa_jenis_aktif_saat_kosong():
    isi = pages.render_riwayat(_riwayat_contoh(), filter_data={}, sekarang=SEKARANG_RIWAYAT)
    assert isi.count('<form method="get"') == 1
    for nama in ("actor_id", "mulai", "selesai"):
        assert 'name="%s"' % nama in isi
    assert 'name="aksi"' not in isi  # tanpa filter jenis, tidak ada field aksi
    assert 'aria-current="true" href="/admin?section=riwayat">Semua' in isi
    assert 'aria-current="true"' not in isi.replace('aria-current="true" href="/admin?section=riwayat">Semua', "")


def test_riwayat_rentang_cepat_mengisi_mulai_selesai_dan_mempertahankan_filter_lain():
    import re
    from urllib.parse import parse_qs, urlsplit
    isi = pages.render_riwayat(
        _riwayat_contoh(), filter_data={"aksi": "account_session_revoke", "actor_id": "admin-demo", "halaman": "3"},
        sekarang=SEKARANG_RIWAYAT,
    )
    tautan = re.findall(r'<a class="admin-chip"[^>]*href="([^"]+)">([^<]+)</a>', isi)
    hasil = {nama: parse_qs(urlsplit(h.replace("&amp;", "&")).query) for h, nama in tautan}
    assert set(hasil) == {"Hari ini", "7 hari", "30 hari"}
    assert hasil["Hari ini"]["mulai"] == hasil["Hari ini"]["selesai"] == ["2025-10-03"]
    assert hasil["7 hari"]["mulai"] == ["2025-09-27"] and hasil["30 hari"]["mulai"] == ["2025-09-04"]
    for query in hasil.values():
        assert query["section"] == ["riwayat"] and query["aksi"] == ["account_session_revoke"]
        assert query["actor_id"] == ["admin-demo"] and "halaman" not in query


def test_riwayat_dikelompokkan_per_hari_kalimat_dan_id_teknis_di_rincian():
    from admin_history_store import HalamanRiwayat
    hari = 86400
    sekarang_ts = int(SEKARANG_RIWAYAT.timestamp())
    entri = (
        _entri("account_password_reset", sekarang_ts - 60, actor='pelaku<b>', target="akun_hari_ini"),
        _entri("student_delete", sekarang_ts - 120, target="siswa_hari_ini", jenis="student"),
        _entri("account_session_revoke", sekarang_ts - hari, target="akun_kemarin"),
        _entri("registration_config_update", sekarang_ts - 3 * hari, target="reg", jenis="registration_config"),
    )
    isi = pages.render_riwayat(HalamanRiwayat(entri, 4, 1, 25, 1), filter_data={}, sekarang=SEKARANG_RIWAYAT)
    judul = re.findall(r"<h3>([^<]+)</h3>", isi)
    assert judul == ["Hari ini", "Kemarin", "30 Sep 2025"]
    assert isi.count('<li class="admin-entri">') == 4
    assert "Pengelola melakukan <strong>reset sandi</strong> pada akun." in isi
    assert "Pengelola melakukan <strong>hapus siswa kosong</strong> pada siswa." in isi
    assert "pada pengaturan pendaftaran." in isi
    # ID mentah hanya di <details> "Rincian", tidak di kalimat; markup pelaku di-escape.
    kalimat = "".join(re.findall(r'<span class="admin-entri-kalimat">(.*?)</span>', isi))
    assert "akun_hari_ini" not in kalimat and "pelaku" not in kalimat
    rincian = re.findall(r'<details class="admin-lipat-kecil"><summary>Rincian</summary>(.*?)</details>', isi)
    assert len(rincian) == 4 and "akun_hari_ini" in rincian[0] and "account_password_reset" in rincian[0]
    assert "pelaku&lt;b&gt;" in rincian[0] and "pelaku<b>" not in isi
    assert isi.count('class="admin-badge bien">Berhasil') == 4
    assert "<table" not in isi


def test_riwayat_kosong_tetap_menampilkan_pesan_dan_catatan():
    from admin_history_store import HalamanRiwayat
    isi = pages.render_riwayat(HalamanRiwayat((), 0, 1, 25, 1), filter_data={}, sekarang=SEKARANG_RIWAYAT)
    assert "Belum ada tindakan admin." in isi and "0 hasil" in isi
    assert "Riwayat dimulai saat fitur aktif" in isi


def test_chip_daftar_menampilkan_hitungan_facet_dan_chip_normal():
    facet = (
        ("semua", 8), ("perlu_perhatian", 3), ("student_without_login", 1),
        ("owner_without_account", 2), ("normal", 5),
    )
    from dataclasses import replace
    isi = pages.render_siswa(replace(_siswa(), cari="", jumlah_facet=facet), (), csrf="x")

    for label, jumlah in (
        ("Semua", 8), ("Perlu perhatian", 3), ("Tanpa login", 1),
        ("Pemilik tanpa akun", 2), ("Normal", 5),
    ):
        assert '%s<span class="admin-cnt">%d</span></a>' % (label, jumlah) in isi
    assert "status=normal" in isi and "status=perlu_perhatian" in isi


def test_chip_keluarga_membawa_hitungan_dan_normal():
    from dataclasses import replace
    facet = (("semua", 7), ("perlu_perhatian", 2), ("tanpa_siswa", 1), ("normal", 4))
    isi = pages.render_keluarga(replace(_keluarga(), cari="", jumlah_facet=facet), csrf="x")

    for label, jumlah in (("Semua", 7), ("Perlu perhatian", 2), ("Belum ada siswa", 1), ("Normal", 4)):
        assert '%s<span class="admin-cnt">%d</span></a>' % (label, jumlah) in isi


def test_tabel_siswa_avatar_tindakan_dan_scope_kolom():
    isi = pages.render_siswa(_siswa(), (), csrf="x")

    assert isi.count('<th scope="col"') == 7
    assert '<span class="admin-avatar" aria-hidden="true">A</span>' in isi
    assert '>Buka</a>' in isi and '>Tinjau</a>' not in isi  # satu label tombol, tujuan sama
    assert 'class="admin-redup">Belum diisi</span>' in isi
    assert "Diurutkan menurut nama." in isi
    normal = q.SiswaRingkas(8, "Budi", "P3", "p", "a", "orang_tua", None, "budi", 0, None, (), 4)
    from dataclasses import replace
    halaman = pages.render_siswa(replace(_siswa(), item=(normal,)), (), csrf="x")
    assert '>Buka</a>' in halaman and '<span class="admin-badge">Normal</span>' in halaman
    assert "Kelas 4" in halaman


def test_keluarga_nama_bukan_tautan_kedua_dan_tanpa_id_tetap_strip():
    kosong = q.KeluargaRingkas(None, "pemilik-x", "pemilik_tanpa_akun", 1, 0, None, ("owner_without_account",))
    from dataclasses import replace
    isi = pages.render_keluarga(replace(_keluarga(), item=(kosong,)), csrf="x")
    assert "<td>—</td>" in isi
    assert ('admin-sel-nama"><span class="admin-avatar" aria-hidden="true">p</span>'
            '<span class="admin-sel-teks"><span>pemilik-x</span>'
            '<span class="admin-sel-sub">Belum punya akun · 0 sesi</span>') in isi


def _status_pendaftaran(dibuka=True, kode="closed_maintenance"):
    import admin_registration as reg
    return reg.StatusPendaftaran(True, dibuka, kode, 3)


def test_pendaftaran_kontrak_form_tidak_berubah():
    isi = pages.render_bagian_pendaftaran(_status_pendaftaran(), csrf="csrf<x>", token="tok")

    assert '<form class="admin-form-bagian" method="post" action="/admin/pendaftaran">' in isi
    assert isi.count('<form') == 1
    for tersembunyi in (
        '<input type="hidden" name="aksi" value="registration_config_update">',
        '<input type="hidden" name="csrf" value="csrf&lt;x&gt;">',
        '<input type="hidden" name="tinjauan" value="tok">',
    ):
        assert tersembunyi in isi
    assert 'name="dibuka" value="1" checked' in isi
    assert '<input type="radio" name="pesan_kode" value="closed_maintenance" checked>' in isi
    assert 'name="reauth" required autocomplete="current-password"' in isi
    assert 'name="judul"' not in isi and '<textarea' not in isi and '<script' not in isi
    assert 'Diminta untuk setiap perubahan pengaturan.' in isi


def test_bagian_pendaftaran_di_pengaturan_layanan_punya_id_dan_pratinjau_dalam_blok_ubah():
    isi = pages.render_bagian_pendaftaran(_status_pendaftaran(False), csrf="c", token="t")

    assert '<section class="admin-kartu admin-kartu-baris" id="pendaftaran" aria-labelledby="judul-pendaftaran">' in isi
    assert '<span class="admin-ubah-tutup">Lihat pratinjau</span>' in isi
    # form selalu di dalam baris pertama (terlipat); pratinjau di baris kedua (juga terlipat)
    assert isi.index('<details class="admin-baris-ubah">') < isi.index('<form class="admin-form-bagian"') < isi.index("</details>")
    assert isi.index("</details>") < isi.index('class="admin-pratinjau"')


def test_pendaftaran_status_teks_dan_pratinjau_mengikuti_keadaan():
    buka = pages.render_bagian_pendaftaran(_status_pendaftaran(True, "closed_standard"), csrf="c", token="t")
    tutup = pages.render_bagian_pendaftaran(_status_pendaftaran(False, "closed_maintenance"), csrf="c", token="t")

    assert '<h2 id="judul-pendaftaran"><span class="admin-titik-status" aria-hidden="true"></span>Pendaftaran mandiri</h2>' in buka
    assert '<span class="admin-badge admin-status-besar bien">Dibuka</span>' in buka and "admin-titik-netral" not in buka
    assert "pesan ini belum tampil" in buka
    assert '<div class="admin-pratinjau"><strong>Pendaftaran baru sedang ditutup</strong>' in buka
    assert '<span class="admin-titik-status admin-titik-netral" aria-hidden="true"></span>Pendaftaran mandiri</h2>' in tutup
    assert '<span class="admin-badge admin-status-besar">Ditutup</span>' in tutup
    assert 'name="dibuka" value="1" checked' not in tutup
    assert '<div class="admin-pratinjau"><strong>Pendaftaran sementara ditutup untuk pemeliharaan</strong>' in tutup
    assert "Pesan tersimpan. Pratinjau diperbarui setelah pengaturan disimpan." in tutup

def test_riwayat_tab_jenis_dan_kartu_tabel_di_tiga_tampilan():
    import admin_riwayat_pages as rw
    from admin_history_store import HalamanRiwayat

    tindakan = pages.render_riwayat(_riwayat_contoh(), filter_data={})
    kosong = HalamanRiwayat((), 0, 1, 25, 1)
    ai = pages.render_riwayat_ai(kosong, filter_data={"aksi": "ai_synthetic_test"})
    batch = pages.render_audit_batch(kosong, filter_data={"status": "partial"})

    for isi in (tindakan, ai, batch):
        # P9-5: lima tab sudah diganti daftar gabungan; halaman ini hanya menautkan kembali ke daftar.
        assert 'aria-label="Jenis riwayat"' not in isi
        assert 'href="/admin?section=riwayat">Riwayat admin</a>' in isi
        # Tab Tindakan kini berupa daftar per hari (bukan tabel); AI dan batch tetap tabel.
        if isi is not tindakan:
            assert '<th scope="col"' in isi
        assert "ID ditampilkan lengkap" in isi
        assert 'method="get" action="/admin"' in isi
    assert "1 hasil" in tindakan and "0 hasil" in ai
    assert 'name="sumber" value="ai"' in ai and 'name="sumber" value="batch"' in batch
    assert 'name="status"' in batch and 'name="status"' not in tindakan
    assert '<option value="partial" selected>' in batch
    sekunder = 'class="admin-tombol admin-tombol-sekunder">'
    assert sekunder + 'Saring riwayat<' in ai and sekunder + 'Saring batch<' in batch
    assert rw.nav_riwayat(None).count("aria-current") == 0


def test_riwayat_id_pelaku_lengkap_tanpa_elipsis_dan_catatan_tetap():
    isi = pages.render_riwayat(_riwayat_contoh(), filter_data={})

    assert "admin-demo" in isi and "…" not in isi
    assert "Riwayat dimulai saat fitur aktif; bukan semua aktivitas belajar." in isi
    assert "Tidak ada kejadian lama yang direka ulang." in isi

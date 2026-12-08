"""Regresi navigasi datar, token scoped dan aksesibilitas admin sintetis."""
import re
import pytest
import admin_pages as P
import admin_style
import design_tokens as T


def _aturan(selector):
    cocok = re.search(r'(?:^|\n)' + re.escape(selector) + r'\s*\{([^}]+)\}', admin_style.GAYA_ADMIN)
    assert cocok, selector
    return cocok.group(1)


BUTIR_MENU = [sid for _grup, daftar in P.GRUP_SECTION for sid in daftar]
LAINNYA = dict(P.GRUP_SECTION)[P.GRUP_LAINNYA]


@pytest.mark.parametrize('section', [item[0] for item in P.SECTION])
def test_menu_dua_permukaan_satu_aktif_dan_lainnya_terlipat_kecuali_aktif(section):
    """Menu kini punya satu <details> native (grup Lainnya); sebelumnya menu sepenuhnya datar tanpa disclosure.

    Setiap id section yang sah (termasuk yang tidak punya butir sendiri) menyorot tepat satu butir di kedua permukaan."""
    html = P.halaman_admin(section, '', pengguna='Pengelola Contoh').decode()
    navs = re.findall(r'<nav\b[^>]*>(.*?)</nav>', html, re.S)
    assert len(navs) == 2
    aktif = P.MENU_INDUK.get(section, section)
    assert aktif in BUTIR_MENU
    jalur = {sid: href for sid, _, href in P.SECTION}
    for nav in navs:
        assert nav.count('<details') == 1
        assert nav.count('aria-current="page"') == 1
        assert {href for href in re.findall(r'href="([^"]+)"', nav)} == {jalur[sid] for sid in BUTIR_MENU}
        for label in ('Pembayaran', 'Kelas &amp; jadwal', 'Orang', 'Konten', 'Sistem'):
            assert '<p class="admin-nav-label">%s</p>' % label in nav
        assert '<li class="admin-nav-utama">' in nav  # Hari ini tanpa judul grup
        assert ('<details open>' in nav) == (aktif in LAINNYA)
    assert html.count('Tampilan privat · Data operasional') == 1
    assert '<script' not in html
    assert 'Lewati navigasi' in html


def test_permukaan_admin_memakai_token_scoped():
    for selector in ('.admin-sidebar', '.admin-kartu.admin-prioritas', '.admin-nav-mobile > nav'):
        assert 'background: ' + T.ADMIN_PERMUKAAN in _aturan(selector)
    assert 'font-weight: 700' in _aturan('.admin-menu a[aria-current="page"]')
    assert 'background: ' + T.ADMIN_AKSEN_LATAR in _aturan('.admin-menu a[aria-current="page"]')
    assert 'font-size: ' + T.ADMIN_TEKS_GRUP_MENU in _aturan('.admin-nav-label')
    assert 'white-space: nowrap' in _aturan('.admin-tabel th')


def test_menu_hp_disclosure_dapat_digulir():
    menu = _aturan('.admin-nav-mobile > nav')
    for isi in ('max-height: calc(100vh - 8rem)', 'max-height: calc(100dvh - 8rem)', 'overflow-y: auto', 'overscroll-behavior: contain'):
        assert isi in menu
    html = P.halaman_admin('siswa', '', pengguna='Pengelola Contoh').decode()
    assert '<details class="admin-nav-mobile"><summary>' in html
    assert 'aria-label="Bagian panel pengelola seluler"' in html
    assert '@media (prefers-reduced-motion: reduce)' in admin_style.GAYA_ADMIN


def _kontras(teks, latar):
    def luminansi(warna):
        if len(warna) == 4:
            warna = '#' + ''.join(kanal * 2 for kanal in warna[1:])
        kanal = [int(warna[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        kanal = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in kanal]
        return .2126 * kanal[0] + .7152 * kanal[1] + .0722 * kanal[2]

    gelap, terang = sorted((luminansi(teks), luminansi(latar)))
    return (terang + .05) / (gelap + .05)


@pytest.mark.parametrize('teks,latar', [
    (T.ADMIN_TEKS_GELAP, T.ADMIN_LATAR_GELAP),
    (T.ADMIN_TEKS_GELAP, T.ADMIN_PERMUKAAN_GELAP),
    (T.ADMIN_REDUP_GELAP, T.ADMIN_PERMUKAAN_GELAP),
    (T.ADMIN_AKSEN_GELAP, T.ADMIN_LATAR_GELAP),
    (T.ADMIN_AKSEN_TEKS_GELAP, T.ADMIN_AKSEN_LATAR_GELAP),
    (T.ADMIN_BAIK_TEKS_GELAP, T.ADMIN_BAIK_LATAR_GELAP),
    (T.ADMIN_PERHATIAN_TEKS_GELAP, T.ADMIN_PERHATIAN_LATAR_GELAP),
    (T.ADMIN_BANNER_TEKS_GELAP, T.ADMIN_BANNER_LATAR_GELAP),
    (T.ADMIN_BAHAYA_TEKS_GELAP, T.ADMIN_BAHAYA_LATAR_GELAP),
    (T.ADMIN_NETRAL_TEKS_GELAP, T.ADMIN_NETRAL_LATAR_GELAP),
    (T.ADMIN_URGEN_TEKS_GELAP, T.ADMIN_PERMUKAAN_GELAP),
    (T.ADMIN_LATAR_GELAP, T.ADMIN_AKSEN_GELAP),
])
def test_paleta_gelap_admin_memenuhi_kontras_teks_normal(teks, latar):
    assert _kontras(teks, latar) >= 4.5


def test_dark_mode_mengikuti_preferensi_perangkat_tanpa_javascript():
    css = admin_style.GAYA_ADMIN
    blok = css.split('@media screen and (prefers-color-scheme: dark)', 1)[1].split(
        'body.admin-readonly[data-tema="terang"]', 1
    )[0]
    assert 'color-scheme: dark' in blok
    assert '--admin-latar: ' + T.ADMIN_LATAR_GELAP in blok
    assert '--admin-permukaan: ' + T.ADMIN_PERMUKAAN_GELAP in blok
    assert '--admin-teks: ' + T.ADMIN_TEKS_GELAP in blok
    assert '--admin-aksen: ' + T.ADMIN_AKSEN_GELAP in blok
    assert '--admin-chevron-select: ' + T.ADMIN_REDUP_GELAP in blok
    assert 'var(--admin-latar)' in T.ADMIN_LATAR
    assert '<script' not in P.halaman_admin('ringkasan', '', pengguna='Pengelola Contoh').decode()


def test_pilihan_tema_manual_menimpa_preferensi_sistem():
    css = admin_style.GAYA_ADMIN
    terang = css.split('body.admin-readonly[data-tema="terang"]', 1)[1].split(
        'body.admin-readonly[data-tema="gelap"]', 1
    )[0]
    gelap = css.split('body.admin-readonly[data-tema="gelap"]', 1)[1].split(
        'select:not([multiple]):not([size]) {', 1
    )[0]
    assert 'color-scheme: light' in terang
    assert '--admin-latar: ' + T.ADMIN_LATAR_CERAH in terang
    assert '--admin-permukaan: ' + T.ADMIN_PERMUKAAN_CERAH in terang
    assert 'color-scheme: dark' in gelap
    assert '--admin-latar: ' + T.ADMIN_LATAR_GELAP in gelap
    assert '--admin-permukaan: ' + T.ADMIN_PERMUKAAN_GELAP in gelap
    cetak = css.split('@media print', 1)[1]
    assert 'body.admin-readonly' in cetak
    assert 'color-scheme: light' in cetak
    assert '--admin-latar: ' + T.ADMIN_LATAR_CERAH in cetak


def test_menu_tema_tiga_pilihan_native_dan_aktif_eksplisit():
    html = P.halaman_admin(
        'ringkasan', '', pengguna='Pengelola Contoh', tema='gelap', csrf_tema='csrf-sintetis'
    ).decode()
    assert 'body class="admin-readonly" data-tema="gelap"' in html
    assert 'class="admin-tema" method="post" action="/admin/tema"' in html
    assert 'name="token_tema" value="csrf-sintetis"' in html
    for tema in ('sistem', 'terang', 'gelap'):
        assert 'name="tema" value="%s"' % tema in html
    assert 'name="tema" value="gelap" aria-pressed="true">Gelap</button>' in html
    menu = html.split('<form class="admin-tema"', 1)[1].split('</form>', 1)[0]
    assert menu.count('aria-pressed="true"') == 1
    assert '<script' not in html

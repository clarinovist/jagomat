"""Kontrak header anak terisolasi; semua identitas/DB pengujian sintetis."""
import re
from types import SimpleNamespace

import pytest

import child_header as H
import profile_workspace as P
import teacher_shell as S
import teacher_pages
import assistant_entitlement_runtime
from test_concise_ui import db
from test_assistant_panel_shell import StrukturPanel


@pytest.mark.parametrize('asal,hasil', [
    ('keluarga-a', 'Keluarga A'), ('keluarga-baru', 'Keluarga Baru'),
    ('Budi Santoso', 'Budi Santoso'), ('Bu-ANI', 'Bu-ANI'),
    ('andi', 'andi'), ('', 'Menu akun'),
])
def test_format_nama_tidak_mengubah_identitas_login(asal, hasil):
    assert H.nama_akun(asal) == hasil


def test_identitas_sibling_inisial_dan_escape():
    h = H.identitas({'nama':'<Anak & Uji>'}, kelas_sekolah=5, kembali='/guru')
    assert '<h1 class="st" id="judul-profil">&lt;Anak &amp; Uji&gt;</h1><span class="anak-meta-st">Kelas 5</span>' in h
    assert 'class="anak-avatar-st" aria-hidden="true">&lt;</span>' in h
    assert all(teks not in h for teks in ('st-badge','selesai','RUANG BELAJAR','profil-aksi-kepala-st'))
    assert '<svg aria-hidden="true" focusable="false"' in h
    assert 'anak-meta-st' not in H.identitas({'nama':'Contoh'})


def test_shell_shared_dan_admin_tidak_memakai_varian_baru():
    biasa = S._topbar_stitch('keluarga-a', 'guru')
    # Satu topbar di semua halaman (22 Nov 2026): varian `ringkas` profil anak dihapus.
    with pytest.raises(TypeError):
        S._topbar_stitch('keluarga-a', 'guru', ringkas=True)
    # Satu label akun di semua halaman: format tampilan sama, nama login tidak berubah.
    assert 'class="identitas-akun-st"' in biasa and '>Keluarga A</span>' in biasa
    assert '>keluarga-a</span>' not in biasa
    assert 'keluarga-&lt;uji&gt;' not in S._topbar_stitch('keluarga-<uji>', 'guru')
    assert 'Keluarga &lt;Uji&gt;' in S._topbar_stitch('keluarga-<uji>', 'guru')
    admin = P.bingkai(dict(id=1,nama='Contoh',pemilik='keluarga-a'), 'rencana', 0, '', peran='admin')
    assert 'anak-avatar-st' not in admin and 'href="/admin"' in admin
    assert 'anak-header-st' not in S._halaman_stitch('Uji', '', kelas_bungkus='guru-beranda-st').decode()






def test_css_header_scoped_sticky_dan_target_sentuh():
    css = H.GAYA_HEADER_ANAK
    assert 'position: sticky; top: 0' in css
    assert 'overflow: visible' in css
    assert 'height: 56px' in css and 'height: 48px' in css
    assert 'height: 44px' in css and 'font-weight: 700' in css
    assert '@media (max-width: 36rem)' in css and '@media (max-width: 24rem)' in css
    assert 'clip-path: inset(50%)' not in css
    layar, cetak = css.split('@media print', 1)
    assert 'display: none' not in layar and 'display:none' not in layar
    assert '.st-topbar' in cetak and '.profil-tabs-st' in cetak and 'display: none' in cetak
    assert 'outline: 3px solid' in css
    assert '--anak-identitas' in css and 'animation-range: exit 99% exit 100%' in css
    assert 'RUANG BELAJAR ANAK' not in P.bagian_identitas({'nama':'Contoh','pemilik':'guru'})


def test_tombol_tanya_tidak_menutupi_dasar_halaman():
    # Pemicu melayang setinggi TARGET_SENTUH; halaman perlu ruang bawah sebesar itu plus jarak.
    # Pil Tanya dipakai bersama semua halaman guru (22 Nov 2026): aturannya di style_stitch.
    import style_stitch
    css = style_stitch.GAYA_STITCH
    blok = re.search(r'\.pendamping-editorial-st:has\(\.pendamping-pemicu\) \{([^}]*)\}', css).group(1)
    assert 'padding-bottom: calc(' in blok and 'safe-area-inset-bottom' in blok
    assert H.T.TARGET_SENTUH in blok
    pemicu = re.search(r'\.pendamping-editorial-st \.pendamping-pemicu \{([^}]*)\}', css).group(1)
    assert 'position: fixed; top: auto' in pemicu

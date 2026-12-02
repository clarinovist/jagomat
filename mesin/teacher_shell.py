"""Bingkai, topbar, dan shell bersama halaman orang tua/guru."""
from __future__ import annotations

import html

import brand
import design_tokens as T
import profile_workspace
from child_style import GAYA_ANAK
from font_lokal import tag_font_lokal, tanpa_impor_font_cdn
from offline_browser import SKRIP_OFFLINE
from style_stitch import GAYA_STITCH
from teacher_style import (
    GAYA_GURU as GAYA,
    SKRIP_CEGAH_KIRIM_GANDA,
    SKRIP_MATA_SANDI,
)


def _badge_peran(peran: str) -> str:
    """Penanda peran pengelola yang dipakai kedua varian topbar."""
    if peran == "admin":
        return '<span class="badge-peran badge-peran-admin">Pengelola</span>'
    if peran == "guru":
        return '<span class="badge-peran badge-peran-guru">Guru</span>'
    return ""


def _topbar(pengguna: str, peran: str) -> str:
    """Topbar legacy halaman pengelola dengan menu CSS-only."""
    if peran == "admin":
        brand_href, item = "/admin", (
            '<a href="/admin">Dashboard admin</a>'
            '<a href="/admin/ai">Pengaturan AI</a>'
            '<a href="/akun?section=akun">Ganti sandi</a>'
        )
    else:
        brand_href, item = "/guru", '<a href="/akun">Akun &amp; Siswa</a>'
    siapa = html.escape(pengguna) if pengguna else ""
    return (
        f'<div class="topbar">'
        f'<a class="brand" href="{brand_href}">'
        f'{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a>'
        f'<nav class="topbar-navigasi">'
        f'<details class="menu-pengguna">'
        f'<summary>{siapa} {_badge_peran(peran)}</summary>'
        f'<div class="menu-isi">{item}'
        f'<div class="menu-pisah"></div>'
        f'<form method="post" action="/keluar" style="margin:0">'
        f'<button type="submit">Keluar</button>'
        f"</form></div></details></nav></div>"
    )


KELAS_SHELL_GURU = "shell-guru-st"


def kelas_shell(kelas_bungkus: str = "") -> str:
    """Kelas wadah halaman guru: `bungkus-st`, penanda shell bersama, lalu kelas halaman."""
    return f"bungkus-st {KELAS_SHELL_GURU} {kelas_bungkus}".strip()


def _tautan_aktif(kelas_bungkus: str) -> str:
    """Tujuan menu akun yang sedang dibuka (hanya halaman induknya, bukan turunan)."""
    kelas = set(kelas_bungkus.split())
    if "jadwal-guru-st" in kelas:
        return "/guru/jadwal"
    if "kelas-guru-st" in kelas:
        return "/guru/kelas"
    if "guru-beranda-st" in kelas or "panel-guru-st" in kelas:
        return "/guru"
    if "akun-editorial-st" in kelas and "akun-sempit-st" not in kelas:
        return "/akun"
    return ""


def _item_menu(href: str, label: str, aktif: str) -> str:
    atribut = ' aria-current="page"' if href == aktif else ""
    return f'<a href="{href}"{atribut}>{label}</a>'


def _tujuan_jadwal_guru() -> str:
    """Panel Guru hidup: "Jadwal saya" menuju Jadwal Mengajar (v2); sakelar mati = jadwal lama."""
    import guru_panel_http
    return "/guru/jadwal-mengajar" if guru_panel_http.aktif() else "/guru/jadwal"


def _topbar_stitch(
    pengguna: str, peran: str, *, bantuan: str = "", keluar: bool = True, aktif: str = "",
) -> str:
    """Topbar tunggal halaman guru: lockup kiri, menu akun CSS-only, satu pintu keluar.

    Markup dan menu sama di semua halaman; `aktif` hanya menandai item halaman ini.
    """
    from child_header import nama_akun
    if peran == "admin":
        brand_href = "/admin"
        item = (
            _item_menu("/admin", "Dashboard admin", aktif)
            + _item_menu("/admin/ai", "Pengaturan AI", aktif)
            + _item_menu("/akun?section=akun", "Ganti sandi", aktif)
        )
    else:
        brand_href = "/guru"
        item = (
            _item_menu("/guru", "Ruang guru", aktif)
            + _item_menu(_tujuan_jadwal_guru(), "Jadwal saya", aktif)
            + _item_menu("/guru/kelas", "Kelas saya", aktif)
            + _item_menu("/akun", "Akun &amp; Siswa", aktif)
        )
    siapa = html.escape(nama_akun(pengguna)) if pengguna and pengguna.strip() else ""
    ringkasan_akun = (
        '<summary><span class="identitas-akun-st">'
        f'{_badge_peran(peran)}<span class="nama-akun-st">{siapa}</span></span>'
        '<span class="panah-akun-st" aria-hidden="true">⌄</span></summary>'
        if siapa else '<summary aria-label="Menu akun">Menu</summary>'
    )
    aksi_keluar = (
        '<div class="menu-pisah"></div>'
        '<form method="post" action="/keluar">'
        '<button type="submit" class="menu-keluar-st">Keluar</button></form>'
        if keluar else ''
    )
    return (
        '<div class="st-topbar">'
        f'<a class="brand" href="{brand_href}">'
        f'{brand.mark("topbar")}'
        f'<span class="nama">{html.escape(T.NAMA_PRODUK)}</span>'
        "</a>"
        '<nav class="topbar-navigasi" aria-label="Menu akun">'
        '<details class="menu-pengguna">'
        f'{ringkasan_akun}<div class="menu-isi">{item}{aksi_keluar}'
        f"</div></details>{bantuan}</nav></div>"
    )


def _halaman(
    judul: str, isi: str, ident: tuple[str, str] | None = None,
    stitch: bool = False, kelas_bungkus: str = "", id_utama: str = "",
    privat: bool = False, skrip_privat: str = "", keluar_topbar: bool = True,
) -> bytes:
    """Bingkai pengelola; skrip privat statis harus diizinkan hash di respons HTTP."""
    if stitch:
        from style_stitch import gaya_stitch, CSS_SESI
        batang = (
            _topbar_stitch(*ident, keluar=keluar_topbar, aktif=_tautan_aktif(kelas_bungkus))
            if ident else ""
        )
        kelas = kelas_shell(kelas_bungkus)
        buka_isi = (
            f'<main class="sesi-badan-st" aria-labelledby="{html.escape(id_utama)}">'
            if id_utama else '<div class="sesi-badan-st">'
        )
        tutup_isi = "</main>" if id_utama else "</div>"
        font = tag_font_lokal() + ("" if privat else """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined&display=swap" rel="stylesheet">""")
        gaya = tanpa_impor_font_cdn(gaya_stitch())
        if 'akun-editorial-st' in kelas_bungkus.split():
            from question_variants_ui import GAYA_VARIASI
            from account_style import GAYA_AKUN
            gaya += GAYA_VARIASI + GAYA_AKUN
        skrip = '' if (privat and not skrip_privat) else f'<script>{SKRIP_OFFLINE}</script>'
        if skrip_privat:
            if SKRIP_OFFLINE in skrip_privat:
                skrip = ''
            skrip += f'<script>{skrip_privat}</script>'
        elif not privat:
            skrip += f'<script>{SKRIP_MATA_SANDI}</script><script>{SKRIP_CEGAH_KIRIM_GANDA}</script>'
        return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala()}
{font}
<style>{GAYA}{gaya}{CSS_SESI}</style></head>
<body class="st"><div class="{kelas}">{batang}{buka_isi}{isi}{tutup_isi}</div>{skrip}</body></html>""".encode()
    batang = _topbar(*ident) if ident else ""
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala()}{tag_font_lokal()}<style>{GAYA}</style></head>
<body><div class="bungkus">{batang}{isi}</div><script>{SKRIP_OFFLINE}</script><script>{SKRIP_MATA_SANDI}</script><script>{SKRIP_CEGAH_KIRIM_GANDA}</script></body></html>""".encode()


KELAS_SHELL_GURU_V2 = "panel-guru-v2-st"


def halaman_guru_v2(judul: str, isi: str, *, kelas_bungkus: str = "") -> bytes:
    """Bingkai Panel Guru v2: gaya mockup sekali, tanpa topbar lama (K5).

    Topbar lama sengaja tidak dirender (`ident=None`); merek dan profil guru ada
    di sidebar yang dibuat `guru_v2_shell`. `v1` tidak memanggil fungsi ini.
    """
    import guru_v2_style
    kelas = " ".join(x for x in (KELAS_SHELL_GURU_V2, kelas_bungkus) if x)
    return _halaman_stitch(judul, guru_v2_style.GAYA + isi, ident=None,
                           kelas_bungkus=kelas, privat=True)


def _halaman_stitch(
    judul: str, isi: str, ident: tuple[str, str] | None = None,
    kelas_bungkus: str = "", privat: bool = False, bantuan_topbar: str = "",
) -> bytes:
    """Bingkai halaman Stitch untuk dashboard dan workspace anak."""
    anak_header = "anak-header-st" in kelas_bungkus.split()
    batang = (
        _topbar_stitch(*ident, bantuan=bantuan_topbar, aktif=_tautan_aktif(kelas_bungkus))
        if ident else ""
    )
    kelas = kelas_shell(kelas_bungkus)
    font = tag_font_lokal() + ("" if privat else """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0&display=swap" rel="stylesheet">""")
    gaya = tanpa_impor_font_cdn(GAYA_STITCH)
    gaya_dasar = ''
    if "laporan-editorial-st" in kelas_bungkus.split():
        # Rincian kedua URL masih memakai kelas legacy. Stylesheet terpisah menjaga
        # @import font nonprivat tetap di awal, sebelum override profil/anak.
        from style_stitch import CSS_SESI
        gaya_dasar = f'<style>{GAYA}{CSS_SESI}</style>'
    if "profil-workspace-st" in kelas_bungkus:
        from question_variants_ui import GAYA_VARIASI
        from parent_help import GAYA as GAYA_BANTUAN
        gaya += profile_workspace.GAYA_PROFIL + GAYA_ANAK + GAYA_VARIASI + GAYA_BANTUAN
    if anak_header:
        from child_header import GAYA_HEADER_ANAK
        gaya += GAYA_HEADER_ANAK
    skrip = f"<script>{SKRIP_OFFLINE}</script>"
    if not privat:
        skrip += f"<script>{SKRIP_MATA_SANDI}</script><script>{SKRIP_CEGAH_KIRIM_GANDA}</script>"
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala(cetak=privat)}
{font}
{gaya_dasar}<style>{gaya}</style></head>
<body class="st"><div class="{kelas}">{batang}{isi}</div>{skrip}</body></html>""".encode()

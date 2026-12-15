"""Bingkai bersama Panel Guru v2: sidebar, bilah atas, menu, kartu profik guru.

K5: saat v2 aktif topbar lama tidak dirender; merek dan profil guru pindah ke
sidebar, bilah cari + lonceng tampil di semua halaman. Pencarian memakai form GET
`/guru/cari` yang sudah ada dan skrip berhash `guru_panel_v2_browser`.
"""
from __future__ import annotations

import html
import logging

import guru_v2_style as G
import guru_panel_ikon as ikon_modul
import design_tokens as T

P = G.P
_log = logging.getLogger(__name__)

_LABEL_HP = {
    "/guru": "Beranda",
    "/guru/jadwal-mengajar": "Jadwal",
    "/guru/murid": "Murid",
    "/guru/kelas": "Kelas",
    "/guru/tugas-penilaian": "Tugas",
    "/guru/jadwal-tetap": "Sedia",
    "/guru/honor": "Honor",
}


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def inisial(nama: str) -> str:
    return (nama or "G").strip()[:1].upper()


def merek() -> str:
    return (
        '<div class="%smerek"><svg width="26" height="24" viewBox="0 0 26 24" fill="none" '
        'stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true">'
        '<path d="M2 14c4-9 7 6 11-3s6 4 11-6"/></svg>'
        '<span>Jagomat<small>Panel Guru</small></span></div>' % P
    )


HREF_BILAH_HP = ("/guru", "/guru/jadwal-mengajar", "/guru/murid", "/guru/tugas-penilaian")
LABEL_LAINNYA = "Lainnya"
IKON_LAINNYA = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">'
    '<circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/></svg>'
)


def _di_bilah_hp(item: dict) -> bool:
    """Item yang tampil langsung di bilah bawah HP; sisanya masuk laci Lainnya."""
    return item["href"] in HREF_BILAH_HP


def _item_menu(item: dict, aktif: str) -> str:
    href = item["href"]
    tanda = ' aria-current="page"' if href == aktif else ""
    kelas = "" if _di_bilah_hp(item) else ' class="%shp-lainnya"' % P
    lencana = ('<span class="%sbadge">%d</span>' % (P, int(item["lencana"]))) if item.get("lencana") else ""
    gambar = ikon_modul.ikon(ikon_modul.IKON_MENU.get(href, ikon_modul.IKON_BAWAAN), 20, P + "ik")
    pendek = _LABEL_HP.get(href, item["label"].split()[0])
    return (
        '<a href="%s"%s%s>%s<span class="%slbl-d">%s</span><span class="%slbl-hp">%s</span>%s</a>'
        % (_e(href), kelas, tanda, gambar, P, _e(item["label"]), P, _e(pendek), lencana)
    )


RUTE_AKUN = "/akun"
SUB_PROFIL = "Akun dan nomor WhatsApp"
SUB_AKUN_LACI = "Kata sandi, nomor WhatsApp, anak saya"
# Keterangan singkat per item di laci Lainnya HP (mockup panel-guru.html, keputusan Pemilik 7 Des 2026).
KETERANGAN_LACI = {
    "/guru/kelas": "Kelompok yang kamu ajar",
    "/guru/lomba": "Anakmu yang ikut lomba",
    "/guru/jadwal-tetap": "Jam kosong untuk jadwal tetap dan pengganti",
    "/guru/honor": "Sesi yang sudah diajar dan honornya",
    "/lembaga": "Hanya untuk pemilik les",
}


def _kartu_lainnya(item: dict, aktif: str) -> str:
    href = item["href"]
    tanda = ' aria-current="page"' if href == aktif else ""
    gambar = ikon_modul.ikon(ikon_modul.IKON_MENU.get(href, ikon_modul.IKON_BAWAAN), 20, P + "ik")
    ket = KETERANGAN_LACI.get(href, "")
    sub = "<small>%s</small>" % _e(ket) if ket else ""
    return '<a class="%slainnya-k" href="%s"%s>%s<span>%s%s</span></a>' % (
        P, _e(href), tanda, gambar, _e(item["label"]), sub)


def _kartu_akun(nama: str, aktif: str) -> str:
    tanda = ' aria-current="page"' if aktif == RUTE_AKUN else ""
    return ('<a class="%slainnya-k" href="%s"%s><span class="%sav">%s</span><span>Akun<small>%s</small></span></a>'
            % (P, RUTE_AKUN, tanda, P, _e(inisial(nama)), _e(SUB_AKUN_LACI)))


RUTE_KELUAR = "/keluar"
LABEL_KELUAR = "Keluar"


def tombol_keluar(kelas: str) -> str:
    """Form POST ke rute keluar yang sudah ada (sama dengan topbar v1); tanpa logika sesi baru."""
    return ('<form class="%skeluar-g" method="post" action="%s"><button type="submit" class="%s">%s<span>%s</span></button></form>'
            % (P, RUTE_KELUAR, kelas, ikon_modul.ikon("keluar", 20, P + "ik"), LABEL_KELUAR))


def laci_lainnya(item: list, aktif: str, *, nama: str) -> str:
    """Laci "Lainnya" di bilah bawah HP: item di luar bilah plus Akun. Daftarnya dari `item` yang sama dengan sidebar."""
    di_laci = [i for i in item if not _di_bilah_hp(i)]
    kartu = ("".join(_kartu_lainnya(i, aktif) for i in di_laci) + _kartu_akun(nama, aktif)
             + tombol_keluar(P + "lainnya-k"))
    aktif_di_laci = aktif == RUTE_AKUN or any(i["href"] == aktif for i in di_laci)
    return (
        '<details class="%slainnya-hp"><summary class="%slainnya-tombol%s">%s<span>%s</span></summary>'
        '<div class="%slainnya-isi">%s</div></details>'
        % (P, P, " aktif" if aktif_di_laci else "", IKON_LAINNYA, LABEL_LAINNYA, P, kartu)
    )


def samping(aktif: str, item: list, *, nama: str, wa: str = "", sub: str = "") -> str:
    """Sidebar; kartu nama guru menaut ke Akun (mockup, KP-9). `sub` dipertahankan demi pemanggil lama, tidak dipakai."""
    profil = (
        '<a class="%sprofil-g" href="%s" aria-label="Akun %s"><span class="%sav">%s</span>'
        '<div><b>%s</b><small>%s</small></div></a>'
        % (P, RUTE_AKUN, _e(nama), P, _e(inisial(nama)), _e(nama), _e(SUB_PROFIL))
    )
    return (
        '<nav class="%ssamping" aria-label="Menu Panel Guru">%s<div class="%smenu">%s%s</div>%s</nav>'
        % (P, merek(), P, "".join(_item_menu(i, aktif) for i in item),
           laci_lainnya(item, aktif, nama=nama), profil + tombol_keluar(P + "keluar-t"))
    )


def bilah_hp(nama: str) -> str:
    return (
        '<div class="%sbilah-hp">%s<a class="%sav" href="%s" aria-label="Akun %s">%s</a></div>'
        % (P, merek(), P, RUTE_AKUN, _e(nama), _e(inisial(nama)))
    )


def _lonceng(belum_notif: int) -> str:
    lencana = '<span class="%sbadge">%d</span>' % (P, int(belum_notif)) if belum_notif else ""
    return (
        '<a class="%slonceng" href="/guru/notifikasi" aria-label="Notifikasi">'
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" aria-hidden="true">'
        '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9z"/>'
        '<path d="M10 21h4"/></svg>%s</a>' % (P, lencana)
    )


def bilah_atas(nama: str, belum_notif: int = 0, q: str = "", *, notif_aktif: bool = False) -> str:
    cari = (
        '<form class="%scari-g" method="get" action="/guru/cari" data-cari-murid-v2 role="search">'
        '<label class="%ssr" for="pg-cari-q">Cari murid</label>'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/>'
        '<path d="M21 21l-4.35-4.35" stroke-linecap="round"/></svg>'
        '<input id="pg-cari-q" type="search" name="q" value="%s" '
        'placeholder="Cari murid: nama atau kode" maxlength="60" autocomplete="off">'
        '<div class="%shasil-cari" data-hasil-cari-v2 hidden></div></form>'
        % (P, P, _e(q), P)
    )
    lonceng = _lonceng(belum_notif) if notif_aktif else ""
    return '<div class="%satas-isi">%s%s</div>' % (P, cari, lonceng)


def _notifikasi_aktif() -> bool:
    """Sakelar lonceng; galat membaca sakelar dicatat dan lonceng disembunyikan (aman gagal)."""
    import guru_notifikasi_dasar
    try:
        return bool(guru_notifikasi_dasar.aktif())
    except Exception:
        _log.warning("lonceng Panel Guru disembunyikan: sakelar notifikasi tidak terbaca", exc_info=True)
        return False


def halaman(aktif: str, item: list, isi: str, *, judul: str, nama: str, wa: str = "",
             sub_profil: str = "", belum_notif: int = 0, q: str = "") -> bytes:
    """Bungkus isi satu layar v2 menjadi halaman lengkap (tanpa topbar lama)."""
    from teacher_shell import halaman_guru_v2
    utama = (
        '<div class="%sbingkai"><div class="%sapp">%s%s<main class="%sisi">%s%s</main></div></div>'
        % (P, P, samping(aktif, item, nama=nama, wa=wa, sub=sub_profil),
           bilah_hp(nama), P, bilah_atas(nama, belum_notif, q, notif_aktif=_notifikasi_aktif()), isi)
    )
    return halaman_guru_v2(judul, utama)


# ─────────────────────────────────────────────────────────────────────
# Komponen bersama — kartu, chip, tombol, judul halaman.
# ─────────────────────────────────────────────────────────────────────

def kartu(isi: str, kelas: str = "") -> str:
    return '<section class="%sk %s">%s</section>' % (P, _e(kelas), isi)


def judul(teks: str, sub: str = "", kanan: str = "") -> str:
    kanan = '<div>%s</div>' % kanan if kanan else ""
    return (
        '<header class="%sjudul-l %sjudul-baris"><div><h1>%s</h1>%s</div>%s</header>'
        % (P, P, _e(teks), ('<p>%s</p>' % _e(sub)) if sub else "", kanan)
    )


def kembali(href: str, label: str) -> str:
    return '<a class="%skembali-l" href="%s">← %s</a>' % (P, _e(href), _e(label))


def chip(teks: str, warna: str = "netral") -> str:
    return '<span class="%schip %sc-%s">%s</span>' % (P, P, _e(warna), _e(teks))


def kabar(teks: str, warna: str = "hijau") -> str:
    """Kartu pesan hasil simpan (`role=status`); kosong bila tidak ada pesan. Chip boleh membungkus di HP."""
    if not teks:
        return ""
    return kartu('<span class="%schip %sc-%s %schip-bungkus" role="status">%s</span>' % (P, P, _e(warna), P, _e(teks)))


def tombol(label: str, href: str = "", *, gaya: str = "teal", kecil: bool = False,
           atribut: str = "") -> str:
    kelas = "%st %st-%s" % (P, P, _e(gaya)) + (" %st-kecil" % P if kecil else "")
    if href:
        return '<a class="%s" href="%s"%s>%s</a>' % (kelas, _e(href), atribut, _e(label))
    return '<button class="%s" type="button"%s>%s</button>' % (kelas, atribut, _e(label))


def pct(nilai) -> str:
    return "–" if nilai is None else "%d%%" % int(nilai)

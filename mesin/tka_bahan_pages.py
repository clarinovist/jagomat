"""Halaman "Bahan TKA kelas 6": jalur tiga tryout, hasil terakhir, empat ringkasan, dan panduan orang tua. Murni render.

Dari sesi orang tua, tryout selalu dibuka lewat serah terima ke mode anak (form `/orang-tua/anak/<id>/mulai`), supaya
anak tidak memegang HP dengan halaman Ayah/Bunda yang masih terbuka. Hasil diisi `tka_bahan_browser` dari ringkasan di HP;
server tidak pernah menerimanya. Bila anaknya lebih dari satu, hasil di HP tidak bisa dipastikan milik siapa, jadi jalur
tiap anak tetap polos dan kartu hasil hanya menyebut "perangkat ini".
"""
from __future__ import annotations

import html
import json
from types import MappingProxyType
from typing import Mapping, Optional, Sequence

import akun_ortu_pages
import auth
import brand
import design_tokens as T
import tka_bahan
import tka_mapel
import tka_soal
import tka_tawaran_pages
from murid_shell import kepala_murid
from style_stitch import gaya_stitch
from tka_bahan_browser import SKRIP_BAHAN
from tka_bahan_style import GAYA_BAHAN
from tka_landing_style import GAYA_TKA
from tka_tryout_pages import AWALAN_SIMPANAN

RUTE = "/tka/bahan"
JUDUL = "Bahan TKA kelas 6"
BELUM_ADA = "Belum ada berkas (pratinjau)"
COPY_SERAH = "Saat tryout dibuka, perangkat ini pindah ke halaman anak. Untuk kembali, pakai PIN."
COPY_PANGGIL = "Selesai, panggil Ayah/Bunda"
COPY_TANPA_ANAK = "Belum ada anak di akun ini, jadi tryout belum bisa dibuka."
COPY_BULATAN = "Hasil di perangkat ini. Bulatan kosong: belum tepat atau belum dijawab."
_KODE_TRYOUT = "tka-%d"
_ALAMAT_TRYOUT = "/tka/tryout/%d"
_ALAMAT_BERKAS = "/tka/berkas/%s.pdf"
# Kode `ke` pada form mulai -> halaman tryout. Daftar tetap: alamat tidak pernah diambil dari permintaan.
TUJUAN_TRYOUT = MappingProxyType({_KODE_TRYOUT % n: _ALAMAT_TRYOUT % n for n in tka_soal.NOMOR_TRYOUT})
_BINDO = tka_mapel.BAHASA_INDONESIA
# Sama, untuk Bahasa Indonesia; pemanggil wajib memeriksa mapel itu sudah tayang.
TUJUAN_BINDO = MappingProxyType({_BINDO.kode_tujuan % n: _BINDO.alamat_tryout(n) for n in tka_soal.NOMOR_TRYOUT})

_GRAFIK = (f'<svg viewBox="0 0 76 76" aria-hidden="true"><rect x="8" y="40" width="15" height="28" rx="4" fill="{T.AKSEN_TEAL_TUA}"/>'
           f'<rect x="30" y="12" width="15" height="56" rx="4" fill="{T.AKSEN_KORAL_TUA}"/>'
           f'<rect x="52" y="28" width="15" height="40" rx="4" fill="{T.AKSEN_MURID_AMBER}"/></svg>')


def _ikon(nama: str) -> str:
    return f'<img src="/aset/ikon-{nama}-v1.webp" alt="">'


# Kode ringkasan -> (gambar, warna kotak).
_UBIN = MappingProxyType({
    "pecahan-persen": (_ikon("pizza"), T.LATAR_UBIN_KORAL), "keliling-luas": (_ikon("karpet"), T.ANAK_BAIK_LATAR),
    "satuan-volume": (_ikon("gelas"), T.LATAR_UBIN_NAVY), "membaca-data": (_GRAFIK, T.ANAK_PERHATIAN_LATAR)})


def _e(teks: str) -> str:
    return html.escape(teks, quote=True)


def _maskot(pose: str, tambahan: str = "") -> str:
    return f'<img src="/aset/maskot-{pose}-240.png" alt="" width="240" height="240"{tambahan}>'


# ── Jalur tryout ─────────────────────────────────────────────────────────


def _form(siswa_id: int, ke: str, tombol: str) -> str:
    return (f'<form method="post" action="{_e(akun_ortu_pages.RUTE_MULAI % siswa_id)}">'
            f'<input type="hidden" name="ke" value="{ke}">{tombol}</form>')


def _batu(nomor: int, siswa_id: Optional[int], bersama: bool) -> str:
    """Satu bulatan. `bersama` = lebih dari satu anak: tanpa `data-batu`, jadi skrip tidak menulis nilai di sini."""
    kini = nomor == 1 and not bersama
    isi = (_maskot("semangat-v4", "" if kini else " hidden") + f"<b>{'Mulai' if kini else nomor}</b>"
           + f"<span>Tryout {nomor}</span>")
    atribut = f'class="bm-batu {"bm-kini" if kini else "bm-nanti"}"' + ("" if bersama else f' data-batu="{nomor}"')
    if siswa_id is None:
        return f'<a {atribut} href="{_ALAMAT_TRYOUT % nomor}">{isi}</a>'
    return _form(siswa_id, _KODE_TRYOUT % nomor, f'<button type="submit" {atribut}>{isi}</button>')


def _jalur(siswa_id: Optional[int] = None, bersama: bool = False) -> str:
    return f'<div class="bm-jalur">{"".join(_batu(n, siswa_id, bersama) for n in tka_soal.NOMOR_TRYOUT)}</div>'


def _semua_jalur(peran: str, anak: Sequence) -> str:
    if peran != auth.PERAN_ORANG_TUA:
        return _jalur()
    if len(anak) == 1:
        return _jalur(anak[0].siswa_id)
    return "".join(f'<p class="bm-nama">Tryout untuk {_e(a.nama)}</p>{_jalur(a.siswa_id, True)}' for a in anak)


def _kepala(peran: str, anak: Sequence, kembali: str) -> str:
    sapa = f"Ayo mulai, {_e(anak[0].nama)}!" if len(anak) == 1 else "Ayo mulai!"
    return f"""<header class="bm-atas"><div class="tka-atas"><a class="tka-merek" href="{kembali}">{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a><a href="{kembali}">Beranda</a></div>
<div><p class="tka-label">{JUDUL}</p><h1 id="bm-judul">{sapa}</h1></div>
<div>{_semua_jalur(peran, anak)}</div></header>"""


# ── Kartu di bawah jalur ─────────────────────────────────────────────────


def _kartu(peran: str, anak: Sequence) -> str:
    if peran == auth.PERAN_ORANG_TUA and not anak:
        return f'<div class="bm-naik"><div class="bm-kartu"><p>{COPY_TANPA_ANAK}</p></div></div>'
    serah = f'<p class="bm-ket">{COPY_SERAH}</p>' if peran == auth.PERAN_ORANG_TUA else ""
    return f"""<div class="bm-naik"><div class="bm-kartu">
<div id="bm-mulai"><h2>10 soal dulu juga boleh</h2><p class="bm-ket">Setiap tryout {tka_soal.JUMLAH_SOAL} soal, bisa dicicil 3 bagian.</p></div>
<div id="bm-hasil" hidden><h2 id="bm-hasil-judul"></h2><div id="bm-hasil-isi"></div><p class="bm-ket">{COPY_BULATAN}</p>
<div id="bm-hasil-aksi"><a class="tka-tombol" data-ke-ringkasan href="#" hidden>Buka ringkasannya</a>
<button type="button" class="tka-tombol" data-ke-bahas hidden>Lihat pembahasannya</button></div></div>
{serah}</div></div>"""


# ── Pintu Bahasa Indonesia ───────────────────────────────────────────────


def _tombol_bindo(nomor: int, siswa_id: Optional[int]) -> str:
    teks = f"{_BINDO.nama}, tryout {nomor}"
    kelas = "tka-tombol tka-teal bm-panggil"
    if siswa_id is None:
        return f'<a class="{kelas}" href="{_BINDO.alamat_tryout(nomor)}">{teks}</a>'
    return _form(siswa_id, _BINDO.kode_tujuan % nomor, f'<button type="submit" class="{kelas}">{teks}</button>')


def _jalur_bindo(siswa_id: Optional[int] = None) -> str:
    return "".join(_tombol_bindo(n, siswa_id) for n in tka_soal.NOMOR_TRYOUT)


def _pintu_bindo(peran: str, anak: Sequence) -> str:
    """Pintu tiga tryout Bahasa Indonesia; kosong selama belum tayang atau orang tua belum punya anak."""
    ortu = peran == auth.PERAN_ORANG_TUA
    if not _BINDO.terbuka() or (ortu and not anak):
        return ""
    if not ortu:
        jalur = _jalur_bindo()
    elif len(anak) == 1:
        jalur = _jalur_bindo(anak[0].siswa_id)
    else:
        jalur = "".join(f'<p class="bm-nama">Untuk {_e(a.nama)}</p>{_jalur_bindo(a.siswa_id)}' for a in anak)
    return (f'<section class="bm-bahan"><h2>Tryout {_BINDO.nama}</h2>'
            f'<p class="bm-ket">{tka_soal.JUMLAH_SOAL} soal, '
            f"{_BINDO.bagian[0]} soal dulu juga boleh.</p>{jalur}</section>")


# ── Ringkasan dan panduan ────────────────────────────────────────────────


def _ubin(kode: str, judul: str, tersedia: frozenset, pratinjau: bool) -> str:
    """Kotak PDF; yang berkasnya belum ada hanya terlihat saat pratinjau."""
    if kode not in tersedia:
        return f"<p>{_e(judul)}: {BELUM_ADA}</p>" if pratinjau else ""
    gambar, latar = _UBIN[kode]
    return f'<a href="{_ALAMAT_BERKAS % kode}" style="background:{latar}">{_e(judul)}{gambar}</a>'


def _panduan(tersedia: frozenset, pratinjau: bool) -> str:
    kode, judul = tka_bahan.PANDUAN
    if kode not in tersedia:
        return f"<p>{_e(judul)}: {BELUM_ADA}</p>" if pratinjau else ""
    return f'<a class="bm-panduan" href="{_ALAMAT_BERKAS % kode}">Panduan untuk Bunda{_maskot("menyapa-v3")}</a>'


def _bahan(tersedia: frozenset, pratinjau: bool, mode_anak: bool) -> str:
    ubin = "".join(_ubin(kode, judul, tersedia, pratinjau) for kode, judul in tka_bahan.RINGKASAN)
    ringkasan = f'<h2>Ringkasan materi</h2><div class="bm-ubin">{ubin}</div>' if ubin else ""
    ekor = (f'<a class="tka-tombol tka-teal bm-panggil" href="{akun_ortu_pages.RUTE_KUNCI}">{COPY_PANGGIL}</a>' if mode_anak
            else _panduan(tersedia, pratinjau))
    kaki = f'<p class="bm-ket">{_e(tka_soal.BUKAN_PENYELENGGARA)}</p>'
    return f'<section class="bm-bahan">{ringkasan}{ekor}{kaki}</section>'


def _peta_ringkasan(tersedia: frozenset) -> str:
    """JSON {materi: [judul, alamat]} untuk ringkasan yang berkasnya ada."""
    judul = dict(tka_bahan.RINGKASAN)
    return json.dumps({materi: [judul[kode], _ALAMAT_BERKAS % kode]
                       for materi, kode in tka_bahan.RINGKASAN_MATERI.items() if kode in tersedia}, ensure_ascii=False)


def _dokumen(isi: str) -> bytes:
    return (
        '<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow">'
        f"<title>{_e(brand.judul(JUDUL))}</title>{brand.tag_kepala()}"
        f'{kepala_murid(gaya_stitch() + GAYA_TKA + GAYA_BAHAN)}</head><body class="st">{isi}{SKRIP_BAHAN}</body></html>'
    ).encode("utf-8")


def halaman(peran: str, tersedia: frozenset, pratinjau: bool, *, anak: Sequence = (), mode_anak: bool = False,
            tawaran=None, sidik: Optional[Mapping[int, str]] = None) -> bytes:
    """`tersedia` = kode `tka_bahan.BERKAS` yang berkasnya ada; `anak` (`siswa_id`, `nama`) hanya untuk orang tua.

    `mode_anak` = HP sedang dipegang anak: tanpa panduan orang tua, dengan tombol memanggil Ayah/Bunda.
    `tawaran` (`tka_tawaran.Tawaran`) hanya untuk orang tua. `sidik` = {nomor: sidik soal} untuk nama ringkasan di HP.
    """
    kembali = akun_ortu_pages.RUTE_BERANDA if peran == auth.PERAN_ORANG_TUA else "/"
    simpanan = "".join(f' data-simpan{n}="{AWALAN_SIMPANAN}_{n}_{_e(s)}_hasil"' for n, s in (sidik or {}).items())
    nama = anak[0].nama if len(anak) == 1 else "anak"
    boleh = tawaran is not None and peran == auth.PERAN_ORANG_TUA
    return _dokumen(
        f'<main class="tka-halaman bm-halaman" data-ringkasan="{_e(_peta_ringkasan(tersedia))}"{simpanan}>'
        + _kepala(peran, anak, kembali) + _kartu(peran, anak) + _pintu_bindo(peran, anak)
        + (tka_tawaran_pages.bagian(tawaran, nama) if boleh else "")
        + _bahan(tersedia, pratinjau, mode_anak) + "</main>")

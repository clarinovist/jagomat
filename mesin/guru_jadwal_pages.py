"""Render halaman guru `Jadwal saya` dan `Kelas saya` (baca-saja): murni render, tanpa DB, HTTP, atau berkas.

View-model hanya berisi teks dan `id` kelompok milik guru yang sedang dilihat (untuk href detail). Tidak ada
siswa_id, order_id, guru_id, atau kontak. Semua teks di-escape; waktu tampil WIB lewat `waktu_wib`. Tanpa JS.
"""
from __future__ import annotations

import html
from typing import Optional, Sequence

import design_tokens as T
from guru_panel_ikon import ikon
from kelas_pages import _baris_lokasi
from pesanan_transfer_pages import waktu_wib
from teacher_shell import _halaman_stitch

RUTE_KELAS = "/guru/kelas"
KELAS_BUNGKUS_JADWAL = "jadwal-guru-st"      # menandai item "Jadwal saya" di topbar
KELAS_BUNGKUS_KELAS = "kelas-guru-st"        # menandai item "Kelas saya" di topbar
KELAS_BUNGKUS_DETAIL = "kelas-detail-guru-st"  # halaman turunan: tidak menandai item induk
COPY_KOSONG_JADWAL = "Belum ada jadwal."
COPY_KOSONG_KELAS = "Belum ada kelas untuk Anda."
COPY_KOSONG_ANAK = "Belum ada anak di kelas ini."
COPY_DIBATALKAN = "Dibatalkan"
COPY_TIDAK_ADA_BERIKUT = "Tidak ada pertemuan mendatang."
COPY_AKSES_HABIS = "Akses habis"
COPY_BERLANGSUNG = "Sudah berlangsung"
COPY_KETERANGAN_BERLANGSUNG = ("Catat atau ubah kehadiran dan jurnal. "
                               "Bisa diubah sampai 7 hari setelah pertemuan selesai.")
COPY_BELUM_DICATAT = "Belum dicatat"
COPY_SUDAH_DICATAT = "Sudah dicatat"
COPY_CATAT = "Catat"
COPY_UBAH_CATATAN = "Ubah catatan"
RUTE_PERTEMUAN = "/guru/pertemuan/"
RUTE_TUGAS = "/guru/tugas"
COPY_TUGAS_ANAK = "Tugas untuk anak"
RUTE_JADWAL_TETAP = "/guru/jadwal-tetap"
COPY_JADWAL_TETAP = "Jadwal tetap saya"

GAYA = f"""<style>
.jadwal-st {{ display: grid; gap: {T.SP_4}; }}
.jadwal-st h1 {{ margin: 0 0 {T.SP_2}; }}
.jadwal-alis-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; letter-spacing: .04em; margin: 0; }}
.jadwal-kartu-st {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.jadwal-kartu-st h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.jadwal-daftar-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_3}; }}
.jadwal-daftar-st li {{ border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; padding-bottom: {T.SP_2}; }}
.jadwal-meta-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; margin: 0; }}
.jadwal-tautan-st {{ color: {T.AKSEN_TEAL_TUA}; }}
.jadwal-tautan-st:focus-visible {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.jadwal-grid-v2 {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: {T.SP_3}; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _daftar_atau_kosong(baris: Sequence[str], kosong: str) -> str:
    if not baris:
        return _p(kosong, "jadwal-meta-st")
    return '<ol class="jadwal-daftar-st">' + "".join(baris) + "</ol>"


def _teks_pertemuan(ke, mulai: str) -> str:
    return f"Pertemuan {int(ke)} · {waktu_wib(mulai)}"


def _keterangan_sesi(sesi: dict) -> str:
    """'Pertemuan N · <waktu WIB>' (+ ' · Dibatalkan'); status selalu teks, bukan hanya warna."""
    teks = _teks_pertemuan(sesi["ke"], sesi["mulai"])
    return teks + (f" · {COPY_DIBATALKAN}" if sesi["dibatalkan"] else "")


def _status_dan_tautan(id_pertemuan, tercatat: bool) -> str:
    """Status teks ('Sudah dicatat' / 'Belum dicatat') dan tautan ke form catat. Hanya id integer yang masuk href."""
    status = COPY_SUDAH_DICATAT if tercatat else COPY_BELUM_DICATAT
    label = COPY_UBAH_CATATAN if tercatat else COPY_CATAT
    href = _e(f"{RUTE_PERTEMUAN}{int(id_pertemuan)}")
    return f'{status} · <a class="jadwal-tautan-st" href="{href}">{label}</a>'


def _baris_pertemuan(pertemuan: dict) -> str:
    keterangan = _e(_keterangan_sesi(pertemuan))
    tautan = ""
    if pertemuan.get("kelas_id"):
        tautan = (f' <a class="jadwal-tautan-st" href="{RUTE_KELAS}/{_e(pertemuan["kelas_id"])}">'
                  "Buka kelas</a>")
    return (f"<li><strong>{_e(pertemuan['judul'])}</strong>"
            f'<p class="jadwal-meta-st">{keterangan}{tautan}</p></li>')


def _baris_kelas(kelas: dict) -> str:
    berikut = kelas["berikut"]
    info_berikut = f"Pertemuan berikut: {waktu_wib(berikut)}" if berikut else COPY_TIDAK_ADA_BERIKUT
    terisi = f"Terisi {int(kelas['terisi'])} dari {int(kelas['kuota'])} anak · {info_berikut}"
    return (f"<li><strong>{_e(kelas['nama'])}</strong>"
            f'<p class="jadwal-meta-st">{_e(terisi)}</p>'
            f'<p><a class="jadwal-tautan-st" href="{RUTE_KELAS}/{_e(kelas["id"])}">Buka kelas</a></p></li>')


def _baris_berlangsung(pertemuan: dict) -> str:
    teks = _e(_teks_pertemuan(pertemuan["ke"], pertemuan["mulai"]))
    return (f"<li><strong>{_e(pertemuan['judul'])}</strong>"
            f'<p class="jadwal-meta-st">{teks} · '
            f"{_status_dan_tautan(pertemuan['id_pertemuan'], pertemuan['tercatat'])}</p></li>")


def _bagian_berlangsung(berlangsung: Sequence[dict]) -> str:
    """Bagian 'Sudah berlangsung'. Kosong bila tidak ada pertemuan, agar halaman tanpa isi tetap sama."""
    if not berlangsung:
        return ""
    baris = "".join(_baris_berlangsung(p) for p in berlangsung)
    return ('<section class="jadwal-kartu-st" aria-label="Sudah berlangsung">'
            f"<h2>{COPY_BERLANGSUNG}</h2>"
            f'<p class="jadwal-meta-st">{_e(COPY_KETERANGAN_BERLANGSUNG)}</p>'
            f'<ol class="jadwal-daftar-st">{baris}</ol></section>')


def _baris_sesi(sesi: dict) -> str:
    keterangan = _e(_keterangan_sesi(sesi))
    aksi = sesi.get("aksi")
    if aksi is None:
        return f"<li>{keterangan}</li>"
    return f"<li>{keterangan} · {_status_dan_tautan(aksi['id_pertemuan'], aksi['tercatat'])}</li>"


def _baris_anak(anak: dict) -> str:
    """Nama anak (di-escape); bila masa akses habis, ditambah teks `COPY_AKSES_HABIS` (bukan hanya warna)."""
    tanda = (" · " + COPY_AKSES_HABIS) if anak["akses_habis"] else ""
    return f"<li>{_e(anak['nama'])}{tanda}</li>"


def _daftar_anak(anak: Sequence[dict]) -> str:
    if not anak:
        return _p(COPY_KOSONG_ANAK, "jadwal-meta-st")
    return '<ul class="jadwal-daftar-st">' + "".join(_baris_anak(a) for a in anak) + "</ul>"


def _tautan_tugas(tugas_aktif: bool) -> str:
    """Satu tautan 'Tugas untuk anak' hanya bila gerbang tugas guru menyala; selain itu tidak ada byte tambahan."""
    if not tugas_aktif:
        return ""
    return f'<p><a class="jadwal-tautan-st" href="{RUTE_TUGAS}">{COPY_TUGAS_ANAK}</a></p>'


def _tautan_murid(murid_aktif: bool) -> str:
    """Tautan "Murid saya" (profil murid, Fase 5); tanpa byte tambahan bila sakelarnya mati."""
    return f'<p><a class="jadwal-tautan-st" href="/guru/murid">Murid saya</a></p>' if murid_aktif else ""


def _tautan_jadwal_tetap(tetap_aktif: bool) -> str:
    """Satu tautan 'Jadwal tetap saya' hanya bila gerbang jadwal tetap guru menyala; selain itu tidak ada byte tambahan."""
    if not tetap_aktif:
        return ""
    return f'<p><a class="jadwal-tautan-st" href="{RUTE_JADWAL_TETAP}">{COPY_JADWAL_TETAP}</a></p>'


def halaman_jadwal(ident, pertemuan: Sequence[dict], berlangsung: Sequence[dict] = (),
                   *, tugas_aktif: bool = False, tetap_aktif: bool = False, murid_aktif: bool = False,
                   perlu_html: str = "") -> bytes:
    """Pertemuan mendatang milik guru, dan pertemuan yang sudah berlangsung dalam jendela catat (bila ada).

    `pertemuan` tiap item: `judul`, `ke`, `mulai`, `dibatalkan`, `kelas_id` (atau None).
    `berlangsung` tiap item: `judul`, `ke`, `mulai`, `tercatat` (bool), `id_pertemuan` (int).
    `tugas_aktif` (bawaan False): gerbang tugas guru; False menghasilkan byte yang sama dengan sebelumnya.
    `tetap_aktif` (bawaan False): gerbang jadwal tetap guru; sama, tanpa byte tambahan bila False.
    """
    daftar = _daftar_atau_kosong([_baris_pertemuan(p) for p in pertemuan], COPY_KOSONG_JADWAL)
    isi = ('<main aria-labelledby="judul-jadwal" class="jadwal-st">'
           '<header><p class="jadwal-alis-st">RUANG GURU</p>'
           '<h1 id="judul-jadwal">Jadwal saya</h1>'
           "<p>Pertemuan mendatang untuk kelas dan anak yang Anda ajar. Jadwal diatur tim; "
           "halaman ini hanya menampilkan.</p></header>"
           f"{_bagian_berlangsung(berlangsung)}"
           '<section class="jadwal-kartu-st" aria-label="Pertemuan mendatang">'
           f"<h2>Pertemuan mendatang</h2>{daftar}</section>"
           f"{_tautan_tugas(tugas_aktif)}"
           f"{_tautan_jadwal_tetap(tetap_aktif)}"
           f"{_tautan_murid(murid_aktif)}"
           f"{perlu_html}"
           '<p><a class="jadwal-tautan-st" href="/guru">Kembali ke ruang guru</a></p></main>')
    return _halaman_stitch("Jadwal saya", GAYA + isi, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS_JADWAL, privat=True)


def _kartu_kelas_v2(k: dict) -> str:
    berikut = k.get("berikut")
    info_berikut = f"Berikutnya: {waktu_wib(berikut)}" if berikut else COPY_TIDAK_ADA_BERIKUT
    status = k.get("status") or "Aktif"
    topik = k.get("topik") or "Belum ada topik"
    jalan = int(k.get("berjalan", 0))
    total = int(k.get("total_sesi", 8))
    return (
        f'<article class="jadwal-kartu-st"><h2><a class="jadwal-tautan-st" href="{RUTE_KELAS}/{_e(k["id"])}">'
        f'{_e(k["nama"])}</a></h2>'
        f'<p class="jadwal-meta-st">{_e(status)} &middot; Kursi {int(k["terisi"])}/{int(k["kuota"])} '
        f'&middot; Pertemuan {jalan}/{total}</p>'
        f'<p class="jadwal-meta-st">Topik: {_e(topik)}</p>'
        f'<p class="jadwal-meta-st">{_e(info_berikut)}</p></article>'
    )


def halaman_kelas(ident, kelas: Sequence[dict], *, menu_html: str = "", v2: bool = False) -> bytes:
    """Kelompok Mini Class milik guru. Tiap item: `id` (untuk href), `nama`, `kuota`, `terisi`, `berikut` (atau None)."""
    if v2:
        kartu = "".join(_kartu_kelas_v2(k) for k in kelas) or _p(COPY_KOSONG_KELAS, "jadwal-meta-st")
        isi = ('<main aria-labelledby="judul-kelas" class="jadwal-st">'
               '<header><h1 id="judul-kelas">Mini Class</h1>'
               '<p class="jadwal-meta-st">Kelompok yang Anda ajar. Buka kartu untuk target dan daftar anak.</p></header>'
               f'<div class="jadwal-grid-v2">{kartu}</div></main>')
        if menu_html:
            isi = f'<div class="pg-tata">{menu_html}{isi}</div>'
        return _halaman_stitch("Mini Class", GAYA + isi, ident=ident,
                               kelas_bungkus=KELAS_BUNGKUS_KELAS, privat=True)
    daftar = _daftar_atau_kosong([_baris_kelas(k) for k in kelas], COPY_KOSONG_KELAS)
    isi = ('<main aria-labelledby="judul-kelas" class="jadwal-st">'
           '<header><p class="jadwal-alis-st">RUANG GURU</p>'
           '<h1 id="judul-kelas">Kelas saya</h1>'
           "<p>Mini Class yang Anda ajar. Daftar anak dan pertemuan ada di tiap kelas.</p></header>"
           '<section class="jadwal-kartu-st" aria-label="Daftar kelas">'
           f"<h2>Mini Class</h2>{daftar}</section>"
           '<p><a class="jadwal-tautan-st" href="/guru">Kembali ke ruang guru</a></p></main>')
    return _halaman_stitch("Kelas saya", GAYA + isi, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS_KELAS, privat=True)


_KELAS_HADIR = {"hadir": ("jadwal-titik-hadir-st", "hadir"), "izin": ("jadwal-titik-tidak-st", "izin"),
                "tidak_hadir": ("jadwal-titik-tidak-st", "tidak hadir")}


def _titik_hadir(b: dict, total: Optional[int]) -> str:
    """Titik per pertemuan (terisi = hadir, bergaris koral = izin/tidak hadir, putus-putus = belum), plus teks sr-only."""
    riwayat = b.get("riwayat") or []
    titik = [f'<i class="jadwal-titik-st {_KELAS_HADIR.get(s, ("jadwal-titik-belum-st", ""))[0]}"></i>' for s in riwayat]
    titik += ['<i class="jadwal-titik-st jadwal-titik-depan-st"></i>'] * max((total or len(riwayat)) - len(riwayat), 0)
    return (f'<span class="jadwal-titik-baris-st" aria-hidden="true">{"".join(titik)}</span>'
            f'<span class="jadwal-sr-st">{int(b["hadir"])} dari {int(b["sudah"])}</span>')


def _chip_tugas(b: dict) -> str:
    selesai, total = int(b["tugas_selesai"]), int(b["tugas_total"])
    kelas = "jadwal-chip-netral-st" if not total else ("jadwal-chip-baik-st" if selesai >= total else "jadwal-chip-amber-st")
    return f'<span class="jadwal-chip-st {kelas}">{selesai} dari {total}</span>'


def _meter_persen(persen: Optional[int]) -> str:
    if persen is None:
        return "–"
    return (f'<span class="jadwal-persen-st"><meter min="0" max="100" value="{int(persen)}" '
            f'aria-label="Benar tugas {int(persen)}%"></meter>{int(persen)}%</span>')


def _baris_tabel_anak(b: dict, total: Optional[int], *, v2: bool = False) -> str:
    jauh = ' <span class="jadwal-chip-st jadwal-chip-amber-st">Jauh di depan</span>' if b.get("jauh") else ""
    awal = _e((b["nama"].strip()[:1] or "?").upper())
    kode_td = f"<td>{_e(b.get('kode') or '–')}</td>" if v2 else ""
    return (f'<tr><th scope="row"><span class="jadwal-nama-st"><span class="jadwal-avatar-st" aria-hidden="true">{awal}</span>'
            f'{_e(b["nama"])}</span></th>{kode_td}'
            f"<td>{_titik_hadir(b, total)}</td><td>{_chip_tugas(b)}</td><td>{_meter_persen(b.get('persen'))}</td>"
            f"<td>{_e(b['catatan'])}{jauh}</td></tr>")


def bagian_tabel_anak(baris: Sequence[dict], *, masuk: Optional[str] = None, buka_pada: Optional[str] = None,
                     catat_href: Optional[str] = None, usul_html: str = "", total: Optional[int] = None,
                     v2: bool = False, target_kelompok: Optional[str] = None,
                     beri_tugas_href: Optional[str] = None) -> str:
    """Panel Guru: aksi kelompok (Masuk kelas, Isi catatan kelompok) + tabel anak (hadir, tugas, catatan).

    `total` = jumlah pertemuan paket (titik hadir yang belum berlangsung digambar putus-putus)."""
    aksi = []
    if masuk:
        aksi.append(f'<a class="jadwal-tombol-st jadwal-tombol-amber-st" href="{_e(masuk)}" target="_blank" '
                    f'rel="noopener noreferrer">{ikon("video", 18, "pg-ik-tombol")}Masuk kelas</a>')
    elif buka_pada:
        aksi.append(f'<span class="jadwal-meta-st">Masuk kelas bisa ditekan mulai {_e(waktu_wib(buka_pada))}</span>')
    if catat_href:
        aksi.append(f'<a class="jadwal-tombol-st jadwal-tombol-garis-st" href="{_e(catat_href)}">Isi catatan kelompok</a>')
    if v2 and beri_tugas_href:
        aksi.append(f'<a class="jadwal-tombol-st jadwal-tombol-garis-st" href="{_e(beri_tugas_href)}">Beri tugas</a>')
    if baris:
        isi = "".join(_baris_tabel_anak(b, total, v2=v2) for b in baris)
        kode_th = '<th scope="col">Kode</th>' if v2 else ""
        tabel = ('<div class="jadwal-tabel-bungkus-st"><table class="jadwal-tabel-st"><thead><tr><th scope="col">Anak</th>'
                 f'{kode_th}<th scope="col">Hadir</th><th scope="col">Tugas dikerjakan</th><th scope="col">Benar tugas</th>'
                 '<th scope="col">Catatan</th></tr></thead>'
                 f"<tbody>{isi}</tbody></table></div>")
    else:
        tabel = _p(COPY_KOSONG_ANAK, "jadwal-meta-st")
    target_html = (f'<p class="jadwal-meta-st"><strong>Target kelompok:</strong> {_e(target_kelompok)}</p>'
                   if v2 and target_kelompok else "")
    return ('<section class="jadwal-kartu-st" aria-label="Anak di kelompok ini">'
            + (f'<div class="jadwal-aksi-st">{"".join(aksi)}</div>' if aksi else "")
            + f"<h2>Anak di kelompok ini</h2>{target_html}{tabel}{usul_html}</section>")


GAYA_TABEL = f"""<style>
.jadwal-aksi-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.jadwal-tombol-st {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4};
  border-radius: {T.RADIUS_SEDANG}; background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font-weight: 700;
  text-decoration: none; }}
.jadwal-tombol-garis-st {{ background: transparent; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA}; }}
.jadwal-tombol-amber-st {{ gap: {T.SP_2}; background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL};
  box-shadow: 0 3px 0 {T.ANAK_PERHATIAN_TEKS}; }}
.jadwal-tabel-bungkus-st {{ overflow-x: auto; }}
.jadwal-tabel-st {{ width: 100%; border-collapse: collapse; }}
.jadwal-nama-st {{ display: flex; align-items: center; gap: {T.SP_2}; }}
.jadwal-avatar-st {{ flex: none; width: 1.75rem; height: 1.75rem; border-radius: 50%; display: grid; place-items: center;
  font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 800; background: {T.ANAK_HEADER_AVATAR_LATAR}; color: {T.ANAK_HEADER_AVATAR_TEKS}; }}
.jadwal-titik-baris-st {{ display: inline-flex; gap: {T.SP_1}; align-items: center; }}
.jadwal-titik-st {{ width: .875rem; height: .875rem; border-radius: 50%; display: inline-block; box-sizing: border-box; }}
.jadwal-titik-hadir-st {{ background: {T.AKSEN_MURID_UTAMA}; }}
.jadwal-titik-tidak-st {{ border: 2px solid {T.AKSEN_MURID_KORAL}; background: {T.LATAR_UBIN_KORAL}; }}
.jadwal-titik-belum-st {{ border: 2px solid {T.BORDER_INTERAKTIF}; }}
.jadwal-titik-depan-st {{ border: 1px dashed {T.AKSEN_TEAL_TUA}; }}
.jadwal-sr-st {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
.jadwal-chip-st {{ display: inline-block; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL};
  font-weight: 700; white-space: nowrap; }}
.jadwal-chip-netral-st {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.jadwal-chip-baik-st {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.jadwal-chip-amber-st {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.jadwal-persen-st {{ display: inline-flex; align-items: center; gap: {T.SP_2}; font-weight: 700; white-space: nowrap; }}
.jadwal-persen-st meter {{ width: 6rem; height: {T.SP_2}; accent-color: {T.AKSEN_MURID_UTAMA}; }}
.jadwal-tabel-st th, .jadwal-tabel-st td {{ text-align: left; padding: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  vertical-align: top; }}
.jadwal-tabel-st thead th {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.jadwal-usul-st {{ display: grid; grid-template-columns: auto minmax(0, 1fr); gap: {T.SP_3}; padding: {T.SP_3} {T.SP_4};
  border-radius: {T.RADIUS_KARTU_BESAR}; background: {T.ANAK_PERHATIAN_LATAR}; border: {T.TEBAL_GARIS} solid {T.ANAK_PERHATIAN_BORDER};
  color: {T.ANAK_PERHATIAN_TEKS}; }}
.jadwal-usul-ikon-st {{ color: {T.ANAK_PERHATIAN_TEKS}; margin-top: 2px; }}
.jadwal-usul-isi-st {{ display: grid; gap: {T.SP_2}; min-width: 0; }}
.jadwal-usul-st p {{ margin: 0; }}
.jadwal-usul-st button {{ border: 0; cursor: pointer; }}
</style>"""


def halaman_detail(ident, kelas: dict, tautan: str = "", *, tabel_html: str = "", menu_html: str = "") -> bytes:
    """Satu kelompok: `nama`, `lokasi`, `kuota`, `terisi`, `anggota` (`nama` dan `akses_habis`), `sesi` (8 pertemuan).

    `tautan` berisi HTML bagian 'Tambah anak dengan kode' dari `guru_tautan_pages` (kosong = tanpa bagian itu).
    """
    sesi = _daftar_atau_kosong([_baris_sesi(s) for s in kelas["sesi"]], COPY_KOSONG_JADWAL)
    isi = ('<main aria-labelledby="judul-kelas" class="jadwal-st">'
           '<header><p class="jadwal-alis-st">MINI CLASS</p>'
           f'<h1 id="judul-kelas">{_e(kelas["nama"])}</h1></header>'
           '<section class="jadwal-kartu-st" aria-label="Ringkasan kelas"><h2>Ringkasan</h2>'
           f'<p class="jadwal-meta-st">Terisi {int(kelas["terisi"])} dari {int(kelas["kuota"])} anak.</p>'
           f"{_baris_lokasi(kelas['lokasi'])}</section>"
           + (tabel_html or ('<section class="jadwal-kartu-st" aria-label="Anak di kelas"><h2>Anak</h2>'
                             f"{_daftar_anak(kelas['anggota'])}</section>")) +
           '<section class="jadwal-kartu-st" aria-label="Pertemuan"><h2>Pertemuan</h2>'
           f"{sesi}</section>"
           f"{tautan}"
           f'<p><a class="jadwal-tautan-st" href="{RUTE_KELAS}">Kembali ke Kelas saya</a></p></main>')
    if menu_html:
        isi = f'<div class="pg-tata">{menu_html}{isi}</div>'
    gaya = GAYA + (GAYA_TABEL if tabel_html else "")
    return _halaman_stitch("Kelas saya", gaya + isi, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS_DETAIL, privat=True)

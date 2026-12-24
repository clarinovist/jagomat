"""Renderer murni kandidat pusat kendali admin readonly.

Tidak ada pemeriksaan principal, header HTTP, routing, atau mutasi di modul ini.
Integration wajib melakukan palang admin sebelum membangun DTO. Seluruh fungsi
menerima proyeksi ``admin_queries`` yang sudah membuang credential.
"""

from __future__ import annotations

import html
from typing import Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import admin_queries as Q
import admin_labels as L
import admin_hari_ini
import admin_pola
import nama_akun as nama_akun_mod
import font_lokal
from admin_antrean_pages import AntreanAdmin, SinyalNav, render_antrean
from admin_ikon import ikon
from admin_komponen import badge_aktif as _badge_aktif, badge_status as _badge_status, e as _e, hidden_filter as _hidden_filter, opsi as _opsi, pager as _pager, pisah_kepala_cari as _pisah_kepala_cari, waktu as _waktu, baris_aksi as _baris_aksi, kartu_baris as _kartu_baris, teks_meta as _teks_meta
from admin_daftar_pages import render_keluarga, render_siswa  # noqa: F401 (API publik admin_pages)
from admin_riwayat_pages import nav_riwayat, render_audit_batch, render_riwayat, render_riwayat_ai, render_riwayat_guru  # noqa: F401 (API publik admin_pages)
import brand
from admin_style import GAYA_ADMIN
import design_tokens as T
import learning_profile_ui
from learning_profile import label_kelas_sekolah
from templates import LEVEL_TINGKAT
from kontrol_pil import kartu_radio


SECTION = (
    ("ringkasan", "Hari ini", "/admin"),
    ("perhatian", "Perlu ditangani", "/admin?section=perhatian"),
    ("pembayaran", "Semua pembayaran", "/admin/pembayaran"),
    ("pesanan", "Kotak masuk", "/admin/pesanan"),
    ("harga", "Harga & rekening", "/admin/harga"),
    ("rekening", "Rekening transfer", "/admin/harga#rekening"),
    ("langganan_harian", "Langganan Harian", "/admin/langganan"),
    ("kelas_belajar", "Paket belajar", "/admin/kelas"),
    ("kelompok_mini", "Kelompok Mini", "/admin/kelas"),
    ("penempatan", "Penempatan & peserta", "/admin/kelas/penempatan-murid"),
    ("jadwal_private", "Jadwal Private", "/admin/kelas/private"),
    ("ketersediaan", "Ketersediaan guru", "/admin/jadwal/kapasitas"),
    ("pesan_wa", "Pesan WhatsApp", "/admin/kelas/pesan-wa"),
    ("cek-topik", "Topik Cek Kemampuan", "/admin/cek-topik"),
    ("kurikulum", "Kurikulum", "/admin/kurikulum"),
    ("lomba", "Lomba", "/admin/lomba"),
    ("templat", "Templat pesan", "/admin/templat-pesan"),
    ("keluarga", "Keluarga", "/admin?section=keluarga"),
    ("guru", "Guru", "/admin?section=guru"),
    ("siswa", "Anak & orang tua", "/admin?section=siswa"),
    ("lembaga", "Lembaga", "/admin/lembaga"),
    ("pemakaian", "Guru & pemakaian", "/admin/pemakaian"),
    ("profil_guru", "Profil guru publik", "/admin/profil-guru"),
    ("operasional", "Pengaturan layanan", "/admin/sakelar"),
    ("sakelar", "Sakelar fitur", "/admin/sakelar"),
    ("aturan_les", "Aturan les", "/admin/kelas/pengaturan-les"),
    ("riwayat", "Riwayat admin", "/admin?section=riwayat"),
    ("pendaftaran", "Pendaftaran mandiri", "/admin/sakelar#pendaftaran"),
    ("langganan", "Langganan lama", "/admin?section=langganan"),
    ("laporan", "Laporan", "/admin/laporan"),
    ("kpi", "Sensor internal", "/admin?section=kpi"),
    ("ai", "AI", "/admin/ai"),
)
GRUP_LAINNYA = "Lainnya"
# Grup pertama sengaja tanpa judul: butir "Hari ini" tampil sebagai menu utama.
GRUP_SECTION = (
    ("", ("ringkasan",)),
    ("Pembayaran", ("pesanan", "harga")),
    ("Kelas & jadwal", ("penempatan", "kelompok_mini", "jadwal_private", "ketersediaan", "pesan_wa")),
    ("Orang", ("siswa", "guru", "lembaga")),
    ("Konten", ("kurikulum", "cek-topik", "lomba", "templat", "profil_guru")),
    ("Sistem", ("sakelar", "aturan_les", "riwayat")),
    (GRUP_LAINNYA, ("langganan", "laporan")),
)
# Id section yang valid tetapi tidak punya butir menu sendiri: menyorot butir menu induknya.
MENU_INDUK = {
    "perhatian": "ringkasan",      # digabung ke Hari ini (F1)
    "pembayaran": "pesanan",       # semua pembayaran jadi bagian Kotak masuk (F2)
    "langganan_harian": "pesanan",  # antrean bukti latihan harian masuk Kotak masuk (F2)
    "rekening": "harga",           # rekening pindah ke Harga & rekening (F9)
    "kelas_belajar": "kelompok_mini",
    "keluarga": "siswa",           # Anak & orang tua (F4)
    "pemakaian": "guru",           # pemakaian jadi bagian Guru (F5/F12)
    "operasional": "sakelar",
    "pendaftaran": "sakelar",
    "kpi": "ringkasan",
    "ai": "sakelar",
}
# Fitur yang dijadwalkan mati (docs/plan/2026-11-20-matikan-kpi-dan-ai.md): diberi tanda kecil di menu.
SECTION_AKAN_DIMATIKAN = frozenset(("ai",))
SECTION_LOKAL = frozenset(item[0] for item in SECTION if item[0] != "ai")
_PANAH_MENU = (
    '<svg class="admin-panah" aria-hidden="true" focusable="false" width="12" height="12" viewBox="0 0 12 12" '
    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M2.5 4.5 6 8l3.5-3.5"/></svg>'
)
SKRIP_KONFIRMASI_LOGIN = """document.querySelectorAll('form[data-konfirmasi-login],form[data-konfirmasi]').forEach(function(f){f.addEventListener('submit',function(e){if(!window.confirm(f.dataset.konfirmasiLogin||f.dataset.konfirmasi)){e.preventDefault();}});});"""

LABEL_KATEGORI = {
    "orang_tua": "Orang Tua",
    "pengelola": "Pengelola",
    "pemilik_tanpa_akun": "Pemilik tanpa akun",
    "pemilik_kosong": "Pemilik kosong",
}


def _judul_section(section: str) -> Tuple[str, str]:
    if section == "keluarga":
        return ("Anak & orang tua", "Akun dan tindakan akun orang tua lama.")
    if section == "siswa":
        return ("Anak & orang tua",
                "Setiap anak dengan kontak orang tua, paket, dan gurunya.")
    if section == "guru":
        return "Guru", "Guru les yang bisa masuk ke aplikasi, lembaganya, jadwal, dan pemakaiannya."
    if section == "pemakaian":
        return "Guru", "Pemakaian guru dan tindakan akun."
    if section == "pendaftaran":
        return "Pendaftaran", "Status pengaturan pendaftaran mandiri."
    if section == "riwayat":
        return "Riwayat admin", "Semua tindakan pengelola yang tercatat sejak fitur riwayat aktif."
    judul, subjudul = {
        'ringkasan': ('Hari ini', L.hari_ini()),
        'perhatian': ('Perlu ditangani', 'Periksa hasil operasi yang memerlukan keputusan.'),
        'pesanan': ('Kotak masuk', 'Antrean pembayaran yang perlu diperiksa.'),
        'harga': ('Harga & rekening', 'Harga produk dan rekening transfer.'),
        'penempatan': ('Penempatan & peserta', 'Cari murid, tangani yang perlu admin, dan lihat penempatan.'),
        'kelompok_mini': ('Kelompok Mini', 'Kelompok Mini beserta pertemuannya.'),
        'ketersediaan': ('Ketersediaan guru', 'Jadwal tetap dan peta kapasitas guru.'),
        'pesan_wa': ('Pesan WhatsApp', 'Antrean pesan yang siap dikirim.'),
        'templat': ('Templat pesan', 'Templat pesan WhatsApp.'),
        'lomba': ('Lomba', 'Event lomba: identitas, latihan, simulasi, kelas peserta, dan status.'),
        'aturan_les': ('Aturan les', 'Angka aturan dan pengaturan les.'),
        'sakelar': ('Sakelar fitur', 'Semua sakelar dalam satu halaman, dikelompokkan per area. Mati = fitur tersembunyi, data tidak dihapus.'),
        'laporan': ('Laporan', 'Rekap lintas fitur tanpa dasbor terpisah.'),
        'langganan': ('Langganan lama', 'Model berlangganan lama. Baca-saja sampai langganan aktif terakhir habis.'),
        'operasional': ('Sakelar fitur', 'Semua sakelar dalam satu halaman, dikelompokkan per area. Mati = fitur tersembunyi, data tidak dihapus.'),
        'kpi': ('Sensor internal', 'Dasbor sensor internal. Halaman KPI sudah dimatikan.'),
        'ai': ('Pengaturan AI', 'Kesiapan, batas biaya, dan pemakaian panggilan Jagomat.'),
    }.get(section, ('Ringkasan', L.hari_ini()))
    return judul, subjudul


def _badge_satuan(jumlah: int, keterangan: str) -> str:
    return ('<span class="admin-nav-badge">%d<span class="admin-sr"> %s</span></span>'
            % (jumlah, keterangan))


def _badge_total(sinyal: Optional[SinyalNav]) -> str:
    """Lencana total Hari ini; sama dengan angka di butir menu Hari ini dan di bilah HP."""
    if sinyal is None or not sinyal.total:
        return ""
    return ('<span class="admin-nav-badge">%d<span class="admin-sr"> hal menunggu keputusan</span></span>'
            % sinyal.total)


def _badge_nav(sinyal: Optional[SinyalNav], sid: str) -> str:
    """Lencana per butir menu.

    Bukti Paket Belajar yang menunggu ikut lencana **Kotak masuk** (satu sumber dengan daftar Kotak masuk),
    dan menu Penempatan menunjukkan jumlah anak yang belum ditempatkan.
    """
    if sinyal is None:
        return ""
    if sid == "ringkasan":
        return _badge_total(sinyal)
    pasangan = []
    if sid == "pesanan":
        # Satu angka: semua bukti yang menunggu diperiksa (sumber yang sama dengan daftar Kotak masuk).
        pasangan.append((sinyal.transfer_menunggu + sinyal.harian_menunggu + sinyal.kelas_menunggu
                         + sinyal.lomba_menunggu,
                         "bukti menunggu verifikasi"))
    elif sid == "langganan_harian":
        pasangan.append((sinyal.harian_menunggu, "transfer menunggu verifikasi"))
    elif sid == "penempatan":
        pasangan.append((sinyal.penempatan_menunggu, "anak menunggu ditempatkan"))
    elif sid == "jadwal_private":
        pasangan.append((sinyal.private_menunggu, "pengajuan jadwal Private menunggu"))
    elif sid == "ketersediaan":
        pasangan.append((sinyal.ketersediaan_menunggu, "jadwal atau izin guru menunggu keputusan"))
    elif sid == "pesan_wa":
        # Antrean pesan WhatsApp yang siap kirim (nomor + tautan orang tua ada); dihitung di cache sinyal.
        pasangan.append((sinyal.wa_siap, "pesan siap dikirim"))
    lencana = "".join(_badge_satuan(jumlah, keterangan) for jumlah, keterangan in pasangan if jumlah)
    if lencana:
        return lencana
    if sid in ("sakelar", "operasional") and sinyal.operasional_perhatian:
        return '<span class="admin-nav-titik" role="img" aria-label="Perlu perhatian"></span>'
    return ""


def _tautan_nav(sid: str, label: str, jalur: str, aktif: bool, sinyal: Optional[SinyalNav]) -> str:
    tanda = ('<span class="admin-nav-tanda">akan dimatikan</span>'
             if sid in SECTION_AKAN_DIMATIKAN else "")
    return '<li><a href="%s"%s>%s<span class="admin-nav-label-menu">%s</span>%s%s</a></li>' % (
        _e(jalur), ' aria-current="page"' if aktif else "", ikon(sid), _e(label), tanda,
        _badge_nav(sinyal, sid))


def _grup_nav(label_grup: str, tautan: str, jumlah: int, terbuka: bool) -> str:
    """Satu grup menu: butir utama tanpa judul, grup biasa berjudul, Lainnya terlipat (native)."""
    if not label_grup:
        return ('<li class="admin-nav-utama"><ul class="admin-nav-pilihan" '
                'aria-label="Menu utama">%s</ul></li>' % tautan)
    if label_grup == GRUP_LAINNYA:
        return ('<li class="admin-nav-grup admin-nav-lainnya"><details%s>'
                '<summary class="admin-nav-label"><span>%s (%d)</span>%s</summary>'
                '<ul class="admin-nav-anak" aria-label="%s">%s</ul></details></li>'
                % (' open' if terbuka else '', _e(label_grup), jumlah, _PANAH_MENU, _e(label_grup), tautan))
    return ('<li class="admin-nav-grup"><p class="admin-nav-label">%s</p>'
            '<ul class="admin-nav-anak" aria-label="%s">%s</ul></li>' % (_e(label_grup), _e(label_grup), tautan))


def _menu_aktif(section: str) -> str:
    return MENU_INDUK.get(section, section)


def _menu_tampil(sid: str, aktif: str, sinyal: Optional[SinyalNav]) -> bool:
    """Langganan lama keluar dari menu begitu tidak ada akunnya lagi (K9); halamannya tetap bisa dibuka lewat tautan."""
    return sid != "langganan" or sid == aktif or sinyal is None or sinyal.langganan_lama


def _nav(section: str, sinyal: Optional[SinyalNav] = None) -> str:
    aktif = _menu_aktif(section)
    section_data = {sid: (label, jalur) for sid, label, jalur in SECTION}
    grup = []
    for label_grup, daftar_section in GRUP_SECTION:
        tampil = tuple(sid for sid in daftar_section if _menu_tampil(sid, aktif, sinyal))
        tautan = "".join(
            _tautan_nav(sid, section_data[sid][0], section_data[sid][1], sid == aktif, sinyal)
            for sid in tampil
        )
        grup.append(_grup_nav(label_grup, tautan, len(tampil), aktif in tampil))
    return '<ul class="admin-nav-daftar">%s</ul>' % "".join(grup)


def _label_section(section: str) -> str:
    aktif = _menu_aktif(section)
    return next(label for sid, label, _jalur in SECTION if sid == aktif)


def halaman_admin(
    section: str,
    isi: str,
    *,
    pengguna: str,
    judul: Optional[str] = None,
    subjudul: Optional[str] = None,
    skrip_sandi: str = "",
    sinyal: Optional[SinyalNav] = None,
    aksi_header: str = "",
    tema: str = "sistem",
    csrf_tema: str = "",
    jejak: str = "",
    subjudul_html: Optional[str] = None,
) -> bytes:
    """Frame privat tanpa aset eksternal atau JS.

    Fase tulis kelak harus menambah script approved lewat API bertipe dan CSP
    yang ditetapkan lapisan HTTP, bukan menyisipkan input request ke ``head``.
    Frame readonly ini sengaja tidak menetapkan CSP yang akan memblokir kontrak
    tersebut diam-diam.

    ``jejak`` = HTML jejak halaman yang SUDAH aman (dibangun ``admin_pola.jejak``); dirender di atas ``<h1>``.
    ``subjudul_html`` = HTML subjudul yang SUDAH di-escape pemanggil (mis. chip + teks); menggantikan ``subjudul``.
    """
    if section not in SECTION_LOKAL and section != "ai":
        section = "ringkasan"
        judul = None
        subjudul = None
    if tema not in ("sistem", "terang", "gelap"):
        tema = "sistem"
    tema_label = {"sistem": "Sistem", "terang": "Terang", "gelap": "Gelap"}
    pilihan_tema = "".join(
        '<button type="submit" name="tema" value="%s"%s>%s</button>' % (
            nilai, ' aria-pressed="true"' if nilai == tema else "", label,
        )
        for nilai, label in tema_label.items()
    )
    form_tema = (
        '<form class="admin-tema" method="post" action="/admin/tema">'
        '<span>Tampilan</span><div class="admin-tema-pilihan">%s</div>'
        '<input type="hidden" name="token_tema" value="%s"></form>'
        % (pilihan_tema, _e(csrf_tema))
        if csrf_tema else ""
    )
    judul_bawaan, sub_bawaan = _judul_section(section)
    judul = judul_bawaan if judul is None else judul
    subjudul = sub_bawaan if subjudul is None else subjudul
    sub = subjudul_html if subjudul_html is not None else _e(subjudul)
    isi, pencarian = _pisah_kepala_cari(isi)
    if aksi_header or pencarian:
        blok_aksi = f'<div class="admin-aksi-header">{aksi_header}</div>' if aksi_header else ""
        kepala = (f'<header class="admin-kepala admin-kepala-aksi"><div><h1 id="judul-admin">{_e(judul)}</h1>'
                  f'<p class="admin-sub">{sub}</p></div>{pencarian}{blok_aksi}</header>')
    else:
        kepala = f'<header class="admin-kepala"><h1 id="judul-admin">{_e(judul)}</h1><p class="admin-sub">{sub}</p></header>'
    if jejak:
        kepala = jejak + kepala
    dokumen = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="referrer" content="no-referrer">
<title>{_e(judul)} · {_e(T.NAMA_PRODUK)}</title>
{brand.tag_kepala(cetak=True)}{font_lokal.tag_font_lokal()}
<style>{GAYA_ADMIN}</style></head>
<body class="admin-readonly" data-tema="{tema}"><a class="admin-lompat" href="#konten-admin">Lewati navigasi</a>
<div class="admin-bungkus"><div class="admin-layout"><aside class="admin-sidebar">
<a class="admin-brand" href="/admin">{brand.mark('topbar')}
<span><strong>{_e(T.NAMA_PRODUK)}</strong><small>Panel Pengelola</small></span></a>
<nav class="admin-nav admin-menu" aria-label="Bagian panel pengelola">{_nav(section, sinyal)}</nav>
</aside>
<section class="admin-utama"><header class="admin-topbar">
<a class="admin-brand admin-brand-mobile" href="/admin">{brand.mark('topbar')}<strong>{_e(T.NAMA_PRODUK)}</strong></a>
<details class="admin-nav-mobile"><summary><span>Menu</span> · <strong>{_e(_label_section(section))}</strong>{_badge_total(sinyal)}</summary>
<nav class="admin-menu" aria-label="Bagian panel pengelola seluler">{_nav(section, sinyal)}</nav></details>
<details class="menu-pengguna"><summary><span class="admin-identitas"><span class="admin-peran">Pengelola</span><span class="admin-nama">{_e(pengguna)}</span></span>{_PANAH_MENU}</summary>
<div class="menu-isi">{form_tema}<a href="/akun?section=akun">Ganti sandi</a>
<form method="post" action="/keluar"><button type="submit">Keluar</button></form></div></details></header>
{kepala}
<main id="konten-admin" tabindex="-1" aria-labelledby="judul-admin">{isi}</main>
<footer class="admin-footer">Tampilan privat · Data operasional, bukan penilaian kemampuan anak.</footer>
</section></div></div>{'<script>' + skrip_sandi + '</script>' if skrip_sandi else ''}</body></html>"""
    return dokumen.encode("utf-8")


NADA_LAYANAN = frozenset(("baik", "netral", "perhatian"))


def _status_layanan(nilai):
    """Terima teks atau pasangan (teks, nada); nada asing jatuh ke netral."""
    teks, nada = nilai if isinstance(nilai, tuple) else (nilai, "netral")
    teks = str(teks)
    return teks[:1].upper() + teks[1:], nada if nada in NADA_LAYANAN else "netral"


def _kartu_layanan(status_layanan) -> str:
    kartu = []
    for label, nilai in (status_layanan or {"Status layanan": "belum tersedia"}).items():
        teks, nada = _status_layanan(nilai)
        kartu.append(
            '<div class="admin-layanan-kartu admin-layanan-%s"><dt>%s</dt>'
            '<dd><span class="admin-titik" aria-hidden="true"></span>%s</dd></div>'
            % (nada, _e(label), _e(teks))
        )
    return "".join(kartu)


def _aktivitas_ringkasan(items):
    """Kelompok berurutan, tanpa menyortir atau mengubah makna catatan sesi."""
    kelompok = []
    for item in items[:10]:
        dt = L.waktu(item.waktu_aktivitas)
        kunci = (item.siswa_id, dt.date() if dt else item.sesi_id, item.dibatalkan)
        if kelompok and kelompok[-1][0] == kunci:
            kelompok[-1][1].append(item)
        else:
            kelompok.append((kunci, [item]))
    baris = []
    for _kunci, sesi in kelompok:
        item = sesi[0]
        tautan = ' · '.join('<a href="/sesi/%d">Sesi %d</a>' % (s.sesi_id, s.sesi_id) for s in sesi)
        label = '%d sesi: ' % len(sesi) if len(sesi) > 1 else ''
        rentang = _waktu(sesi[-1].waktu_aktivitas)
        if len(sesi) > 1:
            rentang += ' – ' + _waktu(item.waktu_aktivitas)
        pil = ('<span class="admin-pil admin-pil-batal">Dibatalkan</span>' if item.dibatalkan
               else '<span class="admin-pil">Tercatat</span>')
        baris.append(
            '<li class="admin-aktivitas-baris"><div class="admin-aktivitas-isi">'
            '<span class="admin-aktivitas-judul-baris"><a class="admin-aktivitas-judul" href="/anak/%d?section=riwayat">%s</a> · %s%s</span>'
            '<span class="admin-meta">%s</span></div>'
            '<span class="admin-aktivitas-waktu">%s</span>%s</li>' % (
                item.siswa_id, _e(item.nama_siswa), label, tautan,
                _e('Keluarga ' + item.pemilik if item.pemilik else 'Pemilik kosong'), rentang, pil))
    return ''.join(baris) or '<li class="admin-kosong"><strong>Belum ada aktivitas sesi.</strong><br>Catatan muncul setelah sesi pertama dibuat.</li>'


def render_ringkasan(
    data: Optional[Q.RingkasanAdmin] = None, *, status_layanan: Optional[Mapping[str, object]] = None,
    antrean: Optional[AntreanAdmin] = None, hari_ini: Optional[admin_hari_ini.RingkasHariIni] = None,
    galat_antrean: bool = False, tandai_guru: Optional[Mapping[str, str]] = None,
) -> str:
    """Papan "Hari ini": tiga kartu K6, antrean per grup, dan satu baris kondisi layanan.

    ``data`` (proyeksi sesi lama) tidak dipakai lagi oleh halaman ini; parameter dipertahankan agar
    pemanggil lama dan tes renderer tetap sah. Angka kartu datang dari ``hari_ini``; tanpa data itu
    kartu tampil "—" (belum terbaca), bukan nol.
    """
    return admin_hari_ini.render(
        hari_ini if hari_ini is not None else admin_hari_ini.RingkasHariIni(),
        antrean=antrean, status_layanan=status_layanan, galat_antrean=galat_antrean, tandai_guru=tandai_guru,
    )


def render_detail_keluarga(
    data: Q.DetailKeluarga, *, tindakan: Optional[str] = None
) -> str:
    keluarga = data.keluarga
    siswa = data.siswa
    baris = "".join(
        '<tr><td data-l="Siswa"><a href="/admin?section=siswa&amp;id=%d">%s</a></td>'
        '<td data-l="Kelas sekolah">%s</td><td data-l="Sesi" data-angka>%d</td>'
        '<td data-l="Kondisi">%s</td></tr>'
        % (item.id, _e(item.nama), _e(label_kelas_sekolah(item.kelas_sekolah)), item.jumlah_sesi, _badge_status(item.status))
        for item in siswa.item
    ) or '<tr><td colspan="4" class="admin-kosong">Keluarga ini belum memiliki siswa.</td></tr>'
    if tindakan is None and keluarga.kategori == "orang_tua" and keluarga.id_akun:
        target = _e(keluarga.id_akun)
        tindakan = admin_pola.zona_bahaya(
            "Zona bahaya",
            '<p class="admin-meta">Hanya akses login orang tua yang dihapus. Data siswa dan riwayat tetap '
            'tersimpan; akun login murid tidak ikut dihapus.</p>'
            '<div class="admin-aksi-baca">'
            '<a class="admin-tautan" href="/admin/tinjau?aksi=account_password_reset&amp;id=%s">Reset sandi</a>'
            '<a class="admin-tautan" href="/admin/tinjau?aksi=account_session_revoke&amp;id=%s">Keluarkan perangkat</a>'
            '<a class="admin-tautan admin-bahaya" href="/admin/tinjau?aksi=account_login_delete&amp;id=%s">Tinjau penghapusan login</a>'
            '</div>' % (target, target, target),
        )
    return (
        '<p class="admin-jejak"><a href="/admin?section=siswa&amp;filter=akun_lama">← Anak &amp; orang tua '
        '· Akun lama</a></p>'
        '<section class="admin-kartu"><h2>Identitas keluarga</h2><dl class="admin-rincian">'
        '<dt>Alias akun</dt><dd>%s</dd><dt>ID generasi</dt><dd>%s</dd>'
        '<dt>Kategori</dt><dd>%s</dd><dt>Jumlah siswa</dt><dd>%d</dd>'
        '<dt>Jumlah sesi</dt><dd>%d</dd><dt>Aktivitas terakhir</dt><dd>%s</dd>'
        '<dt>Kondisi</dt><dd>%s</dd></dl></section>'
        % (
            _e(keluarga.pengguna), _e(keluarga.id_akun or "Belum tersedia"),
            _e(LABEL_KATEGORI[keluarga.kategori]), keluarga.jumlah_siswa,
            keluarga.jumlah_sesi, _waktu(keluarga.aktivitas_terakhir),
            _badge_status(keluarga.status),
        )
        + (tindakan or '')
        + '<section class="admin-kartu"><h2>Siswa dalam keluarga</h2>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Siswa dalam keluarga">'
        '<table class="admin-tabel admin-tabel-kartu">'
        '<thead><tr><th scope="col">Siswa</th><th scope="col">Kelas sekolah</th><th scope="col">Sesi</th>'
        '<th scope="col">Kondisi</th></tr></thead>'
        '<tbody>%s</tbody></table></div>%s</section>'
        % (
            baris,
            _pager(
                section="keluarga", halaman=siswa.halaman,
                jumlah_halaman=siswa.jumlah_halaman, total=siswa.total,
                filter_data={"id": keluarga.id_akun or ""}, via_post=False,
            ),
        )
    )


KELAS_SEKOLAH_AKSI = 'name="aksi" value="student_school_grade_update"'
COPY_JUDUL_UBAH_KELAS = "Ubah kelas sekolah"


def _judul_tindakan_kelas(tindakan: str) -> str:
    """Form kelas sekolah di halaman tinjau diberi judul sendiri (hilang sejak b3386dc7); tindakan lain tetap."""
    if KELAS_SEKOLAH_AKSI not in tindakan:
        return tindakan
    return ('<section class="admin-kartu admin-form-tindakan admin-form-pendek"><h2>%s</h2>%s</section>'
            % (COPY_JUDUL_UBAH_KELAS, tindakan))


def render_detail_siswa(data: Q.DetailSiswa, *, tindakan: Optional[str] = None) -> str:
    siswa = data.siswa
    sesi = "".join(
        '<tr><td><a href="/sesi/%d">Sesi %d</a></td><td>%s</td><td>%s</td><td>%s</td></tr>'
        % (
            item.id, item.id, _e('Profil ' + item.tingkat), _e(item.waktu_aktivitas),
            '<span class="admin-badge batal">Dibatalkan</span>'
            if item.dibatalkan else '<span class="admin-badge">Tercatat</span>',
        )
        for item in data.sesi_terbaru
    ) or '<tr><td colspan="4" class="admin-kosong">Belum ada sesi.</td></tr>'
    if tindakan is None:
        if siswa.login_id:
            setel = "" if nama_akun_mod.murid_internal(siswa.login_pengguna) else (
                '<a class="admin-tautan" href="/admin/tinjau?aksi=account_password_reset&amp;id=%s">Reset sandi login</a>'
                % _e(siswa.login_id))
            login = setel + (
                '<a class="admin-tautan" href="/admin/tinjau?aksi=account_session_revoke&amp;id=%s">Keluarkan perangkat</a>'
                '<a class="admin-tautan admin-bahaya" href="/admin/tinjau?aksi=account_login_delete&amp;id=%s">Hapus login</a>'
                % (_e(siswa.login_id), _e(siswa.login_id))
            )
        else:
            login = '<a class="admin-tautan" href="/admin/tinjau?aksi=student_login_create&amp;id=%d">Buat login murid</a>' % siswa.id
        tindakan = (
            '<p class="admin-aksi-baca"><a class="admin-tautan" '
            'href="/admin/tinjau?aksi=student_school_grade_update&amp;id=%d">Ubah kelas sekolah</a>%s</p>'
            % (siswa.id, login)
        )
    return (
        '<p class="admin-jejak"><a href="/admin?section=siswa">← Kembali ke daftar siswa</a></p>'
        '<section class="admin-kartu"><h2>Identitas siswa</h2><dl class="admin-rincian">'
        '<dt>Nama panggilan</dt><dd>%s</dd><dt>ID siswa</dt><dd>%d</dd>'
        '<dt>Kelas sekolah</dt><dd>%s</dd><dt>Konteks latihan</dt><dd>Profil %s</dd>'
        '<dt>Keluarga</dt><dd>%s</dd>'
        '<dt>Login eksplisit</dt><dd>%s</dd><dt>Jumlah sesi</dt><dd>%d</dd>'
        '<dt>Kondisi</dt><dd>%s</dd></dl>'
        '<div class="admin-aksi-baca"><a class="admin-tautan" href="/anak/%d?section=rencana">Buka profil</a>'
        '<a class="admin-tautan" href="/anak/%d?section=perkembangan">Buka laporan</a></div></section>'
        % (
            _e(siswa.nama), siswa.id, _e(label_kelas_sekolah(siswa.kelas_sekolah)), _e(siswa.tingkat),
            _e(siswa.pemilik or "Pemilik kosong"),
            _e(nama_akun_mod.login_tampil(siswa.login_pengguna) or "Belum ada login eksplisit"),
            siswa.jumlah_sesi, _badge_status(siswa.status), siswa.id, siswa.id,
        )
        + _judul_tindakan_kelas(tindakan)
        + '<section class="admin-kartu"><h2>Aktivitas sesi terbaru</h2>'
        '<p class="admin-meta">Kelas sekolah tidak menentukan kemampuan atau konteks soal lama. '
        'Data P3–P6 lama tidak dipakai untuk menebak kelas. '
        'Riwayat administratif saja; bukan status belajar atau kelulusan.</p>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Aktivitas sesi terbaru"><table class="admin-tabel">'
        '<thead><tr><th scope="col">Sesi</th><th scope="col">Level soal sesi</th><th scope="col">Waktu</th><th scope="col">Status</th></tr></thead>'
        '<tbody>%s</tbody></table></div></section>' % sesi
    )


def _isi_nilai(isian: Optional[Mapping[str, str]], nama: str) -> str:
    """Nilai yang diisi kembali untuk `nama`; kosong bila tidak ada (form kosong = GET biasa)."""
    return "" if isian is None else str(isian.get(nama) or "")


def _atribut_isi(isian: Optional[Mapping[str, str]], nama: str) -> str:
    nilai = _isi_nilai(isian, nama)
    return ' value="%s"' % _e(nilai) if nilai else ""


def _terpilih(isian: Optional[Mapping[str, str]], nama: str, pilihan) -> str:
    nilai = _isi_nilai(isian, nama)
    return " selected" if nilai and nilai == str(pilihan) else ""


def _pilihan_kelas(isian: Optional[Mapping[str, str]], nama: str) -> str:
    return ''.join(
        '<option value="%d"%s>%d</option>' % (n, _terpilih(isian, nama, n), n) for n in range(1, 10))


def _kotak_galat_buat(pesan: str) -> str:
    if not pesan:
        return ""
    return ('<section class="admin-kartu admin-galat" role="alert">'
            '<h2>Akun guru belum dibuat</h2><p>%s</p></section>' % _e(pesan))


def form_buat_keluarga(
    csrf: str, token: str, *, kembali: str = "/admin?section=keluarga",
    label_kembali: str = "Kembali ke daftar keluarga", lembaga=(),
    isian: Optional[Mapping[str, str]] = None, galat: str = "", jejak: bool = True,
) -> str:
    """Form buat akun guru. Field tambahan (WA, lembaga, kelas) bersifat opsional.

    ``lembaga`` = [(id, nama)] dari pembaca lembaga yang sudah ada; kosong berarti
    hanya ada pilihan "Belum, nanti saja". Field/form lama tetap dikirim sama seperti
    sebelumnya.

    ``isian`` (alias, wa, lembaga_id, kelas_dari, kelas_sampai) dan ``galat`` dipakai
    saat aksi ditolak dan form dirender ulang. Sandi tidak pernah diisi kembali.
    ``jejak``=False: halaman pemanggil sudah memuat jejak sendiri (Guru > Buat akun guru).
    """
    pilihan_lembaga = ''.join(
        '<option value="%d"%s>%s</option>' % (int(id_), _terpilih(isian, "lembaga_id", id_), _e(nama))
        for id_, nama in lembaga)
    jejak_html = (
        '<p class="admin-jejak"><a href="%s">← %s</a></p>' % (_e(kembali), _e(label_kembali))
    ) if jejak else ""
    # Judul kartu hanya untuk jalur lama; halaman Buat akun guru sudah memuat judul di kepala (mockup).
    judul_kartu = "<h2>Buat akun guru</h2>" if jejak else ""
    return (
        '%s%s'
        '<section class="admin-kartu admin-form-pendek">%s'
        '<p class="admin-meta">Sandi awal dibuat sistem dan tampil sekali setelah disimpan.</p>'
        '<form method="post" action="/admin/akun">'
        '<input type="hidden" name="aksi" value="account_teacher_create">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<label>Nama pengguna<input name="alias" required maxlength="40" autocomplete="off" placeholder="guru-dewi"%s></label>'
        '<label>WhatsApp guru (untuk pesan admin, tidak tampil ke orang tua atau murid)<input type="tel" name="wa" '
        'maxlength="32" placeholder="0812... atau 628..."%s></label>'
        '<div class="admin-form-baris">'
        '<label>Lembaga<select name="lembaga_id">'
        '<option value="">Belum, nanti saja</option>%s</select></label>'
        '<label>Kelas dari<select name="kelas_dari"><option value="">Tidak diisi</option>%s</select></label>'
        '<label>sampai<select name="kelas_sampai"><option value="">Tidak diisi</option>%s</select></label>'
        '</div>'
        '<div class="admin-form-baris">'
        '<label>Sandi admin<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Buat akun guru</button>'
        '</div>'
        '</form></section>'
    ) % (
        jejak_html, _kotak_galat_buat(galat), judul_kartu, _e(csrf), _e(token),
        _atribut_isi(isian, "alias"), _atribut_isi(isian, "wa"), pilihan_lembaga,
        _pilihan_kelas(isian, "kelas_dari"), _pilihan_kelas(isian, "kelas_sampai"),
    )


def form_tindakan_akun(
    pengguna: str, peran: str, csrf: str, tokens: Mapping[str, str],
    *, kembali: str = "/admin?section=keluarga", jumlah_siswa=None, jumlah_sesi=None,
) -> str:
    if peran not in ("guru", "murid"):
        return '<section class="admin-kartu admin-catatan"><p>Akun pengelola hanya dapat dibaca.</p></section>'
    target = _e(pengguna)
    bagian = []
    if "account_password_reset" in tokens:
        bagian.append(
            '<form method="post" action="/admin/akun"><h3>Setel ulang sandi</h3>'
            '<input type="hidden" name="aksi" value="account_password_reset">'
            '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            '<label>Sandi baru untuk %s<input type="password" name="sandi_baru" minlength="%d" required autocomplete="new-password"></label>'
            '<p class="admin-meta">Reset hanya boleh dilanjutkan setelah pemohon diverifikasi melalui hubungan independen. WhatsApp, nama akun, atau informasi anak bukan bukti tunggal.</p>'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
            '<label><input type="checkbox" name="verifikasi_independen" value="1" required> Verifikasi independen pemohon sudah selesai.</label>'
            '<button class="admin-tombol" type="submit">Setel ulang sandi</button></form>'
            % (_e(csrf), _e(tokens["account_password_reset"]), target, 8 if peran == "murid" else 12)
        )
    if "account_session_revoke" in tokens:
        bagian.append(
            '<form method="post" action="/admin/akun"><h3>Keluarkan dari semua perangkat</h3>'
            '<input type="hidden" name="aksi" value="account_session_revoke">'
            '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya memahami semua cookie akun ini langsung tidak berlaku.</label>'
            '<button class="admin-tombol" type="submit">Keluarkan perangkat</button></form>'
            % (_e(csrf), _e(tokens["account_session_revoke"]))
        )
    if "account_login_delete" in tokens:
        judul = 'Hapus akun login orang tua' if peran == 'guru' else 'Hapus login murid'
        konsekuensi = ('Akun login ' + pengguna + ' akan dihapus dan tidak dapat masuk lagi. '
                       'Data siswa dan riwayat tetap tersimpan.'
                       + (' Akun login murid tidak ikut dihapus.' if peran == 'guru' else ''))
        rekap = ('<p><strong>%d profil siswa</strong> dan <strong>%d sesi latihan</strong> tetap tersimpan. '
                 'Data tidak otomatis dipindahkan ke akun lain.</p>' % (jumlah_siswa, jumlah_sesi)
                 if peran == 'guru' and jumlah_siswa is not None and jumlah_sesi is not None else '')
        bagian.append(
            '<form method="post" action="/admin/akun" data-konfirmasi-login="%s"><h3>%s</h3>'
            '<p class="admin-meta">Target: <strong>%s</strong> · %s</p>'
            '<div class="admin-kartu admin-catatan"><p>%s</p>%s'
            '<p>Ini bukan penghapusan seluruh data keluarga atau pembersihan data dummy.</p></div>'
            '<input type="hidden" name="aksi" value="account_login_delete">'
            '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya memahami hanya login yang dihapus; data siswa dan riwayat tetap ada.</label>'
            '<a class="admin-tautan" href="%s">Batal, kembali ke akun</a> '
            '<button class="admin-tombol admin-bahaya" type="submit">%s</button></form>'
            % (_e(konsekuensi), judul, target, 'Orang Tua' if peran == 'guru' else 'Murid',
               _e(konsekuensi), rekap, _e(csrf), _e(tokens["account_login_delete"]), _e(kembali), judul)
        )
    return '<section class="admin-kartu admin-form-tindakan admin-form-pendek"><h2>Tindakan akun</h2>%s</section>' % "".join(bagian)


def form_kelas_sekolah(data: Q.DetailSiswa, csrf: str, token: str) -> str:
    """Kelas sekolah sebaris di kartu Ringkasan anak (mockup): select, sandi admin, dan Simpan dalam satu form.

    Field POST tetap (csrf, tinjauan, aksi, revisi_profil, kelas_sekolah, reauth); pemeriksaan tetap di server.
    """
    return (
        '<form method="post" action="/admin/siswa" class="admin-form-baris">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<input type="hidden" name="aksi" value="student_school_grade_update">'
        '<input type="hidden" name="revisi_profil" value="%d">'
        '<select name="kelas_sekolah" aria-label="Kelas sekolah" aria-describedby="keterangan-kelas">%s</select>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol admin-tombol-kecil" type="submit">Simpan</button>'
        '<p id="keterangan-kelas" class="admin-meta">%s</p>'
        '</form>'
    ) % (_e(csrf), _e(token), data.siswa.revisi_profil,
         learning_profile_ui.opsi_kelas(data.siswa.kelas_sekolah), _e(learning_profile_ui.KETERANGAN_KELAS))


def form_tindakan_siswa(data: Q.DetailSiswa, csrf: str, token_level: str, token_login: str = "") -> str:
    siswa = data.siswa
    level = "".join(
        '<option value="%s"%s>%s</option>' % (
            _e(nilai), ' selected' if nilai == siswa.tingkat else '', _e(nilai)
        ) for nilai in LEVEL_TINGKAT
    )
    hasil = (
        '<section class="admin-kartu admin-form-tindakan admin-form-pendek"><h2>Tindakan siswa</h2>'
        '<form method="post" action="/admin/siswa">'
        '<input type="hidden" name="aksi" value="student_level_update">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label>Level soal baru<select name="tingkat_baru">%s</select></label>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Ubah level soal (akun lama)</button></form>'
        % (_e(csrf), _e(token_level), level)
    )
    if not token_level:
        hasil = '<section class="admin-kartu admin-form-tindakan admin-form-pendek"><h2>Tindakan siswa</h2>'
    if token_login:
        hasil += (
            '<form method="post" action="/admin/akun"><h3>Pulihkan login murid</h3>'
            '<input type="hidden" name="aksi" value="student_login_create">'
            '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            '<label>Alias login<input name="alias" required maxlength="40" autocomplete="off"></label>'
            '<label>Sandi baru<input type="password" name="sandi_baru" required minlength="8" autocomplete="new-password"></label>'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
            '<button class="admin-tombol" type="submit">Buat login murid</button></form>'
            % (_e(csrf), _e(token_login))
        )
    return hasil + '</section>'


def form_hapus_siswa(csrf, token):
    return (
        '<section class="admin-kartu admin-form-pendek"><h2>Hapus profil siswa kosong</h2>'
        '<p>Hanya profil tanpa riwayat atau referensi terlindungi yang boleh dihapus. Pemeriksaan diulang saat konfirmasi.</p>'
        '<form method="post" action="/admin/siswa" data-konfirmasi="Hapus login dan profil siswa kosong ini? Tindakan tidak dapat dibatalkan."><input type="hidden" name="aksi" value="student_delete">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya memahami login dan profil siswa kosong dihapus; tindakan ini tidak dapat dibatalkan.</label>'
        '<button class="admin-tombol admin-bahaya" type="submit">Hapus login dan profil siswa kosong</button></form></section>'
        % (_e(csrf), _e(token)))


def _pilih_pesan_pendaftaran(status) -> str:
    return kartu_radio(
        "pesan_kode",
        (
            ("closed_standard", "Pendaftaran baru sedang ditutup", ""),
            ("closed_maintenance", "Pendaftaran sementara ditutup untuk pemeliharaan", ""),
        ),
        status.pesan_kode,
        legend="Pesan saat ditutup",
    )


def _form_pendaftaran(status, csrf: str, token: str) -> str:
    """Form pengaturan pendaftaran; field dan aksi tidak berubah (kontrak ``admin_form_contract.json``)."""
    return (
        '<form class="admin-form-bagian" method="post" action="/admin/pendaftaran">'
        '<input type="hidden" name="aksi" value="registration_config_update">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label class="admin-cek"><input type="checkbox" name="dibuka" value="1"%s>'
        '<span><strong>Buka pendaftaran baru</strong>'
        '<span class="admin-meta">Hilangkan centangnya untuk menutup pendaftaran.</span></span></label>'
        '<div class="admin-bagian">%s</div>'
        '<div class="admin-bagian"><label>Sandi admin saat ini'
        '<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<span class="admin-meta">Diminta untuk setiap perubahan pengaturan.</span>'
        '<div><button class="admin-tombol" type="submit">Simpan pengaturan</button></div></div>'
        '</form>' % (
            _e(csrf), _e(token), ' checked' if status.dibuka else '', _pilih_pesan_pendaftaran(status),
        )
    )


def _pratinjau_pendaftaran(status) -> str:
    pesan = (
        'Pendaftaran sementara ditutup untuk pemeliharaan'
        if status.pesan_kode == 'closed_maintenance' else 'Pendaftaran baru sedang ditutup'
    )
    return (
        '<div class="admin-pratinjau"><strong>%s</strong></div>'
        '<p class="admin-meta">Pesan tersimpan. Pratinjau diperbarui setelah pengaturan disimpan.</p>'
        % _e(pesan)
    )


def _keterangan_pratinjau(status) -> str:
    """Keterangan baris Pratinjau: apa yang dilihat calon pengguna dan apakah pesannya sedang tampil."""
    keadaan = (
        "Saat ini pendaftaran dibuka, jadi pesan ini belum tampil."
        if status.dibuka else "Saat ini pendaftaran ditutup, jadi pesan ini yang tampil."
    )
    return "Yang dilihat calon pengguna jika pendaftaran ditutup. " + keadaan


def render_bagian_pendaftaran(status, *, csrf: str, token: str) -> str:
    """Bagian "Pendaftaran mandiri" di halaman Pengaturan layanan (sakelar ke-6); POST tetap ke /admin/pendaftaran."""
    dibuka = bool(status.dibuka)
    baris = _baris_aksi(
        "Pendaftaran baru", _teks_meta("Keluarga yang sudah punya akun tetap bisa masuk, dibuka atau ditutup."), "Ubah",
        _form_pendaftaran(status, csrf, token),
    ) + _baris_aksi(
        "Pratinjau saat ditutup", _teks_meta(_keterangan_pratinjau(status)),
        "Lihat pratinjau", _pratinjau_pendaftaran(status),
    )
    titik = "" if dibuka else " admin-titik-netral"
    return _kartu_baris(
        "pendaftaran", "Pendaftaran mandiri", _badge_aktif(dibuka, "Dibuka", "Ditutup"), baris,
        judul_id="judul-pendaftaran",
        judul_depan='<span class="admin-titik-status%s" aria-hidden="true"></span>' % titik,
    )


def render_bulk_awal(csrf: str, token: str) -> str:
    return (
        '<details class="admin-kartu"><summary>Buat banyak akun sekaligus (CSV)</summary>'
        '<p class="admin-meta">Unggah CSV satu kolom <code>pengguna</code>, maksimal 100. Ditinjau dulu sebelum dibuat.</p>'
        '<form method="post" action="/admin/bulk/impor" enctype="multipart/form-data" class="admin-form-baris">'
        '<input type="hidden" name="aksi" value="bulk_teacher_create">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<label>Berkas CSV<input type="file" name="csv" accept=".csv,text/csv" required></label>'
        '<label>Sandi admin<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Tinjau CSV</button>'
        '</form>'
        '<p><a class="admin-tautan" href="/admin/bulk/templat">Unduh templat CSV kosong</a> '
        '<a class="admin-tautan" href="/admin/bulk/pilih?peran=guru">Kelola akun guru terpilih</a></p>'
        '</details>' % (_e(csrf), _e(token))
    )


def render_bulk_batch(batch, hasil, csrf, tokens, aliases):
    label = {
        'pending': 'Belum diproses', 'succeeded': 'Berhasil', 'conflict': 'Konflik — tinjau ulang',
        'uncertain': 'Tak pasti — perlu pemeriksaan', 'cancelled': 'Dibatalkan',
        'failed_before_commit': 'Gagal sebelum tulis', 'ready': 'Siap ditinjau',
        'running': 'Sedang diproses', 'partial': 'Sebagian selesai',
        'stopped': 'Dihentikan', 'attention': 'Perlu pemeriksaan',
    }
    aksi = {'account_teacher_create': 'Buat guru', 'account_password_reset': 'Reset sandi unik',
            'account_session_revoke': 'Keluarkan perangkat'}[batch.aksi]
    fresh = {x.item_id: x.credential_sekali for x in hasil if x.credential_sekali}
    hitung = {}
    for item in batch.item:
        hitung[item.status] = hitung.get(item.status, 0) + 1
    ringkas = ' · '.join('%d %s' % (n, label.get(k, k).lower()) for k, n in hitung.items())
    baris = []
    belum_diserahkan = []
    for nomor, item in enumerate(batch.item, 1):
        # Janitor boleh membuang draft selesai sebelum respons fresh dirender.
        # Pasangan akses fresh tetap memakai alias akun saat ini via ID hasil;
        # GET/replay fallback tetap hanya metadata ID tanpa alias.
        alias = (item.alias_valid or aliases.get(item.hasil_id or item.target_id, item.target_id)
                 if batch.draft_tersedia or item.item_id in fresh else item.hasil_id or item.target_id)
        sandi = fresh.get(item.item_id)
        akses = 'Tidak ada sandi baru untuk tindakan ini.'
        if batch.aksi != 'account_session_revoke':
            akses = 'Belum dibuat.' if item.status == 'pending' else 'Akses perlu diserahkan ulang lewat reset individual bila hasil pertama hilang.'
            if item.credential_status == 'confirmed':
                akses = 'Penyerahan telah dikonfirmasi pengelola.'
            elif item.status == 'succeeded':
                belum_diserahkan.append(item.item_id)
            if sandi:
                akses = '<input type="password" readonly value="%s" aria-label="Sandi baru"><p>Penyerahan belum dikonfirmasi.</p>' % _e(sandi)
        tautan = ('<a href="/admin/tinjau?aksi=account_password_reset&amp;id=%s">Tinjau reset individual</a>'
                  % _e(item.hasil_id or item.target_id)) if (item.status == 'succeeded' and not sandi
                    and item.credential_status == 'unconfirmed') else ''
        baris.append('<tr><td>%d. %s</td><td>%s</td><td>%s %s</td></tr>' % (
            nomor, _e(alias), _e(label.get(item.status, item.status)), akses, tautan))
    isi = ('<section class="admin-kartu"><h2>%s · %d akun</h2><p>Status: <strong>%s</strong>.</p>'
        '<p class="admin-meta">%s</p>'
        '<p>Semua target sudah dibekukan. Sandi acak hanya pada respons POST pertama; '
        'tidak disimpan untuk dibaca ulang. Kirim akses secara privat. Sukses bukan bukti akses telah diserahkan.</p>'
        '<p>Reset mencabut sesi lama. Cabut sesi hanya mengeluarkan cookie, bukan memblokir login baru '
        'atau Basic dengan sandi yang masih sah. Data siswa dan riwayat tetap ada.</p>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Hasil operasi akun"><table class="admin-tabel"><thead><tr><th scope="col">Akun</th><th scope="col">Hasil</th><th scope="col">Akses</th></tr></thead>'
        '<tbody>%s</tbody></table></div>'
        '<p><a class="admin-tautan" href="/admin/bulk/hasil?id=%s">Lihat status tanpa sandi</a></p>'
        % (_e(aksi), len(batch.item), _e(label.get(batch.status, batch.status)), _e(ringkas), ''.join(baris), _e(batch.batch_id)))
    def form(jalur, token, teks, dampak, tambahan='', utama=True):
        return ('<form method="post" action="/admin/bulk/%s">'
            '<input type="hidden" name="batch_id" value="%s"><input type="hidden" name="csrf" value="%s">'
            '<input type="hidden" name="tinjauan" value="%s">%s'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> %s</label>'
            '<button class="%s" type="submit">%s</button></form>'
            % (jalur, _e(batch.batch_id), _e(csrf), _e(token), tambahan, _e(dampak),
               'admin-tombol' if utama else 'admin-tombol admin-tombol-sekunder', _e(teks)))
    if not batch.draft_tersedia:
        isi += '<p class="admin-catatan">Draft alias sudah tidak tersedia. Hasil ini berasal dari metadata tersimpan tanpa sandi. Item yang belum pasti tidak dijalankan ulang otomatis.</p>'
    aksi = []
    if batch.boleh_proses:
        tombol = 'Pulihkan kelompok yang sama' if batch.kelompok_aktif_id else 'Proses kelompok berikutnya'
        aksi.append(('proses', tokens['process'], tombol,
            'Saya menyetujui tindakan pada maksimal 10 akun berikutnya dan dampak pencabutan sesi; hasil selesai tidak dibatalkan.'))
    if batch.status in ('ready', 'partial', 'attention'):
        aksi.append(('hentikan', tokens['stop'], 'Hentikan item yang belum mulai',
            'Item yang belum mulai dibatalkan; perubahan yang sudah selesai tetap tercatat.'))
    if belum_diserahkan:
        aksi.append(('serahkan', tokens['handover'], 'Konfirmasi akses telah diserahkan',
            'Saya sudah menyerahkan akses akun berhasil yang belum dikonfirmasi melalui kanal privat.',
            '<input type="hidden" name="item_ids" value="%s">' % _e(','.join(belum_diserahkan))))
    # Satu aksi utama per kartu: aksi pertama yang tersedia solid, sisanya sekunder.
    isi += ''.join(form(*a, utama=i == 0) for i, a in enumerate(aksi))
    if batch.status == 'running':
        isi += '<p role="alert">Kelompok belum memiliki hasil final. Pemulihan hanya menggunakan identitas kelompok yang sama dan memeriksa receipt; jangan membuat batch pengganti.</p>'
    if batch.status == 'attention':
        isi += '<p role="alert">Hasil tak pasti ditahan. Jangan mengulang batch; pemeriksaan receipt oleh operator diperlukan.</p>'
    return isi + '</section>'


def _label_status_batch(status):
    return L.label_status(status)


def _waktu_audit_batch(epoch):
    return L.tanggal(epoch)


def render_audit_batch_detail(data, peta_nama=None):
    batch = data.batch
    peta = nama_akun_mod.peta() if peta_nama is None else peta_nama
    item = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
        _e(x.item_id), _e(x.operasi_id), _e(x.hasil_id or x.target_id), _e(_label_status_batch(x.status)),
        _e({'confirmed': 'Sudah dikonfirmasi (confirmed)', 'unconfirmed': 'Belum dikonfirmasi',
            'not_applicable': 'Tidak berlaku'}.get(x.credential_status, x.credential_status))
    ) for x in data.item)
    kelompok = ''.join('<li>%s · %s · %d item: %s</li>' % (
        _e(x.kelompok_id), _e(_label_status_batch(x.status)), len(x.item_ids), _e(', '.join(x.item_ids))
    ) for x in data.kelompok) or '<li>Belum ada kelompok.</li>'
    penyerahan = ''.join('<li>%s · %s · %d item · %s</li>' % (
        _e(x.operasi_id), nama_akun_mod.nama_html(x.actor_id, peta), x.jumlah, _e(_waktu_audit_batch(x.dibuat))
    ) for x in data.penyerahan) or '<li>Belum ada konfirmasi penyerahan.</li>'
    return (nav_riwayat("batch") + '<section class="admin-kartu"><h2>Metadata batch %s</h2>'
        '<p>Actor: %s · Aksi: %s · Status: %s · %d target.</p>'
        '<p>Tampilan audit hanya-baca; bukan akses untuk mengambil alih draft sesi lain.</p>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Metadata item batch"><table class="admin-tabel"><thead><tr><th scope="col">Item</th><th scope="col">Operasi</th>'
        '<th scope="col">Target/hasil</th><th scope="col">Status</th><th scope="col">Penyerahan</th></tr></thead><tbody>%s</tbody></table></div>'
        '<h3>Kelompok</h3><ul>%s</ul><h3>Konfirmasi penyerahan</h3><ul>%s</ul></section>'
        % (_e(batch.batch_id), nama_akun_mod.nama_html(batch.actor_id, peta), _e(batch.aksi),
           _e(_label_status_batch(batch.status)), batch.jumlah_total, item, kelompok, penyerahan))


def render_hasil_credential(
    alias: str, sandi: str, *, kembali: str = "/admin?section=keluarga",
    judul: str = "Simpan akses sekarang",
    catatan: str = "Sandi ini hanya ditampilkan pada respons ini dan tidak dapat dibaca ulang.",
    label: str = "Sandi baru",
) -> str:
    return (
        '<section class="admin-kartu admin-catatan"><h2>%s</h2>'
        '<p>%s</p>'
        '<dl class="admin-rincian"><dt>Alias</dt><dd>%s</dd>'
        '<dt>%s</dt><dd><input type="password" readonly value="%s" aria-label="%s"></dd></dl>'
        '<p><a class="admin-tautan" href="%s">Selesai</a></p></section>'
        % (_e(judul), _e(catatan), _e(alias), _e(label), _e(sandi), _e(label), _e(kembali))
    )

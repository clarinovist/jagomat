"""Render Panel Guru v2: tabel Murid Private (filter kelas/status, paginasi) & profil murid 5 tab (Fase 3).

Murni render, tanpa I/O. Semua warna/spasi dari `design_tokens as T`. Semua nilai di-escape.
Data murid mengikuti K3 (tanpa sekolah/kurikulum/lahir/bahasa, tanpa kontak orang tua), K7 ("Belum ada data"
sebelum ada tugas), K10 (urutan belajar baca-saja), dan K11 (marker `data-tabel-murid-v2` untuk filter instan).
"""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import design_tokens as T
import guru_murid_pages as mp
import guru_panel_pages as pp
import serah_terima_format as sf
import serah_terima_tampil as stv
from teacher_shell import _halaman_stitch

RUTE = "/guru/murid"
TAB_SAH = ("ringkasan", "profil", "hadir", "riwayat", "tugas")
LABEL_TAB = (
    ("ringkasan", "Ringkasan"),
    ("profil", "Profil"),
    ("hadir", "Kehadiran"),
    ("riwayat", "Riwayat belajar"),
    ("tugas", "Tugas & nilai"),
)
LABEL_STATUS_MURID = {
    "aktif": "Aktif",
    "hampir_selesai": "Hampir selesai",
    "baru_pindahan": "Baru·pindahan",
    "jeda": "Jeda",
}
PER_HALAMAN_SAH = (10, 25, 50)

GAYA_V2 = f"""<style>
.mv2-baris {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: {T.SP_3}; }}
.mv2-chip-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.mv2-chip {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3};
  border-radius: {T.RADIUS_PIL}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU};
  color: {T.TEKS_JUDUL}; text-decoration: none; font-weight: 600; font-size: {T.UKURAN_TEKS_LABEL}; }}
.mv2-chip[aria-current="true"] {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.mv2-serah dl {{ display: grid; grid-template-columns: auto 1fr; gap: 6px 14px; margin: 0; }}
.mv2-serah dt {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.mv2-serah dd {{ margin: 0; }}
.mv2-tabel-wrap {{ overflow-x: auto; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; }}
.mv2-tabel {{ width: 100%; border-collapse: collapse; font-size: {T.UKURAN_TEKS_LABEL}; }}
.mv2-tabel th, .mv2-tabel td {{ text-align: left; padding: {T.SP_3}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  vertical-align: middle; }}
.mv2-tabel thead th {{ color: {T.TEKS_SUBTLE}; font-weight: 700; }}
.mv2-tabel tbody tr:last-child td {{ border-bottom: 0; }}
.mv2-tab {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  padding-bottom: {T.SP_2}; }}
.mv2-tab a {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; text-decoration: none;
  color: {T.TEKS_JUDUL}; font-weight: 700; }}
.mv2-tab a[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.mv2-dl {{ display: grid; grid-template-columns: auto minmax(0, 1fr); gap: {T.SP_2} {T.SP_4}; margin: 0; }}
.mv2-dl dt {{ color: {T.TEKS_SUBTLE}; font-weight: 600; }}
.mv2-dl dd {{ margin: 0; }}
.mv2-pil-jeda {{ background: {T.LATAR_GALAT}; color: {T.AKSEN_KORAL_TUA}; }}
.mv2-pil-baru {{ background: {T.ANAK_INFO_LATAR}; color: {T.ANAK_INFO_TEKS}; }}
.mv2-pil-hampir {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _url_daftar(kelas: str, status: str, per: int, hal: int) -> str:
    bagian = []
    if kelas:
        bagian.append("kelas=%s" % html.escape(kelas))
    if status:
        bagian.append("status=%s" % html.escape(status))
    if per != 10:
        bagian.append("per=%d" % per)
    if hal > 1:
        bagian.append("hal=%d" % hal)
    return RUTE + ("?" + "&".join(bagian) if bagian else "")


def _pil_status(status: str) -> str:
    kelas = {
        "aktif": "mg-pil mg-pil-aktif",
        "hampir_selesai": "mg-pil mv2-pil-hampir",
        "baru_pindahan": "mg-pil mv2-pil-baru",
        "jeda": "mg-pil mv2-pil-jeda",
    }.get(status, "mg-pil")
    return '<span class="%s">%s</span>' % (kelas, _e(LABEL_STATUS_MURID.get(status, status)))


def halaman_daftar_v2(ident, semua_murid: Sequence[Mapping], *, kelas_aktif: str = "",
                      status_aktif: str = "", per: int = 10, hal: int = 1, menu_html: str = "") -> bytes:
    """Tabel Murid Private v2 dengan filter kelas/status, paginasi 10/25/50, dan enhancement K11."""
    if per not in PER_HALAMAN_SAH:
        per = 10
    kelas_unik = sorted({m["kelas"] for m in semua_murid if m["kelas"] and m["kelas"] != "–"})
    tersaring = [
        m for m in semua_murid
        if (not kelas_aktif or m["kelas"] == kelas_aktif)
        and (not status_aktif or m["status"] == status_aktif)
    ]
    total = len(tersaring)
    maks_hal = max(1, -(-total // per))
    hal = min(max(1, hal), maks_hal)
    potong = tersaring[(hal - 1) * per: hal * per]

    chip_status = "".join(
        '<a class="mv2-chip" data-filter-murid="status" data-filter-nilai="%s" href="%s"%s>%s</a>'
        % (_e(kode), _e(_url_daftar(kelas_aktif, kode, per, 1)),
           ' aria-current="true"' if status_aktif == kode else "", _e(label))
        for kode, label in (("", "Semua status"), ("aktif", "Aktif"), ("hampir_selesai", "Hampir selesai"),
                            ("baru_pindahan", "Baru·pindahan"), ("jeda", "Jeda"))
    )
    chip_kelas = "".join(
        '<a class="mv2-chip" data-filter-murid="kelas" data-filter-nilai="%s" href="%s"%s>%s</a>'
        % (_e(k), _e(_url_daftar(k, status_aktif, per, 1)),
           ' aria-current="true"' if kelas_aktif == k else "", _e(k if k else "Semua kelas"))
        for k in [""] + kelas_unik
    )
    baris_html = "".join(
        '<tr data-kelas="%s" data-status="%s">'
        '<td>%s</td>'
        '<td><a class="mg-tautan" href="%s/%s">%s</a></td>'
        '<td>%s</td><td>%s</td><td>%d dari %d &middot; Paket ke-%d</td>'
        '<td>%s</td><td>%s</td><td>%s</td></tr>'
        % (
            _e(m["kelas"]), _e(m["status"]),
            _e(m["kode"]),
            RUTE, _e(m["order_id"]), _e(m["nama"]),
            _e(m["kelas"]), _e(m["jadwal"]),
            int(m["sesi_selesai"]), int(m["sesi_total"]), int(m["paket_ke"]),
            _e(mp._pendek(m["sesi_berikutnya"])) if m.get("sesi_berikutnya") else "–",
            ("%d%%" % int(m["progress_fokus"])) if m.get("progress_fokus") is not None else "Belum ada data",
            _pil_status(m["status"]),
        )
        for m in potong
    ) or '<tr><td colspan="8" class="mg-meta">Belum ada murid yang cocok.</td></tr>'

    per_tautan = " ".join(
        '<a class="mv2-chip" href="%s"%s>%d</a>'
        % (_e(_url_daftar(kelas_aktif, status_aktif, n, 1)), ' aria-current="true"' if per == n else "", n)
        for n in PER_HALAMAN_SAH
    )
    hal_nav = ""
    if maks_hal > 1:
        tautan_h = []
        if hal > 1:
            tautan_h.append('<a class="mv2-chip" href="%s">&lsaquo; Sebelumnya</a>'
                            % _e(_url_daftar(kelas_aktif, status_aktif, per, hal - 1)))
        tautan_h.append('<span class="mg-meta">Halaman %d dari %d</span>' % (hal, maks_hal))
        if hal < maks_hal:
            tautan_h.append('<a class="mv2-chip" href="%s">Berikutnya &rsaquo;</a>'
                            % _e(_url_daftar(kelas_aktif, status_aktif, per, hal + 1)))
        hal_nav = '<div class="mv2-chip-baris">%s</div>' % "".join(tautan_h)

    isi = (
        '<header class="mv2-baris"><div><h1>Murid Private</h1>'
        '<p class="mg-meta" data-hitung-murid-v2>%d murid ditampilkan</p></div>'
        '<div class="mv2-chip-baris"><span class="mg-meta">Per halaman:</span>%s</div></header>'
        '<div class="mv2-chip-baris">%s</div>'
        '<div class="mv2-chip-baris">%s</div>'
        '<div class="mv2-tabel-wrap"><table class="mv2-tabel" data-tabel-murid-v2 '
        'data-aktif-kelas="%s" data-aktif-status="%s">'
        '<thead><tr><th>Kode</th><th>Nama</th><th>Kelas</th><th>Jadwal rutin</th>'
        '<th>Sesi paket</th><th>Sesi berikutnya</th><th>Progress fokus</th><th>Status</th></tr></thead>'
        '<tbody>%s</tbody></table></div>%s'
        % (len(potong), per_tautan, chip_status, chip_kelas,
           _e(kelas_aktif), _e(status_aktif), baris_html, hal_nav)
    )
    badan = '<main class="mg-st">%s</main>' % isi
    if menu_html:
        badan = '<div class="pg-tata">%s%s</div>' % (menu_html, badan)
    return _halaman_stitch("Murid Private", mp.GAYA + mp.GAYA_PANEL + GAYA_V2 + badan,
                           ident=ident, kelas_bungkus=mp.KELAS_BUNGKUS, privat=True)


def _isi_ringkasan_mg(teks: str) -> str:
    bagian = sf.urai(teks)
    if bagian:
        return '<div class="mv2-serah">%s</div>' % stv.dl_bagian(bagian)
    return '<pre style="white-space:pre-wrap;font-family:inherit;margin:0">%s</pre>' % _e(teks)


def _kartu_serah_terima(st: Optional[Mapping], token_serah: str) -> str:
    if not st:
        return ""
    tombol = ""
    if not st.get("dibaca_pada") and token_serah:
        tombol = (
            '<form method="post" action="/guru/serah-terima/baca" style="margin-top:8px">'
            '<input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="id" value="%d">'
            '<button class="mg-tombol" type="submit">Tandai sudah dibaca</button></form>'
            % (_e(token_serah), int(st["id"]))
        )
    elif st.get("dibaca_pada"):
        tombol = '<p class="mg-meta">Sudah dibaca.</p>'
    return (
        '<section class="mg-kartu"><h2>Ringkasan serah terima</h2>'
        '<p class="mg-meta">%s</p>%s<p class="mg-meta">%s</p>%s</section>'
        % (_e(stv.label_terbit(st.get("diterbitkan_pada"))), _isi_ringkasan_mg(st["ringkasan_teks"]),
           stv.ISI_CATATAN_KUNCI, tombol)
    )


def _tab_ringkasan(p: Mapping, laporan_aktif: bool, tautan_ortu: str, token_serah: str = "") -> str:
    penguasaan = p.get("penguasaan_topik")
    if not penguasaan:
        kartu_topik = ('<section class="mg-kartu"><h2>Penguasaan per topik</h2>'
                       '<p class="mg-meta">Belum ada data tugas untuk dibandingkan dengan cek awal.</p></section>')
    else:
        baris = "".join(
            '<li><span>%s</span><meter min="0" max="100" value="%d"></meter>'
            '<span class="mg-meta">%d%% (%d/%d)</span></li>'
            % (_e(item["topik"]), int(item["persen"]), int(item["persen"]), int(item["benar"]), int(item["total"]))
            for item in penguasaan
        )
        kartu_topik = '<section class="mg-kartu"><h2>Penguasaan per topik</h2><ul class="mg-meter">%s</ul></section>' % baris

    kuat_blok = ""
    if p.get("peta") and (p["peta"].get("kuat") or p["peta"].get("urutan")):
        kuat = ", ".join(p["peta"].get("kuat") or []) or "Belum ada"
        perlu = ", ".join(p["peta"].get("urutan") or []) or "Belum ada"
        kuat_blok = ('<section class="mg-kartu"><h2>Dikuasai &amp; perlu ditingkatkan</h2>'
                     '<p><strong>Dikuasai:</strong> %s</p>'
                     '<p><strong>Perlu ditingkatkan:</strong> %s</p></section>' % (_e(kuat), _e(perlu)))

    kiri = _kartu_serah_terima(p.get("serah_terima"), token_serah) + mp._bagian_peta(p["peta"], p["order_id"], laporan_aktif) + kartu_topik + kuat_blok
    kanan = mp._bagian_urutan(p["peta"]) + mp._bagian_harian(p["harian"])
    return ('<div class="mg-dua mg-dua-kolom"><div class="mg-kolom">%s</div><div class="mg-kolom">%s</div></div>'
            % (kiri, kanan)) + mp._bagian_tautan_ortu(tautan_ortu)


def _tab_profil(p: Mapping) -> str:
    paket = mp.NAMA_PAKET.get(p["paket"], p["paket"]) + (" (%s)" % p["kelompok"] if p.get("kelompok") else "")
    data_kartu = (
        '<section class="mg-kartu"><h2>Data murid</h2>'
        '<dl class="mv2-dl">'
        '<dt>Nama</dt><dd>%s</dd>'
        '<dt>Kode murid</dt><dd>%s</dd>'
        '<dt>Kelas</dt><dd>%s</dd>'
        '<dt>Program aktif</dt><dd>%s</dd>'
        '</dl></section>'
        % (_e(p["nama"]), _e(p.get("kode") or "Belum ada kode"), _e(p.get("kelas") or "Belum diisi"), _e(paket))
    )
    riwayat = p.get("riwayat_program") or []
    if not riwayat:
        prog_isi = '<p class="mg-meta">Belum ada riwayat program.</p>'
    else:
        baris = "".join(
            '<li><strong>%s</strong> &middot; Mulai %s%s</li>'
            % (_e(mp.NAMA_PAKET.get(r["paket"], r["paket"])), _e(pp.tanggal_pendek(r["dibuat"][:19])),
               (" · Berakhir %s" % _e(pp.tanggal_pendek(r["berakhir"][:19]))) if r.get("berakhir") else "")
            for r in riwayat
        )
        prog_isi = '<ul class="mg-daftar">%s</ul>' % baris
    return data_kartu + '<section class="mg-kartu"><h2>Riwayat program</h2>%s</section>' % prog_isi


def _tab_hadir(p: Mapping) -> str:
    sesi = p.get("sesi_hadir") or []
    if not sesi:
        return '<section class="mg-kartu"><h2>Kehadiran</h2><p class="mg-meta">Belum ada pertemuan.</p></section>'
    sudah = sum(1 for s in sesi if s["sudah_mulai"] and not s["dibatalkan"])
    hadir = sum(1 for s in sesi if s["sudah_mulai"] and not s["dibatalkan"] and s["status_hadir"] == "hadir")
    persen = ("%d%% (%d dari %d sesi)" % (round(100 * hadir / sudah), hadir, sudah)) if sudah else "–"
    baris = "".join(
        '<tr><td>Pertemuan %d</td><td>%s</td><td>%s</td><td>%s</td></tr>'
        % (
            int(s["ke"]),
            _e(mp._pendek(s["mulai"])),
            _e("Dibatalkan" if s["dibatalkan"] else ("Jadwal ulang" if s["jadwal_ulang"]
               else ("Tidak hadir (Tanpa kabar)" if s["sudah_mulai"] and s["status_hadir"] in ("absen", "tidak_hadir")
                     else (mp.LABEL_HADIR.get(s["status_hadir"], "Belum dicatat") if s["sudah_mulai"] else "Belum mulai")))),
            _e(s["guru_pelaksana"]),
        )
        for s in sesi
    )
    return (
        '<section class="mg-kartu"><div class="mg-kepala-kartu"><h2>Kehadiran &amp; guru pelaksana</h2>'
        '<span class="mg-meta">Kehadiran paket: %s</span></div>'
        '<div class="mv2-tabel-wrap"><table class="mv2-tabel">'
        '<thead><tr><th>Pertemuan</th><th>Waktu</th><th>Status</th><th>Guru pelaksana</th></tr></thead>'
        '<tbody>%s</tbody></table></div></section>' % (_e(persen), baris)
    )


def _tab_riwayat(p: Mapping) -> str:
    sesi = [s for s in (p.get("sesi_hadir") or []) if s["sudah_mulai"]]
    if not sesi:
        return '<section class="mg-kartu"><h2>Riwayat belajar</h2><p class="mg-meta">Belum ada sesi yang berlangsung.</p></section>'
    baris = "".join(
        '<li><strong>Pertemuan %d</strong> (%s) &middot; Topik: %s &middot; Laporan: %s%s%s</li>'
        % (
            int(s["ke"]), _e(mp._pendek(s["mulai"])),
            _e(s.get("topik") or "Belum dicatat"),
            _e(s["status_laporan"]),
            (" — Materi: %s" % _e(", ".join(s["materi"]))) if s.get("materi") else "",
            (' <a class="mg-tautan" href="%s">Isi laporan</a>' % _e(s["pertemuan_href"]))
            if s.get("pertemuan_href") else "",
        )
        for s in sesi
    )
    return '<section class="mg-kartu"><h2>Riwayat belajar</h2><ul class="mg-daftar">%s</ul></section>' % baris


def _tab_tugas(p: Mapping) -> str:
    return mp._bagian_tugas(p["tugas"], p.get("diperiksa", frozenset()))


def halaman_profil_v2(ident, p: Mapping, tab: str, menu_html: str = "", *, laporan_aktif: bool = False,
                      tautan_ortu: str = "", token_serah: str = "") -> bytes:
    """Profil murid v2 dengan 5 tab server-side."""
    if tab not in TAB_SAH:
        tab = "ringkasan"
    nav = '<nav class="mv2-tab" aria-label="Tab profil murid">%s</nav>' % "".join(
        '<a href="%s/%s?tab=%s"%s>%s</a>' % (
            RUTE, _e(p["order_id"]), kode, ' aria-current="page"' if tab == kode else "", _e(label),
        )
        for kode, label in LABEL_TAB
    )
    if tab == "profil":
        konten = _tab_profil(p)
    elif tab == "hadir":
        konten = _tab_hadir(p)
    elif tab == "riwayat":
        konten = _tab_riwayat(p)
    elif tab == "tugas":
        konten = _tab_tugas(p)
    else:
        konten = _tab_ringkasan(p, laporan_aktif, tautan_ortu, token_serah=token_serah)

    import guru_tugas_aturan as tugas_aturan
    beri_tugas = (
        '<p><a class="mg-tombol mg-tombol-garis" href="/guru/tugas-penilaian?tab=buat&amp;untuk=privat:%s">'
        'Beri tugas</a></p>' % _e(p["order_id"])
        if tugas_aturan.guru_tugas_aktif() else ""
    )
    isi = (
        mp._kepala(p) + beri_tugas + nav + konten
        + '<p><a class="mg-tautan" href="%s">Semua murid Private</a></p>' % RUTE
    )
    badan = '<main class="mg-st">%s</main>' % isi
    if menu_html:
        badan = '<div class="pg-tata">%s%s</div>' % (menu_html, badan)
    return _halaman_stitch(p["nama"], mp.GAYA + mp.GAYA_PANEL + GAYA_V2 + badan,
                           ident=ident, kelas_bungkus=mp.KELAS_BUNGKUS, privat=True)

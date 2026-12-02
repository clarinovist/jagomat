"""Hub Tugas & Penilaian v2: GET `/guru/tugas-penilaian` (3 tab) dan POST `/guru/tugas-penilaian/buat` (K1 minimal).

Rute lama `/guru/tugas` dan `/guru/tugas/<order_id>` tetap hidup identik.
Kepemilikan ketat: target `untuk` (`privat:<order_id>` atau `kelompok:<kelompok_id>`) diperiksa milik guru
SEBELUM token; bukan milik guru = 404 byte-identik tanpa membuat sesi atau baris tugas.
Jumlah soal hanya boleh 5, 8, atau 10 (`JUMLAH_SOAL_SAH`); nilai lain ditolak 400.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
import urllib.parse
from contextlib import closing
from datetime import date
from typing import Dict, List, Optional, Tuple

import admin_store
import admin_store_core
import design_tokens as T
import form_token
import guru_jadwal_baca as jb
import guru_jadwal_http as jadwal_http
import guru_panel_pages as panel_pages
import guru_periksa_baca as periksa_baca
import guru_periksa_dasar as periksa_dasar
import guru_pertemuan_aturan as pertemuan
import guru_tugas_aturan as aturan
import guru_tugas_baca as tb
import guru_tugas_buat as gtb
import guru_tugas_dasar as dasar
import guru_tugas_http as gth
import guru_tugas_kesulitan as gtk
import jadwal_store as js
import kontak_http
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan
from teacher_shell import _halaman_stitch

_log = logging.getLogger(__name__)
RUTE = "/guru/tugas-penilaian"
RUTE_BUAT = "/guru/tugas-penilaian/buat"
DOMAIN_TOKEN = b"guru-tugas-hub-v1:"
AKSI_TOKEN = "buat_tugas"
TAB_SAH = ("perlu", "semua", "buat")
STATUS_FILTER_SAH = ("semua", "dikirim", "dikerjakan", "dikumpulkan", "dinilai", "terlambat")
LABEL_STATUS_TUGAS = {
    "dinilai": "Sudah dinilai",
    "dikumpulkan": "Dikumpulkan",
    "terlambat": "Terlambat",
    "dikerjakan": "Sedang dikerjakan",
    "dikirim": "Dikirim",
}
JUMLAH_SOAL_SAH = frozenset({5, 8, 10})
POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")
POLA_KELOMPOK = re.compile(r"klp_[0-9a-f]{32}")
KUNCI_FORM = frozenset({"token", "untuk", "topik", "jumlah", "tenggat"})
KUNCI_FORM_V2 = KUNCI_FORM | frozenset({"kesulitan"})
TEKS_KESULITAN_TAK_SAH = "Pilih tingkat kesulitan Mudah, Sedang, atau Sulit."
TEKS_KESULITAN_TIDAK_TERSEDIA = "Tingkat kesulitan ini tidak tersedia untuk kelas anak."

GAYA = f"""<style>
.tp-tata {{ display: grid; gap: {T.SP_4}; align-content: start; min-width: 0; }}
.tp-tab {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; padding-bottom: {T.SP_2}; }}
.tp-tab a {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; text-decoration: none; color: {T.TEKS_JUDUL}; font-weight: 700; }}
.tp-tab a[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.tp-chip-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.tp-chip {{ padding: {T.SP_1} {T.SP_3}; border-radius: {T.RADIUS_PIL}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  text-decoration: none; color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 600; background: {T.LATAR_KARTU}; }}
.tp-chip[aria-current="true"] {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.tp-tabel-wrap {{ overflow-x: auto; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.tp-tabel {{ width: 100%; border-collapse: collapse; font-size: {T.UKURAN_TEKS_LABEL}; }}
.tp-tabel th, .tp-tabel td {{ text-align: left; padding: {T.SP_3}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; }}
.tp-form {{ display: grid; gap: {T.SP_3}; max-width: 32rem; }}
.tp-form label {{ display: grid; gap: {T.SP_1}; font-weight: 600; }}
.tp-form select, .tp-form input {{ padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.BORDER_INTERAKTIF}; border-radius: {T.RADIUS_KECIL}; font: inherit; }}
.tp-radio-baris {{ display: flex; gap: {T.SP_3}; }}
.tp-dua {{ display: grid; gap: {T.SP_4}; align-items: start; }}
@media (min-width: 64rem) {{ .tp-dua {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.tp-av {{ width: 2rem; height: 2rem; border-radius: 50%; display: grid; place-items: center;
  background: {T.ANAK_HEADER_AVATAR_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 .85rem {T.FONT_HEADLINE}; flex: none; }}
.tp-av-amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _v2_hidup() -> bool:
    import guru_panel_http
    return aturan.guru_tugas_aktif() and guru_panel_http.v2_aktif()


def _kirim_tolak(penangan, kode: int, judul: str, teks: str) -> None:
    isi = halaman_pesan(judul, f"<h1>{_e(judul)}</h1><p>{_e(teks)}</p>")
    penangan._kirim_privat(isi, kode)


def _dijawab_per_sesi(sesi_ids: List[int]) -> Dict[int, int]:
    if not sesi_ids:
        return {}
    tanda = ",".join("?" * len(sesi_ids))
    with jadwal_http._buka_belajar_baca() as kon:
        rows = kon.execute(
            f"SELECT ss.sesi_id, COUNT(j.id) FROM sesi_soal ss JOIN jawaban j ON j.sesi_soal_id=ss.id "
            f"WHERE ss.sesi_id IN ({tanda}) GROUP BY ss.sesi_id",
            tuple(sesi_ids),
        ).fetchall()
    return {int(r[0]): int(r[1]) for r in rows}


def _status_tugas(t: dict, skor_info: dict, sudah_periksa: set, dijawab: int, hari_ini: date) -> str:
    if skor_info.get("selesai"):
        return "dinilai" if t["sesi_id"] in sudah_periksa else "dikumpulkan"
    if t.get("tenggat") and aturan.status_tenggat(t["tenggat"], hari_ini) == aturan.TENGGAT_LEWAT:
        return "terlambat"
    if dijawab > 0:
        return "dikerjakan"
    return "dikirim"


def _level_sesi_banyak(sesi_ids: List[int]) -> Dict[int, str]:
    """`{sesi_id: level}` dari latihan.db mode ro. Baca saja."""
    if not sesi_ids:
        return {}
    tanda = ",".join("?" * len(sesi_ids))
    with jadwal_http._buka_belajar_baca() as kon:
        rows = kon.execute(f"SELECT id, level FROM sesi WHERE id IN ({tanda})", tuple(sesi_ids)).fetchall()
    return {int(r[0]): r[1] for r in rows}


def _tingkat_siswa_banyak(siswa_ids: List[int]) -> Dict[int, str]:
    """`{siswa_id: tingkat}` dari latihan.db mode ro. Baca saja."""
    if not siswa_ids:
        return {}
    tanda = ",".join("?" * len(siswa_ids))
    with jadwal_http._buka_belajar_baca() as kon:
        rows = kon.execute(f"SELECT id, tingkat FROM siswa WHERE id IN ({tanda})", tuple(siswa_ids)).fetchall()
    return {int(r[0]): r[1] for r in rows}


def _label_kesulitan(valid: List[dict]) -> Dict[int, Optional[str]]:
    """`{sesi_id: label relatif}` untuk tabel. Galat baca = tanpa label; tabel tetap tampil."""
    try:
        levels = _level_sesi_banyak([t["sesi_id"] for t in valid])
        tingkats = _tingkat_siswa_banyak([t["siswa_id"] for t in valid])
    except (sqlite3.Error, OSError) as galat:
        _log.warning("label kesulitan tugas tidak terbaca: %s", type(galat).__name__)
        return {}
    return {t["sesi_id"]: gtk.label_relatif(levels.get(t["sesi_id"]), tingkats.get(t["siswa_id"])) for t in valid}


def _muat_semua_tugas(guru_id: str, kini: str) -> List[dict]:
    hari_ini = gth.hari_ini_wib(kini)
    try:
        milik = periksa_baca._tugas_guru_tertaut(guru_id, kini)
        if not milik:
            return []
        skor = gtb.skor_sesi(milik)
        valid = [t for t in milik if t["sesi_id"] in skor]
        sesi_ids = [t["sesi_id"] for t in valid]
        sudah = periksa_dasar.sudah_selesai_bulk(sesi_ids)
        dijawab = _dijawab_per_sesi(sesi_ids)
        nama = jadwal_http._nama_anak(t["siswa_id"] for t in valid)
    except Exception as galat:  # noqa: BLE001
        _log.warning("tugas-penilaian tidak terbaca: %s", type(galat).__name__)
        return []

    kesulitan = _label_kesulitan(valid)
    hasil = []
    for t in valid:
        info = skor[t["sesi_id"]]
        st = _status_tugas(t, info, sudah, dijawab.get(t["sesi_id"], 0), hari_ini)
        hasil.append({
            "sesi_id": t["sesi_id"],
            "nama": nama.get(t["siswa_id"], jb.PLACEHOLDER_NAMA),
            "topik": pertemuan.label_topik(t["topik"]),
            "tenggat": t.get("tenggat") or "–",
            "status": st,
            "selesai": bool(info["selesai"]),
            "benar": info["benar"],
            "total": info["total"],
            "kesulitan": kesulitan.get(t["sesi_id"]),
        })
    return hasil


def _opsi_untuk_rinci(guru_id: str, kini: str) -> List[dict]:
    """Target milik guru: {kode, label, siswa_id (Private) atau None (kelompok)}."""
    opsi = []
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            tertaut = [b for b in tb.daftar_tertaut(kon, guru_id, kini) if b["kelompok_id"] is None]
            nama_map = jadwal_http._nama_anak(b["siswa_id"] for b in tertaut)
            for b in tertaut:
                if gtb.anak_aktif(gtb.akun_order(kon, b["order_id"]), b["siswa_id"]):
                    opsi.append({"kode": "privat:" + b["order_id"], "siswa_id": int(b["siswa_id"]),
                                 "label": "Private: " + nama_map.get(b["siswa_id"], jb.PLACEHOLDER_NAMA)})
            for k in jb.daftar_kelas(kon, guru_id, kini):
                if k["terisi"] > 0:
                    opsi.append({"kode": "kelompok:" + k["id"], "siswa_id": None, "label": "Mini Class: " + k["nama"]})
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError):
        pass
    return opsi


def _opsi_untuk(guru_id: str, kini: str) -> List[Tuple[str, str]]:
    """Pasangan (kode_target, label) untuk murid Private dan kelompok Mini milik guru."""
    return [(o["kode"], o["label"]) for o in _opsi_untuk_rinci(guru_id, kini)]


def _dengan_kelas(opsi: List[dict]) -> List[dict]:
    """Tambahkan label kelas sekolah (tampilan saja) untuk form v2; galat baca = "–"."""
    import guru_murid_baca
    import guru_murid_profil
    import guru_tugas_buat_v2 as buat_v2
    kelas = {}
    try:
        with closing(guru_murid_baca._belajar_ro()) as kon:
            for o in opsi:
                if o["siswa_id"] is not None:
                    kelas[o["kode"]] = guru_murid_profil.kelas_sekolah(kon, o["siswa_id"]) or "–"
    except (sqlite3.Error, OSError) as galat:
        _log.warning("buat tugas v2: kelas tidak terbaca: %s", type(galat).__name__)
    return [{**o, "kelas": buat_v2.KELAS_KELOMPOK if o["siswa_id"] is None else kelas.get(o["kode"], "–")}
            for o in opsi]


def _render_tab_buat_v2(principal, penangan, kini: str, untuk_terpilih: str = "") -> str:
    import guru_tugas_buat_v2 as buat_v2
    opsi = _opsi_untuk_rinci(principal.id_akun, kini)
    token = form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=AKSI_TOKEN) if opsi else ""
    return buat_v2.form(aksi=RUTE_BUAT, token=token, opsi=_dengan_kelas(opsi), topik=aturan.daftar_topik_tugas(),
                        terpilih=untuk_terpilih, tanggal_min=gth.hari_ini_wib(kini).isoformat())


def _render_tab_perlu(guru_id: str, kini: str, semua: List[dict]) -> str:
    try:
        antre = periksa_baca.antrean(guru_id, kini)
    except Exception:  # noqa: BLE001
        antre = []
    if not antre:
        isi_antre = '<p class="pg-meta">Belum ada tugas yang selesai dan menunggu diperiksa.</p>'
    else:
        baris = "".join(
            '<li><span class="tp-av" aria-hidden="true">%s</span>'
            '<div><strong>%s</strong><span class="pg-meta">%s &middot; Pertemuan %s &middot; %s/%s benar</span></div>'
            '<a class="pg-lnk" href="/guru/periksa/%d">Periksa</a></li>'
            % (_e((a["nama"] or "?")[:1]), _e(a["nama"]), _e(a["jenis"]), _e(a["pertemuan_ke"]),
               _e(a["benar"]), _e(a["total"]), int(a["sesi_id"]))
            for a in antre
        )
        isi_antre = '<ul class="pg-perlu">%s</ul>' % baris

    belum = [t for t in semua if not t["selesai"]]
    if not belum:
        isi_belum = '<p class="pg-meta">Semua tugas sudah dikumpulkan.</p>'
    else:
        baris_b = "".join(
            '<li><span class="tp-av tp-av-amber" aria-hidden="true">%s</span>'
            '<div><strong>%s</strong><span class="pg-meta">%s &middot; Tenggat %s</span></div>'
            '<span class="pg-pil">%s</span></li>'
            % (_e((b["nama"] or "?")[:1]), _e(b["nama"]), _e(b["topik"]), _e(b["tenggat"]),
               _e(LABEL_STATUS_TUGAS[b["status"]]))
            for b in belum
        )
        isi_belum = '<ul class="pg-perlu">%s</ul>' % baris_b

    return (
        '<div class="tp-dua">'
        '<section class="pg-bagian"><h2>Perlu diperiksa</h2>%s</section>'
        '<section class="pg-bagian"><h2>Belum mengumpulkan</h2>%s</section>'
        '</div>' % (isi_antre, isi_belum)
    )


def _render_tab_semua(semua: List[dict], saring: str) -> str:
    if saring not in STATUS_FILTER_SAH:
        saring = "semua"
    chips = "".join(
        '<a class="tp-chip" href="%s?tab=semua&status=%s"%s>%s</a>'
        % (RUTE, k, ' aria-current="true"' if saring == k else "", _e(lbl))
        for k, lbl in (("semua", "Semua"), ("dikirim", "Dikirim"), ("dikerjakan", "Sedang dikerjakan"),
                       ("dikumpulkan", "Dikumpulkan"), ("dinilai", "Sudah dinilai"), ("terlambat", "Terlambat"))
    )
    tersaring = [t for t in semua if saring == "semua" or t["status"] == saring]
    baris = "".join(
        '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
        % (
            _e(t["nama"]), _e(t["topik"]), _e(t["tenggat"]),
            ("%s/%s" % (t["benar"], t["total"])) if t["selesai"] else "–",
            ('<a class="pg-lnk" href="/guru/periksa/%d">%s</a>' % (int(t["sesi_id"]), _e(LABEL_STATUS_TUGAS[t["status"]])))
            if t["selesai"] else _e(LABEL_STATUS_TUGAS[t["status"]]),
        )
        for t in tersaring
    ) or '<tr><td colspan="5" class="pg-meta">Belum ada tugas pada status ini.</td></tr>'
    return (
        '<div class="tp-chip-baris">%s</div>'
        '<div class="tp-tabel-wrap"><table class="tp-tabel">'
        '<thead><tr><th>Murid</th><th>Topik</th><th>Tenggat</th><th>Skor</th><th>Status</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % (chips, baris)
    )


def _render_tab_buat(principal, penangan, kini: str, untuk_terpilih: str = "") -> str:
    opsi_u = _opsi_untuk(principal.id_akun, kini)
    if not opsi_u:
        return '<section class="pg-bagian"><h2>Buat tugas</h2><p class="pg-meta">Belum ada murid atau kelompok aktif.</p></section>'
    token = form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=AKSI_TOKEN)
    hari_ini = gth.hari_ini_wib(kini)
    topik_opsi = aturan.daftar_topik_tugas()
    opt_u = "".join('<option value="%s"%s>%s</option>' % (
        _e(k), " selected" if k == untuk_terpilih else "", _e(lbl)
    ) for k, lbl in opsi_u)
    opt_t = "".join('<option value="%s">%s</option>' % (_e(k), _e(lbl)) for k, lbl in topik_opsi)
    jumlah_radio = "".join(
        '<label><input type="radio" name="jumlah" value="%d"%s required> %d soal</label>'
        % (n, " checked" if n == 8 else "", n)
        for n in (5, 8, 10)
    )
    return (
        '<section class="pg-bagian"><h2>Buat tugas</h2>'
        '<p class="pg-meta">Pengingat tenggat disiapkan melalui antrean WhatsApp admin.</p>'
        '<form class="tp-form" method="post" action="%s">'
        '<input type="hidden" name="token" value="%s">'
        '<label>Untuk<select name="untuk" required>%s</select></label>'
        '<label>Topik<select name="topik" required>%s</select></label>'
        '<div><strong>Jumlah soal</strong><div class="tp-radio-baris">%s</div></div>'
        '<label>Tenggat (opsional)<input type="date" name="tenggat" min="%s"></label>'
        '<button class="pg-tombol" type="submit">Kirim tugas</button></form></section>'
        % (RUTE_BUAT, _e(token), opt_u, opt_t, jumlah_radio, _e(hari_ini.isoformat()))
    )


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _v2_hidup():
        lembaga_http._tidak_ada(penangan)
        return True
    params = urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query)
    tab = (params.get("tab") or ["perlu"])[0]
    if tab not in TAB_SAH:
        tab = "perlu"
    saring = (params.get("status") or ["semua"])[0]
    pesan = "Tugas berhasil dibuat." if (params.get("pesan") or [""])[0] == "dibuat" else ""
    kini = jadwal_http._kini()
    semua = _muat_semua_tugas(principal.id_akun, kini)

    if tab == "semua":
        isi_tab = _render_tab_semua(semua, saring)
    elif tab == "buat":
        isi_tab = _render_tab_buat(principal, penangan, kini, (params.get("untuk") or [""])[0])
    else:
        isi_tab = _render_tab_perlu(principal.id_akun, kini, semua)
    import guru_panel_http
    if guru_panel_http.v2_aktif():
        import guru_v2_pages
        try:
            antre = periksa_baca.antrean(principal.id_akun, kini)
        except Exception:  # noqa: BLE001 - antrean gagal baca = kosong
            antre = []
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_pages.tugas({
            "semua": semua, "tab": tab, "saring": saring, "antre": antre, "pesan": pesan,
            "form_html": (_render_tab_buat_v2(principal, penangan, kini, (params.get("untuk") or [""])[0])
                          if tab == "buat" else ""),
        }, menu=guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa, v2=True),
            nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or ""))
        return True

    nav = '<nav class="tp-tab" aria-label="Tab Tugas &amp; Penilaian">%s</nav>' % "".join(
        '<a href="%s?tab=%s"%s>%s</a>'
        % (RUTE, k, ' aria-current="page"' if tab == k else "", _e(lbl))
        for k, lbl in (("perlu", "Perlu diperiksa"), ("semua", "Semua tugas"), ("buat", "Buat tugas"))
    )
    banner = '<div class="st-banner-sukses" role="status"><span>%s</span></div>' % _e(pesan) if pesan else ""
    import guru_panel_http
    menu_html = guru_panel_http.menu_halaman(RUTE, principal)
    utama = (
        '<div class="pg-tata">%s<main class="pg-isi tp-tata" aria-labelledby="judul-tp">'
        '<header><h1 id="judul-tp">Tugas &amp; Penilaian</h1></header>%s%s%s</main></div>'
        % (menu_html, banner, nav, isi_tab)
    )
    penangan._kirim_privat(_halaman_stitch("Tugas & Penilaian", panel_pages.GAYA + GAYA + utama,
                                           ident=jadwal_http._ident(principal),
                                           kelas_bungkus=panel_pages.KELAS_BUNGKUS, privat=True))
    return True


def _target_siswa(guru_id: str, untuk: str, kini: str) -> Optional[List[int]]:
    """Daftar siswa_id milik `guru_id` dari target `untuk`; None bila bukan milik guru / tak sah."""
    if type(untuk) is not str:
        return None
    if untuk.startswith("privat:"):
        order_id = untuk[7:]
        if not POLA_ORDER.fullmatch(order_id):
            return None
        t = gtb.tertaut(guru_id, order_id, kini)
        return [int(t["siswa_id"])] if t else None
    if untuk.startswith("kelompok:"):
        kelompok_id = untuk[9:]
        if not POLA_KELOMPOK.fullmatch(kelompok_id):
            return None
        try:
            with js.buka(admin_store.BAWAAN) as kon:
                detail = jb.detail_kelas(kon, guru_id, kelompok_id, kini)
                if detail is None or not detail["anggota"]:
                    return None
                tertaut = gtb.siswa_tertaut(guru_id, kini)
                ids = [int(a["siswa_id"]) for a in detail["anggota"] if int(a["siswa_id"]) in tertaut]
                return ids or None
        except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError):
            return None
    return None


def _level_anak(tingkat: Optional[str], topik: str, kesulitan: str) -> Tuple[Optional[str], Optional[str]]:
    """(level, teks_tolak) untuk satu anak. `sedang` memakai jalur lama: level None, topik diperiksa pada kelas anak."""
    if kesulitan == gtk.BAWAAN:
        if not gtb.topik_untuk_tingkat(topik, tingkat):
            return None, gth.TEKS_TOPIK_TIDAK_SAH
        return None, None
    target = gtk.level_target(tingkat, kesulitan)
    if target is None:
        return None, TEKS_KESULITAN_TIDAK_TERSEDIA
    if not gtb.topik_untuk_tingkat(topik, target):
        return None, gth.TEKS_TOPIK_TIDAK_SAH
    return target, None


def _sasaran_buat(penangan, guru_id: str, siswa_ids: List[int], topik: str, kesulitan: str, tenggat,
                  kini: str) -> Optional[List[Tuple[int, Optional[str]]]]:
    """(siswa_id, level) tiap anak bila SEMUA lolos; None bila ada yang ditolak (respons sudah dikirim, tanpa efek)."""
    sasaran = []
    for sid in siswa_ids:
        try:
            level, teks = _level_anak(gtb.tingkat_anak(sid), topik, kesulitan)
            if teks is not None:
                _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, teks)
                return None
            gtb.cek_batas(guru_id, sid, topik, tenggat, kini, cek_duplikat=False)
        except gtb.GalatBuat as galat:
            gth._kirim_galat_buat(penangan, galat.kode)
            return None
        except gth.GALAT_BACA_TUGAS:
            _kirim_tolak(penangan, 503, gth.JUDUL_TOLAK, gth.TEKS_GALAT_BACA)
            return None
        sasaran.append((sid, level))
    return sasaran


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE_BUAT:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _v2_hidup():
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        gth._kirim_galat_laju(penangan, galat)
        return True
    data = kontak_http._baca_form(penangan)
    if data is None or set(data) not in (KUNCI_FORM, KUNCI_FORM_V2):
        penangan._tolak_isian()
        return True
    kini = jadwal_http._kini()
    siswa_ids = _target_siswa(principal.id_akun, data["untuk"], kini)
    if siswa_ids is None:
        lembaga_http._tidak_ada(penangan)
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                domain=DOMAIN_TOKEN, aksi=AKSI_TOKEN):
        penangan._tolak_isian(403)
        return True
    jumlah_teks = data["jumlah"].strip()
    if not jumlah_teks.isdigit() or int(jumlah_teks) not in JUMLAH_SOAL_SAH:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, "Pilih jumlah soal 5, 8, atau 10.")
        return True
    jumlah = int(jumlah_teks)
    kesulitan = data.get("kesulitan", gtk.BAWAAN)
    if kesulitan not in gtk.KODE_SAH:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, TEKS_KESULITAN_TAK_SAH)
        return True
    topik = data["topik"]
    try:
        if not aturan.topik_tugas_sah(topik):
            _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, gth.TEKS_TOPIK_TIDAK_SAH)
            return True
        tenggat = aturan.baca_tenggat(data["tenggat"], gth.hari_ini_wib(kini))
    except ValueError as galat:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, str(galat))
        return True

    sasaran = _sasaran_buat(penangan, principal.id_akun, siswa_ids, topik, kesulitan, tenggat, kini)
    if sasaran is None:
        return True

    for sid, level in sasaran:
        try:
            gtb.buat_sesi_dan_catat(principal.id_akun, sid, topik, tenggat, kini, jumlah_soal=jumlah, level=level)
        except gtb.GalatBuat as galat:
            gth._kirim_galat_buat(penangan, galat.kode)
            return True

    lembaga_http._alihkan(penangan, RUTE + "?tab=semua&pesan=dibuat")
    return True

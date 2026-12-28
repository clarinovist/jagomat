"""Hub Tugas & Penilaian v2: GET `/guru/tugas-penilaian` (3 tab) dan POST `/guru/tugas-penilaian/buat` (K1 minimal).

Rute lama `/guru/tugas` dan `/guru/tugas/<order_id>` tetap hidup identik.
Kepemilikan ketat: target `untuk` (`privat:<order_id>` atau `kelompok:<kelompok_id>`) diperiksa milik guru
SEBELUM token; bukan milik guru = 404 byte-identik tanpa membuat sesi atau baris tugas.
Jumlah soal hanya boleh 5, 8, 10, 15, 20, atau 30 (`JUMLAH_SOAL_SAH`, sama dengan pilihan form v2); nilai lain ditolak 400.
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
import guru_periksa_baca as periksa_baca
import guru_periksa_dasar as periksa_dasar
import guru_pertemuan_aturan as pertemuan
import guru_tugas_aturan as aturan
import guru_tugas_baca as tb
import guru_tugas_buat as gtb
import guru_tugas_dasar as dasar
import guru_tugas_http as gth
import guru_tugas_kesulitan as gtk
import guru_tugas_kompetensi as gkom
import guru_tugas_pratinjau as pratinjau
import jadwal_store as js
import kontak_http
import lembaga_http
import tingkat_soal
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan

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
JUMLAH_SOAL_SAH = frozenset({5, 8, 10, 15, 20, 30})
POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")
POLA_KELOMPOK = re.compile(r"klp_[0-9a-f]{32}")
KUNCI_FORM = frozenset({"token", "untuk", "topik", "jumlah", "tenggat"})
KUNCI_FORM_V2 = KUNCI_FORM | frozenset({"kesulitan"})
KUNCI_FORM_AKSI = KUNCI_FORM_V2 | frozenset({"aksi"})
KUNCI_FORM_PRATINJAU = KUNCI_FORM_AKSI | frozenset({"seed", "token_pratinjau"})
KUNCI_KOMPETENSI = frozenset({"kompetensi"})  # form v2 selalu mengirim kompetensi (kosong = Semua kompetensi)
KUNCI_FORM_SAH = (KUNCI_FORM, KUNCI_FORM_V2, KUNCI_FORM_AKSI, KUNCI_FORM_PRATINJAU,
                  KUNCI_FORM_AKSI | KUNCI_KOMPETENSI, KUNCI_FORM_PRATINJAU | KUNCI_KOMPETENSI)
BATAS_KOLOM_TUGAS = len(KUNCI_FORM_PRATINJAU | KUNCI_KOMPETENSI)  # kirim setelah pratinjau = 10 kolom; lebih = form tak sah
TEKS_SEED_TERPAKAI = "Soal pratinjau ini sudah dipakai. Klik Ganti semua soal."
TEKS_PRATINJAU_GAGAL = "Soal belum bisa dipratinjau sekarang. Coba lagi sebentar."
TEKS_KESULITAN_TAK_SAH = "Pilih tingkat kesulitan Mudah, Sedang, atau Sulit."
TEKS_KESULITAN_TIDAK_TERSEDIA = "Tingkat kesulitan ini tidak tersedia untuk kelas anak."
TEKS_KELAS_BELUM_DIISI = "Kelas anak ini belum diisi. Minta admin mengisinya dulu."
TEKS_TOPIK_TANPA_SOAL = "Topik ini belum punya soal untuk level Kelas %s. Topik yang tersedia: %s."
TEKS_KOMPETENSI_TIDAK_SAH = "Kompetensi tidak sah untuk topik ini."
TEKS_KOMPETENSI_TIDAK_TERSEDIA = "Kompetensi ini belum tersedia untuk tingkat anak itu."



def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _v2_hidup() -> bool:
    import guru_panel_http
    return aturan.guru_tugas_aktif() and guru_panel_http.aktif()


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
    """`{siswa_id: level soal}` dari latihan.db mode ro. Baca saja."""
    if not siswa_ids:
        return {}
    with jadwal_http._buka_belajar_baca() as kon:
        return tingkat_soal.efektif_banyak(kon, siswa_ids)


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
            "dikirim": t.get("dibuat"),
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
    """Tambahkan label kelas sekolah (tampilan saja) untuk form v2 dan level untuk menyaring topik; galat baca = "–" dan ""."""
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
    try:
        tingkat = _tingkat_siswa_banyak([o["siswa_id"] for o in opsi if o["siswa_id"] is not None])
    except (sqlite3.Error, OSError) as galat:
        _log.warning("buat tugas v2: level tidak terbaca: %s", type(galat).__name__)
        tingkat = {}
    return [{**o, "kelas": buat_v2.KELAS_KELOMPOK if o["siswa_id"] is None else kelas.get(o["kode"], "–"),
             "tingkat": tingkat.get(o["siswa_id"]) or ""} for o in opsi]


def _isian_form(isian: Optional[dict]) -> Optional[dict]:
    """Nilai awal form dari isian yang sudah divalidasi; semua string seperti nilai form."""
    if isian is None:
        return None
    return {"topik": isian["topik"], "kesulitan": isian["kesulitan"], "kompetensi": isian["kompetensi"],
            "jumlah": str(isian["jumlah"]), "tenggat": isian["tenggat"] or ""}


def _render_tab_buat_v2(principal, penangan, kini: str, untuk_terpilih: str = "", *,
                        isian: Optional[dict] = None, pratinjau_html: str = "") -> str:
    import guru_tugas_buat_v2 as buat_v2
    opsi = _opsi_untuk_rinci(principal.id_akun, kini)
    token = form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=AKSI_TOKEN) if opsi else ""
    topik = aturan.daftar_topik_tugas()
    return buat_v2.form(aksi=RUTE_BUAT, token=token, akun_draf=principal.id_akun, opsi=_dengan_kelas(opsi), topik=topik,
                        terpilih=untuk_terpilih, tanggal_min=gth.hari_ini_wib(kini).isoformat(),
                        isian=isian, pratinjau_html=pratinjau_html, kompetensi=gkom.pilihan(topik))


def _peta_draf(guru_id: str, kini: str) -> dict:
    """Label untuk draf Buat tugas di tab Semua tugas: opsi milik guru ini, topik, dan kompetensi (sumber yang sama dengan form)."""
    topik = aturan.daftar_topik_tugas()
    return {
        "untuk": {o["kode"]: o["label"] for o in _opsi_untuk_rinci(guru_id, kini)},
        "topik": dict(topik),
        "kompetensi": {template: topik_id for topik_id, template, _nama in gkom.pilihan(topik)},
    }


def _kirim_hub(penangan, principal, kini: str, *, tab: str, saring: str = "semua", pesan: str = "",
               form_html: str = "") -> None:
    """Halaman Tugas & Penilaian (tiga tab) untuk guru; dipakai GET dan hasil pratinjau."""
    import guru_panel_http
    import guru_v2_pages
    semua = _muat_semua_tugas(principal.id_akun, kini)
    try:
        antre = periksa_baca.antrean(principal.id_akun, kini)
    except Exception:  # noqa: BLE001 - antrean gagal baca = kosong
        antre = []
    gerbang = guru_panel_http._gerbang(principal)
    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
    cat, periksa = guru_panel_http._lencana(principal, gerbang)
    penangan._kirim_privat(guru_v2_pages.tugas({
        "semua": semua, "tab": tab, "saring": saring, "antre": antre, "pesan": pesan, "form_html": form_html,
        "draf_akun": principal.id_akun,
        "draf_peta": _peta_draf(principal.id_akun, kini) if tab == "semua" else {},
    }, menu=guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
        nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or ""))


def _kirim_tab_buat(penangan, principal, kini: str, *, untuk: str, isian: Optional[dict] = None,
                    pratinjau_html: str = "") -> None:
    form_html = _render_tab_buat_v2(principal, penangan, kini, untuk, isian=isian, pratinjau_html=pratinjau_html)
    _kirim_hub(penangan, principal, kini, tab="buat", form_html=form_html)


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
    form_html = (_render_tab_buat_v2(principal, penangan, kini, (params.get("untuk") or [""])[0])
                 if tab == "buat" else "")
    _kirim_hub(penangan, principal, kini, tab=tab, saring=saring, pesan=pesan, form_html=form_html)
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


def _teks_topik_tanpa_soal(level: Optional[str]) -> str:
    """Alasan penolakan yang menyebut topik yang tersedia di level itu; teks umum bila daftarnya tidak ada."""
    label = [nama for _id, nama in gtb.opsi_topik(level) or ()]
    return TEKS_TOPIK_TANPA_SOAL % (level[1:], ", ".join(label)) if label else gth.TEKS_TOPIK_TIDAK_SAH


def _level_anak(tingkat: Optional[str], topik: str, kesulitan: str) -> Tuple[Optional[str], Optional[str]]:
    """(level, teks_tolak) untuk satu anak. `sedang` memakai jalur lama: level None, topik diperiksa pada kelas anak."""
    if tingkat == "":
        return None, TEKS_KELAS_BELUM_DIISI
    if kesulitan == gtk.BAWAAN:
        if not gtb.topik_untuk_tingkat(topik, tingkat):
            return None, _teks_topik_tanpa_soal(tingkat)
        return None, None
    target = gtk.level_target(tingkat, kesulitan)
    if target is None:
        return None, TEKS_KESULITAN_TIDAK_TERSEDIA
    if not gtb.topik_untuk_tingkat(topik, target):
        return None, _teks_topik_tanpa_soal(target)
    return target, None


def _kompetensi_tersedia(topik: str, kompetensi: str, level: Optional[str], tingkat: Optional[str]) -> bool:
    """Jalur lama (kosong) selalu lolos. Selain itu template harus ada di komposisi level efektif anak (`level` None = tingkat)."""
    if kompetensi == gkom.KOSONG:
        return True
    return gkom.tersedia_di_level(topik, kompetensi, level if level is not None else tingkat)


def _sasaran_buat(penangan, guru_id: str, siswa_ids: List[int], topik: str, kesulitan: str, tenggat,
                  kini: str, kompetensi: str = gkom.KOSONG) -> Optional[List[Tuple[int, Optional[str]]]]:
    """(siswa_id, level) tiap anak bila SEMUA lolos; None bila ada yang ditolak (respons sudah dikirim, tanpa efek)."""
    sasaran = []
    for sid in siswa_ids:
        try:
            tingkat = gtb.tingkat_anak(sid)
            level, teks = _level_anak(tingkat, topik, kesulitan)
            if teks is None and not _kompetensi_tersedia(topik, kompetensi, level, tingkat):
                teks = TEKS_KOMPETENSI_TIDAK_TERSEDIA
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


def _isian_form_sah(data) -> bool:
    """Bentuk field form: salah satu dari empat himpunan kunci, dan `aksi` (bila ada) dikenal."""
    return set(data) in KUNCI_FORM_SAH and data.get("aksi", pratinjau.AKSI_KIRIM) in pratinjau.AKSI_SAH


def _isian_buat(penangan, data, kini: str) -> Optional[dict]:
    """Isian form yang sudah divalidasi; None setelah respons 400 dikirim (tanpa efek)."""
    jumlah_teks = data["jumlah"].strip()
    if not jumlah_teks.isdigit() or int(jumlah_teks) not in JUMLAH_SOAL_SAH:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, "Pilih jumlah soal 5, 8, 10, 15, 20, atau 30.")
        return None
    kesulitan = data.get("kesulitan", gtk.BAWAAN)
    if kesulitan not in gtk.KODE_SAH:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, TEKS_KESULITAN_TAK_SAH)
        return None
    topik = data["topik"]
    kompetensi = data.get("kompetensi", gkom.KOSONG)
    try:
        if not aturan.topik_tugas_sah(topik):
            _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, gth.TEKS_TOPIK_TIDAK_SAH)
            return None
        if not gkom.kompetensi_sah(topik, kompetensi):
            _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, TEKS_KOMPETENSI_TIDAK_SAH)
            return None
        tenggat = aturan.baca_tenggat(data["tenggat"], gth.hari_ini_wib(kini))
    except ValueError as galat:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, str(galat))
        return None
    return {"untuk": data["untuk"], "topik": topik, "kesulitan": kesulitan, "jumlah": int(jumlah_teks),
            "tenggat": tenggat, "kompetensi": kompetensi}


def _seed_dari_form(data) -> Optional[int]:
    """Seed dari field form bila berbentuk benar (1..SEED_MAKS); None bila tidak ada atau tak sah."""
    teks = data.get("seed", "")
    return int(teks) if pratinjau.POLA_SEED.fullmatch(teks) else None


def _argumen_sesi(sid: int, level: Optional[str], isian: dict) -> dict:
    """Jalur lama: jumlah dan level anak seperti biasa. Kompetensi: urutan template tetap dan level efektif anak."""
    if isian["kompetensi"] == gkom.KOSONG:
        return {"jumlah_soal": isian["jumlah"], "level": level}
    return {"level": pratinjau.level_pakai(sid, level), "urutan": gkom.urutan(isian["kompetensi"], isian["jumlah"])}


def _buat_semua(penangan, guru_id: str, sasaran, isian: dict, kini: str, *, seed: Optional[int] = None) -> None:
    for sid, level in sasaran:
        try:
            gtb.buat_sesi_dan_catat(guru_id, sid, isian["topik"], isian["tenggat"], kini,
                                    seed=seed, **_argumen_sesi(sid, level, isian))
        except gtb.GalatBuat as galat:
            gth._kirim_galat_buat(penangan, galat.kode)
            return
    lembaga_http._alihkan(penangan, RUTE + "?tab=semua&pesan=dibuat")


def _tampil_pratinjau(penangan, principal, data, isian: dict, sasaran, kini: str) -> None:
    """Pilih seed baru lalu tampilkan soalnya di form. Tidak menulis sesi, tugas, atau bank soal."""
    import guru_tugas_pratinjau_pages as pages
    seed = pratinjau.pilih_seed([sid for sid, _ in sasaran], kecuali=_seed_dari_form(data))
    if seed is None:
        _kirim_tolak(penangan, 503, gth.JUDUL_TOLAK, TEKS_PRATINJAU_GAGAL)
        return
    try:
        blok = pratinjau.blok_per_level(seed, isian["topik"], isian["jumlah"], sasaran, isian["kompetensi"])
    except ValueError as galat:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, str(galat))
        return
    token = pratinjau.buat_token(principal, penangan._ambil_token(), isian, seed)
    _kirim_tab_buat(penangan, principal, kini, untuk=isian["untuk"], isian=_isian_form(isian),
                    pratinjau_html=pages.kartu(blok, seed, token))


def _kirim_seed(penangan, principal, data, isian: dict, sasaran, kini: str) -> None:
    """Kirim dengan soal yang dipratinjau: token pratinjau sah untuk isian+seed, dan seed belum dipakai anak sasaran."""
    seed = _seed_dari_form(data)
    if seed is None:
        penangan._tolak_isian()
        return
    if not pratinjau.token_sah(principal, penangan._ambil_token(), data["token_pratinjau"], isian, seed):
        penangan._tolak_isian(403)
        return
    if seed in pratinjau.seed_terpakai([sid for sid, _ in sasaran]):
        _kirim_tolak(penangan, 409, gth.JUDUL_TOLAK, TEKS_SEED_TERPAKAI)
        return
    _buat_semua(penangan, principal.id_akun, sasaran, isian, kini, seed=seed)


def _proses_aksi(penangan, principal, data, isian: dict, sasaran, kini: str) -> None:
    """`aksi=pratinjau` menampilkan soal; kirim dengan `seed` memakai soal pratinjau; selain itu jalur lama."""
    if data.get("aksi") == pratinjau.AKSI_PRATINJAU:
        _tampil_pratinjau(penangan, principal, data, isian, sasaran, kini)
    elif "seed" in data:
        _kirim_seed(penangan, principal, data, isian, sasaran, kini)
    else:
        _buat_semua(penangan, principal.id_akun, sasaran, isian, kini)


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
    data = kontak_http._baca_form(penangan, batas_kolom=BATAS_KOLOM_TUGAS)
    if data is None or not _isian_form_sah(data):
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
    isian = _isian_buat(penangan, data, kini)
    if isian is None:
        return True
    sasaran = _sasaran_buat(penangan, principal.id_akun, siswa_ids, isian["topik"], isian["kesulitan"],
                            isian["tenggat"], kini, isian["kompetensi"])
    if sasaran is None:
        return True
    _proses_aksi(penangan, principal, data, isian, sasaran, kini)
    return True

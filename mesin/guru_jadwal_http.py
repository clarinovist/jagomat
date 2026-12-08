"""Rute guru baca-saja `/guru/jadwal`, `/guru/kelas`, dan `/guru/kelas/<klp_id>` (Jadwal dan Kelas saya, Fase 1).

Identitas HANYA dari sesi: `guru_id` = `id_akun` principal yang berperan guru. Tidak ada id dari URL, kueri, atau form.
Selain guru pemilik (admin, murid, anonim, mode lokal tanpa principal) jawaban 404 yang byte-identik dengan rute tak
dikenal (`lembaga_http._tidak_ada`). Galat baca DB admin: daftar kosong; detail 404. Nama anak dibaca dari latihan.db
mode ro; galat baca memakai placeholder. Tanpa tulis dan tanpa pembuatan berkas.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import List, Set, Tuple

import admin_store
import admin_store_core
import database
import guru_jadwal_baca as baca
import guru_pengganti  # guru pengganti (izin, Fase 2): sesi yang digantikan pindah ke guru pengganti
import guru_jadwal_pages as halaman
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as catatan
import guru_jadwal_tetap_aturan as tetap_aturan  # gerbang rilis tautan 'Jadwal tetap saya' di halaman jadwal
import guru_tugas_aturan as tugas_aturan  # gerbang rilis tautan 'Tugas untuk anak' di halaman jadwal
import jadwal_store as js
import kelas_dasar as dasar
import lembaga_http
import pesanan_alur as alur

_log = logging.getLogger(__name__)

RUTE_JADWAL = "/guru/jadwal"
RUTE_JADWAL_MENGAJAR = "/guru/jadwal-mengajar"
RUTE_KELAS = "/guru/kelas"
PREFIX_KELAS = RUTE_KELAS + "/"
_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError)
_GALAT_CATATAN = (catatan.GalatCatatan, OSError, sqlite3.Error)


def _principal_guru(penangan):
    """Principal sesi bila berperan guru; None untuk admin, murid, anonim, dan mode lokal."""
    principal = penangan._principal()
    if principal is None or principal.peran != "guru":
        return None
    return principal


def _ident(principal) -> tuple:
    return principal.pengguna, principal.peran


def _kini() -> str:
    return dasar.ke_baku(alur.waktu_sekarang())


def _baca_admin(fungsi, bawaan):
    """Jalankan `fungsi(kon)` pada DB admin (ro). Galat baca -> `bawaan` (daftar kosong, atau None untuk detail)."""
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            return fungsi(kon)
    except _GALAT_BACA as galat:
        _log.warning("jadwal guru tidak terbaca: %s", type(galat).__name__)
        return bawaan


@contextmanager
def _buka_belajar_baca():
    """latihan.db dibuka mode ro: tidak pernah membuat berkas atau menulis."""
    uri = Path(database.BAWAAN).resolve().as_uri() + "?mode=ro"
    kon = sqlite3.connect(uri, uri=True)
    try:
        yield kon
    finally:
        kon.close()


def _nama_anak(ids) -> dict:
    """Nama anak untuk id hasil kueri milik guru saja. Galat baca latihan.db -> placeholder untuk semua id."""
    unik = sorted(set(ids))
    if not unik:
        return {}
    try:
        with _buka_belajar_baca() as kon:
            return baca.nama_siswa(kon, unik)
    except (sqlite3.Error, ValueError) as galat:
        _log.warning("nama anak tidak terbaca: %s", type(galat).__name__)
        return {siswa_id: baca.PLACEHOLDER_NAMA for siswa_id in unik}


def _judul(pertemuan: dict, nama: dict) -> str:
    if pertemuan["jenis"] == "kelompok":
        return "Mini Class: " + (pertemuan["nama_kelompok"] or "")
    return "Private: " + nama.get(pertemuan["siswa_id"], baca.PLACEHOLDER_NAMA)


def _tampilan_pertemuan(pertemuan: dict, nama: dict) -> dict:
    """View-model tanpa siswa_id/order_id: hanya teks dan `kelas_id` (kelompok milik guru, untuk href)."""
    return {"judul": _judul(pertemuan, nama), "ke": pertemuan["ke"], "mulai": pertemuan["mulai"],
            "dibatalkan": pertemuan["dibatalkan"], "kelas_id": pertemuan["kelompok_id"]}


def _sudah_dicatat(pasangan: List[Tuple[str, str]]) -> Set[Tuple[str, str]]:
    """Pasangan (kunci, mulai) yang sudah punya jurnal. Galat baca = belum ada catatan; log hanya memuat tipe galat."""
    if not pasangan:
        return set()
    try:
        return catatan.punya_jurnal(pasangan)
    except _GALAT_CATATAN as galat:
        _log.warning("catatan pertemuan tidak terbaca: %s", type(galat).__name__)
        return set()


def _tampilan_berlangsung(pertemuan: dict, nama: dict, sudah: Set[Tuple[str, str]]) -> dict:
    """View-model 'Sudah berlangsung': tanpa siswa_id, order_id, dan kunci."""
    return {"judul": _judul(pertemuan, nama), "ke": pertemuan["ke"], "mulai": pertemuan["mulai"],
            "tercatat": (pertemuan["kunci"], pertemuan["mulai"]) in sudah, "id_pertemuan": pertemuan["id"]}


def _perlu_catatan_akhir(guru_id: str, kini: str) -> str:
    import guru_catatan_akhir_http
    return guru_catatan_akhir_http.bagian_jadwal(guru_id, kini)


def _profil_murid_aktif() -> bool:
    import guru_murid_http
    return guru_murid_http.aktif()


def _halaman_jadwal(penangan, principal) -> None:
    kini = _kini()
    pertemuan = _baca_admin(lambda kon: guru_pengganti.pertemuan_mendatang(kon, principal.id_akun, kini), [])
    berlangsung = _baca_admin(lambda kon: guru_pengganti.pertemuan_dalam_jendela(kon, principal.id_akun, kini), [])
    nama = _nama_anak(p["siswa_id"] for p in pertemuan + berlangsung if p["siswa_id"] is not None)
    sudah = _sudah_dicatat([(p["kunci"], p["mulai"]) for p in berlangsung])
    tampilan = [_tampilan_pertemuan(p, nama) for p in pertemuan]
    tampilan_berlangsung = [_tampilan_berlangsung(p, nama, sudah) for p in berlangsung]
    penangan._kirim_privat(halaman.halaman_jadwal(
        _ident(principal), tampilan, tampilan_berlangsung,
        tugas_aktif=tugas_aturan.guru_tugas_aktif(), tetap_aktif=tetap_aturan.guru_jadwal_tetap_aktif(),
        murid_aktif=_profil_murid_aktif(), perlu_html=_perlu_catatan_akhir(principal.id_akun, kini)))


def _topik_kelompok_terakhir(kelompok_id: str, sesi_list: list) -> str:
    for s in sorted(sesi_list, key=lambda x: x["mulai"], reverse=True):
        if s["dibatalkan"]:
            continue
        try:
            topik_id = catatan.terkini(aturan.kunci_pertemuan(kelompok_id, int(s["ke"])), s["mulai"]).get("topik")
            if topik_id:
                return aturan.label_topik(topik_id)
        except (catatan.GalatCatatan, ValueError, OSError, sqlite3.Error):
            pass
    return ""


def _berjalan(sesi, kini: str) -> int:
    """Jumlah pertemuan yang sudah dimulai (tidak dibatalkan, mulai <= kini); sama untuk kartu dan detail kelompok."""
    return sum(1 for s in sesi if not s["dibatalkan"] and s["mulai"] <= kini)


def _perkaya_kelas_v2(kon, kelas: list, kini: str) -> list:
    hasil = []
    for k in kelas:
        sesi = kon.execute("SELECT ke, mulai, dibatalkan FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke",
                           (k["id"],)).fetchall()
        sesi_d = [{"ke": int(s["ke"]), "mulai": s["mulai"], "dibatalkan": bool(s["dibatalkan"])} for s in sesi]
        berjalan = _berjalan(sesi_d, kini)
        total = len(sesi_d) or 8
        status = "Selesai" if total > 0 and berjalan >= total else "Aktif"
        topik = _topik_kelompok_terakhir(k["id"], sesi_d)
        hasil.append({**k, "berjalan": berjalan, "total_sesi": total, "status": status, "topik": topik, "sesi": sesi_d})
    return hasil


def _halaman_kelas(penangan, principal) -> None:
    import guru_panel_http
    kini = _kini()
    if guru_panel_http.aktif():
        import guru_v2_pages
        kelas = _baca_admin(lambda kon: _perkaya_kelas_v2(kon, baca.daftar_kelas(kon, principal.id_akun, kini), kini), [])
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_pages.mini_kelas({
            "kelas": kelas, "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
            "nama_guru": guru_panel_http._nama_guru(principal), "wa": guru_panel_http._wa_guru(principal),
        }, _ident(principal)))
        return
    kelas = _baca_admin(lambda kon: baca.daftar_kelas(kon, principal.id_akun, kini), [])
    penangan._kirim_privat(halaman.halaman_kelas(_ident(principal), kelas))


def _tampilan_anggota(anggota: list, nama: dict) -> list:
    """Anggota untuk view-model: `nama` dan `akses_habis` saja (tanpa siswa_id), terurut nama tanpa membedakan huruf."""
    daftar = [{"nama": nama.get(a["siswa_id"], baca.PLACEHOLDER_NAMA), "akses_habis": a["akses_habis"]}
              for a in anggota]
    return sorted(daftar, key=lambda anak: anak["nama"].casefold())


def _halaman_detail(penangan, principal, kelompok_id: str) -> None:
    kini = _kini()
    detail = _baca_admin(lambda kon: baca.detail_kelas(kon, principal.id_akun, kelompok_id, kini), None)
    if detail is None:
        lembaga_http._tidak_ada(penangan)
        return
    nama = _nama_anak(a["siswa_id"] for a in detail["anggota"])
    tampilan = {
        "nama": detail["nama"],
        "lokasi": detail["lokasi"],
        "kuota": detail["kuota"],
        "terisi": len(detail["anggota"]),
        "sesi": _sesi_tampilan(detail["sesi"], kini),
        "anggota": _tampilan_anggota(detail["anggota"], nama),
    }
    tabel_html, menu_html, data_v2 = _panel_detail(
        penangan, principal, kelompok_id, detail, nama, tampilan["sesi"], kini)
    if data_v2:
        import guru_panel_http
        import guru_v2_pages
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        data_v2.update({
            "nama_guru": guru_panel_http._nama_guru(principal),
            "wa": guru_panel_http._wa_guru(principal),
            "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
        })
        penangan._kirim_privat(guru_v2_pages.kelompok_detail(data_v2, _ident(principal)))
        return
    penangan._kirim_privat(halaman.halaman_detail(_ident(principal), tampilan, tabel_html=tabel_html,
                                                  menu_html=menu_html))


def _masuk_kelompok(detail: dict, kini: str):
    """(tautan, buka_pada) Masuk kelas untuk pertemuan kelompok berikut yang belum selesai; tautan None di luar jendela."""
    import jadwal_tautan as jt
    import masuk_kelas as mk
    from datetime import datetime, timedelta
    for s in detail["sesi"]:
        akhir = (datetime.strptime(s["mulai"], aturan.FORMAT_WAKTU) + timedelta(minutes=s["menit"])).strftime(aturan.FORMAT_WAKTU)
        if s["dibatalkan"] or akhir <= kini:
            continue
        keadaan = mk.keadaan(s["mulai"], s["menit"], kini, mk.menit_buka())
        if keadaan.status != mk.STATUS_BUKA:
            return None, keadaan.buka_pada
        lokasi = detail.get("lokasi")
        return (lokasi if lokasi and jt.tautan_meeting_sah(lokasi) else None), None
    return None, None


def _panel_detail(penangan, principal, kelompok_id: str, detail: dict, nama: dict, sesi_view: list, kini: str):
    """('', '') bila Panel Guru mati: halaman detail byte-sama dengan sebelumnya."""
    import guru_panel_http
    if not guru_panel_http.aktif():
        return "", "", {}
    import guru_kelompok_tabel
    baris = _baca_admin(lambda kon: guru_kelompok_tabel.tabel(kon, kelompok_id, detail, nama, principal.id_akun, kini), [])
    masuk, buka_pada = _masuk_kelompok(detail, kini)
    bisa = [s["aksi"]["id_pertemuan"] for s in sesi_view if s.get("aksi")]
    catat = "%s%d" % (halaman.RUTE_PERTEMUAN, bisa[-1]) if bisa else None
    import guru_usul_pindah
    usul = guru_usul_pindah.bagian_detail(penangan, principal, kelompok_id, baris)
    target = _topik_kelompok_terakhir(kelompok_id, detail["sesi"]) or "Latihan sesuai topik pertemuan berjalan"
    beri_tugas_href = ("/guru/tugas-penilaian?tab=buat&untuk=kelompok:%s" % kelompok_id
                       if tugas_aturan.guru_tugas_aktif() else None)
    form_html = ""
    if bisa:
        import guru_pertemuan_http as pert_http
        import guru_pertemuan_pages as pert_pages
        pertemuan = pert_http._muat_pertemuan(principal, "%s%d" % (pert_http.RUTE_PREFIX, bisa[-1]), kini)
        if pertemuan is not None:
            tampilan = pert_http._tampilan_halaman(penangan, principal, pertemuan, None, kini)
            form_html = pert_pages._form(tampilan, v2=True)
    data_v2 = {
        "nama": detail["nama"], "lokasi": detail.get("lokasi") or "", "kelompok_id": kelompok_id,
        "kuota": int(detail["kuota"]), "terisi": len(baris),
        "total_sesi": len(detail["sesi"]), "berjalan": _berjalan(detail["sesi"], kini), "topik": target, "baris": baris,
        "masuk": masuk, "buka_pada": buka_pada, "catat_href": catat,
        "beri_tugas_href": beri_tugas_href, "usul_html": usul, "form_html": form_html,
        "sesi": [{"ke": int(s["ke"]), "mulai": s["mulai"], "dibatalkan": bool(s["dibatalkan"]),
                  "tercatat": bool(s.get("aksi") and s["aksi"]["tercatat"]),
                  "href": halaman.RUTE_PERTEMUAN + str(s["aksi"]["id_pertemuan"]) if s.get("aksi") else ""}
                 for s in sesi_view],
    }
    return (halaman.bagian_tabel_anak(baris, masuk=masuk, buka_pada=buka_pada, catat_href=catat, usul_html=usul,
                                      total=len(detail["sesi"]), v2=True, target_kelompok=target,
                                      beri_tugas_href=beri_tugas_href),
            guru_panel_http.menu_halaman("/guru/kelas", principal), data_v2)


def _boleh_isi(sesi: dict, kini: str) -> bool:
    """Sesi boleh dicatat bila masih dalam jendela (R1/R2) dan punya >= 1 anggota (R4), sama dengan form pertemuan."""
    jendela = aturan.boleh_catat(sesi["mulai"], sesi["menit"], sesi["dibatalkan"], kini) is None
    return jendela and sesi["anggota_n"] > 0


def _sesi_view(sesi: dict, boleh: bool, sudah: Set[Tuple[str, str]]) -> dict:
    aksi = None
    if boleh:
        aksi = {"id_pertemuan": sesi["id"], "tercatat": (sesi["kunci"], sesi["mulai"]) in sudah}
    return {"ke": sesi["ke"], "mulai": sesi["mulai"], "menit": sesi["menit"],
            "dibatalkan": sesi["dibatalkan"], "aksi": aksi}


def _sesi_tampilan(sesi: List[dict], kini: str) -> List[dict]:
    """View-model sesi: `aksi` None bila tak boleh dicatat, atau {id_pertemuan, tercatat}; tanpa kunci."""
    bisa = [_boleh_isi(s, kini) for s in sesi]
    sudah = _sudah_dicatat([(s["kunci"], s["mulai"]) for s, boleh in zip(sesi, bisa) if boleh])
    return [_sesi_view(s, boleh, sudah) for s, boleh in zip(sesi, bisa)]


def _jadwal_atau_alih(penangan, principal) -> None:
    """Panel Guru hidup: /guru/jadwal dialihkan ke Jadwal Mengajar; sakelar mati = jadwal lama."""
    import guru_panel_http
    if guru_panel_http.aktif():
        lembaga_http._alihkan(penangan, RUTE_JADWAL_MENGAJAR)
        return
    _halaman_jadwal(penangan, principal)


def tangani_get(penangan, jalur: str) -> bool:
    """Dipanggil setelah palang sandi guru/admin. False hanya untuk jalur di luar keluarga `/guru/jadwal|kelas`."""
    if jalur != RUTE_JADWAL and jalur != RUTE_KELAS and not jalur.startswith(PREFIX_KELAS):
        return False
    principal = _principal_guru(penangan)
    if principal is None:
        lembaga_http._tidak_ada(penangan)
        return True
    if jalur == RUTE_JADWAL:
        _jadwal_atau_alih(penangan, principal)
    elif jalur == RUTE_KELAS:
        _halaman_kelas(penangan, principal)
    else:
        _halaman_detail(penangan, principal, jalur[len(PREFIX_KELAS):])
    return True

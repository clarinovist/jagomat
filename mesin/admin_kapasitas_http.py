"""Rute admin peta kapasitas + izin guru: `GET`/`POST /admin/jadwal/kapasitas` (Fase 1-2 sisa mockup).

GET baca-saja: kartu ringkas, peta pekan hari x jam (`?minggu=YYYY-MM-DD&sel=H-M`), daftar guru, dan (bila sakelar izin
hidup) kartu "Perlu keputusan". Non-admin atau gerbang jadwal tetap mati = 404 identik (`admin_http._tidak_ada`).

POST (hanya sesi berkuki, CSRF + tinjauan bertanda tangan pola `jadwal_admin_http`; id dari TINJAUAN, bukan form;
`target_id` = izin/pertemuan, `target_revisi` = putusan atau izin pemicu):
- `izin_putus`: setujui/tolak izin yang masih menunggu (putusan dari tinjauan);
- `izin_pengganti`: guru pengganti untuk satu pertemuan terdampak; server menghitung ulang bahwa pertemuan itu milik guru
  yang izinnya disetujui di tanggal itu, dan guru pengganti aktif, bukan guru yang izin, dan KOSONG di jam itu;
- `izin_jadwal_ulang`: pertemuan terdampak ditangani lewat jadwal ulang dengan orang tua (admin menggeser jadwalnya
  di halaman paket; orang tua dikabari dari antrean Pesan WhatsApp).
Galat dipetakan `admin_pesanan_aksi.jalankan_aman` ke pesan tetap tanpa gema isian.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
from datetime import date, timedelta
from typing import Dict, List, Mapping, Optional, Tuple

import admin_guru_akun_pages as guru_ui
import admin_http as h
import admin_jadwal_tetap_http as ajt
import admin_kapasitas_cari
import admin_kapasitas_tawarkan
import admin_kapasitas_keputusan
import admin_kapasitas_perguru as perguru
import admin_kapasitas_pages as halaman
import admin_kapasitas_penghuni as penghuni
import admin_kapasitas_tawar as tawar
import admin_ketersediaan_browser
import admin_kapasitas_ringkas as ringkas
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_store_core
import admin_verifikasi_pages as vp
import guru_izin
import guru_izin_aturan
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as tetap
import guru_pengganti_tawar as gpt
import jadwal_admin_http as jah
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import kapasitas
import kapasitas_baca as kb
import pengganti_cek
import pesanan_alur as alur
from pesanan_transfer_pages import waktu_wib

SKRIP_KETERSEDIAAN = admin_ketersediaan_browser.SKRIP_KETERSEDIAAN

_log = logging.getLogger(__name__)
SEKSI = "ketersediaan"
AKSI_PUTUS = "izin_putus"
AKSI_PENGGANTI = "izin_pengganti"
AKSI_ULANG = "izin_jadwal_ulang"
AKSI_KELAS = "guru_kelas"
_POLA_SEL = re.compile(r"([1-7])-([0-9]{1,4})")
_POLA_TGL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_POLA_GURU = re.compile(r"akun_[0-9a-f]{32}")
COPY_ISIAN = "Isian tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang diubah."
COPY_KONFLIK = ("Izin atau jadwal sudah berubah, guru itu tidak kosong di jam tersebut, atau syarat menetapkan pengganti "
                "belum terpenuhi. Muat ulang halaman.")
COPY_LAYANAN = "Belum bisa disimpan sekarang. Coba lagi beberapa saat; tidak ada yang diubah."
# F4 (sisa mockup 30 Nov 2026): pesan ke orang tua masuk antrean Pesan WhatsApp saat pengganti/jadwal ulang dipilih
# (`wa_antrean._momen_izin`), bukan saat izin disetujui; label ditempatkan di tombol yang memang memicunya.
COPY_TOMBOL_PENGGANTI = "Tetapkan pengganti dan kabari orang tua"
COPY_KABAR_ORTU = ("Setelah pengganti atau jadwal ulang dipilih, pesan untuk orang tua masuk antrean Pesan WhatsApp "
                   "(Guru pengganti / Jadwal ulang).")
_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError, tetap.GalatTetap,
               dsr.GalatJadwalPrivate)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _gerbang() -> bool:
    return aturan.guru_jadwal_tetap_aktif()


# --- GET -----------------------------------------------------------------------------------------

def _kueri(penangan, hari_ini: date):
    kueri = h._query(penangan, diizinkan=frozenset({"minggu", "sel", "guru"}) | perguru.KUNCI | admin_kapasitas_cari.KUNCI_SEMUA)
    senin = kapasitas.senin_dari(hari_ini)
    if "minggu" in kueri:
        if _POLA_TGL.fullmatch(kueri["minggu"]) is None:
            raise ValueError("minggu")
        senin = kapasitas.senin_dari(date.fromisoformat(kueri["minggu"]))
        if abs((senin - hari_ini).days) > 400:
            raise ValueError("minggu")
    pilih = None
    if "sel" in kueri:
        cocok = _POLA_SEL.fullmatch(kueri["sel"])
        if cocok is None or int(cocok.group(2)) >= aturan.MENIT_SEHARI:
            raise ValueError("sel")
        pilih = (int(cocok.group(1)), int(cocok.group(2)))
    guru = None
    if "guru" in kueri:
        if _POLA_GURU.fullmatch(kueri["guru"]) is None:
            raise ValueError("guru")
        guru = kueri["guru"]
    return senin, pilih, guru, perguru.urai(kueri), admin_kapasitas_cari.urai(kueri)


def _form_kelas(token, rentang) -> str:
    """Form rentang kelas yang diajar guru (cocok kelas). Belum diisi = semua kelas."""
    if token is None:
        return _e("%d–%d" % rentang) if rentang else "Semua kelas"
    a, b = rentang or (1, 6)
    opsi = lambda pilih: "".join('<option value="%d"%s>%d</option>' % (k, " selected" if k == pilih else "", k)
                                 for k in range(1, 10))
    return ('<form method="post" action="%s?aksi=%s" class="admin-form-pendek kap-kelas">%s<label>Dari<select name="kelas_min">%s'
            '</select></label><label>Sampai<select name="kelas_maks">%s</select></label><button class="admin-tombol '
            'admin-tombol-sekunder" type="submit">Simpan kelas</button></form>%s'
            % (halaman.RUTE, AKSI_KELAS, vp._hidden(token["csrf"], token["tinjauan"]), opsi(a), opsi(b),
               "" if rentang else '<p class="admin-meta">Belum diisi: semua kelas</p>'))


def _izin_pekan(peta: kapasitas.Peta, senin: date) -> Dict[str, str]:
    """{guru: tanggal izin disetujui pertama pekan itu ("17 Des")}, dari izin yang sudah dibaca di `peta.izin`."""
    akhir = senin + timedelta(days=kapasitas.HARI_PEKAN)
    hasil: Dict[str, str] = {}
    for guru, tanggal in sorted(peta.izin, key=lambda x: (x[0], x[1])):
        if senin <= tanggal < akhir:
            hasil.setdefault(guru, halaman.tgl_pendek(tanggal))
    return hasil


def _baris_guru(peta: kapasitas.Peta, guru_map: Mapping[str, str], senin: date, kelas: Mapping,
                ubah_guru: frozenset, penangan=None, principal=None) -> List[dict]:
    import admin_jadwal_tetap_pages as tp
    izin = _izin_pekan(peta, senin)
    hasil = []
    for guru, nama in sorted(guru_map.items(), key=lambda x: x[1].casefold()):
        total, terisi = kapasitas.menit_pekan(peta, guru, senin)
        blok = kapasitas.blok_pada(peta, guru, senin)
        teks = "Belum ada jadwal tetap" if blok is None else tp.ringkas_blok(aturan.kanonik(blok))
        token = None if penangan is None else _token(penangan, principal, AKSI_KELAS, {"target_id": guru})
        hasil.append({"guru": guru, "nama": nama, "total": total, "terisi": terisi, "blok_teks": teks,
                      "kelas_html": _form_kelas(token, kelas.get(guru)), "izin_tgl": izin.get(guru),
                      "ajukan": guru in ubah_guru})
    return hasil


def _stat(peta, guru_map, senin, sesi, perlu, rincian="") -> dict:
    akhir = kapasitas.ke_baku_wib(senin + timedelta(days=7), 0)
    awal = kapasitas.ke_baku_wib(senin, 0)
    kosong = sum(t - s for t, s in (kapasitas.menit_pekan(peta, g, senin) for g in peta.blok))
    return {"guru_aktif": len(guru_map), "guru_berjadwal": len(peta.blok), "jam_kosong": kosong // 60,
            "sesi_terisi": sum(1 for s in sesi if awal <= s["mulai"] < akhir), "perlu_tindakan": perlu,
            "rincian": rincian}


def _sesi_penangan(penangan, principal):
    """Sesi berkuki untuk token Setujui/Tolak; None tanpa penangan (pemanggil tanpa HTTP) atau tanpa cookie."""
    return None if penangan is None else h._token_sesi(penangan, principal)


def _ubah_view(guru_map: Mapping[str, str], principal, sesi) -> List[dict]:
    """Usulan jadwal tetap yang menunggu sebagai baris ringkas, dengan id dan token Setujui/Tolak (None tanpa sesi)."""
    import admin_tetap_pengajuan as ajuan_tetap
    return [{**ringkas.ringkas_ubah(x), "usulan_id": x["usulan_id"], "token": x["token"]}
            for x in ajuan_tetap.data(sesi, principal, guru_map)]


def _bagian_izin(penangan, principal, guru_map, hari_ini: date, ubah=()) -> Tuple[str, int, int, str]:
    """(html tabel izin, izin menunggu, sesi izin belum ditangani, html kartu "Perlu keputusan"); kosong bila sakelar izin
    mati. Kartu keputusan hanya saat tawar pengganti hidup; selain itu tabel lama (`izin_html`) tak berubah."""
    if not guru_izin_aturan.aktif():
        return "", 0, 0, ""
    izin_view = _izin_view(penangan, principal, guru_map, hari_ini)
    if not gpt.aktif():
        n_sesi = sum(1 for x in izin_view["terdampak"] if pengganti_cek.perlu_penanganan(x["status"], x["izin"]))
        return _izin_html(izin_view, guru_map), len(izin_view["menunggu"]), n_sesi, ""
    n_sesi = sum(1 for x in izin_view["terdampak"] if x["perlu"])
    n_izin = len(izin_view["menunggu"])
    return "", n_izin, n_sesi, _kartu_keputusan(izin_view, ubah, guru_map, n_izin + len(ubah) + n_sesi)


def _kartu_keputusan(izin_view: dict, ubah, guru_map: Mapping[str, str], jumlah: int) -> str:
    menunggu = [{"guru": guru_map.get(i.guru_id, "Guru"), "tanggal": halaman.tgl_pendek(date.fromisoformat(i.tanggal)),
                 "alasan": i.alasan, "tok_setuju": izin_view["token_putus"].get(i.id, {}).get(guru_izin.PUTUSAN_SETUJU),
                 "tok_tolak": izin_view["token_putus"].get(i.id, {}).get(guru_izin.PUTUSAN_TOLAK)}
                for i in izin_view["menunggu"]]
    sesi = [{**x, "guru_izin": guru_map.get(x["izin"].guru_id, "Guru"), "waktu": waktu_wib(x["mulai"]),
             "jenis": "Mini Class" if x.get("kelompok_id") else "Private", "status_teks": _status_teks(x["status"], guru_map),
             "calon": [(g, guru_map.get(g, "Guru")) for g in x["calon"]]} for x in izin_view["terdampak"]]
    return admin_kapasitas_keputusan.kartu({"menunggu": menunggu, "ubah": ubah, "sesi": sesi, "jumlah": jumlah})


def _rincian(n_izin: int, n_ubah: int, n_sesi: int) -> str:
    rincian = "%d izin, %d perubahan jadwal" % (n_izin, n_ubah)
    if n_sesi:
        rincian += ", %d sesi izin belum ditangani" % n_sesi
    return rincian


def _sel_terisi(peta: kapasitas.Peta, guru: str, senin: date) -> frozenset:
    """Sel (hari ISO, menit) jadwal tetap guru yang sudah dipakai murid pada pekan yang ditampilkan."""
    sel = set()
    for tambah in range(kapasitas.HARI_PEKAN):
        tanggal = senin + timedelta(days=tambah)
        for mulai, selesai, status in kapasitas.ruas_hari(peta, guru, tanggal):
            if status == "terisi":
                sel.update((tanggal.isoweekday(), m) for m in range(mulai, selesai, aturan.LANGKAH_MENIT))
    return frozenset(sel)


def _grid_view(penangan, principal, guru, guru_map: Mapping[str, str], peta=None, senin=None):
    """Grid satu guru: blok yang berlaku hari ini, sel terisi murid, dan token tetapkan (None tanpa sesi berkuki)."""
    if guru is None:
        return None
    if guru not in guru_map:
        raise LookupError("guru")
    versi = tetap.versi(guru)
    lini = aturan.linimasa(versi) if versi else ()
    blok = aturan.berlaku_pada(lini, kb.hari_ini()) if lini else None
    sesi = h._token_sesi(penangan, principal)
    return {"guru": guru, "nama": guru_map[guru],
            "blok": None if blok is None else aturan.kanonik(blok),
            "terisi": frozenset() if peta is None else _sel_terisi(peta, guru, senin),
            "token": None if sesi is None else ajt.token_tetapkan(principal, sesi, guru)}


def _guru_terpilih(guru, guru_map: Mapping[str, str]):
    """Guru dari kueri; tanpa kueri = guru pertama urut nama (None bila belum ada guru aktif)."""
    if guru is not None:
        return guru
    return next(iter(sorted(guru_map, key=lambda g: guru_map[g].casefold())), None)


def _kartu_cari(cari, tampil, guru) -> str:
    """Kartu Cari jam kosong; galat baca hanya mematikan kartu ini, bukan seluruh halaman."""
    hasil, galat, tawaran = None, False, None
    if cari is not None:
        kini = tawar.kini_baku()
        try:
            hasil = admin_kapasitas_cari.hitung(cari, kini)
            tawaran = admin_kapasitas_tawarkan.siapkan(cari, hasil, kini)
        except _GALAT_BACA as sebab:
            _log.warning("cari jam kosong tidak terbaca: %s", type(sebab).__name__)
            galat = True
    return admin_kapasitas_cari.kartu(cari, hasil, galat, {"guru": guru} if guru else {}, tawaran)


def _penghuni_view(tampil, peta, peta_pekan, sesi, senin: date) -> dict:
    """Nama penghuni sel Per guru; mode Per jam tidak membaca nama sama sekali."""
    if not tampil.guru:
        return {}
    kelompok, murid = penghuni.muat_nama(sesi)
    return penghuni.penghuni_pekan(peta_pekan, sesi, peta.izin, senin, kelompok, murid)


def _peta_pekan_tampil(peta: kapasitas.Peta, senin: date, tampil, kelas: Mapping):
    """Per jam hanya memuat guru yang boleh mengajar kelas yang disaring; Per guru memuat semua guru, yang tidak cocok dipudarkan."""
    if tampil.guru:
        return kapasitas.peta_pekan(peta, senin)
    return kapasitas.peta_pekan(perguru.saring_peta(peta, tampil.kelas, kelas), senin)


def _view(penangan, principal, senin: date, pilih, hari_ini: date, guru=None, tampil=None, cari=None) -> dict:
    tampil = perguru.Tampil() if tampil is None else tampil
    import guru_kelas
    peta, guru_map, sesi = kb.baca_pekan(senin)
    ubah = _ubah_view(guru_map, principal, _sesi_penangan(penangan, principal))
    izin_html, n_izin, n_sesi, keputusan_html = _bagian_izin(penangan, principal, guru_map, hari_ini, ubah)
    perlu = n_izin + len(ubah) + n_sesi
    kelas = guru_kelas.rentang_semua()
    peta_pekan = _peta_pekan_tampil(peta, senin, tampil, kelas)
    dipilih = _guru_terpilih(guru, guru_map)
    return {"senin": senin, "pilih": pilih, "hari_ini": hari_ini, "peta": peta_pekan, "guru": guru_map,
            "kelas": kelas, "izin": peta.izin, "izin_html": izin_html, "keputusan_html": keputusan_html, "ubah": ubah, "jumlah_tindakan": perlu,
            "baris_guru": _baris_guru(peta, guru_map, senin, kelas, frozenset(x["guru"] for x in ubah),
                                      penangan, principal),
            "daftar_guru": sorted(guru_map.items(), key=lambda item: item[1].casefold()),
            "guru_pilih": dipilih, "grid": _grid_view(penangan, principal, dipilih, guru_map, peta, senin),
            "stat": _stat(peta, guru_map, senin, sesi, perlu, _rincian(n_izin, len(ubah), n_sesi)),
            "sorotan": ringkas.kalimat_sorotan(peta_pekan), "tampil": tampil, "cari_html": _kartu_cari(cari, tampil, guru),
            "penghuni": _penghuni_view(tampil, peta, peta_pekan, sesi, senin)}


def _kirim(penangan, principal, isi: str, kode: int = 200, *, skrip_tambahan: str = "") -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=halaman.JUDUL, subjudul=halaman.SUBJUDUL,
        skrip_tambahan=skrip_tambahan), kode, skrip=True, skrip_tambahan=skrip_tambahan)


def _get(penangan, principal) -> None:
    hari_ini = kb.hari_ini()
    try:
        senin, pilih, guru, tampil, cari = _kueri(penangan, hari_ini)
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        view = _view(penangan, principal, senin, pilih, hari_ini, guru, tampil, cari)
    except LookupError:
        return h._tidak_ada(penangan)
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA as galat:
        _log.warning("kapasitas guru tidak terbaca: %s", type(galat).__name__)
        return _kirim(penangan, principal, halaman.halaman_tidak_siap(), 503)
    skrip = "\n".join(s for s in (SKRIP_KETERSEDIAAN if view.get("grid") else "", admin_kapasitas_cari.SKRIP_CARI,
                                   halaman.SKRIP_PILIH_GURU) if s)
    _kirim(penangan, principal, halaman.halaman(view), skrip_tambahan=skrip)


# --- izin: data ----------------------------------------------------------------------------------

_terdampak = pengganti_cek.terdampak


def _data_izin(hari_ini: date):
    disetujui = guru_izin.izin_disetujui_sejak(hari_ini.isoformat())
    if disetujui:
        akhir = max(date.fromisoformat(i.tanggal) for i in disetujui) + timedelta(days=1)
        peta, _gm, sesi = kb.baca(hari_ini, akhir)
    else:
        peta, sesi = None, []
    return disetujui, peta, _terdampak(disetujui, sesi, guru_izin.penanganan())


def calon_pengganti(peta: kapasitas.Peta, item: dict, rentang=None, kelas=()) -> frozenset:
    """Guru aktif selain guru yang izin, yang kosong di jam pertemuan itu dan cocok dengan kelas anak-anaknya."""
    return pengganti_cek.calon(peta, item, rentang, kelas)


_kelas_item = pengganti_cek.kelas_item


def _token(penangan, principal, nama: str, isi: dict):
    return jah.bentuk_token(penangan, principal, nama, isi)


def _izin_view(penangan, principal, guru_map, hari_ini: date) -> dict:
    menunggu = [i for i in guru_izin.izin_menunggu() if i.guru_id in guru_map]
    import guru_kelas
    _disetujui, peta, mentah = _data_izin(hari_ini)
    rentang = guru_kelas.rentang_semua()
    tawar_hidup = gpt.aktif()
    per_sesi = tawar.per_sesi_dari_berkas() if tawar_hidup else {}
    kini = tawar.kini_baku()
    terdampak = [{
        **item,
        "calon": sorted(calon_pengganti(peta, item, rentang, _kelas_item(item)), key=lambda g: guru_map.get(g, "").casefold()),
        "token_ganti": _token(penangan, principal, AKSI_PENGGANTI, {"target_id": item["id"], "target_revisi": item["izin"].id}),
        "token_ulang": _token(penangan, principal, AKSI_ULANG, {"target_id": item["id"], "target_revisi": item["izin"].id}),
        **(tawar.data_sesi(item, per_sesi, guru_map, kini, lambda nama, isi: _token(penangan, principal, nama, isi))
           if tawar_hidup else {}),
    } for item in mentah]
    putus = {i.id: {p: _token(penangan, principal, AKSI_PUTUS, {"target_id": i.id, "target_revisi": p})
                    for p in (guru_izin.PUTUSAN_SETUJU, guru_izin.PUTUSAN_TOLAK)} for i in menunggu}
    return {"menunggu": menunggu, "terdampak": terdampak, "token_putus": putus}


# --- izin: render --------------------------------------------------------------------------------

def _form(token, aksi_nama: str, isi: str, tombol: str, sekunder: bool = False) -> str:
    """Form native; `?aksi=` hanya memilih penangan, keabsahan tetap dari tinjauan bertanda tangan dengan nama sama."""
    if token is None:
        return ""
    kelas = "admin-tombol admin-tombol-sekunder" if sekunder else "admin-tombol"
    return ('<form method="post" action="%s?aksi=%s" class="admin-form-pendek">%s%s<button class="%s" type="submit">%s'
            '</button></form>' % (halaman.RUTE, aksi_nama, vp._hidden(token["csrf"], token["tinjauan"]), isi, kelas,
                                  _e(tombol)))


def _baris_menunggu(i, guru_map, token) -> str:
    aksi_html = _form(token.get(guru_izin.PUTUSAN_SETUJU), AKSI_PUTUS, "", "Setujui") + \
        _form(token.get(guru_izin.PUTUSAN_TOLAK), AKSI_PUTUS, "", "Tolak", sekunder=True)
    return "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        _e(guru_map.get(i.guru_id, "Guru")), _e(halaman.tgl_pendek(date.fromisoformat(i.tanggal))), _e(i.alasan),
        aksi_html)


def _status_teks(status, guru_map) -> str:
    if status is None:
        return "Belum ditangani"
    if status["cara"] == guru_izin.CARA_JADWAL_ULANG:
        return "Jadwal ulang dengan orang tua"
    return "Diganti %s" % guru_map.get(status["guru_id"], "guru")


def _baris_terdampak(item, guru_map) -> str:
    opsi = "".join('<option value="%s">%s</option>' % (_e(g), _e(guru_map.get(g, "Guru"))) for g in item["calon"])
    pilih = ('<label>Guru pengganti<select name="guru_id" required><option value="">Pilih guru kosong</option>%s'
             '</select></label>' % opsi) if item["calon"] else '<p class="admin-meta">Tidak ada guru kosong.</p>'
    aksi_html = (_form(item["token_ganti"], AKSI_PENGGANTI, pilih, COPY_TOMBOL_PENGGANTI) if item["calon"] else pilih) + \
        _form(item["token_ulang"], AKSI_ULANG, "", "Jadwal ulang dengan orang tua", sekunder=True)
    jenis = "Mini Class" if item.get("kelompok_id") else "Private"
    perlu = pengganti_cek.perlu_penanganan(item["status"], item["izin"])
    teks = _status_teks(None if perlu else item["status"], guru_map)
    return "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        _e(guru_map.get(item["izin"].guru_id, "Guru")), _e(waktu_wib(item["mulai"])), _e(jenis),
        _e(teks), aksi_html)


def _izin_html(view, guru_map) -> str:
    menunggu = "".join(_baris_menunggu(i, guru_map, view["token_putus"].get(i.id, {})) for i in view["menunggu"])
    terdampak = "".join(_baris_terdampak(x, guru_map) for x in view["terdampak"])
    return (halaman.tabel_blok("Pengajuan izin dari guru", ("Guru", "Tanggal", "Alasan", "Aksi"), menunggu,
                               "Tidak ada izin yang menunggu.")
            + halaman.tabel_blok("Sesi terdampak izin", ("Guru izin", "Pertemuan", "Jenis", "Status", "Tindakan"),
                                 terdampak, "Tidak ada sesi terdampak.")
            + '<p class="admin-meta">%s</p>' % _e(COPY_KABAR_ORTU))


# --- POST ----------------------------------------------------------------------------------------

def _kini() -> str:
    return alur.waktu_sekarang()


def _post_putus(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_PUTUS)
    aksi.wajib_field(data, frozenset())
    izin_id, putusan = tinjauan["data"].get("target_id"), tinjauan["data"].get("target_revisi")
    if putusan not in (guru_izin.PUTUSAN_SETUJU, guru_izin.PUTUSAN_TOLAK):
        raise ValueError("putusan")
    izin = guru_izin.ambil(izin_id)
    if izin is None or izin.guru_id not in jah.guru_map():
        raise LookupError("izin")
    guru_izin.putus(izin_id, putusan, oleh=principal.id_akun, kini=_kini())


def _item_terdampak(pertemuan_id, izin_id) -> tuple:
    """(item, peta) untuk pertemuan yang benar terdampak izin `izin_id` (dihitung ulang server), selain itu LookupError."""
    return pengganti_cek.item_terdampak(pertemuan_id, izin_id)


def _post_pengganti(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_PENGGANTI)
    tawar_hidup = gpt.aktif()
    # Tawar hidup: tetapkan langsung hanya untuk sesi mendadak dan wajib kotak "guru sudah setuju" (dicek server).
    aksi.wajib_field(data, frozenset({"guru_id", "guru_setuju"}) if tawar_hidup else frozenset({"guru_id"}))
    if tawar_hidup and data["guru_setuju"] != "1":
        raise ValueError("guru_setuju")
    guru = jd.periksa_guru_id(data["guru_id"])
    item, peta = _item_terdampak(tinjauan["data"].get("target_id"), tinjauan["data"].get("target_revisi"))
    import guru_kelas
    if guru not in jah.guru_map() or guru not in calon_pengganti(peta, item, guru_kelas.rentang_semua(), _kelas_item(item)):
        raise jd.JadwalKonflik("guru tidak kosong")
    if tawar_hidup and not pengganti_cek.mendadak(item["mulai"], tawar.kini_baku()):
        raise jd.JadwalKonflik("sesi belum mendadak: tawarkan dulu")
    guru_izin.tetapkan_pengganti(item["id"], izin_id=item["izin"].id, cara=guru_izin.CARA_PENGGANTI, guru_id=guru,
                                 oleh=principal.id_akun, kini=_kini())
    if tawar_hidup:
        _log.warning("pengganti ditetapkan langsung (sesi mendadak, guru setuju menurut admin): pertemuan=%d guru=%s admin=%s",
                     item["id"], guru, principal.id_akun)


def _post_ulang(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_ULANG)
    aksi.wajib_field(data, frozenset())
    item, _peta = _item_terdampak(tinjauan["data"].get("target_id"), tinjauan["data"].get("target_revisi"))
    guru_izin.tetapkan_pengganti(item["id"], izin_id=item["izin"].id, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh=principal.id_akun, kini=_kini())


def _post_kelas(penangan, principal) -> Optional[str]:
    """Simpan kelas diajar; mengembalikan id guru bila form berasal dari detail guru (tinjauan `halaman`=guru)."""
    import guru_kelas
    tinjauan, data = jah._terima(penangan, principal, AKSI_KELAS)
    aksi.wajib_field(data, frozenset({"kelas_min", "kelas_maks"}))
    guru = tinjauan["data"].get("target_id")
    if guru not in jah.guru_map():
        raise LookupError("guru")
    nilai = [data["kelas_min"], data["kelas_maks"]]
    if any(not (type(v) is str and v.isascii() and v.isdigit() and len(v) == 1) for v in nilai):
        raise ValueError("kelas")
    guru_kelas.simpan(guru, int(nilai[0]), int(nilai[1]), oleh=principal.id_akun, kini=_kini())
    return guru if tinjauan["data"].get("halaman") == "guru" else None


def _tujuan_setelah(jenis: Optional[str], guru_asal: Optional[str]) -> str:
    """PRG: kelas diajar dari detail guru kembali ke tab Kelas guru itu; Ketersediaan tetap ke halamannya."""
    if jenis == AKSI_KELAS and guru_asal:
        return guru_ui.alamat_guru(guru_asal) + "&tab=kelas&pesan=kelas"
    return halaman.RUTE


def _post(penangan, principal) -> None:
    jenis = h._query(penangan, diizinkan=frozenset({"aksi"})).get("aksi")
    fungsi = {AKSI_PUTUS: _post_putus, AKSI_PENGGANTI: _post_pengganti, AKSI_ULANG: _post_ulang,
              AKSI_KELAS: _post_kelas}.get(jenis)
    if fungsi is None and jenis in tawar.FUNGSI_POST and gpt.aktif():
        fungsi = lambda penangan, principal: tawar.FUNGSI_POST[jenis](penangan, principal, tawar.kini_baku())  # noqa: E731
    if fungsi is None or (jenis != AKSI_KELAS and not guru_izin_aturan.aktif()):
        raise LookupError("aksi")
    try:
        guru_asal = fungsi(penangan, principal)
    except (dsr.GalatJadwalPrivate, tetap.GalatTetap, gpt.GalatTawaran) as galat:
        raise OSError("izin tidak bisa ditulis") from galat
    h._redirect(penangan, _tujuan_setelah(jenis, guru_asal))


def tangani_get(penangan, jalur) -> bool:
    if jalur != halaman.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not _gerbang():
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def tangani_post(penangan, jalur) -> bool:
    if jalur != halaman.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not _gerbang():
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _post(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True

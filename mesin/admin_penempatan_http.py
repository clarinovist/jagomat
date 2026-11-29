"""Admin Penempatan Murid (`GET`/`POST /admin/kelas/penempatan-murid`, Fase 3-4 sisa mockup, K-A/K-C).

GET: kartu ringkas, cari murid (`?q=` kode murid bebas bentuk / 4 digit terakhir WA orang tua / potongan nama; hasil
dibatasi, nomor tidak pernah dirender), antrean "Perlu admin" (jam pilihan penuh dengan batas hubungi 24 jam, order aktif
tanpa jadwal), log penempatan (+ `?csv=1` tanpa kontak dan tanpa nama), dan langkah murid lama. Non-admin atau gerbang
jadwal tetap mati = 404 identik.

POST (sesi berkuki, CSRF + tinjauan bertanda tangan; id dari TINJAUAN, `?aksi=` hanya memilih penangan):
- `kunci`: admin memilih 2 hari + jam untuk order Private aktif tanpa jadwal -> guru dipilih sistem (`kunci_order`,
  satu transaksi); permintaan terbuka order itu ditutup;
- `tutup`: tandai permintaan "Perlu admin" selesai;
- `ganti_guru`: Private berjadwal, guru baru untuk SEMUA pertemuan yang belum mulai (riwayat append-only
  `sesi_pengganti` cara ganti_guru). Server memeriksa ulang guru aktif dan kosong di semua pertemuan itu. Tugas/periksa
  tetap mengikuti guru penempatan sampai paket berikutnya (batas yang diketahui, dicatat di docs);
- `kode`: buat kode murid untuk anak yang belum punya (murid lama);
- `ganti_paket`: tutup permintaan ganti/jeda paket (K-E) selesai/batal; setelah itu tagihan anak tidak lagi ditahan.
"""
from __future__ import annotations

import csv
import html
import io
import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from typing import List, Mapping, Optional

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_store
import admin_store_core
import admin_verifikasi_pages as vp
import database
import ganti_paket
import guru_izin
import guru_jadwal_tetap_aturan as aturan_tetap
import jadwal_admin_http as jah
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_store as js
import kapasitas
import kapasitas_baca as kb
import kelas_dasar as kd
import kode_murid
import penempatan_baca as pb
import pesanan_alur as alur
from pesanan_transfer_pages import waktu_wib

_log = logging.getLogger(__name__)
RUTE = "/admin/kelas/penempatan-murid"
SEKSI = "kelas_belajar"
JUDUL = "Penempatan murid"
SUBJUDUL = "Cari murid, tangani yang perlu admin, dan lihat siapa ditempatkan ke guru mana."
AKSI_KUNCI, AKSI_TUTUP, AKSI_GANTI, AKSI_KODE = "kunci", "tutup", "ganti_guru", "kode"
AKSI_PAKET = "ganti_paket"
_NAMA_TINJAUAN = {AKSI_KUNCI: "penempatan_kunci", AKSI_TUTUP: "penempatan_tutup", AKSI_GANTI: "penempatan_ganti_guru",
                  AKSI_KODE: "penempatan_kode", AKSI_PAKET: "penempatan_ganti_paket"}
COPY_ISIAN = "Isian tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang diubah."
COPY_KONFLIK = "Jadwal sudah berubah atau jam itu penuh. Muat ulang halaman; tidak ada yang diubah."
COPY_LAYANAN = "Belum bisa disimpan sekarang. Coba lagi beberapa saat; tidak ada yang diubah."
COPY_MURID_LAMA = ("Murid lama (daftar lewat WhatsApp): 1) daftarkan akun anak + nomor WhatsApp orang tua di "
                   "Pendaftaran; 2) buat kode murid dari hasil cari di bawah bila belum ada; 3) buat tagihan paket dan "
                   "setujui pembayarannya di Paket belajar; 4) kunci jadwalnya dari antrean Perlu admin di halaman ini.")
_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError, dsr.GalatJadwalPrivate)
NAMA_PAKET = {"private": "Private", "mini": "Mini Class"}


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _kini() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _token(penangan, principal, aksi_nama: str, isi: dict):
    return jah.bentuk_token(penangan, principal, _NAMA_TINJAUAN[aksi_nama], isi)


def _form(token, aksi_nama: str, isi: str, tombol: str, sekunder: bool = False) -> str:
    if token is None:
        return ""
    kelas = "admin-tombol admin-tombol-sekunder" if sekunder else "admin-tombol"
    return ('<form method="post" action="%s?aksi=%s" class="admin-form-pendek">%s%s<button class="%s" type="submit">'
            '%s</button></form>' % (RUTE, aksi_nama, vp._hidden(token["csrf"], token["tinjauan"]), isi, kelas,
                                    _e(tombol)))


# --- GET -----------------------------------------------------------------------------------------

def _guru_label(p: Optional[Mapping], guru_map, kelompok_nama=None) -> str:
    if p is None:
        return "Belum ditempatkan"
    if p.get("kelompok_id"):
        return "Mini: %s" % (kelompok_nama or "kelompok")
    return guru_map.get(p.get("guru_id"), "Guru tidak aktif")


def _stat(orders, antrean, log, kini) -> str:
    batas = (datetime.strptime(kini, pb.FORMAT) - timedelta(days=7)).strftime(pb.FORMAT)
    baru = [x for x in log if x["dibuat"] >= batas]
    oto_n = sum(1 for x in baru if x["asal"] == pb.ASAL_ORANG_TUA)
    sel = [("Murid berpaket aktif", len(orders), "paket lunas dalam masa akses"),
           ("Perlu admin", len(antrean), "jam penuh / belum berjadwal"),
           ("Ditempatkan 7 hari", len(baru), "%d otomatis" % oto_n),
           ("Belum berjadwal", sum(1 for o in orders if o["penempatan"] is None), "order aktif")]
    return '<div class="admin-grid-stat">%s</div>' % "".join(
        '<section class="admin-stat"><h2>%s</h2><div><strong>%d</strong><span>%s</span></div></section>'
        % (_e(a), b, _e(c)) for a, b, c in sel)


def _pilihan_order(kon, oid: str, kini: str):
    peta = oto._peta_di(kon, kini, oid)
    return oto.hitung_pilihan(peta, js._batas_akses_order(kon, oid), kini)


def _baris_antrean(penangan, principal, kon, item, ident, kini) -> str:
    info = ident.get(item["siswa_id"], {"nama": "Anak", "kode": None})
    aksi_html = ""
    if item["paket"] == "private":
        pilihan = [p for p in _pilihan_order(kon, item["order_id"], kini) if p.status != oto.STATUS_PENUH]
        if pilihan:
            opsi = "".join('<option value="%s">%s%s</option>' % (_e(p.kode), _e(p.label),
                                                                 " (hampir habis)" if p.status == oto.STATUS_HAMPIR
                                                                 else "") for p in pilihan)
            aksi_html += _form(_token(penangan, principal, AKSI_KUNCI, {"target_id": item["order_id"]}), AKSI_KUNCI,
                               '<label>Hari &amp; jam<select name="pilihan" required>%s</select></label>' % opsi,
                               "Kunci jadwal (guru dipilih sistem)")
        else:
            aksi_html += '<p class="admin-meta">Tidak ada jam guru kosong; isi jadwal tetap guru atau hubungi orang tua.</p>'
    else:
        aksi_html += '<a class="admin-tautan" href="/admin/kelas/kelompok">Tempatkan ke kelompok</a>'
    if item["minta_id"]:
        aksi_html += _form(_token(penangan, principal, AKSI_TUTUP, {"target_id": item["minta_id"]}), AKSI_TUTUP, "",
                           "Tandai selesai", sekunder=True)
    batas = "Hubungi sebelum %s" % waktu_wib(item["batas"]) if item["batas"] else ""
    return "<tr><td>%s<br><span class=\"admin-meta\">%s</span></td><td>%s</td><td>%s<br><span class=\"admin-meta\">%s" \
           "</span></td><td>%s</td></tr>" % (_e(info["nama"]), _e(info["kode"] or "tanpa kode"),
                                           _e(NAMA_PAKET.get(item["paket"], item["paket"])), _e(item["alasan"]),
                                           _e(batas), aksi_html)


def _calon_ganti(kon, order_id: str, guru_kini: Optional[str], kini: str) -> List[str]:
    sesi = pb.sesi_mendatang_order(kon, order_id, kini)
    if not sesi:
        return []
    awal = jd.tanggal_wib(sesi[0]["mulai"])
    akhir = jd.tanggal_wib(sesi[-1]["mulai"]) + timedelta(days=1)
    peta, _gm, _s = kb.baca(awal, akhir, kon=kon)
    calon = kapasitas.guru_kosong_semua(peta, [s["mulai"] for s in sesi], sesi[0]["menit"])
    import guru_kelas
    rentang, kelas = guru_kelas.rentang_semua(), guru_kelas.kelas_order(kon, order_id)
    return sorted(g for g in calon if g != guru_kini and guru_kelas.cocok(rentang, g, kelas))


def _baris_cari(penangan, principal, kon, sid, ident, orders_per_siswa, guru_map, kini) -> str:
    info = ident.get(sid, {"nama": "Anak", "kode": None})
    o = orders_per_siswa.get(sid)
    aksi_html = ""
    if info["kode"] is None:
        aksi_html += _form(_token(penangan, principal, AKSI_KODE, {"target_id": sid}), AKSI_KODE, "", "Buat kode murid",
                           sekunder=True)
    status = "Tanpa paket aktif"
    if o is not None:
        p = o["penempatan"]
        status = "%s &middot; %s" % (_e(NAMA_PAKET.get(o["paket"], o["paket"])), _e(_guru_label(p, guru_map)))
        if p is not None and p.get("guru_id"):
            calon = _calon_ganti(kon, o["order_id"], p["guru_id"], kini)
            if calon:
                opsi = "".join('<option value="%s">%s</option>' % (_e(g), _e(guru_map.get(g, "Guru"))) for g in calon)
                aksi_html += _form(_token(penangan, principal, AKSI_GANTI, {"target_id": o["order_id"]}), AKSI_GANTI,
                                   '<label>Guru baru<select name="guru_id" required>%s</select></label>' % opsi,
                                   "Ganti guru mulai sesi berikutnya")
    return "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        _e(info["kode"] or "—"), _e(info["nama"]), status, aksi_html)


def _bagian_cari(penangan, principal, kon, q, orders, guru_map, kini) -> str:
    form = ('<form method="get" action="%s" class="admin-form-cari"><label>Cari murid<input type="search" name="q" '
            'maxlength="40" value="%s" placeholder="JM-K7P-4QX, nama, atau 4 digit akhir WhatsApp"></label>'
            '<button class="admin-tombol" type="submit">Cari</button></form>' % (RUTE, _e(q or "")))
    if not q:
        return '<section class="admin-kartu"><h2>Cari murid</h2>%s</section>' % form
    ids = pb.cari(q, orders)
    ident = pb.identitas(ids)
    per = {}
    for o in orders:
        per.setdefault(o["siswa_id"], o)
    baris = "".join(_baris_cari(penangan, principal, kon, sid, ident, per, guru_map, kini) for sid in ids)
    return '<section class="admin-kartu"><h2>Cari murid</h2>%s</section>%s' % (
        form, vp._tabel("Hasil cari", ("Kode murid", "Nama", "Paket & guru", "Aksi"), baris, "Tidak ada yang cocok."))


def _bagian_ganti_paket(penangan, principal) -> str:
    """Permintaan ganti/jeda paket terbuka (K-E): selama terbuka tagihan berikut anak itu ditahan."""
    if not ganti_paket.aktif():
        return ""
    daftar = ganti_paket.terbuka_semua()
    ident = pb.identitas(p.siswa_id for p in daftar)
    baris = []
    for p in daftar:
        info = ident.get(p.siswa_id, {"nama": "Anak", "kode": None})
        aksi_html = "".join(_form(_token(penangan, principal, AKSI_PAKET, {"target_id": p.id, "target_revisi": hasil}),
                                  AKSI_PAKET, "", label, sekunder=(hasil == "batal"))
                            for hasil, label in (("selesai", "Selesai (tagihan dibuka lagi)"), ("batal", "Batal")))
        baris.append("<tr><td>%s<br><span class=\"admin-meta\">%s</span></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            _e(info["nama"]), _e(info["kode"] or "tanpa kode"), _e(p.label), _e(waktu_wib(p.dibuat)), aksi_html))
    return vp._tabel("Permintaan ganti paket (tagihan berikut ditahan)", ("Murid", "Permintaan", "Sejak", "Tindakan"),
                     "".join(baris), "Tidak ada permintaan ganti paket.")


def _bagian_log(log, ident, guru_map) -> str:
    baris = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        _e(waktu_wib(x["dibuat"])), _e(ident.get(x["siswa_id"], {}).get("kode") or "—"),
        _e(NAMA_PAKET.get(x["paket"], x["paket"])),
        _e(_guru_label(x, guru_map, x.get("nama_kelompok"))), _e(x["asal"])) for x in log)
    return vp._tabel("Log penempatan", ("Waktu", "Kode murid", "Paket", "Guru / kelompok", "Asal"), baris,
                     "Belum ada penempatan.") + \
        '<p><a class="admin-tautan" href="%s?csv=1">Unduh log (CSV, tanpa kontak)</a></p>' % RUTE


def _halaman(penangan, principal, q) -> str:
    kini = _kini()
    guru_map = jah.guru_map()
    with js.buka(admin_store.BAWAAN) as kon:
        orders = pb.order_aktif(kon, kini)
        antrean = pb.perlu_admin(orders, kini)
        log = pb.log_penempatan(kon, kini)
        ident = pb.identitas([o["siswa_id"] for o in orders] + [x["siswa_id"] for x in log])
        baris_antrean = "".join(_baris_antrean(penangan, principal, kon, x, ident, kini) for x in antrean)
        cari_html = _bagian_cari(penangan, principal, kon, q, orders, guru_map, kini)
    return (_stat(orders, antrean, log, kini)
            + '<section class="admin-kartu"><p class="admin-meta">%s</p></section>' % _e(COPY_MURID_LAMA)
            + cari_html
            + vp._tabel("Perlu admin", ("Murid", "Paket", "Alasan", "Tindakan"), baris_antrean,
                        "Tidak ada yang perlu ditangani.")
            + _bagian_ganti_paket(penangan, principal)
            + _bagian_log(log, ident, guru_map))


def _csv() -> bytes:
    kini = _kini()
    guru_map = jah.guru_map()
    with js.buka(admin_store.BAWAAN) as kon:
        log = pb.log_penempatan(kon, kini)
    ident = pb.identitas([x["siswa_id"] for x in log])
    keluar = io.StringIO()
    tulis = csv.writer(keluar)
    tulis.writerow(["waktu_utc", "kode_murid", "paket", "guru_atau_kelompok", "asal"])
    for x in log:
        tulis.writerow([_sel_csv(v) for v in [x["dibuat"], ident.get(x["siswa_id"], {}).get("kode") or "",
                        NAMA_PAKET.get(x["paket"], x["paket"]), _guru_label(x, guru_map, x.get("nama_kelompok")),
                        x["asal"]]])
    return keluar.getvalue().encode("utf-8")


def _sel_csv(nilai) -> str:
    """Netralkan sel yang bisa dibaca sebagai rumus oleh aplikasi lembar kerja."""
    teks = str(nilai)
    return "'" + teks if teks[:1] in ("=", "+", "-", "@") else teks


def _kirim(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(principal, SEKSI, isi, penangan=penangan, skrip=True, judul=JUDUL,
                                               subjudul=SUBJUDUL), kode, skrip=True)


def _kirim_csv(penangan, isi: bytes) -> None:
    penangan.send_response(200)
    penangan.send_header("Content-Type", "text/csv; charset=utf-8")
    penangan.send_header("Content-Disposition", 'attachment; filename="log-penempatan.csv"')
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("X-Content-Type-Options", "nosniff")
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.end_headers()
    penangan.wfile.write(isi)


def _get(penangan, principal) -> None:
    try:
        kueri = h._query(penangan, diizinkan=frozenset({"q", "csv"}))
    except ValueError:
        return h._tidak_ada(penangan)
    if kueri.get("csv") not in (None, "1"):
        return h._tidak_ada(penangan)
    try:
        if kueri.get("csv") == "1":
            return _kirim_csv(penangan, _csv())
        isi = _halaman(penangan, principal, kueri.get("q"))
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA as galat:
        _log.warning("penempatan murid tidak terbaca: %s", type(galat).__name__)
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    _kirim(penangan, principal, isi)


# --- POST ----------------------------------------------------------------------------------------

def _post_kunci(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_KUNCI])
    aksi.wajib_field(data, frozenset({"pilihan"}))
    oid = kd.periksa_order_id(tinjauan["data"].get("target_id"))
    kini = _kini()
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oto.kunci_order(kon, oid, data["pilihan"], kini, aktor=principal.id_akun)
    oto.tutup_minta_order(oid, oleh=principal.id_akun, kini=kini)


def _post_tutup(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_TUTUP])
    aksi.wajib_field(data, frozenset())
    oto.tutup_minta_admin(tinjauan["data"].get("target_id"), oleh=principal.id_akun, kini=_kini())


def _post_ganti(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_GANTI])
    aksi.wajib_field(data, frozenset({"guru_id"}))
    oid = kd.periksa_order_id(tinjauan["data"].get("target_id"))
    guru = jd.periksa_guru_id(data["guru_id"])
    kini = _kini()
    with js.buka(admin_store.BAWAAN) as kon:
        p = kon.execute("SELECT guru_id FROM jadwal_penempatan WHERE order_id=? AND kelompok_id IS NULL",
                        (oid,)).fetchone()
        if p is None or not any(o["order_id"] == oid for o in pb.order_aktif(kon, kini)):
            raise LookupError("order")
        sesi = pb.sesi_mendatang_order(kon, oid, kini)
        if guru not in jah.guru_map() or guru not in _calon_ganti(kon, oid, p["guru_id"], kini):
            raise jd.JadwalKonflik("guru tidak kosong")
    guru_izin.tetapkan_banyak([s["id"] for s in sesi], cara=guru_izin.CARA_GANTI_GURU, guru_id=guru,
                              oleh=principal.id_akun, kini=kini)


def _post_kode(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_KODE])
    aksi.wajib_field(data, frozenset())
    sid = tinjauan["data"].get("target_id")
    if type(sid) is not int or sid < 1:
        raise ValueError("siswa")
    with closing(sqlite3.connect(database.BAWAAN, timeout=5, isolation_level=None)) as kon:
        kon.execute("PRAGMA foreign_keys = ON")
        kon.execute("BEGIN IMMEDIATE")
        try:
            if kon.execute("SELECT 1 FROM siswa WHERE id=?", (sid,)).fetchone() is None:
                raise LookupError("siswa")
            kode_murid.pastikan(kon, sid, _kini())
            kon.execute("COMMIT")
        except BaseException:
            kon.execute("ROLLBACK")
            raise


def _post_paket(penangan, principal) -> None:
    if not ganti_paket.aktif():
        raise LookupError("sakelar")
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_PAKET])
    aksi.wajib_field(data, frozenset())
    ganti_paket.tutup(tinjauan["data"].get("target_id"), tinjauan["data"].get("target_revisi"),
                      oleh=principal.id_akun, kini=_kini())


_POST = {AKSI_KUNCI: _post_kunci, AKSI_TUTUP: _post_tutup, AKSI_GANTI: _post_ganti, AKSI_KODE: _post_kode,
         AKSI_PAKET: _post_paket}


def _post(penangan, principal) -> None:
    fungsi = _POST.get(h._query(penangan, diizinkan=frozenset({"aksi"})).get("aksi"))
    if fungsi is None:
        raise LookupError("aksi")
    try:
        fungsi(penangan, principal)
    except dsr.GalatJadwalPrivate as galat:
        raise OSError("penempatan tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE)


def _gerbang() -> bool:
    return aturan_tetap.guru_jadwal_tetap_aktif()


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not _gerbang():
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def tangani_post(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not _gerbang():
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _post(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True

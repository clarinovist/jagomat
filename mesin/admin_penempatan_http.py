"""Admin Penempatan Murid (`GET`/`POST /admin/kelas/penempatan-murid`, Fase 3-4 sisa mockup, K-A/K-C).

GET: kartu bulan ini, cari murid (`?q=` kode murid bebas bentuk / 4 digit terakhir WA orang tua / potongan nama; hasil
dibatasi, nomor tidak pernah dirender), antrean "Perlu admin" (jam pilihan penuh dengan batas hubungi 24 jam, order aktif
tanpa jadwal, usul pindah), log penempatan bulan ini (`?asal=semua|otomatis|admin`; `?csv=1` = unduhan log yang sama (bulan ini, sesuai `asal`, semua baris) tanpa kontak dan tanpa nama), dan langkah murid lama. Non-admin atau gerbang jadwal tetap mati = 404 identik. Modul ini membaca data dan
membuat token; HTML ada di `admin_penempatan_pages`.

POST (sesi berkuki, CSRF + tinjauan bertanda tangan; id dari TINJAUAN, `?aksi=` hanya memilih penangan):
- `kunci`: admin memilih 2 hari + jam untuk order Private aktif tanpa jadwal -> guru dipilih sistem, atau guru pilihan
  admin (`guru_id` opsional, dicek ulang di `kunci_order` dalam satu transaksi); permintaan terbuka order itu ditutup;
- `tutup`: tandai permintaan "Perlu admin" selesai;
- `ganti_guru`: Private berjadwal, guru baru untuk SEMUA pertemuan yang belum mulai (riwayat append-only
  `sesi_pengganti` cara ganti_guru). Server memeriksa ulang guru aktif dan kosong di semua pertemuan itu. Tugas/periksa
  tetap mengikuti guru penempatan sampai paket berikutnya (batas yang diketahui, dicatat di docs);
- `kode`: buat kode murid untuk anak yang belum punya (murid lama).
(Aksi `ganti_paket` dihapus 2 Des 2026 bersama mekanisme tahan tagihan, keputusan Pemilik K-C = i.)
"""
from __future__ import annotations

import csv
import io
import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import List, Mapping, Optional

import admin_http as h
import admin_hari_ini as hari
import admin_pembayaran_semua as bayar_semua
import admin_penempatan_calon as calon_jam
import admin_penempatan_pages as pages
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_store
import admin_store_core
import database
import guru_izin
import guru_jadwal_tetap_aturan as aturan_tetap
import guru_kelas
import guru_murid_baca
import jadwal_admin_http as jah
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_tawar_pages as tawar_ui
import jadwal_store as js
import kapasitas
import kapasitas_baca as kb
import kelas_admin_pages as kelas_ui
import kelas_dasar as kd
import lembaga_store as toko
import kelas_peserta
import kode_murid
import kontak_nama
import learning_profile as lp
import penempatan_baca as pb
import pesanan_alur as alur
from pesanan_transfer_pages import waktu_wib

_log = logging.getLogger(__name__)
RUTE = pages.RUTE
_TANPA_GANTI: Mapping = MappingProxyType({})  # riwayat ganti guru kosong (beda dengan None = tak terbaca)
SEKSI = "penempatan"
JUDUL = "Penempatan & peserta"
SUBJUDUL = "Siapa ditempatkan ke guru mana, dan siapa yang perlu ditangani admin."
AKSI_KUNCI, AKSI_TUTUP, AKSI_GANTI, AKSI_KODE = pages.AKSI_KUNCI, pages.AKSI_TUTUP, pages.AKSI_GANTI, pages.AKSI_KODE
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
WIB_JAM = 7
BULAN_PANJANG = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
                 "November", "Desember")
_NAMA_TINJAUAN = {AKSI_KUNCI: "penempatan_kunci", AKSI_TUTUP: "penempatan_tutup", AKSI_GANTI: "penempatan_ganti_guru",
                  AKSI_KODE: "penempatan_kode"}
COPY_ISIAN = "Isian tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang diubah."
COPY_KONFLIK = "Jadwal sudah berubah atau jam itu penuh. Muat ulang halaman; tidak ada yang diubah."
COPY_LAYANAN = "Belum bisa disimpan sekarang. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError, dsr.GalatJadwalPrivate)
NAMA_PAKET = pages.NAMA_PAKET
_JENIS = {
    pb.JENIS_JAM_PENUH: ("penuh", "Jam penuh"),
    pb.JENIS_BELUM: ("belum", "Belum berjadwal"),
    pb.JENIS_USUL: ("usul", "Usul pindah dari guru"),
}


def _kini() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _token(penangan, principal, aksi_nama: str, isi: dict):
    return jah.bentuk_token(penangan, principal, _NAMA_TINJAUAN[aksi_nama], isi)


def _label_kelas(kelas) -> str:
    return "" if kelas is None else lp.label_kelas_sekolah(kelas)


def _label_rentang(rentang) -> str:
    if rentang is None:
        return ""
    awal, akhir = rentang
    return "Kelas %d" % awal if awal == akhir else "Kelas %d–%d" % (awal, akhir)


def _info(ctx: dict, sid: int) -> dict:
    return ctx["ident"].get(sid, {"nama": "Anak", "kode": None, "kelas": None})


def _pilihan_order(kon, oid: str, kini: str):
    peta = oto._peta_di(kon, kini, oid)
    return oto.hitung_pilihan(peta, js._batas_akses_order(kon, oid), kini)


def _calon_ganti(kon, order_id: str, guru_kini: Optional[str], kini: str) -> List[str]:
    sesi = pb.sesi_mendatang_order(kon, order_id, kini)
    if not sesi:
        return []
    awal = jd.tanggal_wib(sesi[0]["mulai"])
    akhir = jd.tanggal_wib(sesi[-1]["mulai"]) + timedelta(days=1)
    # Pertemuan order ini sendiri bukan bentrok: guru yang sudah menggantikan satu sesinya tetap boleh mengambil semuanya.
    lain = [s for s in kb.sesi_semua(kon) if s["order_id"] != order_id]
    peta, _gm, _s = kb.baca(awal, akhir, sesi=lain, kon=kon)
    calon = kapasitas.guru_kosong_semua(peta, [s["mulai"] for s in sesi], sesi[0]["menit"])
    rentang, kelas = guru_kelas.rentang_semua(), guru_kelas.kelas_order(kon, order_id)
    return sorted(g for g in calon if g != guru_kini and guru_kelas.cocok(rentang, g, kelas))


# --- view-model GET ------------------------------------------------------------------------------

def _guru_penempatan(ctx: dict, p: Optional[dict]) -> str:
    if p is None:
        return ""
    if p.get("kelompok_id"):
        return "Kelompok Mini"
    return ctx["guru"].get(p.get("guru_id"), "Guru tidak aktif")


def _guru_kini(pemegang: Optional[dict], order_id: str, guru_awal: Optional[str]) -> Optional[str]:
    """Guru pemegang order Private sekarang; None bila riwayat ganti guru tak terbaca (`pemegang` None)."""
    return None if pemegang is None else pemegang.get(order_id, guru_awal)


def _guru_detail(ctx: dict, o: dict) -> tuple:
    """(nama guru yang tampil di kartu, label kelas ajarnya) menurut pemegang sekarang."""
    p = o["penempatan"]
    if p is None or p.get("kelompok_id"):
        return _guru_penempatan(ctx, p), ""
    guru = _guru_kini(ctx["pemegang"], o["order_id"], p.get("guru_id"))
    if guru is None:
        return pages.STRIP_KOSONG, ""
    return ctx["guru"].get(guru, "Guru tidak aktif"), _label_rentang(ctx["rentang"].get(guru))


def _riwayat(ctx: dict, o: dict) -> List[str]:
    butir = []
    p = o["penempatan"]
    if p is not None:
        butir.append((p["dibuat"], "Ditempatkan ke %s" % _guru_penempatan(ctx, p)))
    ganti = ctx["ganti"].get(o["order_id"])
    if ganti is not None:
        butir.append((ganti, "Guru diganti admin"))
    return ["%s · %s" % (pages.waktu_pendek(w), t) for w, t in sorted(butir)]


def _ganti_vm(ctx: dict, o: dict) -> Optional[dict]:
    p = o["penempatan"]
    if p is None or not p.get("guru_id") or p.get("kelompok_id"):
        return None
    guru_kini = _guru_kini(ctx["pemegang"], o["order_id"], p["guru_id"])
    if guru_kini is None:  # riwayat tak terbaca: pemegang tidak pasti, alat ganti tidak ditawarkan
        return None
    if not pb.sesi_mendatang_order(ctx["kon"], o["order_id"], ctx["kini"]):
        return None
    calon = _calon_ganti(ctx["kon"], o["order_id"], guru_kini, ctx["kini"])
    if not calon:
        return {"token": None, "calon": []}  # halaman menyebut alasannya, bukan menyembunyikan alat ganti
    token = _token(ctx["penangan"], ctx["principal"], AKSI_GANTI, {"target_id": o["order_id"]})
    return {"token": token, "calon": [(g, ctx["guru"].get(g, "Guru")) for g in calon]}


def _detail_order(ctx: dict, o: dict) -> dict:
    p = o["penempatan"]
    kunci = p.get("kelompok_id") or o["order_id"] if p else o["order_id"]
    jad = ctx["jadwal"].get(kunci, {})
    total = jad.get("total", 0)
    guru, guru_kelas_ajar = _guru_detail(ctx, o)
    return {
        "paket": NAMA_PAKET.get(o["paket"], o["paket"]),
        "sesi": "%d dari %d sesi sudah lewat" % (jad.get("lewat", 0), total) if total else "",
        "guru": guru,
        "guru_kelas": guru_kelas_ajar,
        "jadwal": jad.get("jadwal", ""),
        "riwayat": _riwayat(ctx, o),
        "ganti": _ganti_vm(ctx, o),
    }


def _murid(ctx: dict, sid: int, per_siswa: dict) -> dict:
    info = _info(ctx, sid)
    kode = info["kode"]
    vm = {"kode": kode, "nama": info["nama"], "kelas": _label_kelas(info["kelas"]), "paket": "", "sesi": "",
          "guru": "", "guru_kelas": "", "jadwal": "", "riwayat": [], "ganti": None,
          "ortu": "",
          "token_kode": None if kode else _token(ctx["penangan"], ctx["principal"], AKSI_KODE, {"target_id": sid})}
    o = per_siswa.get(sid)
    return vm if o is None else {**vm, **_detail_order(ctx, o), "ortu": _ortu_tampil(ctx, o["akun_id"])}


def _pilihan_kasus(ctx: dict, item: dict):
    """(pilihan, tanpa_jam, token_kunci): hanya order Private yang belum berjadwal dan bukan usul."""
    belum = item["paket"] == "private" and item["penempatan"] is None and item["jenis"] != pb.JENIS_USUL
    if not belum:
        return [], False, None
    pilihan = [{"kode": p.kode, "label": p.label, "penuh": p.status == oto.STATUS_PENUH,
                "hampir": p.status == oto.STATUS_HAMPIR} for p in _pilihan_order(ctx["kon"], item["order_id"], ctx["kini"])]
    bisa = any(not p["penuh"] for p in pilihan)
    token = _token(ctx["penangan"], ctx["principal"], AKSI_KUNCI, {"target_id": item["order_id"]}) if bisa else None
    return pilihan, not bisa, token


def _ortu_tampil(ctx: dict, akun_id: str) -> str:
    """'Nama · ••••1234' untuk kartu admin; kosong bila nama atau nomor belum ada."""
    nama = ctx["ortu"].get(akun_id)
    nomor = ctx["kontak_wa"].get(akun_id)
    return kontak_nama.samar_nama_wa(nama, nomor) if nama and nomor else ""


def _wa_pilihan(nomor: str, nama: str, paket: str, pilihan: List[dict]) -> str:
    """Tautan wa.me berisi pilihan jam yang sedang penuh, untuk dikirim admin ke orang tua (mockup Penempatan)."""
    label = ", ".join(p["label"] for p in pilihan) or "belum ada jam"
    teks = ("Halo Ayah/Bunda %s, jadwal %s %s belum bisa kami kunci karena semua pilihan jam sedang penuh: %s. "
            "Mohon balas hari dan jam yang cocok, atau tunggu slot baru dari kami." % (nama, paket, nama, label))
    import wa_antrean
    return wa_antrean.tautan_wa(nomor, teks)


def _calon_kunci(ctx: dict, item: dict, token_kunci) -> List[dict]:
    """Guru pilihan admin untuk form kunci (urut jam kosong pekan ini) dengan jam spesifiknya; kosong bila form kunci tidak tampil.

    Guru belum masuk lembaga yang tidak ada di calon ditaruh sesudahnya sebagai radio mati (mockup).
    """
    if token_kunci is None:
        return []
    kon, oid, kini = ctx["kon"], item["order_id"], ctx["kini"]
    jam = calon_jam.jam_per_calon(kon, oid, kini, _pilihan_order(kon, oid, kini))
    manual = oto.calon_manual(kon, oid, kini)
    calon = [{"id": g, "nama": ctx["guru"].get(g, "Guru"), "kelas": _label_rentang(ctx["rentang"].get(g)),
              "kosong_menit": menit, "jam": jam.get(g, [])}
             for g, menit in manual]
    return calon + _belum_lembaga(ctx, frozenset(g for g, _menit in manual))


def _belum_lembaga(ctx: dict, sudah_calon: frozenset) -> List[dict]:
    """Guru aktif yang belum masuk lembaga dan belum ada di calon: radio mati "belum masuk lembaga".

    `terikat` None (baca lembaga gagal) tidak menambah apa pun.
    """
    terikat = ctx.get("terikat")
    if terikat is None:
        return []
    return [{"nama": nama, "belum_lembaga": True}
            for g, nama in sorted(ctx["guru"].items(), key=lambda pasangan: pasangan[1])
            if nama not in terikat and g not in sudah_calon]


def _nama_terikat() -> Optional[frozenset]:
    """Nama guru yang sudah masuk lembaga (baca saja). None bila tidak terbaca."""
    try:
        with database.buka() as kon:
            return toko.guru_terikat(kon)
    except (sqlite3.Error, OSError) as galat:
        _log.warning("daftar guru lembaga tidak terbaca: %s", type(galat).__name__)
        return None


def _tawar_minta(ctx: dict, item: dict, pilihan: list, tanpa_jam: bool):
    """Form "Tawarkan jam ini" untuk jam penuh: hanya kode grid yang tidak penuh. None bila tak ada (tautan lama dipakai)."""
    if item["jenis"] != pb.JENIS_JAM_PENUH or item["minta_id"] is None or tanpa_jam:
        return None
    token = jah.bentuk_token(ctx["penangan"], ctx["principal"], tawar_ui.AKSI_TAWAR_MINTA,
                             {"target_id": item["minta_id"]})
    if token is None:
        return None
    return {"id": item["minta_id"], "pilihan": [p for p in pilihan if not p["penuh"]], "token": token}


def _tautan_kelompok(item: dict) -> str:
    """Tujuan "Tempatkan ke kelompok" untuk kasus Mini yang BELUM ditempatkan: detail order yang memuat form kelompok.

    Private dan usul pindah dari guru (anak sudah ditempatkan; pindah lewat detail kelompok) tanpa tautan.
    """
    if item["paket"] == "private" or item["jenis"] == pb.JENIS_USUL:
        return ""
    return "%s?order=%s" % (kelas_ui.RUTE_VERIFIKASI, kd.periksa_order_id(item["order_id"]))


def _kasus(ctx: dict, item: dict) -> dict:
    info = _info(ctx, item["siswa_id"])
    jenis_kelas, jenis_label = _JENIS[item["jenis"]]
    pilihan, tanpa_jam, token_kunci = _pilihan_kasus(ctx, item)
    nomor = ctx["kontak_wa"].get(item["akun_id"])
    wa_pilihan = (_wa_pilihan(nomor, info["nama"], NAMA_PAKET.get(item["paket"], item["paket"]), pilihan)
                  if tanpa_jam and nomor else "")
    return {
        "jenis_kelas": jenis_kelas, "jenis_label": jenis_label, "nama": info["nama"],
        "kelas": _label_kelas(info["kelas"]), "kelas_angka": info["kelas"], "kode": info["kode"],
        "paket": NAMA_PAKET.get(item["paket"], item["paket"]), "alasan": item["alasan"],
        "batas": waktu_wib(item["batas"]) if item["batas"] else "", "pilihan": pilihan, "tanpa_jam": tanpa_jam,
        "token_kunci": token_kunci, "calon": _calon_kunci(ctx, item, token_kunci),
        "href_kelompok": _tautan_kelompok(item), "wa_pilihan": wa_pilihan,
        "tawar_minta": _tawar_minta(ctx, item, pilihan, tanpa_jam),
        "ortu": _ortu_tampil(ctx, item["akun_id"]),
        "token_tutup": (_token(ctx["penangan"], ctx["principal"], AKSI_TUTUP, {"target_id": item["minta_id"]})
                        if item["minta_id"] else None),
    }


def _log_baris(ctx: dict, x: dict) -> dict:
    info = _info(ctx, x["siswa_id"])
    kunci = x.get("kelompok_id") or x["order_id"]
    return {
        "waktu": x["dibuat"], "kode": info["kode"], "nama": info["nama"], "kelas": _label_kelas(info["kelas"]),
        "paket": NAMA_PAKET.get(x["paket"], x["paket"]), "jadwal": ctx["jadwal"].get(kunci, {}).get("jadwal", ""),
        "guru": ("Kelompok Mini: %s" % (x.get("nama_kelompok") or "kelompok") if x.get("kelompok_id")
                 else ctx["guru"].get(x["guru_id"], "Guru tidak aktif")),
        "guru_kelas": _label_rentang(ctx["rentang"].get(x["guru_id"])) if x.get("guru_id") else "",
        "oleh_otomatis": x["asal"] == pb.ASAL_ORANG_TUA,
    }


def _stat(kon, kini: str, antrean: int) -> dict:
    s = pb.statistik_bulan(kon, kini)
    return {"total": s["total"], "otomatis": s["otomatis"], "persen": pb.persen_otomatis(s["otomatis"], s["total"]),
            "antrean": antrean, "ganti": pb.ganti_guru_bulan(kon, kini), "sejak": pages.label_awal_bulan(kini)}


def _siswa_terkait(orders: List[dict], log: List[dict], cari_ids: List[int]) -> List[int]:
    return [o["siswa_id"] for o in orders] + [x["siswa_id"] for x in log] + list(cari_ids)


def _jadwal_semua(kon, orders: List[dict], log: List[dict], kini: str) -> dict:
    """{order_id atau kelompok_id: {jadwal, lewat, total}} dengan dua kueri batch. Termasuk order yang sudah tidak aktif
    tetapi punya penempatan bulan ini (baris log), supaya kolom Jadwal tidak kosong."""
    order_ids = {o["order_id"] for o in orders} | {x["order_id"] for x in log if not x.get("kelompok_id")}
    kelompok = {x["kelompok_id"] for x in log if x.get("kelompok_id")}
    kelompok |= {o["penempatan"]["kelompok_id"] for o in orders
                 if o["penempatan"] and o["penempatan"].get("kelompok_id")}
    jadwal = pb.ringkas_pertemuan(kon, "order_id", sorted(order_ids), kini)
    jadwal.update(pb.ringkas_pertemuan(kon, "kelompok_id", kelompok, kini))
    return jadwal


def _murid_hasil(ctx: dict, cari_ids: List[int], orders: List[dict]) -> List[dict]:
    per_siswa: dict = {}
    for o in orders:
        per_siswa.setdefault(o["siswa_id"], o)
    return [_murid(ctx, sid, per_siswa) for sid in cari_ids]


def _murid_baru(ctx: dict, orders: List[dict]) -> dict:
    """Kartu "Murid baru <bulan>, sudah bayar kelas": order aktif yang dibuat bulan ini, terbaru dulu (maks 12)."""
    awal = pb.awal_bulan_utc(ctx["kini"])
    baru = [o for o in orders if o.get("dibuat", "") >= awal][:12]
    wib = datetime.strptime(ctx["kini"], FORMAT_BAKU) + timedelta(hours=WIB_JAM)
    baris = []
    for o in baru:
        info = _info(ctx, o["siswa_id"])
        jadwal = ctx["jadwal"].get(o["order_id"], {}).get("jadwal", "")
        if o["penempatan"] and o["penempatan"].get("kelompok_id"):
            jadwal = ctx["jadwal"].get(o["penempatan"]["kelompok_id"], {}).get("jadwal", jadwal)
        baris.append({"nama": info["nama"], "kode": info["kode"] or "tanpa kode",
                      "paket": NAMA_PAKET.get(o["paket"], o["paket"]), "jadwal": jadwal or "Belum berjadwal"})
    return {"bulan": BULAN_PANJANG[wib.month - 1], "jumlah": len(baru), "baris": baris}


def _tempat_peserta(peserta, guru_map: dict, pemegang: Optional[Mapping] = _TANPA_GANTI) -> dict:
    """Kolom Guru / kelompok per order: nama kelompok Mini Class bila ada, lalu nama guru (baca-saja). Private memakai
    guru pemegang sekarang; riwayat ganti guru tak terbaca = kosong."""
    def _nama(p) -> str:
        guru = p.guru_id if p.kelompok_id else _guru_kini(pemegang, p.order_id, p.guru_id)
        return guru_map.get(guru, "")
    return {p.order_id: p.nama_kelompok or _nama(p) for p in peserta}


def _teks_sesi(jadwal: Optional[dict]) -> str:
    """Teks kolom Sesi "N/T": N pertemuan yang tanggalnya sudah lewat dari T pertemuan tidak batal; tanpa pertemuan = strip."""
    if not jadwal or not jadwal["total"]:
        return pages.STRIP_KOSONG
    return "%d/%d" % (jadwal["lewat"], jadwal["total"])


def _hitung_sesi(kon, peserta, kini: str) -> dict:
    kelompok = {p.kelompok_id for p in peserta if p.kelompok_id}
    orders = {p.order_id for p in peserta if not p.kelompok_id}
    jadwal = {**pb.ringkas_pertemuan(kon, "order_id", orders, kini),
              **pb.ringkas_pertemuan(kon, "kelompok_id", kelompok, kini)}
    return {p.order_id: _teks_sesi(jadwal.get(p.kelompok_id or p.order_id)) for p in peserta}


def _sesi_peserta(kon, peserta, kini: str) -> dict:
    """{order_id: "N/T"} untuk kolom Sesi (baca-saja). N = pertemuan yang tanggalnya sudah lewat (`mulai <= kini`), bukan
    kehadiran tercatat; T = semua pertemuan yang tidak dibatalkan. Anak di kelompok Mini memakai pertemuan kelompok, selain
    itu pertemuan order. Galat baca dicatat dan menghasilkan {} supaya kolom tampil "—" tanpa menggagalkan halaman."""
    try:
        return _hitung_sesi(kon, peserta, kini)
    except sqlite3.Error as galat:
        _log.warning("kolom Sesi peserta tidak terbaca (%s); sel dikosongkan", type(galat).__name__)
        return {}


def _habis_7_hari(peserta, kini: str) -> frozenset:
    """Order yang paketnya berakhir dalam 0 < sisa <= 7 hari: rumus yang sama dengan kartu "Paket habis <= 7 hari" di Hari ini."""
    sekarang = datetime.strptime(kini, pages.FORMAT_BAKU).replace(tzinfo=timezone.utc).timestamp()
    return frozenset(p.order_id for p in peserta if hari.hitung_paket([(p.kode_paket, p.berakhir)], sekarang)[3])


def _muat(penangan, principal, q: Optional[str], asal: str) -> dict:
    kini = _kini()
    guru_map = jah.guru_map()
    terikat = _nama_terikat()
    with js.buka(admin_store.BAWAAN) as kon:
        orders = pb.order_aktif(kon, kini)
        antrean = pb.perlu_admin(orders, kini)
        cari_ids = pb.cari(q, orders) if q else []
        cari_set = set(cari_ids)
        log = pb.log_bulan(kon, kini, asal)
        ident = pb.identitas(_siswa_terkait(orders, log, cari_ids))
        peserta = kelas_peserta.daftar_peserta_aktif(kon, kini)
        ctx = {"kon": kon, "kini": kini, "pemegang": guru_murid_baca.guru_ganti_per_order(kon), "guru": guru_map, "terikat": terikat, "rentang": guru_kelas.rentang_semua(), "ident": ident,
               "penangan": penangan, "principal": principal, "jadwal": _jadwal_semua(kon, orders, log, kini),
               "kontak_wa": pb.kontak_wa([o["akun_id"] for o in orders]),
               "ortu": pb.nama_ortu([o["akun_id"] for o in orders]),
               "ganti": pb.ganti_terakhir(kon, [o["order_id"] for o in orders if o["siswa_id"] in cari_set])}
        return {
            "stat": _stat(kon, kini, len(antrean)),
            "peserta": peserta,
            "nama_peserta": bayar_semua.nama_anak(frozenset(p.siswa_id for p in peserta)),
            "tempat_peserta": _tempat_peserta(peserta, guru_map, ctx["pemegang"]),
            "sesi_peserta": _sesi_peserta(kon, peserta, kini),
            "habis_peserta": _habis_7_hari(peserta, kini),
            "murid_baru": _murid_baru(ctx, orders),
            "cari": {"q": q or "", "hasil": _murid_hasil(ctx, cari_ids, orders)},
            "kasus": [_kasus(ctx, x) for x in antrean],
            "log": {"asal": asal, "baris": [_log_baris(ctx, x) for x in log], "tampil": len(log),
                    "jumlah": pb.jumlah_bulan(kon, kini, asal)},
        }


# --- CSV (log bulan ini, sama dengan tabel) -------------------------------------------------------------------------

def _guru_label(p: Optional[dict], guru_map, kelompok_nama=None) -> str:
    if p is None:
        return "Belum ditempatkan"
    if p.get("kelompok_id"):
        return "Mini: %s" % (kelompok_nama or "kelompok")
    return guru_map.get(p.get("guru_id"), "Guru tidak aktif")


def _csv(asal: str) -> bytes:
    kini = _kini()
    guru_map = jah.guru_map()
    with js.buka(admin_store.BAWAAN) as kon:
        log = pb.log_bulan(kon, kini, asal, semua=True)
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
        kueri = h._query(penangan, diizinkan=frozenset({"q", "csv", "asal"}))
    except ValueError:
        return h._tidak_ada(penangan)
    asal = kueri.get("asal", pb.ASAL_SEMUA)
    if kueri.get("csv") not in (None, "1") or asal not in pb.ASAL_TAB:
        return h._tidak_ada(penangan)
    try:
        if kueri.get("csv") == "1":
            return _kirim_csv(penangan, _csv(asal))
        isi = pages.halaman(_muat(penangan, principal, kueri.get("q"), asal))
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_BACA as galat:
        _log.warning("penempatan murid tidak terbaca: %s", type(galat).__name__)
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    _kirim(penangan, principal, isi)


# --- POST (tidak berubah) ------------------------------------------------------------------------

def _guru_pilihan_admin(data: dict) -> Optional[str]:
    """`guru_id` kosong atau tak ada = sistem memilih. Isi = guru pilihan admin: bentuknya diperiksa di sini (400),
    kecocokannya dengan calon diperiksa ulang di `kunci_order` dalam transaksi yang sama (409)."""
    nilai = data.get("guru_id", "")
    return None if nilai == "" else jd.periksa_guru_id(nilai)


def _post_kunci(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, _NAMA_TINJAUAN[AKSI_KUNCI])
    aksi.wajib_field(data, frozenset({"pilihan"}), opsional=frozenset({"guru_id"}))
    oid = kd.periksa_order_id(tinjauan["data"].get("target_id"))
    guru = _guru_pilihan_admin(data)
    kini = _kini()
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oto.kunci_order(kon, oid, data["pilihan"], kini, aktor=principal.id_akun, guru_id=guru)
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
        guru_kini = _guru_kini(guru_murid_baca.guru_ganti_per_order(kon), oid, p["guru_id"])
        if guru_kini is None:
            raise OSError("riwayat ganti guru tidak terbaca")
        if guru not in jah.guru_map() or guru not in _calon_ganti(kon, oid, guru_kini, kini):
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


_POST = {AKSI_KUNCI: _post_kunci, AKSI_TUTUP: _post_tutup, AKSI_GANTI: _post_ganti, AKSI_KODE: _post_kode}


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

"""Panel Guru baru di `/guru` (beranda mockup 28 Nov), permanen hidup (sakelar adminnya dipensiunkan 15 Des 2026).

Hanya peran guru; admin tetap dialihkan ke /admin oleh `teacher_http`. `?tampilan=latihan` dialihkan 303 ke `/guru` (P8c).
Beranda latihan lama hanya untuk mode lokal tanpa sandi (tanpa `principal`). Guru dari sesi (`principal.id_akun`), tidak pernah dari URL. Tautan Masuk kelas guru dibaca
server (kelompok: `jadwal_kelompok.lokasi`; Private: ruang guru ini) dan divalidasi `jadwal_tautan`; hanya tampil dalam
jendela `menit_buka_kelas` sebelum mulai s.d. selesai. Ini halaman guru sendiri, jadi tautan boleh dirender.
"""
from __future__ import annotations

import logging
from typing import List, Optional

import guru_panel_baca as baca
import guru_panel_pages as halaman
import kelas_dasar as dasar
import pesanan_alur as alur

_log = logging.getLogger(__name__)
PANEL_GURU_AKTIF = True  # gerbang rilis: permanen hidup; hanya bisa dimatikan lewat rilis
TAMPILAN_LATIHAN = "latihan"
TAHUN_TGL_MIN = 1970
TAHUN_TGL_MAKS = 2100


def aktif() -> bool:
    """Gerbang rilis: konstanta kode, dibaca saat dipanggil (monkeypatch tes berlaku)."""
    return PANEL_GURU_AKTIF is True


def _kini() -> str:
    return dasar.ke_baku(alur.waktu_sekarang())


def _gerbang(principal=None) -> dict:
    """Gerbang menu. `principal` (guru sesi) diperlukan untuk item Lomba (KP-26); tanpa itu item Lomba tidak tampil."""
    import guru_jadwal_tetap_aturan as tetap
    import guru_lomba_baca
    import guru_murid_http
    import guru_tugas_aturan as tugas
    return {"tugas": tugas.guru_tugas_aktif(), "murid": guru_murid_http.aktif(),
            "tetap": tetap.guru_jadwal_tetap_aktif(), "lomba": guru_lomba_baca.tampil_menu(principal)}


def item_menu(gerbang: dict, *, catatan: int = 0, periksa: int = 0) -> List[dict]:
    """Item menu samping sesuai gerbang yang hidup (dipakai juga halaman guru lain). `gerbang["lembaga"]` = pemilik les."""
    item = [{"href": "/guru", "label": "Beranda"},
            {"href": "/guru/jadwal-mengajar", "label": "Jadwal Mengajar"}]
    if gerbang["murid"]:
        item.append({"href": "/guru/murid", "label": "Murid"})  # mockup (KP-9, 2 Des 2026)
    item.append({"href": "/guru/kelas", "label": "Mini Class"})
    if gerbang["tugas"]:
        item.append({"href": "/guru/tugas-penilaian", "label": "Tugas & Penilaian", "lencana": periksa})
    if gerbang.get("lomba"):
        item.append({"href": "/guru/lomba", "label": "Lomba"})
    if gerbang["tetap"]:
        item.append({"href": "/guru/jadwal-tetap", "label": "Ketersediaan"})
    import guru_honor_dasar
    if guru_honor_dasar.aktif():
        item.append({"href": "/guru/honor", "label": "Riwayat & Honor"})
    if gerbang.get("lembaga"):
        item.append({"href": "/lembaga", "label": "Lembaga"})
    return item


def _lencana(principal, gerbang: dict) -> tuple:
    """(catatan belum diisi, antrean periksa) untuk lencana menu; pembaca gagal-diam jadi 0."""
    kini, guru_id = _kini(), principal.id_akun
    catatan = len(baca.catatan_belum_diisi(guru_id, kini))
    periksa = len(baca.antrean_periksa(guru_id, kini)) if gerbang["tugas"] else 0
    return catatan, periksa


def menu_halaman(aktif_href: str, principal=None) -> str:
    """HTML menu samping untuk halaman guru lain; '' bila Panel Guru mati (tata letak lama tetap).

    Dengan `principal` (guru dari sesi), menu memuat lencana hitungan seperti beranda."""
    if not aktif():
        return ""
    gerbang = _gerbang(principal)
    if principal is not None:
        gerbang["lembaga"] = _pemilik_lembaga(principal)
    catatan, periksa = _lencana(principal, gerbang) if principal is not None else (0, 0)
    return halaman.menu_dengan_gaya(aktif_href, item_menu(gerbang, catatan=catatan, periksa=periksa))


def _tautan_masuk(s: dict, guru_id: str) -> Optional[str]:
    import jadwal_tautan as jt
    import ruang_guru
    try:
        lokasi = s.get("lokasi") if s.get("kelompok_id") else ruang_guru.tautan_guru(guru_id)
    except Exception as galat:  # noqa: BLE001 - tanpa tautan, bukan galat halaman
        _log.warning("panel guru: ruang kelas tidak terbaca: %s", type(galat).__name__)
        return None
    return lokasi if lokasi and jt.tautan_meeting_sah(lokasi) else None


def _order_murid(gerbang: dict, guru_id: str, kini: str) -> set:
    """Order murid milik guru ini (untuk href profil); kosong bila sakelar profil mati."""
    if not gerbang["murid"]:
        return set()
    import guru_murid_baca
    return baca._baca_jadwal(lambda kon: {m["order_id"] for m in guru_murid_baca.murid_saya(kon, guru_id, kini)}, set())


def _sesi_view(s: dict, nama: dict, guru_id: str, kini: str, murid: set,
               tugas_konteks: Optional[dict] = None) -> dict:
    import masuk_kelas
    keadaan = masuk_kelas.keadaan(s["mulai"], int(s["menit"]), kini, masuk_kelas.menit_buka())
    buka = keadaan.status == masuk_kelas.STATUS_BUKA
    if s["jenis"] == "kelompok":
        judul = "%s · Mini Class" % (s.get("nama_kelompok") or "Kelompok")
        # Guru pengganti tidak punya akses detail kelompok (404), jadi tanpa tautan.
        lihat = ("/guru/kelas/%s" % s["kelompok_id"], "Lihat kelompok") \
            if s.get("kelompok_id") and not s.get("pengganti") else (None, None)
    else:
        anak = nama.get(s.get("siswa_id"), baca.jb.PLACEHOLDER_NAMA)
        judul = "%s · Private" % anak
        lihat = ("/guru/murid/%s" % s["order_id"], "Lihat %s" % anak) if s.get("order_id") in murid else (None, None)
    return {"jenis": s["jenis"], "mulai": s["mulai"], "ke": int(s["ke"]), "total": s.get("total"), "judul": judul,
            "pengganti": bool(s.get("pengganti")), "berlangsung": buka and keadaan.menit_lagi is None and s["mulai"] <= kini,
            "menit_lagi": keadaan.menit_lagi if buka else None,
            "masuk": _tautan_masuk(s, guru_id) if buka else None,
            "buka_pada": None if buka else keadaan.buka_pada, "lihat_href": lihat[0], "lihat_label": lihat[1],
            "konteks_tugas": (tugas_konteks or {}).get(s["id"])}


def _judul_catatan(p: dict, nama: dict) -> str:
    awalan = "Isi laporan sesi"
    if p["jenis"] == "kelompok":
        return "%s %s" % (awalan, p.get("nama_kelompok") or "kelompok")
    return "%s %s" % (awalan, nama.get(p.get("siswa_id"), baca.jb.PLACEHOLDER_NAMA))


def _perlu(guru_id: str, kini: str, gerbang: dict, belum: list, antre: list, nama: dict) -> List[dict]:
    perlu = [{"judul": _judul_catatan(p, nama),
              "meta": "%s · %s · pertemuan %d · orang tua menunggu" % (
                  halaman.NAMA_PAKET.get(p["jenis"], ""), halaman.tanggal_pendek(p["mulai"]), int(p["ke"])),
              "href": "/guru/pertemuan/%d" % int(p["id"]), "aksi": "Isi"} for p in belum]
    perlu += [{"judul": "Periksa tugas %s" % a["nama"],
               "meta": "%s · pertemuan %s · %s/%s benar" % (a["jenis"], a["pertemuan_ke"], a["benar"], a["total"]),
               "href": "/guru/periksa/%d" % int(a["sesi_id"]), "aksi": "Periksa"} for a in antre]
    import guru_usul_pindah
    perlu += [{"judul": "%s jauh di depan kelompoknya" % u["nama"], "meta": "%s · pertimbangkan usul pindah kelompok"
               % u["kelompok"], "href": "/guru/kelas/%s" % u["kelompok_id"], "aksi": "Lihat"}
              for u in guru_usul_pindah.kandidat_beranda(guru_id, kini)]
    perlu += [{"judul": "Tulis catatan akhir paket %s" % m["nama"], "meta": "Paket les selesai · tampil di Laporan Perkembangan orang tua",
               "href": "/guru/catatan-akhir/%s" % m["order_id"], "aksi": "Tulis"}
              for m in baca.catatan_akhir(guru_id, kini)]
    # 6d: draf Peta Kemampuan yang belum diterbitkan (editor di shell v2)
    perlu += [{"judul": "Terbitkan Peta Kemampuan %s" % d["nama"], "meta": "Peta sudah dibayar · draf menunggu catatanmu",
               "href": "/anak/%d/peta" % d["siswa_id"], "aksi": "Buka"}
              for d in baca.peta_perlu_terbit(guru_id, kini)]
    return perlu


def _jumlah_anak_sendiri(principal) -> int:
    import database
    try:
        with database.buka() as kon:
            return len(database.daftar_siswa(kon, principal.pengguna))
    except Exception as galat:  # noqa: BLE001 - bagian latihan mandiri hilang saja
        _log.warning("panel guru: daftar anak tidak terbaca: %s", type(galat).__name__)
        return 0


def _pemilik_lembaga(principal) -> bool:
    """Pemilik les mendapat menu "Lembaga les" (pengganti tautan di beranda lama)."""
    import database
    import lembaga_store
    try:
        with database.buka() as kon:
            return lembaga_store.lembaga_milik(kon, principal.pengguna or "") is not None
    except Exception as galat:  # noqa: BLE001 - menu tanpa item lembaga saja
        _log.warning("panel guru: lembaga tidak terbaca: %s", type(galat).__name__)
        return False


def _nama_guru(principal) -> str:
    from child_header import nama_akun
    return nama_akun(principal.pengguna or "") if principal.pengguna else "Guru"


def _wa_guru(principal) -> Optional[str]:
    """Nomor WA milik guru sesi sendiri dari `kontak_akun`; None bila belum diisi atau gagal baca."""
    import sqlite3
    import guru_jadwal_http
    import kontak_akun
    if not principal or not principal.id_akun:
        return None
    try:
        with guru_jadwal_http._buka_belajar_baca() as kon:
            if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kontak_akun'").fetchone() is None:
                return None
            baris = kontak_akun.ambil(kon, principal.id_akun)
            return baris["wa"] if baris else None
    except (sqlite3.Error, ValueError, OSError):
        return None


def _penghargaan_guru(principal) -> List[dict]:
    """Lencana "Guru bintang" milik guru sesi sendiri dari `guru_penghargaan`; galat baca = kosong."""
    import sqlite3
    import guru_jadwal_http
    import guru_penghargaan as gp
    if not principal or not principal.id_akun:
        return []
    try:
        with guru_jadwal_http._buka_belajar_baca() as kon:
            return gp.milik(kon, principal.id_akun)
    except (sqlite3.Error, ValueError, OSError):
        return []


def _tawaran_pengganti_view(principal, penangan) -> List[dict]:
    import guru_pengganti_http as gph
    import guru_pengganti_tawar as gpt
    if penangan is None or not gpt.aktif():
        return []
    tawaran = [t for t in gpt.tawaran_untuk_guru(principal.id_akun) if t["status"] == gpt.STATUS_DITAWARKAN]
    if not tawaran:
        return []
    import admin_store
    import jadwal_store as js
    hasil = []
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            for t in tawaran:
                b = kon.execute(
                    "SELECT s.mulai, s.ke, k.nama AS nama_klp FROM jadwal_pertemuan s "
                    "LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id WHERE s.id=?",
                    (int(t["pertemuan_id"]),),
                ).fetchone()
                if b is None:
                    continue
                judul = ("Mini Class %s · Pertemuan %d" % (b["nama_klp"], int(b["ke"]))
                         if b["nama_klp"] else "Private · Pertemuan %d" % int(b["ke"]))
                hasil.append({
                    "id": t["id"],
                    "judul": judul,
                    "waktu": "%s %s" % (halaman.tanggal_pendek(b["mulai"]), halaman.jam(b["mulai"])),
                    "token": gph.buat_token_tawar(principal, penangan, int(t["id"])),
                })
    except Exception:  # noqa: BLE001
        return []
    return hasil


def halaman_beranda(principal, pesan: str = "", penangan=None) -> bytes:
    kini = _kini()
    guru_id = principal.id_akun
    gerbang = _gerbang(principal)
    sesi = baca.jadwal_hari_ini(guru_id, kini)
    belum = baca.catatan_belum_diisi(guru_id, kini)
    antre = baca.antrean_periksa(guru_id, kini) if gerbang["tugas"] else []
    nama = baca.nama_anak(p["siswa_id"] for p in sesi + belum if p.get("siswa_id") is not None)
    murid = _order_murid(gerbang, guru_id, kini)
    tugas_konteks = baca.tugas_terakhir_untuk_sesi(guru_id, sesi) if gerbang["tugas"] else {}
    tawaran = _tawaran_pengganti_view(principal, penangan)
    notifikasi_list, token_notif, murid_baru = [], "", []
    perlu_list = _perlu(guru_id, kini, gerbang, belum, antre, nama)
    import guru_notifikasi_baca as nb
    import guru_notifikasi_dasar as nd
    import guru_notifikasi_http as nh
    if nd.aktif():
        notifikasi_list = nb.daftar_notifikasi(guru_id)
        if penangan is not None:
            token_notif = nh.buat_token_notif(principal, penangan)
        serah = nd.serah_terima_untuk_guru(guru_id)
        nama_serah = baca.nama_anak(st["siswa_id"] for st in serah)
        for st in serah:
            murid_baru.append({
                "id": int(st["id"]),
                "nama": nama_serah.get(st["siswa_id"], baca.jb.PLACEHOLDER_NAMA),
                "ringkasan": st["ringkasan_teks"],
                "href": "/guru/murid/%s" % st["order_id"],
                "dibaca": bool(st["dibaca_pada"]),
                "token": (nh.buat_token_serah(principal, penangan, st["id"])
                          if (penangan is not None and not st["dibaca_pada"]) else ""),
            })
            if not st["dibaca_pada"]:
                perlu_list.append({
                    "href": "/guru/murid/%s" % st["order_id"],
                    "judul": "Baca ringkasan serah terima",
                    "meta": "Murid pindahan · ringkasan dari admin",
                    "aksi": "Baca",
                })
    data = {
        "nama": _nama_guru(principal), "kini": kini, "pesan": pesan,
        "sesi": [_sesi_view(s, nama, guru_id, kini, murid, tugas_konteks) for s in sesi],
        "minggu": {**baca.minggu_ini(guru_id, kini, tugas_aktif=gerbang["tugas"]), "tugas_tampil": gerbang["tugas"]},
        "ringkas_v2": baca.ringkasan_v2(guru_id, kini, tugas_aktif=gerbang["tugas"]),
        "tawaran_pengganti": tawaran,
        "notifikasi": notifikasi_list,
        "murid_baru": murid_baru,
        "token_notif": token_notif,
        "perlu": perlu_list,
        "menu": item_menu({**gerbang, "lembaga": _pemilik_lembaga(principal)},
                          catatan=len(belum), periksa=len(antre)),
        "jumlah_anak": _jumlah_anak_sendiri(principal),
        "profil_murid_aktif": bool(gerbang["murid"]),
        "wa": _wa_guru(principal),
        "penghargaan": _penghargaan_guru(principal),
    }
    return halaman.halaman_beranda((principal.pengguna, principal.peran), data)


def tangani_beranda(penangan, jalur_penuh: str, pesan: str) -> bool:
    """True bila Panel Guru yang menjawab /guru; False = mode lokal tanpa sandi, pemanggil memakai beranda latihan lama."""
    import urllib.parse
    import lembaga_http
    principal = penangan._principal()
    if principal is None or principal.peran != "guru" or not aktif():
        return False
    q = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    if (q.get("tampilan") or [""])[0] == TAMPILAN_LATIHAN:
        lembaga_http._alihkan(penangan, "/guru")
        return True
    penangan._kirim_privat(halaman_beranda(principal, pesan, penangan=penangan), beranda_guru=True)
    return True


def _parse_minggu(teks: str, fallback_tgl):
    import re
    from datetime import date
    if re.fullmatch(r"[0-9]{4}-W[0-9]{2}", teks):
        try:
            tahun, minggu = int(teks[:4]), int(teks[6:])
            if 1970 <= tahun <= 2100:  # rentang sama dengan `_parse_bulan`; di ujung kalender +-7 hari meluap
                return date.fromisocalendar(tahun, minggu, 1)
        except ValueError:
            pass
    return fallback_tgl - __import__("datetime").timedelta(days=fallback_tgl.weekday())


def _parse_bulan(teks: str, fallback_tgl):
    import re
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}", teks):
        tahun, bulan = int(teks[:4]), int(teks[5:])
        if 1970 <= tahun <= 2100 and 1 <= bulan <= 12:
            return tahun, bulan
    return fallback_tgl.year, fallback_tgl.month


def _parse_tgl(teks: str):
    """Tanggal `YYYY-MM-DD` sah dari `?tgl=`; None bila kosong, format tidak pas, atau di luar rentang tahun."""
    import re
    from datetime import date
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", teks):
        return None
    try:
        tanggal = date.fromisoformat(teks)
    except ValueError:
        return None
    return tanggal if TAHUN_TGL_MIN <= tanggal.year <= TAHUN_TGL_MAKS else None


def _tgl_pilihan(params: dict):
    """`?tgl=` sah dipakai bila tidak ada `?minggu=`; keduanya tidak dipakai bersama. Selain itu None."""
    if (params.get("minggu") or [""])[0]:
        return None
    return _parse_tgl((params.get("tgl") or [""])[0])


def tangani_kalender_get(penangan, jalur: str) -> bool:
    """GET `/guru/jadwal-mengajar` (Fase 2 Panel Guru v2). Panel Guru mati / selain guru / ?sesi= asing = 404 identik."""
    import re
    import urllib.parse
    from datetime import date, timedelta
    import admin_store
    import guru_jadwal_http as jadwal_http
    import guru_kalender_baca as kb
    import guru_kalender_pages as kp
    import jadwal_store as js
    import lembaga_http

    if jalur != kp.RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aktif():
        lembaga_http._tidak_ada(penangan)
        return True

    kini = _kini()
    hari_ini = kb.ke_wib(kini).date()
    params = urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query)
    tampil = (params.get("tampil") or ["minggu"])[0]
    if tampil not in ("minggu", "bulan"):
        tampil = "minggu"
    f = (params.get("f") or ["semua"])[0]
    if f not in kb.FILTER_SAH:
        f = "semua"

    sesi_param = (params.get("sesi") or [""])[0]
    sesi_id = None
    if sesi_param:
        if not re.fullmatch(r"[1-9][0-9]{0,17}", sesi_param):
            lembaga_http._tidak_ada(penangan)
            return True
        sesi_id = int(sesi_param)

    tgl = _tgl_pilihan(params)
    senin = _parse_minggu((params.get("minggu") or [""])[0], hari_ini if tgl is None else tgl)
    tahun, bulan = _parse_bulan((params.get("bulan") or [""])[0], hari_ini)
    minggu_str = "%04d-W%02d" % senin.isocalendar()[:2]
    bulan_str = "%04d-%02d" % (tahun, bulan)
    minggu_kini = "%04d-W%02d" % hari_ini.isocalendar()[:2]
    bulan_kini = "%04d-%02d" % (hari_ini.year, hari_ini.month)

    if tampil == "minggu":
        awal, akhir = kb.rentang_minggu(senin)
        seb = senin - timedelta(days=7)
        ses = senin + timedelta(days=7)
        nav_seb = kp._url("minggu", f, minggu="%04d-W%02d" % seb.isocalendar()[:2])
        nav_ses = kp._url("minggu", f, minggu="%04d-W%02d" % ses.isocalendar()[:2])
        nav_ini = kp._url("minggu", f, minggu=minggu_kini)
        akhir_pekan = senin + timedelta(days=6)
        if senin.month == akhir_pekan.month:
            judul_periode = "%d–%d %s %d" % (senin.day, akhir_pekan.day, halaman._BULAN[senin.month - 1], senin.year)
        elif senin.year == akhir_pekan.year:
            judul_periode = "%d %s – %d %s %d" % (
                senin.day, halaman._BULAN[senin.month - 1], akhir_pekan.day,
                halaman._BULAN[akhir_pekan.month - 1], senin.year)
        else:
            judul_periode = "%d %s %d – %d %s %d" % (
                senin.day, halaman._BULAN[senin.month - 1], senin.year,
                akhir_pekan.day, halaman._BULAN[akhir_pekan.month - 1], akhir_pekan.year)
    else:
        awal, akhir = kb.rentang_bulan(tahun, bulan)
        bt = date(tahun, bulan, 1)
        seb = (bt - timedelta(days=1))
        ses = (bt + timedelta(days=32)).replace(day=1)
        nav_seb = kp._url("bulan", f, bulan="%04d-%02d" % (seb.year, seb.month))
        nav_ses = kp._url("bulan", f, bulan="%04d-%02d" % (ses.year, ses.month))
        nav_ini = kp._url("bulan", f, bulan=bulan_kini)
        judul_periode = "%s %d" % (kp._BULAN_PENUH[bulan - 1], tahun)

    detail = None
    sesi_list = []
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            if sesi_id is not None:
                detail = kb.detail_sesi(kon, principal.id_akun, sesi_id, kini)
                if detail is None:
                    lembaga_http._tidak_ada(penangan)
                    return True
                import guru_pengganti_http as gph
                import guru_pengganti_tawar as gpt
                if gpt.aktif() and not detail.get("pengganti"):
                    detail = {**detail, "token_persiapan": gph.buat_token_persiapan(principal, penangan, detail["id"])}
            sesi_list = kb.daftar_sesi(kon, principal.id_akun, awal, akhir, kini, saring=f)
    except kb._GALAT_JADWAL as galat:
        _log.warning("kalender guru tidak terbaca: %s", type(galat).__name__)
        if sesi_id is not None:
            lembaga_http._tidak_ada(penangan)
            return True

    data = {
        "tampil": tampil, "f": f, "senin": senin, "tahun": tahun, "bulan": bulan,
        "minggu_str": minggu_str, "bulan_str": bulan_str,
        "minggu_kini": minggu_kini, "bulan_kini": bulan_kini,
        "nav_sebelum": nav_seb, "nav_sesudah": nav_ses, "nav_ini": nav_ini,
        "judul_periode": judul_periode, "sesi": sesi_list, "detail": detail,
    }
    import guru_v2_pages
    hari_param = (params.get("hari") or [""])[0]
    hari_bawaan = tgl.weekday() if tgl is not None else 0
    hari_pilih = (int(hari_param) if hari_param.isascii() and hari_param.isdigit() and int(hari_param) in range(7)
                  else hari_bawaan)
    dasar = dict(minggu=minggu_str) if tampil == "minggu" else dict(bulan=bulan_str)
    gerbang_kal = _gerbang(principal)
    gerbang_kal["lembaga"] = _pemilik_lembaga(principal)
    cat_kal, periksa_kal = _lencana(principal, gerbang_kal)
    data.update({
        "nama": _nama_guru(principal), "wa": _wa_guru(principal),
        "menu": item_menu(gerbang_kal, catatan=cat_kal, periksa=periksa_kal),
        "hari_ini": hari_ini, "hari": hari_pilih,
        "_url_sesi": kp._url(tampil, f, **dasar) + "&sesi=%d",
        "_url_hari": kp._url(tampil, f, **dasar) + "&hari=%d",
        "_filter": [(k, lbl, kp._url(tampil, k, **dasar))
                    for k, lbl in zip(kb.FILTER_SAH, [x[1] for x in kp._LABEL_FILTER])],
        "_url_mode": {"minggu": kp._url("minggu", f, minggu=minggu_str),
                      "bulan": kp._url("bulan", f, bulan=bulan_str)},
        "laporan_belum": {int(p["id"]) for p in baca.catatan_belum_diisi(principal.id_akun, kini)},
    })
    for s in data["sesi"]:
        s["laporan_belum"] = s["id"] in data["laporan_belum"]
    penangan._kirim_privat(guru_v2_pages.jadwal(data, jadwal_http._ident(principal)))
    return True

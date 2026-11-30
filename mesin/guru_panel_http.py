"""Panel Guru baru di `/guru` (beranda mockup 28 Nov), di balik sakelar Pengaturan les `panel_guru_aktif` (bawaan MATI).

Hanya peran guru; admin tetap dialihkan ke /admin oleh `teacher_http`. Sakelar mati atau `?tampilan=latihan` = beranda
latihan lama (byte sama). Guru dari sesi (`principal.id_akun`), tidak pernah dari URL. Tautan Masuk kelas guru dibaca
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
SAKELAR = "panel_guru_aktif"
TAMPILAN_LATIHAN = "latihan"


def aktif() -> bool:
    import pengaturan_les
    return pengaturan_les.nilai(SAKELAR) is True


def _kini() -> str:
    return dasar.ke_baku(alur.waktu_sekarang())


def _gerbang() -> dict:
    import guru_jadwal_tetap_aturan as tetap
    import guru_murid_http
    import guru_tugas_aturan as tugas
    return {"tugas": tugas.guru_tugas_aktif(), "murid": guru_murid_http.aktif(),
            "tetap": tetap.guru_jadwal_tetap_aktif()}


def item_menu(gerbang: dict, *, catatan: int = 0, periksa: int = 0) -> List[dict]:
    """Item menu samping sesuai gerbang yang hidup (dipakai juga halaman guru lain). `gerbang["lembaga"]` = pemilik les."""
    item = [{"href": "/guru", "label": "Beranda"}]
    if gerbang["murid"]:
        item.append({"href": "/guru/murid", "label": "Murid"})
    item.append({"href": "/guru/jadwal", "label": "Setelah sesi", "lencana": catatan})
    if gerbang["tugas"]:
        item.append({"href": "/guru/periksa", "label": "Periksa tugas", "lencana": periksa})
    item.append({"href": "/guru/kelas", "label": "Mini Class"})
    if gerbang["tetap"]:
        item.append({"href": "/guru/jadwal-tetap", "label": "Ketersediaan"})
    if gerbang.get("lembaga"):
        item.append({"href": "/lembaga", "label": "Lembaga les"})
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
    gerbang = _gerbang()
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


def _sesi_view(s: dict, nama: dict, guru_id: str, kini: str, murid: set) -> dict:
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
            "buka_pada": None if buka else keadaan.buka_pada, "lihat_href": lihat[0], "lihat_label": lihat[1]}


def _judul_catatan(p: dict, nama: dict) -> str:
    if p["jenis"] == "kelompok":
        return "Isi catatan sesi %s" % (p.get("nama_kelompok") or "kelompok")
    return "Isi catatan sesi %s" % nama.get(p.get("siswa_id"), baca.jb.PLACEHOLDER_NAMA)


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
    perlu += [{"judul": "Tulis catatan akhir paket %s" % m["nama"], "meta": "Paket 8 pertemuan sudah selesai",
               "href": "/guru/catatan-akhir/%s" % m["order_id"], "aksi": "Tulis"}
              for m in baca.catatan_akhir(guru_id, kini)]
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


def halaman_beranda(principal, pesan: str = "") -> bytes:
    kini = _kini()
    guru_id = principal.id_akun
    gerbang = _gerbang()
    sesi = baca.jadwal_hari_ini(guru_id, kini)
    belum = baca.catatan_belum_diisi(guru_id, kini)
    antre = baca.antrean_periksa(guru_id, kini) if gerbang["tugas"] else []
    nama = baca.nama_anak(p["siswa_id"] for p in sesi + belum if p.get("siswa_id") is not None)
    murid = _order_murid(gerbang, guru_id, kini)
    data = {
        "nama": _nama_guru(principal), "kini": kini, "pesan": pesan,
        "sesi": [_sesi_view(s, nama, guru_id, kini, murid) for s in sesi],
        "minggu": {**baca.minggu_ini(guru_id, kini, tugas_aktif=gerbang["tugas"]), "tugas_tampil": gerbang["tugas"]},
        "perlu": _perlu(guru_id, kini, gerbang, belum, antre, nama),
        "menu": item_menu({**gerbang, "lembaga": _pemilik_lembaga(principal)}, catatan=len(belum), periksa=len(antre)),
        "jumlah_anak": _jumlah_anak_sendiri(principal),
    }
    return halaman.halaman_beranda((principal.pengguna, principal.peran), data)


def tangani_beranda(penangan, jalur_penuh: str, pesan: str) -> bool:
    """True bila Panel Guru baru yang menjawab /guru; False = pemanggil memakai beranda latihan lama."""
    import urllib.parse
    principal = penangan._principal()
    if principal is None or principal.peran != "guru" or not aktif():
        return False
    q = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    if (q.get("tampilan") or [""])[0] == TAMPILAN_LATIHAN:
        return False
    penangan._kirim_privat(halaman_beranda(principal, pesan), beranda_guru=True)
    return True

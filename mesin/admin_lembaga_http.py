"""Rute admin `/admin/lembaga` (daftar) dan aksi buat/tambah/lepas/bubarkan.

Semua aksi tulis memakai pola yang sama dengan halaman admin lain (`h._token_final`): CSRF, tinjauan
bertanda tangan per aksi yang terikat sesi, dan sandi admin (`reauth`). Target (id lembaga, guru yang
dilepas) diikat di dalam tinjauan; isian form hanya boleh mengulang nilai itu. Galat sandi/tinjauan/CSRF
ditolak 403 sebelum isian dibaca, jadi tidak ada perubahan data.

GET hanya membaca. `?baru=1` menampilkan section form buat (tersembunyi tanpa parameter itu) tanpa JavaScript; jumlah anak per lembaga
dihitung dari pembaca yang sudah ada (`lembaga_store.jumlah_anak_guru`), tanpa nama anak.
"""
from __future__ import annotations

import hashlib
import logging
import re
import sqlite3
from typing import Callable, Optional

import admin_guru_akun
import admin_guru_akun_pages as guru_ui
import admin_http as h
import admin_lembaga_pages as ui
import admin_security
import auth
import database
import lembaga_baca
import lembaga_jurnal
import lembaga_koordinator as koordinator
import lembaga_store as toko

RUTE = "/admin/lembaga"
JUDUL = "Lembaga"
SUBJUDUL = "Pemilik les dan guru anggotanya. Setiap aksi meminta sandi admin."
KUNCI_QUERY = frozenset({"baru", ui.KUNCI_TINJAU_KOORDINATOR, "lembaga_id", "calon", "guru", ui.KUNCI_DILEPAS})
AKSI_POST = {
    "/admin/lembaga/buat": ui.AKSI_BUAT,
    "/admin/lembaga/anggota": ui.AKSI_TAMBAH,
    "/admin/lembaga/lepas": ui.AKSI_LEPAS,
    "/admin/lembaga/bubarkan": ui.AKSI_BUBARKAN,
    ui.RUTE_GANTI_KOORDINATOR: ui.AKSI_GANTI_KOORDINATOR,
}
_log = logging.getLogger(__name__)


class KoordinatorBerubah(ValueError):
    """Tinjauan basi: koordinator lembaga sudah berganti sejak token dibuat."""


def _sidik_koordinator(nama: str) -> str:
    """Sidik nama koordinator lama di metadata tinjauan (tanpa membocorkan nama)."""
    return hashlib.sha256(str(nama).casefold().encode("utf-8")).hexdigest()
_POLA_ID = re.compile(r"[1-9][0-9]{0,17}")
_POLA_ID_AKUN = re.compile(r"[A-Za-z0-9_-]{1,64}")


def nama_guru_aktif() -> tuple:
    """Nama kanonis akun berperan guru aktif (bukan orang tua alur lama), urut abjad."""
    lama = admin_guru_akun.id_orang_tua_lama(auth.muat_sandi())
    return tuple(sorted(
        a["pengguna"] for a in auth.muat_akun()
        if a.get("peran", "guru") == "guru" and not a.get("dinonaktifkan") and a.get("id_akun") not in lama
    ))


def _guru_sah(nama: str) -> str:
    """Nama kanonis akun guru aktif (bukan orang tua alur lama); selain itu ValueError (admin/murid ditolak)."""
    if not isinstance(nama, str) or not nama.strip():
        raise ValueError("guru tidak sah")
    akun = auth.cari_akun(nama)
    lama = admin_guru_akun.id_orang_tua_lama(auth.muat_sandi())
    if akun is None or akun.get("peran", "guru") != "guru" or akun.get("dinonaktifkan") or akun.get("id_akun") in lama:
        raise ValueError("guru tidak sah")
    return akun["pengguna"]


def _id_lembaga(nilai: str) -> int:
    if not _POLA_ID.fullmatch(nilai or ""):
        raise ValueError("lembaga tidak sah")
    return int(nilai)


def _buka_buat(query: dict) -> bool:
    """`?baru=1` membuka form buat (tautan \"+ Buat lembaga\" tanpa JavaScript); nilai lain ditolak."""
    if "baru" not in query:
        return False
    if query["baru"] != "1":
        raise ValueError("baru tidak sah")
    return True


def _guru_dilepas(nilai: Optional[str], terikat: frozenset) -> Optional[ui.GuruDilepas]:
    """`?dilepas=<id akun>` sesudah Lepas: banner menuju akun guru itu bila ia guru yang kini bebas lembaga.

    Id dengan format asing ditolak (404 seperti parameter tak sah lain); id yang tidak lagi cocok (akun sudah dihapus,
    bukan guru, atau sudah masuk lembaga lagi) cukup tanpa banner.
    """
    if nilai is None:
        return None
    if not _POLA_ID_AKUN.fullmatch(nilai):
        raise ValueError("dilepas tidak sah")
    akun = next((a for a in auth.muat_akun() if a.get("id_akun") == nilai), None)
    if akun is None or akun.get("peran", "guru") != "guru" or akun["pengguna"] in terikat:
        return None
    return ui.GuruDilepas(akun["pengguna"], guru_ui.alamat_guru(nilai), bool(akun.get("dinonaktifkan")))


class NamaTidakCocok(ValueError):
    """Nama lembaga yang diketik admin tidak sama persis dengan nama tersimpan."""


def _token_form(penangan, principal, lembaga, anak_guru):
    """Token form hanya untuk sesi cookie; selain itu halaman hanya-baca."""
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)

    def tinjauan(aksi, meta=None):
        return admin_security.buat_tinjauan(akun, sesi, aksi, meta or {})

    return ui.TokenLembaga(
        csrf=h._csrf(akun, sesi),
        buat=tinjauan(ui.AKSI_BUAT, {"section": "lembaga"}),
        tambah={int(b["id"]): tinjauan(ui.AKSI_TAMBAH, {"target_id": int(b["id"])})
                for b, _ in lembaga},
        lepas={(int(b["id"]), g): tinjauan(ui.AKSI_LEPAS, {"target_id": int(b["id"]), "akun": g})
               for b, anggota in lembaga for g in anggota},
        anak_guru=anak_guru,
        bubarkan={int(b["id"]): tinjauan(ui.AKSI_BUBARKAN, {"target_id": int(b["id"])})
                  for b, _ in lembaga},
    )


def _peta_nama() -> dict:
    """Id akun -> nama login dari berkas auth; jurnal hanya menyimpan id, nama dibaca saat tampil."""
    return {a["id_akun"]: a.get("pengguna") for a in auth.muat_akun() if a.get("id_akun")}


def _riwayat_tampil(kon, lembaga) -> dict:
    """Riwayat aksi per lembaga (terbaru dulu) untuk kartu admin; nama dari auth, tanpa data anak."""
    nama = _peta_nama()
    return {
        int(b["id"]): tuple(
            ui.BarisRiwayat(
                waktu=r.dibuat, aksi=r.aksi, jumlah_anak=r.jumlah_anak,
                guru=nama.get(r.guru_akun) or ui.NAMA_GURU_TIDAK_DIKENAL,
                oleh=nama.get(r.oleh) or ui.NAMA_ADMIN_TIDAK_DIKENAL,
            )
            for r in lembaga_jurnal.terbaru(kon, int(b["id"])))
        for b, _ in lembaga
    }


def tangani_get(penangan, jalur) -> bool:
    if jalur not in (RUTE, ui.RUTE_GANTI_KOORDINATOR):
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        query = h._query(penangan, diizinkan=KUNCI_QUERY)
        if jalur == ui.RUTE_GANTI_KOORDINATOR:
            query[ui.KUNCI_TINJAU_KOORDINATOR] = "1"
        if ui.KUNCI_TINJAU_KOORDINATOR in query:
            return _tinjau_koordinator(penangan, principal, query)
        buka_buat = _buka_buat(query)
        with database.buka() as kon:
            lembaga = toko.daftar_lembaga(kon)
            terikat = toko.guru_terikat(kon)
            anak_guru = {g: toko.jumlah_anak_guru(kon, g) for _, anggota in lembaga for g in anggota}
            anak_lembaga = {
                int(b["id"]): sum(toko.jumlah_anak_guru(kon, g) for g in (b["pemilik"],) + a)
                for b, a in lembaga
            }
            riwayat = _riwayat_tampil(kon, lembaga)
            sejak = lembaga_baca.tanggal_anggota(kon)
        calon = tuple(g for g in nama_guru_aktif() if g not in terikat)
        dilepas = _guru_dilepas(query.get(ui.KUNCI_DILEPAS), terikat)
        token = _token_form(penangan, principal, lembaga, anak_guru)
    except ValueError:
        h._tidak_ada(penangan)
        return True
    except sqlite3.Error as galat:
        _log.warning("Lembaga: daftar tidak terbaca (%s)", type(galat).__name__)
        h._kirim_privat(penangan, h._halaman_admin(
            principal, "lembaga", ui.halaman_galat(), penangan=penangan,
            judul=JUDUL, subjudul=SUBJUDUL, skrip=True), 503, skrip=True)
        return True
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "lembaga",
        ui.halaman(lembaga, calon, token, buka_buat=buka_buat, anak_lembaga=anak_lembaga,
                   riwayat=riwayat, sejak=sejak, dilepas=dilepas),
        penangan=penangan, judul=JUDUL, subjudul=SUBJUDUL, skrip=True,
        aksi_header=ui.aksi_kepala(token),
    ), skrip=True)
    return True


def _tinjau_koordinator(penangan, principal, query: dict) -> bool:
    """Halaman tinjau sebelum menulis: token terikat lembaga, koordinator lama, dan guru baru."""
    if query[ui.KUNCI_TINJAU_KOORDINATOR] != "1":
        raise ValueError("Permintaan tinjau tidak sah.")
    lembaga_id = _id_lembaga(query.get("lembaga_id", ""))
    calon = _guru_sah(query.get("calon", query.get("guru", "")))
    with database.buka() as kon:
        daftar = toko.daftar_lembaga(kon)
        baris = next((b for b, _ in daftar if int(b["id"]) == lembaga_id), None)
        if baris is None or calon not in toko.anggota(kon, lembaga_id):
            raise ValueError("Calon koordinator tidak sah.")
        jumlah_anak = toko.jumlah_anak_guru(kon, baris["pemilik"])
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    tinjauan = admin_security.buat_tinjauan(akun, sesi, ui.AKSI_GANTI_KOORDINATOR, {
        "target_id": lembaga_id, "akun": calon,
        "sidik": _sidik_koordinator(baris["pemilik"])})
    isi = ui.halaman_tinjau_koordinator(
        baris, calon, jumlah_anak, h._csrf(akun, sesi), tinjauan)
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "lembaga", isi, penangan=penangan, skrip=True,
        judul="Ganti koordinator", subjudul="Perpindahan kepemilikan lembaga dan anak; tinjau dulu.",
    ), skrip=True)
    return True


def _post_koordinator(penangan, principal, data: dict, akun, tinjauan) -> None:
    """Satu transaksi pergantian koordinator setelah CSRF + tinjauan + sandi ulang."""
    if set(data) != {"lembaga_id", "guru_baru"}:
        raise ValueError("Isian tidak sah.")
    lembaga_id = _id_lembaga(data["lembaga_id"])
    calon = _guru_sah(data["guru_baru"])
    meta = tinjauan["data"]
    with database.buka() as kon:
        # Kunci tulis dulu: pemeriksaan sidik koordinator dan penulisan berada di transaksi yang sama.
        kon.execute("BEGIN IMMEDIATE")
        daftar = toko.daftar_lembaga(kon)
        baris = next((b for b, _ in daftar if int(b["id"]) == lembaga_id), None)
        if baris is None:
            raise ValueError("Lembaga tidak ada.")
        if meta.get("target_id") != lembaga_id or meta.get("akun") != calon:
            raise PermissionError("Tinjauan tidak cocok dengan target.")
        if meta.get("sidik") != _sidik_koordinator(baris["pemilik"]):
            raise KoordinatorBerubah("Koordinator sudah berubah sejak halaman tinjau dibuka.")
        akun_lama = auth.cari_akun(baris["pemilik"])
        id_lama = akun_lama["id_akun"] if akun_lama else "-"
        hasil = koordinator.ganti(kon, lembaga_id, calon, akun["id_akun"])
        if hasil.berubah:  # idempoten (status sama) tidak menulis apa pun, jadi tanpa jejak
            _catat_jejak(kon, lembaga_jurnal.Jejak(
                "koordinator_ganti", lembaga_id, calon, hasil.jumlah_anak), akun["id_akun"])
        kon.commit()
    baru = auth.cari_akun(calon)
    _log.info(
        "ganti koordinator lembaga_id=%d id_lama=%s id_baru=%s id_admin=%s",
        lembaga_id, id_lama, baru["id_akun"] if baru else "-", akun["id_akun"],
    )


def _cocok_tinjauan(meta: dict, lembaga_id: int, guru: Optional[str] = None) -> None:
    """Isian form harus sama dengan target yang diikat tinjauan bertanda tangan."""
    if meta.get("target_id") != lembaga_id or (guru is not None and meta.get("akun") != guru):
        raise PermissionError("tinjauan tidak cocok dengan target")


def _baris_lembaga(kon, lembaga_id: int):
    """Baris lembaga (id, nama, pemilik) lewat `daftar_lembaga`; modul store tidak boleh bertambah SQL (sidik kontrak rilis)."""
    return next((b for b, _ in toko.daftar_lembaga(kon) if int(b["id"]) == lembaga_id), None)


def _bubarkan(kon, lembaga_id: int, konfirmasi: str) -> lembaga_jurnal.Jejak:
    baris = _baris_lembaga(kon, lembaga_id)
    if baris is None:
        raise toko.PenolakanLembaga("lembaga tidak ada")
    if konfirmasi != baris["nama"]:
        raise NamaTidakCocok("nama lembaga tidak cocok")
    pemilik = baris["pemilik"]
    jumlah = toko.jumlah_anak_guru(kon, pemilik)
    toko.bubarkan_lembaga(kon, lembaga_id=lembaga_id)
    return lembaga_jurnal.Jejak("bubarkan", lembaga_id, pemilik, jumlah)


def _aksi_buat(kon, nama: str, pemilik: str) -> lembaga_jurnal.Jejak:
    lembaga_id = toko.buat_lembaga(kon, nama=nama, pemilik=pemilik)
    return lembaga_jurnal.Jejak("buat", lembaga_id, pemilik, toko.jumlah_anak_guru(kon, pemilik))


def _aksi_tambah(kon, lembaga_id: int, guru: str) -> lembaga_jurnal.Jejak:
    toko.tambah_anggota(kon, lembaga_id=lembaga_id, guru=guru)
    return lembaga_jurnal.Jejak("tambah", lembaga_id, guru, toko.jumlah_anak_guru(kon, guru))


def _aksi_lepas(kon, lembaga_id: int, guru: str) -> lembaga_jurnal.Jejak:
    jumlah = toko.lepas_anggota(kon, lembaga_id=lembaga_id, guru=guru)
    return lembaga_jurnal.Jejak("lepas", lembaga_id, guru, jumlah)


AksiJurnal = Callable[[sqlite3.Connection], lembaga_jurnal.Jejak]


def _siapkan(jalur: str, meta: dict, data: dict) -> AksiJurnal:
    """Validasi isian dan target tinjauan; kembalikan `aksi(kon)` yang menulis dan mengembalikan jejaknya. Isian asing ditolak."""
    if jalur == "/admin/lembaga/buat":
        if set(data) != {"nama", "pemilik"}:
            raise ValueError("isian tidak sah")
        nama = data["nama"].strip()
        if not 1 <= len(nama) <= ui.BATAS_NAMA:
            raise ValueError("nama lembaga tidak sah")
        pemilik = _guru_sah(data["pemilik"])
        return lambda kon: _aksi_buat(kon, nama, pemilik)
    if jalur.endswith("/bubarkan"):
        if set(data) != {"lembaga_id", "konfirmasi_nama"}:
            raise ValueError("isian tidak sah")
        lembaga_id = _id_lembaga(data["lembaga_id"])
        _cocok_tinjauan(meta, lembaga_id)
        return lambda kon: _bubarkan(kon, lembaga_id, data["konfirmasi_nama"])
    if set(data) != {"lembaga_id", "guru"}:
        raise ValueError("isian tidak sah")
    lembaga_id = _id_lembaga(data["lembaga_id"])
    if jalur.endswith("/anggota"):
        _cocok_tinjauan(meta, lembaga_id)
        guru = _guru_sah(data["guru"])
        return lambda kon: _aksi_tambah(kon, lembaga_id, guru)
    _cocok_tinjauan(meta, lembaga_id, data["guru"])
    return lambda kon: _aksi_lepas(kon, lembaga_id, data["guru"])


def _id_akun(nama: str) -> str:
    """Id akun guru untuk jurnal. Akun yang tak terbaca menolak aksi: jurnal tidak boleh tanpa identitas."""
    akun = auth.cari_akun(nama)
    if akun is None or not akun.get("id_akun"):
        raise ValueError("akun guru tidak ditemukan")
    return akun["id_akun"]


def _catat_jejak(kon, jejak: lembaga_jurnal.Jejak, oleh: str) -> None:
    """Tulis jejak aksi ke jurnal dalam transaksi pemanggil; galat jurnal ikut membatalkan aksinya."""
    lembaga_jurnal.catat(
        kon, aksi=jejak.aksi, lembaga_id=jejak.lembaga_id, guru_akun=_id_akun(jejak.guru),
        oleh=oleh, jumlah_anak=jejak.jumlah_anak,
    )


def _catat_lepas(lembaga_id: int, guru: str, oleh: str, anak_tetap: int) -> None:
    """Jejak aksi lepas di log server (setelah commit). Jurnal durable ada di `lembaga_jurnal`; log ini melengkapinya. `oleh` = id akun admin.
    """
    try:
        akun = auth.cari_akun(guru)
    except (ValueError, OSError) as galat:  # DB sudah commit: galat baca akun tidak boleh jadi 400 palsu
        _log.warning("lepas anggota lembaga_id=%d anak_tetap=%d id_admin=%s (akun guru tak terbaca: %s)",
                     lembaga_id, anak_tetap, oleh, type(galat).__name__)
        return
    # WARNING bukan INFO: aplikasi tidak mengatur logging, jadi level bawaan (WARNING) adalah yang sampai ke stderr kontainer.
    _log.warning("lepas anggota lembaga_id=%d id_guru=%s anak_tetap=%d id_admin=%s",
                 lembaga_id, akun["id_akun"] if akun else "-", anak_tetap, oleh)


def _jalankan(jalur: str, meta: dict, data: dict, oleh: str) -> None:
    """Validasi, tulis aksi, dan catat jurnal dalam satu transaksi; penolakan tidak menulis apa pun."""
    aksi = _siapkan(jalur, meta, data)
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        jejak = aksi(kon)
        _catat_jejak(kon, jejak, oleh)
        kon.commit()
    if jalur.endswith("/lepas"):
        _catat_lepas(meta["target_id"], data["guru"], oleh, jejak.jumlah_anak)


def _tujuan_sukses(jalur: str, meta: dict) -> str:
    """Tambah anggota dari detail guru (tinjauan `halaman`=guru) kembali ke detail guru itu; Lepas kembali ke Lembaga
    dengan `?dilepas=<id akun>` (banner menuju akun guru itu); selain itu daftar Lembaga."""
    akun = meta.get("akun")
    if jalur.endswith("/anggota") and meta.get("halaman") == "guru" and type(akun) is str:
        return guru_ui.alamat_guru(akun) + "&pesan=lembaga"
    if jalur.endswith("/lepas") and type(akun) is str:
        return _tujuan_lepas(akun)
    return RUTE


def _tujuan_lepas(guru: str) -> str:
    """Lembaga + id akun guru yang baru dilepas. DB sudah commit: galat baca akun cukup kembali ke daftar polos."""
    try:
        akun = auth.cari_akun(guru)
    except (ValueError, OSError):
        return RUTE
    id_akun = (akun or {}).get("id_akun")
    if not isinstance(id_akun, str) or not _POLA_ID_AKUN.fullmatch(id_akun):
        return RUTE
    return "%s?%s=%s" % (RUTE, ui.KUNCI_DILEPAS, id_akun)


def tangani_post(penangan, jalur) -> bool:
    aksi = AKSI_POST.get(jalur)
    if aksi is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        data = admin_security.baca_form(penangan, maksimum_field=8)
        akun, tinjauan, _token = h._token_final(penangan, principal, data, aksi)
        if jalur == ui.RUTE_GANTI_KOORDINATOR:
            _post_koordinator(penangan, principal, data, akun, tinjauan)
        else:
            _jalankan(jalur, tinjauan["data"], data, akun["id_akun"])
    except PermissionError:
        h._galat(penangan, 403, "Form kedaluwarsa atau autentikasi ulang tidak sah.")
    except KoordinatorBerubah:
        h._galat(penangan, 409, "Koordinator sudah berubah sejak halaman tinjau dibuka. Tidak ada yang diubah.")
    except koordinator.PemulihanTertunda as galat:
        h._galat(penangan, 409, str(galat))
    except koordinator.SesiBerjalan as galat:
        h._galat(penangan, 409, str(galat))
    except koordinator.GantiKoordinatorDitolak as galat:
        h._galat(penangan, 409, "Ganti koordinator ditolak: %s" % galat)
    except toko.PenolakanLembaga:
        h._galat(penangan, 409, "Perubahan ditolak: lembaga atau guru sudah berubah (mis. lembaga sudah dibubarkan atau guru sudah terikat di lembaga lain). Muat ulang halaman, lalu coba lagi.")
    except NamaTidakCocok:
        h._galat(penangan, 400, ui.COPY_NAMA_TIDAK_COCOK)
    except ValueError:
        h._galat(penangan, 400, "Isian tidak sah.")
    except sqlite3.Error:
        h._galat(penangan, 503, "Layanan admin belum dapat menyelesaikan tindakan.")
    else:
        h._redirect(penangan, _tujuan_sukses(jalur, tinjauan["data"]))
    return True

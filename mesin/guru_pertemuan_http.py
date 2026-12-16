"""Rute guru `GET/POST /guru/pertemuan/<id>`: catat kehadiran dan jurnal satu pertemuan (Fase 2a-2).

Identitas HANYA dari sesi: `guru_id` = `id_akun` principal peran guru. `<id>` dari path dicocokkan dengan kepemilikan
di SQL (`guru_jadwal_baca.pertemuan_milik`). Selain pemilik (admin, murid, anonim, mode lokal, guru lain, id cacat
atau tak ada) jawaban 404 identik dengan rute tak dikenal (`lembaga_http._tidak_ada`).

Tulis hanya lewat `guru_pertemuan_dasar.catat`, dan hanya setelah urutan POST terpenuhi: token sah untuk aksi
`pertemuan:<id>`, jendela R1/R2 (`boleh_catat`), dan kelengkapan isian (R5). Anak diidentifikasi di form lewat
handle buram `anak_<handle>` yang dihitung ulang server; id mentah tidak pernah tampil.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import logging
import re
import urllib.parse
from typing import Dict, Optional

import auth
import form_token
import guru_catatan_aturan as catatan_aturan
import guru_catatan_dasar as catatan_dasar
import guru_catatan_form as formulir
import guru_jadwal_baca as baca
import guru_pengganti
import guru_jadwal_http as jadwal_http  # helper peran guru dan jam; modulnya tidak diubah di Fase 2
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as dasar
import guru_pertemuan_pages as halaman
import guru_pertemuan_tugas as tugas
import guru_tugas_buat as gtb
import guru_tugas_http as gth
import lembaga_http  # `_tidak_ada` dan `_alihkan`: jawaban 404 identik dan PRG
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)
RUTE_PREFIX = "/guru/pertemuan/"
DOMAIN_TOKEN_PERTEMUAN = b"guru-pertemuan-form-v1:"
DOMAIN_HANDLE_ANAK = b"anak-handle-v1:"
PANJANG_HANDLE = 16
POLA_ID = re.compile(r"[1-9][0-9]{0,17}")  # 1 sampai 18 digit tanpa nol di depan; selalu di bawah batas INTEGER
KUNCI_TOKEN = "token"
KUNCI_TOPIK = "topik"
TAMBAHAN = ("tambahan_1", "tambahan_2")
AWALAN_TOPIK = "Topik tambahan · "
AWALAN_ANAK = "anak_"
KUNCI_AKSI = "aksi"
KUNCI_MATERI = "materi"
AWALAN_CATATAN = "catatan_"
KUNCI_CATATAN_KELOMPOK = "catatan_kelompok"
AKSI_DRAF = "draf"
AKSI_KIRIM = "kirim"
AKSI_KE_STATUS = {AKSI_DRAF: catatan_aturan.STATUS_DRAF, AKSI_KIRIM: catatan_aturan.STATUS_TERKIRIM}
JENIS_KELOMPOK = "kelompok"
PESAN_TERSIMPAN = "tersimpan"
PESAN_TERKIRIM = "terkirim"
TEKS_TERSIMPAN = "Catatan tersimpan."
TEKS_TERKIRIM = "Catatan terkirim ke orang tua."
TEKS_PESAN = {PESAN_TERSIMPAN: TEKS_TERSIMPAN, PESAN_TERKIRIM: TEKS_TERKIRIM}
JUDUL_TOLAK = "Pertemuan belum bisa dicatat"
JUDUL_GALAT_SIMPAN = "Catatan belum tersimpan"
TEKS_GALAT_SIMPAN = "Catatan pertemuan belum bisa disimpan sekarang. Coba lagi sebentar."
JUDUL_CATATAN_TOLAK = "Catatan belum bisa dikirim"
JUDUL_GALAT_CATATAN = "Catatan sesi belum tersimpan"
TEKS_GALAT_CATATAN = ("Catatan sesi belum bisa disimpan sekarang. Kehadiran dan topik sudah tersimpan; "
                      "coba lagi sebentar.")
TEKS_TANPA_ANAK = "Belum ada anak di pertemuan ini."
JUDUL_TUGAS_BELUM = "Tugas belum tersimpan"
TEKS_CATATAN_SUDAH_TERSIMPAN = "Kehadiran dan catatan sudah tersimpan."
KETERANGAN_ALASAN = {
    aturan.ALASAN_DIBATALKAN: "Pertemuan ini dibatalkan, jadi tidak ada yang bisa dicatat.",
    aturan.ALASAN_BELUM_MULAI: "Pertemuan belum dimulai. Kehadiran dan jurnal bisa dicatat setelah pertemuan mulai.",
    aturan.ALASAN_TERKUNCI: "Jendela pencatatan sudah ditutup, 7 hari sejak pertemuan selesai. Hubungi admin untuk koreksi.",
}


# --- handle dan token -----------------------------------------------------------------------------

def handle_anak(principal, kunci: str, order_id: str) -> str:
    """Handle buram satu anak di satu pertemuan: HMAC kunci akun dengan domain terpisah dari token.

    Tidak memuat order_id; beda per akun, kunci pertemuan, dan order. Dipakai sebagai bagian nama field `anak_<handle>`.
    """
    akun = auth.cari_akun(principal.pengguna)
    if akun is None:
        raise ValueError("Akun pemegang sesi tidak ditemukan.")
    pesan = DOMAIN_HANDLE_ANAK + kunci.encode() + b"|" + order_id.encode()
    return hmac.new(bytes.fromhex(akun["kunci"]), pesan, hashlib.sha256).hexdigest()[:PANJANG_HANDLE]


def _aksi_token(pertemuan_id: int) -> str:
    return f"pertemuan:{pertemuan_id}"


def _buat_token(principal, sesi, pertemuan_id: int) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN_PERTEMUAN, aksi=_aksi_token(pertemuan_id))


def _token_sah(principal, sesi, pertemuan_id: int, token) -> bool:
    return form_token.token_sah(principal, sesi, token, domain=DOMAIN_TOKEN_PERTEMUAN,
                                aksi=_aksi_token(pertemuan_id))


# --- muat pertemuan milik guru ------------------------------------------------------------------

def _id_dari_jalur(jalur: str) -> Optional[int]:
    cocok = POLA_ID.fullmatch(jalur[len(RUTE_PREFIX):])
    return int(cocok.group(0)) if cocok else None


def _lengkapi_kunci(milik: dict) -> Optional[dict]:
    """Tambahkan `kunci` pertemuan. Data jadwal yang tak bisa membentuk kunci dianggap tak ada (404)."""
    try:
        kunci = aturan.kunci_pertemuan(milik["id_awal"], milik["ke"])
    except ValueError:
        _log.warning("kunci pertemuan tidak sah pada data jadwal")
        return None
    return {**milik, "kunci": kunci}


def _muat_pertemuan(principal, jalur: str, kini: str) -> Optional[dict]:
    """Pertemuan milik guru sesi beserta `kunci`, atau None. Tanpa principal guru tidak ada yang dibaca."""
    pertemuan_id = _id_dari_jalur(jalur)
    if principal is None or pertemuan_id is None or auth.cari_akun(principal.pengguna) is None:
        return None
    milik = jadwal_http._baca_admin(
        lambda kon: guru_pengganti.pertemuan_milik(kon, principal.id_akun, pertemuan_id, kini), None)
    if milik is None:
        return None
    return _lengkapi_kunci(milik)


# --- keadaan dan tampilan (GET) -----------------------------------------------------------------

def _keterangan(pertemuan: dict, kini: str) -> Optional[str]:
    """Alasan halaman hanya-baca; None bila form boleh tampil dan diisi."""
    alasan = aturan.boleh_catat(pertemuan["mulai"], pertemuan["menit"], pertemuan["dibatalkan"], kini)
    if alasan is not None:
        return KETERANGAN_ALASAN[alasan]
    if not pertemuan["anggota"]:
        return TEKS_TANPA_ANAK
    return None


def _keadaan_terkini(kunci: str, mulai: str) -> dict:
    try:
        return dasar.terkini(kunci, mulai)
    except dasar.GalatCatatan:
        _log.warning("catatan pertemuan tidak terbaca; form kosong ditampilkan")
        return {"topik": None, "hadir": {}}


def _opsi_topik() -> list:
    return [(id_topik, aturan.label_topik(id_topik)) for id_topik in aturan.daftar_topik_jurnal()]


def _anggota_tampilan(principal, pertemuan: dict, keadaan: dict, nama: dict, catatan: dict) -> list:
    """Anggota untuk halaman: nama, handle, status terkini, akses habis, dan catatan terkini. Tanpa order_id/siswa_id."""
    daftar = [
        {
            "nama": nama.get(a["siswa_id"], baca.PLACEHOLDER_NAMA),
            "handle": handle_anak(principal, pertemuan["kunci"], a["order_id"]),
            "status_terkini": keadaan["hadir"].get(a["order_id"]),
            "akses_habis": a["akses_habis"],
            "catatan": catatan.get(a["siswa_id"], {}).get("catatan_anak_ortu", ""),
        }
        for a in pertemuan["anggota"]
    ]
    return sorted(daftar, key=lambda anak: anak["nama"].casefold())


def _catatan_terkini(pertemuan: dict) -> Dict[int, dict]:
    """Versi catatan terkini (draf atau terkirim) per anak. Galat baca = form catatan kosong, bukan galat halaman."""
    try:
        return catatan_dasar.terkini_per_siswa(pertemuan["kunci"], pertemuan["mulai"],
                                               [a["siswa_id"] for a in pertemuan["anggota"]])
    except catatan_dasar.GalatCatatanSesi:
        _log.warning("catatan sesi tidak terbaca; form catatan kosong ditampilkan")
        return {}


def _catatan_form(terkini: Dict[int, dict]) -> dict:
    """Materi, catatan kelompok, dan status untuk form. Semua anak dalam satu pertemuan memakai status yang sama."""
    if not terkini:
        return {"materi": "", "kelompok": "", "status": None}
    keadaan = max(terkini.values(), key=lambda baris: baris.get("id", 0))
    materi = list(keadaan["materi"])
    tambahan = []
    if materi and materi[-1].startswith(AWALAN_TOPIK):
        opsi = {label: kode for kode, label in _opsi_topik()}
        nama = materi[-1][len(AWALAN_TOPIK):].split(" · ")
        if len(nama) <= 2 and all(n in opsi for n in nama):
            tambahan = [opsi[n] for n in nama]
            materi.pop()
    return {"materi": "\n".join(materi), "kelompok": keadaan["catatan_kelompok"] or "",
            "tambahan": tambahan, "dibuat": keadaan.get("dibuat"),
            "status": keadaan["status"]}


def _judul(pertemuan: dict, nama: dict) -> str:
    if pertemuan["jenis"] == "kelompok":
        return "Mini Class: " + (pertemuan["nama_kelompok"] or "")
    siswa = pertemuan["anggota"][0]["siswa_id"] if pertemuan["anggota"] else None
    return "Private: " + nama.get(siswa, baca.PLACEHOLDER_NAMA)


def _tampilan_halaman(penangan, principal, pertemuan: dict, pesan: Optional[str], kini: str) -> dict:
    keterangan = _keterangan(pertemuan, kini)
    keadaan = _keadaan_terkini(pertemuan["kunci"], pertemuan["mulai"])
    catatan = _catatan_terkini(pertemuan)
    nama = jadwal_http._nama_anak(a["siswa_id"] for a in pertemuan["anggota"])
    bisa_isi = keterangan is None
    return {
        "judul": _judul(pertemuan, nama),
        "jenis": pertemuan["jenis"],
        "ke": pertemuan["ke"],
        "mulai": pertemuan["mulai"],
        "menit": pertemuan["menit"],
        "anggota": _anggota_tampilan(principal, pertemuan, keadaan, nama, catatan),
        "topik_terkini": keadaan["topik"],
        "opsi_topik": _opsi_topik(),
        "catatan": _catatan_form(catatan),
        "edit": urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query).get("edit") == ["1"],
        "aksi_form": f"{RUTE_PREFIX}{pertemuan['id']}" if bisa_isi else None,
        "token": _buat_token(principal, penangan._ambil_token(), pertemuan["id"]) if bisa_isi else None,
        "pesan": pesan,
        "keterangan": keterangan or "",
        "tugas": tugas.tampilan(principal, pertemuan, kini) if bisa_isi else None,
    }


def _panel_isi(principal, pertemuan: dict, tampilan: dict) -> dict:
    """Panel Guru: isi awal materi dari soal "Bahas di kelas" dan kelompok saran tugas. Hanya mengubah view-model."""
    import guru_panel_http
    if tampilan["aksi_form"] is None or not guru_panel_http.aktif():
        return tampilan
    import guru_panel_sesi
    catatan = tampilan["catatan"]
    if catatan["status"] is None and not catatan["materi"]:
        nama = jadwal_http._nama_anak(a["siswa_id"] for a in pertemuan["anggota"])
        bahas = guru_panel_sesi.materi_bahas(principal.id_akun, pertemuan, nama)
        if bahas:
            catatan = {**catatan, "materi": "\n".join(bahas)}
    bagian = tampilan.get("tugas")
    if bagian and bagian.get("bisa_pilih"):
        saran = guru_panel_sesi.disarankan(principal.id_akun, pertemuan, bagian["opsi_topik"])
        bagian = {**bagian, "disarankan": saran} if saran else bagian
    return {**tampilan, "catatan": catatan, "tugas": bagian, "belum_diisi": _belum_diisi(principal, pertemuan["id"])}


def _belum_diisi(principal, pertemuan_id) -> list:
    """Catatan sesi lain yang masih tertunggak (kartu samping Panel Guru); pembaca gagal-diam = daftar kosong."""
    import guru_panel_baca as baca_panel
    import guru_panel_http
    import guru_panel_pages as pages
    kini = guru_panel_http._kini()
    belum = [p for p in baca_panel.catatan_belum_diisi(principal.id_akun, kini) if int(p["id"]) != int(pertemuan_id)]
    nama = baca_panel.nama_anak(p["siswa_id"] for p in belum if p.get("siswa_id") is not None)
    return [{"judul": guru_panel_http._judul_catatan(p, nama),
             "nama": ((p.get("nama_kelompok") or "Mini Class") if p["jenis"] == JENIS_KELOMPOK
                      else nama.get(p.get("siswa_id"), baca.PLACEHOLDER_NAMA)),
             "meta": "%s · %s · pertemuan %d" % (pages.NAMA_PAKET.get(p["jenis"], ""), pages.tanggal_pendek(p["mulai"]),
                                                int(p["ke"])),
             "href": "/guru/pertemuan/%d" % int(p["id"])} for p in belum]


def _pesan_get(jalur_penuh: str) -> Optional[str]:
    """Banner hanya dari kode tetap; nilai `pesan` lain diabaikan."""
    kueri = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    return TEKS_PESAN.get((kueri.get("pesan") or [""])[0])


def _kirim_halaman(penangan, principal, pertemuan: dict, pesan: Optional[str], kini: str) -> None:
    tampilan = _panel_isi(principal, pertemuan, _tampilan_halaman(penangan, principal, pertemuan, pesan, kini))
    import guru_panel_http
    import guru_pengganti_tawar as gpt
    if gpt.aktif():
        info_pg = jadwal_http._baca_admin(
            lambda kon: gpt.akses_terbatas_pengganti(kon, principal.id_akun, int(pertemuan["id"]), kini), None
        )
        if info_pg is not None:
            tampilan = {**tampilan, "info_pengganti": info_pg}
    if guru_panel_http.aktif():
        import guru_v2_pages
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_pages.laporan(
            tampilan, jadwal_http._ident(principal),
            menu=guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
            nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or ""))
        return
    penangan._kirim_privat(halaman.halaman_pertemuan(jadwal_http._ident(principal), tampilan,
                                                     guru_panel_http.menu_halaman("/guru/jadwal", principal)))


# --- POST: urutan wajib, tiap langkah gagal = berhenti tanpa tulis -------------------------------

def _kirim_tolak(penangan, kode: int, judul: str, teks: str) -> None:
    isi = halaman_pesan(judul, f"<h1>{html.escape(judul)}</h1><p>{html.escape(teks)}</p>")
    penangan._kirim_privat(isi, kode)


def _kirim_galat_laju(penangan, galat: GalatForm) -> None:
    if galat.status == 429:
        _kirim_tolak(penangan, 429, "Terlalu banyak permintaan", "Coba lagi sebentar.")
    else:
        penangan._tolak_isian(galat.status)


def _peta_handle(principal, pertemuan: dict) -> Dict[str, str]:
    """Handle -> order_id untuk anggota yang dihitung ulang server. Tidak pernah diambil dari form."""
    return {handle_anak(principal, pertemuan["kunci"], a["order_id"]): a["order_id"]
            for a in pertemuan["anggota"]}


def _kunci_wajib(peta: Dict[str, str], kelompok: bool, ada_aksi: bool) -> frozenset:
    """Kunci yang harus ada. Tanpa `aksi` isian lama (kehadiran dan topik) saja; dengan `aksi` ikut materi dan catatan."""
    wajib = {KUNCI_TOKEN, KUNCI_TOPIK} | {AWALAN_ANAK + handle for handle in peta}
    if ada_aksi:
        wajib |= {KUNCI_MATERI} | {AWALAN_CATATAN + handle for handle in peta}
        if kelompok:
            wajib.add(KUNCI_CATATAN_KELOMPOK)
    return frozenset(wajib)


def _kunci_form_sah(data: dict, peta: Dict[str, str], kelompok: bool, tugas_berlaku: bool = False) -> bool:
    """Semua kunci wajib ada dan tidak ada kunci asing. `tugas_topik` hanya bila bagian tugas berlaku (D2a)."""
    ada_aksi = KUNCI_AKSI in data
    wajib = _kunci_wajib(peta, kelompok, ada_aksi)
    izin = wajib | {KUNCI_AKSI} | ({tugas.KUNCI_TUGAS} if tugas_berlaku else set())
    if ada_aksi:
        izin = izin.union(TAMBAHAN)
    kunci = set(data)
    return kunci <= izin and wajib <= kunci


def _hadir_dari_form(data: dict, peta: Dict[str, str]) -> Optional[Dict[str, str]]:
    """Pemetaan order_id -> status; None bila ada status yang tidak sah. Semua anggota wajib ada (R5)."""
    hadir = {}
    for handle, order_id in peta.items():
        status = data[AWALAN_ANAK + handle]
        if not aturan.status_sah(status):
            return None
        hadir[order_id] = status
    return hadir


def _jalur_tersimpan(pertemuan_id: int, pesan: str = PESAN_TERSIMPAN) -> str:
    return f"{RUTE_PREFIX}{pertemuan_id}?pesan={pesan}"


def _baris_catatan(principal, pertemuan: dict, data: dict, peta: Dict[str, str], kelompok: bool,
                   kini: str) -> Optional[tuple]:
    """Baris catatan tervalidasi bila ada `aksi`; None bila tidak. Tanpa I/O: galat (ValueError) sebelum tulis apa pun."""
    if KUNCI_AKSI not in data:
        return None
    status = AKSI_KE_STATUS.get(data[KUNCI_AKSI])
    if status is None:
        raise ValueError("Aksi catatan tidak dikenal.")
    materi = catatan_aturan.baca_materi(data[KUNCI_MATERI])
    tambahan = [data[k] for k in TAMBAHAN if data.get(k)]
    if tambahan:
        if any(not aturan.topik_sah(t) for t in tambahan) or len(set([data[KUNCI_TOPIK], *tambahan])) != len(tambahan) + 1:
            raise ValueError("Pilih topik yang berbeda dari daftar.")
        if status == catatan_aturan.STATUS_TERKIRIM and not materi:
            raise ValueError("Isi materi yang dibahas sebelum mengirim.")
        if len(materi) >= catatan_aturan.MAKS_MATERI_BARIS:
            raise ValueError("Dengan topik tambahan, isi maksimal empat baris materi.")
        materi.append(AWALAN_TOPIK + " · ".join(aturan.label_topik(t) for t in tambahan))
    siswa_per_order = {a["order_id"]: a["siswa_id"] for a in pertemuan["anggota"]}
    catatan_anak = {siswa_per_order[order_id]: data[AWALAN_CATATAN + handle] for handle, order_id in peta.items()}
    return catatan_dasar.bentuk_baris(
        pertemuan_ref=pertemuan["kunci"], mulai=pertemuan["mulai"], pertemuan_ke=pertemuan["ke"],
        guru_akun=principal.id_akun, materi=materi,
        catatan_anak_ortu=catatan_anak,
        catatan_kelompok=data[KUNCI_CATATAN_KELOMPOK] if kelompok else None,
        status=status, dibuat=kini,
    )


def _simpan_jurnal(penangan, principal, pertemuan: dict, topik: str, hadir: dict, kini: str) -> bool:
    """Kehadiran dan topik (jurnal lama). False bila sudah dibalas 400 atau 503."""
    try:
        dasar.catat(kunci=pertemuan["kunci"], pertemuan_id=pertemuan["id"], mulai=pertemuan["mulai"],
                    topik=topik, hadir=hadir, oleh=principal.id_akun, peran="guru", pada=kini)
    except ValueError:
        penangan._tolak_isian()
        return False
    except dasar.GalatCatatan:
        _log.warning("catatan pertemuan gagal ditulis")
        _kirim_tolak(penangan, 503, JUDUL_GALAT_SIMPAN, TEKS_GALAT_SIMPAN)
        return False
    return True


def _simpan_catatan(penangan, baris: tuple) -> bool:
    """Catatan sesi. Titik pemicu notifikasi orang tua ada di nilai kembali `catat` (belum ada pengirim)."""
    try:
        catatan_dasar.catat(baris)
    except catatan_dasar.GalatCatatanSesi:
        _log.warning("catatan sesi gagal ditulis")
        _kirim_tolak(penangan, 503, JUDUL_GALAT_CATATAN, TEKS_GALAT_CATATAN)
        return False
    return True


def _kirim_galat_tugas(penangan, galat: gtb.GalatBuat) -> None:
    """Galat sebelum tulis apa pun (tenggat, baca): status dan teks dari rute tugas."""
    status, teks = gth.STATUS_GALAT_BUAT[galat.kode]
    _kirim_tolak(penangan, status, gth.JUDUL_TOLAK, teks)


def _buat_tugas(penangan, principal, rencana: dict, kini: str) -> bool:
    """Tugas setelah jurnal dan catatan tersimpan. Gagal = 503 dengan pengakuan bahwa kehadiran dan catatan sudah ada."""
    try:
        tugas.buat(principal, rencana, kini)
    except gtb.GalatBuat as galat:
        _log.warning("tugas pertemuan gagal dibuat: %s", galat.kode)
        _kirim_tolak(penangan, 503, JUDUL_TUGAS_BELUM,
                     f"{TEKS_CATATAN_SUDAH_TERSIMPAN} {gth.STATUS_GALAT_BUAT[galat.kode][1]} "
                     "Buka Edit laporan dan pilih kembali tugas. Anak yang sudah mendapat tugas tidak akan mendapat duplikat.")
        return False
    return True


def _catat_isian(penangan, principal, pertemuan: dict, data: dict, kini: str) -> None:
    peta = _peta_handle(principal, pertemuan)
    kelompok = pertemuan["jenis"] == JENIS_KELOMPOK
    ctx_tugas = tugas.konteks(principal, pertemuan, kini)
    if not _kunci_form_sah(data, peta, kelompok, tugas_berlaku=ctx_tugas is not None):
        penangan._tolak_isian()
        return
    topik = data[KUNCI_TOPIK]
    hadir = _hadir_dari_form(data, peta)
    if hadir is None or not aturan.topik_sah(topik):
        penangan._tolak_isian()
        return
    try:
        baris = _baris_catatan(principal, pertemuan, data, peta, kelompok, kini)
    except ValueError as galat:
        _kirim_tolak(penangan, 400, JUDUL_CATATAN_TOLAK, str(galat))
        return
    try:
        rencana = tugas.rencana(principal, data, ctx_tugas, pertemuan, kini)
    except gtb.GalatBuat as galat:
        _kirim_galat_tugas(penangan, galat)
        return
    except ValueError as galat:
        _kirim_tolak(penangan, 400, gth.JUDUL_TOLAK, str(galat))
        return
    if not _simpan_jurnal(penangan, principal, pertemuan, topik, hadir, kini):
        return
    if baris is not None and not _simpan_catatan(penangan, baris):
        return
    if rencana is not None and not _buat_tugas(penangan, principal, rencana, kini):
        return
    pesan = PESAN_TERKIRIM if data.get(KUNCI_AKSI) == AKSI_KIRIM else PESAN_TERSIMPAN
    lembaga_http._alihkan(penangan, _jalur_tersimpan(pertemuan["id"], pesan))


def _proses_post(penangan, principal, pertemuan: dict, kini: str) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        _kirim_galat_laju(penangan, galat)
        return
    data = formulir.baca_isian(penangan)
    if data is None:
        penangan._tolak_isian()
        return
    if not _token_sah(principal, penangan._ambil_token(), pertemuan["id"], data.get(KUNCI_TOKEN)):
        penangan._tolak_isian(403)
        return
    keterangan = _keterangan(pertemuan, kini)
    if keterangan is not None:
        _kirim_tolak(penangan, 409, JUDUL_TOLAK, keterangan)
        return
    _catat_isian(penangan, principal, pertemuan, data, kini)


# --- dispatcher ----------------------------------------------------------------------------------

def tangani_get(penangan, jalur: str) -> bool:
    """GET `/guru/pertemuan/<id>`. False untuk jalur di luar awalan; selain pemilik = 404 identik."""
    if not jalur.startswith(RUTE_PREFIX):
        return False
    principal = jadwal_http._principal_guru(penangan)
    kini = jadwal_http._kini()
    pertemuan = _muat_pertemuan(principal, jalur, kini)
    if pertemuan is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _kirim_halaman(penangan, principal, pertemuan, _pesan_get(penangan.path), kini)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/pertemuan/<id>`. Dipanggil setelah palang sandi dan guard asal dispatcher."""
    if not jalur.startswith(RUTE_PREFIX):
        return False
    principal = jadwal_http._principal_guru(penangan)
    kini = jadwal_http._kini()
    pertemuan = _muat_pertemuan(principal, jalur, kini)
    if pertemuan is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _proses_post(penangan, principal, pertemuan, kini)
    return True

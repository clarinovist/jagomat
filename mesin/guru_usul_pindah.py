"""Usul pindah kelompok Mini Class dari guru ke admin (mockup Panel Guru 28 Nov; keputusan Pemilik 30 Nov 2026).

Anak "jauh di depan" (`guru_kelompok_tabel.jauh_di_depan`, ambang 25 poin) -> guru menekan "Usulkan pindah ke admin"
-> satu baris terbuka di antrean Perlu admin Penempatan Murid (`private_minta_admin`, jenis `lainnya`, rincian berawalan
`AWALAN`; tabel yang sudah ada, tanpa skema baru). Admin yang memindah anak dan mengabari orang tua, lalu Tandai selesai.
Idempoten per order (indeks unik baris terbuka). Rincian tanpa nama/kontak: hanya angka persen.
POST `/guru/kelas/<klp>/usul-pindah` {token, anak}: guru dari sesi, kelompok milik guru (`detail_kelas`), sakelar
`panel_guru_aktif` hidup, `anak` = handle HMAC buram (bukan order_id), dan syarat jauh di depan DIHITUNG ULANG di server.
Selain itu 404 identik (bukan pemilik/sakelar mati) atau 400 tanpa tulis.
"""
from __future__ import annotations

import html
import logging
import urllib.parse
from typing import List, Optional

import form_token
import guru_jadwal_baca as baca
import guru_jadwal_http as jadwal_http
import guru_kelompok_tabel as tabel
import guru_pertemuan_http
import jadwal_private_otomatis as oto
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju

_log = logging.getLogger(__name__)
AWALAN = "Usul guru: pindah kelompok"
JENIS = "lainnya"
SUFIKS = "/usul-pindah"
DOMAIN_TOKEN = b"guru-usul-pindah-v1:"
BATAS_FORM = 2048


def rincian(persen: int, rata: int) -> str:
    return "%s (benar tugas %d%%, rata-rata kelompok %d%%)" % (AWALAN, persen, rata)


def adalah_usul(minta: dict) -> bool:
    return minta.get("jenis") == JENIS and str(minta.get("rincian", "")).startswith(AWALAN)


def order_diusulkan() -> set:
    try:
        return {m["order_id"] for m in oto.minta_admin_terbuka() if adalah_usul(m)}
    except Exception as galat:  # noqa: BLE001 - anggap belum diusulkan; tulis tetap idempoten
        _log.warning("usul pindah terbuka tidak terbaca: %s", type(galat).__name__)
        return set()


def _handle(principal, kelompok_id: str, order_id: str) -> str:
    return guru_pertemuan_http.handle_anak(principal, "usul:" + kelompok_id, order_id)


def _token(principal, penangan, kelompok_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=kelompok_id)


def bagian_detail(penangan, principal, kelompok_id: str, baris: List[dict]) -> str:
    """Kotak "jauh di depan" + tombol usul per anak di detail Mini Class; '' bila tidak ada."""
    jauh = tabel.jauh_di_depan(baris)
    if not jauh:
        return ""
    sudah = order_diusulkan()
    token = html.escape(_token(principal, penangan, kelompok_id), quote=True)
    kotak = []
    for b in jauh:
        teks = ("%s sudah jauh di depan kelompok: %d%% benar tugas, rata-rata kelompok %d%%. Admin yang mengatur pindahnya "
                "dan mengabari orang tua." % (b["nama"], b["persen"], b["rata"]))
        if b["order_id"] in sudah:
            aksi = '<p class="jadwal-meta-st">Sudah diusulkan ke admin.</p>'
        else:
            aksi = ('<form method="post" action="/guru/kelas/%s%s"><input type="hidden" name="token" value="%s">'
                    '<input type="hidden" name="anak" value="%s"><button class="jadwal-tombol-st" type="submit">'
                    'Usulkan pindah ke admin</button></form>'
                    % (html.escape(kelompok_id), SUFIKS, token, html.escape(_handle(principal, kelompok_id, b["order_id"]))))
        kotak.append('<div class="jadwal-usul-st"><p>%s</p>%s</div>' % (html.escape(teks), aksi))
    return "".join(kotak)


def kandidat_beranda(guru_id: str, kini: str) -> List[dict]:
    """Untuk "Perlu kamu kerjakan": anak jauh di depan di kelompok guru ini yang belum diusulkan."""
    hasil = []
    sudah = None
    for k in jadwal_http._baca_admin(lambda kon: baca.daftar_kelas(kon, guru_id, kini), []):
        detail = jadwal_http._baca_admin(lambda kon: baca.detail_kelas(kon, guru_id, k["id"], kini), None)
        if detail is None or not detail["anggota"]:
            continue
        nama = jadwal_http._nama_anak(a["siswa_id"] for a in detail["anggota"])
        baris = jadwal_http._baca_admin(lambda kon: tabel.tabel(kon, k["id"], detail, nama, guru_id, kini), [])
        jauh = tabel.jauh_di_depan(baris)
        if jauh and sudah is None:
            sudah = order_diusulkan()
        hasil += [{"nama": b["nama"], "kelompok_id": k["id"], "kelompok": k["nama"]}
                  for b in jauh if b["order_id"] not in (sudah or set())]
    return hasil


def _kelompok_dari_jalur(jalur: str) -> Optional[str]:
    if not (jalur.startswith(jadwal_http.PREFIX_KELAS) and jalur.endswith(SUFIKS)):
        return None
    return jalur[len(jadwal_http.PREFIX_KELAS):-len(SUFIKS)]


def _form(penangan) -> Optional[dict]:
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None or penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True,
                                         strict_parsing=bool(tubuh), max_num_fields=3)
    except (UnicodeDecodeError, ValueError):
        return None
    if set(pasangan) != {"token", "anak"} or any(len(v) != 1 for v in pasangan.values()):
        return None
    return {k: v[0] for k, v in pasangan.items()}


def tangani_post(penangan, jalur: str) -> bool:
    kelompok_id = _kelompok_dari_jalur(jalur)
    if kelompok_id is None:
        return False
    import guru_panel_http
    principal = jadwal_http._principal_guru(penangan)
    kini = jadwal_http._kini()
    detail = None
    if principal is not None and guru_panel_http.aktif():
        detail = jadwal_http._baca_admin(lambda kon: baca.detail_kelas(kon, principal.id_akun, kelompok_id, kini), None)
    if detail is None:
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return True
    data = _form(penangan)
    if data is None:
        penangan._tolak_isian()
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"], domain=DOMAIN_TOKEN, aksi=kelompok_id):
        penangan._tolak_isian(403)
        return True
    nama = jadwal_http._nama_anak(a["siswa_id"] for a in detail["anggota"])
    baris = jadwal_http._baca_admin(lambda kon: tabel.tabel(kon, kelompok_id, detail, nama, principal.id_akun, kini), [])
    cocok = [b for b in tabel.jauh_di_depan(baris) if _handle(principal, kelompok_id, b["order_id"]) == data["anak"]]
    if not cocok:
        penangan._tolak_isian()
        return True
    try:
        oto.catat_minta_admin(cocok[0]["order_id"], JENIS, rincian(cocok[0]["persen"], cocok[0]["rata"]), kini)
    except Exception as galat:  # noqa: BLE001 - layanan belum siap; tanpa tulis sebagian
        _log.warning("usul pindah gagal dicatat: %s", type(galat).__name__)
        penangan._tolak_isian(503)
        return True
    lembaga_http._alihkan(penangan, jadwal_http.PREFIX_KELAS + kelompok_id)
    return True

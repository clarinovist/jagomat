"""Rute admin Paket Lomba: `/admin/lomba/<event>/paket/baru` dan `/admin/lomba/<event>/paket/<id>` (mockup U1).

Hanya pengelola berkuki yang menulis. Non-admin, anonim, event/paket tak dikenal, dan paket milik event lain = 404
identik. Urutan POST: pengelola (404), event dan paket ada (404), sesi berkuki dan asal sama (403), field persis (400),
token terikat event/paket/REVISI (403, termasuk form lama setelah paket diubah), event bukan arsip (409), isian sah
(400, form dikirim ulang). Harga produk lain dibaca ketat: tak terbaca = 503 tanpa tulis, tidak pernah ditebak.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from typing import Mapping, Optional, Tuple

import admin_http as h
import admin_lomba_http as event_http
import admin_lomba_pages as event_ui
import admin_lomba_paket_pages as ui
import admin_lomba_store as event_store
import admin_security
import database
import form_token
import lomba_paket_katalog as katalog
import pengaturan_les
import pengaturan_les_admin_http
import pesanan_alur

_log = logging.getLogger(__name__)

DOMAIN_TOKEN = b"admin-lomba-paket-v1:"
BARU = "baru"
KUNCI_TOKEN = event_http.KUNCI_TOKEN
FIELD_BARU = frozenset({KUNCI_TOKEN, ui.F_NAMA, ui.F_PERTEMUAN, ui.F_HARGA, ui.F_UPGRADE})
FIELD_UBAH = FIELD_BARU | {ui.F_STATUS}
MAKS_FIELD = 8
_POLA_JALUR = re.compile(re.escape(event_ui.RUTE) + r"/([^/]+)/paket/(baru|[1-9][0-9]{0,9})", re.ASCII)
_POLA_ANGKA = re.compile(r"[0-9]{1,9}", re.ASCII)
_GALAT = (sqlite3.Error, OSError)


class _TidakAda(Exception):
    """Event atau paket tidak dikenal: 404 identik."""


def _pecah(jalur: str) -> Optional[Tuple[str, str]]:
    cocok = _POLA_JALUR.fullmatch(jalur)
    if cocok is None or event_store.POLA_ID.fullmatch(cocok.group(1)) is None:
        return None
    return cocok.group(1), cocok.group(2)


def _muat(id_event: str, akhiran: str):
    """(event, paket atau None untuk paket baru); selain itu _TidakAda."""
    event = event_store.ambil_event(id_event)
    if event is None:
        raise _TidakAda()
    if akhiran == BARU:
        return event, None
    with database.buka() as kon:
        paket = katalog.ambil(kon, id_event, int(akhiran))
    if paket is None:
        raise _TidakAda()
    return event, paket


def _aksi(event: Mapping, paket) -> str:
    return "baru:%s" % event["id"] if paket is None else "ubah:%d:%d" % (paket.id, paket.revisi)


def _token(principal, sesi: str, event: Mapping, paket) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=_aksi(event, paket))


def _kirim_form(penangan, principal, sesi: str, event, paket, nilai, *, pesan: str = "", kode: int = 200) -> None:
    aksi = ui.rute(event["id"], BARU if paket is None else str(paket.id))
    event_http._kirim(penangan, principal, ui.halaman_form(
        event, nilai, _token(principal, sesi, event, paket), aksi, baru=paket is None, pesan=pesan), kode)


def _get(penangan, principal, id_event: str, akhiran: str) -> None:
    event, paket = _muat(id_event, akhiran)
    event_http._kueri_kosong(penangan)
    if event["status"] == event_store.STATUS_ARSIP:
        raise _TidakAda()
    sesi = h._wajib_cookie(penangan, principal)
    _kirim_form(penangan, principal, sesi, event, paket, ui.nilai_kosong() if paket is None else ui.nilai_dari(paket))


def _angka(teks: str, label: str) -> int:
    if _POLA_ANGKA.fullmatch(teks) is None:
        raise katalog.PaketTolak("%s harus angka saja, tanpa titik atau spasi." % label)
    return int(teks)


def _isian(data: Mapping) -> katalog.Isian:
    mentah = katalog.Isian(data[ui.F_NAMA], _angka(data[ui.F_PERTEMUAN], "Jumlah pertemuan"),
                           _angka(data[ui.F_HARGA], "Harga"), _angka(data[ui.F_UPGRADE], "Harga upgrade"))
    return katalog.periksa(mentah, pengaturan_les_admin_http._harga_kelas_aktif(), pengaturan_les.harga_harian_ketat())


def _simpan(principal, event: Mapping, paket, data: Mapping) -> str:
    isian, kini = _isian(data), pesanan_alur._sekarang()
    with database.buka() as kon:
        if paket is None:
            katalog.buat(kon, event["id"], isian, oleh=principal.pengguna, kini=kini)
            return "paket_dibuat"
        katalog.ubah(kon, paket, isian, data[ui.F_STATUS], oleh=principal.pengguna, kini=kini)
        return "paket_tersimpan"


def _post(penangan, principal, id_event: str, akhiran: str) -> None:
    event, paket = _muat(id_event, akhiran)
    sesi = h._wajib_cookie(penangan, principal)
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    if set(data) != (FIELD_BARU if paket is None else FIELD_UBAH):
        raise ValueError("field paket lomba tidak sah")
    if not form_token.token_sah(principal, sesi, data[KUNCI_TOKEN], domain=DOMAIN_TOKEN, aksi=_aksi(event, paket)):
        raise PermissionError("token paket lomba tidak sah")
    if event["status"] == event_store.STATUS_ARSIP:
        return h._galat(penangan, 409, event_ui.COPY_ARSIP_TERKUNCI)
    try:
        hasil = _simpan(principal, event, paket, data)
    except katalog.PaketTolak as galat:
        nilai = {**ui.nilai_kosong(), **{k: v for k, v in data.items() if k != KUNCI_TOKEN}}
        return _kirim_form(penangan, principal, sesi, event, paket, nilai, pesan=str(galat), kode=400)
    except katalog.PaketBerubah:
        return h._galat(penangan, 409, event_http.COPY_TOKEN)
    h._redirect(penangan, "%s/%s?hasil=%s" % (event_ui.RUTE, event["id"], hasil))


def _tangani(penangan, jalur, kerja) -> bool:
    pecah = _pecah(jalur)
    if pecah is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        kerja(penangan, principal, *pecah)
    except _TidakAda:
        h._tidak_ada(penangan)
    except event_http._TidakAda:
        h._tidak_ada(penangan)
    except PermissionError:
        h._galat(penangan, 403, event_http.COPY_TOKEN)
    except ValueError:
        h._galat(penangan, 400, event_http.COPY_ISIAN)
    except _GALAT as galat:
        _log.warning("paket lomba gagal diproses: %s", type(galat).__name__)
        h._galat(penangan, 503, event_ui.COPY_LAYANAN)
    return True


def tangani_get(penangan, jalur) -> bool:
    return _tangani(penangan, jalur, _get)


def tangani_post(penangan, jalur) -> bool:
    return _tangani(penangan, jalur, _post)

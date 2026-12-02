"""Tawar pengganti dari kartu Ketersediaan (P9-3, KP-27): data tampilan + tiga POST (tawar, batal, konfirmasi ulang).

Dipakai hanya saat sakelar `pengganti_tawar_aktif` hidup; sakelar mati = kartu lama tanpa perubahan. Setiap POST memakai
tinjauan bertanda tangan dengan nama aksi sendiri; id pertemuan/izin/tawaran dari TINJAUAN, bukan form. Tawar menghitung ulang
di server (`pengganti_cek.calon_sah`): izin masih disetujui, pertemuan benar terdampak, guru aktif + kosong + cocok kelas,
dan pertemuan belum ditangani cara lain. Tidak ada skema baru.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Mapping

import admin_pesanan_aksi as aksi
import guru_izin
import guru_pengganti_tawar as gpt
import jadwal_admin_http as jah
import jadwal_dasar as jd
import kelas_dasar as kd
import pengganti_cek
import pesanan_alur as alur

AKSI_TAWAR = "izin_tawar"
AKSI_TAWAR_BATAL = "tawar_batal"
AKSI_TAWAR_KONFIRMASI = "tawar_konfirmasi"
AKSI_SEMUA = (AKSI_TAWAR, AKSI_TAWAR_BATAL, AKSI_TAWAR_KONFIRMASI)
_AKTIF = (gpt.STATUS_DITAWARKAN, gpt.STATUS_DITERIMA)


def kini_baku() -> str:
    return kd.ke_baku(alur.waktu_sekarang())


def _per_sesi(tawaran: List[dict]) -> Dict[int, dict]:
    """{pertemuan_id: {"aktif": tawaran ditawarkan/diterima terbaru, "ditolak": [id guru yang menolak]}}; daftar terbaru dulu."""
    hasil: Dict[int, dict] = {}
    for t in tawaran:
        item = hasil.setdefault(int(t["pertemuan_id"]), {"aktif": None, "ditolak": []})
        if t["status"] in _AKTIF and item["aktif"] is None:
            item["aktif"] = t
        elif t["status"] == gpt.STATUS_DITOLAK and t["guru_id"] not in item["ditolak"]:
            item["ditolak"].append(t["guru_id"])
    return hasil


def data_sesi(item: dict, per_sesi: Mapping[int, dict], guru_map: Mapping[str, str], kini: str,
              buat_token: Callable[[str, dict], object]) -> dict:
    """Tambahan view satu sesi terdampak untuk kartu tawar: perlu ditangani, mendadak (<24 jam), tawaran aktif, token."""
    izin = item["izin"]
    info = per_sesi.get(item["id"], {"aktif": None, "ditolak": []})
    aktif = info["aktif"]
    tawaran = None
    if aktif is not None:
        diterima = aktif["status"] == gpt.STATUS_DITERIMA
        tawaran = {
            "id": aktif["id"], "guru_nama": guru_map.get(aktif["guru_id"], "Guru"), "diterima": diterima,
            "menit": max(0, pengganti_cek.menit_sejak(aktif["ditawarkan_pada"], kini)),
            "token_batal": buat_token(AKSI_TAWAR_BATAL, {"target_id": aktif["id"]}),
            "token_konfirmasi": buat_token(AKSI_TAWAR_KONFIRMASI, {"target_id": aktif["id"]}) if diterima else None,
        }
    return {
        "perlu": pengganti_cek.perlu_penanganan(item["status"], izin),
        "mendadak": pengganti_cek.mendadak(item["mulai"], kini),
        "token_tawar": buat_token(AKSI_TAWAR, {"target_id": item["id"], "target_revisi": izin.id}),
        "tawaran": tawaran,
        "ditolak": [guru_map.get(g, "Guru") for g in info["ditolak"]],
    }


def per_sesi_dari_berkas() -> Dict[int, dict]:
    return _per_sesi(gpt.semua_tawaran())


# --- POST -----------------------------------------------------------------------------------------

def post_tawar(penangan, principal, kini: str) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TAWAR)
    aksi.wajib_field(data, frozenset({"guru_id"}))
    guru = jd.periksa_guru_id(data["guru_id"])
    pertemuan, izin_id = tinjauan["data"].get("target_id"), tinjauan["data"].get("target_revisi")
    item = pengganti_cek.calon_sah(pertemuan, izin_id, guru)
    if not pengganti_cek.perlu_penanganan(guru_izin.penanganan().get(pertemuan), item["izin"]):
        raise jd.JadwalKonflik("sesi sudah ditangani")
    gpt.tawarkan(pertemuan, izin_id, item["izin"].guru_id, guru, principal.id_akun, kini)


def _id_tawaran(tinjauan) -> int:
    tawaran_id = tinjauan["data"].get("target_id")
    if type(tawaran_id) is not int:
        raise ValueError("tawaran")
    return tawaran_id


def post_batal(penangan, principal, kini: str) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TAWAR_BATAL)
    aksi.wajib_field(data, frozenset())
    gpt.batalkan_admin(_id_tawaran(tinjauan), principal.id_akun, kini)


def post_konfirmasi(penangan, principal, kini: str) -> None:
    """Jalur ulang terima otomatis yang gagal: syarat dihitung ulang, gagal = 409 tanpa tulis."""
    tinjauan, data = jah._terima(penangan, principal, AKSI_TAWAR_KONFIRMASI)
    aksi.wajib_field(data, frozenset())
    gpt.konfirmasi_admin(_id_tawaran(tinjauan), principal.id_akun, kini, pemeriksa=gpt._pemeriksa_bawaan)


FUNGSI_POST = {AKSI_TAWAR: post_tawar, AKSI_TAWAR_BATAL: post_batal, AKSI_TAWAR_KONFIRMASI: post_konfirmasi}

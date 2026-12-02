"""Status pemetaan contoh soal Lomba (P7g-3b): fungsi murni, tanpa I/O dan tanpa impor DB.

Satu berkas dibaca sebagai `peta` (dict):
- "berlaku": baris pemetaan terbaru per nomor (dict dengan id, nomor, ringkas, topik, status, jenis_id);
- "maks": MAX id pemetaan saat kiriman terakhir (None bila belum pernah dikirim);
- "putusan": pemetaan_id -> "buat" | "tidak" untuk putusan yang berlaku.
Baris terkirim bila id <= maks. Hanya status baru dan varian yang perlu keputusan Pemilik.
"""
from typing import Dict, List, Mapping, Sequence

import lomba_contoh_bentuk as B

STATUS_BELUM = "Belum dipetakan"
STATUS_TANPA_BARU = "Tanpa jenis baru"
STATUS_PERLU_KIRIM = "Perlu dikirim"
STATUS_MENUNGGU = "Menunggu Pemilik"
STATUS_DIPUTUS = "Sudah diputus"
PETA_KOSONG: Mapping = {"berlaku": (), "maks": None, "putusan": {}}
PUTUSAN_BUAT = "buat"


def perlu_keputusan(baris: Mapping) -> bool:
    return baris["status"] in B.STATUS_PERLU_KEPUTUSAN


def terkirim(baris: Mapping, maks) -> bool:
    return maks is not None and baris["id"] <= maks


def belum_terkirim(peta: Mapping) -> List[Mapping]:
    return [b for b in peta["berlaku"] if perlu_keputusan(b) and not terkirim(b, peta["maks"])]


def menunggu_putusan(peta: Mapping) -> List[Mapping]:
    return [
        b for b in peta["berlaku"]
        if perlu_keputusan(b) and terkirim(b, peta["maks"]) and b["id"] not in peta["putusan"]
    ]


def status_berkas(peta: Mapping) -> str:
    berlaku = peta["berlaku"]
    if not berlaku:
        return STATUS_BELUM
    if not any(perlu_keputusan(b) for b in berlaku):
        return STATUS_TANPA_BARU
    if belum_terkirim(peta):
        return STATUS_PERLU_KIRIM
    if menunggu_putusan(peta):
        return STATUS_MENUNGGU
    return STATUS_DIPUTUS


def hitung_status(peta: Mapping) -> Dict[str, int]:
    return {status: sum(1 for b in peta["berlaku"] if b["status"] == status) for status in B.STATUS_PETA}


def ringkas_bank(daftar_peta: Sequence[Mapping]) -> Dict[str, int]:
    """Angka satu bank dari peta tiap berkas aktif yang memakainya. 'tercakup' = status Ada."""
    return {
        "unggahan": len(daftar_peta),
        "tercakup": sum(hitung_status(p)["ada"] for p in daftar_peta),
        "total": sum(len(p["berlaku"]) for p in daftar_peta),
        "menunggu": sum(len(menunggu_putusan(p)) for p in daftar_peta),
        "disetujui": sum(
            1 for p in daftar_peta for b in p["berlaku"] if p["putusan"].get(b["id"]) == PUTUSAN_BUAT),
    }

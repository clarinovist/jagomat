"""Kompetensi tugas guru: satu kompetensi = satu template_id di komposisi topik.

Daftar per topik adalah gabungan template dari komposisi semua level yang didukung topik (urut pertama muncul, tanpa
duplikat). Template yang ditolak palang pembuat soal (`generator.pastikan_template_dibuka`) atau materi pemilik-nya
dibuang, sama dengan palang jalur kirim (`database.buat_sesi_dari_urutan`). Nama tampil memakai
`template_labels.nama_tipe_soal`; nama kembar dalam satu topik dibedakan dengan akhiran " · varian N".

Modul ini murni: tanpa DB dan tanpa HTTP. `KOSONG` ("") berarti "Semua kompetensi" = jalur lama tanpa urutan khusus.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import generator
import question_context
import template_labels
import topics

KOSONG = ""
PEMISAH_VARIAN = " · varian "


def _template_unik(paket: topics.Topik) -> List[str]:
    """Template semua level (urut pertama muncul). Level yang dipakai = kunci `komposisi`, sama dengan pembuat lembar."""
    urut: Dict[str, None] = {}
    for level in paket.komposisi:
        for template_id in paket.komposisi_untuk(level):
            urut.setdefault(template_id, None)
    return list(urut)


def _boleh_dibuat(template_id: str) -> bool:
    """Palang jalur kirim: pembuat template, lalu materi pemilik template. Pemilik tak dikenal = ditolak."""
    pemilik = topics.pemilik_template(template_id)
    if pemilik is None:
        return False
    try:
        generator.pastikan_template_dibuka((template_id,))
        question_context.pastikan_materi_dibuka([pemilik])
    except ValueError:
        return False
    return True


def _beri_nama(template_ids: Sequence[str]) -> List[Tuple[str, str]]:
    """Nama tampil tiap template; nama kembar dalam satu topik diberi akhiran " · varian N" mulai N=2."""
    terpakai: Dict[str, int] = {}
    hasil = []
    for template_id in template_ids:
        nama = template_labels.nama_tipe_soal(template_id)
        ke = terpakai.get(nama, 0) + 1
        terpakai[nama] = ke
        hasil.append((template_id, nama if ke == 1 else "%s%s%d" % (nama, PEMISAH_VARIAN, ke)))
    return hasil


def daftar(topik_id: str) -> List[Tuple[str, str]]:
    """(template_id, nama) kompetensi satu topik yang boleh dibuat. Topik harus sudah lolos `aturan.topik_tugas_sah`."""
    paket = topics.ambil(topik_id)
    return _beri_nama([t for t in _template_unik(paket) if _boleh_dibuat(t)])


def pilihan(topik_tugas: Sequence[Tuple[str, str]]) -> List[Tuple[str, str, str]]:
    """(topik_id, template_id, nama) untuk setiap topik tugas, urut seperti daftar topik."""
    return [(topik_id, template_id, nama)
            for topik_id, _label in topik_tugas
            for template_id, nama in daftar(topik_id)]


def kompetensi_sah(topik_id: str, kompetensi) -> bool:
    """KOSONG selalu sah (jalur lama). Selain itu harus template yang terdaftar untuk topik itu."""
    if kompetensi == KOSONG:
        return True
    if type(kompetensi) is not str:
        return False
    return kompetensi in [template_id for template_id, _nama in daftar(topik_id)]


def tersedia_di_level(topik_id: str, template_id: str, level) -> bool:
    """Template ada di komposisi topik pada level itu. Level tak didukung topik = False (tanpa jatuh ke level bawaan)."""
    paket = topics.ambil(topik_id)
    return level in paket.komposisi and template_id in paket.komposisi_untuk(level)


def urutan(template_id: str, jumlah: int) -> Tuple[str, ...]:
    """Urutan generator untuk kompetensi: template yang sama sebanyak jumlah soal."""
    return (template_id,) * jumlah

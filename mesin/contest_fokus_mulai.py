"""Mulai Latihan Fokus di luar `contest_store`.

`contest_store` sengaja tidak berubah: berkas `*store*` masuk sidik kontrak rilis (`deploy.PROBE_KONTRAK`), dan
pasangan recovery yang dipin harus punya sidik yang sama. Modul ini memakai helper store yang sudah ada dan hanya
menambah dua hal:

- perakitan dari jenis terpilih (`contest_session.rakit_fokus`), menghindari soal 5 sesi terakhir dan contoh orang tua
  hari itu (`contest_contoh.contoh_anak`, fungsi yang sama dengan kartu orang tua);
- tanda Fokus (`contest_fokus.tandai`) di dalam SAVEPOINT luar yang membungkus `_simpan_sesi_baru`, jadi sesi, soal,
  dan tandanya masuk atau batal bersama. Yang kalah balapan melanjutkan sesi pemenang tanpa diberi tanda.

Kompromi yang diterima: rotasi jenis Latihan biasa (`contest_store._riwayat`) ikut menghitung sesi Fokus sebagai sesi
Latihan. Nilai terbaik, banding, tren, target, dan Sering salah tidak terpengaruh.
"""
from __future__ import annotations

import secrets
from typing import Optional, Sequence

import contest_contoh as CC
import contest_core as C
import contest_event as CE
import contest_fokus as CF
import contest_session as S
import contest_store as K
import contest_templates

_SAVEPOINT = "lomba_fokus_mulai"


def _rakit(kon, siswa_id: int, sekarang: int, seed: int, katalog: Sequence[C.Template],
           fokus_templates: Sequence[str]) -> S.Sesi:
    """Hanya jenis terpilih (urut prioritas); tanpa soal 5 sesi terakhir dan tanpa contoh orang tua hari ini."""
    dicari = {template.id: template for template in katalog}
    pilihan = [dicari[template_id] for template_id in fokus_templates if template_id in dicari]
    larangan, _ = K._riwayat(kon, siswa_id)
    contoh = {C.tanda_tangan(soal) for soal in CC.contoh_anak(kon, siswa_id, [t.id for t in pilihan], sekarang).values()
              if soal is not None}
    return S.rakit_fokus(seed, pilihan, frozenset().union(*larangan, contoh))


def _sesi_ini(kon, sesi_id: int, seed: int, sekarang: int) -> bool:
    """True bila sesi `sesi_id` memang yang baru dirakit di sini (bukan pemenang balapan)."""
    baris = kon.execute("SELECT seed, mulai_epoch FROM lomba_sesi WHERE id = ?", (sesi_id,)).fetchone()
    return baris is not None and int(baris[0]) == seed and int(baris[1]) == sekarang


def mulai(kon, siswa_id: int, sekarang: int, fokus_templates: Sequence[str], *, seed: Optional[int] = None,
          pool: Optional[Sequence[C.Template]] = None, durasi_detik: Optional[int] = None,
          paket_id: Optional[str] = None) -> K.SesiRingkas:
    """Lanjutkan sesi berjalan di event yang sama (tanpa tulis baru), atau rakit sesi Latihan Fokus baru bertanda.

    Aturan sesi berjalan dan event lain sama dengan `contest_store.mulai_atau_lanjut`. Pemanggil memegang transaksi tulis.
    """
    durasi = K.DURASI_DETIK if durasi_detik is None else durasi_detik
    K._periksa_mulai(K.LATIHAN, durasi)
    id_paket = CE.id_bawaan(kon) if paket_id is None else paket_id
    K._finalkan_habis(kon, siswa_id, sekarang)
    ada = K._berjalan(kon, siswa_id)
    if ada is not None:
        if K._paket_sesi(kon, ada.id) == id_paket:
            return ada
        K.kumpulkan(kon, siswa_id, ada.id, sekarang)
    seed = secrets.randbits(K.SEED_BIT) if seed is None else seed
    katalog = contest_templates.katalog() if pool is None else pool
    sesi = _rakit(kon, siswa_id, sekarang, seed, katalog, fokus_templates)
    kon.execute(f"SAVEPOINT {_SAVEPOINT}")
    try:
        ringkas = K._simpan_sesi_baru(kon, siswa_id, sekarang, seed, sesi, K.LATIHAN, durasi, id_paket)
        if _sesi_ini(kon, ringkas.id, seed, sekarang):
            CF.tandai(kon, ringkas.id, sekarang)
    except BaseException:
        kon.execute(f"ROLLBACK TO {_SAVEPOINT}")
        kon.execute(f"RELEASE {_SAVEPOINT}")
        raise
    kon.execute(f"RELEASE {_SAVEPOINT}")
    return ringkas

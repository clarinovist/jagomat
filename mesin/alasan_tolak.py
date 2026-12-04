"""Alasan tetap penolakan bukti transfer: empat pilihan admin plus catatan opsional untuk orang tua.

Admin memilih satu dari empat alasan tetap (`alasan_kode`) dan boleh menambah catatan (`catatan`). Server yang
menyusun teks `alasan` yang tersimpan dan tampil ke orang tua: label kanonis, lalu `. ` dan catatan bila diisi.
Kode di luar allow-list, catatan berkarakter kontrol (baris baru/tab dijadikan spasi lebih dulu), atau total di atas BATAS_ALASAN ditolak
sebagai ValueError: galat isian yang dipetakan `admin_pesanan_aksi.jalankan_aman` ke `copy_isian`.

Modul ini murni (tanpa I/O). Penyimpanan tetap di store masing-masing (pesanan_transfer, harian_langganan_dasar,
kelas_putusan) dan tidak berubah.
"""
from __future__ import annotations

import re
import unicodedata
from types import MappingProxyType

import kontrol_pil
from schema_transfer import BATAS_ALASAN

KODE_ALASAN = "alasan_kode"
FIELD_CATATAN = "catatan"
LABEL_ALASAN = MappingProxyType({
    "nominal": "Nominal tidak sesuai",
    "tak_terbaca": "Bukti tidak terbaca",
    "rekening": "Rekening tujuan salah",
    "tagihan_lain": "Bukti untuk tagihan lain",
})
PEMISAH = ". "
_SPASI_TEXTAREA = re.compile(r"[\r\n\t]+")  # Enter/tab di textarea browser = spasi, bukan galat
MAKS_CATATAN = BATAS_ALASAN - max(len(label) for label in LABEL_ALASAN.values()) - len(PEMISAH)
FIELD_WAJIB = frozenset({KODE_ALASAN})
FIELD_OPSIONAL = frozenset({FIELD_CATATAN})
PLACEHOLDER_CATATAN = "Contoh: nominal masuk Rp640.000, kurang Rp962."
COPY_GALAT_ALASAN = ("Pilih salah satu alasan; catatan opsional tanpa karakter kontrol. "
                     "Total alasan maks. %d karakter. Tidak ada yang diubah." % BATAS_ALASAN)


def field_html() -> str:
    """Field form tolak: kartu radio alasan (wajib, tanpa pilihan awal) dan catatan (opsional, dibatasi MAKS_CATATAN).

    Tanpa pilihan awal sama dengan select lama yang berplaceholder disabled: kirim tanpa memilih ditolak browser,
    dan server tetap menolak kode kosong/di luar allow-list."""
    alasan = kontrol_pil.kartu_radio(
        KODE_ALASAN, [(kode, label, "") for kode, label in LABEL_ALASAN.items()],
        legend="Alasan penolakan (dikirim ke orang tua)", required=True, tanpa_pilihan_awal=True)
    return (alasan + '<label>Catatan untuk orang tua (opsional)<textarea name="%s" maxlength="%d" placeholder="%s">'
            '</textarea></label>'
            % (FIELD_CATATAN, MAKS_CATATAN, PLACEHOLDER_CATATAN))


def _label_untuk(kode) -> str:
    """Satu-satunya pintu allow-list: kode harus string persis dan kunci `LABEL_ALASAN`; selain itu ValueError."""
    if type(kode) is not str or kode not in LABEL_ALASAN:
        raise ValueError("alasan tidak sah")
    return LABEL_ALASAN[kode]


def _catatan_bersih(nilai) -> str:
    """Catatan kosong atau tidak ada = tanpa catatan. Baris baru/tab (dari textarea) menjadi satu spasi; karakter
    kontrol lain (kategori C) ditolak, sehingga teks tersimpan tetap satu baris tanpa kontrol."""
    if nilai is None:
        return ""
    if type(nilai) is not str:
        raise ValueError("catatan tidak sah")
    nilai = _SPASI_TEXTAREA.sub(" ", nilai)
    if any(unicodedata.category(c).startswith("C") for c in nilai):
        raise ValueError("catatan tidak sah")
    return nilai.strip()


def susun_alasan(data: dict) -> str:
    """Teks `alasan` yang disimpan: label kanonis, ditambah `. ` dan catatan bila catatan tidak kosong."""
    label = _label_untuk(data.get(KODE_ALASAN))
    catatan = _catatan_bersih(data.get(FIELD_CATATAN))
    teks = label if not catatan else label + PEMISAH + catatan
    if len(teks) > BATAS_ALASAN:
        raise ValueError("alasan melebihi batas")
    return teks

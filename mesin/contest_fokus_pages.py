"""Layar pengantar Latihan Fokus untuk anak (F1, `/murid/lomba/fokus`): "Soal yang perlu diulang" + Mulai.

Murni render. Gerbang (sakelar, paket, jenis cukup) dijalankan `contest_http` sebelum fungsi ini dipanggil; halaman ini
tidak menyebut nama jenis soal apa pun.
"""
from __future__ import annotations

import contest_komponen as KP
import contest_pages as P
from contest_style import GAYA_AWAL

JUDUL = "Soal yang perlu diulang"
BUTIR = (
    "Soalnya dari jenis yang sebelumnya belum tepat",
    "Angkanya baru setiap kali",
    "Tidak mengubah nilai terbaikmu",
)


def halaman_pengantar(jumlah_soal: int, menit: int) -> bytes:
    butir = "".join(f"<li>{teks}</li>" for teks in BUTIR)
    isi = f"""{KP.bilah_beranda()}
<main class="isi"><section class="kartu kartu-awal">
{KP.maskot_kartu("menunjuk")}
<h1 class="judul">{JUDUL}</h1>
<p class="catatan-kecil">{int(jumlah_soal)} soal · {int(menit)} menit</p>
<ul class="fokus-butir">{butir}</ul>
<form method="post" action="{P.ALAMAT_MULAI}"><input type="hidden" name="mode" value="fokus">
<button type="submit" class="tombol besar">Mulai</button></form>
<a class="tombol sekunder" href="{P.ALAMAT_AWAL}">Kembali</a>
</section></main>"""
    return P.dokumen("Latihan Fokus", isi, gaya_tambahan=GAYA_AWAL)

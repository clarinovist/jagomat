"""Cari jam kosong (P9-3, S6): untuk menjawab orang tua "bisa hari apa, jam berapa?". Baca-saja lewat GET, tanpa skema.

Hitungannya SAMA dengan pilihan jam yang dilihat orang tua (`jadwal_private_otomatis`): delapan pertemuan pola dua hari +
satu jam, guru yang kosong di semua pertemuan itu (jadwal tetap - sesi terisi - izin), disaring `guru_kelas` untuk kelas
yang ditanyakan. Hanya nama guru dan jam; tanpa data anak. Tombol "Tawarkan ke orang tua" menyiapkan pesan WhatsApp siap salin lewat GET
(`admin_kapasitas_tawarkan`, tanpa menyimpan apa pun).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urlencode
from typing import Dict, List, Mapping, Optional, Tuple

import guru_jadwal_tetap_aturan as aturan
import guru_kelas
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as otomatis
import admin_kapasitas_tawarkan as tawarkan
import kapasitas
import kapasitas_baca as kb
import kontrol_pil

KUNCI = frozenset({"cj_kelas", "cj_a", "cj_b"})
KUNCI_TAWAR = frozenset({"cj_tawar"})  # opsional, hanya bersama KUNCI utama
KUNCI_SEMUA = KUNCI | KUNCI_TAWAR
KELAS_PILIHAN = tuple(range(1, 10))
HARI_B_BAWAAN = 2  # Rabu: pilihan awal hari kedua pada form (hari pertama Senin)
RUTE = "/admin/jadwal/kapasitas"
COPY_PILIH = "Pilih kelas dan dua hari."
COPY_PETUNJUK = ('Untuk menjawab orang tua: "bisa hari apa, jam berapa?". Dihitung dari jadwal tetap guru, sama dengan '
                 "pilihan jam yang dilihat orang tua (guru kosong di semua delapan pertemuan, cocok dengan kelasnya).")
COPY_TANPA_HASIL = "Tidak ada jam yang kosong di kedua hari untuk kelas ini. Coba pasangan hari lain."
COPY_TIDAK_SIAP = "Jam kosong belum bisa dihitung sekarang. Coba lagi beberapa saat."


@dataclass(frozen=True)
class Cari:
    kelas: int
    hari_a: int
    hari_b: int
    tawar: Optional[str] = None  # jam (`dsr.JAM_BOLEH`) yang ingin ditawarkan ke orang tua


@dataclass(frozen=True)
class Hasil:
    ada: Tuple[Tuple[str, Tuple[str, ...]], ...]  # (jam, nama guru)
    penuh: Tuple[str, ...]


def urai(kueri: Mapping[str, str]) -> Optional[Cari]:
    """Tanpa satupun kunci = None. Sebagian saja, kelas di luar 1-9, hari di luar Senin-Sabtu, atau hari kembar = ValueError."""
    ada = KUNCI & set(kueri)
    if not ada:
        if KUNCI_TAWAR & set(kueri):
            raise ValueError("cari")
        return None
    if ada != KUNCI:
        raise ValueError("cari")
    angka = []
    for kunci in ("cj_kelas", "cj_a", "cj_b"):
        nilai = kueri[kunci]
        if not (nilai.isascii() and nilai.isdigit() and len(nilai) == 1):
            raise ValueError(kunci)
        angka.append(int(nilai))
    kelas, a, b = angka
    if kelas not in KELAS_PILIHAN or a not in dsr.HARI_BOLEH or b not in dsr.HARI_BOLEH or a == b:
        raise ValueError("cari")
    tawar = kueri.get("cj_tawar")
    if tawar is not None and tawar not in dsr.JAM_BOLEH:
        raise ValueError("cj_tawar")
    return Cari(kelas, min(a, b), max(a, b), tawar)


def hitung(cari: Cari, kini_baku: str) -> Hasil:
    """Jam (`dsr.JAM_BOLEH`) yang punya guru kosong untuk dua hari pola itu, plus jam yang penuh. Galat baca merambat."""
    awal = jd.tanggal_wib(kini_baku)
    peta, guru_map, _sesi = kb.baca(awal, awal + timedelta(days=otomatis.HARI_CAKUPAN))
    blok = guru_kelas.saring_blok(dict(peta.blok), (cari.kelas,), guru_kelas.rentang_semua())
    peta_kelas = kapasitas.Peta(blok, peta.sesi, peta.izin, {g: v for g, v in peta.versi.items() if g in blok})
    ada: List[Tuple[str, Tuple[str, ...]]] = []
    penuh: List[str] = []
    for jam in dsr.JAM_BOLEH:
        try:
            waktu = otomatis.rencana(cari.hari_a, cari.hari_b, jam, kini_baku)
        except jd.JadwalTidakSah:
            continue
        guru = kapasitas.guru_kosong_semua(peta_kelas, waktu, dsr.MENIT_SESI)
        if guru:
            ada.append((jam, tuple(sorted((guru_map.get(g, "Guru") for g in guru), key=str.casefold))))
        else:
            penuh.append(jam)
    return Hasil(tuple(ada), tuple(penuh))


# --- render ---------------------------------------------------------------------------------------

def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


HARI_PILIHAN = tuple((h, aturan.NAMA_HARI[h]) for h in sorted(dsr.HARI_BOLEH))  # Senin-Sabtu; `urai` menolak Minggu.


# Pil kelas dan hari langsung mencari saat berubah (mockup). Tanpa skrip ini tombol "Cari jam kosong" tetap bekerja.
SKRIP_CARI = """(function(){
  var form = document.querySelector('form[data-cari-jam]');
  if (!form) { return; }
  form.addEventListener('change', function(){
    if (form.requestSubmit) { form.requestSubmit(); } else { form.submit(); }
  });
})();"""


def _form(cari: Optional[Cari], tersembunyi: Mapping[str, str]) -> str:
    """Form GET: pil kelas dan dua pil hari (radio). Nama field, nilai, dan bawaan sama dengan select lama."""
    sembunyi = "".join('<input type="hidden" name="%s" value="%s">' % (_e(k), _e(v)) for k, v in tersembunyi.items())
    pil_kelas = kontrol_pil.pil("cj_kelas", [(k, str(k)) for k in KELAS_PILIHAN],
                                cari.kelas if cari else None, legend="Kelas", kelas="kap-pil")
    pil_a = kontrol_pil.pil("cj_a", HARI_PILIHAN, cari.hari_a if cari else None,
                            legend="Hari pertama", kelas="kap-pil")
    pil_b = kontrol_pil.pil("cj_b", HARI_PILIHAN, cari.hari_b if cari else HARI_B_BAWAAN,
                            legend="Hari kedua", kelas="kap-pil")
    return ('<form method="get" action="%s" class="admin-form-pendek" data-cari-jam>%s%s%s%s'
            '<button class="admin-tombol admin-tombol-kecil" type="submit">Cari jam kosong</button></form>' % (
                RUTE, sembunyi, pil_kelas, pil_a, pil_b))


def _tautan_tawar(cari: Cari, jam: str, tersembunyi: Mapping[str, str]) -> str:
    """GET ke halaman yang sama dengan jam terpilih."""
    kueri = urlencode({**tersembunyi, "cj_kelas": cari.kelas, "cj_a": cari.hari_a, "cj_b": cari.hari_b, "cj_tawar": jam})
    return ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s?%s#h-tawarkan">%s</a>'
            % (RUTE, _e(kueri), _e(tawarkan.COPY_TOMBOL)))


def _hasil(cari: Cari, hasil: Hasil, tersembunyi: Optional[Mapping[str, str]] = None) -> str:
    tersembunyi = {} if tersembunyi is None else tersembunyi
    if not hasil.ada:
        isi = '<p class="admin-meta">%s</p>' % _e(COPY_TANPA_HASIL)
    else:
        isi = '<ul class="kap-daftar">%s</ul>' % "".join(
            '<li><span><strong>%s</strong> · %s</span>%s %s</li>' % (
                _e(jam), _e(", ".join(guru)), '<span class="kap-tanda">tinggal 1</span>' if len(guru) == 1 else "",
                _tautan_tawar(cari, jam, tersembunyi))
            for jam, guru in hasil.ada)
    nama = "%s &amp; %s" % (_e(aturan.NAMA_HARI[cari.hari_a]), _e(aturan.NAMA_HARI[cari.hari_b]))
    return isi + '<p class="admin-meta">Penuh untuk kelas %d di %s: %s.</p>' % (
        cari.kelas, nama, _e(", ".join(hasil.penuh) or "—"))


def kartu(cari: Optional[Cari], hasil: Optional[Hasil], galat: bool, tersembunyi: Mapping[str, str],
          tawaran: Optional[tawarkan.Tawaran] = None) -> str:
    """Kartu Cari jam kosong: form GET + hasil. `tersembunyi` = kueri halaman yang dipertahankan."""
    if galat:
        tubuh = '<p class="admin-galat">%s</p>' % _e(COPY_TIDAK_SIAP)
    elif cari is None or hasil is None:
        tubuh = '<p class="admin-meta">%s</p>' % _e(COPY_PILIH)
    else:
        tubuh = _hasil(cari, hasil, tersembunyi) + tawarkan.kartu(cari, tawaran)
    return ('<section class="admin-kartu kap-kartu kap-cari" aria-labelledby="h-cari"><div class="admin-kartu-kepala"><h2 id="h-cari">Cari jam kosong'
            '</h2></div><p class="admin-meta">%s</p>%s%s</section>' % (_e(COPY_PETUNJUK), _form(cari, tersembunyi), tubuh))

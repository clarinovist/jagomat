"""Peta kapasitas: mode Per jam / Per guru dan saring kelas (P9-3, S7). Baca-saja lewat GET, tanpa JS, tanpa skema.

Parameter (semua opsional, nilai di luar daftar = ValueError = 404 identik): `mode=guru`, `pk` (kelas wakil: 2 = kelas 1-3, 4,
5, 6), `hari` (1-7, hari yang ditampilkan di Per guru), `urut` (kosong|nama), `hanya=1`. Saring kelas hanya menyaring guru di peta Per jam
dan detail sel (lewat `guru_kelas.saring_blok`, aturan cocok kelas yang sama dengan penempatan). Per guru tetap memuat semua guru;
yang tidak mengajar kelas yang disaring dipudarkan. Sel Per guru memakai `kapasitas.peta_pekan` tanpa saringan, rumus yang sama dengan peta.
"""
from __future__ import annotations

import html
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Mapping, Optional, Tuple

import guru_jadwal_tetap_aturan as aturan
import guru_kelas
import kapasitas

KUNCI = frozenset({"mode", "pk", "hari", "urut", "hanya"})
KELAS_CHIP = (("", "Semua"), ("2", "1–3"), ("4", "4"), ("5", "5"), ("6", "6"))
URUT_SAH = ("kosong", "nama")
RUTE = "/admin/jadwal/kapasitas"
NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
BULAN_PENDEK = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


@dataclass(frozen=True)
class Tampil:
    guru: bool = False
    kelas: Optional[int] = None
    hari: int = 1
    urut: str = "kosong"
    hanya: bool = False


def urai(kueri: Mapping[str, str]) -> Tampil:
    mode = kueri.get("mode", "jam")
    if mode not in ("jam", "guru"):
        raise ValueError("mode")
    kelas = None
    if kueri.get("pk", "") != "":
        if kueri["pk"] not in {v for v, _ in KELAS_CHIP if v}:
            raise ValueError("pk")
        kelas = int(kueri["pk"])
    hari = kueri.get("hari", "1")
    if hari not in tuple("1234567"):
        raise ValueError("hari")
    urut = kueri.get("urut", "kosong")
    if urut not in URUT_SAH:
        raise ValueError("urut")
    hanya = kueri.get("hanya")
    if hanya not in (None, "1"):
        raise ValueError("hanya")
    return Tampil(mode == "guru", kelas, int(hari), urut, hanya == "1")


def saring_peta(peta: kapasitas.Peta, kelas: Optional[int], rentang=None) -> kapasitas.Peta:
    """Peta hanya berisi guru yang boleh mengajar kelas itu (tanpa kelas = peta apa adanya)."""
    if kelas is None:
        return peta
    rentang = guru_kelas.rentang_semua() if rentang is None else rentang
    blok = guru_kelas.saring_blok(dict(peta.blok), (kelas,), rentang)
    return kapasitas.Peta(blok, peta.sesi, peta.izin, {g: v for g, v in peta.versi.items() if g in blok})


def tautan(senin: date, pilih=None, tampil: Optional[Tampil] = None, **ubah) -> str:
    """Tautan GET halaman Ketersediaan dengan keadaan tampilan dipertahankan; `ubah` menimpa satu parameter tampil."""
    t = replace(tampil or Tampil(), **ubah)
    bagian = ["minggu=" + senin.isoformat()]
    if pilih is not None and not t.guru:
        bagian.append("sel=%d-%d" % pilih)
    if t.guru:
        bagian.append("mode=guru")
    if t.kelas is not None:
        bagian.append("pk=%d" % t.kelas)
    if t.guru and t.hari != 1:
        bagian.append("hari=%d" % t.hari)
    if t.guru and t.urut != "kosong":
        bagian.append("urut=" + t.urut)
    if t.guru and t.hanya:
        bagian.append("hanya=1")
    return "%s?%s" % (RUTE, "&".join(bagian))


# --- tabel Per guru --------------------------------------------------------------------------------

def baris_per_guru(peta_pekan: Mapping[Tuple[int, int], kapasitas.Sel], guru_map: Mapping[str, str], tampil: Tampil):
    """[(guru, nama, {menit: "kosong"|"terisi"}, jumlah kosong)] untuk hari yang dipilih, sudah diurut dan disaring."""
    waktu = sorted(m for (h, m) in peta_pekan if h == tampil.hari)
    baris = []
    for guru, nama in guru_map.items():
        sel = {}
        for m in waktu:
            isi = peta_pekan[(tampil.hari, m)]
            if guru in isi.kosong:
                sel[m] = "kosong"
            elif guru in isi.terisi:
                sel[m] = "terisi"
        if not sel:
            continue
        kosong = sum(1 for v in sel.values() if v == "kosong")
        if tampil.hanya and not kosong:
            continue
        baris.append((guru, nama, sel, kosong))
    if tampil.urut == "nama":
        baris.sort(key=lambda b: (b[1].casefold(), b[0]))
    else:
        baris.sort(key=lambda b: (-b[3], b[1].casefold(), b[0]))
    return waktu, baris


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _chip(href: str, label: str, aktif: bool) -> str:
    return '<a class="kap-pilih-guru-butir" href="%s"%s>%s</a>' % (_e(href), ' aria-current="true"' if aktif else "", _e(label))


def rentang_pekan(senin: date) -> str:
    """Rentang tanggal pekan seperti mockup: "8–14 Des", atau lintas bulan "29 Nov–5 Des"."""
    akhir = senin + timedelta(days=6)
    awal = str(senin.day) if senin.month == akhir.month else "%d %s" % (senin.day, BULAN_PENDEK[senin.month - 1])
    return "%s–%d %s" % (awal, akhir.day, BULAN_PENDEK[akhir.month - 1])


def rentang_teks(rentang) -> str:
    """Rentang kelas guru: "1–6", atau "4" bila hanya satu kelas."""
    awal, akhir = rentang
    return str(awal) if awal == akhir else "%d–%d" % (awal, akhir)


def chip_mode(senin: date, pilih, tampil: Tampil) -> str:
    mode = "".join((_chip(tautan(senin, pilih, tampil, guru=False), "Per jam", not tampil.guru),
                    _chip(tautan(senin, pilih, tampil, guru=True), "Per guru", tampil.guru)))
    return '<nav class="chips kap-pilih-guru" aria-label="Tampilan peta">%s</nav>' % mode


def chip_kelas(senin: date, pilih, tampil: Tampil) -> str:
    kelas = "".join(_chip(tautan(senin, pilih, tampil, kelas=int(v) if v else None), label,
                          (str(tampil.kelas) if tampil.kelas is not None else "") == v) for v, label in KELAS_CHIP)
    return ('<nav class="chips kap-pilih-guru" aria-label="Saring kelas"><span>Kelas</span>%s</nav>' % kelas)


def kepala(judul: str, senin: date, pilih, tampil: Tampil) -> str:
    """Kepala kartu peta: judul (HTML sudah aman) dan chip Per jam / Per guru dalam satu baris bila muat."""
    return '<div class="admin-kartu-kepala kap-kepala">%s%s</div>' % (judul, chip_mode(senin, pilih, tampil))


def _sel_guru(status, label: str = "") -> str:
    if status == "terisi":
        return '<td class="kap-g-isi">%s</td>' % _e(label or "terisi")
    if status == "kosong":
        return '<td class="kap-g-bisa">kosong</td>'
    return "<td>–</td>"


_LABEL_KELAS = {v: label for v, label in KELAS_CHIP}


def _sub_guru(guru: str, rentang: Mapping, kelas: Optional[int]) -> str:
    """Keterangan di bawah nama guru: SD a–b, dan bila tidak mengajar kelas yang disaring, tanda itu."""
    bagian = ["SD %s" % rentang_teks(rentang[guru])] if guru in rentang else []
    if not guru_kelas.cocok(rentang, guru, (kelas,)):
        bagian.append("tidak mengajar kelas %s" % _LABEL_KELAS[str(kelas)])
    return " · ".join(bagian)


def _label_guru(nama: str, sub: str) -> str:
    return _e(nama) + ('<br><span class="admin-meta">%s</span>' % _e(sub) if sub else "")


def _baris_html(guru: str, nama: str, sel, waktu, tampil: Tampil, penghuni: Mapping, terisi_minggu: str,
                rentang: Mapping) -> str:
    cel = "".join(_sel_guru(sel.get(m), penghuni.get((tampil.hari, m), {}).get(guru, "")) for m in waktu)
    pudar = "" if guru_kelas.cocok(rentang, guru, (tampil.kelas,)) else ' style="opacity:.4"'
    return '<tr%s><th scope="row">%s</th>%s<td>%s</td></tr>' % (
        pudar, _label_guru(nama, _sub_guru(guru, rentang, tampil.kelas)), cel, _e(terisi_minggu))


def kartu_per_guru(senin: date, pilih, tampil: Tampil, peta_pekan, guru_map: Mapping[str, str],
                   penghuni: Optional[Mapping] = None, terisi_minggu: Optional[Mapping] = None,
                   rentang: Optional[Mapping] = None) -> str:
    """Kartu Per guru seperti mockup. penghuni = {(hari, menit): {guru: label}} dari admin_kapasitas_penghuni; sel
    terisi tanpa label memakai kata "terisi". terisi_minggu = {guru: teks jam} dari lipatan (rumus sama); tanpa itu "—".
    rentang = {guru: (kelas_min, kelas_maks)} untuk keterangan SD dan pudar bila tidak mengajar kelas yang disaring."""
    nama_sel = penghuni or {}
    teks_minggu = terisi_minggu or {}
    rentang_guru = rentang or {}
    waktu, baris = baris_per_guru(peta_pekan, guru_map, tampil)
    hari = "".join(_chip(tautan(senin, pilih, tampil, hari=h), NAMA_HARI_PENDEK[h - 1], tampil.hari == h) for h in range(1, 8))
    urut = (_chip(tautan(senin, pilih, tampil, urut="kosong"), "Paling banyak kosong dulu", tampil.urut == "kosong")
            + _chip(tautan(senin, pilih, tampil, urut="nama"), "Urut nama", tampil.urut == "nama")
            + _chip(tautan(senin, pilih, tampil, hanya=not tampil.hanya), "Hanya yang masih kosong hari ini", tampil.hanya))
    kepala_tabel = "".join('<th scope="col">%s</th>' % _e(aturan.label_menit(m)) for m in waktu)
    kepala_tabel += '<th scope="col">Terisi / minggu</th>'
    isi = "".join(_baris_html(g, nama, sel, waktu, tampil, nama_sel, teks_minggu.get(g, "—"), rentang_guru)
                  for g, nama, sel, _k in baris)
    if not isi:
        isi = '<tr><td colspan="%d" class="admin-kosong">Tidak ada guru berjadwal di hari ini.</td></tr>' % (len(waktu) + 2)
    judul = '<h2 id="h-peta">Jadwal semua guru · %s</h2>' % _e(rentang_pekan(senin))
    return ('<section class="admin-kartu kap-kartu" aria-labelledby="h-peta">%s%s'
            '<nav class="chips kap-pilih-guru" aria-label="Hari">%s</nav><nav class="chips kap-pilih-guru" aria-label="Urutan">%s</nav>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Jadwal semua guru"><table class="admin-tabel kap-per-guru">'
            '<thead><tr><th scope="col">Guru</th>%s</tr></thead><tbody>%s</tbody></table></div></section>' % (
                kepala(judul, senin, pilih, tampil), chip_kelas(senin, pilih, tampil), hari, urut, kepala_tabel, isi))

"""Kartu "Laporan Perkembangan" di halaman orang tua (Fase 2): cek pertama vs cek ulang setelah paket + ringkasan paket.

Data dari `cek_ulang.laporan` (skor, kategori, ringkasan nama materi kedua cek, snapshot paket). Sejak Fase 7 (sakelar
`laporan_lengkap_aktif`) kunci `lengkap` dari `laporan_perkembangan_data` menambah halaman 2 cetak: riwayat skor semua
cek, aspek berpikir (hanya bila kedua cek 20 soal), perilaku belajar, dan catatan guru akhir paket (bila sudah diisi). Tanpa kunci, jawaban, malrule,
atau kode diagnosis. Tampil di `/murid/orang-tua` dan `/ortu/<token>` (keduanya halaman orang tua, PIN tirai berlaku di
akun murid). Cetak = dialog cetak browser (CSS print), tanpa JS. Semua teks di-escape.
"""
from __future__ import annotations

import html
from datetime import datetime
from typing import List, Optional

import design_tokens as T
import harian_langganan_dasar as h
import lencana_les
from peta_browser import SKRIP_CETAK

ID = "ortu-perkembangan"
JUDUL = "Laporan Perkembangan"
NAMA_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
COPY_CETAK = "Cetak / simpan PDF"
COPY_PENUTUP = ("Terima kasih sudah menemani belajar. Perubahan kecil yang konsisten lebih berarti daripada satu angka: "
                "pakai laporan ini untuk memilih langkah berikutnya, bukan untuk melabeli anak.")
COPY_DISCLAIMER = ("Laporan otomatis dari dua kali cek kemampuan. Hasil ini membaca pola dari soal yang dikerjakan, "
                   "bukan ujian menyeluruh atau tes psikologi.")
COPY_GRAFIK = "Riwayat skor"
COPY_GRAFIK_KET = "Garis ini bertambah setiap kali anak cek ulang."
NOSCRIPT_CETAK = "<noscript><style>.lp-cetak{display:none}</style></noscript>"
GAYA = f"""
.lp-skor {{ display: grid; grid-template-columns: 1fr 1fr; gap: {T.SP_3}; margin: {T.SP_3} 0; }}
.lp-skor div {{ padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_NETRAL_LATAR}; }}
.lp-skor b {{ display: block; font-size: {T.UKURAN_JUDUL_STITCH}; font-family: {T.FONT_HEADLINE}; }}
.lp-skor .lp-akhir {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.lp-daftar {{ margin: {T.SP_2} 0; padding-left: 1.2rem; }}
.lp-riwayat {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; list-style: none; padding: 0; margin: {T.SP_2} 0; }}
.lp-riwayat li {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_NETRAL_LATAR}; }}
.lp-riwayat b {{ display: block; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.lp-tabel {{ width: 100%; border-collapse: collapse; margin: {T.SP_2} 0; }}
.lp-tabel th, .lp-tabel td {{ text-align: left; padding: {T.SP_1} {T.SP_2}; border-bottom: 1px solid {T.BORDER_HALUS}; }}
.lp-materi {{ list-style: none; padding: 0; margin: {T.SP_2} 0; }}
.lp-materi li {{ padding: {T.SP_2} 0; border-bottom: 1px solid {T.BORDER_HALUS}; }}
.lp-materi small {{ display: block; color: {T.TEKS_VARIAN}; }}
.lp-catatan {{ white-space: pre-line; padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_BAIK_LATAR}; }}
.lp-tanggal {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_VARIAN}; }}
.lp-cetak {{ margin: {T.SP_2} 0; display: flex; justify-content: flex-end; }}
.lp-grafik {{ display: block; width: 100%; height: auto; margin: {T.SP_2} 0; }}
.lp-grafik-kisi {{ stroke: {T.BORDER_HALUS}; stroke-width: 1; }}
.lp-grafik-garis {{ fill: none; stroke: {T.AKSEN_MURID_UTAMA}; stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }}
.lp-grafik-titik {{ fill: {T.AKSEN_MURID_UTAMA}; }}
.lp-grafik-nilai {{ font-family: {T.FONT_HEADLINE}; font-weight: 800; fill: {T.TEKS_JUDUL}; }}
.lp-grafik-label {{ fill: {T.TEKS_VARIAN}; }}
.lp-legenda {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; list-style: none; padding: 0; margin: {T.SP_2} 0; }}
.lp-legenda li {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_NETRAL_LATAR};
  font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_JUDUL}; }}
.lp-legenda b {{ font-family: {T.FONT_HEADLINE}; }}
.lp-disclaimer {{ font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
@media print {{ #{ID} {{ break-inside: avoid; }} .lp-hal2 {{ break-before: page; }} .lp-cetak {{ display: none; }} }}
"""


def _e(nilai) -> str:
    return html.escape(str(nilai))


def _tanggal(teks) -> str:
    """Tanggal WIB pendek "14 Nov" dari stempel waktu baku; kosong bila tidak terbaca."""
    if not isinstance(teks, str) or not teks:
        return ""
    try:
        nilai = h.tanggal_wib(teks)
    except (TypeError, ValueError):
        return ""
    return f"{nilai.day} {NAMA_BULAN[nilai.month - 1]}"


def _poin_grafik(data: dict) -> List[dict]:
    """Titik grafik: seluruh riwayat bila ada (sakelar lengkap), selain itu dua cek yang dibandingkan."""
    riwayat = (data.get("lengkap") or {}).get("riwayat") or []
    if len(riwayat) >= 2:
        return [{"skor": int(r["skor"]), "tanggal": _tanggal(r.get("waktu")), "label": str(r.get("label") or "")}
                for r in riwayat]
    awal, akhir = data["awal"], data["akhir"]
    return [{"skor": int(awal["skor"]), "tanggal": _tanggal(awal.get("selesai_pada")), "label": "Cek pertama"},
            {"skor": int(akhir["skor"]), "tanggal": _tanggal(akhir.get("selesai_pada")), "label": "Cek ulang"}]


def _grafik(data: dict) -> str:
    """Grafik garis riwayat skor, SVG server-side tanpa JS (mockup 28 Nov 2026)."""
    poin = _poin_grafik(data)
    if len(poin) < 2:
        return ""
    jumlah = len(poin)
    kiri, kanan = 36, 288
    nilai = [p["skor"] for p in poin]
    bawah = min(nilai) - 5
    atas = max(nilai) + 5
    rentang = max(1, atas - bawah)

    def _x(i: int) -> float:
        return kiri + (kanan - kiri) * i / (jumlah - 1)

    def _y(skor: int) -> float:
        return 92 - (max(bawah, min(atas, skor)) - bawah) / rentang * 64

    isi = []
    for i, p in enumerate(poin):
        x, y = _x(i), _y(p["skor"])
        label = p["tanggal"] or (p["label"] if i in (0, jumlah - 1) else f"Cek {i + 1}")
        isi.append(f'<circle class="lp-grafik-titik" cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
                   f'<text class="lp-grafik-nilai" x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" '
                   f'font-size="12">{p["skor"]}</text>'
                   f'<text class="lp-grafik-label" x="{x:.1f}" y="110" text-anchor="middle" font-size="10">'
                   f'{_e(label)}</text>')
    garis = " ".join(f"{_x(i):.1f},{_y(p['skor']):.1f}" for i, p in enumerate(poin))
    aria = "; ".join(f"{p['tanggal'] or p['label']} skor {p['skor']}" for p in poin)
    return (f'<h3 class="funnel-sub-judul-st">{_e(COPY_GRAFIK)}</h3>'
            f'<svg class="lp-grafik" viewBox="0 0 320 120" role="img" aria-label="{_e(aria)}">'
            f'<title>{_e(aria)}</title>'
            f'<line class="lp-grafik-kisi" x1="{kiri}" y1="92" x2="{kanan}" y2="92"/>'
            f'<polyline class="lp-grafik-garis" points="{garis}"/>{"".join(isi)}</svg>'
            f'<p class="ortu-catatan-st">{_e(COPY_GRAFIK_KET)}</p>')


def _legenda(per_materi: Optional[dict]) -> str:
    """Hitungan kategori per materi awal -> akhir (4 soal per materi): Dikuasai, Perlu diperkuat, Belum dikuasai."""
    baris = (per_materi or {}).get("baris") or []
    if not baris:
        return ""
    kelompok = (("Dikuasai", lambda b: b["akhir"] >= b["total"], lambda b: b["awal"] >= b["total"]),
                ("Perlu diperkuat", lambda b: 0 < b["akhir"] < b["total"], lambda b: 0 < b["awal"] < b["total"]),
                ("Belum dikuasai", lambda b: b["akhir"] == 0, lambda b: b["awal"] == 0))
    butir = "".join(f'<li>{_e(nama)} <b>{sum(1 for b in baris if awal(b))} → {sum(1 for b in baris if kini(b))}</b></li>'
                    for nama, kini, awal in kelompok)
    return f'<ul class="lp-legenda">{butir}</ul>'


def _tanggal_baris(data: dict) -> str:
    """Baris "Cek 14 Nov → cek ulang 26 Des · setelah N sesi"; kosong bila tanggal tidak terbaca."""
    awal, akhir = _tanggal(data["awal"].get("selesai_pada")), _tanggal(data["akhir"].get("selesai_pada"))
    if not awal or not akhir:
        return ""
    sesi = (data.get("paket") or {}).get("jumlah")
    try:
        ekor = f" · setelah {int(sesi)} sesi" if sesi is not None else ""
    except (TypeError, ValueError):
        ekor = ""
    return f'<p class="lp-tanggal">Cek {_e(awal)} → cek ulang {_e(akhir)}{_e(ekor)}</p>'


def _tombol_cetak() -> str:
    """Tombol cetak memakai SKRIP_CETAK yang sudah disetujui (berhash CSP); tanpa JS tombol disembunyikan."""
    return (f'<p class="lp-cetak"><button type="button" class="ortu-peta-cetak-st" data-peta-cetak>'
            f'{_e(COPY_CETAK)}</button></p>{NOSCRIPT_CETAK}')


def teks_selisih(awal: int, akhir: int) -> str:
    beda = akhir - awal
    if beda > 0:
        return f"Naik {beda} poin dari cek pertama."
    if beda < 0:
        return f"Turun {-beda} poin dari cek pertama. Guru akan membahas bagian yang perlu diulang."
    return "Sama dengan cek pertama."


def kelompok_materi(awal: dict, akhir: dict) -> dict:
    """`naik` = dulu perlu, sekarang kuat; `masih` = masih perlu; `kuat` = kuat sekarang (selain yang naik)."""
    naik = [m for m in akhir["kuat"] if m in awal["perlu"]]
    return {"naik": naik, "masih": list(akhir["perlu"]), "kuat": [m for m in akhir["kuat"] if m not in naik]}


def _daftar(judul: str, isi: List[str]) -> str:
    if not isi:
        return ""
    butir = "".join(f"<li>{_e(m)}</li>" for m in isi)
    return f'<h3 class="funnel-sub-judul-st">{_e(judul)}</h3><ul class="lp-daftar">{butir}</ul>'


def _paket(paket: dict) -> str:
    bagian = [f'Hadir {int(paket["hadir"])} dari {int(paket["jumlah"])} pertemuan']
    if paket["tugas"]:
        bagian.append(f'tugas dikirim {int(paket["tugas_terkirim"])} dari {int(paket["tugas"])}')
    bagian.append(f'{int(paket["bintang"])} bintang')
    teks = "; ".join(bagian) + "."
    lencana = [lencana_les.nama(k) for k in paket["lencana"] if k in lencana_les.NAMA]
    baris_lencana = f'<p>Lencana: {_e(", ".join(lencana))}.</p>' if lencana else ""
    return (f'<h3 class="funnel-sub-judul-st">Selama paket</h3><p>{_e(teks)}</p>{baris_lencana}'
            + _daftar("Materi yang dilatih di les", list(paket["topik"])))


def _per_materi(per_materi: Optional[dict]) -> str:
    """Perubahan per materi (Fase C): "Dilatih di sesi N–M", benar awal -> akhir dari 4, status. Kosong bila tak ada."""
    if not per_materi:
        return ""
    butir = "".join(
        f'<li><b>{_e(b["materi"])}</b>'
        + (f'<small>{_e(b["dilatih"])}</small>' if b["dilatih"] else "")
        + f'{int(b["awal"])} → {int(b["akhir"])} dari {int(b["total"])} · {_e(b["status"])}</li>'
        for b in per_materi["baris"])
    return (f'<h3 class="funnel-sub-judul-st">Perubahan per materi</h3>'
            f'<p class="ortu-catatan-st">Soal benar dari 4 soal per materi: cek pertama → cek ulang.</p>'
            f'<ul class="lp-materi">{butir}</ul>')


def _cek_berikutnya(per_materi: Optional[dict]) -> str:
    if not per_materi:
        return ""
    return f'<p><strong>Cek ulang berikutnya:</strong> {_e(per_materi["berikutnya"])}</p>'


def _riwayat(riwayat) -> str:
    if len(riwayat) < 2:
        return ""
    butir = "".join(f'<li>{_e(r["label"])}<b>{int(r["skor"])}</b></li>' for r in riwayat)
    return f'<h3 class="funnel-sub-judul-st">Riwayat skor semua cek</h3><ul class="lp-riwayat">{butir}</ul>'


def _aspek(aspek) -> str:
    if not aspek:
        return ""
    from peta_aspek import NAMA_TINGKAT
    awal, akhir = aspek
    baris = "".join(f'<tr><td>{_e(NAMA_TINGKAT.get(a["tingkat"], a["tingkat"]))}</td><td>{a["benar"]}/{a["total"]}</td>'
                    f'<td>{b["benar"]}/{b["total"]}</td></tr>' for a, b in zip(awal, akhir) if a["total"] or b["total"])
    return ('<h3 class="funnel-sub-judul-st">Aspek berpikir</h3><table class="lp-tabel"><thead><tr><th>Aspek</th>'
            f'<th>Cek pertama</th><th>Cek ulang</th></tr></thead><tbody>{baris}</tbody></table>')


def _perilaku(perilaku) -> str:
    if not perilaku:
        return ""
    awal, akhir = perilaku

    def _rata(p) -> str:
        return "-" if p["rata_detik"] is None else "%d detik" % p["rata_detik"]
    baris = (f'<tr><td>Soal dilewati</td><td>{awal["dilewati"]}</td><td>{akhir["dilewati"]}</td></tr>'
             f'<tr><td>Rata-rata waktu per soal</td><td>{_rata(awal)}</td><td>{_rata(akhir)}</td></tr>'
             f'<tr><td>Jawaban terburu-buru</td><td>{awal["cepat"]}</td><td>{akhir["cepat"]}</td></tr>')
    return ('<h3 class="funnel-sub-judul-st">Perilaku belajar saat cek</h3><table class="lp-tabel"><thead><tr><th></th>'
            f'<th>Cek pertama</th><th>Cek ulang</th></tr></thead><tbody>{baris}</tbody></table>')


def _catatan(catatan) -> str:
    if not catatan:
        return ""
    return f'<h3 class="funnel-sub-judul-st">Catatan guru</h3><p class="lp-catatan">{_e(catatan["teks"])}</p>'


def _lengkap(lengkap: Optional[dict]) -> str:
    """Halaman 2 cetak (Fase 7): riwayat skor, aspek berpikir, perilaku, catatan guru. Kosong bila tidak ada data."""
    if not lengkap:
        return ""
    isi = _riwayat(lengkap["riwayat"]) + _aspek(lengkap["aspek"]) + _perilaku(lengkap["perilaku"]) + \
        _catatan(lengkap["catatan"])
    return f'<div class="lp-hal2">{isi}</div>' if isi else ""


def kartu_html(data: Optional[dict], nama_anak: str, kode_murid: Optional[str] = None) -> str:
    """Kartu laporan, atau "" bila belum ada cek ulang berskor."""
    if data is None:
        return ""
    awal, akhir = data["awal"], data["akhir"]
    materi = kelompok_materi(awal["ringkasan"], akhir["ringkasan"])
    berikut = materi["masih"]
    return (f'<style>{GAYA}</style><section class="ortu-kartu-st" id="{ID}" aria-labelledby="judul-perkembangan">'
            f'<h2 id="judul-perkembangan">{JUDUL}</h2>'
            f'<p>Perbandingan cek kemampuan {_e(nama_anak)} sebelum dan sesudah satu paket les.</p>'
            + (f'<p class="ortu-catatan-st">Kode murid: {_e(kode_murid)}</p>' if kode_murid else "")
            + _tanggal_baris(data) + _tombol_cetak()
            + '<div class="lp-skor">'
            f'<div><span>Cek pertama</span><b>{int(awal["skor"])}</b>{_e(awal["kategori"])}</div>'
            f'<div class="lp-akhir"><span>Cek ulang</span><b>{int(akhir["skor"])}</b>{_e(akhir["kategori"])}</div>'
            f'</div><p><strong>{_e(teks_selisih(int(awal["skor"]), int(akhir["skor"])))}</strong></p>'
            + _grafik(data)
            + _legenda(data.get("per_materi"))
            + _per_materi(data.get("per_materi"))
            + _daftar("Sekarang sudah kuat (dulu perlu dilatih)", materi["naik"])
            + _daftar("Sudah kuat", materi["kuat"])
            + _paket(data["paket"])
            + _daftar("Urutan belajar berikutnya", berikut)
            + _cek_berikutnya(data.get("per_materi"))
            + _lengkap(data.get("lengkap"))
            + f'<p>{_e(COPY_PENUTUP)}</p><p class="lp-disclaimer">{_e(COPY_DISCLAIMER)}</p>'
            + f'<script>{SKRIP_CETAK}</script></section>')

"""Kartu "Laporan Perkembangan" di halaman orang tua (Fase 2): cek pertama vs cek ulang setelah paket + ringkasan paket.

Data dari `cek_ulang.laporan` (skor, kategori, ringkasan nama materi kedua cek, snapshot paket). Sejak Fase 7 (sakelar
`laporan_lengkap_aktif`) kunci `lengkap` dari `laporan_perkembangan_data` menambah halaman 2 cetak: riwayat skor semua
cek, aspek berpikir (hanya bila kedua cek 20 soal), perilaku belajar, dan catatan guru akhir paket (bila sudah diisi). Tanpa kunci, jawaban, malrule,
atau kode diagnosis. Tampil di `/murid/orang-tua` dan `/ortu/<token>` (keduanya halaman orang tua, PIN tirai berlaku di
akun murid). Cetak = dialog cetak browser (CSS print), tanpa JS. Semua teks di-escape.
"""
from __future__ import annotations

import html
from typing import List, Optional

import design_tokens as T
import lencana_les

ID = "ortu-perkembangan"
JUDUL = "Laporan Perkembangan"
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
@media print {{ #{ID} {{ break-inside: avoid; }} .lp-hal2 {{ break-before: page; }} }}
"""


def _e(nilai) -> str:
    return html.escape(str(nilai))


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
            + ''
            '<div class="lp-skor">'
            f'<div><span>Cek pertama</span><b>{int(awal["skor"])}</b>{_e(awal["kategori"])}</div>'
            f'<div class="lp-akhir"><span>Cek ulang</span><b>{int(akhir["skor"])}</b>{_e(akhir["kategori"])}</div>'
            f'</div><p><strong>{_e(teks_selisih(int(awal["skor"]), int(akhir["skor"])))}</strong></p>'
            + _per_materi(data.get("per_materi"))
            + _daftar("Sekarang sudah kuat (dulu perlu dilatih)", materi["naik"])
            + _daftar("Sudah kuat", materi["kuat"])
            + _paket(data["paket"])
            + _daftar("Urutan belajar berikutnya", berikut)
            + _cek_berikutnya(data.get("per_materi"))
            + _lengkap(data.get("lengkap"))
            + '<p class="ortu-catatan-st">Simpan atau cetak laporan ini lewat menu cetak browser.</p></section>')

"""Halaman Lomba Panel Guru v2 (7d, 7f, T4b-B): pemilih event (aktif dan arsip), kepala event, ringkasan lintas anak,
daftar anak, Tugaskan banyak anak (event aktif saja), dan Catat hasil resmi per anak (sejak hari lomba).

Dibangun dari komponen `guru_v2_shell`. Yang dimuat hanya nama anak, kelas, hitungan latihan, dan hasil resmi;
kunci, jawaban benar, dan pembahasan tidak pernah ikut. Semua teks dari DB di-escape. Pesan dari kueri hanya lewat
daftar putih.
"""
from __future__ import annotations

import html
from typing import Dict, Optional

import contest_event as CE
import contest_guru_pages as H
import guru_lomba_baca as baca
import guru_v2_shell as S
import learning_profile
import lomba_hasil_resmi as hasil_resmi
import orang_tua_kartu_lomba as kartu

P = S.P
RUTE = "/guru/lomba"
RUTE_TUGASKAN = "/guru/lomba/tugaskan"
RUTE_HASIL = "/guru/lomba/hasil"
JUDUL = "Lomba"
JUDUL_HASIL = "Catat hasil lomba"
AWALAN_ARSIP = "Arsip: "
PESAN_HASIL: Dict[str, str] = {"ditugaskan": "Anak sudah ditugaskan ke Lomba.", "dicatat": "Hasil lomba sudah dicatat."}
PESAN_GALAT: Dict[str, str] = {"pilih": "Pilih minimal satu anak untuk ditugaskan."}
TEKS_KOSONG = "Tidak ada anak lain yang bisa ditugaskan."
TEKS_HASIL = "Catat hasil setelah lomba. Hanya anak yang sudah ditugaskan ke Lomba ini."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _hitung_mundur(hari: Optional[int]) -> str:
    """"Hari ini", "N hari lagi", atau "" bila event tanpa tanggal atau sudah lewat."""
    if hari is None or hari < 0:
        return ""
    return kartu.COPY_HARI_H if hari == 0 else kartu.COPY_HARI_LAGI % hari


def _teks_latihan(sesi: int, target: Optional[int]) -> str:
    if target is None:
        return kartu.COPY_LATIHAN_TANPA_TARGET % sesi
    return kartu.COPY_LATIHAN_TARGET % (sesi, target)


def _label_kelas(kelas: Optional[int]) -> str:
    return learning_profile.label_kelas_sekolah(kelas)


def _banner(hasil: str, galat: str) -> str:
    teks = PESAN_HASIL.get(hasil) or PESAN_GALAT.get(galat)
    return f'<div class="{P}banner" role="status">{_e(teks)}</div>' if teks else ""


def _label_event(pilihan: baca.PilihanEvent) -> str:
    """Nama event; event arsip diberi awalan "Arsip: " seperti pemilih di mockup."""
    return pilihan.paket.nama if pilihan.aktif else AWALAN_ARSIP + pilihan.paket.nama


def _opsi_event(pilihan: baca.PilihanEvent, terpilih: str) -> str:
    return '<option value="%s"%s>%s</option>' % (
        _e(pilihan.paket.id), " selected" if pilihan.paket.id == terpilih else "", _e(_label_event(pilihan)))


def _pemilih(data: baca.HalamanLomba) -> str:
    """Pemilih event: GET tanpa token. Daftar = event aktif lalu arsip yang punya anak guru ini (draf tidak pernah)."""
    opsi = "".join(_opsi_event(p, data.event_id) for p in data.pilihan)
    return S.kartu('<form method="get" action="%s"><label>Event <select name="event">%s</select></label> '
                   '<button class="%st %st-teal" type="submit">Buka</button></form>' % (RUTE, opsi, P, P))


def _kepala(data: baca.HalamanLomba) -> str:
    tanggal = CE.tanggal_teks(data.paket)
    rincian = " · ".join(x for x in (tanggal, _hitung_mundur(data.hari_lagi)) if x)
    return S.judul(data.paket.nama, sub=rincian)


def _ringkasan(data: baca.HalamanLomba) -> str:
    chip_latihan = S.chip(_teks_latihan(data.sesi_minggu_ini, data.target_minggu_ini), "hijau")
    chip_belum = S.chip("%d anak belum latihan %d hari" % (data.belum_latihan, baca.HARI_BELUM_LATIHAN),
                        "amber" if data.belum_latihan else "netral")
    return S.kartu('<h2>Ringkasan minggu ini</h2><div class="%schips">%s%s</div>' % (P, chip_latihan, chip_belum))


def _baris_anak(anak: baca.AnakLomba, aktif: bool) -> str:
    belum = S.chip("Belum latihan %d hari" % baca.HARI_BELUM_LATIHAN, "amber") if anak.belum_latihan else ""
    atur = S.tombol("Atur", H.alamat_progres(anak.siswa_id), gaya="garis", kecil=True) if aktif else ""
    return ('<li class="%sbaris"><strong>%s</strong> <span class="%ssub">%s · %s</span> %s %s</li>'
            % (P, _e(anak.nama), P, _e(_label_kelas(anak.kelas)), _e(_teks_latihan(anak.sesi_minggu_ini,
                                                                             anak.target_minggu_ini)),
               belum, atur))


def _daftar(data: baca.HalamanLomba) -> str:
    baris = "".join(_baris_anak(a, data.aktif) for a in data.ditugaskan)
    return S.kartu('<h2>Anak yang ditugaskan</h2><ul class="%sdaftar">%s</ul>' % (P, baris))


def _opsi_anak(anak: baca.AnakKandidat) -> str:
    return ('<label class="%sopsi"><input type="checkbox" name="siswa" value="%d"> %s '
            '<span class="%ssub">%s</span></label>'
            % (P, int(anak.siswa_id), _e(anak.nama), P, _e(_label_kelas(anak.kelas))))


def _form(data: baca.HalamanLomba, token: str) -> str:
    opsi = "".join(_opsi_anak(a) for a in data.kandidat)
    return ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="event" value="%s">%s'
            '<button class="%st %st-teal" type="submit">Tugaskan</button></form>'
            % (RUTE_TUGASKAN, _e(token), _e(data.event_id), opsi, P, P))


def _tugaskan(data: baca.HalamanLomba, token: str) -> str:
    """Kartu Tugaskan hanya untuk event aktif; event arsip tidak punya aksi ini."""
    if not data.aktif:
        return ""
    peserta = ("Peserta kelas %d sampai %d." % data.rentang_kelas) if data.rentang_kelas else ""
    isi = _form(data, token) if data.kandidat else '<p class="%ssub">%s</p>' % (P, TEKS_KOSONG)
    return S.kartu('<h2>Tugaskan</h2><p class="%ssub">%s</p>%s' % (P, _e(peserta), isi))


def _opsi_hasil(terpilih: str) -> str:
    kosong = '<option value=""%s>Pilih hasil</option>' % ("" if terpilih else " selected")
    return kosong + "".join(
        '<option value="%s"%s>%s</option>' % (_e(kode), " selected" if kode == terpilih else "", _e(label))
        for kode, label in hasil_resmi.LABEL_HASIL.items())


def _chip_hasil(anak: baca.AnakLomba) -> str:
    if anak.hasil is None:
        return S.chip("Belum dicatat", "netral")
    return S.chip(hasil_resmi.LABEL_HASIL.get(anak.hasil.hasil, ""), "hijau")


def _baris_hasil(anak: baca.AnakLomba, token_hasil: str, event_id: str) -> str:
    """Satu form per anak: Hasil (pilihan) dan Catatan opsional; PRG ke halaman yang sama dengan event yang sama."""
    sekarang = anak.hasil
    catatan = (sekarang.catatan or "") if sekarang else ""
    terpilih = sekarang.hasil if sekarang else ""
    return ('<li class="%sbaris"><form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="event" value="%s">'
            '<input type="hidden" name="siswa" value="%d"><strong>%s</strong> %s '
            '<select name="hasil" required>%s</select> '
            '<input type="text" name="catatan" maxlength="%d" value="%s" placeholder="Catatan (opsional)">'
            '<button class="%st %st-teal" type="submit">Simpan</button></form></li>'
            % (P, RUTE_HASIL, _e(token_hasil), _e(event_id), int(anak.siswa_id), _e(anak.nama), _chip_hasil(anak),
               _opsi_hasil(terpilih), hasil_resmi.MAKS_CATATAN, _e(catatan), P, P))


def _hasil(data: baca.HalamanLomba, token_hasil: str) -> str:
    """Catat hasil: form per anak sejak hari lomba (WIB); sebelum itu hanya judul dan kalimat "Muncul setelah"."""
    if not data.bisa_catat:
        return S.kartu('<h2>%s</h2><p class="%ssub">%s</p>'
                       % (JUDUL_HASIL, P, _e("Muncul setelah " + CE.tanggal_teks(data.paket))))
    baris = "".join(_baris_hasil(a, token_hasil, data.event_id) for a in data.ditugaskan)
    return S.kartu('<h2>%s</h2><p class="%ssub">%s</p><ul class="%sdaftar">%s</ul>'
                   % (JUDUL_HASIL, P, _e(TEKS_HASIL), P, baris))


def halaman(data: baca.HalamanLomba, *, token: str, token_hasil: str, menu: list, nama_guru: str, wa: str = "",
            hasil: str = "", galat: str = "") -> bytes:
    """Halaman Lomba lengkap dalam bingkai v2; `hasil`/`galat` hanya dipakai bila ada di daftar putih.

    Pemilih event (GET, tanpa token) di atas. Token Tugaskan dan token Catat hasil terpisah (domain berbeda); bagian
    Hasil diletakkan SETELAH Tugaskan supaya token pertama di halaman tetap token Tugaskan (bila kartu itu tampil).
    """
    isi = (_banner(hasil, galat) + _pemilih(data) + _kepala(data) + _ringkasan(data) + _daftar(data)
           + _tugaskan(data, token) + _hasil(data, token_hasil))
    return S.halaman(RUTE, menu, isi, judul=JUDUL, nama=nama_guru, wa=wa)

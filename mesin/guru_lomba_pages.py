"""Halaman Lomba Panel Guru v2 (7d, 7f, T4b-B): pemilih event (aktif dan arsip), kepala event, ringkasan lintas anak,
daftar anak, Tugaskan banyak anak (event aktif saja), dan Catat hasil resmi per anak (sejak hari lomba).

Dibangun dari komponen `guru_v2_shell`. Yang dimuat hanya nama anak, kelas, hitungan latihan, dan hasil resmi;
kunci, jawaban benar, dan pembahasan tidak pernah ikut. Semua teks dari DB di-escape. Pesan dari kueri hanya lewat
daftar putih.
"""
from __future__ import annotations

import html
from typing import Dict, Optional, Tuple

import contest_event as CE
import contest_guru_pages as H
import design_tokens as T
import contest_paket as PK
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
PESAN_HASIL: Dict[str, str] = {"ditugaskan": "Anak sudah ditugaskan ke Lomba.", "dicatat": "Hasil lomba sudah dicatat.",
                                H.HASIL_ATUR: H.PESAN_TERSIMPAN}
PESAN_GALAT: Dict[str, str] = {"pilih": "Pilih minimal satu anak untuk ditugaskan.", **H.PESAN_GALAT}
TEKS_KOSONG = "Tidak ada anak lain yang bisa ditugaskan."
TEKS_BELUM_ANAK = "Belum ada anak yang kamu tugaskan ke lomba ini."
TEKS_HASIL = "Catat hasil setelah lomba. Hanya anak yang sudah ditugaskan ke Lomba ini."
TEKS_HASIL_TAMPIL = "Hasil tampil di halaman orang tua dan riwayat anak. Tidak wajib diisi."
TEKS_TUGASKAN_BANTU = "Hanya anak yang kamu pegang. Anak langsung melihat Mode Lomba di berandanya."
JUDUL_DAFTAR = "Anak di lomba ini"
LABEL_TUGASKAN = "Tugaskan anak"
# "Tidak ikut" hanya bila DB sudah termigrasi; bawaan halaman = tanpa "Tidak ikut" (fail-closed).
KODE_HASIL_TANPA_TIDAK_IKUT: Tuple[str, ...] = tuple(
    kode for kode in hasil_resmi.LABEL_HASIL if kode != hasil_resmi.HASIL_TIDAK_IKUT)


_L = ".%slomba-g" % P
_GAYA = f"""<style>
{_L} .{P}pilih-ev {{ display: flex; align-items: center; gap: {T.SP_2}; margin: 0; }}
{_L} .{P}pilih-ev select {{ min-width: 220px; min-height: {T.TARGET_SENTUH}; border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL};
  border-radius: {T.RADIUS_KARTU}; padding: 0 10px; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; font: inherit; }}
{_L} .{P}guru-dua {{ grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); }}
{_L} .{P}laci-t {{ margin: 0 0 10px; }}
{_L} .{P}laci-t > summary {{ list-style: none; display: inline-flex; }}
{_L} .{P}laci-t > summary::-webkit-details-marker {{ display: none; }}
{_L} .{P}laci-t[open] {{ background: {T.PG_SEL_KALENDER}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU}; padding: 10px 12px; }}
{_L} .{P}laci-t form {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_2}; margin-top: {T.SP_2}; }}
{_L} .{P}anak-l {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: {T.SP_2}; }}
{_L} .{P}anak-b {{ display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; grid-template-areas: "av nama skor" "av chip chip";
  gap: 4px 12px; align-items: center; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: 14px; padding: 10px 12px; color: inherit; text-decoration: none; }}
{_L} .{P}anak-b:hover {{ border-color: {T.AKSEN_TEAL_TUA}; }}
{_L} .{P}anak-b[aria-current="true"] {{ border: 2px solid {T.AKSEN_TEAL_TUA}; background: {T.ANAK_HEADER_AVATAR_LATAR}; }}
{_L} .{P}anak-b .{P}av {{ grid-area: av; }}
{_L} .{P}ab-nama {{ grid-area: nama; min-width: 0; }}
{_L} .{P}ab-skor {{ grid-area: skor; text-align: right; }}
{_L} .{P}anak-b .{P}chip {{ grid-area: chip; justify-self: start; }}
{_L} .{P}ab-nama b, {_L} .{P}ab-skor b {{ display: block; font-family: {T.FONT_HEADLINE}; font-weight: 800;
  font-size: {T.UKURAN_TEKS_BANTUAN}; font-variant-numeric: tabular-nums; }}
{_L} .{P}ab-nama small, {_L} .{P}ab-skor small {{ font-size: {T.UKURAN_TEKS_META}; color: {T.PG_SUBTLE}; }}
{_L} .{P}panel-anak {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
{_L} .{P}panel-anak h2 .{P}sub, {_L} .{P}panel-anak h3 .{P}sub {{ font-weight: 400; font-family: {T.FONT_BODY};
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.PG_SUBTLE}; }}
{_L} .{P}panel-anak .{P}riw a {{ color: inherit; font-weight: 700; }}
{_L} .{P}riw li.{P}redup {{ color: {T.PG_SUBTLE}; }}
{_L} .{P}riw li.{P}redup b {{ text-decoration: line-through; }}
{_L} details.{P}atur {{ border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; padding: 0 12px;
  background: {T.PG_SEL_KALENDER}; }}
{_L} details.{P}atur > summary {{ cursor: pointer; min-height: {T.TARGET_SENTUH}; display: flex; align-items: center;
  font-family: {T.FONT_HEADLINE}; font-weight: 800; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.AKSEN_TEAL_TUA}; }}
{_L} details.{P}atur[open] {{ padding-bottom: 12px; }}
{_L} .{P}panel-anak .{P}bar-m .{P}bar i {{ background: {T.AKSEN_TEAL_TUA}; }}
@media (max-width: 44rem) {{ {_L} .{P}guru-dua {{ grid-template-columns: 1fr; }} {_L} .{P}judul-baris > div {{ min-width: 0; max-width: 100%; }}
  {_L} .{P}pilih-ev {{ flex-wrap: wrap; max-width: 100%; }} {_L} .{P}pilih-ev label {{ min-width: 0; flex: 1 1 12rem; }}
  {_L} .{P}pilih-ev select {{ min-width: 0; width: 100%; }} }}
{_L} .{P}hasil-l h2 {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _hitung_mundur(hari: Optional[int]) -> str:
    """"Hari ini", "N hari lagi", atau "" bila event tanpa tanggal atau sudah lewat."""
    if hari is None or hari < 0:
        return ""
    return kartu.COPY_HARI_H if hari == 0 else kartu.COPY_HARI_LAGI % hari


def _latihan_guru(sesi: int, target: Optional[int]) -> str:
    """"latihan 4/4 minggu ini" bila ada target, selain itu "latihan 4 minggu ini"."""
    if target is None:
        return "latihan %d minggu ini" % sesi
    return "latihan %d/%d minggu ini" % (sesi, target)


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
    """Pemilih event di kanan judul: GET tanpa token. Daftar = event aktif lalu arsip milik anak guru ini (tanpa draf)."""
    opsi = "".join(_opsi_event(p, data.event_id) for p in data.pilihan)
    return ('<form class="%spilih-ev" method="get" action="%s"><label><span class="%ssr">Event</span>'
            '<select name="event">%s</select></label> <button class="%st %st-garis %st-kecil" type="submit">Buka</button>'
            '</form>' % (P, RUTE, P, opsi, P, P, P))


def _kepala(data: baca.HalamanLomba) -> str:
    """Judul "Lomba" seperti mockup; nama event, tanggal, dan hitung mundur di subjudul; pemilih event di kanan."""
    tanggal = CE.tanggal_teks(data.paket)
    rincian = " · ".join(x for x in (data.paket.nama, tanggal, _hitung_mundur(data.hari_lagi)) if x)
    return S.judul(JUDUL, sub=rincian, kanan=_pemilih(data))


def _ubin(angka: str, label: str) -> str:
    return "<div><b>%s</b><span>%s</span></div>" % (_e(angka), _e(label))


def _ringkasan(data: baca.HalamanLomba) -> str:
    """Empat angka minggu ini: anak ditugaskan, latihan terhadap target, simulasi sah, dan anak belum latihan."""
    if data.target_minggu_ini is None:
        latihan = _ubin(str(data.sesi_minggu_ini), "latihan minggu ini")
    else:
        latihan = _ubin("%d/%d" % (data.sesi_minggu_ini, data.target_minggu_ini), "latihan minggu ini dari target")
    ubin = (_ubin(str(len(data.ditugaskan)), "anak kamu ditugaskan") + latihan
            + _ubin(str(data.simulasi_minggu_ini), "simulasi selesai")
            + _ubin(str(data.belum_latihan), "anak belum latihan %d hari" % baca.HARI_BELUM_LATIHAN))
    return '<div class="%sring4" aria-label="Ringkasan minggu ini">%s</div>' % (P, ubin)


def _chip_status(anak: baca.AnakLomba) -> str:
    """"N hari belum latihan" (amber) bila belum latihan, atau "Sesuai target" bila sesi minggu ini sudah memenuhi target."""
    if anak.belum_latihan:
        return S.chip("%d hari belum latihan" % baca.HARI_BELUM_LATIHAN, "amber")
    if anak.target_minggu_ini is not None and anak.sesi_minggu_ini >= anak.target_minggu_ini:
        return S.chip("Sesuai target", "hijau")
    return ""


def _isi_baris(anak: baca.AnakLomba) -> str:
    """Avatar, nama + kelas + latihan, nilai terbaik, dan chip status (urutan mockup `anak-b`)."""
    avatar = '<span class="%sav%s" aria-hidden="true">%s</span>' % (
        P, " amber" if anak.belum_latihan else "", _e(anak.nama[:1].upper()))
    nama = '<span class="%sab-nama"><b>%s</b><small>%s · %s</small></span>' % (
        P, _e(anak.nama), _e(_label_kelas(anak.kelas)), _e(_latihan_guru(anak.sesi_minggu_ini, anak.target_minggu_ini)))
    skor = ('<span class="%sab-skor"><b>%d/%d</b><small>terbaik</small></span>' % (P, anak.terbaik, PK.JUMLAH_SOAL_WAJIB)
            if anak.terbaik is not None else "")
    return avatar + nama + skor + _chip_status(anak)


def _baris_anak(anak: baca.AnakLomba, event_id: str, terpilih: int) -> str:
    """Satu baris = tautan ke panel anak itu di event ini; baris yang panelnya terbuka diberi aria-current."""
    kini = ' aria-current="true"' if anak.siswa_id == terpilih else ""
    return '<li><a class="%sanak-b" href="%s"%s>%s</a></li>' % (
        P, _e(H.alamat_panel(event_id, anak.siswa_id)), kini, _isi_baris(anak))


def _opsi_anak(anak: baca.AnakKandidat) -> str:
    return ('<label class="%sopsi"><input type="checkbox" name="siswa" value="%d"> %s '
            '<span class="%ssub">%s</span></label>'
            % (P, int(anak.siswa_id), _e(anak.nama), P, _e(_label_kelas(anak.kelas))))


def _form(data: baca.HalamanLomba, token: str) -> str:
    opsi = "".join(_opsi_anak(a) for a in data.kandidat)
    return ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="event" value="%s">%s'
            '<button class="%st %st-koral %st-kecil" type="submit">Tugaskan</button></form>'
            % (RUTE_TUGASKAN, _e(token), _e(data.event_id), opsi, P, P, P))


def _tugaskan(data: baca.HalamanLomba, token: str) -> str:
    """Laci "Tugaskan anak" di kartu daftar, hanya untuk event aktif; terbuka sendiri bila belum ada anak."""
    if not data.aktif:
        return ""
    peserta = ("Peserta kelas %d sampai %d." % data.rentang_kelas) if data.rentang_kelas else ""
    isi = _form(data, token) if data.kandidat else '<p class="%ssub">%s</p>' % (P, TEKS_KOSONG)
    return ('<details class="%slaci-t"%s><summary class="%st %st-garis %st-kecil">%s</summary>'
            '<p class="%ssub">%s</p>%s<p class="%sbantu">%s</p></details>'
            % (P, "" if data.ditugaskan else " open", P, P, P, LABEL_TUGASKAN, P, _e(peserta), isi,
               P, _e(TEKS_TUGASKAN_BANTU)))


def _daftar(data: baca.HalamanLomba, token: str, terpilih: int) -> str:
    """Kartu "Anak di lomba ini": laci Tugaskan lalu daftar anak (atau kalimat kosong)."""
    if not data.ditugaskan:
        daftar = '<p class="%ssub">%s</p>' % (P, TEKS_BELUM_ANAK)
    else:
        daftar = '<ul class="%sanak-l">%s</ul>' % (
            P, "".join(_baris_anak(a, data.event_id, terpilih) for a in data.ditugaskan))
    return S.kartu('<h2>%s</h2>%s%s' % (JUDUL_DAFTAR, _tugaskan(data, token), daftar))


def _opsi_hasil(terpilih: str, kode_hasil: Tuple[str, ...]) -> str:
    kosong = '<option value=""%s>Pilih hasil</option>' % ("" if terpilih else " selected")
    return kosong + "".join(
        '<option value="%s"%s>%s</option>'
        % (_e(kode), " selected" if kode == terpilih else "", _e(hasil_resmi.LABEL_HASIL[kode]))
        for kode in kode_hasil)


def _chip_hasil(anak: baca.AnakLomba) -> str:
    if anak.hasil is None:
        return S.chip("Belum dicatat", "netral")
    return S.chip(hasil_resmi.LABEL_HASIL.get(anak.hasil.hasil, ""), "hijau")


def _baris_hasil(anak: baca.AnakLomba, token_hasil: str, event_id: str, kode_hasil: Tuple[str, ...]) -> str:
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
               _opsi_hasil(terpilih, kode_hasil), hasil_resmi.MAKS_CATATAN, _e(catatan), P, P))


def _hasil(data: baca.HalamanLomba, token_hasil: str, kode_hasil: Tuple[str, ...]) -> str:
    """Catat hasil: form per anak sejak hari lomba (WIB); sebelum itu hanya judul dan kalimat "Muncul setelah"."""
    if not data.ditugaskan:
        return ""
    if not data.bisa_catat:
        return S.kartu('<h2>%s %s</h2>' % (JUDUL_HASIL, S.chip("Muncul setelah " + CE.tanggal_teks(data.paket))),
                       "%shasil-l" % P)
    baris = "".join(_baris_hasil(a, token_hasil, data.event_id, kode_hasil) for a in data.ditugaskan)
    return S.kartu('<h2>%s</h2><p class="%ssub">%s</p><ul class="%sdaftar">%s</ul><p class="%sbantu">%s</p>'
                   % (JUDUL_HASIL, P, _e(TEKS_HASIL), P, baris, P, _e(TEKS_HASIL_TAMPIL)), "%shasil-l" % P)


def halaman(data: baca.HalamanLomba, *, token: str, token_hasil: str, menu: list, nama_guru: str, wa: str = "",
            hasil: str = "", galat: str = "", panel_html: str = "", terpilih: int = 0,
            kode_hasil: Tuple[str, ...] = KODE_HASIL_TANPA_TIDAK_IKUT) -> bytes:
    """Halaman Lomba lengkap dalam bingkai v2; `hasil`/`galat` hanya dipakai bila ada di daftar putih.

    Tata letak ikut mockup `lomba.html` (guru): judul + pemilih event (GET, tanpa token), empat angka, lalu dua kolom
    "Anak di lomba ini" (laci Tugaskan di dalamnya) | `panel_html` anak `terpilih`, lalu Catat hasil lebar penuh.
    Token Tugaskan dan token Catat hasil terpisah (domain berbeda); laci Tugaskan ada SEBELUM panel dan Hasil supaya
    token pertama di halaman tetap token Tugaskan (bila laci itu punya form).
    """
    daftar = _daftar(data, token, terpilih)
    dua = '<div class="%sgrid2 %sguru-dua">%s%s</div>' % (P, P, daftar, panel_html) if panel_html else daftar
    isi = (_GAYA + '<div class="%slomba-g %slayar-g">' % (P, P) + _banner(hasil, galat) + _kepala(data)
           + _ringkasan(data) + dua + _hasil(data, token_hasil, kode_hasil) + "</div>")
    return S.halaman(RUTE, menu, isi, judul=JUDUL, nama=nama_guru, wa=wa)

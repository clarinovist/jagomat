"""Isi layar Ketersediaan Panel Guru v2 (`/guru/jadwal-tetap`), mengikuti layar "Ketersediaan saya" mockup `panel-guru.html`.

Murni render, tanpa DB/HTTP. Data dan logika sama dengan versi v1 (`guru_ketersediaan_pages` untuk grid minggu, izin, dan
pengajuan; `guru_jadwal_tetap_pages` untuk formulir perubahan), hanya markup dan kelas `v2-` yang berbeda. Gaya ada di
`guru_v2_style` (bagian Ketersediaan), jadi tidak ada CSS per halaman. Nama field formulir, token, dan rute POST identik
dengan v1. Tanpa nama anak atau id akun di HTML. Semua nilai di-escape.
"""
from __future__ import annotations

import html
from datetime import date
from typing import Mapping, Optional, Sequence

import guru_jadwal_grid as grid_jadwal
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_pages as kt
import guru_jadwal_tetap_selisih as selisih
import guru_ketersediaan_pages as K
import guru_v2_shell as S

P = S.P
JUDUL = "Ketersediaan saya"
SUBJUDUL = "Jadwal tetap ini disepakati bersama admin saat wawancara. Jam kosong otomatis ditawarkan ke orang tua."
URUT_LEGENDA = ("isi", "kosong", "izin", "luar")
# Kelas status v1 (`kt-c-*`) dipetakan ke warna chip v2.
WARNA_CHIP = {"kt-c-hijau": "hijau", "kt-c-amber": "amber", "kt-c-koral": "koral", "kt-c-teal": "teal"}
COPY_IZIN_BANTU = ("Izin seharian, paling lambat H-%d. Bicarakan dulu dengan admin lewat WhatsApp. Izin baru sah setelah "
                   "disetujui admin; sampai itu kamu tetap mengajar sesuai jadwal.")
COPY_ALASAN_BANTU = "Maks. 200 karakter, tanpa nama murid."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _bantu(teks: str) -> str:
    return '<p class="%sbantu">%s</p>' % (P, _e(teks))


# --- grid minggu ----------------------------------------------------------------------------

def _sel(status: str) -> str:
    label = K.LABEL_SEL[status]
    return '<td class="%sm-%s" title="%s"><span class="%ssr">%s</span></td>' % (P, status, _e(label), P, _e(label))


def _tabel(pekan: Sequence, jam_jam: range) -> tuple:
    hitung = {"isi": 0, "kosong": 0}
    baris = []
    for jam in jam_jam:
        sel = [K.status_sel(ruas, jam) for _t, ruas in pekan]
        for st in sel:
            if st in hitung:
                hitung[st] += 1
        baris.append('<tr><th scope="row" class="j">%s</th>%s</tr>'
                     % (aturan.label_menit(jam * K.MENIT_PER_JAM), "".join(_sel(st) for st in sel)))
    kepala = "".join('<th scope="col">%s<small>%d</small></th>' % (K.NAMA_HARI_PENDEK[t.weekday()], t.day)
                     for t, _r in pekan)
    tabel = ('<div class="%smgrid-wrap" role="region" tabindex="0" aria-label="Ketersediaan per jam">'
             '<table class="%smgrid"><thead><tr><th class="j"></th>%s</tr></thead><tbody>%s</tbody></table></div>'
             % (P, P, kepala, "".join(baris)))
    return tabel, hitung


def _legenda() -> str:
    return '<div class="%sleg-g">%s</div>' % (P, "".join(
        '<span><i class="%sm-%s"></i>%s</span>' % (P, st, _e(K.LABEL_SEL[st])) for st in URUT_LEGENDA))


def _nav(nav: Optional[Mapping]) -> str:
    if not nav:
        return ""
    tautan = [('sebelum', "‹ Minggu sebelumnya"), ('ini', "Minggu ini"), ('sesudah', "Minggu berikutnya ›")]
    isi = "".join('<a class="%slnk" href="%s">%s</a>' % (P, _e(nav[k]), _e(label)) for k, label in tautan if nav.get(k))
    return '<nav class="%snav-m" aria-label="Pilih minggu">%s</nav>' % (P, isi) if isi else ""


def bagian_pekan(pekan: Optional[Sequence], senin: date, nav: Optional[Mapping] = None) -> str:
    """Kartu grid minggu. `pekan` None = galat baca (pesan aman saja)."""
    chip, isi = "", ""
    if pekan is None:
        isi = '<p class="%ssub">Ketersediaan belum bisa dibaca sekarang. Muat ulang halaman nanti.</p>' % P
    else:
        jam_jam = K._rentang_jam(pekan)
        if not jam_jam:
            isi = '<p class="%ssub">Belum ada jam tetap yang berlaku untuk minggu ini.</p>' % P
        else:
            tabel, hitung = _tabel(pekan, jam_jam)
            isi = tabel + _legenda()
            chip = S.chip("%d terisi · %d kosong" % (hitung["isi"], hitung["kosong"]), "teal")
    return ('<section class="%sk" aria-labelledby="h-pekan"><h3 id="h-pekan">%s %s</h3>%s%s</section>'
            % (P, _e(K.judul_minggu(senin)), chip, _nav(nav), isi))


# --- jadwal tetap ---------------------------------------------------------------------------

def ringkas_blok(blok: Sequence[tuple]) -> list:
    """[(label hari, label jam)]: hari berurutan dengan jam identik digabung, misalnya ("Senin–Rabu", "15.00–19.00")."""
    per_hari = {}
    for hari, mulai, selesai in sorted(blok):
        per_hari.setdefault(hari, []).append("%s–%s" % (aturan.label_menit(mulai), aturan.label_menit(selesai)))
    kelompok = []  # [hari awal, hari akhir, jam]
    for hari in sorted(per_hari):
        jam = ", ".join(per_hari[hari])
        if kelompok and kelompok[-1][1] == hari - 1 and kelompok[-1][2] == jam:
            kelompok[-1] = [kelompok[-1][0], hari, jam]
        else:
            kelompok.append([hari, hari, jam])
    nama = aturan.NAMA_HARI
    return [(nama[a - 1] if a == b else "%s–%s" % (nama[a - 1], nama[b - 1]), jam) for a, b, jam in kelompok]


def _riw_blok(blok: Sequence[tuple]) -> str:
    baris = "".join('<li><span>%s</span><b>%s</b></li>' % (_e(hari), _e(jam)) for hari, jam in ringkas_blok(blok))
    return '<ul class="%sriw %sriw-tetap">%s</ul>' % (P, P, baris)


def _isi_aktif(aktif) -> str:
    """None = belum pernah ada jadwal; tuple kosong = jadwal aktif yang sengaja dikosongkan (nol blok)."""
    if aktif is None:
        return '<p class="%ssub">%s</p>' % (P, _e(kt.COPY_BELUM_ADA))
    if not aktif:
        return '<p class="%ssub">%s</p>' % (P, _e(kt.COPY_AKTIF_KOSONG))
    return _riw_blok(aktif)


def _kotak(judul: str, warna: str, chip: str, isi: str = "") -> str:
    return ('<div class="%sajuan-g"><span><b>%s</b> %s</span>%s</div>'
            % (P, _e(judul), S.chip(chip, warna), isi))


def _isi_terjadwal(terjadwal) -> str:
    if terjadwal is None:
        return ""
    mulai, blok = terjadwal
    isi = _riw_blok(blok) if blok else '<span class="%ssub">%s</span>' % (P, _e(kt.COPY_AKTIF_KOSONG))
    return _kotak("Mulai %s" % selisih.tanggal_pendek(mulai), "hijau", "Sudah disetujui", isi)


def _isi_status(menunggu, menunggu_mulai, ditolak: bool) -> str:
    if menunggu is not None:
        kapan = "Usulan mulai %s" % selisih.tanggal_pendek(menunggu_mulai) if menunggu_mulai else "Usulan perubahan"
        isi = '<span class="%ssub">%s</span>' % (P, _e(kt.COPY_USULAN_KOSONG)) if not menunggu else _riw_blok(menunggu)
        return _kotak(kapan, "amber", kt.COPY_MENUNGGU, isi)
    if ditolak:
        return '<p class="%ssub">%s</p>' % (P, _e(kt.COPY_DITOLAK))
    return ""


def kartu_tetap(tampilan: Mapping) -> str:
    """Kartu "Jadwal tetap": daftar blok, status usulan, formulir perubahan (grid ketuk + dropdown "Atur menit")."""
    if tampilan.get("tidak_terbaca"):
        return ('<section class="%sk" aria-label="Galat baca"><p class="%ssub">%s</p></section>'
                % (P, P, _e(kt.COPY_TIDAK_TERBACA)))
    return ('<section class="%sk %skartu-tetap" aria-labelledby="h-tetap"><h3 id="h-tetap">%s</h3>%s%s%s'
            '<div class="%subah-tetap">%s</div>%s</section>'
            % (P, P, _e(kt.COPY_KARTU_TETAP), _isi_aktif(tampilan["aktif"]), _isi_terjadwal(tampilan.get("terjadwal")),
               _isi_status(tampilan["menunggu"], tampilan.get("menunggu_mulai"), tampilan["ditolak"]),
               P, grid_jadwal.form_ubah(tampilan), _bantu(kt.COPY_BANTU_UBAH)))


def kabar_tersimpan(tersimpan: bool) -> str:
    if not tersimpan:
        return ""
    return ('<div class="%sajuan-g %skabar" role="status"><span><b>%s</b> %s</span></div>'
            % (P, P, _e(kt.COPY_TERSIMPAN), S.chip(kt.COPY_MENUNGGU, "amber")))


# --- izin -----------------------------------------------------------------------------------

def bagian_izin(izin: Optional[Mapping]) -> str:
    """Kartu "Ajukan izin". Kosong bila sakelar mati atau token tidak ada (sama dengan v1)."""
    if izin is None or izin.get("token_ajukan") is None:
        return ""
    return ('<section class="%sk" aria-labelledby="h-izin"><h3 id="h-izin">Ajukan izin</h3>'
            '<form class="%sform-izin" method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<label class="%slbl" for="izin-tgl">Tanggal</label>'
            '<input id="izin-tgl" type="date" name="tanggal" min="%s" required>'
            '<label class="%slbl" for="izin-alasan">Alasan</label>'
            '<textarea id="izin-alasan" name="alasan" maxlength="200" required placeholder="Contoh: acara keluarga" '
            'aria-describedby="izin-alasan-b"></textarea><p class="%sbantu" id="izin-alasan-b">%s</p>'
            '<button class="%st %st-koral %slebar" type="submit">Kirim ke admin</button></form>%s</section>'
            % (P, P, K.RUTE_IZIN, _e(izin["token_ajukan"]), P, _e(izin["tanggal_min"]), P, P,
               _e(COPY_ALASAN_BANTU), P, P, P, _bantu(COPY_IZIN_BANTU % int(izin["hari_minimal"]))))


# --- pengajuan saya -------------------------------------------------------------------------

def _form_batal(token: str) -> str:
    return ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<button class="%st %st-garis %st-kecil" type="submit">Batalkan</button></form>'
            % (K.RUTE_IZIN_BATAL, _e(token), P, P, P))


def _item_izin(i, izin: Mapping) -> dict:
    butir = K._item_izin(i, izin)
    aksi = _form_batal(izin["token_batal"][i.id]) if i.id in izin["token_batal"] else ""
    return {**butir, "aksi": aksi}


def _kotak_ajuan(item: Mapping) -> str:
    sub = "".join('<span class="%ssub">%s</span>' % (P, _e(s)) for s in item["sub"])
    aksi = '<div class="%saksi-ajuan">%s</div>' % (P, item["aksi"]) if item.get("aksi") else ""
    return _kotak(item["judul"], WARNA_CHIP.get(item.get("kelas", ""), "netral"), item["status"], sub + aksi)


def bagian_pengajuan(izin: Optional[Mapping], usulan: Sequence[Mapping], izin_galat: bool = False) -> str:
    """Izin dan usulan perubahan jadwal tetap, terbaru dahulu (menurut waktu diajukan)."""
    item = list(usulan)
    if izin is not None:
        item += [_item_izin(i, izin) for i in izin["daftar"]]
    item.sort(key=lambda x: x["waktu"], reverse=True)
    isi = "".join(_kotak_ajuan(x) for x in item) or '<p class="%ssub">Belum ada pengajuan.</p>' % P
    if izin_galat:
        isi += '<p class="%ssub">Daftar izin belum bisa dibaca sekarang.</p>' % P
    return '<section class="%sk" aria-labelledby="h-ajuan"><h3 id="h-ajuan">Pengajuan saya</h3>%s</section>' % (P, isi)


# --- rakit ----------------------------------------------------------------------------------

def isi_layar(tampilan: Mapping, bagian: Mapping) -> str:
    """Judul + kabar tersimpan + dua kolom (grid minggu | jadwal tetap, izin, pengajuan) seperti mockup."""
    return (S.judul(JUDUL, SUBJUDUL) + kabar_tersimpan(bool(tampilan.get("tersimpan")))
            + '<div class="%sgrid2">%s<div class="%skolom">%s%s%s</div></div>'
            % (P, bagian.get("pekan", ""), P, kartu_tetap(tampilan),
               bagian.get("izin", ""), bagian.get("pengajuan", "")))

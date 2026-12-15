"""Layar Tinjau sesi Panel Guru v2 (mockup panel-guru-diagnosis, layar "Tinjau sesi", 4 Des 2026).

Hanya dipakai saat halaman sesi dibungkus shell v2 (teacher_session_pages.halaman_sesi_stitch dengan bungkus_v2),
untuk sesi yang sudah dikirim dan tidak dibatalkan. Nama field, id, rute POST (tinjauan/konfirmasi), dan palang
Enter tetap sama dengan tampilan lama; modul ini hanya menyusun ulang tampilan. Server tetap otoritatif.
"""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import guru_v2_shell as S
from guru_diagnosis_pages import _KODE_PENDEK, _WARNA_KODE
from guru_v2_style import P

_e = html.escape
_LABEL_MODE = {"diagnostik": "Diagnostik", "drill": "Latihan cepat"}


def _chip_kode(kode: str) -> str:
    return S.chip("%s · %s" % (kode, _KODE_PENDEK.get(kode, "")) if kode in _KODE_PENDEK else kode,
                  _WARNA_KODE.get(kode, "netral"))


def _chip_usulan(benar: bool, kode) -> str:
    """Usulan Jagomat sebagai chip: kode, benar, atau tidak cocok pola (belum dapat menduga)."""
    if benar:
        return S.chip("benar", "hijau")
    if kode:
        return _chip_kode(kode)
    return S.chip("tidak cocok pola", "netral")


def _baris_jawaban(b: Mapping) -> str:
    if not b["ada_jawaban"]:
        hasil = S.chip("Tidak dikerjakan", "netral")
    else:
        hasil = S.chip("Benar", "hijau") if b["benar"] else S.chip("Salah", "koral")
    dikoreksi = " " + S.chip("salinan dikoreksi", "amber") if b["dikoreksi"] else ""
    return ('<div class="%sjwb">Jawaban anak <code>%s</code> %s Kunci <code>%s</code>%s</div>'
            % (P, _e(b["jawaban"] or "–"), hasil, _e(b["kunci"]), dikoreksi))


def _cara_anak(cara: str) -> str:
    """Kutipan cara anak; penanda pilihan cepat ([pilihan] ...) sudah tampil di ringkasan, jadi tidak dikutip."""
    cara = (cara or "").strip()
    if not cara or cara.startswith("[pilihan]"):
        return ""
    return '<p class="%scara-t"><b>Cara anak:</b> “%s”</p>' % (P, _e(cara))


def _papan_anak(b: Mapping) -> str:
    """Papan coret anak untuk soal ini (lampiran tugas-coretan), kosong bila soal tidak punya coretan."""
    if b.get("coretan_id") is None:
        return ""
    return ('<figure class="%(p)scoret"><img src="/lampiran/berkas/%(id)d" alt="Papan coret soal %(no)d" loading="lazy">'
            '<figcaption>Papan coret anak</figcaption></figure>'
            % {"p": P, "id": int(b["coretan_id"]), "no": int(b["nomor"])})


def kartu_soal(b: Mapping) -> str:
    """Satu kartu soal v2. Bagian yang jarang dipakai (pemahaman, kunci & pembahasan, catatan, lewati) di lipatan."""
    sid = int(b["sid"])
    buka = " open" if b["buka_rinci"] else ""
    salah = " salah" if b["ada_jawaban"] and not b["benar"] else ""
    return (
        '<article class="%(p)ssoal %(p)ssoal-t%(salah)s kategori-%(kat)s"%(atr)s>'
        '<span class="%(p)sno-s">%(no)d</span><div class="%(p)ssoal-isi">%(masalah)s'
        '<div class="%(p)stanya">%(tanya)s</div>%(opsi)s%(jwb)s%(cara)s%(coret)s'
        '<div class="%(p)skode-pilih"><span class="%(p)susul">Usulan sistem %(usul)s</span>'
        '<label for="kode-%(sid)d">Kode</label>'
        '<select class="%(p)spilih-kode" id="kode-%(sid)d" name="kode_%(sid)d"%(atr_pilih)s>%(pilih)s</select></div>'
        '%(wajib)s'
        '<details class="%(p)srinci-t"%(buka)s><summary>Tinjau bersama anak, catatan, dan pembahasan</summary>'
        '<div class="%(p)srinci-isi">%(status)s%(rinci)s</div></details>'
        '</div></article>'
    ) % {
        "p": P, "salah": salah, "kat": _e(b["kategori"]), "atr": b["atribut_kartu"], "no": int(b["nomor"]),
        "masalah": b["petunjuk_masalah"], "tanya": b["teks_pertanyaan"], "opsi": b["opsi"],
        "jwb": _baris_jawaban(b), "cara": _cara_anak(b["cara_anak"]), "coret": _papan_anak(b), "usul": _chip_usulan(b["usul_benar"], b["usul_kode"]),
        "sid": sid, "atr_pilih": b["atribut_penilaian"], "pilih": b["pilih"], "wajib": b["penanda_wajib"],
        "status": b["penilaian_status"], "buka": buka, "rinci": b["rinci"],
    }


def rinci_dari_kartu_lama(kartu_lama: str, usulan: str) -> str:
    """Bagian lipatan kartu v2 diambil dari kartu lama yang sama: kunci & pembahasan sampai pemahaman, lalu catatan
    tambahan sampai lewati. Satu sumber markup field (id dan name tetap); penanda hilang = galat, bukan diam."""
    awal = kartu_lama.index('<details class="koreksi-opsi-st koreksi-kunci-st"')
    batas = kartu_lama.index('<section class="koreksi-penilaian-st"', awal)
    tambahan = kartu_lama.index('<details class="koreksi-opsi-st koreksi-tambahan-st"', batas)
    akhir = kartu_lama.rindex('</div>\n</article>')
    return usulan + kartu_lama[awal:batas] + kartu_lama[tambahan:akhir]


def _daftar_nomor(nomor: Sequence[int]) -> str:
    teks = [str(n) for n in nomor]
    return teks[0] if len(teks) == 1 else "%s, dan %s" % (", ".join(teks[:-1]), teks[-1])


def _lipatan_lain(kartu_lain: Sequence[str], info_lain: Sequence[tuple], buka: bool) -> str:
    """Soal benar/tercatat di balik satu baris "Soal ... benar. Tampilkan" (mockup)."""
    if not kartu_lain:
        return ""
    benar = [n for n, ok in info_lain if ok]
    lain = [n for n, ok in info_lain if not ok]
    kalimat = []
    if benar:
        kalimat.append("Soal %s benar." % _daftar_nomor(benar))
    if lain:
        kalimat.append("Soal %s sudah tercatat." % _daftar_nomor(lain))
    return ('<details class="%slain-t"%s><summary>%s <span class="%slnk-d">Tampilkan</span></summary>'
            '<div class="%ssoal-list">%s</div></details>'
            % (P, " open" if buka else "", _e(" ".join(kalimat)), P, P, "".join(kartu_lain)))


def _kartu_skor(benar: int, total: int) -> str:
    return S.kartu(
        '<div class="%sring-periksa"><strong class="%sskor-b">%d/%d</strong><p class="%ssub">Benar dan salah dinilai '
        'otomatis, kode kesalahan diusulkan sistem. Periksa usulannya, ganti bila perlu, lalu konfirmasi hasil.</p></div>'
        % (P, P, benar, total, P))


def _kartu_arti_kode(kamus: Sequence[tuple], legenda: str) -> str:
    baris = "".join(
        '<dt>%s</dt><dd>%s. %s</dd>' % (S.chip(kode, _WARNA_KODE.get(kode, "netral")), _e(sebutan), _e(arti[:1].upper() + arti[1:]))
        for kode, sebutan, arti in kamus if kode != "BENAR"
    )
    return S.kartu('<h2 class="%skh">Arti kode</h2><dl class="%sleg-kode">%s</dl>%s' % (P, P, baris, legenda))


def _status_konfirmasi(d: Mapping) -> tuple:
    """(teks kiri, chip) untuk kartu Konfirmasi hasil; urutan sama dengan ringkasan lama."""
    if d["masalah"]:
        lama = ". Hasil sebelumnya tetap tersimpan" if d["dikonfirmasi"] else ""
        return "Konfirmasi perubahan belum berhasil" + lama, S.chip("Perlu ditinjau", "koral")
    if d["wajib"]:
        return "Ada soal yang wajib diputuskan", S.chip("%d wajib diputuskan" % d["wajib"], "koral")
    if d["dikonfirmasi"] and not d["ada_draf"]:
        return "Hasil sudah final", S.chip("Dikonfirmasi", "hijau")
    teks = "Tinjauan tersimpan" if d["tinjauan_tersimpan"] else "Belum ada tinjauan tersimpan"
    if d["pernah_dikonfirmasi"]:
        return teks, S.chip("Perlu konfirmasi ulang", "amber")
    return teks, S.chip("Belum dikonfirmasi", "amber")


def _kartu_konfirmasi(d: Mapping) -> str:
    kiri, chip = _status_konfirmasi(d)
    label = "Konfirmasi ulang hasil" if d["pernah_dikonfirmasi"] else "Konfirmasi hasil"
    return S.kartu(
        '<h2 class="%(p)skh">Konfirmasi hasil</h2>'
        '<p class="%(p)ssub">Membuka atau menyimpan tinjauan <b>belum</b> mencatat apa pun sebagai bukti. Hasil baru '
        'dipakai untuk Fokus setelah kamu menekan Konfirmasi hasil. Perkembangan mengikuti laporan Peta Kemampuan '
        'yang terbit.</p>'
        '<div class="%(p)skonf-status"><b>%(kiri)s</b>%(chip)s</div>'
        '<p class="%(p)sbantu">Kalau nanti kamu mengubah kode lagi, perlu konfirmasi baru. Catatan konfirmasi lama '
        'tetap tersimpan.</p>%(pemetaan)s'
        '<div class="%(p)sbaris-aksi %(p)skonf-aksi">'
        '<button type="submit" class="%(p)st %(p)st-garis" formaction="/sesi/%(sesi)d/tinjauan">Simpan tinjauan</button>'
        '<button type="submit" class="%(p)st %(p)st-koral" formaction="/sesi/%(sesi)d/konfirmasi">%(label)s</button>'
        '</div>' % {"p": P, "kiri": _e(kiri), "chip": chip, "pemetaan": d["opsi_pemetaan"], "sesi": int(d["sesi_id"]),
                    "label": label},
        kelas=P + "konfirmasi",
    )


def _kartu_foto(sesi_id: int, jumlah: int, boleh_tambah: bool) -> str:
    teks = ("%d foto dari lembar cetak." % jumlah) if jumlah else "Belum ada foto kertas."
    tombol = S.tombol("Tambah foto", "/sesi/%d/lampiran" % sesi_id, gaya="garis", kecil=True) if boleh_tambah else ""
    catatan = ('<p class="%sbantu">Simpan tinjauan dulu agar pilihan yang belum tersimpan tidak hilang.</p>' % P
               if boleh_tambah else "")
    return S.kartu('<h2 class="%skh">Foto kertas</h2><p class="%ssub">%s</p>%s%s' % (P, P, teks, tombol, catatan))


def _kepala(d: Mapping) -> str:
    info = d["info"]
    import teacher_workspace  # impor lokal: teacher_workspace memuat banyak modul halaman

    topik = teacher_workspace._nama_topik_sesi(info["topik"])[0] if info["topik"] else "Sesi #%d" % int(d["sesi_id"])
    # d["tanggal"] sudah HTML aman dari _tanggal_ringkas (elemen time); bagian lain di-escape.
    sub = " · ".join((
        _e(_LABEL_MODE.get(info["mode"], "Latihan")), "dikerjakan %s %s" % (_e(info["nama"]), d["tanggal"]),
        "%d soal" % int(info["jumlah_soal"]), "Sesi #%d" % int(d["sesi_id"])))
    return ('<header class="%sjudul-t"><h1 class="%sjudul-t-h" id="judul-koreksi">Tinjau sesi · %s</h1>'
            '<p class="%ssub">%s</p></header>' % (P, P, _e(topik), P, sub))


def isi_halaman(d: Mapping) -> str:
    """Isi main layar Tinjau sesi v2: kolom kiri skor + soal, kolom kanan Arti kode, Konfirmasi, Foto kertas.

    Kolom kanan berada di dalam form yang sama supaya tombol Simpan/Konfirmasi memakai formaction lama.
    palang_enter (submit tersembunyi yang disabled) tetap mendahului form agar Enter tidak mengonfirmasi.
    """
    sesi_id = int(d["sesi_id"])
    perlu = "".join(d["kartu_perlu"]) or '<p class="%ssub">Tidak ada soal yang perlu diperiksa.</p>' % P
    kiri = (
        _kartu_skor(d["jumlah_benar"], d["jumlah_soal"]) + d["tambahan_atas"]
        + '<div class="%ssoal-list">%s</div>' % (P, perlu)
        + _lipatan_lain(d["kartu_lain"], d["info_lain"], d["buka_lain"])
    )
    kanan = (_kartu_arti_kode(d["kamus"], d["legenda"]) + _kartu_konfirmasi(d)
             + _kartu_foto(sesi_id, d["jumlah_foto"], d["boleh_tambah_foto"]))
    form = (
        '<form id="form-koreksi-%d" method="post" action="/sesi/%d" data-tinjauan-ringkas class="%sgrid2 %stinjau-g">'
        '<div class="%skolom">%s</div><aside class="%skolom" aria-label="Konfirmasi dan arti kode">%s</aside>'
        '<input type="hidden" name="hadir_sertakan_pemetaan" value="1"></form>'
        % (sesi_id, sesi_id, P, P, P, kiri, P, kanan)
    )
    return (
        '<main class="sesi-badan-st %stinjau-v2" aria-labelledby="judul-koreksi">%s%s%s%s%s%s%s</main>'
        % (P, d["jejak"], _kepala(d), d["kabar"], d["palang_enter"], form, d["bawah"], d["penghubung"])
    )

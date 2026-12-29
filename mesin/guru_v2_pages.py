"""Renderer halaman Panel Guru v2 mengikuti mockup 1 Des 2026.

Murni tampilan: semua data sudah disiapkan handler existing, tidak ada I/O,
tidak ada rute tulis baru. Kepemilikan dan validasi tetap di handler lama.
"""
from __future__ import annotations

import html
import json
import urllib.parse
from datetime import date, timedelta
from typing import Mapping, Optional, Sequence

import design_tokens as T
import guru_anak_pages as anak_pages
import guru_murid_pages as mp
import guru_panel_ikon as IK
import guru_v2_shell as S
import serah_terima_format as sf
import serah_terima_tampil as stv
from guru_panel_pages import _wib as _ke_wib, jam, tanggal_panjang, tanggal_pendek, NAMA_PAKET

P = S.P
_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
JEDA_MINIMAL_JAM = 3  # jam kosong berurutan sebanyak ini diringkas jadi satu garis "tidak ada jadwal" (mockup)
_BULAN_PENDEK = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _ikon(nama: str, kelas: str = "") -> str:
    return IK.ikon(nama, 20, (kelas + " " + P + "ik").strip())


def _tombol(label: str, href: str, gaya: str = "garis", *, ikon: str = "", kecil: bool = False) -> str:
    kelas = P + "t " + P + "t-" + gaya + (" " + P + "t-kecil" if kecil else "")
    isi = (_ikon(ikon, P + "ik-tombol") if ikon else "") + _e(label)
    return '<a class="%s" href="%s">%s</a>' % (kelas, _e(href), isi)


# ─────────────────────────────────────────────────────────────────────
# Beranda
# ─────────────────────────────────────────────────────────────────────

def _pil_sesi(s: Mapping) -> str:
    if s.get("berlangsung"):
        return S.chip("Berlangsung", "amber")
    if s.get("menit_lagi") is not None:
        return S.chip("%d mnt lagi" % int(s["menit_lagi"]), "amber")
    return S.chip(NAMA_PAKET.get(s.get("jenis"), ""), "netral")


def _kartu_sesi_beranda(s: Mapping) -> str:
    ke = "Pertemuan %d" % int(s["ke"]) + (" dari %d" % int(s["total"]) if s.get("total") else "")
    meta = [ke]
    if s.get("pengganti"):
        meta.append("Anda guru pengganti")
    aksi = []
    if s.get("masuk"):
        aksi.append('<a class="%st %st-amber" href="%s" target="_blank" rel="noopener noreferrer">%sMasuk kelas</a>'
                    % (P, P, _e(s["masuk"]), _ikon("video", P + "ik-tombol")))
    elif s.get("buka_pada"):
        aksi.append('<span class="%ssub">Masuk kelas mulai %s</span>' % (P, _e(jam(s["buka_pada"]))))
    if s.get("lihat_href"):
        aksi.append(_tombol(s["lihat_label"], s["lihat_href"]))
    kini = " kini" if (s.get("berlangsung") or s.get("menit_lagi") is not None) else ""
    return (
        '<article class="%ssesi%s"><div class="%sjam">%s<small>%s</small></div>'
        '<div><b>%s</b><span class="%ssub">%s</span>%s</div>'
        '<div class="%saksi">%s</div></article>'
        % (P, kini, P, _e(jam(s["mulai"])), _pil_sesi(s), _e(s["judul"]), P, " · ".join(meta),
           ('<span class="%ssub">%s</span>' % (P, _e(s["konteks_tugas"]))) if s.get("konteks_tugas") else "",
           P, "".join(aksi))
    )


def _bagian_jadwal_beranda(sesi: Sequence[Mapping]) -> str:
    isi = "".join(_kartu_sesi_beranda(s) for s in sesi) or (
        '<p class="%ssub">Tidak ada kelas lagi hari ini. Jadwal lengkap ada di '
        '<a href="/guru/jadwal-mengajar">Jadwal Mengajar</a>.</p>' % P)
    return S.kartu('<h3>Jadwal hari ini <a class="%slnk" href="/guru/jadwal-mengajar">Lihat kalender</a></h3>'
                   '<div class="%sjadwal">%s</div>' % (P, P, isi))


def _label_murid_aktif(r: Mapping) -> str:
    """"murid aktif (9 private, 11 Mini Class)" seperti mockup; rincian dari angka yang sama dengan totalnya."""
    private, mini = int(r["murid_private"]), int(r["murid_mini"])
    if not private + mini:
        return "murid aktif"
    return "murid aktif (%d private, %d Mini Class)" % (private, mini)


def _ringkas(r: Optional[Mapping]) -> str:
    if not r:
        return ""
    kartu = [
        (int(r["kelas_hari_ini"]), "kelas hari ini", ""),
        (int(r["murid_private"]) + int(r["murid_mini"]), _label_murid_aktif(r), ""),
        (int(r["kelas_pengganti"]), "kelas pengganti ditawarkan", "aksen"),
        (int(r["perlu_periksa"]), "tugas perlu diperiksa", ""),
        (int(r["sesi_selesai_bulan"]), "sesi selesai bulan ini", ""),
    ]
    butir = "".join(
        '<div%s><b>%d</b><span>%s</span></div>'
        % ((' class="' + P + 'aksen"') if aksen else "", angka, _e(label))
        for angka, label, aksen in kartu
    )
    return '<div class="%sring5">%s</div>' % (P, butir)


def _ganti(tawaran: Sequence[Mapping]) -> str:
    if not tawaran:
        return ""
    butir = []
    for t in tawaran:
        terima = (
            '<form method="post" action="/guru/pengganti/terima" style="display:inline">'
            '<input type="hidden" name="token" value="%s"><input type="hidden" name="tawaran_id" value="%d">'
            '<button type="submit" class="%st %st-teal %st-kecil">Terima</button></form>'
            % (_e(t["token"]), int(t["id"]), P, P, P)
        )
        tolak = (
            '<form method="post" action="/guru/pengganti/tolak" style="display:inline">'
            '<input type="hidden" name="token" value="%s"><input type="hidden" name="tawaran_id" value="%d">'
            '<button type="submit" class="%st %st-garis %st-kecil">Tolak</button></form>'
            % (_e(t["token"]), int(t["id"]), P, P, P)
        )
        butir.append(
            '<div class="%sganti-k"><div class="%satas"><b>%s</b>%s</div>'
            '<div class="%salur-st"><span class="on">Ditawarkan</span><span>Diterima · terjadwal</span>'
            '<span>Selesai</span></div><dl><dt>Kelas</dt><dd>%s</dd><dt>Waktu</dt><dd>%s</dd></dl>'
            '<p class="%ssub">Cocok dengan jadwal tetapmu. Guru utama tetap, jadi cukup konfirmasi.</p>'
            '<div class="%saksi">%s%s</div></div>'
            % (P, P, _e(t["judul"]), S.chip("Ditawarkan", "amber"), P,
               _e(t["judul"]), _e(t["waktu"]), P, P, terima, tolak)
        )
    return S.kartu('<h3>Kelas pengganti</h3>%s' % "".join(butir))


_IK_PERLU = {"Isi": ("catat", "koral"), "Tulis": ("catat", "koral"),
             "Periksa": ("periksa", "teal"), "Lihat": ("kelompok", "amber"), "Baca": ("murid", "teal")}


def _perlu(perlu: Sequence[Mapping]) -> str:
    butir = []
    for p in perlu:
        nama, warna = _IK_PERLU.get(p["aksi"], ("periksa", "teal"))
        ik = '<span class="%sik-ubin %sik-%s">%s</span>' % (P, P, warna, _ikon(nama, P + "ik"))
        butir.append(
            '<li>%s<div><b>%s</b><small>%s</small></div><a class="%slnk" href="%s">%s</a></li>'
            % (ik, _e(p["judul"]), _e(p["meta"]), P, _e(p["href"]), _e(p["aksi"]))
        )
    isi = "".join(butir) or '<p class="%ssub">Semua beres. Tidak ada yang menunggu.</p>' % P
    lencana = S.chip(str(len(perlu)), "koral")
    return S.kartu('<h3>Perlu kamu kerjakan %s</h3><ul class="%stindak">%s</ul>' % (lencana, P, isi))


RUTE_SERAH_BACA = "/guru/serah-terima/baca"
KEMBALI_BERANDA = "beranda"


def _mengerti(m: Mapping) -> str:
    """Tombol "Mengerti" = POST tandai serah terima dibaca (rute lama), lalu kembali ke beranda (P6f)."""
    if not m.get("token"):
        return ""
    return ('<form method="post" action="%s" style="display:inline"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="id" value="%d"><input type="hidden" name="kembali" value="%s">'
            '<button class="%st %st-garis %st-kecil" type="submit">Mengerti</button></form>'
            % (RUTE_SERAH_BACA, _e(m["token"]), int(m["id"]), KEMBALI_BERANDA, P, P, P))


def _murid_baru(daftar: Sequence[Mapping]) -> str:
    """Kartu "Murid baru untukmu" (mockup): hanya serah terima yang belum dibaca; hilang setelah Mengerti."""
    belum = [m for m in daftar if not m.get("dibaca")]
    if not belum:
        return ""
    butir = []
    for m in belum:
        ringkas = sf.ringkas(m["ringkasan"])[:110]
        butir.append(
            '<div style="margin-top:8px"><p style="font-weight:800;font-size:1.05rem;margin:0">%s</p>'
            '<p class="%ssub" style="margin:2px 0 10px">%s</p>'
            '<div style="display:flex;flex-wrap:wrap;gap:8px">'
            '<a class="%st %st-teal %st-kecil" href="/guru/jadwal-mengajar">Lihat di jadwal</a>%s</div></div>'
            % (_e(m["nama"]), P, _e(ringkas), P, P, P, _mengerti(m))
        )
    return S.kartu(
        '<h3>Murid baru untukmu %s</h3>%s'
        '<p class="%sbantu" style="margin-top:8px">Pemberitahuan ini dikirim sekali, juga lewat WhatsApp. Admin bisa melihat kamu sudah membukanya.</p>'
        % (S.chip("Baru", "teal"), "".join(butir), P),
        'style="border:2px solid %s;background:%s"' % (T.AKSEN_TEAL_TUA, T.ANAK_AKSEN_LATAR),
    )


def _penghargaan(daftar: Sequence[Mapping]) -> str:
    """Kartu "Penghargaan": lencana "Guru bintang <Bulan>" dari admin. Tanpa angka bintang; kosong = tidak tampil."""
    if not daftar:
        return ""
    lencana = "".join(S.chip(str(p["judul"]), "teal") for p in daftar)
    return S.kartu("<h3>Penghargaan</h3>%s" % lencana)


def _notifikasi(daftar: Sequence[Mapping]) -> str:
    belum = [n for n in daftar if not n.get("dibaca")]
    if not belum:
        return S.kartu('<h3>Notifikasi</h3><p class="%ssub">Belum ada notifikasi baru.</p>' % P)
    butir = "".join(
        '<li><i></i><div><a class="%slnk-nama" href="%s">%s</a><small>%s</small></div></li>'
        % (P, _e(n["tautan"]), _e(n["judul"]), _e("Baru"))
        for n in belum
    )
    return S.kartu('<h3>Notifikasi %s</h3><ul class="%snotif">%s</ul>'
                   % (S.chip("%d baru" % len(belum), "koral"), P, butir))


def _minggu(m: Optional[Mapping]) -> str:
    if not m:
        return ""
    butir = "".join(
        '<div><b>%s</b><span>%s</span></div>'
        % (_e(angka), _e(label))
        for angka, label in ((str(m["sesi"]) if m["sesi"] is not None else "–", "sesi mengajar"),
                             (S.pct(m["hadir"]) if m["hadir"] is not None else "–", "kehadiran murid"),
                             (S.pct(m["tugas"]) if m["tugas"] is not None else "–", "tugas tepat waktu"))
    )
    return S.kartu('<h3>Minggu ini</h3><div class="%subin">%s</div>' % (P, butir))


def _latihan_mandiri(jumlah_anak: int, profil_aktif: bool = False) -> str:
    """Kartu "Latihan mandiri" v2 (P3 3e): ke daftar "Anak di akunmu" (tab Latihan & Diagnosis), bukan /guru?tampilan=latihan."""
    if not jumlah_anak or not profil_aktif:
        return ""
    import guru_anak_pages
    return S.kartu('<h3>Latihan mandiri</h3><p class="%ssub">%d anak di akunmu punya ruang latihan sendiri. '
                   'Sesi dan diagnosisnya ada di tab Latihan &amp; Diagnosis tiap anak.</p><div class="%saksi">%s</div>'
                   % (P, int(jumlah_anak), P, _tombol("Buka daftar anak", guru_anak_pages.TAUTAN_ANAK_AKUN)))


def beranda(data: Mapping, ident) -> bytes:
    ringkas = _ringkas(data.get("ringkas_v2"))
    isi = (
        S.judul("Halo, Kak %s!" % data["nama"], "%s · %s" % (tanggal_panjang(data["kini"]), jam(data["kini"])))
        + ringkas
        + '<div class="%sgrid2"><div class="%skolom">%s%s</div><div class="%skolom">%s%s%s%s%s%s</div></div>'
        % (P, P, _bagian_jadwal_beranda(data["sesi"]), _ganti(data.get("tawaran_pengganti") or ()),
           P, _murid_baru(data.get("murid_baru") or ()), _perlu(data.get("perlu") or ()),
           _latihan_mandiri(data.get("jumlah_anak") or 0, bool(data.get("profil_murid_aktif"))),
           _penghargaan(data.get("penghargaan") or ()),
           _notifikasi(data.get("notifikasi") or ()), _minggu(data.get("minggu")))
    )
    belum = sum(1 for n in (data.get("notifikasi") or ()) if not n.get("dibaca"))
    return S.halaman("/guru", data["menu"], isi, judul="Panel Guru", nama=data["nama"],
                     wa=data.get("wa") or "", sub_profil="Guru matematika SD · 3–6",
                     belum_notif=belum)


# ─────────────────────────────────────────────────────────────────────
# Jadwal Mengajar (K6)
# ─────────────────────────────────────────────────────────────────────

def _blok(s: Mapping, data: Mapping) -> str:
    status = s.get("status")
    if s.get("dibatalkan"):
        gaya = "b-batal"
    elif s.get("jadwal_ulang"):
        gaya = "b-ulang"
    elif s.get("jenis") == "mini":
        gaya = "b-mini"
    elif s.get("pengganti"):
        gaya = "b-ganti"
    else:
        gaya = "b-private"
    if s.get("pengganti") and s.get("status") == "ditawarkan":
        gaya += " tawar"
    kelas = P + "blok " + P + gaya
    if status == "selesai":
        kelas += " selesai"
    if s.get("laporan_belum"):
        kelas += " lapor"
    # Jenis sudah terbaca dari warna blok; teks blok cukup nama + rentang jam agar tidak terpotong.
    nama = s["judul"].split(": ", 1)[-1]
    rentang = _rentang_jam(s)
    jenis = "Pengganti" if s.get("pengganti") else ("Mini Class" if s.get("jenis") == "mini" else "Private")
    label = " · ".join(x for x in (nama, jenis, rentang) if x)
    href = data["_url_sesi"] % int(s["id"])
    return ('<a class="%s" href="%s" aria-label="%s"><span>%s</span><small>%s</small></a>'
            % (kelas, _e(href), _e(label), _e(nama), _e(rentang)))


def _rentang_jam(s: Mapping) -> str:
    """"16.00–17.00" dari jam mulai WIB + durasi; hanya jam mulai bila durasi tidak tersedia."""
    w = s["wib"]
    if s.get("menit") is None:
        return w.strftime("%H.%M")
    return "%s–%s" % (w.strftime("%H.%M"), (w + timedelta(minutes=int(s["menit"]))).strftime("%H.%M"))


def _kisi(data: Mapping) -> str:
    senin = data["senin"]
    per_jam = {}
    for s in data["sesi"]:
        w = s["wib"]
        tgl = w.date()
        jam_v = w.hour
        per_jam.setdefault((jam_v, tgl), []).append(s)
    hari = [senin + timedelta(days=i) for i in range(7)]
    hari_ini = data.get("hari_ini")
    kepala = '<div></div>' + "".join(
        '<div class="%shd%s"><small>%s</small><b>%d</b></div>'
        % (P, " ini" if tgl == hari_ini else "", _HARI_PENDEK[i], tgl.day)
        for i, tgl in enumerate(hari)
    )
    baris = []
    jeda = []  # (jam, baris HTML) kosong berurutan yang belum ditulis

    def _tulis_jeda():
        if len(jeda) >= JEDA_MINIMAL_JAM:
            baris.append('<div class="%sputus">%02d.00–%02d.00 tidak ada jadwal</div>' % (P, jeda[0][0], jeda[-1][0] + 1))
        else:
            baris.extend(isi for _, isi in jeda)
        jeda.clear()

    for jam_v in range(9, 21):
        sel = []
        kosong = True
        for tgl in hari:
            sesi = per_jam.get((jam_v, tgl), ())
            if sesi:
                kosong = False
                sel.append('<div class="%ssel">%s</div>' % (P, "".join(_blok(s, data) for s in sesi)))
            else:
                sel.append('<div class="%ssel"></div>' % P)
        isi = '<div class="%sjm">%02d.00</div>%s' % (P, jam_v, "".join(sel))
        if kosong:
            jeda.append((jam_v, isi))
            continue
        _tulis_jeda()
        baris.append(isi)
    _tulis_jeda()
    leg = (
        ('b-private', 'Private'), ('b-mini', 'Mini Class'), ('b-ganti', 'Pengganti'),
        ('b-ulang', 'Jadwal ulang'), ('b-batal', 'Batal'), ('selesai', 'Sudah lewat'),
    )
    legenda = "".join(
        '<span><i class="%s%s"></i>%s</span>' % (P, kelas, _e(label)) for kelas, label in leg
    )
    return ('<div class="%skal">%s%s</div><div class="%sleg-k">%s</div>'
            % (P, kepala, "".join(baris), P, legenda))


def _agenda(data: Mapping) -> str:
    senin = data["senin"]
    hari = [senin + timedelta(days=i) for i in range(7)]
    pilih = int(data.get("hari") or 0)
    if pilih not in range(7):
        pilih = 0
    pil = "".join(
        '<a class="%sfchip" href="%s" aria-pressed="%s"><small>%s</small><b>%d</b></a>'
        % (P, _e(data["_url_hari"] % i), "true" if i == pilih else "false", _HARI_PENDEK[i], tgl.day)
        for i, tgl in enumerate(hari)
    )
    tgl = hari[pilih]
    per_jam = {}
    for s in data["sesi"]:
        if s["wib"].date() == tgl:
            per_jam.setdefault(s["wib"].hour, []).append(s)
    item = "".join(
        '<div class="%sag-item"><div class="%sjm2">%02d.00</div><div>%s</div></div>'
        % (P, P, jam_v, "".join(_blok(s, data) for s in sesi))
        for jam_v, sesi in sorted(per_jam.items())
    ) or '<p class="%ssub">Tidak ada jadwal pada hari ini.</p>'
    return ('<div class="%sagenda"><div class="%shari-pil">%s</div>%s</div>'
            % (P, P, pil, item))


_STATUS_DETAIL = {"selesai": "Sudah lewat", "berlangsung": "Berlangsung", "akan_datang": "Akan datang",
                  "batal": "Dibatalkan", "ubah": "Jadwal ulang"}


def _panel_detail(detail: Optional[Mapping]) -> str:
    """Panel kanan hanya saat satu sesi dipilih; tanpa pilihan kalender memakai lebar penuh."""
    if not detail:
        return ""
    w = detail["wib"]
    akhir = w + timedelta(minutes=int(detail["menit"]))
    info = [
        ("Waktu", "%s · %s–%s" % (tanggal_pendek(detail["mulai"]), w.strftime("%H.%M"), akhir.strftime("%H.%M"))),
        ("Kelas", detail["judul"]),
        ("Pertemuan", "ke-%d" % int(detail["ke"])),
        ("Status", _STATUS_DETAIL.get(detail.get("status"), "Akan datang")),
    ]
    if detail.get("topik"):
        info.append(("Topik", detail["topik"]))
    info.append(("Guru utama", detail.get("guru_utama") or "–"))
    baris = "".join('<dt>%s</dt><dd>%s</dd>' % (_e(k), _e(v)) for k, v in info)
    blok = []
    if detail.get("topik"):
        blok.append(("Target", detail["topik"]))
    if detail.get("peta_ringkas"):
        p = detail["peta_ringkas"]
        blok.append(("Ringkasan kemampuan", "%s · %s/100" % (p.get("kategori", "–"), p.get("skor", "–"))))
    if detail.get("laporan_href"):
        blok.append(("Laporan", "Laporan sesi perlu diisi."))
    elif detail.get("laporan_alasan"):
        blok.append(("Laporan", detail["laporan_alasan"]))
    isi_blok = "".join('<div class="%sblokinfo"><b>%s</b><br>%s</div>' % (P, _e(j), _e(isi)) for j, isi in blok)
    aksi = []
    if detail.get("masuk"):
        aksi.append('<a class="%st %st-amber %slebar" href="%s" target="_blank" rel="noopener noreferrer">'
                    '%sBuka ruang kelas</a>' % (P, P, P, _e(detail["masuk"]), _ikon("video", P + "ik-tombol")))
    if detail.get("laporan_href"):
        aksi.append(_tombol("Isi laporan sesi", detail["laporan_href"]))
    if detail.get("profil_href"):
        aksi.append(_tombol("Buka profil", detail["profil_href"]))
    if detail.get("pengganti"):
        info_pg = detail.get("info_pengganti")
        aksi.append('<p class="%ssub">Kamu pengganti untuk sesi ini.</p>' % P)
        if info_pg:
            aksi.append('<div class="%sterbatas"><span>%s</span><div><b>Akses terbatas.</b> Sebagai pengganti kamu hanya melihat yang perlu untuk sesi ini. Akses berakhir setelah laporan sesi dikirim.<br>%s</div></div>'
                        % (P, _ikon("murid", P + "ik"), _isi_info_pengganti(info_pg)))
    elif detail.get("token_persiapan"):
        # Guru utama (bukan pengganti): token hanya dibuat untuk pemilik sesi (`guru_panel_http`), sejajar v1.
        aksi.append(
            '<form method="post" action="/guru/pertemuan/%d/persiapan" class="%sform-sesi">'
            '<input type="hidden" name="token" value="%s">'
            '<label class="%slbl">Catatan persiapan untuk pengganti</label>'
            '<textarea class="%scatatan" name="catatan" rows="2" maxlength="500" required>%s</textarea>'
            '<button class="%st %st-garis" type="submit">Simpan persiapan</button></form>'
            % (int(detail["id"]), P, _e(detail["token_persiapan"]), P, P,
               _e(detail.get("persiapan_tersimpan") or ""), P, P)
        )
    isi_panel = (
        '<h3>%s %s</h3><dl>%s</dl>%s<div class="%skolom">%s</div>'
        % (_e(detail["judul"]), S.chip("Private" if detail["jenis"] == "private" else "Mini Class",
                                     "teal" if detail["jenis"] == "private" else "navy"),
           baris, isi_blok, P, "".join(aksi))
    )
    return '<section class="%sk %sdetail-s" aria-label="Detail sesi">%s</section>' % (P, P, isi_panel)


def jadwal(data: Mapping, ident) -> bytes:
    nav = (
        '<div class="%snav-mg"><a href="%s" aria-label="Minggu sebelumnya">‹</a>'
        '<span>%s</span><a href="%s" aria-label="Minggu berikutnya">›</a>'
        '<a class="%sfchip" href="%s">Minggu ini</a></div>'
        % (P, _e(data["nav_sebelum"]), _e(data["judul_periode"]), _e(data["nav_sesudah"]), P, _e(data["nav_ini"]))
    )
    chips = "".join(
        '<a class="%sfchip" href="%s" aria-pressed="%s">%s</a>'
        % (P, _e(url), "true" if k == data["f"] else "false", _e(label))
        for k, label, url in data["_filter"]
    )
    mode = (
        '<div class="%salat"><a class="%sfchip" href="%s" aria-pressed="%s">Minggu</a>'
        '<a class="%sfchip" href="%s" aria-pressed="%s">Bulan</a></div>'
        % (P, P, _e(data["_url_mode"]["minggu"]), "true" if data["tampil"] == "minggu" else "false",
           P, _e(data["_url_mode"]["bulan"]), "true" if data["tampil"] == "bulan" else "false")
    )
    isi = (
        S.judul("Jadwal Mengajar", "Jadwal kelas yang sudah terisi. Jam kosong dan izin diatur di Ketersediaan.", mode)
        + '<div class="%skal-atas">%s<div class="%salat">%s</div></div>' % (P, nav, P, chips)
        + '<div class="%sgrid-kal%s"><div class="%sk">%s%s</div>%s</div>'
        % (P, "" if data.get("detail") else " " + P + "tunggal", P, _kisi(data) if data["tampil"] == "minggu" else _bulan(data), _agenda(data),
           _panel_detail(data.get("detail")))
    )
    return S.halaman("/guru/jadwal-mengajar", data["menu"], isi, judul="Jadwal Mengajar",
                     nama=data["nama"], wa=data.get("wa") or "", sub_profil="Guru matematika SD · 3–6")


# ─────────────────────────────────────────────────────────────────────
# Murid (tabel Private + anak di akun) & profil (Fase 3)
# ─────────────────────────────────────────────────────────────────────

_STATUS_WARNA = {"aktif": "hijau", "hampir_selesai": "amber", "baru_pindahan": "biru", "jeda": "netral"}
_STATUS_LABEL = {"aktif": "Aktif", "hampir_selesai": "Hampir selesai",
                 "baru_pindahan": "Baru·pindahan", "jeda": "Jeda"}


_KOSONG_ANAK = 'Belum ada anak yang terdaftar langsung di akunmu. Tambahkan dari <a href="/akun">Akun</a>.'
_KOSONG_MURID = "Belum ada murid yang cocok."
_URUT_LABEL = "Sesi berikutnya"
_BAWAAN_DAFTAR = {"jenis": "", "kelas": "", "status": "", "per": 10, "hal": 1, "urut": "", "arah": "naik"}


def _url_daftar(data: Mapping, **ubah) -> str:
    """Tautan daftar Murid dengan saringan aktif terbawa; parameter bawaan tidak ditulis."""
    aktif = {"jenis": data["jenis_aktif"], "kelas": data["kelas_aktif"], "status": data["status_aktif"],
             "per": data["per"], "hal": data["hal"], "urut": data["urut_aktif"], "arah": data["arah"]}
    aktif.update(ubah)
    bagian = ["%s=%s" % (kunci, urllib.parse.quote(str(nilai))) for kunci, nilai in aktif.items()
              if nilai != _BAWAAN_DAFTAR[kunci]]
    return "/guru/murid" + ("?" + "&".join(bagian) if bagian else "")


def _chip_jenis(data: Mapping) -> str:
    """Chip Semua / Private / Anak saya / Perlu ditinjau dengan angka hitungan (P6e); tautan GET, penyaringan di server."""
    import guru_murid_saring
    chip = "".join(
        '<a class="%sfchip" href="%s" aria-pressed="%s">%s<span class="%sn">%d</span></a>'
        % (P, _e(_url_daftar(data, jenis=kode, hal=1)), "true" if kode == data["jenis_aktif"] else "false",
           _e(label), P, int(data["hitung_jenis"][kode]))
        for kode, label in guru_murid_saring.JENIS
    )
    return '<nav class="%salat" aria-label="Saring jenis murid" style="margin:0 0 12px">%s</nav>' % (P, chip)


def _chip_status(data: Mapping, semua: Sequence[Mapping], total: int) -> str:
    hitung = [("", "Semua", total)] + [(kode, label, sum(1 for m in semua if m.get("status") == kode))
                                       for kode, label in _STATUS_LABEL.items()]
    return "".join(
        '<a class="%sfchip" data-filter-murid="status" data-filter-nilai="%s" href="%s" aria-pressed="%s">'
        '%s<span class="%sn">%d</span></a>'
        % (P, _e(kode), _e(_url_daftar(data, status=kode, hal=1)),
           "true" if data["status_aktif"] == kode else "false", _e(label), P, jumlah)
        for kode, label, jumlah in hitung
    )


def _isian_murid(data: Mapping, semua: Sequence[Mapping], total: int) -> str:
    kelas_unik = sorted({m["kelas"] for m in semua if m["kelas"] and m["kelas"] != "–"})
    pilihan = "".join('<option value="%s"%s>%s</option>'
                      % (_e(k), " selected" if data["kelas_aktif"] == k else "", _e(k)) for k in kelas_unik)
    return (
        '<div class="%salat"><input class="isian" type="search" placeholder="Saring nama atau kode" '
        'aria-label="Saring nama atau kode" data-cari-tabel-murid>%s'
        '<select class="pilih" data-filter-murid="kelas" aria-label="Saring kelas">'
        '<option value="%s">Semua kelas</option>%s</select></div>'
        % (P, _chip_status(data, semua, total), _e(_url_daftar(data, kelas="", hal=1)), pilihan)
    )


def _kepala_urut(data: Mapping) -> str:
    """Judul kolom Sesi berikutnya sebagai tautan GET; panah menunjuk arah aktif, klik membalik arah."""
    turun = data["arah"] == "turun"
    return '<a href="%s">%s %s</a>' % (
        _e(_url_daftar(data, urut="sesi", arah="naik" if turun else "turun", hal=1)), _URUT_LABEL,
        "↓" if turun else "↑")


def _sel_jenis(m: Mapping) -> str:
    if m.get("order_id") is None:
        return S.chip("Anak saya", "biru")
    status = S.chip(_STATUS_LABEL.get(m["status"], m["status"]), _STATUS_WARNA.get(m["status"], "netral"))
    if m.get("paket") == "mini":
        kelompok = " · %s" % m["nama_kelompok"] if m.get("nama_kelompok") else ""
        return S.chip("Mini Class" + kelompok, "navy") + " " + status
    return S.chip("Private", "teal") + " " + status


def _tautan_murid(m: Mapping) -> str:
    return anak_pages.url_anak(m["siswa_id"]) if m.get("order_id") is None else "/guru/murid/%s" % m["order_id"]


def _baris_murid(m: Mapping) -> str:
    sesi_berikut = _pendek(m["sesi_berikutnya"]) if m.get("sesi_berikutnya") else "–"
    terakhir = _tanggal_singkat(m["terakhir"]) if m.get("terakhir") else "–"
    perlu = S.chip("%d sesi" % int(m["perlu"]), "koral") if m.get("perlu") else "–"
    tautan = _e(_tautan_murid(m))
    anak = m.get("order_id") is None  # mockup: baris kuning = anak yang terdaftar langsung di akun guru
    return (
        '<tr data-kelas="%s" data-status="%s"%s><td><div class="%snm"><span class="%sav%s">%s</span><div>'
        '<a class="%slnk-nama" href="%s">%s</a><small>%s</small></div></div></td>'
        '<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
        '<td><a class="%st %st-garis" href="%s">Buka</a></td></tr>'
        % (_e(m["kelas"]), _e(m.get("status") or ""), ' class="sorot"' if anak else "", P, P,
           " amber" if anak else "", _e(S.inisial(m["nama"])), P, tautan,
           _e(m["nama"]), _e(m["kode"]), _sel_jenis(m), _e(m["kelas"]), _e(sesi_berikut), _e(terakhir), perlu,
           P, P, tautan)
    )


def _tabel_murid(data: Mapping, potong: Sequence[Mapping]) -> str:
    kosong = _KOSONG_ANAK if data["jenis_aktif"] == "anak" else _KOSONG_MURID
    isi = "".join(_baris_murid(m) for m in potong) or '<tr><td colspan="7" class="%ssub">%s</td></tr>' % (P, kosong)
    kepala = ('<thead><tr><th>Murid</th><th>Jenis</th><th>Kelas</th><th>%s</th><th>Sesi diagnostik terakhir</th>'
              '<th>Perlu ditinjau</th><th>Aksi</th></tr></thead>' % _kepala_urut(data))
    return ('<div class="%stabel-wrap" id="%s"><table class="%stb %smurid-hp" data-tabel-murid-v2 '
            'data-aktif-kelas="%s" data-aktif-status="%s">%s<tbody>%s</tbody></table></div>'
            % (P, anak_pages.ID_ANAK_AKUN, P, P, _e(data["kelas_aktif"]), _e(data["status_aktif"]), kepala, isi))


def _halaman_murid(data: Mapping, total: int, tampil: int, maks_hal: int) -> str:
    per, hal = data["per"], data["hal"]
    per_tautan = " ".join(
        '<a class="%sfchip" href="%s" aria-pressed="%s">%d</a>'
        % (P, _e(_url_daftar(data, per=n, hal=1)), "true" if per == n else "false", n) for n in (10, 25, 50))
    nav = ""
    if maks_hal > 1:
        sebelum = ('<a class="%sfchip" href="%s">‹ Sebelumnya</a>' % (P, _e(_url_daftar(data, hal=hal - 1)))
                   if hal > 1 else "")
        sesudah = ('<a class="%sfchip" href="%s">Berikutnya ›</a>' % (P, _e(_url_daftar(data, hal=hal + 1)))
                   if hal < maks_hal else "")
        nav = '<div class="%spaging"><span>Halaman %d dari %d</span><div class="%stombol">%s%s</div></div>' % (
            P, hal, maks_hal, P, sebelum, sesudah)
    return ('<div class="%spaging"><span data-hitung-murid-v2>Menampilkan %d dari %d murid</span>'
            '<span>Baris per halaman %s</span></div>%s' % (P, tampil, total, per_tautan, nav))


def _catatan_html(data: Mapping) -> str:
    catatan = data.get("catatan_anak") or ""
    return '<p class="%ssub">%s</p>' % (P, _e(catatan)) if catatan else ""


def murid_daftar(data: Mapping, ident) -> bytes:
    semua = list(data["semua_murid"])
    tersaring = [m for m in semua
                 if (not data["kelas_aktif"] or m["kelas"] == data["kelas_aktif"])
                 and (not data["status_aktif"] or m.get("status") == data["status_aktif"])]
    total = len(tersaring)
    maks_hal = max(1, -(-total // data["per"]))
    data = {**data, "hal": min(max(1, data["hal"]), maks_hal)}
    potong = tersaring[(data["hal"] - 1) * data["per"]: data["hal"] * data["per"]]
    isi = (
        S.judul("Murid", "Murid yang sedang kamu pegang: murid Private dan Mini Class dari admin, dan anak yang terdaftar "
                 "langsung di akunmu. "
                 "Penempatan dan pindah guru diatur admin.")
        + _chip_jenis(data)
        + S.kartu(_isian_murid(data, semua, total) + _tabel_murid(data, potong)
                  + _halaman_murid(data, total, len(potong), maks_hal) + _catatan_html(data))
    )
    return S.halaman("/guru/murid", data["menu"], isi, judul="Murid", nama=data["nama"], wa=data.get("wa") or "",
                     sub_profil="Guru matematika SD · 3–6")


def _tanggal_singkat(baku: str) -> str:
    return mp._tanggal_cek(baku)


def _mulai_ikut(p: Mapping) -> str:
    return _pendek(p["mulai_ikut"][:19]).rsplit(" ", 1)[0] if p.get("mulai_ikut") else "–"  # tanggal WIB, tanpa jam


def _pendek(baku: str) -> str:
    from guru_murid_pages import _pendek as asli
    return asli(baku)


def _ubin(angka: str, label: str) -> str:
    return '<div><b>%s</b><span>%s</span></div>' % (_e(angka), _e(label))


def _bar_topik(items: Sequence[Mapping]) -> str:
    if not items:
        return '<p class="%ssub">Belum ada data tugas untuk dibandingkan dengan cek awal.</p>' % P
    warna = {"Bilangan": T.AKSEN_MURID_AMBER, "Pecahan": T.ANAK_ABU_HANGAT,
             "Pengukuran": T.AKSEN_KORAL_TUA, "Data & diagram": T.AKSEN_KORAL_TUA,
             "Geometri": T.AKSEN_TEAL_TUA}
    return "".join(
        '<div class="%sbar-m"><span>%s</span><div class="%sbar"><i style="width:%d%%;background:%s"></i></div>'
        '<span class="%sn">%s<small> dari %d</small></span></div>'
        % (P, _e(it["topik"]), P, int(it["persen"]), warna.get(it["topik"], T.AKSEN_TEAL_TUA),
           P, S.pct(it["persen"]), int(it["total"]))
        for it in items
    )


def _kartu_serah_terima_v2(st: Mapping, tombol: str) -> str:
    """Kartu Ringkasan serah terima: lima bagian bila teks berformat, paragraf teks lama bila tidak."""
    bagian = sf.urai(st["ringkasan_teks"])
    isi = stv.dl_bagian(bagian) if bagian else '<p class="%ssub">%s</p>' % (P, _e(st["ringkasan_teks"]))
    chip = S.chip(stv.label_terbit(st.get("diterbitkan_pada")), "teal")
    return S.kartu(
        '<h3>Ringkasan serah terima %s</h3>%s<div class="%skunci-i">%s</div>%s'
        % (chip, isi, P, stv.ISI_CATATAN_KUNCI, tombol),
        P + "handover",
    )


def _tab_ringkasan_v2(p: Mapping, laporan_aktif: bool, tautan_ortu: str, token_serah: str) -> str:
    peta = p.get("peta")
    kiri = [
        S.kartu('<h3>Penguasaan per topik %s</h3>%s' % (S.chip("Garis = cek awal", "netral"), _bar_topik(p.get("penguasaan_topik") or ())))
    ]
    if peta and peta.get("pola"):
        kiri.append(S.kartu('<h3>Pola salah utama</h3><p class="%ssub">%s</p>'
                            % (P, _e(", ".join(peta["pola"])))))
    if peta and p.get("siswa_id") is not None:  # 6d: editor Peta (draf, catatan, terbit) di shell v2
        kiri.append(S.kartu('<a class="%st %st-garis" href="/anak/%d/peta">Kelola Peta Kemampuan</a>'
                            % (P, P, int(p["siswa_id"]))))
    if laporan_aktif:
        kiri.append(S.kartu('<a class="%st %st-garis" href="/guru/murid/%s/laporan">Buka laporan Peta Kemampuan</a>'
                            % (P, P, _e(p["order_id"]))))
    kanan = []
    kuat = list((peta or {}).get("kuat") or [])
    perlu = list((peta or {}).get("urutan") or [])
    kanan.append(S.kartu('<h3>Sudah dikuasai</h3><div class="%schip-list">%s</div>'
                         '<h3 style="margin-top:12px">Perlu ditingkatkan</h3><div class="%schip-list">%s</div>'
                         % (P, "".join(S.chip(x, "hijau") for x in kuat) or '<span class="%ssub">Belum ada data</span>' % P,
                            P, "".join(S.chip(x, "koral") for x in perlu) or '<span class="%ssub">Belum ada data</span>' % P)))
    urut = "".join(
        '<li%s><span class="%sn">%d</span><span>%s</span>%s</li>'
        % (' class="aktif"' if i == 0 else "", P, i + 1, _e(m),
           S.chip("Sedang dilatih" if i == 0 else "Berikutnya", "teal" if i == 0 else "netral"))
        for i, m in enumerate(perlu)
    )
    isi_urut = ('<ol class="%surut">%s</ol>' % (P, urut)) if urut else '<p class="%ssub">Belum ada data</p>' % P
    kanan.append(S.kartu('<h3>Urutan belajar</h3>%s<p class="%sbantu">Disarankan dari Peta Kemampuan.</p>'
                         % (isi_urut, P)))
    harian = p.get("harian")
    kunci = p.get("kunci_tingkat")
    import harian_tingkat as ht
    opsi = "".join(
        '<option value="%s"%s>%s</option>'
        % (_e(t.kode), " selected" if t.kode == kunci else "", _e(t.judul))
        for t in ht.DAFTAR_TINGKAT
    )
    status = ("Anak hanya mendapat soal %s." % _e(ht.ambil_tingkat(kunci).judul)) if kunci in ht.KODE_SAH \
        else "Anak masih bisa memilih kelas sendiri."
    form_kunci = (
        '<form method="post" action="/guru/murid/kunci-tingkat" class="%sform-sesi">'
        '<input type="hidden" name="token" value="%s"><input type="hidden" name="order" value="%s">'
        '<label class="%slbl" for="kunci-tingkat">Tingkat terkunci</label>'
        '<select class="pilih" id="kunci-tingkat" name="tingkat">%s</select>'
        '<div class="%sbaris-aksi">'
        '<button class="%st %st-teal %st-kecil" type="submit" name="aksi" value="pasang">Simpan kunci</button>'
        '<button class="%st %st-garis %st-kecil" type="submit" name="aksi" value="lepas"%s>Lepas kunci</button>'
        '</div></form>'
        % (P, _e(p.get("token_kunci") or ""), _e(p["order_id"]), P, opsi, P,
           P, P, P, P, P, P, "" if kunci else " disabled")
    )
    kanan.append(S.kartu('<h3>Latihan Harian %s</h3><div class="%ssaklar"><div><b>Kunci di Tingkat N</b>'
                         '<small>%s</small></div>%s</div>%s'
                         % (S.chip("Termasuk les", "teal"), P, _e(status),
                            S.chip("Aktif" if kunci else "Tidak aktif", "hijau" if kunci else "netral"),
                            form_kunci)))
    if p.get("serah_terima"):
        st = p["serah_terima"]
        tombol = (
            '<form method="post" action="/guru/serah-terima/baca"><input type="hidden" name="token" value="%s">'
            '<input type="hidden" name="id" value="%d"><button class="%st %st-garis %st-kecil" type="submit">'
            'Tandai sudah dibaca</button></form>' % (_e(token_serah), int(st["id"]), P, P, P)
        ) if (not st.get("dibaca_pada") and token_serah) else ""
        atas = _kartu_serah_terima_v2(st, tombol)  # mockup: di atas dua kolom, lebar penuh
    else:
        atas = ""
    if tautan_ortu:
        kanan.append(S.kartu('<h3>Kirim ulang tautan orang tua</h3><p class="%ssub">%s</p>'
                             % (P, _e(tautan_ortu))))
    return atas + '<div class="%sgrid2"><div class="%skolom">%s</div><div class="%skolom">%s</div></div>' % (
        P, P, "".join(kiri), P, "".join(kanan))


def _tab_profil_v2(p: Mapping) -> str:
    paket = NAMA_PAKET.get(p["paket"], p["paket"])
    data_p = "".join(
        '<dt>%s</dt><dd>%s</dd>' % (_e(k), _e(v))
        for k, v in (("Nama", p["nama"]), ("Kode murid", p.get("kode") or "Belum ada kode"),
                     ("Kelas", p.get("kelas") or "Belum diisi"), ("Program aktif", paket))
    )
    riwayat = p.get("riwayat_program") or ()
    isi = "".join(
        '<li><strong>%s</strong><small>Mulai %s%s</small></li>'
        % (_e(NAMA_PAKET.get(r["paket"], r["paket"])), _e(_pendek(r["dibuat"][:19])),
           _e(" · Berakhir " + _pendek(r["berakhir"][:19])) if r.get("berakhir") else "")
        for r in riwayat
    ) or '<li>Belum ada riwayat program.</li>'
    return ('<div class="%sgrid2"><div>%s</div><div>%s</div></div>'
            % (P, S.kartu('<h3>Data murid</h3><dl class="%sdata-p">%s</dl>' % (P, data_p)),
               S.kartu('<h3>Riwayat program</h3><ul class="%sriw">%s</ul>' % (P, isi))))


def _tab_hadir_v2(p: Mapping) -> str:
    sesi = list(p.get("sesi_hadir") or ())
    if not sesi:
        return S.kartu('<h3>Kehadiran</h3><p class="%ssub">Belum ada pertemuan.</p>' % P)
    sudah = sum(1 for s in sesi if s["sudah_mulai"] and not s["dibatalkan"])
    hadir = sum(1 for s in sesi if s["sudah_mulai"] and not s["dibatalkan"] and s["status_hadir"] == "hadir")
    persen = ("%d%% (%d dari %d sesi)" % (round(100 * hadir / sudah), hadir, sudah)) if sudah else "–"
    titik = "".join(
        '<div class="%s"><span class="%so">%d</span>%s</div>'
        % (("h" if s["status_hadir"] == "hadir" and s["sudah_mulai"] else
            "a" if s["status_hadir"] in ("absen", "tidak_hadir") and s["sudah_mulai"] else
            "k2" if s["sudah_mulai"] else ""), P, int(s["ke"]), _e("P%d" % int(s["ke"])))
        for s in sesi
    )
    baris = "".join(
        '<tr><td>Pertemuan %d</td><td>%s</td><td>%s</td><td>%s</td></tr>'
        % (int(s["ke"]), _e(_pendek(s["mulai"])),
           _e("Dibatalkan" if s["dibatalkan"] else ("Jadwal ulang" if s["jadwal_ulang"] else
              ("Tidak hadir (Tanpa kabar)" if s["sudah_mulai"] and s["status_hadir"] in ("absen", "tidak_hadir")
               else (mp.LABEL_HADIR.get(s.get("status_hadir"), "Belum dicatat")
                     if s["sudah_mulai"] else "Belum mulai")))),
           _e(s["guru_pelaksana"]))
        for s in sesi
    )
    return S.kartu(
        '<h3>Kehadiran <span class="%ssub">Kehadiran paket: %s</span></h3>'
        '<div class="%stitik8">%s</div><div class="%stabel-wrap"><table class="%stb %sringkas-hp">'
        '<thead><tr><th>Pertemuan</th><th>Waktu</th><th>Status</th><th>Guru pelaksana</th></tr></thead>'
        '<tbody>%s</tbody></table></div>' % (P, _e(persen), P, titik, P, P, P, baris)
    )


def _tab_riwayat_v2(p: Mapping) -> str:
    sesi = [s for s in (p.get("sesi_hadir") or ()) if s["sudah_mulai"]]
    if not sesi:
        return S.kartu('<h3>Riwayat belajar</h3><p class="%ssub">Belum ada sesi yang berlangsung.</p>' % P)
    baris = "".join(
        '<li><strong>Pertemuan %d</strong><small>%s · Topik: %s · Laporan: %s%s</small></li>'
        % (int(s["ke"]), _e(_pendek(s["mulai"])), _e(s.get("topik") or "Belum dicatat"),
           _e(s["status_laporan"]),
           _e(" — Materi: " + ", ".join(s["materi"])) if s.get("materi") else "")
        for s in sesi
    )
    return S.kartu('<h3>Riwayat belajar</h3><ul class="%sriw">%s</ul>' % (P, baris))


def _tab_tugas_v2(p: Mapping) -> str:
    tugas = list(p.get("tugas") or ())
    diperiksa = p.get("diperiksa") or frozenset()
    if not tugas:
        return S.kartu('<h3>Tugas &amp; nilai</h3><p class="%ssub">Belum ada tugas dari Anda.</p>' % P)
    baris = "".join(
        '<tr><td>%s</td><td>%s</td><td>%s</td><td class="%sangka-r">%s</td></tr>'
        % (_e(t.get("topik") or t.get("label") or "Tugas"),
           _e(_pendek(str(t.get("dikirim") or t.get("mulai_pertemuan") or "")[:19]))
           if (t.get("dikirim") or t.get("mulai_pertemuan")) else "–",
           S.chip("Selesai" if t.get("selesai") else "Belum dikumpulkan",
                  "hijau" if t.get("selesai") else "netral"), P,
           _e(("%d/%d" % (int(t["benar"]), int(t["jumlah"]))) if t.get("selesai") and t.get("benar") is not None else "–"))
        for t in tugas
    )
    return S.kartu('<h3>Tugas &amp; nilai</h3><div class="%stabel-wrap"><table class="%stb %sringkas-hp">'
                   '<thead><tr><th>Tugas</th><th>Diberikan</th><th>Status</th><th>Nilai</th></tr></thead>'
                   '<tbody>%s</tbody></table></div>' % (P, P, P, baris))


def murid_profil(p: Mapping, tab: str, ident, *, laporan_aktif: bool = False,
                 tautan_ortu: str = "", token_serah: str = "") -> bytes:
    if tab not in ("ringkasan", "profil", "hadir", "riwayat", "tugas", anak_pages.TAB_DIAGNOSIS):
        tab = "ringkasan"
    paket = NAMA_PAKET.get(p["paket"], p["paket"])
    meta = " · ".join(str(x) for x in (p.get("kode") or "Belum ada kode", p.get("kelas"),
                                             paket, p.get("jadwal")) if x)
    status = p.get("status", "aktif")
    masuk = p.get("masuk") or {}
    aksi = ""
    if masuk.get("tautan"):
        aksi = ('<a class="%st %st-amber" href="%s" target="_blank" rel="noopener noreferrer">%sMasuk kelas %s</a>'
                % (P, P, _e(masuk["tautan"]), _ikon("video", P + "ik-tombol"), _e(jam(masuk["mulai"]))))
    elif masuk.get("buka_pada"):
        aksi = '<span class="%ssub">Masuk kelas mulai %s</span>' % (P, _e(jam(masuk["buka_pada"])))
    aksi += '<a class="%st %st-garis" href="/guru/tugas-penilaian?tab=buat&amp;untuk=privat:%s">Beri tugas</a>' % (
        P, P, _e(p["order_id"]))
    aksi += anak_pages.tombol_buat_sesi("/guru/murid/%s" % p["order_id"])
    kepala = (
        '<section class="%sk"><div class="%skepala-m"><span class="%sav">%s</span><div><h2>%s %s</h2>'
        '<p class="%ssub">%s</p></div><div class="%saksi">%s</div></div></section>'
        % (P, P, P, S.inisial(p["nama"]), _e(p["nama"]),
           S.chip(_STATUS_LABEL.get(status), _STATUS_WARNA.get(status, "netral")), P, _e(meta), P, aksi)
    )
    sesi_total = sum(1 for s in (p.get("sesi_hadir") or ()) if s["sudah_mulai"] and not s["dibatalkan"])
    sesi_hadir = sum(1 for s in (p.get("sesi_hadir") or ()) if s["sudah_mulai"] and not s["dibatalkan"] and s["status_hadir"] == "hadir")
    fokus = p.get("peta") or {}
    ubin = (
        '<div class="%sring4">%s%s%s%s</div>'
        % (P, _ubin(str(sesi_total), "total sesi bersamamu"),
           _ubin(S.pct(round(100 * sesi_hadir / sesi_total)) if sesi_total else "–", "kehadiran paket ini"),
           _ubin((S.pct(fokus["skor"]) + " · " + ", ".join((fokus.get("kuat") or ["–"])[:1])) if fokus else "–", "fokus"),
           _ubin(_mulai_ikut(p), "mulai ikut Jagomat"))
    )
    nav = '<nav class="%stab-bar" aria-label="Tab profil murid">%s</nav>' % (P, "".join(
        '<a href="/guru/murid/%s?tab=%s" aria-current="%s">%s</a>'
        % (_e(p["order_id"]), kode, "page" if tab == kode else "false",
           _e(label) + anak_pages.penanda_perlu(p.get("perlu_tinjauan", 0) if kode == anak_pages.TAB_DIAGNOSIS else 0))
        for kode, label in (("ringkasan", "Ringkasan"), ("profil", "Profil"), ("hadir", "Kehadiran"),
                            ("riwayat", "Riwayat belajar"), ("tugas", "Tugas & nilai"),
                            (anak_pages.TAB_DIAGNOSIS, anak_pages.LABEL_DIAGNOSIS))
    ))
    if tab == "ringkasan":
        konten = _tab_ringkasan_v2(p, laporan_aktif, tautan_ortu, token_serah)
    elif tab == "profil":
        konten = _tab_profil_v2(p)
    elif tab == "hadir":
        konten = _tab_hadir_v2(p)
    elif tab == "riwayat":
        konten = _tab_riwayat_v2(p)
    elif tab == anak_pages.TAB_DIAGNOSIS:
        konten = anak_pages.isi_tab_diagnosis(p["diagnosis"])
    else:
        konten = _tab_tugas_v2(p)
    isi = (
        S.kembali("/guru/murid", "Murid") + kepala + ubin + nav + konten
    )
    return S.halaman("/guru/murid", p["menu"], isi, judul=p["nama"], nama=p["nama_guru"],
                     wa=p.get("wa") or "", sub_profil="Guru matematika SD · 3–6")


def _url_minggu(tgl) -> str:
    """Tautan ke tampilan minggu yang memuat `tgl`; `tgl` divalidasi server (guru_panel_http)."""
    return "/guru/jadwal-mengajar?tampil=minggu&tgl=%s" % tgl.isoformat()


def _penanda_libur(tgl) -> str:
    """Penanda "Libur" untuk libur bertanggal tetap; sumber yang sama dengan pengaturan admin (cek ulang tetap tertera)."""
    import jadwal_libur as libur
    nama = libur.nama_libur(tgl.isoformat())
    if not nama:
        return ""
    return '<small class="%slibur" title="%s">Libur</small>' % (P, _e("%s · %s" % (nama, libur.COPY_LIBUR)))


def _bulan(data: Mapping) -> str:
    import calendar
    senin = data["senin"]
    tahun, bulan = data["tahun"], data["bulan"]
    cal = calendar.Calendar(firstweekday=0)
    per_hari = {}
    for s in data["sesi"]:
        per_hari.setdefault(s["wib"].date(), []).append(s)
    sel = []
    for tgl in cal.itermonthdates(tahun, bulan):
        kosong = tgl.month != bulan
        isi = ""
        for s in per_hari.get(tgl, ())[:3]:
            warna = T.TEKS_JUDUL if s.get("jenis") == "mini" else T.AKSEN_TEAL_TUA
            isi += ('<small style="color:%s">%s</small>' % (warna, _e(s["judul"].split(": ", 1)[-1])))
        cls = P + "kosong" if kosong else (P + "ini" if tgl == data.get("hari_ini") else "")
        sel.append('<a class="%s" href="%s"><b>%d</b>%s<span class="%stitik">%s</span></a>'
                   % (cls, _e(_url_minggu(tgl)), tgl.day, _penanda_libur(tgl), P, isi))
    kepala = "".join('<div class="%shd">%s</div>' % (P, h) for h in _HARI_PENDEK)
    return '<div class="%sbulan">%s%s</div>' % (P, kepala, "".join(sel))


# ─────────────────────────────────────────────────────────────────────
# Mini Class & detail kelompok (Fase 4)
# ─────────────────────────────────────────────────────────────────────

def _kursi(terisi: int, kuota: int) -> str:
    return "".join('<i%s></i>' % ("" if i < terisi else " class=\"kos\"") for i in range(min(max(kuota, 0), 12)))


def _sesi_aktif(sesi) -> list:
    return sorted((s for s in sesi or () if not s.get("dibatalkan") and s.get("mulai")), key=lambda s: s["mulai"])


def _pola_mingguan(sesi) -> str:
    """'Sel & Sab 09.00' (WIB) dari pertemuan yang tidak dibatalkan; '' bila belum ada pertemuan."""
    aktif = _sesi_aktif(sesi)
    if not aktif:
        return ""
    hari = sorted({_ke_wib(s["mulai"]).weekday() for s in aktif})
    jam_mulai = sorted({jam(s["mulai"]) for s in aktif})
    return "%s %s" % (" & ".join(_HARI_PENDEK[h] for h in hari), " / ".join(jam_mulai))


def _tanggal_mulai(sesi) -> str:
    """Tanggal pertemuan pertama, '21 Nov' (WIB); '–' bila belum ada."""
    aktif = _sesi_aktif(sesi)
    return tanggal_pendek(aktif[0]["mulai"]).split(", ", 1)[-1] if aktif else "–"


def mini_kelas(data: Mapping, ident) -> bytes:
    kartu = []
    for k in data["kelas"]:
        pola = _pola_mingguan(k.get("sesi")) or "Belum ada jadwal"
        kursi = _kursi(int(k["terisi"]), int(k["kuota"]))
        kartu.append(
            '<a class="%skel-k" href="/guru/kelas/%s"><div class="%satas"><h3>%s</h3>%s</div>'
            '<dl><dt>Jadwal</dt><dd>%s</dd><dt>Topik</dt><dd>%s</dd>'
            '<dt>Pertemuan</dt><dd>%d dari %d</dd><dt>Mulai</dt><dd>%s</dd></dl>'
            '<div class="%skursi">%s</div><span class="%ssub">Kursi %d dari %d anak</span></a>'
            % (P, _e(k["id"]), P, _e(k["nama"]),
               S.chip(k.get("status") or "Aktif", "hijau" if (k.get("status") or "Aktif") == "Aktif" else "netral"),
               _e(pola), _e(k.get("topik") or "Belum ada topik"),
               int(k.get("berjalan", 0)), int(k.get("total_sesi", 8)), _e(_tanggal_mulai(k.get("sesi"))), P, kursi, P,
               int(k["terisi"]), int(k["kuota"]))
        )
    isi = (
        S.judul("Mini Class", "Kelompok yang kamu ajar. Anggota kelompok diatur admin; progress dan nilai tetap disimpan per anak.")
        + ('<div class="%skartu-kel">%s</div>' % (P, "".join(kartu)) if kartu
           else S.kartu('<p class="%ssub">Belum ada kelas untuk Anda.</p>' % P))
    )
    return S.halaman("/guru/kelas", data["menu"], isi, judul="Mini Class", nama=data["nama_guru"],
                     wa=data.get("wa") or "", sub_profil="Guru matematika SD · 3–6")


def waktu_wib(baku: Optional[str]) -> str:
    if not baku:
        return "–"
    from pesanan_transfer_pages import waktu_wib as asli
    return asli(baku)


def _info_kel(data: Mapping) -> str:
    aktif = _sesi_aktif(data.get("sesi"))
    kuota = data.get("kuota")
    butir = [
        ("%d dari %d" % (int(data["terisi"]), int(kuota)) if kuota else str(int(data["terisi"])), "Anak"),
        ("%d dari %d" % (int(data.get("berjalan", 0)), int(data["total_sesi"])), "Pertemuan"),
        (data.get("topik") or "Belum ada topik", "Topik · Level"),
        (_tanggal_mulai(aktif), "Mulai"),
    ]
    return '<div class="%sinfo-kel">%s</div>' % (P, "".join(
        '<div><span>%s</span><b>%s</b></div>' % (_e(label), _e(angka)) for angka, label in butir))


def _tabel_anak_v2(data: Mapping) -> str:
    baris = []
    for b in data["baris"]:
        titik = "".join(
            '<i class="%s"></i>' % ("" if st == "hadir" else "a" if st in ("izin", "tidak_hadir") else "nanti")
            for st in (b.get("riwayat") or [])
        )
        persen = b.get("persen")
        baris.append(
            '<tr><td><span class="%skode">%s</span></td>'
            '<td><div class="%snm"><span class="%sav">%s</span><a class="%slnk-nama" '
            'href="/guru/murid/%s">%s</a></div></td>'
            '<td>Belum ada data</td><td>%s</td><td><span class="%shadir4">%s</span></td>'
            '<td>%s</td><td><div class="%smbar"><span><i style="width:%d%%"></i></span><b>%s</b></div></td>'
            '<td>%s%s</td></tr>'
            % (P, _e(b.get("kode") or "–"), P, P, S.inisial(b["nama"]), P,
               _e(b.get("order_id") or ""), _e(b["nama"]),
               S.chip("Aktif", "hijau"), P, titik,
               S.chip("%d dari %d" % (int(b["tugas_selesai"]), int(b["tugas_total"])),
                      "hijau" if b["tugas_selesai"] >= b["tugas_total"] else "amber"),
               P, int(persen or 0), _e(S.pct(persen)), _e(b.get("catatan") or "–"),
               (' ' + S.chip("Jauh di depan", "amber")) if b.get("jauh") else "")
        )
    return (
        '<div class="%stabel-wrap"><table class="%stb" style="min-width:900px"><thead><tr>'
        '<th>Kode</th><th>Anak</th><th>Kelas · Sekolah</th><th>Status</th><th>Hadir</th>'
        '<th>Tugas</th><th>Progress topik</th><th>Catatan</th></tr></thead><tbody>%s</tbody></table></div>'
        % (P, P, "".join(baris) or ('<tr><td colspan="8" class="%ssub">Belum ada anak di kelas ini.</td></tr>' % P))
    )


def _daftar_pertemuan(data: Mapping) -> str:
    butir = []
    for s in data["sesi"]:
        if s["dibatalkan"]:
            continue
        label = "Pertemuan %d · %s" % (int(s["ke"]), _e(waktu_wib(s["mulai"])))
        aksi = ('<a class="%slnk" href="%s">Isi laporan</a>' % (P, _e(s["href"]))) if s.get("href") else ""
        butir.append('<li class="%stanpa-av"><div><strong>%s</strong><small>%s</small></div>%s</li>'
                     % (P, label, "Sudah dikirim" if s["tercatat"] else "Belum dikirim", aksi))
    return S.kartu('<h3>Daftar pertemuan</h3><ul class="%santre">%s</ul>'
                   % (P, "".join(butir) or '<li>Belum ada pertemuan.</li>'))


def kelompok_detail(data: Mapping, ident) -> bytes:
    aksi = []
    if data.get("masuk"):
        aksi.append('<a class="%st %st-amber" href="%s" target="_blank" rel="noopener noreferrer">%sMasuk kelas</a>'
                    % (P, P, _e(data["masuk"]), _ikon("video", P + "ik-tombol")))
    elif data.get("buka_pada"):
        aksi.append('<span class="%ssub">Masuk kelas mulai %s</span>' % (P, _e(waktu_wib(data["buka_pada"]))))
    if data.get("catat_href"):
        aksi.append('<a class="%st %st-garis" href="%s">Isi laporan kelompok</a>'
                    % (P, P, _e(data["catat_href"])))
    if data.get("beri_tugas_href"):
        aksi.append('<a class="%st %st-garis" href="%s">Beri tugas</a>'
                    % (P, P, _e(data["beri_tugas_href"])))
    kepala = (
        '<section class="%sk"><div class="%skepala-m %stanpa-av"><div><h2>%s %s</h2>'
        '<p class="%ssub">Mini Class · %s · %d anak</p></div><div class="%saksi">%s</div></div></section>'
        % (P, P, P, _e(data["nama"]), S.chip("Aktif", "hijau"), P,
           _e(_pola_mingguan(data.get("sesi")) or "Belum ada jadwal"), int(data["terisi"]), P, "".join(aksi))
    )
    if data.get("form_html"):
        form = S.kartu('<h3>Laporan sesi kelompok</h3><p class="%ssub">Laporan pertemuan yang paling perlu dicatat.</p>'
                       '<div class="%sform-sesi">%s</div>' % (P, P, data["form_html"]))
    else:
        form = S.kartu('<h3>Laporan sesi kelompok</h3><p class="%ssub">Semua laporan sudah dikirim.</p>' % P)
    saran = data.get("usul_html") or ""
    target = S.kartu('<h3>Target kelompok</h3><p class="%ssub">%s</p>'
                     % (P, _e(data.get("topik") or "Belum ada target tertulis")))
    anak = S.kartu('<h3>Anak di kelompok ini</h3>' + _tabel_anak_v2(data)
                   + '<p class="%ssub">Keluar-masuk anggota diatur admin.</p>' % P)
    isi = (
        S.kembali("/guru/kelas", "Mini Class") + kepala + _info_kel(data) + target + anak
        + ('<div class="%sgrid2"><div class="%skolom">%s</div><div class="%skolom">%s</div></div>'
           % (P, P, form, P, saran) if saran else form)
        + _daftar_pertemuan(data)
    )
    return S.halaman("/guru/kelas", data["menu"], isi, judul=data["nama"], nama=data["nama_guru"],
                     wa=data.get("wa") or "", sub_profil="Guru matematika SD · 3–6")


# ─────────────────────────────────────────────────────────────────────
# Laporan sesi, Honor, Ketersediaan (Fase 6)
# ─────────────────────────────────────────────────────────────────────

def _isi_info_pengganti(info_pg: Mapping) -> str:
    """K5 untuk guru pengganti, sejajar v1 `guru_pertemuan_pages._kartu_info_pengganti`: target, catatan persiapan guru
    utama, dan materi lemah anak; setelah laporan sesi terkirim hanya pemberitahuan bahwa akses berakhir."""
    if info_pg.get("terkirim"):
        return '<p class="%ssub">Akses persiapan berakhir setelah laporan sesi dikirim.</p>' % P
    anak_li = "".join('<li><strong>%s</strong>: %s</li>'
                      % (_e(a["nama"]), _e(", ".join(a.get("lemah") or []) or "Belum ada catatan materi lemah"))
                      for a in info_pg.get("anak") or ())
    catatan = ('<p><strong>Catatan persiapan guru utama:</strong> %s</p>' % _e(info_pg["catatan_persiapan"])
               if info_pg.get("catatan_persiapan") else "")
    return 'Target: %s%s<ul>%s</ul>' % (_e(info_pg.get("target") or "–"), catatan, anak_li)


def _laporan_belum(belum: Sequence[Mapping]) -> str:
    """Kartu samping: laporan sesi lain yang masih tertunda, masing-masing menaut ke halaman isiannya."""
    butir = "".join(
        '<li><span class="%sav">%s</span><div><a class="%slnk-nama" href="%s">%s</a><small>%s</small></div></li>'
        % (P, S.inisial(b["nama"]), P, _e(b["href"]), _e(b["nama"]), _e(b["meta"]))
        for b in belum
    ) or '<li><p class="%ssub">Semua laporan sudah dikirim.</p></li>' % P
    return S.kartu('<h3>Laporan yang belum dikirim</h3><ul class="%santre">%s</ul>' % (P, butir))


def _laporan_baca_saja(tampilan: Mapping) -> str:
    """Pertemuan yang belum mulai, dibatalkan, tanpa anak, atau lewat batas isi: alasan dan keadaan terakhir, tanpa form."""
    import guru_pertemuan_pages as pert
    anak = "".join(pert._baris_baca_saja(a) for a in tampilan["anggota"])
    return S.kartu(
        '<h3>Hanya dibaca</h3><p>%s</p><p class="%ssub">Topik: %s</p>%s'
        % (_e(tampilan["keterangan"]), P, _e(pert._label_topik(tampilan)), ("<ul>%s</ul>" % anak) if anak else ""))


def _laporan_isian(tampilan: Mapping, kartu_pengganti: str) -> str:
    import guru_pertemuan_pages as pert
    catatan = tampilan["catatan"]
    terkirim = catatan["status"] == "terkirim"
    if not tampilan.get("edit") and (terkirim or (catatan["status"] == "draf" and tampilan.get("pesan"))):
        aksi = "Edit laporan" if terkirim else "Lanjutkan mengisi"
        status = "Ringkasan laporan" if tampilan.get("pesan") else pert.COPY_STATUS[catatan["status"]]
        waktu = waktu_wib(catatan.get("dibuat"))
        tugas = tampilan.get("tugas")
        info = pert._bagian_tugas(tugas) if tugas and not tugas["bisa_pilih"] else ""
        anak = "".join(pert._baris_baca_saja(a) for a in tampilan["anggota"])
        return (S.kartu(
            f'<h3>{_e(status)}</h3><p>{_e(waktu)}</p>'
            f'<p>Topik utama · {_e(pert._label_topik(tampilan))}</p><ul>{anak}</ul>'
            + pert.isi_pratinjau(tampilan, ringkasan=True) + info
            + S.tombol(aksi, tampilan["aksi_form"] + "?edit=1"))
            + kartu_pengganti + _laporan_belum(tampilan.get("belum_diisi") or ()))
    return (
        '<div class="%sgrid2"><div class="%skolom">' % (P, P)
        + S.kartu('<h3>Isi laporan</h3><div class="%sform-sesi">%s</div>' % (P, pert._form(tampilan, v2=True)))
        + '</div><div class="%skolom">' % P
        + kartu_pengganti
        + _laporan_belum(tampilan.get("belum_diisi") or ())
        + S.kartu('<h3>%s</h3><div class="%spratinjau-ortu">%s</div>' % (pert.COPY_PRATINJAU_JUDUL, P, pert.isi_pratinjau(tampilan)))
        + '</div></div>'
    )


def laporan(tampilan: Mapping, ident, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    """Form bila `aksi_form` ada; selain itu halaman baca-saja tanpa form dan tanpa token (sama dengan v1)."""
    jenis = "Mini Class" if tampilan.get("jenis") == "kelompok" else "Private"
    meta = "Pertemuan %d · %s · %s · %s" % (
        int(tampilan["ke"]), _e(waktu_wib(tampilan["mulai"])), jenis, "paket")
    info_pg = tampilan.get("info_pengganti")
    kartu_pengganti = (S.kartu('<h3>Info terbatas pengganti</h3>%s' % _isi_info_pengganti(info_pg)) if info_pg else "")
    isi = (
        S.kembali("/guru/jadwal-mengajar", "Jadwal Mengajar")
        + S.judul("Laporan sesi · %s" % tampilan["judul"], meta)
        + S.kabar(tampilan.get("pesan") or "")
        + (_laporan_isian(tampilan, kartu_pengganti) if tampilan["aksi_form"] is not None
           else kartu_pengganti + _laporan_baca_saja(tampilan))
    )
    return S.halaman("/guru/jadwal-mengajar", menu, isi, judul="Laporan sesi · %s" % tampilan["judul"],
                     nama=nama_guru, wa=wa, sub_profil="Guru matematika SD · 3–6")


def honor(data: Mapping, riwayat: Sequence[Mapping], *, menu: list, nama_guru: str, wa: str = "",
          aturan_honor: Optional[Mapping] = None, periode_kini: str = "", mini_izin_dihitung: bool = False) -> bytes:
    import guru_honor_teks
    def rp(n) -> str:
        return "Rp" + f"{int(n):,}".replace(",", ".")
    kartu = [
        (rp(data["total_rupiah"]), "honor sampai hari ini · tanggal bayar %d" % int(data["tanggal_bayar"]), "utama"),
        (str(int(data["jumlah_sesi"])), "sesi terhitung", ""),
        (("%s %s" % (data.get("rekening_bank") or "Rekening", data["rekening_samar"])
          if data.get("rekening_samar") else "Rekening belum diisi — hubungi admin"),
         "rekening tujuan — ubah lewat admin", ""),
        ("Sudah dibayar" if data["status"] == "dibayar" else "Dihitung", "pembayaran honor", ""),
    ]
    ringkas = '<div class="%sring-h">%s</div>' % (P, "".join(
        '<div%s><b>%s</b><span>%s</span></div>' % ((' class="utama"' if utama else ""), _e(angka), _e(label))
        for angka, label, utama in kartu))
    aturan = guru_honor_teks.daftar_aturan_html(aturan_honor, P, mini_izin_dihitung)
    baris_rincian = tuple(data.get("rincian") or ())
    rincian = "".join(
        '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>Terkirim</td>'
        '<td class="%sangka-r"><b>%s</b></td></tr>'
        % (_e(_waktu_honor(r["waktu"])), _e("%s · Pertemuan %d" % (r["label"], int(r["ke"]))),
           "Pengganti" if r.get("pengganti") else "Utama", _e(_kehadiran_honor(r)), P, _e(rp(r["nominal"])))
        for r in baris_rincian
    ) or ('<tr><td colspan="6" class="%ssub">Belum ada sesi dengan kehadiran dan laporan terkirim pada periode ini.</td></tr>' % P)
    tabel = S.kartu('<h3>Sesi bulan ini</h3><div class="%stabel-wrap"><table class="%stb"><thead><tr>'
                    '<th>Tanggal</th><th>Kelas</th><th>Peran</th><th>Kehadiran</th><th>Laporan</th><th>Honor</th></tr></thead>'
                    '<tbody>%s</tbody></table></div>%s' % (P, P, rincian, _keterangan_persen(baris_rincian)))
    riwayat_isi = "".join(
        '<li><strong>%s</strong><small>%d sesi · %s · %s</small></li>'
        % (_e(b["periode"]), int(b["jumlah_sesi"]), _e(rp(b["total_rupiah"])),
           "Dibayar" if b["status"] == "dibayar" else "Berjalan")
        for b in riwayat
    ) or '<li><p class="%ssub">Belum ada riwayat pembayaran.</p></li>' % P
    isi = (
        S.judul("Riwayat & Honor", guru_honor_teks.SUBJUDUL)
        + guru_honor_teks.chip_bulan(data["periode"], periode_kini or data["periode"], "/guru/honor", P)
        + ringkas
        + '<div class="%sgrid2"><div class="%skolom">'
        % (P, P)
        + S.kartu('<h3>Cara honor dihitung</h3>' + aturan)
        + S.kartu('<h3>Rincian perhitungan</h3><div class="%srumus"><span>Total sesi terhitung</span><b>%d</b>'
                  '<span>Honor periode ini</span><b>%s</b><span class="%stot">Total</span><b class="%stot">%s</b></div>'
                  % (P, int(data["jumlah_sesi"]), _e(rp(data["total_rupiah"])), P, P, _e(rp(data["total_rupiah"]))))
        + '</div><div class="%skolom">' % P
        + S.kartu('<h3>Pembayaran honor</h3><p><strong>%s %s</strong></p><p class="%ssub">%s</p>%s'
                  % (_e(guru_honor_teks.nama_bulan(data["periode"])), _e(data["periode"].split("-")[0]), P,
                     "Dihitung sampai akhir bulan, dibayar tanggal %d bulan berikutnya" % int(data["tanggal_bayar"])
                     if data["status"] != "dibayar" else "Sudah ditransfer",
                     S.chip("Berjalan" if data["status"] != "dibayar" else "Dibayar",
                            "amber" if data["status"] != "dibayar" else "hijau")))
        + S.kartu('<h3>Riwayat pembayaran</h3><ul class="%sriw">%s</ul>' % (P, riwayat_isi))
        + '</div></div>'
        + tabel
    )
    return S.halaman("/guru/honor", menu, isi, judul="Riwayat & Honor", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6")


def _waktu_honor(teks: str) -> str:
    """'2026-11-21 09:00 WIB' (guru_honor_hitung) -> 'Sab 21 Nov · 09.00'; teks lain apa adanya."""
    from datetime import datetime
    try:
        w = datetime.strptime(str(teks)[:16], "%Y-%m-%d %H:%M")
    except ValueError:
        return str(teks)
    return "%s %d %s · %s" % (_HARI_PENDEK[w.weekday()], w.day, _BULAN_PENDEK[w.month - 1], w.strftime("%H.%M"))


def _kehadiran_honor(r: Mapping) -> str:
    """Kolom Kehadiran tabel honor (mockup): Mini = "N anak hadir", Private = "Hadir"."""
    if r.get("jenis") == "Mini Class":
        teks = "%d anak hadir" % int(r.get("hadir_count") or 0)
        izin = int(r.get("izin_dihitung") or 0)
        return teks + (", %d izin dihitung" % izin if izin else "")
    return "Hadir"


def _keterangan_persen(rincian) -> str:
    """Persentase honor dipindah dari kolom ke keterangan kecil di bawah tabel (per jenis kelas, urutan tetap)."""
    persen = {}
    for r in rincian:
        persen.setdefault(r.get("jenis") or "Private", set()).add(int(r["persen"]))
    if not persen:
        return ""
    teks = "; ".join("%s %s" % (jenis, "/".join("%d%%" % p for p in sorted(nilai)))
                     for jenis, nilai in sorted(persen.items()))
    return '<p class="%ssub">Persentase honor yang dipakai: %s dari tarif per sesi.</p>' % (P, _e(teks))


def ketersediaan(tampilan: Mapping, bagian: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    """`bagian` = HTML kartu v2 dari `guru_ketersediaan_v2` (pekan, izin, pengajuan); markup v1 tidak dipakai di sini."""
    import guru_ketersediaan_v2 as kv2
    isi = kv2.isi_layar(tampilan, bagian)
    return S.halaman("/guru/jadwal-tetap", menu, isi, judul="Ketersediaan", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6")


# ─────────────────────────────────────────────────────────────────────
# Tugas & Penilaian (Fase 5)
# ─────────────────────────────────────────────────────────────────────

def _chip_kesulitan(t: Mapping) -> str:
    """Chip label relatif kesulitan tugas; kosong bila tidak ada label (level sesi tidak terbaca)."""
    label = t.get("kesulitan")
    return (" " + S.chip(label, "netral")) if label else ""


# Kolom tab Semua tugas (mockup): kolom terakhir tanpa judul = aksi Periksa/Lihat.
_KOLOM_SEMUA_TUGAS = ("Tugas", "Untuk", "Dikirim", "Tenggat", "Status", "Nilai", "")
# Status yang sudah dikumpulkan anak: bisa dibuka di layar periksa (kepemilikan dicek ulang di /guru/periksa/<sesi>).
_AKSI_PERIKSA = {"dikumpulkan": ("Periksa", "teal"), "dinilai": ("Lihat", "garis")}


ID_PETA_DRAF = "draf-tugas-peta"
ID_BARIS_DRAF = "draf-tugas-baris"
HREF_LANJUTKAN_DRAF = "/guru/tugas-penilaian?tab=buat&draf=1"


def _escape_json_html(teks: str) -> str:
    """Ganti "<", ">", "&" dengan escape JSON (backslash-u-XXXX) agar tidak ada "</script" mentah di blok."""
    return "".join("%cu%04x" % (chr(92), ord(c)) if c in "<>&" else c for c in teks)


def _blok_draf(peta: Mapping) -> str:
    """Peta label milik guru (JSON, non-eksekusi) dan <template> baris draf; skrip Draf mengisinya di klien."""
    teks = json.dumps(peta, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    kelas = ("", "", "", "", "", ' class="%sangka-r"' % P, "")
    sel = ("", "", "–", "", S.chip("", "netral"), "–", S.tombol("Lanjutkan", HREF_LANJUTKAN_DRAF, kecil=True))
    baris = "<tr>%s</tr>" % "".join("<td%s>%s</td>" % (k, s) for k, s in zip(kelas, sel))
    return ('<script type="application/json" id="%s">%s</script>'
            '<template id="%s">%s</template>' % (ID_PETA_DRAF, _escape_json_html(teks), ID_BARIS_DRAF, baris))


def _tenggat_singkat(tenggat) -> str:
    """Tanggal tenggat pendek ('1 Des'); tanda pisah bila tugas tanpa tenggat."""
    return _e(_tanggal_singkat(tenggat)) if tenggat and tenggat != "–" else "–"


def _aksi_semua_tugas(t: Mapping) -> str:
    aksi = _AKSI_PERIKSA.get(t["status"])
    if aksi is None:
        return ""
    return S.tombol(aksi[0], "/guru/periksa/%d" % int(t["sesi_id"]), gaya=aksi[1], kecil=True)


def _baris_semua_tugas(t: Mapping, label_status: Mapping[str, str]) -> str:
    sel = (
        _e(t["topik"]) + _chip_kesulitan(t),
        '<div class="%snm"><span class="%sav">%s</span>%s</div>' % (P, P, S.inisial(t["nama"]), _e(t["nama"])),
        _e(_pendek(t["dikirim"])) if t.get("dikirim") else "–",
        _tenggat_singkat(t.get("tenggat")),
        S.chip(label_status[t["status"]], "hijau" if t["selesai"] else "netral"),
        _e(("%d/%d" % (int(t["benar"]), int(t["total"]))) if t["selesai"] else "–"),
        _aksi_semua_tugas(t),
    )
    kelas = ("", "", "", "", "", ' class="%sangka-r"' % P, "")
    return "<tr>%s</tr>" % "".join("<td%s>%s</td>" % (k, s) for k, s in zip(kelas, sel))


def tugas(data: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    import guru_tugas_penilaian_http as tp
    semua = list(data["semua"])
    tab = data["tab"]
    antre = data.get("antre") or []
    perlu = [t for t in semua if not t["selesai"]]
    nav = "".join(
        '<a class="%stab-item" href="/guru/tugas-penilaian?tab=%s" aria-current="%s">%s%s</a>'
        % (P, kode, "page" if tab == kode else "false", _e(label),
           (' <span class="%sbadge">%d</span>' % (P, len(antre))) if kode == "perlu" and antre else "")
        for kode, label in (("perlu", "Perlu diperiksa"), ("semua", "Semua tugas"), ("buat", "Buat tugas"))
    )
    isi = (
        S.judul("Tugas & Penilaian",
                "Soal diambil dari bank soal Jagomat sesuai topik dan kompetensi. Benar dan salah dinilai otomatis; "
                "kamu memeriksa coretan dan memberi catatan.")
        + '<nav class="%stab-bar" aria-label="Tab Tugas &amp; Penilaian">%s</nav>' % (P, nav)
        + (('<div class="%sk"><p class="%ssub" role="status">%s</p></div>' % (P, P, _e(data["pesan"])))
           if data.get("pesan") else "")
    )
    if tab == "perlu":
        baris = "".join(
            '<li><span class="%sav">%s</span><div><strong>%s</strong><small>%s · Pertemuan %s · %d/%d benar%s</small>'
            '</div>%s</li>'
            % (P, S.inisial(a["nama"]), _e(a["nama"]), _e(a["jenis"]), _e(a["pertemuan_ke"]),
               int(a["benar"]), int(a["total"]),
               " · ada coretan" if a.get("ada_coretan") else "",
               S.tombol("Periksa", "/guru/periksa/%d" % int(a["sesi_id"]), gaya="teal" if i == 0 else "garis", kecil=True))
            for i, a in enumerate(antre)
        ) or '<li><p class="%ssub">Belum ada tugas yang selesai dan menunggu diperiksa.</p></li>' % P
        belum = "".join(
            '<li class="%stanpa-av"><div><strong>%s</strong><small>%s · Tenggat %s</small></div>%s</li>'
            % (P, _e(b["nama"]), _e(b["topik"]) + _chip_kesulitan(b), _tenggat_singkat(b.get("tenggat")),
               S.chip(tp.LABEL_STATUS_TUGAS[b["status"]],
                      "koral" if b["status"] == "terlambat" else "biru"))
            for b in perlu
        ) or '<li><p class="%ssub">Semua tugas sudah dikumpulkan.</p></li>' % P
        isi += (
            '<div class="%sgrid2"><div>%s</div><div>%s</div></div>'
            % (P, S.kartu('<h3>Antrean periksa %s</h3><ul class="%santre">%s</ul>'
                          % (S.chip(str(len(antre)), "koral"), P, baris)),
               S.kartu('<h3>Belum mengumpulkan</h3><ul class="%santre">%s</ul>'
                       '<p class="%sbantu">Pengingat ke anak dan orang tua masuk antrean WA admin; '
                       'dikirim sehari sebelum tenggat.</p>' % (P, belum, P)))
        )
    elif tab == "semua":
        saring = data["saring"]
        chips = "".join(
            '<a class="%sfchip" href="/guru/tugas-penilaian?tab=semua&amp;status=%s" aria-pressed="%s">%s</a>'
            % (P, _e(k), "true" if saring == k else "false", _e(label))
            for k, label in (("semua", "Semua"), ("draf", "Draf"), ("dikirim", "Dikirim"), ("dikerjakan", "Sedang dikerjakan"),
                             ("dikumpulkan", "Dikumpulkan"), ("dinilai", "Sudah dinilai"), ("terlambat", "Terlambat"))
        )
        tersaring = [t for t in semua if saring == "semua" or t["status"] == saring]
        baris = "".join(_baris_semua_tugas(t, tp.LABEL_STATUS_TUGAS) for t in tersaring) or (
            '<tr data-tanpa-tugas><td colspan="%d" class="%ssub">Belum ada tugas.</td></tr>' % (len(_KOLOM_SEMUA_TUGAS), P))
        kepala = "".join("<th>%s</th>" % _e(k) for k in _KOLOM_SEMUA_TUGAS)
        isi += ('<div class="%salat">%s</div><div class="%sk"><div class="%stabel-wrap">'
                '<table class="%stb %stugas-hp" data-draf-akun="%s"><thead><tr>%s</tr></thead>'
                '<tbody>%s</tbody></table></div></div>%s'
                % (P, chips, P, P, P, P, _e(data.get("draf_akun", "")), kepala, baris,
                   _blok_draf(data.get("draf_peta") or {})))
    else:
        isi += S.kartu(data.get("form_html") or '<p class="%ssub">Form buat tugas tidak tersedia.</p>' % P)
    return S.halaman("/guru/tugas-penilaian", menu, isi, judul="Tugas & Penilaian",
                     nama=nama_guru, wa=wa, sub_profil="Guru matematika SD · 3–6")


# ─────────────────────────────────────────────────────────────────────
# Periksa tugas (Fase 5, K2/K3)
# ───────────────────────────────────────────────────────<arg_value:6124c78e>

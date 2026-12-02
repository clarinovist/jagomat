"""Renderer v2 halaman Periksa tugas (K2/K3). Murni tampilan; POST tetap di `guru_periksa_http`."""
from __future__ import annotations

import html
from typing import Mapping

import guru_v2_shell as S
from guru_panel_pages import jam
from pesanan_transfer_pages import waktu_wib

P = S.P


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def periksa(tampilan: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    nama = tampilan["nama"]
    tinjauan = tampilan.get("tinjauan") or {}
    lampiran = tampilan.get("lampiran") or {}
    coretan = lampiran.get("coretan") or {}
    dari_server = tampilan.get("soal_lengkap") or []
    ditandai = {int(n) for n, v in tinjauan.items() if v.get("bahas")}
    tampil = [s for s in dari_server if (not s["benar"]) or s["nomor"] in ditandai or s["nomor"] in coretan]
    tersembunyi_soal = [s for s in dari_server if s not in tampil]
    ringkas = ("Soal %s benar, tanpa coretan." % ", ".join(str(s["nomor"]) for s in tersembunyi_soal)) \
        if tersembunyi_soal else ""
    kartu = []
    for s in tampil:
        n = int(s["nomor"])
        t = tinjauan.get(n, {})
        cek = ' checked' if t.get("bahas") else ""
        gambar = ('<figure class="%scoretan kertas"><span>✎</span><small>Papan coret</small></figure>' % P) \
            if n in coretan else ('<div class="%scoretan kosong">Tanpa coretan</div>' % P)
        kartu.append(
            '<article class="%ssoal%s"><span class="%sno-s">%d</span><div>'
            '<p class="%stanya">%s</p><div class="%sjwb">Jawaban %s <code>%s</code>%s%s</div>'
            '<label class="%scek-bahas"><input type="checkbox" name="bahas_%d" value="1"%s> Bahas di kelas</label>'
            '<textarea class="%skom" name="komentar_%d" rows="2" maxlength="500" '
            'aria-label="Komentar untuk soal %d">%s</textarea></div>%s</article>'
            % (P, "" if s["benar"] else " salah", P, n, P, _e(s["tanya"]), P, _e(nama), _e(s["jawaban"] or "–"),
               S.chip("Benar" if s["benar"] else "Salah", "hijau" if s["benar"] else "koral"),
               ("" if s["benar"] else " " + S.chip("Kunci " + s["kunci"], "netral")),
               P, n, cek, P, n, n, _e(t.get("komentar") or ""), gambar)
        )
    tersembunyi = "".join(
        '<input type="hidden" name="komentar_%d" value="%s">'
        % (int(s["nomor"]), _e((tinjauan.get(int(s["nomor"])) or {}).get("komentar") or ""))
        for s in tersembunyi_soal
    )
    aktif = tampilan.get("token") is not None
    form = (
        '<form method="post" action="%s">%s%s%s'
        '<div class="%sbaris-aksi"><button class="%st %st-garis" type="submit" name="aksi" value="simpan">Simpan tanda</button>'
        '<button class="%st %st-koral" type="submit" name="aksi" value="selesai">Selesai diperiksa</button></div></form>'
        % (_e(tampilan["aksi_form"]),
           ('<input type="hidden" name="token" value="%s">' % _e(tampilan["token"])) if aktif else "",
           "".join(kartu), tersembunyi, P, P, P, P, P)
    ) if aktif else ("".join(kartu) + tersembunyi)
    antre = "".join(
        '<li%s><span class="%sav">%s</span><div><strong>%s</strong><small>%s · pertemuan %s · %d/%d</small></div>%s</li>'
        % (' class="aktif"' if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "", P, S.inisial(a["nama"]),
           _e(a["nama"]), _e(a["jenis"]), _e(a["pertemuan_ke"]), int(a["benar"]), int(a["total"]),
           S.chip("Dibuka" if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "Menunggu",
                  "teal" if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "netral"))
        for a in (tampilan.get("antrean") or ())
    )
    nomor_dibahas = ", ".join(str(s["nomor"]) for s in tampil)
    akibat = (
        '<h3>Setelah selesai diperiksa</h3>'
        '<p class="%ssub"><b>Akun %s</b><br>Soal %s ditandai “dibahas Kak %s” beserta komentarmu.</p>'
        '<p class="%ssub"><b>Halaman orang tua</b><br>Kartu Tugas %s: pertemuan %s.</p>'
        '<p class="%ssub"><b>Laporan sesi berikutnya</b><br>Soal %s masuk materi yang dibahas.</p>'
        % (P, _e(nama), _e(nomor_dibahas), _e(nama_guru),
           P, _e(nama), _e(tampilan.get("pertemuan_ke") or "–"), P, _e(nomor_dibahas))
    )
    isi = (
        S.kembali("/guru/tugas-penilaian", "Tugas & Penilaian")
        + S.judul("Periksa tugas · %s" % nama,
                  "Tugas pertemuan %s · %s · dikumpulkan %s" % (
                      _e(tampilan.get("pertemuan_ke") or "–"), _e(tampilan.get("jenis") or "Private"),
                      _e(waktu_wib(tampilan["mulai"]) if tampilan.get("mulai") else "–")))
        + '<div class="%sk"><div class="%sring-periksa"><strong class="%sskor-b">%d/%d</strong>'
        '<p class="%ssub">Benar dan salah dinilai otomatis. Kamu cukup melihat coretan, menandai soal yang perlu '
        'dibahas di kelas, dan menulis komentar bila perlu.</p></div></div>'
        % (P, P, P, int(tampilan["benar"]), int(tampilan["total"]), P)
        + '<div class="%sgrid2"><div class="%skolom"><div class="%ssoal-list">%s</div>'
        % (P, P, P, form)
        + (('<p class="%ssub">%s</p>' % (P, _e(ringkas))) if ringkas else "")
        + '</div><div class="%skolom">' % P
        + S.kartu('<h3>Antrean periksa %s</h3><ul class="%santre">%s</ul>'
                  % (S.chip(str(len(tampilan.get("antrean") or ())), "koral"), P,
                     antre or '<li>Belum ada antrean.</li>'))
        + S.kartu(akibat)
        + '</div></div>'
    )
    return S.halaman("/guru/tugas-penilaian", menu, isi, judul="Periksa tugas · %s" % nama,
                     nama=nama_guru, wa=wa, sub_profil="Guru matematika SD · 3–6")

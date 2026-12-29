"""Renderer v2 halaman Periksa tugas (K2/K3). Murni tampilan; POST tetap di `guru_periksa_http`."""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import guru_diagnosis_pages as diagnosis
import guru_v2_shell as S
from guru_periksa_pages import COPY_BELUM_SELESAI, COPY_SUDAH_DIPERIKSA, RUTE_PERIKSA

P = S.P
JENIS_PRIVATE = "Private"
COPY_SIMPAN_PERUBAHAN = "Simpan perubahan"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _dikumpulkan(selesai) -> str:
    """'dikumpulkan Rabu, 9 Des 19.40'. `sesi.selesai` sudah tercatat dalam WIB, jadi jamnya tidak digeser lagi."""
    if not selesai:
        return "belum dikumpulkan"
    return ("dikumpulkan %s %s" % (diagnosis._tanggal_hari(selesai), diagnosis._jam_mulai(selesai))).strip()


def _gambar(sesi_id: int, lampiran_id: int, label: str, alt: str) -> str:
    """Coretan atau foto asli anak lewat rute periksa berkunci; ketuk = gambar penuh di tab baru."""
    alamat = "%s/%d/lampiran/%d" % (RUTE_PERIKSA, sesi_id, int(lampiran_id))
    return (
        '<figure class="%scoretan kertas"><a href="%s" target="_blank" rel="noopener noreferrer">'
        '<img src="%s" alt="%s" loading="lazy"></a><small>%s</small></figure>'
        % (P, alamat, alamat, _e(alt), _e(label)))


def _kartu_soal(s: Mapping, tampilan: Mapping, tinjauan: Mapping, coretan: Mapping) -> str:
    n = int(s["nomor"])
    t = tinjauan.get(n, {})
    gambar = (_gambar(int(tampilan["sesi_id"]), coretan[n], "Papan coret", "Coretan soal %d" % n) if n in coretan
              else '<div class="%scoretan kosong">Tanpa coretan</div>' % P)
    return (
        '<article class="%ssoal%s"><span class="%sno-s">%d</span><div>'
        '<p class="%stanya">%s</p><div class="%sjwb">Jawaban %s <code>%s</code>%s%s</div>'
        '<label class="%scek-bahas"><input type="checkbox" name="bahas_%d" value="1"%s> Bahas di kelas</label>'
        '<textarea class="%skom" name="komentar_%d" rows="2" maxlength="500" '
        'aria-label="Komentar untuk soal %d">%s</textarea></div>%s</article>'
        % (P, "" if s["benar"] else " salah", P, n, P, _e(s["tanya"]), P, _e(tampilan["nama"]), _e(s["jawaban"] or "–"),
           S.chip("Benar" if s["benar"] else "Salah", "hijau" if s["benar"] else "koral"),
           ("" if s["benar"] else " " + S.chip("Kunci " + s["kunci"], "netral")),
           P, n, " checked" if t.get("bahas") else "", P, n, n, _e(t.get("komentar") or ""), gambar))


def _komentar_tersembunyi(soal: Sequence[Mapping], tinjauan: Mapping) -> str:
    """Soal benar tanpa coretan tidak ditampilkan, tetapi komentarnya tetap ikut form supaya tidak terhapus."""
    return "".join(
        '<input type="hidden" name="komentar_%d" value="%s">'
        % (int(s["nomor"]), _e((tinjauan.get(int(s["nomor"])) or {}).get("komentar") or ""))
        for s in soal)


def _tombol_form(sudah_diperiksa: bool) -> str:
    """Sesudah ditandai selesai, tombol selesai diganti status; tanda dan komentar masih bisa diperbaiki."""
    if sudah_diperiksa:
        return ('<div class="%sbaris-aksi">%s<button class="%st %st-garis" type="submit" name="aksi" value="simpan">%s</button></div>'
                % (P, S.chip(COPY_SUDAH_DIPERIKSA, "hijau"), P, P, _e(COPY_SIMPAN_PERUBAHAN)))
    return ('<div class="%sbaris-aksi"><button class="%st %st-garis" type="submit" name="aksi" value="simpan">Simpan tanda</button>'
            '<button class="%st %st-koral" type="submit" name="aksi" value="selesai">Selesai diperiksa</button></div>'
            % (P, P, P, P, P))


def _form(tampilan: Mapping, isi_soal: str) -> str:
    if tampilan.get("token") is None:
        return isi_soal
    return (
        '<form method="post" action="%s"><input type="hidden" name="token" value="%s">%s%s</form>'
        % (_e(tampilan["aksi_form"]), _e(tampilan["token"]), isi_soal, _tombol_form(bool(tampilan.get("sudah_diperiksa")))))


def _foto_kertas(tampilan: Mapping) -> str:
    """Foto kertas berlaku untuk satu tugas, bukan per soal, jadi tampil di kartu sendiri di bawah daftar soal."""
    foto = (tampilan.get("lampiran") or {}).get("foto") or ()
    if not foto:
        return ""
    sesi_id = int(tampilan["sesi_id"])
    return S.kartu('<h3>Foto kertas</h3><div class="%sfoto-kertas">%s</div>' % (P, "".join(
        _gambar(sesi_id, lid, "Foto kertas", "Foto kertas %d" % i) for i, lid in enumerate(foto, 1))))


def _kartu_antrean(tampilan: Mapping) -> str:
    antrean = tampilan.get("antrean") or ()
    baris = "".join(
        '<li%s><span class="%sav">%s</span><div><strong>%s</strong><small>%s · pertemuan %s · %d/%d</small></div>%s</li>'
        % (' class="aktif"' if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "", P, S.inisial(a["nama"]),
           _e(a["nama"]), _e(a["jenis"]), _e(a["pertemuan_ke"]), int(a["benar"]), int(a["total"]),
           S.chip("Dibuka" if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "Menunggu",
                  "teal" if int(a["sesi_id"]) == int(tampilan["sesi_id"]) else "netral"))
        for a in antrean)
    return S.kartu('<h3>Antrean periksa %s</h3><ul class="%santre">%s</ul>'
                   % (S.chip(str(len(antrean)), "koral"), P, baris or '<li>Belum ada antrean.</li>'))


def _kartu_akibat(tampilan: Mapping, ditandai: Sequence[int], nama_guru: str) -> str:
    """Hanya soal bertanda "Bahas di kelas" yang sampai ke anak; tanpa tanda, kalimatnya umum.

    Laporan sesi hanya terisi otomatis untuk Private: materi Mini Class tampil ke semua orang tua kelompok.
    """
    soal = "Soal %s" % ", ".join(str(n) for n in ditandai) if ditandai else "Soal yang kamu centang"
    nama = tampilan["nama"]
    laporan = ('<p class="%ssub"><b>Laporan sesi berikutnya</b><br>%s masuk materi yang dibahas.</p>' % (P, soal)
               if tampilan.get("jenis") == JENIS_PRIVATE else "")
    return S.kartu(
        '<h3>Setelah selesai diperiksa</h3>'
        '<p class="%ssub"><b>Akun %s</b><br>%s diberi tanda “dibahas Kak %s” beserta komentarmu.</p>'
        '<p class="%ssub"><b>Halaman orang tua</b><br>Kartu Tugas %s: pertemuan %s.</p>%s'
        % (P, _e(nama), soal, _e(nama_guru), P, _e(nama), _e(tampilan.get("pertemuan_ke") or "–"), laporan))


def _isi_selesai(tampilan: Mapping, nama_guru: str) -> str:
    tinjauan = tampilan.get("tinjauan") or {}
    coretan = (tampilan.get("lampiran") or {}).get("coretan") or {}
    semua = tampilan.get("soal_lengkap") or []
    ditandai = {int(n) for n, v in tinjauan.items() if v.get("bahas")}
    tampil = [s for s in semua if (not s["benar"]) or s["nomor"] in ditandai or s["nomor"] in coretan]
    sembunyi = [s for s in semua if s not in tampil]
    ringkas = ('<p class="%ssub">Soal %s benar, tanpa coretan.</p>'
               % (P, ", ".join(str(s["nomor"]) for s in sembunyi))) if sembunyi else ""
    kartu = "".join(_kartu_soal(s, tampilan, tinjauan, coretan) for s in tampil)
    return (
        '<div class="%sk"><div class="%sring-periksa"><strong class="%sskor-b">%d/%d</strong>'
        '<p class="%ssub">Benar dan salah dinilai otomatis. Kamu cukup melihat coretan, menandai soal yang perlu '
        'dibahas di kelas, dan menulis komentar bila perlu.</p></div></div>'
        % (P, P, P, int(tampilan["benar"]), int(tampilan["total"]), P)
        + '<div class="%sgrid2"><div class="%skolom"><div class="%ssoal-list">%s</div>'
        % (P, P, P, _form(tampilan, kartu + _komentar_tersembunyi(sembunyi, tinjauan)))
        + ringkas + _foto_kertas(tampilan)
        + '</div><div class="%skolom">' % P
        + _kartu_antrean(tampilan) + _kartu_akibat(tampilan, sorted(ditandai), nama_guru)
        + '</div></div>')


def _isi_belum_selesai(tampilan: Mapping) -> str:
    """Anak belum mengirim: skor belum ada, jadi hanya keterangan dan antrean; tanpa soal, form, dan token."""
    return S.kartu('<p>%s</p>' % _e(COPY_BELUM_SELESAI)) + _kartu_antrean(tampilan)


def periksa(tampilan: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    nama = tampilan["nama"]
    isi = (
        S.kembali("/guru/tugas-penilaian", "Tugas & Penilaian")
        + S.judul("Periksa tugas · %s" % nama,
                  "Tugas pertemuan %s · %s · %s" % (
                      tampilan.get("pertemuan_ke") or "–", tampilan.get("jenis") or JENIS_PRIVATE,
                      _dikumpulkan(tampilan.get("waktu_selesai"))))
        + S.kabar(tampilan.get("pesan") or "")
        + (_isi_selesai(tampilan, nama_guru) if tampilan["selesai"] else _isi_belum_selesai(tampilan))
    )
    return S.halaman("/guru/tugas-penilaian", menu, isi, judul="Periksa tugas · %s" % nama,
                     nama=nama_guru, wa=wa, sub_profil="Guru matematika SD · 3–6")

"""Tombol "Bantu jelaskan dengan AI" pada contoh "Sering salah" di halaman orang tua (keputusan Pemilik 14 Des 2026).

Tombol hanya MENYALIN sebuah pertanyaan ke papan klip perangkat orang tua; aplikasi tidak memanggil AI, tidak mengirim
apa pun, dan tidak menyebut aplikasi AI tertentu. Pertanyaan dirakit di server dari contoh yang memang sudah tampil di
blok "Lihat contoh" (label jenis, topik, teks soal, langkah, jawaban) ditambah kelas anak dan teks templat tetap.

Invarian: pertanyaan TIDAK PERNAH memuat nama anak, id (siswa, akun, templat), parameter soal, jawaban anak, angka
"salah N dari M", hipotesis kesalahan pengecoh, malrule, kode diagnosis, kontak, atau token. Fungsi di modul ini murni
(tanpa DB, tanpa jaringan) dan sengaja tidak menerima data identitas.

Tampil hanya di balik sakelar `ortu_bantu_ai_aktif` (Pengaturan les, bawaan mati) yang dibaca pemanggil
(`orang_tua_http._kartu_lomba`). Tombol dirender `hidden` dan baru ditampilkan oleh `SKRIP_BANTU_AI`, jadi tanpa
JavaScript atau bila CSP menolak skrip tidak ada tombol mati. Panel kabar (`role="status"`) ikut dibuka skrip sejak
awal tetapi tidak terlihat sampai ada kabar, supaya pembaca layar mengumumkannya. Skrip satu blok `<script>` polos tanpa
atribut: di akun anak hash-nya diizinkan `web._kirim_privat` hanya bila markup persisnya ada di respons; di jalur
tautan `web.csp_tautan` meng-hash-nya otomatis.
"""
from __future__ import annotations

import html
import json
from typing import Optional

import design_tokens as T

KUNCI_SAKELAR = "ortu_bantu_ai_aktif"
COPY_TOMBOL = "Bantu jelaskan dengan AI"
COPY_TERSALIN = "Pertanyaan tersalin. Tempel di aplikasi AI mana saja."
COPY_DITOLAK = "Salin otomatis ditolak. Salin teks ini, lalu tempel di aplikasi AI mana saja."
COPY_CATATAN = "AI bisa keliru. Pegangannya tetap langkah di atas."
COPY_LABEL_TEKS = "Isi pertanyaan untuk AI"
COPY_GAMBAR = ('Catatan: soal ini memakai gambar yang tidak ikut tersalin. Kalau saya melampirkan gambarnya, pakai '
               'gambar itu; kalau tidak, jelaskan berdasarkan "Cara benar".')
KELAS_SD = range(1, 7)
ATURAN = (
    "Buatkan dalam Bahasa Indonesia, berurutan:",
    "A. Untuk orang tua (tidak dibacakan): inti cara mengerjakan jenis soal ini (1-2 kalimat), kesalahan yang paling "
    "sering terjadi di jenis soal ini (1-2 kalimat), cara menjelaskan dengan benda atau gambar yang ada di rumah "
    "(3-4 kalimat), dan satu kalimat kunci untuk diingat anak.",
    'B. Dua pertanyaan pancingan untuk anak, satu per satu, memakai contoh soal di atas; untuk tiap pertanyaan tulis '
    'juga "kalau anak masih bingung, katakan: ...".',
    "C. Penjelasan untuk anak, 3-5 kalimat pendek, sesudah pancingan.",
    "D. Satu kalimat tanda anak sudah paham (apa yang harus bisa ia jelaskan).",
    "",
    'Aturan: bahasa sederhana; jangan menyebut anak bodoh atau ceroboh; jangan memakai cara di luar jenjang SD '
    '(misalnya persamaan dengan x dan y); kalau ragu, ikuti "Cara benar"; jangan membuat soal baru kecuali saya '
    "memintanya. Tutup dengan satu kalimat yang mengajak saya bertanya lagi kalau anak masih bingung.",
)
# Awal markup tombol: dipakai pemanggil untuk mengenali tombol sungguhan (bukan teks soal yang kebetulan mirip).
AWAL_TOMBOL = '<button type="button" class="ortu-tombol-st ortu-ai-tombol" hidden data-bantu-ai data-pertanyaan="'
IKON = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
        'd="M11 3l1.8 4.9 4.9 1.8-4.9 1.8L11 16.4l-1.8-4.9-4.9-1.8 4.9-1.8z"/><path fill="currentColor" '
        'd="M18.5 14l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9z"/></svg>')


def _jenjang(kelas) -> str:
    """"SD kelas N" hanya untuk kelas 1-6 bertipe int; selain itu cukup "SD" (bank Lomba saat ini jenjang SD)."""
    return f"SD kelas {kelas}" if type(kelas) is int and kelas in KELAS_SD else "SD"


def pertanyaan(label: str, topik: str, soal, kelas: Optional[int] = None) -> str:
    """Teks pertanyaan untuk AI dari satu contoh `SoalLomba`; lihat invarian di docstring modul."""
    jenis = f"Jenis soal: {label} (topik: {topik})" if topik else f"Jenis soal: {label}"
    baris = [
        f"Kamu membantu orang tua menjelaskan satu jenis soal matematika kepada anaknya ({_jenjang(kelas)}). "
        "Anggap orang tuanya juga belum tentu paham materi ini.",
        "",
        jenis,
        "Anak sering salah di jenis soal ini.",
        "",
        f"Contoh soal: {soal.teks}",
    ]
    if soal.svg:
        baris.append(COPY_GAMBAR)
    baris += [f"Jawaban benar: {soal.kunci} (pasti benar; jangan dihitung ulang dan jangan diganti)", "Cara benar:"]
    baris += [f"{nomor}. {langkah}" for nomor, langkah in enumerate(soal.pembahasan, 1)]
    baris += ["", *ATURAN]
    return "\n".join(baris)


def tombol(label: str, topik: str, soal, kelas: Optional[int] = None) -> str:
    """Markup tombol salin + panel kabar; "" bila tidak ada contoh atau jawabannya berupa gambar (`kunci_svg`)."""
    if soal is None or soal.kunci_svg:
        return ""
    isi = html.escape(pertanyaan(label, topik, soal, kelas), quote=True).replace("\n", "&#10;")
    return (f'{AWAL_TOMBOL}{isi}">{IKON}{html.escape(COPY_TOMBOL)}</button>'
            '<div class="ortu-ai-lanjut" hidden><p class="ortu-ai-ok" role="status"></p>'
            f'<p class="ortu-kecil-st ortu-ai-cat">{html.escape(COPY_CATATAN)}</p></div>')


# Skrip ini tidak punya tes otomatis di repo (CI tanpa peramban). Bila diubah, uji ulang di peramban dengan CSP asli:
# salin berhasil (Clipboard API), cadangan `execCommand`, keduanya ditolak (kotak teks tampil dan terpilih), berhasil
# setelah ditolak (kotak teks hilang), dan peramban tanpa `navigator.clipboard`.
_ISI_SKRIP = """(function () {
'use strict';
var TERSALIN = %(tersalin)s, DITOLAK = %(ditolak)s, LABEL_TEKS = %(label)s, UKURAN_BIDANG = %(ukuran)s;
function panel(tombol) {
  var lanjut = tombol.nextElementSibling;
  return lanjut && lanjut.classList.contains('ortu-ai-lanjut') ? lanjut : null;
}
function pilihSemua(bidang) {
  bidang.select();
  try { bidang.setSelectionRange(0, bidang.value.length); } catch (galat) { /* select() saja sudah cukup */ }
}
function tampil(tombol, ok, teks) {
  var lanjut = panel(tombol);
  if (!lanjut) return;
  var kabar = lanjut.querySelector('.ortu-ai-ok'), area = lanjut.querySelector('textarea');
  if (!kabar) return;
  if (ok && area) { area.remove(); area = null; }
  if (!ok && !area) {
    area = document.createElement('textarea');
    area.readOnly = true; area.rows = 6; area.setAttribute('aria-label', LABEL_TEKS);
    lanjut.insertBefore(area, kabar.nextSibling);
  }
  if (area) area.value = teks;
  if (ok) kabar.removeAttribute('data-gagal'); else kabar.setAttribute('data-gagal', '');
  lanjut.setAttribute('data-buka', '');
  kabar.textContent = ok ? TERSALIN : DITOLAK;
  if (area) { area.focus(); pilihSemua(area); }
}
function salinLama(teks) {
  var bidang = document.createElement('textarea'), asal = document.activeElement, ok = false;
  bidang.value = teks; bidang.readOnly = true;
  bidang.style.position = 'fixed'; bidang.style.top = '0'; bidang.style.left = '0'; bidang.style.opacity = '0';
  bidang.style.fontSize = UKURAN_BIDANG;
  document.body.appendChild(bidang); pilihSemua(bidang);
  try { ok = document.execCommand('copy'); } catch (galat) { ok = false; }
  bidang.remove();
  if (asal && typeof asal.focus === 'function') asal.focus();
  return ok;
}
function salin(tombol) {
  var teks = tombol.getAttribute('data-pertanyaan') || '';
  if (!teks) return;
  var cadangan = function () { tampil(tombol, salinLama(teks), teks); };
  if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
    navigator.clipboard.writeText(teks).then(function () { tampil(tombol, true, teks); }, cadangan);
  } else { cadangan(); }
}
Array.prototype.forEach.call(document.querySelectorAll('button[data-bantu-ai]'), function (tombol) {
  var lanjut = panel(tombol);
  tombol.hidden = false;
  if (lanjut) lanjut.hidden = false;
  tombol.addEventListener('click', function () { salin(tombol); });
});
})();""" % {"tersalin": json.dumps(COPY_TERSALIN, ensure_ascii=False),
            "ditolak": json.dumps(COPY_DITOLAK, ensure_ascii=False),
            "label": json.dumps(COPY_LABEL_TEKS, ensure_ascii=False),
            "ukuran": json.dumps(T.UKURAN_BADAN_LAYAR)}
# Satu blok polos tanpa atribut supaya hash CSP-nya sama di `web._kirim_privat` dan `web.csp_tautan`.
SKRIP_BANTU_AI = "<script>" + _ISI_SKRIP + "</script>"

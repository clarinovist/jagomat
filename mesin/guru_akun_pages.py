"""Layar Akun Panel Guru v2 (P6c, mockup "Akun"): WhatsApp, kata sandi, dan Anak saya dalam satu halaman.

Hanya renderer. Form memakai rute dan field lama tanpa perubahan: WhatsApp -> POST /akun/kontak {token, wa}; sandi ->
POST /akun {aksi=sandi, lama, baru, ulang}; tambah anak -> POST /akun {aksi=anak_baru, nama, kelas_sekolah, nama_akun,
sandi_anak}. Langganan tidak dirender (tanpa grant aktif dan runtime tidak terpasang, 2 Des). Kartu Data Pendamping
dan panel persetujuan analitik tetap (kewajiban data pengguna). Kelola kelas/hapus anak tetap di /akun?section=siswa.
"""
from __future__ import annotations

import html
from typing import Mapping

import guru_v2_shell as S

P = S.P
PESAN = {"wa-tersimpan": "Nomor WhatsApp tersimpan."}


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _kabar(data: Mapping) -> str:
    teks = ""
    if data.get("pesan"):
        teks += '<p class="%ssub" role="status"><b>%s</b></p>' % (P, _e(data["pesan"]))
    if data.get("galat"):
        teks += '<p class="%ssub" role="alert"><b>%s</b></p>' % (P, _e(data["galat"]))
    return teks


def _kartu_wa(data: Mapping) -> str:
    galat = ('<p class="%sbantu" role="alert"><b>%s</b></p>' % (P, _e(data["wa_galat"]))) if data.get("wa_galat") else ""
    return S.kartu(
        '<h3 id="wa">Nomor WhatsApp</h3><form method="post" action="/akun/kontak">'
        '<input type="hidden" name="token" value="%s">'
        '<label class="%slbl" for="akun-wa">Nomor WhatsApp</label>'
        '<input class="isian" style="width:100%%" id="akun-wa" type="tel" name="wa" value="%s" placeholder="mis. 0812 3456 7890" '
        'maxlength="32" autocomplete="tel" required>%s'
        '<p class="%sbantu">Nomor WhatsApp dipakai tim untuk mengirim hasil dan mengonfirmasi jadwal. Hanya tim yang '
        'melihatnya; tidak pernah ditampilkan ke anak.</p>'
        '<div class="%sbaris-aksi"><button class="%st %st-teal %st-kecil" type="submit">Simpan nomor</button></div></form>'
        % (_e(data["token_wa"]), P, _e(data.get("wa") or ""), galat, P, P, P, P, P)
    )


def _isian_sandi(id_: str, nama: str, label: str, auto: str, tambahan: str = "") -> str:
    return ('<label class="%slbl" for="%s">%s</label><input class="isian" style="width:100%%" id="%s" type="password" name="%s" '
            'autocomplete="%s" required%s>' % (P, id_, label, id_, nama, auto, tambahan))


def _kartu_sandi(data: Mapping) -> str:
    return S.kartu(
        '<h3>Kata sandi</h3><form method="post" action="/akun"><input type="hidden" name="aksi" value="sandi">'
        + _isian_sandi("sandi-lama", "lama", "Kata sandi lama", "current-password")
        + _isian_sandi("sandi-baru", "baru", "Kata sandi baru", "new-password",
                       ' minlength="12" placeholder="Minimal 12 karakter"')
        + _isian_sandi("sandi-ulang", "ulang", "Ulangi kata sandi baru", "new-password")
        + '<p class="%sbantu">Setelah diganti, kamu masuk lagi dengan sandi baru. Lupa sandi? Hubungi admin lewat '
          '<a href="/lupa-sandi">Bantuan pemulihan akun</a>.</p>'
          '<div class="%sbaris-aksi"><button class="%st %st-teal %st-kecil" type="submit">Ganti kata sandi</button>'
          '</div></form>' % (P, P, P, P, P)
    )


def _butir_anak(a: Mapping) -> str:
    rinci = " · ".join(x for x in (a.get("kelas") or "", ("login %s" % a["login"]) if a.get("login") else "") if x)
    return ('<li><span><b>%s</b><small>%s</small></span><a class="%st %st-garis %st-kecil" href="/guru/anak/%d">'
            'Lihat di Murid</a></li>' % (_e(a["nama"]), _e(rinci), P, P, P, int(a["siswa_id"])))


def _kartu_anak(data: Mapping) -> str:
    anak = data.get("anak") or ()
    daftar = ('<ul class="%sriw">%s</ul>' % (P, "".join(_butir_anak(a) for a in anak))) if anak else (
        '<p class="%ssub">Belum ada anak di akunmu.</p>' % P)
    tambah = (
        '<details><summary>Tambah anak</summary><form method="post" action="/akun">'
        '<input type="hidden" name="aksi" value="anak_baru">'
        '<label class="%slbl" for="anak-nama">Nama anak (nama panggilan)</label>'
        '<input class="isian" style="width:100%%" id="anak-nama" type="text" name="nama" maxlength="40" required>'
        '<label class="%slbl" for="anak-kelas">Kelas sekolah (opsional)</label>'
        '<select class="pilih" id="anak-kelas" name="kelas_sekolah">%s</select>'
        '<label class="%slbl" for="anak-login">Nama login anak (opsional)</label>'
        '<input class="isian" style="width:100%%" id="anak-login" type="text" name="nama_akun" placeholder="Bawaan sama dengan nama anak">'
        '%s<p class="%sbantu">Gunakan nama panggilan atau inisial. Pilih sandi yang berbeda dari sandimu.</p>'
        '<div class="%sbaris-aksi"><button class="%st %st-koral %st-kecil" type="submit">Buat anak &amp; akunnya'
        '</button></div></form></details>'
        % (P, P, data["opsi_kelas"], P,
           _isian_sandi("anak-sandi", "sandi_anak", "Kata sandi anak (minimal 8 karakter)", "new-password",
                        ' minlength="8"'), P, P, P, P, P)
    )
    return S.kartu(
        '<h3>Anak saya %s</h3>%s<p class="%sbantu">Anak yang kamu daftarkan sendiri, di luar penempatan admin. '
        'Muncul di Murid pada bagian Anak di akunmu. Anak yang sudah punya riwayat sesi tidak bisa dihapus. '
        '<a href="/akun?section=siswa">Atur kelas atau hapus anak</a>.</p>%s'
        % (S.chip("%d anak" % len(anak), "netral"), daftar, P, tambah)
    )


def _kartu_pendamping() -> str:
    return S.kartu('<h3>Data Pendamping AI</h3><p class="%ssub">Kelola chat tersimpan dan izin pengiriman AI, juga '
                   'saat pengiriman AI tidak tersedia.</p><div class="%sbaris-aksi"><a class="%st %st-garis %st-kecil" '
                   'href="/pendamping/kelola">Kelola data Pendamping</a></div>' % (P, P, P, P, P))


def isi(data: Mapping) -> str:
    sub = "Kak %s · %s" % (data["nama"], data["login"])
    return (
        S.judul("Akun", sub) + _kabar(data)
        + '<div class="%sgrid2"><div class="%skolom">%s%s</div><div class="%skolom">%s%s%s</div></div>'
        % (P, P, _kartu_wa(data), _kartu_sandi(data), P, _kartu_anak(data), _kartu_pendamping(),
           data.get("analitik") or "")
    )


def halaman(data: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    """Halaman lengkap; toggle mata sandi lewat SKRIP_MATA_SANDI (hash diizinkan pengirim, skrip_sandi=True)."""
    from teacher_style import SKRIP_MATA_SANDI
    utuh = S.halaman("/akun", menu, isi(data), judul="Akun", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6")
    return utuh.replace(b"</body>", ("<script>%s</script></body>" % SKRIP_MATA_SANDI).encode("utf-8"), 1)

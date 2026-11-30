"""Kartu "Pengajuan dari guru" untuk perubahan jadwal tetap di peta kapasitas admin (sisa mockup 30 Nov 2026).

Usulan jadwal tetap yang menunggu, per guru aktif: "Kak X · ubah jadwal tetap", chip Mulai <tgl>, selisih terhadap
jadwal yang berlaku pada tanggal mulai, sesi terdampak (`guru_jadwal_tetap_dampak`), lalu Setujui (nonaktif selama
ada dampak) dan Tolak. Form memakai rute dan token `admin_jadwal_tetap_http` yang sama (server menghitung ulang dampak
dan menolak 409); `kembali=kapasitas` hanya memilih tujuan PRG. Admin Basic (tanpa sesi berkuki) = tanpa form.
"""
from __future__ import annotations

import html
from typing import List, Mapping, Optional

import admin_jadwal_tetap_http as ajt
import admin_jadwal_tetap_pages as ajp
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as tetap
import guru_jadwal_tetap_selisih as selisih


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def data(sesi: Optional[str], principal, guru_map: Mapping[str, str]) -> List[dict]:
    """Usulan menunggu milik guru aktif, urut nama guru, dengan keterangan dan token (None tanpa sesi berkuki)."""
    hasil = []
    for guru, menunggu in tetap.menunggu_semua().items():
        if guru not in guru_map:
            continue
        versi = tetap.versi(guru)
        lini = aturan.linimasa(versi) if versi else ()
        token = None if sesi is None else ajt.token_putus(principal, sesi, menunggu["usulan_id"])
        hasil.append({**menunggu, **ajt.keterangan_usulan(guru, menunggu, lini), "guru": guru,
                      "nama": guru_map[guru], "token": token})
    return sorted(hasil, key=lambda x: x["nama"].casefold())


def _item(x: Mapping) -> str:
    kepala = (f'<p><strong>{_e(x["nama"])} · ubah jadwal tetap</strong> '
              f'<span class="admin-tanda">Mulai {_e(selisih.tanggal_pendek(x["mulai"]))}</span></p>')
    aksi = ""
    if x["token"] is not None:
        aksi = "".join(ajp.form_putus(x["guru"], x["usulan_id"], putusan, x["token"][putusan],
                                      terkunci=ajp.terkunci(x), kembali=ajt.KEMBALI_KAPASITAS)
                       for putusan in ("setuju", "tolak"))
    tautan = f'<p><a class="admin-tautan" href="{_e(ajp.tautan_guru(x["guru"]))}">Buka jadwal tetap guru</a></p>'
    return f'<div class="kap-ajuan">{kepala}{ajp.keterangan_usulan(x)}<div class="kap-aksi">{aksi}</div>{tautan}</div>'


def html_kartu(item: List[dict]) -> str:
    if not item:
        return ""
    return ('<section class="admin-kartu" aria-labelledby="h-ajuan-tetap"><h2 id="h-ajuan-tetap">Pengajuan dari guru '
            f'<span class="admin-tanda">{len(item)} perubahan jadwal</span></h2>'
            '<p class="admin-meta">Setujui baru bisa ditekan setelah sesi yang terdampak dipindah ke jam lain atau ke '
            'guru lain. Menambah jam tidak pernah terkunci.</p>'
            + "".join(_item(x) for x in item) + "</section>")

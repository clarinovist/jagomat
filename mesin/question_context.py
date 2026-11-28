"""Konteks konfigurasi soal warisan, bukan klasifikasi kemampuan anak.

P3–P6 tetap identitas parameter historis. Konteks yang berbeda tidak menyatakan
urutan kesulitan atau kesetaraan bukti; penetapan tuntutan memerlukan rubrik terpisah.
"""
from dataclasses import dataclass
import os
from typing import Tuple

import blueprint_versions
import matematika_awal_versions
import school_numbers_versions
import topics
from templates import LEVEL, LEVEL_BAWAAN, LEVEL_TINGKAT, tingkat_valid


@dataclass(frozen=True)
class KonteksSoal:
    template_id: str
    profil_parameter: str

    def __post_init__(self):
        if type(self.template_id) is not str or type(self.profil_parameter) is not str:
            raise ValueError('konteks soal tidak dikenal')
        pemilik = topics.pemilik_template(self.template_id)
        if (self.profil_parameter not in LEVEL or pemilik is None
                or self.template_id not in topics.ambil(pemilik).komposisi.get(self.profil_parameter, ())):
            raise ValueError('konteks soal tidak tersedia dalam komposisi warisan')

    @property
    def versi(self) -> int:
        return 1

    @property
    def id(self) -> str:
        return 'warisan-v1:{}:{}'.format(self.template_id, self.profil_parameter)

    @property
    def topik_id(self) -> str:
        return topics.pemilik_template(self.template_id)


def konteks_warisan(template_id: str, profil_parameter: str) -> KonteksSoal:
    """Tolak pasangan di luar komposisi; jangan fallback atau menebak kesulitan."""
    return KonteksSoal(template_id, profil_parameter)


def label_profil_parameter(profil: str) -> str:
    """Label konfigurasi, tidak menebak kelas sekolah atau kemampuan."""
    if profil == '':
        return 'Variasi belum dipilih'
    nama = {'P1': 'Variasi Dasar 1', 'P2': 'Variasi Dasar 2',
            'P3': 'Variasi A', 'P4': 'Variasi B', 'P5': 'Variasi C', 'P6': 'Variasi D'}
    return nama[profil] if profil in LEVEL else 'Konfigurasi lama: ' + str(profil)


def topik_dasar(topik_id: str) -> bool:
    """Topik nonkosong yang hanya memuat level di luar tingkat siswa/siklus."""
    if topik_id not in topics.daftar_topik():
        return False
    komposisi = topics.ambil(topik_id).komposisi
    return bool(komposisi) and not set(komposisi).intersection(LEVEL_TINGKAT)


def materi_dasar_aktif() -> bool:
    """Aktivasi bukan pengesahan isi; default 0 sampai review guru dan pasangan recovery baru."""
    nilai = os.environ.get('OSN_MATERI_DASAR', '0').strip()
    if nilai not in ('0', '1'):
        raise ValueError('OSN_MATERI_DASAR hanya menerima 0 atau 1')
    return nilai == '1'


def daftar_topik_latihan():
    """Topik yang boleh ditawarkan; registri pembaca histori tidak disaring."""
    aktif = materi_dasar_aktif()
    return [t for t in topics.daftar_topik()
            if (aktif or not topik_dasar(t))
            and school_numbers_versions.topik_dibuka(t)
            and matematika_awal_versions.topik_dibuka(t)
            and blueprint_versions.topik_dibuka(t)]


def pastikan_materi_dibuka(topik_ids) -> None:
    """Palang pembuat sebelum generator/writer, bukan validasi pembaca konteks."""
    if not materi_dasar_aktif() and any(topik_dasar(t) for t in topik_ids):
        raise ValueError('Materi ini belum dibuka.')
    if not all(school_numbers_versions.topik_dibuka(t)
               and matematika_awal_versions.topik_dibuka(t)
               and blueprint_versions.topik_dibuka(t) for t in topik_ids):
        raise ValueError('Materi ini belum dibuka.')


def profil_otomatis(topik_ids, profil_acuan: str = 'P3') -> str:
    """Pilih profil sesi Latihan bersama tanpa mengubah tingkat siswa.

    Acuan tingkat yang sah dipertahankan bila didukung. Jika topik tidak
    mendukungnya, pilih profil bersama terdekat dari LEVEL; seri diputus ke bawah.
    Kelas sekolah tidak pernah menjadi input fungsi ini.
    """
    topik_ids = tuple(dict.fromkeys(topik_ids))
    if not topik_ids:
        raise ValueError('Pilih materi latihan.')
    if any(topik_id not in topics.daftar_topik() for topik_id in topik_ids):
        raise ValueError('Materi latihan tidak dikenal.')
    tersedia = tuple(
        profil for profil in LEVEL
        if all(profil in topics.ambil(topik_id).komposisi for topik_id in topik_ids)
    )
    if not tersedia:
        raise ValueError('Materi yang dipilih belum memiliki profil soal bersama.')
    acuan = profil_acuan if tingkat_valid(profil_acuan) else LEVEL_BAWAAN
    posisi = LEVEL.index(acuan)
    return min(
        tersedia,
        key=lambda profil: (abs(LEVEL.index(profil) - posisi), LEVEL.index(profil)),
    )


def profil_dari_form(data) -> str:
    """Pembaca payload warisan; alur baru memakai ``profil_otomatis``."""
    nilai = data.get('profil_parameter')
    if not isinstance(nilai, list) or len(nilai) != 1 or nilai[0] not in LEVEL:
        raise ValueError('Konfigurasi soal lama tidak sah. Muat ulang form.')
    return nilai[0]


def validasi_pilihan(topik_ids, profil: str) -> None:
    """Setiap topik harus tersedia; gabungan tidak menyembunyikan pilihan kosong."""
    if profil not in LEVEL or not topik_ids:
        raise ValueError('Pilih variasi soal dan materi latihan.')
    for topik_id in topik_ids:
        if (topik_id not in topics.daftar_topik()
                or profil not in topics.ambil(topik_id).komposisi):
            raise ValueError('Materi tidak tersedia pada variasi ini. Bandingkan isi dan contoh soal, lalu pilih variasi atau materi lain.')


def daftar_konteks() -> Tuple[KonteksSoal, ...]:
    """Inventaris komposisi deterministik; tidak membaca profil atau data anak."""
    return tuple(
        KonteksSoal(template_id, level)
        for topik_id in topics.daftar_topik() if topik_id != 'campuran'
        for level in LEVEL
        for template_id in sorted(set(topics.ambil(topik_id).komposisi.get(level, ())))
    )

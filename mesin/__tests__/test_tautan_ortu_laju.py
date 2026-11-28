"""Pembatas laju gagal tautan orang tua: kamus dan plafon sendiri, IPv6 /64, biaya tetap, dan tidak menggusur guru (data sintetis)."""

import guru_tautan_laju as guru
import tautan_ortu_laju as laju

JENDELA_GURU = 3600
BATAS_GURU = 5
IP_GURU = "198.51.100.7"
NAMA_GURU = "tautan-guru-ip"


def _reset_semua():
    laju._reset()
    guru._reset()


def test_ipv6_dinormalkan_ke_prefiks_64_dan_ipv4_apa_adanya():
    # Act / Assert
    assert laju.kunci_ip("2001:db8:1:2:aaaa:bbbb:cccc:dddd") == laju.kunci_ip("2001:db8:1:2:1111:2222:3333:4444")
    assert laju.kunci_ip("2001:db8:1:3::1") != laju.kunci_ip("2001:db8:1:2::1")
    assert laju.kunci_ip("203.0.113.9") == "203.0.113.9"
    assert laju.kunci_ip("unknown") == "unknown"


def test_gagal_dalam_jendela_memblokir_lalu_jendela_berlalu():
    # Arrange
    ip = "203.0.113.5"
    for _ in range(laju.BATAS_GAGAL):
        laju.catat_gagal(ip, sekarang=1000.0)

    # Act / Assert
    assert laju.diblokir(ip, sekarang=1001.0) is True
    assert laju.diblokir(ip, sekarang=1000.0 + laju.JENDELA_DETIK + 1) is False


def test_riwayat_per_ip_tetap_berbatas_walau_gagal_berkali_kali():
    # Arrange
    ip = "203.0.113.6"

    # Act
    for _ in range(100):
        laju.catat_gagal(ip, sekarang=1000.0)

    # Assert
    assert len(laju._RIWAYAT[laju.kunci_ip(ip)]) == laju.BATAS_GAGAL


def test_banjir_kunci_tautan_ortu_tidak_menggusur_pembatas_guru():
    # Arrange
    _reset_semua()
    for _ in range(BATAS_GURU):
        guru.catat_gagal(NAMA_GURU, IP_GURU, jendela=JENDELA_GURU)
    assert guru.diblokir(NAMA_GURU, IP_GURU, jendela=JENDELA_GURU, batas=BATAS_GURU)

    # Act: banjiri pembatas tautan-ortu melampaui plafonnya sendiri
    for i in range(laju.PLAFON_IP + 500):
        laju.catat_gagal(f"10.{i // 65536 % 256}.{i // 256 % 256}.{i % 256}")

    # Assert
    assert guru.diblokir(NAMA_GURU, IP_GURU, jendela=JENDELA_GURU, batas=BATAS_GURU) is True
    assert len(laju._RIWAYAT) == laju.PLAFON_IP
    _reset_semua()

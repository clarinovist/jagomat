"""Gabungan daftar bentuk kalimat pembahasan."""

import tka_periksa_kalimat_1
import tka_periksa_kalimat_2

BENTUK = "".join((
    tka_periksa_kalimat_1.BENTUK.lstrip("\n"),
    tka_periksa_kalimat_2.BENTUK.lstrip("\n"),
))

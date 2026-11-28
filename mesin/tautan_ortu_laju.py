"""Pembatas laju GAGAL tautan orang tua: kamus dan plafon sendiri, tidak berbagi dengan pembatas lain.

Hanya token yang gagal diverifikasi yang dihitung (pemanggil memanggil `catat_gagal` setelah MAC atau pencarian
gagal). Kunci = IP; IPv6 dinormalkan ke awalan /64 supaya satu klien tidak bisa mengganti alamat untuk lolos.
Biaya tiap permintaan tetap: riwayat per IP berbatas `BATAS_GAGAL` (deque), dan plafon jumlah IP dijaga
`OrderedDict` (buang yang paling lama tak tersentuh, O(1)). Banjir kunci di sini hanya menggusur kunci tautan
orang tua sendiri, tidak pembatas guru. Aman dipakai banyak thread lewat satu Lock.
"""

from __future__ import annotations

import collections
import ipaddress
import threading
import time
from typing import Deque, Optional

JENDELA_DETIK = 600
BATAS_GAGAL = 30
PLAFON_IP = 4096
PREFIX_IPV6 = 64
_GEMBOK = threading.Lock()
_RIWAYAT: "collections.OrderedDict[str, Deque[float]]" = collections.OrderedDict()


def kunci_ip(ip: str) -> str:
    """IP apa adanya untuk IPv4 dan teks tak dikenal; IPv6 dipotong ke /64."""
    try:
        alamat = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if alamat.version == 6:
        return str(ipaddress.ip_network(f"{alamat}/{PREFIX_IPV6}", strict=False).network_address)
    return str(alamat)


def _waktu(sekarang: Optional[float]) -> float:
    return time.time() if sekarang is None else float(sekarang)


def _pangkas(riwayat: Deque[float], kini: float) -> None:
    """Buang waktu gagal di luar jendela. Pemanggil sudah memegang `_GEMBOK`."""
    while riwayat and kini - riwayat[0] >= JENDELA_DETIK:
        riwayat.popleft()


def diblokir(ip: str, *, sekarang: Optional[float] = None) -> bool:
    """True bila IP ini sudah mencapai batas gagal dalam jendela berjalan."""
    kunci = kunci_ip(ip)
    kini = _waktu(sekarang)
    with _GEMBOK:
        riwayat = _RIWAYAT.get(kunci)
        if riwayat is None:
            return False
        _pangkas(riwayat, kini)
        if not riwayat:
            del _RIWAYAT[kunci]
            return False
        return len(riwayat) >= BATAS_GAGAL


def catat_gagal(ip: str, *, sekarang: Optional[float] = None) -> None:
    """Catat satu token gagal untuk IP ini, lalu jaga plafon jumlah IP."""
    kunci = kunci_ip(ip)
    kini = _waktu(sekarang)
    with _GEMBOK:
        riwayat = _RIWAYAT.get(kunci)
        if riwayat is None:
            riwayat = collections.deque(maxlen=BATAS_GAGAL)
            _RIWAYAT[kunci] = riwayat
        _pangkas(riwayat, kini)
        riwayat.append(kini)
        _RIWAYAT.move_to_end(kunci)
        while len(_RIWAYAT) > PLAFON_IP:
            _RIWAYAT.popitem(last=False)


def _reset() -> None:
    """Khusus tes: kosongkan seluruh riwayat."""
    with _GEMBOK:
        _RIWAYAT.clear()

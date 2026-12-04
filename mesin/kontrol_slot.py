"""Pilihan slot jadwal (hari + jam) sebagai pil radio, pengganti dropdown slot.

Dipakai penempatan murid (admin) dan tawaran jam penuh. Slot penuh sudah
disaring pemanggil (sama dengan dropdown lama); slot hampir habis diberi chip.
Tanpa slot sama sekali -> string kosong, pemanggil menampilkan pesan dan tidak
merender form (dropdown required tanpa opsi dulu juga tidak bisa dikirim).
Bawaan = slot pertama, sama dengan nilai yang dikirim dropdown lama.
"""

import kontrol_pil

TANDA_HAMPIR = "hampir habis"


def pilih_slot(nama, pilihan, *, legend, required=True):
    """`pilihan`: urutan mapping berkunci kode, label, hampir."""
    opsi = [(p["kode"], p["label"], TANDA_HAMPIR if p.get("hampir") else "") for p in pilihan]
    if not opsi:
        return ""
    return kontrol_pil.pil(nama, opsi, None, legend=legend, required=required, kelas="pil-slot")

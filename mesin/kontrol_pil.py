"""Kontrol pilihan pengganti dropdown pendek: pil dan kartu radio.

Murni render, radio native (tanpa JS). Kontrak form sama dengan <select>
asalnya: nama field dan nilai identik. Pemanggil wajib memberi `terpilih`
sama dengan nilai bawaan select lama, kecuali grup `required` yang memang
tanpa pilihan awal (radio tanpa checked tidak mengirim field).
"""

from html import escape


def _attr(nilai):
    return escape(str(nilai), quote=True)


def _input(nama, nilai, terpilih, required, form, disabled):
    tanda = ""
    if terpilih is not None and str(nilai) == str(terpilih):
        tanda += " checked"
    if required:
        tanda += " required"
    if disabled:
        tanda += " disabled"
    if form:
        tanda += f' form="{_attr(form)}"'
    return (f'<input type="radio" name="{_attr(nama)}" '
            f'value="{_attr(nilai)}"{tanda}>')


def _awal(opsi, terpilih, tanpa_pilihan_awal):
    """Nilai yang dicentang, meniru <select>: nilai yang cocok, atau opsi
    pertama bila tidak ada yang cocok. Grup required tanpa pilihan awal
    (sengaja tidak mengirim apa pun) memakai tanpa_pilihan_awal=True."""
    nilai = [str(o[0]) for o in opsi]
    if terpilih is not None and str(terpilih) in nilai:
        return str(terpilih)
    if tanpa_pilihan_awal or not nilai:
        return None
    return nilai[0]


def _grup(kelas_grup, kelas, legend, isi, legend_tersembunyi):
    kls = f"{kelas_grup} {kelas}".strip()
    lg = ' class="sr-only-pil"' if legend_tersembunyi else ""
    return (f'<fieldset class="{_attr(kls)}"><legend{lg}>{escape(legend)}</legend>'
            f'{isi}</fieldset>')


def pil(nama, opsi, terpilih=None, *, legend, required=False, form=None,
        kelas="", disabled=False, legend_tersembunyi=False,
        tanpa_pilihan_awal=False):
    """Grup pil. `opsi` = urutan (nilai, label)."""
    opsi = list(opsi)
    terpilih = _awal(opsi, terpilih, tanpa_pilihan_awal)
    butir = "".join(
        f'<label class="pil">{_input(nama, nilai, terpilih, required, form, disabled)}'
        f'<span class="pil-isi">{escape(str(label))}</span></label>'
        for nilai, label in opsi
    )
    return _grup("pil-grup", kelas, legend,
                 f'<div class="pil-daftar">{butir}</div>', legend_tersembunyi)


def kartu_radio(nama, opsi, terpilih=None, *, legend, required=False,
                form=None, kelas="", disabled=False, legend_tersembunyi=False,
                tanpa_pilihan_awal=False):
    """Kartu radio berpenjelasan. `opsi` = urutan (nilai, judul, keterangan)."""
    opsi = list(opsi)
    terpilih = _awal(opsi, terpilih, tanpa_pilihan_awal)
    butir = []
    for nilai, judul, keterangan in opsi:
        ket = (f'<small>{escape(str(keterangan))}</small>' if keterangan else "")
        butir.append(
            f'<label class="kartu-radio">'
            f'{_input(nama, nilai, terpilih, required, form, disabled)}'
            f'<span class="kartu-radio-isi"><b>{escape(str(judul))}</b>{ket}</span></label>'
        )
    return _grup("pil-grup kartu-radio-grup", kelas, legend,
                 f'<div class="kartu-radio-daftar">{"".join(butir)}</div>',
                 legend_tersembunyi)

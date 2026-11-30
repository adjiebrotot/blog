"""ppr: PPN sebagai porsi penghasilan dua rumah tangga, contoh dengan asumsi (tulisan bahasa Indonesia)."""
import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa

# Asumsi (disebut di tulisan): A bergaji bersih Rp4 juta sebulan dan menghabiskan semuanya;
# B bergaji Rp30 juta, memakai pola 50:30:20 dan membelanjakan 80% (Rp24 juta). Separuh
# belanja keduanya kena PPN 12% x DPP 11/12 (efektif 11%), jadi PPN = 11/111 harga.
# A: 2 juta x 11/111 = Rp198 ribu = 5,0%. B: 12 juta x 11/111 = Rp1,19 juta = 4,0%.
FIG = Figure(
    'ppr-pi-ppn-share',
    title={'id': 'Rumah tangga yang menghabiskan seluruh gajinya membayar PPN dengan porsi lebih besar'},
    subtitle={'id': 'PPN yang dibayar dalam sebulan sebagai persen gaji bersih, contoh perhitungan'},
    note={'id': 'Asumsi: A bergaji Rp4 juta sebulan dan menghabiskan semuanya; B bergaji Rp30 juta dan membelanjakan 80%. '
                'Separuh belanja keduanya kena PPN dengan tarif efektif 11%.'},
    source='refs',
    alt={'id': 'Dua batang mendatar. Rumah tangga A, bergaji Rp4 juta sebulan dan menghabiskan semuanya, membayar PPN '
               'Rp198 ribu, atau 5,0% dari gajinya. Rumah tangga B, bergaji Rp30 juta dan menabung 20%, membayar PPN '
               'Rp1,19 juta, lebih banyak dalam rupiah tetapi hanya 4,0% dari gajinya.'},
    langs=('id',),
    review={
        'type': 'Dua batang mendatar: satu nilai per rumah tangga, label panjang, selisih 5,0% dan 4,0% adalah intinya.',
        'audience': 'Pembaca umum; hanya rupiah dan persen, PPN dijelaskan di tulisan.',
        'transparency': 'Contoh perhitungan dengan asumsi yang tertulis di catatan (gaji, porsi belanja, porsi yang kena PPN); tarif PPN bersumber di tulisan.',
        'standalone': 'Judul, subjudul dan catatan memuat seluruh contoh tanpa membaca tulisan.',
        'outliers': 'Rumah tangga A, subjeknya, disorot; kedua batang juga mencantumkan jumlah rupiahnya.',
        'order': 'Urutan tetap: A (subjek) dulu, lalu B.',
        'cvd': 'Batang diberi nama dan nilai; warna bukan satu-satunya petunjuk.',
    },
)
FIG.add(Bars([
    {'label': {'id': 'A: gaji Rp4 juta, habis semua'}, 'value': 5.0, 'role': 'hl',
     'text': {'id': '5,0% (Rp198 ribu)'}},
    {'label': {'id': 'B: gaji Rp30 juta, menabung 20%'}, 'value': 4.0, 'role': 'a',
     'text': {'id': '4,0% (Rp1,19 juta)'}},
], orient='v', narrow_orient='h', fmt={'dp': 1, 'unit': '%'}, domain=(0, 6), unit={'id': '% gaji'}))
FIGS = [FIG]

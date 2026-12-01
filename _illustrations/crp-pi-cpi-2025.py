"""Corruption Perceptions Index 2025: the top three, the countries the post compares, and Indonesia's neighbours, for how-to-stop-corruption / cara-mencegah-korupsi."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa

FIG = Figure(
    'crp-pi-cpi-2025',
    title={'en': 'Indonesia scores 34, below Malaysia and Vietnam',
           'id': 'Skor Indonesia 34, di bawah Malaysia dan Vietnam'},
    subtitle={'en': 'Corruption Perceptions Index 2025, 0 to 100, higher is cleaner',
              'id': 'Indeks Persepsi Korupsi 2025, 0 sampai 100, makin tinggi makin bersih'},
    source='refs',
    alt={'en': 'Bar chart of the 2025 Corruption Perceptions Index: Denmark 89, Finland 88, Singapore 84, Australia 76, United States 64, Malaysia 52, China 43, Vietnam 41, Indonesia 34, Thailand 33, Philippines 32.',
         'id': 'Grafik batang Indeks Persepsi Korupsi 2025: Denmark 89, Finlandia 88, Singapura 84, Australia 76, Amerika Serikat 64, Malaysia 52, China 43, Vietnam 41, Indonesia 34, Thailand 33, Filipina 32.'},
    langs=('en', 'id'),
    review={
        'type': 'Horizontal bars: eleven countries on one 0 to 100 score (the top three, the countries the post compares, the United States and four South-East Asian neighbours); where Indonesia sits is the point.',
        'audience': 'General readers; the subtitle says what the score means and which way is better.',
        'transparency': 'Scores exactly as Transparency International published them for CPI 2025; full scale from zero.',
        'standalone': 'Title, subtitle, flags, values and the source line carry the whole story.',
        'outliers': 'Indonesia is the subject (highlight colour); Singapore, Australia and China, which the text compares, are the second colour; the rest are context.',
        'order': 'Sorted from highest to lowest score.',
    },
)
FIG.add(Bars([
    {'label': {'en': 'Denmark', 'id': 'Denmark'}, 'value': 89, 'flag': 'DNK', 'role': 'base'},
    {'label': {'en': 'Finland', 'id': 'Finlandia'}, 'value': 88, 'flag': 'FIN', 'role': 'base'},
    {'label': {'en': 'Singapore', 'id': 'Singapura'}, 'value': 84, 'flag': 'SGP', 'role': 'a'},
    {'label': {'en': 'Australia', 'id': 'Australia'}, 'value': 76, 'flag': 'AUS', 'role': 'a'},
    {'label': {'en': 'United States', 'id': 'Amerika Serikat'}, 'value': 64, 'flag': 'USA', 'role': 'base'},
    {'label': {'en': 'Malaysia', 'id': 'Malaysia'}, 'value': 52, 'flag': 'MYS', 'role': 'base'},
    {'label': {'en': 'China', 'id': 'China'}, 'value': 43, 'flag': 'CHN', 'role': 'a'},
    {'label': {'en': 'Vietnam', 'id': 'Vietnam'}, 'value': 41, 'flag': 'VNM', 'role': 'base'},
    {'label': {'en': 'Indonesia', 'id': 'Indonesia'}, 'value': 34, 'flag': 'IDN', 'role': 'hl'},
    {'label': {'en': 'Thailand', 'id': 'Thailand'}, 'value': 33, 'flag': 'THA', 'role': 'base'},
    {'label': {'en': 'Philippines', 'id': 'Filipina'}, 'value': 32, 'flag': 'PHL', 'role': 'base'},
], fmt={'dp': 0}, domain=[0, 100]))

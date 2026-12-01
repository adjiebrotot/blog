"""Corruption Perceptions Index 2025 for the four countries compared in how-to-stop-corruption / cara-mencegah-korupsi."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa

FIG = Figure(
    'crp-pi-cpi-2025',
    title={'en': 'Singapore scores 84, Indonesia only 34',
           'id': 'Skor Singapura 84, Indonesia hanya 34'},
    subtitle={'en': 'Corruption Perceptions Index 2025, 0 to 100, higher is cleaner',
              'id': 'Indeks Persepsi Korupsi 2025, 0 sampai 100, makin tinggi makin bersih'},
    source='refs',
    alt={'en': 'Bar chart of the 2025 Corruption Perceptions Index: Singapore 84, Australia 76, China 43, Indonesia 34.',
         'id': 'Grafik batang Indeks Persepsi Korupsi 2025: Singapura 84, Australia 76, China 43, Indonesia 34.'},
    langs=('en', 'id'),
    review={
        'type': 'Horizontal bars: four countries on one 0 to 100 score; the gap between Indonesia and the cleanest peers is the point.',
        'audience': 'General readers; the subtitle says what the score means and which way is better.',
        'transparency': 'Scores exactly as Transparency International published them for CPI 2025; full scale from zero.',
        'standalone': 'Title, subtitle, flags, values and the source line carry the whole story.',
        'outliers': 'Indonesia is the subject (highlight colour); the others are peers.',
        'order': 'Sorted from highest to lowest score.',
    },
)
FIG.add(Bars([
    {'label': {'en': 'Singapore', 'id': 'Singapura'}, 'value': 84, 'flag': 'SGP', 'role': 'a'},
    {'label': {'en': 'Australia', 'id': 'Australia'}, 'value': 76, 'flag': 'AUS', 'role': 'a'},
    {'label': {'en': 'China', 'id': 'China'}, 'value': 43, 'flag': 'CHN', 'role': 'base'},
    {'label': {'en': 'Indonesia', 'id': 'Indonesia'}, 'value': 34, 'flag': 'IDN', 'role': 'hl'},
], fmt={'dp': 0}, domain=[0, 100]))

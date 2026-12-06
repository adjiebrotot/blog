"""Asian currencies around 1997: rupiah, baht, peso, ringgit per US dollar, January 1997 = 100.
Data: mtr-pi-asia-currencies-1997.csv (BIS WS_XRU, monthly average, national currency per US dollar)."""
import sys, os, csv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa

with open(os.path.join(HERE, 'mtr-pi-asia-currencies-1997.csv'), newline='') as f:
    ROWS = list(csv.DictReader(f))
MONTHS = [r['month'] for r in ROWS]
X = [1995 + i / 12 for i in range(len(ROWS))]
BASE = next(r for r in ROWS if r['month'] == '1997-01')


def idx(col):
    return [round(float(r[col]) / float(BASE[col]) * 100, 1) for r in ROWS]


def xi(month):
    return X[MONTHS.index(month)]


MON = {'en': 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),
       'id': 'Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split()}


def x_fmt(v, lang):
    """A year on each January (the axis ticks), month and year elsewhere (hover titles, table)."""
    i = round((v - 1995) * 12)
    return str(1995 + i // 12) if i % 12 == 0 else f'{MON[lang][i % 12]} {1995 + i // 12}'


def x_full(v, lang):
    i = round((v - 1995) * 12)
    return f'{MON[lang][i % 12]} {1995 + i // 12}'


# One extra empty month (Jan 2007) closes the axis, so ticks land on every January from 1995.
XA = X + [2007.0]


def idxp(col):
    return idx(col) + [None]


class NotedLine(Line):
    """Line with a note list under the plot: the three floats fall within seven weeks, so they
    share one shaded band and are listed, dated, below the drawing."""

    def __init__(self, *a, notes=(), **k):
        super().__init__(*a, **k)
        self.notes = notes

    def table(self, lang):
        head, rows = super().table(lang)
        return head, [[x_full(self.x[i], lang)] + r[1:] for i, r in enumerate(rows[:-1])]

    def draw(self, c, lang, y0):
        end = super().draw(c, lang, y0)
        y = end + 10
        size = 13 if c.layout == 'w' else 12.5
        for k, text in enumerate(self.notes):
            # a thin swatch for the narrow float band, a wide one for the peg span
            c.rect(5 if k < 3 else 0, y + 3, 4 if k < 3 else 14, size, fill='base-soft', mark=False)
            box = c.text(22, y, tr(text, lang), size, 400, 'ink', 'start', 'top', max_w=c.W - 22, kind='note')
            y = max(box[3] if isinstance(box, (tuple, list)) else y + size * 1.3, y + size * 1.3) + 5
        return y


FIG = Figure(
    'mtr-pi-asia-currencies-1997',
    title={'en': 'The rupiah fell furthest after it floated; Malaysia pegged again',
           'id': 'Rupiah jatuh paling dalam setelah dilepas, Malaysia memilih mematok'},
    subtitle={'en': 'Local currency per US dollar, index January 1997 = 100; higher means a weaker currency',
              'id': 'Mata uang lokal per dolar AS, indeks Januari 1997 = 100; angka naik berarti melemah'},
    source='refs',
    alt={'en': 'Line chart of four Asian currencies per US dollar, January 1997 = 100, 1995 to 2006. The baht floated on 2 July 1997, the band of the peso was widened on 11 July and the rupiah floated on 14 August. The rupiah peaks in July 1998 at about 586, 13,876 per US dollar, far above the baht, peso and ringgit. Malaysia pegged the ringgit at 3.80 from September 1998 to July 2005, so its line stays flat.',
         'id': 'Grafik garis empat mata uang Asia per dolar AS, Januari 1997 = 100, 1995 sampai 2006. Baht dilepas pada 2 Juli 1997, pita peso dilebarkan pada 11 Juli, dan rupiah dilepas pada 14 Agustus. Rupiah memuncak pada Juli 1998 di sekitar 586, atau 13.876 per dolar AS, jauh di atas baht, peso, dan ringgit. Malaysia mematok ringgit di 3,80 dari September 1998 sampai Juli 2005, sehingga garisnya datar.'},
    langs=('en', 'id'),
    review={
        'type': 'Line chart: four monthly series on one index; the timing of the floats and the size of the fall against the dollar are the point.',
        'audience': 'General readers: "index, January 1997 = 100" and "higher means a weaker currency" are in the subtitle; the notes name each event in plain words.',
        'transparency': 'Full monthly series from January 1995 to December 2006 for all four currencies, one base month (January 1997, before any float); nothing cropped. The y axis starts at zero.',
        'standalone': 'Title, subtitle, direct line-end labels, the dated notes and the source tell the whole story without the post.',
        'outliers': 'The rupiah peak (July 1998, about 586) is annotated; the three float dates and the Malaysian peg span are marked.',
        'source': 'BIS bilateral exchange rates (WS_XRU), monthly averages, national currency per US dollar.',
    },
)
FIG.add(NotedLine(
    XA,
    [{'name': {'en': 'Baht', 'id': 'Baht'}, 'values': idxp('THB'), 'role': 'base', 'markers': None},
     {'name': {'en': 'Peso', 'id': 'Peso'}, 'values': idxp('PHP'), 'role': 'base', 'markers': None, 'dash': '5 4'},
     {'name': {'en': 'Ringgit', 'id': 'Ringgit'}, 'values': idxp('MYR'), 'role': 'a', 'markers': 'end'},
     {'name': {'en': 'Rupiah', 'id': 'Rupiah'}, 'values': idxp('IDR'), 'role': 'hl', 'markers': 'end'}],
    x_fmt=x_fmt,
    y={'domain': [0, 650], 'zero': True, 'fmt': {'dp': 0}, 'step': 100},
    ref=[{'value': 100}],
    bands=[{'from': xi('1997-07'), 'to': xi('1997-09')},
           {'from': xi('1998-09'), 'to': xi('2005-07')}],
    annotate=[{'x': xi('1998-07'), 'series': 3,
               'text': {'en': 'Rupiah, Jul 1998: about 586 (13,876 per US$)', 'id': 'Rupiah, Jul 1998: sekitar 586 (13.876 per dolar AS)'},
               'prefs': ('right', 'above-right', 'below-right')}],
    notes=[{'en': 'Baht floated, 2 Jul 1997', 'id': 'Baht dilepas, 2 Jul 1997'},
           {'en': 'Peso band widened, 11 Jul 1997', 'id': 'Pita peso dilebarkan, 11 Jul 1997'},
           {'en': 'Rupiah floated, 14 Aug 1997', 'id': 'Rupiah dilepas, 14 Agu 1997'},
           {'en': 'Ringgit pegged at 3.80 with capital controls, Sep 1998 to Jul 2005',
            'id': 'Ringgit dipatok di 3,80 dan capital control, Sep 1998 sampai Jul 2005'}],
    height=340,
))

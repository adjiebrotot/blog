"""The monetary trilemma (impossible trinity) as a ternary diagram: ten economies placed by how much of each goal they keep. Drawn free on the canvas, since the skill has no ternary component."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa
from pi.fmt import number

# (key, en, id, short en, short id, flag, (R, K, S))
ECON = [
    ('US', 'United States', 'Amerika Serikat', 'US', 'AS', 'USA', (0.55, 0.40, 0.05)),
    ('JP', 'Japan', 'Jepang', 'Japan', 'Jepang', 'JPN', (0.50, 0.36, 0.14)),
    ('AU', 'Australia', 'Australia', 'Australia', 'Australia', 'AUS', (0.47, 0.43, 0.10)),
    ('CN', 'China', 'China', 'China', 'China', 'CHN', (0.47, 0.08, 0.45)),
    ('IN', 'India', 'India', 'India', 'India', 'IND', (0.52, 0.18, 0.30)),
    ('ID', 'Indonesia', 'Indonesia', 'Indonesia', 'Indonesia', 'IDN', (0.36, 0.35, 0.29)),
    ('SG', 'Singapore', 'Singapura', 'Singapore', 'Singapura', 'SGP', (0.10, 0.46, 0.44)),
    ('DK', 'Denmark', 'Denmark', 'Denmark', 'Denmark', 'DNK', (0.05, 0.44, 0.51)),
    ('SA', 'Saudi Arabia', 'Arab Saudi', 'Saudi', 'Saudi', 'SAU', (0.06, 0.30, 0.64)),
    ('HK', 'Hong Kong', 'Hong Kong', 'Hong Kong', 'Hong Kong', 'HKG', (0.02, 0.50, 0.48)),
]

# zone role by the smallest weight: K smallest = left edge, S smallest = right edge, R smallest = bottom
ZONE_ROLE = {'K': 'gold', 'S': 'a', 'R': 'teal'}
ZONE_TEXT = {
    'K': {'en': 'Capital-controls zone: gives up open capital', 'id': 'Kontrol modal: melepas arus modal bebas'},
    'S': {'en': 'Free-float zone: gives up a stable currency', 'id': 'Mengambang bebas: melepas kurs yang stabil'},
    'R': {'en': 'Peg zone: gives up own interest rates', 'id': 'Kurs dipatok: melepas suku bunga sendiri'},
}
MIDDLE = {'en': 'middle ground', 'id': 'jalan tengah'}
CORNER = {
    'R': ({'en': 'Own interest rates', 'id': 'Suku bunga sendiri'},
          {'en': '(monetary independence)', 'id': '(kebijakan moneter mandiri)'}),
    'S': ({'en': 'Stable exchange rate', 'id': 'Kurs stabil'}, None),
    'K': ({'en': 'Open capital flows', 'id': 'Arus modal bebas'}, None),
}

# label placement per layout: key -> (dx, dy, anchor) of the text from the dot, flag drawn in the wide layout
LAB = {
    'w': {'US': (46, -20, 'start'), 'JP': (62, 0, 'start'), 'AU': (46, 22, 'start'),
          'CN': (-34, 0, 'end'), 'IN': (-34, -12, 'end'), 'ID': (-16, 0, 'end'),
          'SG': (44, -22, 'start'), 'DK': (-30, -28, 'end'), 'SA': (-12, 0, 'end'), 'HK': (44, -2, 'start')},
    'n': {'US': (30, -18, 'start'), 'JP': (34, 0, 'start'), 'AU': (30, 18, 'start'),
          'CN': (-22, 0, 'end'), 'IN': (-22, -10, 'end'), 'ID': (-14, 0, 'end'),
          'SG': (30, -22, 'start'), 'DK': (40, -12, 'start'), 'SA': (-10, 0, 'end'), 'HK': (30, -4, 'start')},
}


def geom(c):
    if c.narrow:
        side, cx, apex = 240.0, c.W / 2, 62.0
    else:
        side, cx, apex = 440.0, c.W / 2, 66.0
    h = side * math.sqrt(3) / 2
    top = (cx, apex)
    bl = (cx - side / 2, apex + h)
    br = (cx + side / 2, apex + h)
    return side, h, top, bl, br


def pt(c, rks):
    side, h, top, bl, br = geom(c)
    r, k, s = rks
    return (r * top[0] + k * br[0] + s * bl[0], r * top[1] + k * br[1] + s * bl[1])


def zone_of(rks):
    r, k, s = rks
    m = min(r, k, s)
    return 'R' if m == r else 'K' if m == k else 'S'


class Trilemma(Component):
    def draw(self, c, lang, y0):
        side, h, top, bl, br = geom(c)
        cen = ((top[0] + bl[0] + br[0]) / 3, (top[1] + bl[1] + br[1]) / 3)
        nar = c.narrow
        fs = 13 if not nar else 13
        # zones: the three triangles centroid + two corners, tinted flat
        zones = {'K': (top, bl), 'S': (top, br), 'R': (bl, br)}
        for key, (p, q) in zones.items():
            c.polygon([cen, p, q], fill=ZONE_ROLE[key], op=0.16, tip=tr(ZONE_TEXT[key], lang))
        for p in (top, bl, br):
            c.line(cen[0], cen[1], p[0], p[1], stroke='axis', sw=1, op=0.55)
        c.polygon([top, bl, br], fill='none', stroke='axis', sw=1.5)
        # middle ground: dashed circle around the centroid
        rad = side * (0.15 if nar else 0.145)
        d = (f'M{cen[0] - rad:.1f} {cen[1]:.1f}a{rad:.1f} {rad:.1f} 0 1 0 {2 * rad:.1f} 0a{rad:.1f} {rad:.1f} 0 1 0 -{2 * rad:.1f} 0Z')
        c.path(d, fill='none', stroke='ink', sw=1.25, dash='5 4', tip=tr(MIDDLE, lang),
               bbox=(cen[0] - rad, cen[1] - rad, cen[0] + rad, cen[1] + rad))
        # corner labels
        t1, t2 = CORNER['R']
        b = c.text(top[0], top[1] - 10, tr(t2, lang), 13, 400, 'label', 'middle', 'bottom', kind='note')
        c.text(top[0], b[1] - 1, tr(t1, lang), 14, 700, 'ink', 'middle', 'bottom', kind='label')
        yb = bl[1]
        if nar:
            c.text(2, yb + 10, tr(CORNER['S'][0], lang), 14, 700, 'ink', 'start', 'top', max_w=112)
            c.text(c.W - 2, yb + 10, tr(CORNER['K'][0], lang), 14, 700, 'ink', 'end', 'top', max_w=112)
        else:
            c.text(bl[0], yb + 12, tr(CORNER['S'][0], lang), 14, 700, 'ink', 'middle', 'top', max_w=200)
            c.text(br[0], yb + 12, tr(CORNER['K'][0], lang), 14, 700, 'ink', 'middle', 'top', max_w=200)
        # zone labels, in their zone colour, outside the edge they belong to
        if nar:
            zl = {'K': (4, apex_y(top) + 6, 'start', 102), 'S': (c.W - 4, apex_y(top) + 6, 'end', 102)}
        else:
            zl = {'K': (top[0] - side / 4 - 78, top[1] + h * 0.22, 'end', 200),
                  'S': (top[0] + side / 4 + 78, top[1] + h * 0.22, 'start', 200)}
        for key, (x, y, an, mw) in zl.items():
            c.text(x, y, tr(ZONE_TEXT[key], lang), 13, 600, ZONE_ROLE[key] + '-ink', an, 'top', max_w=mw, kind='label')
        if nar:
            c.text(c.W / 2, yb + 56, tr(ZONE_TEXT['R'], lang), 13, 600, 'teal-ink', 'middle', 'top', max_w=240)
        else:
            c.text(c.W / 2, yb + 12, tr(ZONE_TEXT['R'], lang), 13, 600, 'teal-ink', 'middle', 'top', max_w=230)
        # middle-ground label, inside the circle's lower edge
        if nar:
            c.text(cen[0] - rad - 4, cen[1] + 4, tr(MIDDLE, lang), 13, 400, 'label', 'end', 'top', max_w=50, kind='note', halo=True)
        else:
            c.text(cen[0], cen[1] + rad, tr(MIDDLE, lang), 13, 400, 'label', 'middle', 'middle', kind='note', halo=True)
        # the economies
        place_ = LAB['n' if nar else 'w']
        for key, en, idn, sen, sid, flag, rks in ECON:
            x, y = pt(c, rks)
            z = zone_of(rks)
            story = key == 'ID'
            name = tr({'en': en, 'id': idn}, lang) if not nar else tr({'en': sen, 'id': sid}, lang)
            tip = f'{name}: R {rks[0]:.2f}, K {rks[1]:.2f}, S {rks[2]:.2f}'.replace('.', ',') if lang == 'id' else \
                f'{name}: R {rks[0]:.2f}, K {rks[1]:.2f}, S {rks[2]:.2f}'
            dx, dy, an = place_[key]
            tx, ty = x + dx, y + dy
            if story:
                c.circle(x, y, 7.5 if not nar else 6.5, fill='hl', stroke='ink', sw=2, tip=tip)
            else:
                c.circle(x, y, 5, fill=ZONE_ROLE[z], stroke='bg', sw=1.5, tip=tip)
            # leader from the dot's edge to the label when the label sits away from it
            gap = math.hypot(dx, dy)
            if gap > 18:
                ex = tx - (4 if an == 'start' else -4 if an == 'end' else 0)
                c.line(x, y, ex, ty, stroke='axis', sw=1)
            fill = 'hl-ink' if story else 'ink'
            wt = 700 if story else 500
            if not nar:
                fh = 11
                fw = fh * 4 / 3
                if an == 'start':
                    c.flag(flag, tx, ty - fh / 2, fh)
                    c.text(tx + fw + 5, ty, name, 13.5, wt, fill, 'start', 'middle', halo=True)
                else:
                    w = c.measure(name, 13.5, wt)
                    c.flag(flag, tx - w - 5 - fw, ty - fh / 2, fh)
                    c.text(tx, ty, name, 13.5, wt, fill, 'end', 'middle', halo=True)
            else:
                c.text(tx, ty, name, 13, wt, fill, an, 'middle', halo=True)
        return c.maxy + 4

    def table(self, lang):
        head = (['Economy', 'Own interest rates (R)', 'Open capital flows (K)', 'Stable exchange rate (S)', 'Zone']
                if lang == 'en' else
                ['Negara', 'Suku bunga sendiri (R)', 'Arus modal bebas (K)', 'Kurs stabil (S)', 'Zona'])
        zn = {'en': {'K': 'Capital controls', 'S': 'Free float', 'R': 'Peg'},
              'id': {'K': 'Kontrol modal', 'S': 'Mengambang bebas', 'R': 'Kurs dipatok'}}[lang]
        rows = []
        for key, en, idn, sen, sid, flag, (r, k, s) in ECON:
            f = (lambda v: number(v, 2, lang))
            rows.append([en if lang == 'en' else idn, f(r), f(k), f(s), zn[zone_of((r, k, s))]])
        return head, rows

    def value_labels(self):
        return []


def apex_y(top):
    return top[1]


FIG = Figure(
    'mtr-pi-trilemma-triangle',
    title={'en': 'Every economy sits near two corners; Indonesia tries the middle',
           'id': 'Setiap negara hanya bisa dekat ke dua sudut, Indonesia di tengah'},
    subtitle={'en': 'Closer to a corner means more of that goal; positions are estimates',
              'id': 'Makin dekat ke sebuah sudut, makin besar porsi tujuan itu; posisi berupa perkiraan'},
    source='refs',
    alt={'en': 'Triangle diagram of the monetary trilemma with corners for own interest rates, a stable exchange rate and open capital flows. Ten economies are placed by estimate: the United States, Japan and Australia sit on the free-float side; China and India on the capital-controls side; Singapore, Denmark, Saudi Arabia and Hong Kong on the peg side. Indonesia sits near the middle, trying to keep a bit of all three.',
         'id': 'Diagram segitiga trilema moneter dengan sudut suku bunga sendiri, kurs stabil, dan arus modal bebas. Sepuluh negara diletakkan berdasarkan perkiraan: Amerika Serikat, Jepang, dan Australia di sisi mengambang bebas; China dan India di sisi kontrol modal; Singapura, Denmark, Arab Saudi, dan Hong Kong di sisi kurs dipatok. Indonesia berada dekat tengah, mencoba mempertahankan sedikit dari ketiganya.'},
    kind='diagram',
    review={
        'type': 'A ternary (barycentric) triangle: three goals that trade off against each other, each economy a point whose distance to a corner is its weight on that goal. No chart component fits three weights summing to 1, so it is drawn on the canvas.',
        'audience': 'General readers: corner and zone names are plain words, no abbreviations on the figure; the weights R, K, S appear only in the data table and hover text.',
        'transparency': 'All ten economies the post discusses are shown, none left out. Positions are estimates, said in the subtitle; the three zones are the regions where one weight is the smallest.',
        'standalone': 'Title, subtitle, three named corners, three named zones and the labelled economies tell the whole story.',
        'outliers': 'Indonesia is the story point (highlight colour, larger outlined marker, bold name) inside the dashed middle-ground circle; the rest are context in their zone colour.',
        'legend': 'no key: corners, zones and economies are named directly',
        'units': 'weights between 0 and 1 that sum to 1 per economy; no unit',
        'source': "positions are the author's estimates guided by the IMF AREAER de facto exchange-rate classes and the Chinn-Ito capital-openness index; the data table lists each economy with its three weights",
        'cvd': 'zone tints are low-opacity and every zone and point is named directly; colour is never the only cue',
    },
)
FIG.add(Trilemma())

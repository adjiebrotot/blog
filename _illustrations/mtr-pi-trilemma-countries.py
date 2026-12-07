"""The monetary trilemma for 80 economies, with a switcher by region, income group, political
regime and membership: the complete version of mtr-pi-trilemma-triangle.

Every economy is placed by one rule from two published inputs, the same two the first triangle
was guided by:
  * the IMF's de facto exchange-rate arrangement (AREAER 2023, as of 30 April 2023), turned into
    a raw score for a stable exchange rate s;
  * the Chinn-Ito capital-openness index for 2023, ka_open from 0 to 1.
  raw k = 0.1 + 0.7 * ka_open                        (open capital flows)
  raw r = 1 - s * (0.5 + 0.5 * ka_open)              (own interest rates: lost to a peg, the more so
                                                       the more open the capital account)
  R, K, S = r, k, s divided by their sum.
The class scores and the constants were fitted by least squares to the author's ten positions in
the first triangle, so the two figures read alike; with the same rule for everyone, two
economies with the same inputs share a point (Indonesia, Malaysia, Thailand, Colombia).
Euro-area members: AREAER files the euro itself under free floating; a member's own currency is
the union's, so a member counts as fixed (s as for a peg) with its own Chinn-Ito value.
Luxembourg has no Chinn-Ito value; it takes 1.00, the value of the other founding members.
Bulgaria joined the euro on 1 January 2026 and is placed as a member. Iraq (OPEC) is left out:
its last Chinn-Ito value is for 2002.

Groups: regions are Pew Research Center's (2025), with North America and Latin America and the
Caribbean combined as the Americas; income groups the World Bank's for FY2027 (2025 GNI per
capita); political regimes the EIU Democracy Index 2025; memberships as of December 2026 (OPEC
without the UAE, which left on 1 May 2026; BRICS+ the ten full members, without Saudi Arabia,
which has not confirmed; tax havens the six major ones named in the post).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa
from pi.fmt import number
from pi import metrics
from pi.canvas import seg_box

# (iso3, en, id, short en, short id, Pew region, World Bank income FY27, EIU 2025 regime,
#  EIU 2025 score, AREAER 2023 de facto class, Chinn-Ito 2023, memberships)
ECON = [
    ('ARG', 'Argentina', 'Argentina', 'Argentina', 'Argentina', 'am', 'UM', 'flawed', 6.89, 'crawlpeg', 0.16, ('g20',)),
    ('AUS', 'Australia', 'Australia', 'Australia', 'Australia', 'apac', 'H', 'full', 8.85, 'ff', 1.0, ('g20', 'oecd')),
    ('BRA', 'Brazil', 'Brasil', 'Brazil', 'Brasil', 'am', 'UM', 'flawed', 6.76, 'fl', 0.16, ('g20', 'brics')),
    ('CAN', 'Canada', 'Kanada', 'Canada', 'Kanada', 'am', 'H', 'full', 9.08, 'ff', 1.0, ('g7', 'g20', 'oecd')),
    ('CHN', 'China', 'China', 'China', 'China', 'apac', 'UM', 'auth', 2.24, 'om', 0.16, ('g20', 'brics')),
    ('IND', 'India', 'India', 'India', 'India', 'apac', 'LM', 'flawed', 6.96, 'fl', 0.16, ('g20', 'brics')),
    ('IDN', 'Indonesia', 'Indonesia', 'Indonesia', 'Indonesia', 'apac', 'UM', 'flawed', 6.37, 'fl', 0.42, ('g20', 'brics')),
    ('JPN', 'Japan', 'Jepang', 'Japan', 'Jepang', 'apac', 'H', 'full', 8.85, 'ff', 1.0, ('g7', 'g20', 'oecd')),
    ('KOR', 'South Korea', 'Korea Selatan', 'S. Korea', 'Korea Selatan', 'apac', 'H', 'flawed', 7.75, 'fl', 1.0, ('g20', 'oecd')),
    ('MEX', 'Mexico', 'Meksiko', 'Mexico', 'Meksiko', 'am', 'UM', 'hybrid', 5.4, 'ff', 0.7, ('g20', 'oecd')),
    ('RUS', 'Russia', 'Rusia', 'Russia', 'Rusia', 'eu', 'H', 'auth', 2.03, 'ff', 0.16, ('g20', 'brics')),
    ('SAU', 'Saudi Arabia', 'Arab Saudi', 'Saudi', 'Saudi', 'mena', 'H', 'auth', 2.08, 'cpeg', 0.7, ('g20', 'opec')),
    ('ZAF', 'South Africa', 'Afrika Selatan', 'S. Africa', 'Afrika Selatan', 'ssa', 'UM', 'flawed', 7.16, 'fl', 0.16, ('g20', 'brics')),
    ('TUR', 'Türkiye', 'Turki', 'Türkiye', 'Turki', 'apac', 'UM', 'hybrid', 4.26, 'crawl', 0.16, ('g20', 'oecd')),
    ('GBR', 'United Kingdom', 'Inggris', 'UK', 'Inggris', 'eu', 'H', 'full', 8.34, 'ff', 1.0, ('g7', 'g20', 'oecd')),
    ('USA', 'United States', 'Amerika Serikat', 'US', 'AS', 'am', 'H', 'flawed', 7.65, 'ff', 1.0, ('g7', 'g20', 'oecd')),
    ('CHL', 'Chile', 'Chile', 'Chile', 'Chile', 'am', 'H', 'flawed', 7.97, 'fl', 0.7, ('oecd',)),
    ('COL', 'Colombia', 'Kolombia', 'Colombia', 'Kolombia', 'am', 'UM', 'flawed', 6.04, 'fl', 0.42, ('oecd',)),
    ('CRI', 'Costa Rica', 'Kosta Rika', 'Costa Rica', 'Kosta Rika', 'am', 'H', 'full', 8.29, 'fl', 1.0, ('oecd',)),
    ('CZE', 'Czechia', 'Ceko', 'Czechia', 'Ceko', 'eu', 'H', 'full', 8.15, 'fl', 1.0, ('oecd',)),
    ('DNK', 'Denmark', 'Denmark', 'Denmark', 'Denmark', 'eu', 'H', 'full', 9.42, 'cpeg', 1.0, ('oecd',)),
    ('HUN', 'Hungary', 'Hungaria', 'Hungary', 'Hungaria', 'eu', 'H', 'flawed', 6.58, 'fl', 1.0, ('oecd',)),
    ('ISL', 'Iceland', 'Islandia', 'Iceland', 'Islandia', 'eu', 'H', 'full', 9.38, 'fl', 1.0, ('oecd',)),
    ('ISR', 'Israel', 'Israel', 'Israel', 'Israel', 'mena', 'H', 'flawed', 7.8, 'fl', 1.0, ('oecd',)),
    ('NZL', 'New Zealand', 'Selandia Baru', 'NZ', 'Selandia Baru', 'apac', 'H', 'full', 9.62, 'fl', 1.0, ('oecd',)),
    ('NOR', 'Norway', 'Norwegia', 'Norway', 'Norwegia', 'eu', 'H', 'full', 9.81, 'ff', 1.0, ('oecd',)),
    ('POL', 'Poland', 'Polandia', 'Poland', 'Polandia', 'eu', 'H', 'flawed', 7.65, 'ff', 0.7, ('oecd',)),
    ('SWE', 'Sweden', 'Swedia', 'Sweden', 'Swedia', 'eu', 'H', 'full', 9.35, 'ff', 1.0, ('oecd',)),
    ('CHE', 'Switzerland', 'Swiss', 'Switzerland', 'Swiss', 'eu', 'H', 'full', 9.32, 'fl', 1.0, ('oecd', 'haven')),
    ('DZA', 'Algeria', 'Aljazair', 'Algeria', 'Aljazair', 'mena', 'UM', 'auth', 3.55, 'crawl', 0.16, ('opec',)),
    ('COG', 'Republic of the Congo', 'Republik Kongo', 'Congo', 'Kongo', 'ssa', 'LM', 'auth', 2.79, 'cpeg', 0.16, ('opec',)),
    ('GNQ', 'Equatorial Guinea', 'Guinea Khatulistiwa', 'Eq. Guinea', 'Guinea Khatulistiwa', 'ssa', 'UM', 'auth', 1.92, 'cpeg', 0.16, ('opec',)),
    ('GAB', 'Gabon', 'Gabon', 'Gabon', 'Gabon', 'ssa', 'UM', 'auth', 3.49, 'cpeg', 0.16, ('opec',)),
    ('IRN', 'Iran', 'Iran', 'Iran', 'Iran', 'apac', 'UM', 'auth', 1.96, 'om', 0.0, ('opec', 'brics')),
    ('KWT', 'Kuwait', 'Kuwait', 'Kuwait', 'Kuwait', 'mena', 'H', 'auth', 2.78, 'om', 0.7, ('opec',)),
    ('LBY', 'Libya', 'Libya', 'Libya', 'Libya', 'mena', 'UM', 'auth', 2.31, 'cpeg', 0.16, ('opec',)),
    ('NGA', 'Nigeria', 'Nigeria', 'Nigeria', 'Nigeria', 'ssa', 'LM', 'hybrid', 4.1, 'crawl', 0.3, ('opec',)),
    ('ARE', 'United Arab Emirates', 'Uni Emirat Arab', 'UAE', 'UEA', 'mena', 'H', 'auth', 3.18, 'cpeg', 1.0, ('brics',)),
    ('VEN', 'Venezuela', 'Venezuela', 'Venezuela', 'Venezuela', 'am', 'LM', 'auth', 2.13, 'om', 0.0, ('opec',)),
    ('EGY', 'Egypt', 'Mesir', 'Egypt', 'Mesir', 'mena', 'LM', 'auth', 2.79, 'crawl', 0.42, ('brics',)),
    ('ETH', 'Ethiopia', 'Etiopia', 'Ethiopia', 'Etiopia', 'ssa', 'L', 'auth', 3.13, 'crawl', 0.16, ('brics',)),
    ('SGP', 'Singapore', 'Singapura', 'Singapore', 'Singapura', 'apac', 'H', 'flawed', 6.18, 'crawl', 1.0, ('haven',)),
    ('HKG', 'Hong Kong', 'Hong Kong', 'Hong Kong', 'Hong Kong', 'apac', 'H', 'hybrid', 5.03, 'cb', 1.0, ('haven',)),
    ('MYS', 'Malaysia', 'Malaysia', 'Malaysia', 'Malaysia', 'apac', 'UM', 'flawed', 7.11, 'fl', 0.42, ()),
    ('THA', 'Thailand', 'Thailand', 'Thailand', 'Thailand', 'apac', 'UM', 'flawed', 6.59, 'fl', 0.42, ()),
    ('PHL', 'Philippines', 'Filipina', 'Philippines', 'Filipina', 'apac', 'UM', 'flawed', 6.31, 'fl', 0.45, ()),
    ('VNM', 'Vietnam', 'Vietnam', 'Vietnam', 'Vietnam', 'apac', 'UM', 'auth', 2.62, 'stab', 0.42, ()),
    ('PAK', 'Pakistan', 'Pakistan', 'Pakistan', 'Pakistan', 'apac', 'LM', 'auth', 2.44, 'om', 0.16, ()),
    ('BGD', 'Bangladesh', 'Bangladesh', 'Bangladesh', 'Bangladesh', 'apac', 'LM', 'hybrid', 4.27, 'om', 0.16, ()),
    ('KEN', 'Kenya', 'Kenya', 'Kenya', 'Kenya', 'ssa', 'LM', 'hybrid', 5.05, 'crawl', 0.7, ()),
    ('GHA', 'Ghana', 'Ghana', 'Ghana', 'Ghana', 'ssa', 'LM', 'flawed', 6.24, 'om', 0.0, ()),
    ('UGA', 'Uganda', 'Uganda', 'Uganda', 'Uganda', 'ssa', 'L', 'hybrid', 4.31, 'fl', 0.74, ()),
    ('MOZ', 'Mozambique', 'Mozambik', 'Mozambique', 'Mozambik', 'ssa', 'L', 'auth', 3.38, 'stab', 0.16, ()),
    ('QAT', 'Qatar', 'Qatar', 'Qatar', 'Qatar', 'mena', 'H', 'auth', 3.17, 'cpeg', 1.0, ()),
    ('PER', 'Peru', 'Peru', 'Peru', 'Peru', 'am', 'UM', 'hybrid', 5.88, 'fl', 1.0, ()),
    ('MDG', 'Madagascar', 'Madagaskar', 'Madagascar', 'Madagaskar', 'ssa', 'L', 'hybrid', 5.06, 'fl', 0.16, ()),
    ('MWI', 'Malawi', 'Malawi', 'Malawi', 'Malawi', 'ssa', 'L', 'flawed', 6.1, 'stab', 0.16, ()),
    ('NER', 'Niger', 'Niger', 'Niger', 'Niger', 'ssa', 'L', 'auth', 1.95, 'cpeg', 0.16, ()),
    ('RWA', 'Rwanda', 'Rwanda', 'Rwanda', 'Rwanda', 'ssa', 'L', 'auth', 3.34, 'crawl', 0.74, ()),
    ('AUT', 'Austria', 'Austria', 'Austria', 'Austria', 'eu', 'H', 'full', 8.42, 'euro', 1.0, ('oecd',)),
    ('BEL', 'Belgium', 'Belgia', 'Belgium', 'Belgia', 'eu', 'H', 'flawed', 7.77, 'euro', 1.0, ('oecd',)),
    ('BGR', 'Bulgaria', 'Bulgaria', 'Bulgaria', 'Bulgaria', 'eu', 'H', 'flawed', 6.34, 'euro', 0.45, ()),
    ('HRV', 'Croatia', 'Kroasia', 'Croatia', 'Kroasia', 'eu', 'H', 'flawed', 6.5, 'euro', 0.7, ()),
    ('CYP', 'Cyprus', 'Siprus', 'Cyprus', 'Siprus', 'apac', 'H', 'flawed', 7.45, 'euro', 1.0, ()),
    ('EST', 'Estonia', 'Estonia', 'Estonia', 'Estonia', 'eu', 'H', 'full', 8.07, 'euro', 1.0, ('oecd',)),
    ('FIN', 'Finland', 'Finlandia', 'Finland', 'Finlandia', 'eu', 'H', 'full', 9.37, 'euro', 1.0, ('oecd',)),
    ('FRA', 'France', 'Prancis', 'France', 'Prancis', 'eu', 'H', 'full', 8.05, 'euro', 1.0, ('g7', 'g20', 'oecd')),
    ('DEU', 'Germany', 'Jerman', 'Germany', 'Jerman', 'eu', 'H', 'full', 8.73, 'euro', 1.0, ('g7', 'g20', 'oecd')),
    ('GRC', 'Greece', 'Yunani', 'Greece', 'Yunani', 'eu', 'H', 'full', 8.07, 'euro', 1.0, ('oecd',)),
    ('IRL', 'Ireland', 'Irlandia', 'Ireland', 'Irlandia', 'eu', 'H', 'full', 9.33, 'euro', 1.0, ('oecd', 'haven')),
    ('ITA', 'Italy', 'Italia', 'Italy', 'Italia', 'eu', 'H', 'flawed', 7.58, 'euro', 1.0, ('g7', 'g20', 'oecd')),
    ('LVA', 'Latvia', 'Latvia', 'Latvia', 'Latvia', 'eu', 'H', 'flawed', 7.73, 'euro', 1.0, ('oecd',)),
    ('LTU', 'Lithuania', 'Lituania', 'Lithuania', 'Lituania', 'eu', 'H', 'flawed', 7.55, 'euro', 1.0, ('oecd',)),
    ('LUX', 'Luxembourg', 'Luksemburg', 'Luxembourg', 'Luksemburg', 'eu', 'H', 'full', 9.08, 'euro', 1.0, ('oecd', 'haven')),
    ('MLT', 'Malta', 'Malta', 'Malta', 'Malta', 'eu', 'H', 'flawed', 7.93, 'euro', 1.0, ()),
    ('NLD', 'Netherlands', 'Belanda', 'Netherlands', 'Belanda', 'eu', 'H', 'full', 8.93, 'euro', 1.0, ('oecd', 'haven')),
    ('PRT', 'Portugal', 'Portugal', 'Portugal', 'Portugal', 'eu', 'H', 'full', 8.28, 'euro', 1.0, ('oecd',)),
    ('SVK', 'Slovakia', 'Slovakia', 'Slovakia', 'Slovakia', 'eu', 'H', 'flawed', 6.94, 'euro', 0.51, ('oecd',)),
    ('SVN', 'Slovenia', 'Slovenia', 'Slovenia', 'Slovenia', 'eu', 'H', 'flawed', 7.82, 'euro', 0.7, ('oecd',)),
    ('ESP', 'Spain', 'Spanyol', 'Spain', 'Spanyol', 'eu', 'H', 'full', 8.2, 'euro', 1.0, ('oecd',)),
]

# AREAER 2023 de facto class -> raw score for a stable exchange rate (fitted, see the docstring)
S_CLASS = {'ff': 0.15, 'fl': 0.50, 'om': 0.60, 'crawl': 0.80, 'crawlpeg': 0.80, 'stab': 0.90,
           'cpeg': 1.0, 'cb': 1.0, 'euro': 1.0}
CLASS_NAME = {
    'ff': {'en': 'Free floating', 'id': 'Free floating'},
    'fl': {'en': 'Floating', 'id': 'Floating'},
    'om': {'en': 'Other managed', 'id': 'Other managed'},
    'crawl': {'en': 'Crawl-like', 'id': 'Crawl-like'},
    'crawlpeg': {'en': 'Crawling peg', 'id': 'Crawling peg'},
    'stab': {'en': 'Stabilized', 'id': 'Stabilized'},
    'cpeg': {'en': 'Conventional peg', 'id': 'Conventional peg'},
    'cb': {'en': 'Currency board', 'id': 'Currency board'},
    'euro': {'en': 'Euro-area member', 'id': 'Anggota zona euro'},
}


def rks(cls, ka):
    s = S_CLASS[cls]
    k = 0.1 + 0.7 * ka
    r = 1 - s * (0.5 + 0.5 * ka)
    t = r + k + s
    return (round(r / t, 2), round(k / t, 2), round(s / t, 2))


GROUPS = [
    {'key': 'r', 'label': {'en': 'Region', 'id': 'Kawasan'}, 'field': 5, 'items': [
        ('apac', {'en': 'Asia-Pacific', 'id': 'Asia-Pasifik'}),
        ('mena', {'en': 'Middle East & North Africa', 'id': 'Timur Tengah & Afrika Utara'}),
        ('eu', {'en': 'Europe', 'id': 'Eropa'}),
        ('ssa', {'en': 'Sub-Saharan Africa', 'id': 'Afrika Sub-Sahara'}),
        ('am', {'en': 'Americas', 'id': 'Amerika'})]},
    {'key': 'i', 'label': {'en': 'Income group', 'id': 'Kelompok pendapatan'}, 'field': 6, 'items': [
        ('L', {'en': 'Low income', 'id': 'Rendah'}),
        ('LM', {'en': 'Lower-middle income', 'id': 'Menengah bawah'}),
        ('UM', {'en': 'Upper-middle income', 'id': 'Menengah atas'}),
        ('H', {'en': 'High income', 'id': 'Tinggi'})]},
    {'key': 'd', 'label': {'en': 'Political regime', 'id': 'Rezim politik'}, 'field': 7, 'items': [
        ('full', {'en': 'Full democracy', 'id': 'Demokrasi penuh'}),
        ('flawed', {'en': 'Flawed democracy', 'id': 'Demokrasi cacat'}),
        ('hybrid', {'en': 'Hybrid regime', 'id': 'Rezim hibrida'}),
        ('auth', {'en': 'Authoritarian', 'id': 'Otoriter'})]},
    {'key': 'm', 'label': {'en': 'Membership', 'id': 'Keanggotaan'}, 'field': 11, 'items': [
        ('g7', 'G7'), ('g20', 'G20'), ('opec', 'OPEC'), ('brics', 'BRICS+'), ('oecd', 'OECD'),
        ('haven', {'en': 'Tax havens', 'id': 'Surga pajak'})]},
]


def members(group, item):
    f = group['field']
    return [e for e in ECON if (item in e[f] if isinstance(e[f], tuple) else e[f] == item)]


VIEWS = [{'key': g['key'], 'label': g['label'],
          'items': [(f'{g["key"]}:{k}', lab, len(members(g, k))) for k, lab in g['items']]} for g in GROUPS]

ZONE_ROLE = {'K': 'gold', 'S': 'a', 'R': 'teal'}
# the three weights in hover text, in words (R, K, S appear only as table headings, explained there)
TIP_W = {'en': ('own rates', 'open capital', 'stable rate'),
         'id': ('suku bunga sendiri', 'arus modal', 'kurs stabil')}
ZONE_TEXT = {
    'K': {'en': 'Capital-controls zone: gives up open capital', 'id': 'Kontrol modal: melepas arus modal bebas'},
    'S': {'en': 'Free-float zone: gives up a stable currency', 'id': 'Free-floating: melepas kurs yang stabil'},
    'R': {'en': 'Peg zone: gives up own interest rates', 'id': 'Kurs dipatok: melepas suku bunga sendiri'},
}
MIDDLE = {'en': 'middle ground', 'id': 'jalan tengah'}
CORNER = {
    'R': ({'en': 'Own interest rates', 'id': 'Suku bunga sendiri'},
          {'en': '(monetary independence)', 'id': '(kebijakan moneter mandiri)'}),
    'S': ({'en': 'Stable exchange rate', 'id': 'Kurs stabil'}, None),
    'K': ({'en': 'Open capital flows', 'id': 'Arus modal bebas'}, None),
}
DISTS = (4, 12, 22, 34, 48, 64, 82, 104, 128, 156, 186, 220)
EURO_N = {'en': '{n} euro-area members', 'id': '{n} anggota zona euro'}


def geom(c):
    if c.narrow:
        side, cx, apex = 240.0, c.W / 2, 62.0
    else:
        side, cx, apex = 440.0, c.W / 2, 66.0
    h = side * math.sqrt(3) / 2
    return side, h, (cx, apex), (cx - side / 2, apex + h), (cx + side / 2, apex + h)


def pt(c, w):
    side, h, top, bl, br = geom(c)
    r, k, s = w
    return (r * top[0] + k * br[0] + s * bl[0], r * top[1] + k * br[1] + s * bl[1])


def zone_of(w):
    r, k, s = w
    m = min(r, k, s)
    return 'R' if m == r else 'K' if m == k else 'S'


def points():
    """Economies that share a position share a point: {weights: [economy, ...]}."""
    out = {}
    for e in ECON:
        out.setdefault(rks(e[9], e[10]), []).append(e)
    return out


class Countries(Component):
    def background(self, c, lang):
        self.key_y = 0
        side, h, top, bl, br = geom(c)
        cen = ((top[0] + bl[0] + br[0]) / 3, (top[1] + bl[1] + br[1]) / 3)
        nar = c.narrow
        for key, (p, q) in {'K': (top, bl), 'S': (top, br), 'R': (bl, br)}.items():
            c.polygon([cen, p, q], fill=ZONE_ROLE[key], op=0.16, tip=tr(ZONE_TEXT[key], lang))
        for p in (top, bl, br):
            c.line(cen[0], cen[1], p[0], p[1], stroke='axis', sw=1, op=0.55)
        c.polygon([top, bl, br], fill='none', stroke='axis', sw=1.5)
        rad = side * (0.15 if nar else 0.145)
        d = (f'M{cen[0] - rad:.1f} {cen[1]:.1f}a{rad:.1f} {rad:.1f} 0 1 0 {2 * rad:.1f} 0a{rad:.1f} {rad:.1f} 0 1 0 -{2 * rad:.1f} 0Z')
        c.path(d, fill='none', stroke='ink', sw=1.25, dash='5 4', tip=tr(MIDDLE, lang),
               bbox=(cen[0] - rad, cen[1] - rad, cen[0] + rad, cen[1] + rad))
        t1, t2 = CORNER['R']
        b = c.text(top[0], top[1] - 10, tr(t2, lang), 13, 400, 'label', 'middle', 'bottom', kind='note')
        c.text(top[0], b[1] - 1, tr(t1, lang), 14, 700, 'ink', 'middle', 'bottom', kind='label')
        yb = bl[1]
        if nar:
            c.text(2, yb + 10, tr(CORNER['S'][0], lang), 14, 700, 'ink', 'start', 'top', max_w=112)
            c.text(c.W - 2, yb + 10, tr(CORNER['K'][0], lang), 14, 700, 'ink', 'end', 'top', max_w=112)
            zl = {}
        else:
            c.text(bl[0], yb + 12, tr(CORNER['S'][0], lang), 14, 700, 'ink', 'middle', 'top', max_w=200)
            c.text(br[0], yb + 12, tr(CORNER['K'][0], lang), 14, 700, 'ink', 'middle', 'top', max_w=200)
            zl = {'K': (4, top[1] + 6, 'start', 150), 'S': (c.W - 4, top[1] + 6, 'end', 150)}
        for key, (x, y, an, mw) in zl.items():
            c.text(x, y, tr(ZONE_TEXT[key], lang), 13, 600, ZONE_ROLE[key] + '-ink', an, 'top', max_w=mw, kind='label')
        if nar:
            # on a phone the zone names sit under the triangle, leaving its sides to the labels
            yy = yb + 56
            for key in ('K', 'S', 'R'):
                b = c.text(c.W / 2, yy, tr(ZONE_TEXT[key], lang), 13, 600, ZONE_ROLE[key] + '-ink', 'middle', 'top',
                           max_w=270)
                yy = b[3] + 4
            w = metrics.width(tr(MIDDLE, lang), 13, 400) + 30
            x0 = c.W / 2 - w / 2
            c.line(x0, yy + 7, x0 + 24, yy + 7, stroke='ink', sw=1.25, dash='5 4')
            b = c.text(x0 + 30, yy, tr(MIDDLE, lang), 13, 400, 'label', 'start', 'top', kind='note')
            self.key_y = b[3] + 14
        else:
            c.text(c.W / 2, yb + 12, tr(ZONE_TEXT['R'], lang), 13, 600, 'teal-ink', 'middle', 'top', max_w=230)
        if nar:
            pass   # on a phone the dashed circle is named in the lines under the triangle
        else:
            c.text(cen[0] - rad * 0.71 - 4, cen[1] - rad * 0.71 - 2, tr(MIDDLE, lang), 13, 400, 'label', 'end',
                   'bottom', kind='note', halo=True)
        # every point, faint, in every view: the whole field stays visible behind the picked group
        for w in points():
            x, y = pt(c, w)
            c.circle(x, y, 2.6, fill='axis', op=0.9)
            c.marks.pop()   # labels may sit over a faint point; its halo keeps both readable

    def names(self, econ, lang, nar):
        """Label lines for one point in one view: Indonesia on its own line, five or more euro members counted."""
        i = 3 if nar else 1
        if lang == 'id':
            i += 1
        story = [e for e in econ if e[0] == 'IDN']
        euro = [e for e in econ if e[9] == 'euro']
        rest = [e for e in econ if e[0] != 'IDN' and (e[9] != 'euro' or len(euro) < 5)]
        words = [e[i] for e in rest]
        if len(euro) >= 5:
            words.insert(0, tr(EURO_N, lang).format(n=len(euro)))
        return [e[i] for e in story], ', '.join(words)

    def draw(self, c, lang, y0):
        self.background(c, lang)
        nar = c.narrow
        side, h, top, bl, br = geom(c)
        cen = ((top[0] + bl[0] + br[0]) / 3, (top[1] + bl[1] + br[1]) / 3)
        size = 12.5 if nar else 13
        mw = 118 if nar else 190
        pts = points()
        for g in GROUPS:
            for item, _ in g['items']:
                key = f'{g["key"]}:{item}'
                mem = {e[0] for e in members(g, item)}
                here = [(w, [e for e in es if e[0] in mem]) for w, es in pts.items()]
                here = [(w, es) for w, es in here if es]
                with c.view(key):
                    drawn = []
                    for w, es in here:
                        x, y = pt(c, w)
                        story = any(e[0] == 'IDN' for e in es)
                        r = (5 + 1.4 * (math.sqrt(len(es)) - 1)) * (0.85 if nar else 1)
                        nm = ', '.join(e[3 if nar else 1] if lang == 'en' else e[4 if nar else 2] for e in es)
                        tw = TIP_W[lang]
                        tip = f'{nm}: ' + ', '.join(f'{tw[i]} {number(w[i], 2, lang)}' for i in range(3))
                        if story:
                            c.circle(x, y, r + 1.5, fill='hl', stroke='ink', sw=2, tip=tip)
                        else:
                            c.circle(x, y, r, fill=ZONE_ROLE[zone_of(w)], stroke='bg', sw=1.5, tip=tip)
                        drawn.append((w, es, x, y, r))
                    # wide: the points with the most names first, they need the most room; phone: the
                    # fewest first, so single names stay beside their points
                    order = sorted(drawn, key=lambda d: (not any(e[0] == 'IDN' for e in d[1]),
                                                         len(d[1]) * (1 if nar else -1)))
                    keyed = [d for d in order if not self.label(c, lang, d[1], d[2], d[3], d[4], size, mw, cen)]
                    self.key(c, lang, keyed, size, cen)
        return c.maxy + 4

    def key(self, c, lang, keyed, size, cen):
        """Phone only: number the points whose names did not fit beside them (top to bottom), and
        list the names under the triangle."""
        y = self.key_y
        for n, (w, es, x, py, r) in enumerate(sorted(keyed, key=lambda d: (round(d[3]), d[2])), 1):
            tag = str(n)
            tw = metrics.width(tag, size, 700)
            got = self.place(c, x, py, r, tw, size, cen, (2, 6, 12, 20), (True, False))
            if not got:
                raise RuntimeError(f'no room for number {n} in view {c.cur_view}')
            self.put(c, x, py, r, got[0], got[1], [(tag, 700, 'ink')], size)
            c.text(2, y, tag, size, 700, 'ink', 'start', 'top')
            lines = self.lines(es, lang, size, c.W - 24, True)
            for text, wt, fill in lines:
                b = c.text(20, y, text, size, wt, fill, 'start', 'top')
                y = b[3] + 2
            y += 4

    def place(self, c, x, y, r, bw, bh, cen, dists, modes):
        """Find a box of bw x bh next to the point (x, y, radius r): outward from the triangle's centre
        first, then round the clock, nearer before farther. Returns (box, leader end) or None."""
        out = math.degrees(math.atan2(y - cen[1], x - cen[0]))
        angs = sorted(range(0, 360, 15), key=lambda a: abs((out - a + 180) % 360 - 180))
        own = lambda m: m[0] <= x <= m[2] and m[1] <= y <= m[3]
        view_marks = [m for i, m in enumerate(c.marks) if c.mark_views.get(i, c.cur_view) == c.cur_view]
        for strict in modes:
            for dist in dists:
                for a in angs:
                    t = math.radians(a)
                    dx, dy = math.cos(t), math.sin(t)
                    ax, ay = x + dx * (r + dist), y + dy * (r + dist)
                    # the box hangs off the point on the side it moves to
                    x0, y0 = ax - bw / 2 + dx * bw / 2, ay - bh / 2 + dy * bh / 2
                    box = (x0, y0, x0 + bw, y0 + bh)
                    if box[0] < 1 or box[2] > c.W - 1 or box[1] < 1:
                        continue
                    if c.hits(box, 2, marks=False, segs=False):
                        continue
                    # clear of other points, so a name never reads as theirs; never over its own
                    gap = 7 if strict else 2
                    if any(m[0] - gap < box[2] and m[2] + gap > box[0] and m[1] - gap < box[3] and m[3] + gap > box[1]
                           for m in view_marks if not own(m)):
                        continue
                    if any(m[0] < box[2] and m[2] > box[0] and m[1] < box[3] and m[3] > box[1] for m in view_marks):
                        continue
                    ex, ey = min(max(x, box[0]), box[2]), min(max(y, box[1]), box[3])
                    if dist > 12 and strict:
                        # a leader should not cut through another label or point of the same view
                        L = math.hypot(ex - x, ey - y) or 1
                        sx, sy = x + (ex - x) / L * (r + 1), y + (ey - y) / L * (r + 1)
                        ex2, ey2 = ex - (ex - x) / L * 2, ey - (ey - y) / L * 2
                        if any(seg_box(sx, sy, ex2, ey2, tb['box']) for tb in c.texts if c._same_view(tb.get('view'))):
                            continue
                        if any(seg_box(sx, sy, ex2, ey2, m) for m in view_marks if not own(m)):
                            continue
                    return box, ((ex, ey) if dist > 12 else None)
        return None

    def lines(self, es, lang, size, mw, nar):
        story, rest = self.names(es, lang, nar)
        out = [(s_, 700, 'hl-ink') for s_ in story]
        if rest:
            out += [(ln, 500, 'ink') for ln in metrics.wrap(rest, mw, size, 500)]
        return out

    def put(self, c, x, y, r, box, end, lines, size):
        if end:
            L = math.hypot(end[0] - x, end[1] - y) or 1
            c.line(x + (end[0] - x) / L * r, y + (end[1] - y) / L * r, end[0], end[1], stroke='axis', sw=1)
        yy = box[1]
        for text, wt, fill in lines:
            c.text(box[0], yy, text, size, wt, fill, 'start', 'top', halo=True)
            yy += size * 1.25

    def label(self, c, lang, es, x, y, r, size, mw, cen):
        """Name a point beside it. On a phone only near and clean (else returns False and the point
        gets a number with its names in the key under the triangle); on a wide layout always."""
        lines = self.lines(es, lang, size, mw, c.narrow)
        bw = max(metrics.width(t, size, wt) for t, wt, _ in lines)
        bh = size * 1.25 * (len(lines) - 1) + size
        if c.narrow:
            got = self.place(c, x, y, r, bw, bh, cen, (3, 8, 14, 22), (True,))
        else:
            got = self.place(c, x, y, r, bw, bh, cen, DISTS, (True, False))
        if not got:
            if c.narrow:
                return False
            raise RuntimeError(f'no room for the label of {[e[0] for e in es]} in view {c.cur_view} ({c.layout}, {lang})')
        self.put(c, x, y, r, got[0], got[1], lines, size)
        return True

    def table(self, lang):
        head = (['Economy', 'Region', 'Income group', 'Political regime', 'Groups', 'IMF de facto class',
                 'Chinn-Ito', 'R (own rates)', 'K (open capital)', 'S (stable rate)'] if lang == 'en' else
                ['Negara', 'Kawasan', 'Kelompok pendapatan', 'Rezim politik', 'Keanggotaan',
                 'Klasifikasi kurs IMF (de facto)', 'Chinn-Ito', 'R (suku bunga sendiri)', 'K (arus modal bebas)',
                 'S (kurs stabil)'])
        lab = {g['key']: {k: tr(l, lang) for k, l in g['items']} for g in GROUPS}
        rows = []
        for e in sorted(ECON, key=lambda e: e[1] if lang == 'en' else e[2]):
            w = rks(e[9], e[10])
            rows.append([e[1] if lang == 'en' else e[2], lab['r'][e[5]], lab['i'][e[6]], lab['d'][e[7]],
                         ', '.join(lab['m'][g] for g in e[11]) or '-', tr(CLASS_NAME[e[9]], lang),
                         number(e[10], 2, lang), number(w[0], 2, lang), number(w[1], 2, lang), number(w[2], 2, lang)])
        return head, rows

    def value_labels(self):
        return []


FIG = Figure(
    'mtr-pi-trilemma-countries',
    title={'en': 'Rich democracies keep capital open; authoritarian economies mostly restrict it',
           'id': 'Negara kaya yang demokratis membuka arus modal, negara otoriter umumnya membatasinya'},
    subtitle={'en': '80 economies placed by one formula from IMF and Chinn-Ito data',
              'id': 'Posisi 80 negara dihitung dengan satu rumus dari data IMF dan Chinn-Ito'},
    source='refs',
    note={'en': 'Iraq (OPEC) is left out: its capital-openness figures stop in 2002. Each euro-area member counts as '
                'pegged, since it shares one currency with the others.',
          'id': 'Irak (anggota OPEC) tidak dimasukkan karena data keterbukaan modalnya hanya tersedia sampai 2002. '
                'Kurs setiap anggota zona euro dianggap terpatok karena mereka memakai mata uang yang sama.'},
    alt={'en': 'Triangle diagram of the monetary trilemma for 80 economies, with buttons that show one group at a time '
               'by region, income group, political regime or membership. High-income economies and full democracies sit '
               'along the open-capital side, either floating (the United States, Japan, the United Kingdom) or pegged '
               '(the euro area, Denmark, Hong Kong). Authoritarian and low-income economies mostly sit on the '
               'closed-capital side, pegged or managed (the Central African CFA franc countries, Iran, Venezuela). '
               'Indonesia shares a point with Malaysia, Thailand and Colombia near the middle.',
         'id': 'Diagram segitiga trilema moneter untuk 80 negara, dengan tombol untuk menampilkan satu kelompok negara '
               'menurut kawasan, kelompok pendapatan, rezim politik atau keanggotaan. Negara berpendapatan tinggi dan '
               'negara berdemokrasi penuh berkumpul di sisi arus modal bebas, baik yang kursnya free-floating (Amerika Serikat, '
               'Jepang, Inggris) maupun yang kursnya dipatok (zona euro, Denmark, Hong Kong). Sebagian besar negara '
               'otoriter dan berpendapatan rendah berada di sisi arus modal yang dibatasi, dengan kurs dipatok atau '
               'dikelola (negara pengguna franc CFA Afrika Tengah, Iran, Venezuela). Indonesia berada di titik yang sama '
               'dengan Malaysia, Thailand dan Kolombia, dekat ke tengah.'},
    kind='diagram',
    views=VIEWS,
    views_label={'en': 'Show economies by', 'id': 'Tampilkan negara menurut'},
    review={
        'type': 'The same ternary triangle as mtr-pi-trilemma-triangle, for 80 economies. Drawn all at once the labels '
                'would bury the points, so a switcher shows one group at a time (by region, income, regime or '
                'membership) over faint dots for every economy, so the whole field stays in view.',
        'audience': 'General readers: corners, zones, groups and names are plain words; the weights R, K, S appear '
                    'only in the hover text and the data table.',
        'transparency': 'Every economy in the requested groups is shown, plus enough others to fill each region and '
                        'income group; Iraq is the one left out (no Chinn-Ito value since 2002), said in the note. '
                        'Economies with the same two inputs share a point and a label.',
        'standalone': 'Title, subtitle, three named corners and zones, the group buttons and the labelled points '
                      'tell the story without the post.',
        'outliers': 'Indonesia is the story point (highlight colour, larger outlined marker, its own bold line) in '
                    'every view it belongs to; the other points are context in their zone colour.',
        'legend': 'no key: corners, zones and points are named directly; the buttons name the groups',
        'units': 'weights between 0 and 1 that sum to 1 per economy; no unit',
        'source': 'positions from one rule (spec docstring) on the IMF AREAER 2023 de facto class and the Chinn-Ito '
                  '2023 index, fitted to the first triangle; groups from Pew, the World Bank (FY2027), the EIU '
                  'Democracy Index 2025 and the groups themselves; the full list is in the post References',
        'cvd': 'zone tints are low-opacity and every point is named directly; colour is never the only cue',
    },
)
FIG.add(Countries())

"""ppr: GST as a share of income for two households, a worked example on stated assumptions (English post)."""
import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), '.claude', 'skills', 'procedural-illustration', 'scripts'))
from pi import *  # noqa

# Assumptions (the post states them): A earns $4,000 a month net and spends all of it;
# B earns $16,000, follows 50:30:20 and spends 80% ($12,800). For both, half of spending
# carries GST (rent, fresh food, health and education are GST-free). GST is 1/11 of a
# GST-inclusive price. A: 2,000/11 = $182 = 4.5% of income. B: 6,400/11 = $582 = 3.6%.
FIG = Figure(
    'ppr-pi-gst-share',
    title={'en': 'The household that spends everything pays a bigger share of its income in GST'},
    subtitle={'en': 'GST paid in a month as a share of net income, worked example'},
    note={'en': 'Assumptions: A earns $4,000 a month and spends it all; B earns $16,000 and spends 80%. '
                'Half of each household’s spending carries 10% GST.'},
    source='refs',
    alt={'en': 'Two horizontal bars. Household A, earning $4,000 a month and spending all of it, pays $182 of GST, '
               '4.5% of its income. Household B, earning $16,000 and saving 20%, pays $582 of GST, more dollars '
               'but only 3.6% of its income.'},
    langs=('en',),
    review={
        'type': 'Two horizontal bars: one value per household, long labels, the gap between 4.5% and 3.6% is the point.',
        'audience': 'General readers; dollars and percent only, GST named in the post.',
        'transparency': 'A worked example on stated assumptions (income, spending share, taxable share), written in the note; the GST rate (10%) is sourced in the post.',
        'standalone': 'Title, subtitle and note carry the whole example without the post.',
        'outliers': 'Household A, the subject, is highlighted; both bars carry the dollar amount too.',
        'order': 'Given order: A (the subject) first, then B.',
        'cvd': 'Bars are labelled by name and value; colour is not the only cue.',
    },
)
FIG.add(Bars([
    {'label': {'en': 'A: $4,000 a month, spends it all'}, 'value': 4.5, 'role': 'hl',
     'text': {'en': '4.5% ($182)'}},
    {'label': {'en': 'B: $16,000 a month, saves 20%'}, 'value': 3.6, 'role': 'a',
     'text': {'en': '3.6% ($582)'}},
], orient='v', narrow_orient='h', fmt={'dp': 1, 'unit': '%'}, domain=(0, 5), unit={'en': '% of income'}))
FIGS = [FIG]

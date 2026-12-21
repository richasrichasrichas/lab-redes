"""IPAM case study scenarios: REV-02 (current layout) and REV-03 (corrected layout)."""
import itertools

from labredes import SCEN, Lab
from labredes.util import fc_of

CCA = -82  # preamble detection threshold (dBm), 20 MHz


def radios(L, band):
    return [d for d in L.devs if d.kind == 'ap' and d.band == band and d.on is not False]


def heard_same_channel(L, band):
    """Pairs of radios on overlapping channels that hear each other above the CCA threshold."""
    out = []
    for a, b in itertools.combinations(radios(L, band), 2):
        close = abs(a.ch - b.ch) < 5 if band == '2.4' else a.ch == b.ch
        if close and L.rx_at(a, dict(band=band, fc=fc_of(band, a.ch)), b.x, b.y, b) > CCA:
            out.append((a.name, b.name))
    return out


for key in ('ipam-rev02', 'ipam-rev03'):
    assert key in SCEN, f'missing scenario {key}'
    L = Lab()
    L.load(SCEN[key][2])
    names = [lv['name'] for lv in L.M['levels']]
    assert names == ['Pavimento inferior', 'Pavimento superior'], names
    aps = {d.name.split(' ')[0] for d in L.devs if d.kind == 'ap'}
    assert aps == {'SUP-01', 'SUP-02', 'SUP-03', 'SUP-04', 'INF-01', 'INF-02', 'INF-03'}, aps
    assert sum(1 for d in L.devs if d.kind == 'switch') == 2
    for d in L.devs:                                  # every AP radio is cabled to its floor's switch
        if d.kind == 'ap':
            assert any(d.id in (c['a'], c['b']) for c in L.M['cables']), d.name
    assert L.ASSOC, f'{key}: no client associated'
    for _ in range(50_000):
        L.step()
    L.heat_rgba('rssi')

cur = Lab()
cur.load(SCEN['ipam-rev02'][2])
fix = Lab()
fix.load(SCEN['ipam-rev03'][2])

# REV-02: 7 radios in 2.4 GHz and every 5 GHz radio stuck in the 36-48 block
assert len(radios(cur, '2.4')) == 7
assert all(36 <= d.ch <= 48 for d in radios(cur, '5'))
assert len(heard_same_channel(cur, '2.4')) >= 4, heard_same_channel(cur, '2.4')

# REV-03: two 2.4 GHz radios off, power capped, 5 GHz spread out, guests on dual band
r24 = radios(fix, '2.4')
assert len(r24) == 5 and all(d.txp <= 9 for d in r24)
assert {d.ch for d in r24} <= {1, 6, 11}
r5 = radios(fix, '5')
assert len(r5) == 7 and len({d.ch for d in r5}) == 7
assert heard_same_channel(fix, '5') == []
assert len(heard_same_channel(fix, '2.4')) < len(heard_same_channel(cur, '2.4'))
print('ipam ok', heard_same_channel(cur, '2.4'), heard_same_channel(fix, '2.4'))

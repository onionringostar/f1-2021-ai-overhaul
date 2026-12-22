"""Tests for the zone check in build_zones.py. Needs no game files.   python tools/test_build_zones.py"""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_zones as z, bxml

ROWS = [dict(start='0.30', end='0.35', overtake_weight='0', incident_weight='3', position_confidence='high'),  # no-pass
        dict(start='0.10', end='0.15', overtake_weight='3', incident_weight='2', position_confidence='high')]  # passing spot

def track(*zones):
    root = bxml.E('TrackMarkup'); ml = bxml.E('MarkupList'); root.children.append(ml)
    ml.children += [z.new_override(*a) for a in zones]
    return root

stock = track(('stock_ban', '0.500', '0.550', 'Default', 'Disable'), ('stock_blank', '0.880', '0.920', 'Disable', ''))

def problems(*added):
    new = copy.deepcopy(stock)
    new.children[0].children += [z.new_override(*a) for a in added]
    return z.check_zones(stock, new, ROWS)

assert problems() == []                                                          # the original's own bans and blank value
assert problems(('a', '0.3000', '0.3500', 'Disable', 'Disable')) == []           # a researched no-pass section
assert problems(('a', '0.1000', '0.1500', 'Default', 'Default')) == []           # allowed stays allowed
assert len(problems(('a', '0.1000', '0.1500', 'Default', 'Pressure'))) == 2      # v9-v12: unknown word, and it bans passing
assert len(problems(('a', '0.1000', '0.1500', 'Default', 'Disable'))) == 1       # known word, wrong place
assert len(problems(('a', '0.3000', '0.4000', 'Disable', 'Disable'))) == 1       # runs past the no-pass section
assert len(problems(('a', '0.9500', '0.0500', 'Default', 'Disable'))) == 2       # across the start line
assert len(problems(('a', '0.3000', '0.3500', 'Pressure', 'Default'))) == 1      # the game drops the whole zone
print('test_build_zones: OK')

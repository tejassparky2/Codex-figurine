# Face-zone fault injection: wrong_colour.py recall (2026-12-15)

All numbers read from $W/inj/NAME/score.json, truth.json, good.json via $W/analyse_inject.py. All 4 runs exit 0, no Error/Traceback in inj/*/*.log.

## cgs_bride
| class | faults | caught | recall | findings | false alarms new | false alarms already in GOOD |
|---|---|---|---|---|---|---|
| leak | 12 | 2 | 0.17 | 34 | 6 | 26 |
| halo | 12 | 5 | 0.42 | 33 | 2 | 22 |
| jitter | 12 | 1 | 0.08 | 31 | 10 | 20 |
| strand | 12 | 1 | 0.08 | 28 | 5 | 22 |
| deleted | 3 | 0 | 0.00 | 27 | 7 | 20 |
GOOD baseline: 29 printable findings (of 434); by type: {'strand': 5, 'wrong_region': 5, 'halo': 19}

## saree_bride
| class | faults | caught | recall | findings | false alarms new | false alarms already in GOOD |
|---|---|---|---|---|---|---|
| leak | 12 | 3 | 0.25 | 119 | 7 | 107 |
| halo | 12 | 6 | 0.50 | 128 | 6 | 114 |
| jitter | 12 | 10 | 0.83 | 119 | 8 | 97 |
| strand | 12 | 2 | 0.17 | 115 | 8 | 105 |
| deleted | 4 | 1 | 0.25 | 112 | 5 | 106 |
GOOD baseline: 127 printable findings (of 910); by type: {'island': 4, 'strand': 7, 'wrong_region': 10, 'halo': 105, 'sawtooth': 1}

## saree_groom
| class | faults | caught | recall | findings | false alarms new | false alarms already in GOOD |
|---|---|---|---|---|---|---|
| leak | 12 | 6 | 0.50 | 89 | 11 | 71 |
| halo | 12 | 7 | 0.58 | 72 | 4 | 62 |
| jitter | 12 | 6 | 0.50 | 72 | 5 | 61 |
| strand | 12 | 1 | 0.08 | 72 | 3 | 68 |
| deleted | 5 | 1 | 0.20 | 73 | 4 | 68 |
GOOD baseline: 72 printable findings (of 997); by type: {'island': 2, 'strand': 5, 'wrong_region': 5, 'halo': 60}

## football
| class | faults | caught | recall | findings | false alarms new | false alarms already in GOOD |
|---|---|---|---|---|---|---|
| leak | 12 | 8 | 0.67 | 109 | 31 | 70 |
| halo | 12 | 2 | 0.17 | 113 | 33 | 77 |
| jitter | 12 | 6 | 0.50 | 97 | 20 | 71 |
| strand | 12 | 3 | 0.25 | 83 | 3 | 77 |
| deleted | 2 | 1 | 0.50 | 110 | 33 | 75 |
GOOD baseline: 83 printable findings (of 1004); by type: {'island': 2, 'strand': 9, 'wrong_region': 8, 'halo': 64}

## Combined
| class | total faults | total caught | recall |
|---|---|---|---|
| leak | 48 | 19 | 0.40 |
| halo | 48 | 20 | 0.42 |
| jitter | 48 | 23 | 0.48 |
| strand | 48 | 7 | 0.15 |
| deleted | 14 | 3 | 0.21 |
| ALL | 206 | 72 | 0.35 |

## Missed vs caught sizes (median / min / max)
| class | missed area_mm2 | caught area_mm2 | size field | missed size | caught size |
|---|---|---|---|---|---|
| leak | 1.74 / 0.26 / 6.44 (n=29) | 3.36 / 0.54 / 14.73 (n=19) | across_mm | 2.00 / 0.68 / 2.99 (n=29) | 2.23 / 1.22 / 2.99 (n=19) |
| halo | 3.25 / 1.22 / 13.52 (n=28) | 3.13 / 1.75 / 9.11 (n=20) | width_mm | 0.45 / 0.31 / 0.59 (n=28) | 0.47 / 0.32 / 0.59 (n=20) |
| jitter | 1.23 / 0.34 / 4.69 (n=25) | 1.47 / 0.28 / 5.19 (n=23) | amp_mm | 0.43 / 0.26 / 0.59 (n=25) | 0.42 / 0.25 / 0.59 (n=23) |
| strand | 0.36 / 0.26 / 0.79 (n=41) | 0.30 / 0.25 / 0.50 (n=7) | length_mm | 3.24 / 2.10 / 5.93 (n=41) | 4.39 / 3.07 / 5.03 (n=7) |
| deleted | 2.62 / 0.79 / 16.03 (n=11) | 4.74 / 1.09 / 6.37 (n=3) | area_mm2 | 2.62 / 0.79 / 16.03 (n=11) | 4.74 / 1.09 / 6.37 (n=3) |

Notes: leak missed vs caught: missed are smaller in area (median 1.74 vs 3.36 mm2), across_mm only slightly smaller. halo/jitter: no size difference (misses at all sizes). strand: missed are shorter (3.24 vs 4.39 mm) but ranges overlap (missed up to 5.93). deleted: size field = area_mm2.

# Design (ecodesign) data

`design_compare.py` compares measured heat output and COP with the manufacturer's EN 14825 / EU 811/2013 curve.
The default file is the Daikin EBLA06E3V3. For another unit:

1. Find its ecodesign data sheet (installer PDF, EPREL, product register): **Pdh (kW) and COPd at Tj = -7, +2, +7, +12 C**, for **35 C** flow and, ideally, **55 C** flow (Average climate).
2. Copy `ebla06e3v3_ecodesign.json` to `my_unit.json` and replace the numbers (keep the `points` -> `W35`/`W55` -> `"<outdoor C>"` -> `pdh_kw`, `cop` shape). W55 may be omitted: it is estimated as 0.65 x the W35 COP.
3. Set `"design_file": "design/my_unit.json"` in `config.json`.

Needs 4+ outdoor temperatures per flow point. The +2..+12 C capacities are part-load figures, so they show the unit's minimum output.

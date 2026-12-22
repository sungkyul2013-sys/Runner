"""Airports: runway / taxiway / apron vectors from Overture, plus a flat pad for each field."""
import json, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc, shapely, os
from shapely.ops import unary_union
from shapely.geometry import Polygon, LineString
from world import PIECES, SRC
OV = os.path.join(os.path.dirname(SRC), 'ov')
FIELDS = {  # id: piece, lon, lat, elevation used in game
 'haneda': ('bay', 139.785, 35.549, 6.0), 'gimpo': ('seoul', 126.795, 37.558, 9.0), 'seoulab': ('seoul', 127.113, 37.443, 19.0), 'oshima': ('oshima', 139.3602, 34.782, 32.0)}
BY = {p.name: p for p in PIECES}
def main():
    t = pq.read_table(f'{OV}/inf.parquet', columns=['geometry', 'bbox', 'names', 'subtype', 'class', 'surface'])
    t = t.filter(pc.equal(t['subtype'], 'airport')); print(t.num_rows, 'airport features')
    out = {}
    for fid, (pn, lon, lat, elev) in FIELDS.items():
        p = BY[pn]; bb = t['bbox'].combine_chunks(); x = bb.field('xmin').to_numpy(); y = bb.field('ymin').to_numpy()
        m = (abs(x-lon) < .035) & (abs(y-lat) < .03); q = t.filter(m)
        f = dict(id=fid, elev=elev, runways=[], taxi=[], apron=[], term=[], pad=[], misc={})
        shapes = []
        for r in q.to_pylist():
            g = shapely.from_wkb(r['geometry']); c = r['class']
            g = shapely.transform(g, lambda a: np.stack(p.xz(a[:, 0], a[:, 1]), 1))
            f['misc'][c] = f['misc'].get(c, 0)+1
            if c == 'runway':
                f['runways'].append(dict(name=(r['names'] or {}).get('primary'), type=g.geom_type, w=None, pts=np.round(shapely.get_coordinates(g), 1).tolist())); shapes.append(g.buffer(150))
            elif c in ('taxiway', 'taxilane') and g.geom_type == 'LineString':
                f['taxi'].append(dict(c=c, w=None, pts=np.round(np.array(g.simplify(.4).coords), 1).tolist())); shapes.append(g.buffer(60))
            elif c == 'apron' and 'Polygon' in g.geom_type:
                for pg in (g.geoms if g.geom_type.startswith('Multi') else [g]):
                    f['apron'].append(np.round(np.array(pg.simplify(.5).exterior.coords), 1).tolist()); shapes.append(pg.buffer(50))
            elif c == 'terminal' and 'Polygon' in g.geom_type:
                for pg in (g.geoms if g.geom_type.startswith('Multi') else [g]):
                    f['term'].append(np.round(np.array(pg.simplify(.5).exterior.coords), 1).tolist()); shapes.append(pg.buffer(40))
        if fid == 'oshima':                                     # not in the extract: 1800 m strip, heading 025
            cx, cz = p.xz(lon, lat); u = np.array([np.sin(np.radians(25)), -np.cos(np.radians(25))]); v = np.array([-u[1], u[0]]); c0 = np.array([cx, cz])
            L = lambda *q: np.round(np.array([c0+u*a+v*b for a, b in q]), 1).tolist()
            f['runways'].append(dict(name='Oshima', type='LineString', w=None, pts=L((-900, 0), (900, 0)))); f['taxi'].append(dict(c='taxiway', w=None, pts=L((-250, 0), (-250, 150)))); f['taxi'].append(dict(c='taxiway', w=None, pts=L((60, 0), (60, 150))))
            f['apron'].append(L((-330, 120), (140, 120), (140, 230), (-330, 230), (-330, 120))); f['pad'].append(L((-1040, -150), (1040, -150), (1040, 260), (-1040, 260), (-1040, -150)))
        if shapes:
            u = unary_union(shapes).buffer(80).buffer(-80).simplify(8)
            f['pad'] = [np.round(np.array(pg.exterior.coords), 1).tolist() for pg in (u.geoms if u.geom_type.startswith('Multi') else [u]) if pg.area > 2e4]
        out[fid] = f
        print(fid, f['misc'], 'runways', [(r['name'], r['type'], len(r['pts']), r['w']) for r in f['runways']])
    json.dump(out, open(f'{SRC}/airports.json', 'w'))
main()

"""Deterministic synthetic SVG preview; production exports fail closed."""
from html import escape
import math
from xtrust.application.synthetic_preview import demo
from xtrust.application.execution_policy import ExecutionPolicy, Operation


def synthetic_svg(view: str) -> bytes:
    result = demo(view)
    points = result['points']
    if not points or any(not math.isfinite(p[k]) for p in points for k in ('x','y')):
        raise ValueError('Invalid plot coordinates')
    xs = [p['x'] for p in points]; ys = [p['y'] for p in points]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    def scale(v, lo, hi):
        return (v-lo)/(hi-lo) if hi != lo else .5
    coords = [(60+680*scale(x,xmin,xmax), 350-260*scale(y,ymin,ymax)) for x,y in zip(xs,ys)]
    if view in ('Correlation','Normal Q-Q'):
        marks = ''.join(f'<circle cx="{x:.6f}" cy="{y:.6f}" r="3"/>' for x,y in coords)
    else:
        path = ' '.join(f'{x:.6f},{y:.6f}' for x,y in coords)
        marks = f'<polyline points="{path}" fill="none" stroke="#087e9a" stroke-width="2"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="440" viewBox="0 0 800 440">'
            f'<title>{escape(view)} — synthetic demonstration</title><rect width="800" height="440" fill="white"/>'
            f'<g font-family="sans-serif" fill="#152536"><text x="60" y="30">{escape(view)} — SYNTHETIC DEMO — NOT PROJECT DATA</text>'
            f'<path d="M60 90 V350 H740" fill="none" stroke="#152536"/>{marks}'
            f'<text x="60" y="375">{xmin:.6g}</text><text x="740" y="375" text-anchor="end">{xmax:.6g}</text>'
            f'<text x="55" y="90" text-anchor="end">{ymax:.6g}</text><text x="55" y="350" text-anchor="end">{ymin:.6g}</text>'
            f'<text x="60" y="410" font-size="10">Dataset SHA-256: {escape(result["provenance"])}</text></g></svg>').encode('utf-8')


def export_project_report(*args, **kwargs):
    ExecutionPolicy().authorize(Operation.SCIENTIFIC)

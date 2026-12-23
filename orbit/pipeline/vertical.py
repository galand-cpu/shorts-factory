"""Turn a built episode folder into its two vertical Shorts pages (1080x1920): the viewer game and the sing-along.

  python -m orbit.pipeline.vertical <episode folder>     -> rewrites index.html to portrait, writes shorts.json
The on-screen words are drawn in a 1920-wide box scaled to the phone width, so they keep their layout and stay inside."""
import json
import re
import sys
from pathlib import Path


def shorts(ep: Path) -> list:
    T = json.loads((ep / 'assets' / 'timing.json').read_text(encoding='utf-8'))
    out = []
    for kind, title in (('game', 'Can you guess? Little Orbit quiz'), ('song', 'Sing along with Little Orbit')):
        s = next((x for x in T['shots'] if x['kind'] == kind), None)
        if not s:
            continue
        a, b = s['start'], s['end']
        if b - a > 58:      # Shorts stay under a minute
            b = a + 58
        out.append({"kind": kind, "start": round(a, 3), "end": round(b, 3), "title": f"{title} | {T['title']}"})
    return out


if __name__ == '__main__':
    ep = Path(sys.argv[1])
    h = (ep / 'index.html').read_text(encoding='utf-8')
    h = h.replace('width=1920, height=1080', 'width=1080, height=1920').replace('width:1920px;height:1080px', 'width:1080px;height:1920px')
    h = h.replace('data-width="1920" data-height="1080"', 'data-width="1080" data-height="1920"')
    h = re.sub(r'<canvas id="gl" width="1920" height="1080"', '<canvas id="gl" width="1080" height="1920"', h)
    h = re.sub(r'<canvas id="hud" width="1920" height="1080"', '<canvas id="hud" width="1080" height="1920"', h)
    h = h.replace('const W=1920,H=1080,{renderAt}=init(document.getElementById(\'gl\'),W,H);',
                  "const {renderAt}=init(document.getElementById('gl'),1080,1920);const W=1920,H=1080;")
    # the overlay keeps its 1920x1080 layout, scaled to the phone width and placed in the lower-middle of the screen
    h = h.replace("function hud(t,P){c.clearRect(0,0,W,H);", "function hud(t,P){c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,1080,1920);c.setTransform(1080/1920,0,0,1080/1920,0,(1920-1080*1080/1920)/2+260);")
    assert h.count('1080,1920') >= 1 and 'setTransform' in h, 'vertical page rewrite failed'
    (ep / 'index.html').write_text(h, encoding='utf-8')
    (ep / 'shorts.json').write_text(json.dumps(shorts(ep), indent=1), encoding='utf-8')
    print(json.dumps(shorts(ep)))

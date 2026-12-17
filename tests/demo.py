#!/usr/bin/env python3
"""Try the whole app with NO camera: a fake Canon-style camera + the real server + a sample profile.

    python3 tests/demo.py        then open http://localhost:8771

Nothing here touches a real camera or your real data (it uses a temporary data folder).
"""
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["PCM_DATA"] = tempfile.mkdtemp(prefix="pcm-demo-")

import mocks  # noqa: E402
from pcm import autotune, profile  # noqa: E402

FRAMES = {}
for i in range(-12, 13):                       # the same picture from -4 to +4 stops, in thirds
    with open(os.path.join(ROOT, "tests", "demo_frames", "%d.jpg" % i), "rb") as f:
        FRAMES[i] = f.read()


def picture(s):
    """The frame the camera would see: demo_frame.jpg is ISO 1250, f/4.5, 1/60."""
    iso = autotune.number("iso", s["iso"]["value"]) or 1250
    av = autotune.number("aperture", s["av"]["value"]) or 4.5
    tv = autotune.number("shutter", s["tv"]["value"]) or 1 / 60
    stops = math.log2(iso / 1250) + 2 * math.log2(4.5 / av) + math.log2(tv * 60)
    return FRAMES[max(-12, min(12, round(stops * 3)))]


cam = mocks.canon_mock(picture)
# Starts badly set on purpose, so "Adjust for me" has something to do.
cam.settings["iso"] = {"value": "320", "ability": ["auto"] + [str(x) for x in (100, 125, 160, 200, 250, 320, 400, 500, 640, 800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 6400, 12800)]}
cam.settings["av"] = {"value": "f5.6", "ability": ["f4.5", "f5.0", "f5.6", "f6.3", "f7.1", "f8.0", "f11"]}
cam.settings["tv"] = {"value": "1/125", "ability": ["1/30", "1/50", "1/60", "1/100", "1/125", "1/250"]}
profile.save({"lang": "en", "style": "corporate_clean", "fps": 29.97, "camera": {"adapter": "canon_ccapi", "distance_cm": 220,
              "cfg": {"host": "127.0.0.1", "port": cam.port, "scheme": "http"}}, "subject": {"background_distance_cm": 160},
              "lights": [{"name": "Softbox", "role": "key", "side": "left", "azimuth_deg": 38, "height_cm": 30, "distance_cm": 100, "power_pct": 80, "kelvin": 5600, "modifier": "softbox"},
                         {"name": "Panel", "role": "fill", "side": "right", "azimuth_deg": 35, "height_cm": 10, "distance_cm": 170, "power_pct": 40, "kelvin": 5600},
                         {"name": "Hair light", "role": "back", "side": "right", "azimuth_deg": 150, "height_cm": 90, "distance_cm": 150, "power_pct": 50, "kelvin": 5600}]})
from pcm.server import serve  # noqa: E402

print("DEMO MODE — fake camera on port %d, temp data in %s" % (cam.port, os.environ["PCM_DATA"]))
serve("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8771)

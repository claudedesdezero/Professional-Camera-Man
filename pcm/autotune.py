"""Automatic exposure: one decision at a time. Pure functions, no network, no camera.

The browser measures the face on the live monitor (web/look.js), asks next_step() what to change, the server changes it,
and the browser measures again. One change per round, so every step is checked against the real picture.

Order: flicker-safe shutter and a fixed white balance first; then ISO up to a clean limit; then aperture; then the rest of
the ISO range. Lights are never moved: when the camera runs out of room, the answer is "move the light".
"""
import math
import re

GAMMA = 2.4             # same conversion the Look panel uses between picture brightness and stops
ISO_CLEAN = 3200        # go past this only when the aperture is already fully open
ISO_MAX = 6400
MAX_STEP = 2.0          # stops per round: the picture is not perfectly linear, so never jump further than this
MAX_ROUNDS = 12
MIN_FACE_RB = 0.95      # skin is redder than it is blue; a blue backdrop or an empty chair is not


def number(key, value):
    """'1/60' -> 0.01667 · 'f4.5', 'f/4.5', 4.5 -> 4.5 · '1250' -> 1250 · 'auto' -> None"""
    s = str(value).strip().lower()
    if key == "shutter":
        m = re.fullmatch(r"(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)", s)
        if m:
            return float(m.group(1)) / float(m.group(2)) if float(m.group(2)) else None
    s = re.sub(r"^f/?", "", s) if key == "aperture" else s
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) and v > 0 else None


def options(key, setting):
    """[(number, original value)] sorted, without 'auto' and anything else that is not a number."""
    out = [(number(key, o), o) for o in (setting or {}).get("options") or []]
    return sorted([x for x in out if x[0]], key=lambda x: x[0])


def stops_to_target(face_luma, target):
    """+1 = the face needs one stop more light. 0 inside the target range."""
    lo, hi = target
    if lo <= face_luma <= hi:
        return 0.0
    return GAMMA * math.log2(((lo + hi) / 2.0) / max(1.0, face_luma))


def _best(key, setting, stops, lo=None, hi=None):
    """The option closest to `stops` away from the current one, moving only in that direction. None = no room."""
    cur = number(key, (setting or {}).get("value"))
    if not cur:
        return None
    best = None
    for n, original in options(key, setting):
        if (lo and n < lo) or (hi and n > hi):
            continue
        gain = math.log2(n / cur) if key == "iso" else 2 * math.log2(cur / n)
        if abs(gain) < 0.05 or (gain > 0) != (stops > 0):
            continue
        if best is None or abs(gain - stops) < abs(best[0] - stops):
            best = (gain, original)
    # A step that would overshoot by more than what is missing now makes the picture worse: stay.
    if best is None or abs(best[0] - stops) >= abs(stops):
        return None
    return best[1]


def _done(reason, stops=0.0):
    return {"done": True, "ok": reason == "on_target", "reason": reason, "set": {}, "stops": round(stops, 2)}


def _set(reason, key, value, stops=0.0):
    return {"done": False, "ok": False, "reason": reason, "set": {key: value}, "stops": round(stops, 2)}


def next_step(measured, settings, target, scene, rounds=0, recording=False):
    """measured = Look.analyze() of the monitor · settings = the camera's normalized settings · target = [lo, hi] of
    face brightness · scene = recommend()['scene']. Returns {done, ok, reason, set, stops}."""
    if recording:
        return _done("recording")
    iso, ap, sh = settings.get("iso"), settings.get("aperture"), settings.get("shutter")
    if not options("iso", iso) and not options("aperture", ap):
        return _done("no_control")
    face = float(measured["face_luma"])
    if not math.isfinite(face):
        raise ValueError("face_luma")

    # 1. Things that do not depend on the picture.
    want = number("shutter", scene.get("shutter"))
    safe = options("shutter", sh)
    if want and safe:
        n, original = min(safe, key=lambda x: abs(math.log2(x[0] / want)))
        cur = number("shutter", sh.get("value"))
        if abs(math.log2(n / want)) < 0.1 and (not cur or abs(math.log2(cur / n)) > 0.1):
            return _set("shutter", "shutter", original)
    wb = str((settings.get("wb") or {}).get("value", "")).lower()
    if wb in ("auto", "awb", "autowhite", "ambiencepriority", "whitepriority") and settings.get("kelvin") and scene.get("kelvin"):
        return _set("kelvin", "kelvin", int(scene["kelvin"]))
    for key, start in (("iso", 800), ("aperture", 4.0)):        # leave 'auto', or the camera would fight every change
        s = settings.get(key)
        if options(key, s) and number(key, s.get("value")) is None:
            return _set("leave_auto", key, min(options(key, s), key=lambda x: abs(math.log2(x[0] / start)))[1])

    # 2. Is there somebody in the box? Too dark to tell is fine: the first rounds bring the light up.
    rb = measured.get("rb_ratio")
    if rb is not None and face >= 40 and float(rb) < MIN_FACE_RB:
        return _done("no_face")

    # 3. Exposure.
    stops = stops_to_target(face, target)
    if not stops:
        return _done("on_target")
    if rounds >= MAX_ROUNDS:
        return _done("closest", stops)
    step = max(-MAX_STEP, min(MAX_STEP, stops))
    if stops > 0:
        tries = (("iso", iso, None, ISO_CLEAN), ("aperture", ap, None, None), ("iso", iso, None, ISO_MAX))
    else:
        # Undo a noisy ISO first, then close the aperture only if ISO has no room left.
        tries = (("iso", iso, None, None), ("aperture", ap, None, None))
    for key, setting, lo, hi in tries:
        v = _best(key, setting, step, lo, hi)
        if v is not None:
            return _set("darker" if stops < 0 else "brighter", key, v, stops)
    if abs(stops) < 0.5:
        return _done("closest", stops)
    return _done("need_light" if stops > 0 else "too_much_light", stops)

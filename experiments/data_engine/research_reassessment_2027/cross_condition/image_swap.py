"""Deterministic image donors for the image-swap control: each step gets the screenshot of a step from a DIFFERENT episode."""
import hashlib


def donors(rows):
    order = sorted(rows, key=lambda r: hashlib.sha256(('swap:' + r['source_id']).encode()).hexdigest()); n = len(order); out = {}
    for i, r in enumerate(order):
        k = 1
        while order[(i + k) % n]['episode_id'] == r['episode_id'] or order[(i + k) % n]['screenshot_sha256'] == r['screenshot_sha256']: k += 1
        out[r['source_id']] = order[(i + k) % n]
    return out

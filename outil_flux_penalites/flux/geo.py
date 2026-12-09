"""Géocodage (OpenStreetMap Nominatim, gratuit et sans clé) et calculs géographiques."""
from __future__ import annotations

import math

import requests

UA = {"User-Agent": "ICAM-Projet-RO-Penalites/1.0 (projet etudiant)"}


def geocoder(lieu: str) -> tuple[float, float] | None:
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": lieu, "format": "json", "limit": 1}, headers=UA, timeout=10)
    r.raise_for_status()
    js = r.json()
    return (float(js[0]["lat"]), float(js[0]["lon"])) if js else None


def haversine(p1, p2) -> float:
    """Distance orthodromique (km)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*p1, *p2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def arc(p1, p2, n: int = 64) -> list[tuple[float, float]]:
    """Points le long du grand cercle p1 -> p2 (tracé courbe réaliste sur la carte)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*p1, *p2))
    d = 2 * math.asin(math.sqrt(math.sin((lat2 - lat1) / 2) ** 2
                                + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2))
    if d < 1e-9:
        return [p1, p2]
    pts = []
    for k in range(n + 1):
        f = k / n
        a, b = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
        x = a * math.cos(lat1) * math.cos(lon1) + b * math.cos(lat2) * math.cos(lon2)
        y = a * math.cos(lat1) * math.sin(lon1) + b * math.cos(lat2) * math.sin(lon2)
        z = a * math.sin(lat1) + b * math.sin(lat2)
        pts.append((math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))))
    # continuité des longitudes (évite un trait qui traverse toute la carte à ±180°)
    for k in range(1, len(pts)):
        lat, lon = pts[k]
        while lon - pts[k - 1][1] > 180:
            lon -= 360
        while lon - pts[k - 1][1] < -180:
            lon += 360
        pts[k] = (lat, lon)
    return pts

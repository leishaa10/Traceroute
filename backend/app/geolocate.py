import ipaddress
import json
import urllib.error
import urllib.request

from app.database import get_connection


class GeolocationError(Exception):
    pass


def lookup_ip(ip_text):
    try:
        ip = ipaddress.ip_address(ip_text.strip())
    except ValueError:
        raise GeolocationError("That is not a valid IP address.")
    if not ip.is_global:
        raise GeolocationError("Private or reserved IP addresses cannot be located.")
    ip_text = str(ip)

    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM ip_cache WHERE ip_address = ?", (ip_text,)
    ).fetchone()
    if row:
        conn.close()
        return dict(row)

    request = urllib.request.Request(
        f"https://ipapi.co/{ip_text}/json/",
        headers={"User-Agent": "traceroute-app/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        conn.close()
        raise GeolocationError(f"Lookup service unavailable: {exc}")

    if data.get("error") or data.get("latitude") is None or data.get("longitude") is None:
        conn.close()
        raise GeolocationError(data.get("reason") or "No location found for this IP.")

    place = {
        "ip_address": ip_text,
        "city": data.get("city") or data.get("region") or "Unknown",
        "country": data.get("country_name") or "Unknown",
        "latitude": float(data["latitude"]),
        "longitude": float(data["longitude"]),
        "asn": data.get("asn") or "Unknown",
    }
    conn.execute(
        "INSERT OR REPLACE INTO ip_cache VALUES (?, ?, ?, ?, ?, ?)",
        (ip_text, place["city"], place["country"], place["latitude"], place["longitude"], place["asn"]),
    )
    conn.commit()
    conn.close()
    return place
import math
from datetime import datetime

EARTH_RADIUS_KM = 6371.0  # Average radius of the Earth in kilometers
MIN_DISTANCE_KM = 100  # Minimum distance to consider for travel (in kilometers)
MAX_PLAUSIBLE_SPEED_KMH = 900  # Maximum plausible speed for travel (in kilometers per hour)

def haversine_distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = (math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))
    return c * EARTH_RADIUS_KM

def classify_risk(distance_km, speed_kmh):
    if distance_km < MIN_DISTANCE_KM:
        return "none"
    if speed_kmh <= MAX_PLAUSIBLE_SPEED_KMH:
        return "none"
    if speed_kmh <= 1500:
        return "medium"
    if speed_kmh <= 5000:
        return "high"
    return "critical"

def analyze_logins(logins):
    alerts =[]
    last_login_by_user = {}
    for current in logins:
        user = current["username"]
        previous = last_login_by_user.get(user)
        if previous is not None:
            distance_km = haversine_distance(
                previous["latitude"], previous["longitude"],
                current["latitude"], current["longitude"],
            )

            t1 = datetime.fromisoformat(previous["timestamp"])
            t2 = datetime.fromisoformat(current["timestamp"])
            hours = (t2 - t1).total_seconds() / 3600
            hours = max(hours, 1 / 3600)

            speed_kmh = distance_km / hours
            risk = classify_risk(distance_km, speed_kmh)

            if risk != "none":
                alerts.append({
                    "username": user,
                    "risk": risk,
                    "from_city": previous["city"],
                    "from_country": previous["country"],
                    "from_ip": previous["ip_address"],
                    "from_time": previous["timestamp"],
                    "to_city": current["city"],
                    "to_country": current["country"],
                    "to_ip": current["ip_address"],
                    "to_time": current["timestamp"],
                    "from_lat": previous["latitude"],
                    "from_lng": previous["longitude"],
                    "to_lat": current["latitude"],
                    "to_lng": current["longitude"],
                    "distance_km": round(distance_km),
                    "minutes_apart": round(hours * 60),
                    "speed_kmh": round(speed_kmh),
                    "reason": (
                        f"Login from {current['city']} came {round(hours * 60)} min "
                        f"after a login from {previous['city']}, {round(distance_km)} km away. "
                        f"That needs about {round(speed_kmh)} km/h."
                    ),
                })

        last_login_by_user[user] = current
    return alerts
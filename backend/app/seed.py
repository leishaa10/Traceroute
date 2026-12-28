from datetime import datetime, timedelta

from app.database import get_connection, init_db

# (city, country, latitude, longitude)
NEW_YORK = ("New York", "USA", 40.7128, -74.0060)
TOKYO = ("Tokyo", "Japan", 35.6762, 139.6503)
LONDON = ("London", "UK", 51.5074, -0.1278)
SYDNEY = ("Sydney", "Australia", -33.8688, 151.2093)
MUMBAI = ("Mumbai", "India", 19.0760, 72.8777)
PUNE = ("Pune", "India", 18.5204, 73.8567)
DELHI = ("Delhi", "India", 28.6139, 77.2090)

base = datetime(2026, 11, 14, 9, 0, 0)


def login(username, minutes_after, ip, place):
    when = base + timedelta(minutes=minutes_after)
    city, country, lat, lon = place
    attacker = ip in ("198.51.100.20", "198.51.100.60", "192.0.2.70")
    agent = "Mozilla/5.0 (X11; Linux) Firefox/140.0" if attacker else "Mozilla/5.0 (Windows NT 10.0) Chrome/140.0"
    return (username, when.isoformat(), ip, city, country, lat, lon, "AS-" + city, agent)


LOGINS = [
    login("priya", 0, "203.0.113.5", MUMBAI),
    login("priya", 240, "203.0.113.5", MUMBAI),
    login("priya", 600, "203.0.113.6", MUMBAI),

    login("rahul", 0, "203.0.113.20", MUMBAI),
    login("rahul", 120, "203.0.113.21", PUNE),

    login("neha", 0, "203.0.113.30", MUMBAI),
    login("neha", 240, "203.0.113.31", DELHI),

    login("user1042", 0, "192.0.2.10", NEW_YORK),
    login("user1042", 30, "198.51.100.20", TOKYO),

    login("amit", 0, "192.0.2.50", LONDON),
    login("amit", 60, "198.51.100.60", SYDNEY),

    login("sara", 0, "203.0.113.40", MUMBAI),
    login("sara", 180, "192.0.2.70", LONDON),
]

# 30 days of normal history
HOME = [
    ("priya", "203.0.113.5", MUMBAI), ("rahul", "203.0.113.20", MUMBAI),
    ("neha", "203.0.113.30", MUMBAI), ("user1042", "192.0.2.10", NEW_YORK),
    ("amit", "192.0.2.50", LONDON), ("sara", "203.0.113.40", MUMBAI),
]
LOGINS += [login(u, -1440 * d, ip, place) for d in range(1, 31) for u, ip, place in HOME]


def seed():
    init_db()
    conn = get_connection()
    conn.execute("DELETE FROM logins")
    conn.executemany(
        """
        INSERT INTO logins
        (username, timestamp, ip_address, city, country, latitude, longitude, asn, user_agent)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        LOGINS,
    )
    conn.commit()
    conn.close()
    print(f"Inserted {len(LOGINS)} login records.")


if __name__ == "__main__":
    seed()
"""Tests for the impossible-travel detection engine.

Run from the backend folder:  python -m pytest -v
"""
import pytest

from app.detection import (
    MAX_PLAUSIBLE_SPEED_KMH,
    MIN_DISTANCE_KM,
    analyze_logins,
    classify_risk,
    haversine_distance,
)
from app.seed import LOGINS as SEED_LOGINS

MUMBAI = (19.0760, 72.8777, "Mumbai")
PUNE = (18.5204, 73.8567, "Pune")
LONDON = (51.5074, -0.1278, "London")
TOKYO = (35.6762, 139.6503, "Tokyo")


def make_login(username, timestamp, place):
    lat, lon, city = place
    return {
        "username": username,
        "timestamp": timestamp,
        "ip_address": "198.51.100.1",
        "city": city,
        "country": "Testland",
        "latitude": lat,
        "longitude": lon,
    }


# ---------- haversine_distance ----------

def test_distance_to_same_point_is_zero():
    assert haversine_distance(19.076, 72.8777, 19.076, 72.8777) == pytest.approx(0)


def test_mumbai_to_london_is_about_7200_km():
    distance = haversine_distance(MUMBAI[0], MUMBAI[1], LONDON[0], LONDON[1])
    assert distance == pytest.approx(7192, abs=30)


def test_distance_is_symmetric():
    a = haversine_distance(MUMBAI[0], MUMBAI[1], TOKYO[0], TOKYO[1])
    b = haversine_distance(TOKYO[0], TOKYO[1], MUMBAI[0], MUMBAI[1])
    assert a == pytest.approx(b)


# ---------- classify_risk ----------

@pytest.mark.parametrize(
    "distance, speed, expected",
    [
        (MIN_DISTANCE_KM - 1, 50000, "none"),                  # too short to matter
        (500, MAX_PLAUSIBLE_SPEED_KMH, "none"),                # exactly at the limit
        (500, MAX_PLAUSIBLE_SPEED_KMH + 1, "medium"),          # just over the limit
        (2000, 1500, "medium"),
        (2000, 1501, "high"),
        (8000, 5000, "high"),
        (8000, 5001, "critical"),
    ],
)
def test_classify_risk_boundaries(distance, speed, expected):
    assert classify_risk(distance, speed) == expected


# ---------- analyze_logins ----------

def test_first_login_never_raises_an_alert():
    assert analyze_logins([make_login("a", "2026-11-14T09:00:00", MUMBAI)]) == []


def test_empty_input_gives_no_alerts():
    assert analyze_logins([]) == []


def test_same_city_logins_are_normal():
    logins = [
        make_login("priya", "2026-11-14T09:00:00", MUMBAI),
        make_login("priya", "2026-11-14T13:00:00", MUMBAI),
    ]
    assert analyze_logins(logins) == []


def test_mumbai_to_pune_in_two_hours_is_normal():
    logins = [
        make_login("rahul", "2026-11-14T09:00:00", MUMBAI),
        make_login("rahul", "2026-11-14T11:00:00", PUNE),
    ]
    assert analyze_logins(logins) == []


def test_mumbai_to_london_in_three_hours_is_high_risk():
    logins = [
        make_login("sara", "2026-11-14T09:00:00", MUMBAI),
        make_login("sara", "2026-11-14T12:00:00", LONDON),
    ]
    alerts = analyze_logins(logins)
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert["risk"] == "high"
    assert alert["minutes_apart"] == 180
    assert alert["distance_km"] == pytest.approx(7192, abs=30)
    assert alert["speed_kmh"] == pytest.approx(2397, abs=15)
    assert alert["from_city"] == "Mumbai" and alert["to_city"] == "London"
    assert "London" in alert["reason"] and "Mumbai" in alert["reason"]


def test_new_york_to_tokyo_style_jump_is_critical():
    logins = [
        make_login("u", "2026-11-14T09:00:00", MUMBAI),
        make_login("u", "2026-11-14T09:30:00", LONDON),
    ]
    assert analyze_logins(logins)[0]["risk"] == "critical"


def test_users_are_compared_only_with_themselves():
    # Interleaved logins from two different users must not trigger an alert.
    logins = [
        make_login("alice", "2026-11-14T09:00:00", MUMBAI),
        make_login("bob", "2026-11-14T09:05:00", LONDON),
        make_login("alice", "2026-11-14T10:00:00", MUMBAI),
        make_login("bob", "2026-11-14T10:05:00", LONDON),
    ]
    assert analyze_logins(logins) == []


def test_identical_timestamps_in_different_countries_are_critical():
    logins = [
        make_login("x", "2026-11-14T09:00:00", MUMBAI),
        make_login("x", "2026-11-14T09:00:00", LONDON),
    ]
    alerts = analyze_logins(logins)
    assert len(alerts) == 1
    assert alerts[0]["risk"] == "critical"


def test_each_consecutive_pair_is_checked():
    logins = [
        make_login("z", "2026-11-14T09:00:00", MUMBAI),
        make_login("z", "2026-11-14T10:00:00", LONDON),   # alert 1
        make_login("z", "2026-11-14T11:00:00", TOKYO),    # alert 2
    ]
    assert len(analyze_logins(logins)) == 2


# ---------- seed data end to end ----------

def seed_as_dicts():
    keys = ["username", "timestamp", "ip_address", "city", "country", "latitude", "longitude"]
    rows = [dict(zip(keys, row)) for row in SEED_LOGINS]
    return sorted(rows, key=lambda r: r["timestamp"])


def test_seed_data_flags_exactly_the_expected_users():
    risks = {a["username"]: a["risk"] for a in analyze_logins(seed_as_dicts())}
    assert risks == {"user1042": "critical", "amit": "critical", "sara": "high"}


@pytest.mark.parametrize("user", ["priya", "rahul", "neha"])
def test_seed_normal_users_are_not_flagged(user):
    flagged = {a["username"] for a in analyze_logins(seed_as_dicts())}
    assert user not in flagged
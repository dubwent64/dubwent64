CLUBS = [
    {
        "id": "driver",
        "name": "Driver",
        "loft": 10.5,
        "typical_carry": 233,
        "ball_speed": 165.0,
        "spin_rate": 2700,
        "launch_angle": 12.0,
        "baseline_club_speed": 95.0,
    },
    {
        "id": "3wood",
        "name": "3 Wood",
        "loft": 15.0,
        "typical_carry": 203,
        "ball_speed": 155.0,
        "spin_rate": 3500,
        "launch_angle": 10.5,
        "baseline_club_speed": 90.0,
    },
    {
        "id": "5iron",
        "name": "5 Iron",
        "loft": 27.0,
        "typical_carry": 171,
        "ball_speed": 130.0,
        "spin_rate": 5500,
        "launch_angle": 15.0,
        "baseline_club_speed": 82.0,
    },
    {
        "id": "6iron",
        "name": "6 Iron",
        "loft": 31.0,
        "typical_carry": 165,
        "ball_speed": 125.0,
        "spin_rate": 6200,
        "launch_angle": 16.5,
        "baseline_club_speed": 80.0,
    },
    {
        "id": "7iron",
        "name": "7 Iron",
        "loft": 35.0,
        "typical_carry": 155,
        "ball_speed": 120.0,
        "spin_rate": 7000,
        "launch_angle": 17.5,
        "baseline_club_speed": 78.0,
    },
    {
        "id": "8iron",
        "name": "8 Iron",
        "loft": 39.0,
        "typical_carry": 145,
        "ball_speed": 115.0,
        "spin_rate": 8000,
        "launch_angle": 19.0,
        "baseline_club_speed": 76.0,
    },
    {
        "id": "9iron",
        "name": "9 Iron",
        "loft": 43.0,
        "typical_carry": 135,
        "ball_speed": 110.0,
        "spin_rate": 8800,
        "launch_angle": 21.0,
        "baseline_club_speed": 74.0,
    },
    {
        "id": "pw",
        "name": "Pitching Wedge",
        "loft": 47.0,
        "typical_carry": 132,
        "ball_speed": 105.0,
        "spin_rate": 9200,
        "launch_angle": 24.0,
        "baseline_club_speed": 72.0,
    },
    {
        "id": "sw",
        "name": "Sand Wedge",
        "loft": 54.0,
        "typical_carry": 108,
        "ball_speed": 90.0,
        "spin_rate": 9500,
        "launch_angle": 29.0,
        "baseline_club_speed": 68.0,
    },
    {
        "id": "lw",
        "name": "Lob Wedge",
        "loft": 60.0,
        "typical_carry": 90,
        "ball_speed": 80.0,
        "spin_rate": 9800,
        "launch_angle": 33.0,
        "baseline_club_speed": 65.0,
    },
]

_CLUB_MAP = {c["id"]: c for c in CLUBS}


def get_all_clubs():
    return CLUBS


def get_club(club_id):
    return _CLUB_MAP.get(club_id)

from data.clubs import get_club


def analyze_swing(club_id, club_path_deg, face_angle_deg, club_speed_mph):
    """
    Applies D-plane theory to determine shot shape, launch direction,
    and spin axis tilt.  Returns parameters ready to feed into ball_flight.

    club_path_deg:  + = inside-out (right of target for RH), - = outside-in
    face_angle_deg: + = open (right of target for RH),       - = closed
    """
    club = get_club(club_id)
    if club is None:
        raise ValueError(f"Unknown club: {club_id}")

    # Scale ball speed and spin by ratio of user speed to baseline
    speed_ratio = club_speed_mph / club["baseline_club_speed"]
    ball_speed = club["ball_speed"] * speed_ratio
    spin_rate = club["spin_rate"] * speed_ratio
    launch_angle = club["launch_angle"]  # loft-determined; relatively constant

    # D-plane: face-to-path divergence drives curve
    # Positive face_to_path = path is RIGHT of face → ball curves LEFT (draw/hook)
    # Negative face_to_path = path is LEFT of face  → ball curves RIGHT (fade/slice)
    face_to_path = club_path_deg - face_angle_deg

    # Launch direction ≈ 80% weighted toward face angle (modern high-CoR clubs)
    launch_direction = face_angle_deg * 0.8

    # Spin axis tilt: positive = ball curves LEFT (+z, draw), negative = RIGHT (fade/slice)
    spin_axis_tilt = face_to_path * 2.5

    # Clamp to physical limits (±45° tilt)
    spin_axis_tilt = max(-45.0, min(45.0, spin_axis_tilt))

    # Classify shot shape
    shot_shape = _classify(face_to_path, face_angle_deg)
    description = _describe(shot_shape, launch_direction)

    if club_path_deg > 2:
        path_label = "Inside-Out"
    elif club_path_deg < -2:
        path_label = "Outside-In"
    else:
        path_label = "Straight"

    return {
        "shot_shape": shot_shape,
        "launch_direction": round(launch_direction, 2),
        "spin_axis_tilt": round(spin_axis_tilt, 2),
        "ball_speed": round(ball_speed, 1),
        "spin_rate": round(spin_rate),
        "launch_angle": round(launch_angle, 1),
        "description": description,
        "club_path_label": path_label,
    }


def _classify(face_to_path, face_angle):
    # face_to_path = path - face
    # Positive: path is right of face → ball curves LEFT → DRAW/HOOK (for RH)
    # Negative: path is left of face  → ball curves RIGHT → FADE/SLICE (for RH)
    if abs(face_to_path) <= 5.0 and abs(face_angle) <= 2.0:
        return "STRAIGHT"
    if abs(face_to_path) <= 5.0 and face_angle > 2.0:
        return "PUSH"
    if abs(face_to_path) <= 5.0 and face_angle < -2.0:
        return "PULL"
    if face_to_path >= 10.0:
        return "HOOK"
    if face_to_path >= 5.0:
        return "DRAW"
    if face_to_path <= -10.0:
        return "SLICE"
    if face_to_path <= -5.0:
        return "FADE"
    return "STRAIGHT"


def _describe(shot_shape, launch_dir):
    direction = "right" if launch_dir > 0 else "left" if launch_dir < 0 else "at"
    descriptions = {
        "STRAIGHT": "Straight shot on the target line.",
        "PUSH": f"Push — starts right of target, minimal curve.",
        "PULL": f"Pull — starts left of target, minimal curve.",
        "DRAW": f"Moderate draw, starting {direction} of target and curving left.",
        "HOOK": f"Hook — strong curve to the left.",
        "FADE": f"Moderate fade, starting {direction} of target and curving right.",
        "SLICE": f"Slice — strong curve to the right.",
    }
    return descriptions.get(shot_shape, "Unknown shot shape.")

from flask import Flask, request, jsonify, render_template
from data.clubs import get_all_clubs, get_club
from physics.ball_flight import simulate_trajectory
from physics.swing_analyzer import analyze_swing

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/clubs", methods=["GET"])
def clubs():
    return jsonify({"clubs": get_all_clubs()})


@app.route("/api/simulate", methods=["POST"])
def simulate():
    data = request.get_json(force=True)
    required = ["ball_speed", "launch_angle", "spin_rate"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    try:
        result = simulate_trajectory(
            ball_speed_mph=float(data["ball_speed"]),
            launch_angle_deg=float(data["launch_angle"]),
            spin_rate_rpm=float(data["spin_rate"]),
            spin_axis_tilt_deg=float(data.get("spin_axis_tilt", 0.0)),
            wind_speed_mph=float(data.get("wind_speed", 0.0)),
            wind_direction_deg=float(data.get("wind_direction", 0.0)),
            altitude_ft=float(data.get("altitude", 0.0)),
        )
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(result)


@app.route("/api/analyze-swing", methods=["POST"])
def analyze_swing_route():
    data = request.get_json(force=True)
    required = ["club_id", "club_path", "face_angle", "club_speed"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    if get_club(data["club_id"]) is None:
        return jsonify({"error": f"Unknown club: {data['club_id']}"}), 400

    try:
        result = analyze_swing(
            club_id=data["club_id"],
            club_path_deg=float(data["club_path"]),
            face_angle_deg=float(data["face_angle"]),
            club_speed_mph=float(data["club_speed"]),
        )
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(result)


@app.route("/api/full-shot", methods=["POST"])
def full_shot():
    data = request.get_json(force=True)
    required = ["club_id", "club_path", "face_angle", "club_speed"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    if get_club(data["club_id"]) is None:
        return jsonify({"error": f"Unknown club: {data['club_id']}"}), 400

    try:
        swing = analyze_swing(
            club_id=data["club_id"],
            club_path_deg=float(data["club_path"]),
            face_angle_deg=float(data["face_angle"]),
            club_speed_mph=float(data["club_speed"]),
        )

        flight = simulate_trajectory(
            ball_speed_mph=swing["ball_speed"],
            launch_angle_deg=swing["launch_angle"],
            spin_rate_rpm=swing["spin_rate"],
            spin_axis_tilt_deg=swing["spin_axis_tilt"],
            wind_speed_mph=float(data.get("wind_speed", 0.0)),
            wind_direction_deg=float(data.get("wind_direction", 0.0)),
            altitude_ft=float(data.get("altitude", 0.0)),
        )
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({"swing_analysis": swing, "trajectory": flight})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

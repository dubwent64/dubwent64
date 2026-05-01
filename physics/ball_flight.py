import math

# Physical constants
G = 9.81            # m/s²
RHO_SEA = 1.225     # kg/m³ air density at sea level
BALL_MASS = 0.04593 # kg  (1.62 oz)
BALL_RADIUS = 0.02135  # m  (1.68 in diameter)
BALL_AREA = math.pi * BALL_RADIUS ** 2   # cross-sectional area
SPIN_DECAY_TAU = 7.0  # seconds

MPH_TO_MS = 0.44704
YARDS_TO_M = 0.9144
FT_TO_M = 0.3048

# Aerodynamic coefficients (spin-dependent, calibrated to TrackMan norms)
# Cd(S) = CD_A + CD_B * S   (spin param S = r*omega/v)
# Cl(S) = min(CL_MAX, CL_A + CL_B * S)
CD_A, CD_B = 0.20, 0.45
CL_A, CL_B, CL_MAX = 0.08, 0.30, 0.30


def _air_density(altitude_ft):
    h = altitude_ft * FT_TO_M
    return RHO_SEA * math.exp(-h / 8500.0)


def _aero_coeffs(v_mag, spin_rpm_decayed):
    """Return (Cd, Cl) as functions of spin parameter S."""
    omega = spin_rpm_decayed * (2.0 * math.pi / 60.0)
    S = BALL_RADIUS * omega / max(v_mag, 0.5)
    Cd = CD_A + CD_B * S
    Cl = min(CL_MAX, CL_A + CL_B * S)
    return Cd, Cl


def _derivatives(state, spin_rpm_decayed, spin_tilt_rad, rho):
    """
    Returns [dx, dy, dz, dvx, dvy, dvz].

    Drag:    F_drag = -½ρ·Cd·A·v_mag · v   (vector, opposes motion)
    Lift:    F_lift_mag = ½ρ·Cl·A·v_mag²   (scalar Magnus magnitude)
             Decomposed by spin tilt:
               F_y = F_lift * cos(tilt)  → backspin produces upward lift
               F_z = F_lift * sin(tilt)  → positive tilt = curves left (draw)
    """
    x, y, z, vx, vy, vz = state
    v_mag = math.sqrt(vx * vx + vy * vy + vz * vz)

    if v_mag < 0.001:
        return [0.0, 0.0, 0.0, 0.0, -G, 0.0]

    Cd, Cl = _aero_coeffs(v_mag, spin_rpm_decayed)

    drag_scale = 0.5 * rho * Cd * BALL_AREA * v_mag / BALL_MASS
    ax = -drag_scale * vx
    ay = -drag_scale * vy
    az = -drag_scale * vz

    F_lift = 0.5 * rho * Cl * BALL_AREA * v_mag * v_mag
    a_lift = F_lift / BALL_MASS

    ay += a_lift * math.cos(spin_tilt_rad) - G
    az += a_lift * math.sin(spin_tilt_rad)

    return [vx, vy, vz, ax, ay, az]


def _rk4_step(state, dt, spin_rpm, spin_tilt_rad, rho):
    def f(s):
        return _derivatives(s, spin_rpm, spin_tilt_rad, rho)

    k1 = f(state)
    s2 = [state[i] + 0.5 * dt * k1[i] for i in range(6)]
    k2 = f(s2)
    s3 = [state[i] + 0.5 * dt * k2[i] for i in range(6)]
    k3 = f(s3)
    s4 = [state[i] + dt * k3[i] for i in range(6)]
    k4 = f(s4)
    return [state[i] + (dt / 6.0) * (k1[i] + 2*k2[i] + 2*k3[i] + k4[i]) for i in range(6)]


def simulate_trajectory(
    ball_speed_mph,
    launch_angle_deg,
    spin_rate_rpm,
    spin_axis_tilt_deg=0.0,
    wind_speed_mph=0.0,
    wind_direction_deg=0.0,
    altitude_ft=0.0,
):
    """
    Simulate ball flight. Returns trajectory points in yards and summary stats.

    Coordinate system (yards):
      x  = downrange (target direction, positive forward)
      y  = height (positive up)
      z  = lateral (positive left = draw direction for RH golfer)
    """
    if ball_speed_mph < 1.0:
        return {"trajectory": [{"x": 0, "y": 0, "z": 0, "t": 0}],
                "carry": 0, "max_height": 0, "lateral_offset": 0, "flight_time": 0}

    launch_angle_deg = max(0.0, min(85.0, launch_angle_deg))
    spin_tilt_rad = math.radians(spin_axis_tilt_deg)

    v0 = ball_speed_mph * MPH_TO_MS
    la = math.radians(launch_angle_deg)

    # Wind components in m/s (headwind reduces vx, crosswind affects vz)
    wind_ms = wind_speed_mph * MPH_TO_MS
    wind_rad = math.radians(wind_direction_deg)
    wind_vx = -wind_ms * math.cos(wind_rad)
    wind_vz = -wind_ms * math.sin(wind_rad)

    rho = _air_density(altitude_ft)

    # Initial state [x, y, z, vx, vy, vz] in meters
    state = [0.0, 0.0, 0.0,
             v0 * math.cos(la),
             v0 * math.sin(la),
             0.0]

    dt = 0.01
    t = 0.0
    step = 0
    points = []
    max_height_m = 0.0

    while True:
        x, y, z, vx, vy, vz = state

        if step % 5 == 0:
            points.append({
                "x": round(x / YARDS_TO_M, 2),
                "y": round(y / YARDS_TO_M, 2),
                "z": round(z / YARDS_TO_M, 2),
                "t": round(t, 3),
            })

        if y > max_height_m:
            max_height_m = y

        spin_now = spin_rate_rpm * math.exp(-t / SPIN_DECAY_TAU)

        # Wind: integrate in air-relative frame, restore inertial velocities after
        air_state = [x, y, z, vx - wind_vx, vy, vz - wind_vz]
        new_air = _rk4_step(air_state, dt, spin_now, spin_tilt_rad, rho)
        new_state = [new_air[0], new_air[1], new_air[2],
                     new_air[3] + wind_vx, new_air[4], new_air[5] + wind_vz]

        t += dt
        step += 1

        # Landing: y crosses zero after initial liftoff
        if t > 0.1 and new_state[1] <= 0.0:
            frac = y / (y - new_state[1]) if (y - new_state[1]) != 0 else 0
            land_x = x + frac * (new_state[0] - x)
            land_z = z + frac * (new_state[2] - z)
            points.append({
                "x": round(land_x / YARDS_TO_M, 2),
                "y": 0.0,
                "z": round(land_z / YARDS_TO_M, 2),
                "t": round(t, 3),
            })
            break

        if t > 30.0:
            break

        state = new_state

    carry = points[-1]["x"] if points else 0.0
    lateral = points[-1]["z"] if points else 0.0

    return {
        "trajectory": points,
        "carry": round(carry, 1),
        "max_height": round(max_height_m / YARDS_TO_M, 1),
        "lateral_offset": round(lateral, 1),
        "flight_time": round(t, 2),
    }

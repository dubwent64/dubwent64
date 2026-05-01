# Physical Hardware Setup Guide
## Golf Simulator & Swing Path Analyzer

This guide covers the physical hardware required to build a complete indoor golf simulator that feeds real swing data into this software.

---

## System Overview

```
[Impact Screen] ← [Projector]
      ↑
[Ball & Club Tracking] → [Raspberry Pi / PC] → [This Software (Flask)]
      ↑
[Hitting Mat] + [Tee Pad]
```

---

## Tier 1 — Budget Build (~$800–$1,500)

Best for: Casual home use, software development, testing.

### 1. Impact Screen
| Item | Spec | Est. Cost |
|------|------|-----------|
| Carl's Place 10' x 8' Golf Impact Screen | 4-ply woven polyester, 4K-capable | $180–$250 |
| PVC pipe frame (1.5" schedule 40) | 10' wide × 8' tall frame | $60–$90 |
| Bungee ball nets or frame clips | To mount screen with tension | $20 |

**DIY tip:** Use 10' × 8' as minimum. Leave 6" slack on all sides — a taut screen tears.

### 2. Projector
| Item | Spec | Est. Cost |
|------|------|-----------|
| Optoma HD28HDR | 1080p, 3600 lumens, short-throw capable | $550 |
| Ceiling mount + 12' HDMI cable | Rear-ceiling mount preferred | $40 |

**Throw distance:** At 10' wide screen width, a 1.5:1 throw ratio projector needs ~15' of room depth. Use an ultra-short-throw (UST) projector if room is under 12' deep.

### 3. Hitting Mat
| Item | Spec | Est. Cost |
|------|------|-----------|
| Rukket TRI-TUR Golf Mat | 5' × 4', dual-turf zones, realistic bounce | $150 |
| Foam underlayment (3/4" EVA) | Protects floor and knees | $30 |

### 4. Ball Tracking (Webcam-Based — Budget)
Use a high-frame-rate USB webcam + OpenCV to detect ball launch speed and direction from ball movement.

| Item | Spec | Est. Cost |
|------|------|-----------|
| Logitech BRIO 4K (or C930e) | 1080p/60fps USB 3.0 | $80–$200 |
| USB 3.0 extension cable (10') | Position camera at mat level | $15 |
| Raspberry Pi 4 (4GB) | Runs tracking + Flask server | $55 |
| 32GB SD Card + power supply | Class A2 for fast I/O | $20 |

**Camera placement:** Mount 2–3 feet behind the hitting mat, pointed at the impact zone at mat level. Capture the ball leaving the tee.

**Tracking software integration:** `ball_tracker.py` (see software section below) uses OpenCV background subtraction to detect the ball, compute launch direction and speed from frame delta, then POST to `/api/full-shot`.

---

## Tier 2 — Mid-Range Build (~$2,500–$5,000)

Best for: Serious practice, accurate club data.

### Infrared Launch Monitor Integration

| Device | Data Captured | Est. Cost |
|--------|---------------|-----------|
| **Flightscope Mevo** | Ball speed, spin rate (est.), launch angle, carry | ~$500 |
| **Garmin Approach R10** | Ball speed, launch angle, spin, club speed, path | ~$600 |
| **Ernest Sports ES14 Pro** | Ball/club speed, launch angle, distance | ~$350 |

These devices output data via Bluetooth or USB. Use their companion app APIs or community-reverse-engineered Bluetooth protocols to capture:
- `ball_speed_mph`
- `launch_angle_deg`
- `spin_rate_rpm`
- `club_speed_mph`

Then POST directly to `/api/simulate` bypassing the swing analyzer (since the device provides ground truth values).

### Garmin R10 Integration (Python Bluetooth)
```python
# Example: poll Garmin R10 over BLE and submit to Flask
import asyncio
from bleak import BleakClient

R10_ADDRESS = "XX:XX:XX:XX:XX:XX"  # pair first with device

async def poll_r10():
    async with BleakClient(R10_ADDRESS) as client:
        # Read shot data characteristic (community-documented UUID)
        data = await client.read_gatt_char("UUID-HERE")
        payload = parse_r10_payload(data)
        requests.post("http://localhost:5000/api/simulate", json=payload)
```

---

## Tier 3 — Professional Build (~$8,000–$20,000)

Best for: Teaching studios, commercial installations.

| Component | Option | Cost |
|-----------|--------|------|
| Launch monitor | Trackman 4 | ~$18,000 |
| Launch monitor | Foresight GC3 | ~$8,000 |
| Launch monitor | Flightscope X3 | ~$15,000 |
| Screen | Carl's Place Pro (16' × 9') | ~$600 |
| Projector | Optoma ZH406ST (laser, 4200 lm) | ~$1,500 |
| Enclosure | 3-wall simulator bay (DIY lumber) | ~$800 |
| Mat | SkyTrak Hitting Mat (commercial) | ~$400 |

Professional monitors provide full 3D swing path data including:
- Attack angle, dynamic loft, club path (degrees)
- Face angle at impact
- Spin axis tilt (measured directly)

Use the `/api/full-shot` endpoint with all parameters populated for maximum accuracy.

---

## Room Requirements

| Dimension | Minimum | Recommended |
|-----------|---------|-------------|
| Width | 10 ft | 14–16 ft |
| Depth | 14 ft | 18–20 ft |
| Ceiling height | 9 ft | 10–11 ft |
| Side clearance (from mat) | 3 ft each side | 5 ft each side |

**Lighting:** Avoid windows behind the screen (washes out projector image). LED shop lights overhead are fine; avoid direct light on the screen surface.

**Flooring:** Rubber mat or carpet over concrete. Avoid hard tile under the mat — vibration from club strikes cracks grout.

---

## Network / Compute Setup

The Flask app (`app.py`) runs locally — no internet connection required during simulation.

```
[Hitting Station PC or Raspberry Pi]
   └── Runs: python app.py  (Flask on port 5000)
   └── Runs: ball_tracker.py (webcam → OpenCV → POST to Flask)
   └── Connected to: projector via HDMI or DisplayPort

[Any device on same WiFi]
   └── Opens browser → http://<pi-ip>:5000
```

### Recommended Compute (Self-Contained)
| Option | Use Case |
|--------|----------|
| Raspberry Pi 4 (4GB) | Budget, low power, runs Flask + OpenCV |
| Intel NUC 12 (i5, 16GB RAM) | Smooth 1080p rendering + physics | 
| Old gaming PC (i5, 8GB RAM) | Best performance, handles 60fps tracking |

**Install dependencies:**
```bash
pip install flask numpy
python app.py
```

App runs entirely offline — no cloud, no subscriptions, no external APIs.

---

## Webcam Ball Tracker Script (OpenCV)

Save as `ball_tracker.py` in the project root. Requires: `pip install opencv-python requests`

```python
import cv2
import requests
import numpy as np
import time

CAP_DEVICE = 0          # USB camera index
FLASK_URL  = "http://localhost:5000/api/full-shot"
CLUB_ID    = "7iron"    # change per session
CLUB_SPEED = 80.0

cap = cv2.VideoCapture(CAP_DEVICE)
cap.set(cv2.CAP_PROP_FPS, 60)
bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=50, varThreshold=40)

last_center = None
last_time   = None

while True:
    ret, frame = cap.read()
    if not ret:
        break

    fg_mask = bg_subtractor.apply(frame)
    contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if 20 < area < 500:  # golf ball size range in pixels
            M = cv2.moments(cnt)
            if M["m00"] == 0:
                continue
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])

            now = time.time()
            if last_center and (now - last_time) < 0.1:
                dx = cx - last_center[0]
                dy = last_center[1] - cy  # flip y axis

                # Estimate launch angle and speed from pixel delta
                dist_px = np.sqrt(dx**2 + dy**2)
                launch_angle = np.degrees(np.arctan2(dy, dx))
                # Calibrate: pixels-per-yard depends on camera distance
                PIXELS_PER_YARD = 8.0  # adjust after calibration
                ball_speed_mph  = (dist_px / PIXELS_PER_YARD) / (now - last_time) * 0.6818

                payload = {
                    "club_id":    CLUB_ID,
                    "club_path":  0.0,
                    "face_angle": 0.0,
                    "club_speed": CLUB_SPEED,
                    "ball_speed": ball_speed_mph,
                    "launch_angle": max(0, min(45, launch_angle)),
                }
                try:
                    r = requests.post(FLASK_URL, json=payload, timeout=0.5)
                    print("Shot:", r.json()["trajectory"]["carry"], "yds")
                except Exception as e:
                    print("Error:", e)

            last_center = (cx, cy)
            last_time   = now

    cv2.imshow("Ball Tracker", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
```

---

## Safety Notes

1. **Netting:** Always install side-safety netting beyond the impact screen. Mishits wrap around the screen edge and can travel sideways at 100+ mph.
2. **Screen anchoring:** Secure the frame to studs or a weighted base — screens blow over and can knock over projectors.
3. **Projectile risk:** Never allow spectators in front of or beside the hitting plane during use.
4. **Projector:** Keep projector lens at least 1' behind the screen plane (rear-projection) or ceiling-mounted well above head height.
5. **Flooring:** Use anti-fatigue mats under the hitting area. Striking from hard concrete causes shin splints and joint damage over time.

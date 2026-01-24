# Manus Pro UDP Relay + Real-Time Hand Plotter

This repository contains a simple Python pipeline for streaming Manus Core data
over UDP and plotting the hand in real time on Windows. The pipeline is split
into two scripts:

1. `manus_udp_relay.py` receives packets from Manus Core and forwards them over
   UDP. It can optionally normalize incoming JSON so the plotter receives
   `{"points": [[x, y, z], ...]}`.
2. `manus_hand_plotter.py` listens for the forwarded UDP data and renders a 3D
   hand skeleton with Matplotlib.

> The plotter expects a JSON payload with 3D points (21 points recommended, in
> the MediaPipe hand landmark order). If your Manus Core output uses a
> different JSON structure, update the `manus_udp_relay.py` `_extract_points`
> function to map your fields into a `points` list.

## Quick start

### 1) Install dependencies
```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

### 2) Configure Manus Core to stream UDP
1. Open **Manus Core**.
2. Enable the Data Streamer (or equivalent UDP output).
3. Set the **target IP** to the PC running this repo (the same machine in most
   cases) and set a **UDP port** (example below uses `27015`).

> Tip: If Manus Core sends JSON with a `points`, `landmarks`, or `joints` field
> containing `[[x, y, z], ...]`, the relay can normalize automatically.

### 3) Start the UDP relay (terminal #1)
```bash
python manus_udp_relay.py --listen-port 27015 --forward-port 27016 --expect-json
```

### 4) Start the plotter (terminal #2)
```bash
python manus_hand_plotter.py --listen-port 27016
```

Move your hand in the glove — the plotted skeleton should update in real time.
If the hand is mirrored, add `--mirror-x`. If the scale is off, adjust with
`--scale` (for example `--scale 0.001` to convert millimeters to meters).

## Step-by-step tutorial

### Step 1 — Verify Manus Core UDP output
1. Decide on a UDP port (e.g., `27015`).
2. In Manus Core, point the Data Streamer to your PC's IP and port.
3. Run the relay with logging to confirm packets arrive:
   ```bash
   python manus_udp_relay.py --listen-port 27015 --forward-port 27016 --expect-json --log-packets
   ```
   You should see `[relay] forwarded ...` messages.

### Step 2 — Normalize the payload (if needed)
The relay automatically looks for `points`, `landmarks`, or `joints` keys in JSON.
If your data uses different keys, edit `_extract_points` in
`manus_udp_relay.py` to return a list of `[x, y, z]` points.

### Step 3 — Visualize the hand
1. Start the plotter:
   ```bash
   python manus_hand_plotter.py --listen-port 27016
   ```
2. Adjust visualization:
   - Mirror: `--mirror-x`
   - Scale: `--scale 0.001` (example mm → m)

### Step 4 — Troubleshooting checklist
- **No packets in relay:** Confirm Manus Core output IP/port, and that Windows
  Firewall allows UDP on the port.
- **Plotter window but no movement:** Ensure relay uses `--expect-json` and the
  payload includes 3D points. Try adding `--log-packets` to relay and verify
  the output.
- **Hand mirrored or upside down:** Use `--mirror-x` or adjust the points mapping
  in `_extract_points`.

## Legacy Fanuc UDP listener
The original `udp_state_listener.py` and `test.py` utilities are still present
for the Fanuc LR Mate 200iD UDP state packets.

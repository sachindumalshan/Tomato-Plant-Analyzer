# Raspberry Pi plant-bed simulator

This Python program simulates the first three positions in the plant bed. It
generates sensor readings and small synthetic overhead PNG images, then writes
them directly to the same MongoDB collections read by the dashboard. It is
development data, not a substitute for real sensor measurements or camera
captures.

## Configure MongoDB Atlas

1. Use a dedicated Atlas database user with `readWrite` access only to
   `tomato_analyzer`.
2. Keep the Atlas network access list limited to the Pi's public egress IP
   where possible. If development temporarily uses `0.0.0.0/0`, remove it
   after testing.
3. Copy `.env.example` to `.env` in this folder and set `MONGODB_URI`.
4. Install dependencies:

   ```sh
   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

5. Check record generation without connecting to Atlas:

   ```sh
   python plant_bed_simulator.py --dry-run
   ```

6. Upload one batch to Atlas:

   ```sh
   python plant_bed_simulator.py --once
   ```

7. Start continuous development simulation. It uploads immediately, then every
   five minutes, until stopped with `Ctrl+C`:

   ```sh
   python plant_bed_simulator.py
   ```

Each cycle creates four sensor records for each active plant (height, leaf
area, health status, soil moisture), one shared temperature/humidity record,
and one fake top-view PNG image per plant. Documents are tagged with
`source: "raspberry-pi-simulator"` and `device_id: "greenhouse-bed-pi-01"`.
Images use the existing `image_1.png`–`image_3.png` naming convention and
base64 `image_data` field expected by the dashboard.

By default, the simulator removes only its own records older than 24 hours
from these six collections, keeping the development database bounded. Change
the window with `--retention-hours 72`, or use `--retention-hours 0` to disable
pruning.

The simulator connects directly to Atlas, so do not commit its `.env` file,
hard-code the URI, or copy a privileged credential onto the Pi. Use a
dedicated database user and rotate any credentials that have been shared.

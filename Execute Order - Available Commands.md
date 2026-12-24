# Execute Order

Run these in order.

## 1. Backend API

Purpose: serves the MongoDB data to the dashboard.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/IoT-Dashboard/analyzer-web-dashboard-server"
npm start
```

## 2. Frontend Dashboard

Purpose: opens the web UI for live readings and plant detail pages.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/IoT-Dashboard/analyzer-web-dashboard-client"
npm start
```

## 3. Raspberry Pi Simulator

Purpose: publishes greenhouse readings into MongoDB for the dashboard.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/IoT-Dashboard/raspberry_pi"
source .venv/bin/activate
python plant_bed_simulator.py
```

If the virtual environment is not active yet:

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/IoT-Dashboard/raspberry_pi"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python plant_bed_simulator.py
```

## 4. Leaf Surface Area Live Checker

Purpose: live webcam testing for the leaf surface-area estimator.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/leaf_surface_area_checker"
python3 -m pip install -r requirements.txt
python3 live_surface_area_check.py --camera-index 0 --alternate-camera-index 1
```

Use the on-screen buttons to switch camera, save a frame, or quit.

## 5. Raspberry Pi Edge Workflow

Purpose: the newer edge pipeline with baseline-relative growth and Azure disease inference.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/raspberry_pi_edge"
python3 main.py
```

Optional baseline-only run:

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/raspberry_pi_edge"
python3 main.py --once
```

## 6. Azure Plant Detection API

Purpose: runs the disease-identification model on the Azure VM.

```bash
cd "/path/to/plant-detection"
python3 -m pip install -r requirements-cloud.txt
uvicorn cloud.plant_detection_api:app --host 0.0.0.0 --port 8000
```

## 7. Plant-Disease Training / Rebuild

Purpose: retrain the disease model locally or in Colab.

```bash
cd "/home/sachindu-malshan/Documents/Research NEW/plant-detection"
python3 -m pip install -r requirements.txt
python3 train_model.py --data-dir DATASET --output-model Image_classify.keras
```

## Notes

- Start the backend before the frontend.
- Start the Pi simulator or the Pi edge workflow after MongoDB and the Azure API are ready.
- If the first baseline run has not been saved yet, run the Pi script once so it stores the initial reference readings.

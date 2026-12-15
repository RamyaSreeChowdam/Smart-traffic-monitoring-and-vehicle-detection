# NexaFlow AI — Smart Traffic Monitoring and Vehicle Detection

NexaFlow AI is a local web application for detecting and counting vehicles in traffic videos and browser camera feeds. It uses Ultralytics YOLOv8 pretrained weights, OpenCV, Flask, and MongoDB Atlas to produce annotated video, session summaries, traffic density classifications, charts, and CSV reports.

## Problem statement

Traffic teams need practical ways to review road footage and understand vehicle volumes without manually watching every frame. NexaFlow AI automates frame-by-frame vehicle detection and uses tracking IDs to reduce repeat counts while a vehicle remains visible.

## Objectives

- Detect cars, motorcycles, buses, and trucks in uploaded footage and live camera frames.
- Track detections across frames and count each assigned ID once per session.
- Classify session density using configurable vehicle-count thresholds.
- Store detection session results and observation snapshots in MongoDB.
- Present real stored results in a dashboard, analytics charts, and CSV reports.

## Features

- Responsive dark dashboard with original smart-city artwork, motion details, session totals, category counts, latest density, and recent activity.
- Video upload with format and video readability validation.
- Annotated processed-video playback with class, tracking ID, and confidence.
- Browser-camera monitoring with permission handling and live category counts.
- Username/password registration and sign-in with hashed passwords, CSRF-protected auth forms, protected pages/API routes, and sign-out.
- YOLOv8 model loaded on first detection; Ultralytics can download `yolov8n.pt` automatically.
- Traffic density categories configurable using environment variables.
- MongoDB persistence, Chart.js visualizations, and downloadable CSV report.
- Auto-rickshaws are not falsely inferred from unrelated COCO classes. They are counted only when custom weights contain an explicitly named `auto rickshaw`, `autorickshaw`, or `tuk tuk` class.

## Technology stack

Python 3.10+ · Flask · OpenCV · Ultralytics YOLOv8 · NumPy · MongoDB Atlas · PyMongo · HTML5 · CSS3 · JavaScript · Chart.js

## Architecture

```text
app.py                       Flask routes, video pipeline, live-frame API
config.py                    Paths, model settings, upload and density limits
detection/detector.py        YOLO inference and frame annotation
detection/tracker.py         IoU-based per-session tracking IDs
detection/traffic_analyzer.py Density classification and category defaults
database/db.py               MongoDB collections, indexes, migration, and analytics queries
templates/                   Dashboard, detection, live, analytics, reports, about
static/css/style.css         Responsive application theme
static/js/main.js            Upload interactions, webcam, and charts
instance/uploads/            Locally uploaded source videos (created at runtime; not publicly served)
instance/processed/          Annotated MP4 output (created at runtime)
database/traffic.db          Existing SQLite data source for one-time migration
```

Video processing uses a frame-at-a-time pipeline; frames are not accumulated in memory. The tracker assigns IDs using category-matched bounding-box overlap and tolerates short gaps. As with other lightweight trackers, a vehicle that disappears for a long time or moves abruptly may receive a new ID.

## Windows setup in VS Code

1. Install Python 3.10 or later and open this project folder in VS Code.
2. Open **Terminal → New Terminal** and create a virtual environment:

   ```powershell
   py -3 -m venv .venv
   ```

3. Activate it in PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt instead:

   ```bat
   .venv\Scripts\activate.bat
   ```

4. Create a MongoDB Atlas cluster and database user. In **Network Access**, allow the public IP address of the computer running NexaFlow AI. Avoid allowing access from all IP addresses for a deployed application.
5. Copy the example environment file and edit it with your Atlas connection string and database name:

   ```powershell
   Copy-Item .env.example .env
   ```

   Replace the placeholder in `MONGODB_URI` in `.env`. If the database user's password contains reserved URI characters, URL-encode them. Keep `.env` private; it is excluded from Git.
6. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. The first video/live detection loads `yolov8n.pt`. Ultralytics downloads its official pretrained weights automatically when they are not already cached. This requires internet access on first use. Alternatively, set `YOLO_MODEL` to a local Ultralytics-compatible weights path; its class names are used to map recognized vehicle types.
8. Start the server:

   ```powershell
   python app.py
   ```

9. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser, create an account or sign in, and grant camera permission for live monitoring.

Passwords must be 12–128 characters. On first connection, NexaFlow AI imports existing users, detection sessions, and count snapshots from `database/traffic.db` into MongoDB. Migration is idempotent, and the SQLite file is kept unchanged as a backup. Uploads and processed videos remain local.

The MongoDB connection must be configured before Flask starts. If connection setup fails, check that the Atlas IP access list includes this computer, the database user and password are correct, and the connection string uses URL-encoded credentials.

To change the model or thresholds before starting Flask:

```powershell
$env:YOLO_MODEL = "yolov8n.pt"
$env:YOLO_CONFIDENCE = "0.35"
$env:LOW_TRAFFIC_MAX = "5"
$env:MEDIUM_TRAFFIC_MAX = "15"
python app.py
```

`LOW_TRAFFIC_MAX` and `MEDIUM_TRAFFIC_MAX` are inclusive unique-vehicle counts: low is at or below the first threshold, medium is above it through the second threshold, and high is above the second.

## How to use

1. Open **Vehicle Detection**, choose a supported video, upload it, and select **Run detection**.
2. Wait for frame-by-frame processing. The results page shows category totals, density, and the annotated MP4.
3. Open **Live Monitoring**, allow browser camera access, and start or stop a live session. Stopping saves the session summary.
4. Use **Traffic Analytics** to review stored counts and **Reports** to inspect sessions or export CSV.

Uploads are limited to 500 MB and accepted extensions are MP4, AVI, MOV, MKV, and WEBM. The browser camera is captured by the browser and each frame is sent to the Flask server for inference; it is not directly opened by the server.

## Screenshots

Add application screenshots here after launching the project, for example:

```text
![Dashboard](docs/screenshots/dashboard.png)
![Vehicle detection](docs/screenshots/detection.png)
```

## Future enhancements

- A curated custom-weights and training workflow for additional vehicle classes, including auto-rickshaws.
- Stronger multi-object tracking for occlusion, camera movement, and longer disappearances.
- Configurable observation windows and per-road density thresholds.
- Optional access controls, retention settings, and deployment hardening for multi-user environments.
- Optional GPU inference and asynchronous processing for long videos.

## Operational notes

- A pretrained COCO model detects motorcycles; the dashboard labels this class as **Bike**. Custom models can enable auto-rickshaw counts with an explicit supported class name.
- Traffic totals aggregate completed session counts, so the same physical road vehicle may be counted again in a separate session.
- This development server is intended for local use. Configure a production WSGI server, secret key, access controls, and storage policies before exposing it beyond a trusted network.
- Account registration is open to users who can reach the app. Before deploying publicly, add registration controls and rate limiting, configure HTTPS and a production WSGI server, and review upload/storage policies.

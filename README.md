# 🚦 NexaFlow AI

### Smart Traffic Monitoring and Vehicle Detection System

\<p align="center">   \<strong>AI-Powered Traffic Intelligence for Smarter and Safer Roads\</strong> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.10+-blue?logo=python\&logoColor=white)" />   \<img src="[https://img.shields.io/badge/Flask-Backend-black?logo=flask](https://img.shields.io/badge/Flask-Backend-black?logo=flask)" />   \<img src="[https://img.shields.io/badge/YOLOv8-Object%20Detection-purple](https://img.shields.io/badge/YOLOv8-Object%20Detection-purple)" />   \<img src="[https://img.shields.io/badge/OpenCV-Computer%20Vision-green?logo=opencv](https://img.shields.io/badge/OpenCV-Computer%20Vision-green?logo=opencv)" />   \<img src="[https://img.shields.io/badge/MongoDB-Atlas-brightgreen?logo=mongodb](https://img.shields.io/badge/MongoDB-Atlas-brightgreen?logo=mongodb)" />   \<img src="[https://img.shields.io/badge/JavaScript-Frontend-yellow?logo=javascript](https://img.shields.io/badge/JavaScript-Frontend-yellow?logo=javascript)" /> \</p>

---
Deployed Link: NexaFlow AI is live: https://nexaflow-ai-qag3.onrender.com
## 🌐 Overview

**NexaFlow AI** is an AI-powered traffic monitoring application designed to detect, classify, track, and count vehicles from uploaded traffic videos and browser camera feeds.

Powered by **Ultralytics YOLOv8, OpenCV, and Flask**, the system automates traffic analysis by identifying vehicles, tracking their movement across frames, calculating vehicle counts, and classifying traffic density.

The application provides an interactive dashboard with traffic statistics, annotated video playback, analytics charts, session summaries, and downloadable CSV reports.

## 🎯 Problem Statement

Traditional traffic monitoring often requires manual observation and analysis of road footage, making the process time-consuming and inefficient.

NexaFlow AI addresses this challenge by automating frame-by-frame vehicle detection and tracking, helping users understand traffic volumes and congestion levels through an intelligent monitoring platform.

## 🎯 Objectives

- Detect and classify vehicles in traffic footage.
- Track vehicles across video frames using unique tracking IDs.
- Reduce duplicate vehicle counting within a session.
- Analyze traffic density using configurable thresholds.
- Store detection sessions and observation snapshots in MongoDB Atlas.
- Visualize traffic statistics through interactive dashboards.
- Generate downloadable traffic analysis reports.

---

## ✨ Key Features

### 🚗 AI-Powered Vehicle Detection

- Detect cars, motorcycles, buses, and trucks.
- Use pretrained YOLOv8 weights.
- Display bounding boxes, class labels, tracking IDs, and confidence scores.
- Process uploaded videos frame by frame.

### 🔢 Intelligent Vehicle Counting

- Assign unique IDs to detected vehicles.
- Count each assigned tracking ID once per session.
- Display category-wise vehicle statistics.
- Track vehicle counts during live monitoring.

### 🚦 Traffic Density Analysis

- Classify traffic conditions into:
  - 🟢 Low Traffic
  - 🟡 Medium Traffic
  - 🔴 High Traffic
- Use configurable vehicle-count thresholds.

### 📹 Video and Live Monitoring

- Upload traffic videos with optional in-browser compression, transfer progress, and estimated time remaining.
- Monitor traffic using browser camera feeds.
- View annotated processed videos.
- Handle camera permissions and video validation.

### 📊 Interactive Analytics Dashboard

- Total vehicle statistics.
- Category-wise vehicle distribution.
- Traffic density visualization.
- Recent detection activity.
- Historical session analytics.

### 📁 Reports and Data Management

- Store detection sessions in MongoDB Atlas.
- Maintain observation snapshots.
- Generate traffic summaries.
- Export traffic reports in CSV format.

### 🔐 Secure User Authentication

- User registration and sign-in.
- Password hashing.
- CSRF-protected authentication forms.
- Protected application pages and API routes.
- Secure sign-out functionality.

---

## 🛠️ Technology Stack

| Technology                     | Purpose                        |
| ------------------------------ | ------------------------------ |
| Python                         | Core programming language      |
| Flask                          | Backend web framework          |
| YOLOv8                         | AI-based vehicle detection     |
| OpenCV                         | Image and video processing     |
| NumPy                          | Numerical operations           |
| ByteTrack / IoU-based tracking | Vehicle tracking               |
| MongoDB Atlas                  | Cloud database                 |
| PyMongo                        | MongoDB connectivity           |
| HTML5                          | Webpage structure              |
| CSS3                           | Styling and responsive design  |
| JavaScript                     | Frontend interactions          |
| Chart.js                       | Interactive data visualization |

---

## 🏗️ System Architecture

```text
        TRAFFIC VIDEO / BROWSER CAMERA
                    |
                    ▼
           VIDEO FRAME EXTRACTION
                  OpenCV
                    |
                    ▼
           AI VEHICLE DETECTION
                  YOLOv8
                    |
                    ▼
             VEHICLE TRACKING
             Tracking IDs
                    |
                    ▼
             VEHICLE COUNTING
                    |
                    ▼
           TRAFFIC DENSITY ANALYSIS
                    |
                    ▼
              FLASK BACKEND
                    |
           ┌────────┴────────┐
           ▼                 ▼
      MONGODB ATLAS     WEB DASHBOARD
           |                 |
           ▼                 ▼
      STORED DATA       CHARTS & REPORTS
```

### How It Works

1. **Input:** Accept traffic videos or browser camera frames.
2. **Frame Extraction:** OpenCV extracts individual video frames.
3. **Detection:** YOLOv8 identifies vehicles in each frame.
4. **Tracking:** Tracking logic assigns IDs to vehicles.
5. **Counting:** Unique tracked vehicles are counted.
6. **Analysis:** Traffic density is classified using configured thresholds.
7. **Storage:** Detection sessions and observations are stored in MongoDB Atlas.
8. **Visualization:** Flask delivers results to the dashboard.
9. **Reporting:** Users can view analytics and download CSV reports.

---

## 📂 Project Structure

```text
NexaFlow-AI/
│
├── app.py
├── config.py
├── requirements.txt
│
├── detection/
│   ├── detector.py
│   ├── tracker.py
│   └── traffic_analyzer.py
│
├── database/
│   └── db.py
│
├── templates/
│   ├── index.html
│   ├── detection.html
│   ├── live.html
│   ├── analytics.html
│   ├── reports.html
│   └── about.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
├── instance/
│   ├── uploads/
│   └── processed/
│
├── models/
│
├── .env.example
├── .gitignore
└── README.md
```

**Note:** The uploads and processed folders are created at runtime. Existing SQLite data can be migrated into MongoDB during the initial connection.

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.10 or later
- Visual Studio Code
- MongoDB Atlas account
- Git
- Modern web browser

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the Project

```bash
cd NexaFlow-AI
```

### Step 3: Create a Virtual Environment

```bash
py -3 -m venv .venv
```

### Step 4: Activate the Environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

For Command Prompt:

```bat
.venv\Scripts\activate.bat
```

### Step 5: Configure MongoDB Atlas

1. Create a MongoDB Atlas cluster.
2. Create a database user.
3. Configure Network Access to allow your development computer.
4. Copy your MongoDB connection string.
5. Create your environment file.

```powershell
Copy-Item .env.example .env
```

Add your MongoDB configuration to `.env`:

```env
MONGODB_URI=your_mongodb_connection_string
```

Keep your `.env` file private. Never upload database credentials to GitHub.

### Step 6: Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 7: Configure YOLOv8

The application loads `yolov8n.pt` when detection is first requested.

Ultralytics automatically downloads the pretrained weights when they are not available locally. Internet access is required for the initial download.

### Step 8: Run the Application

```bash
python app.py
```

### Step 9: Open the Application

Visit:

[**http://127.0.0.1:5000**](http://127.0.0.1:5000)

Create an account or sign in to access the dashboard.

---

## 🎮 How to Use NexaFlow AI

| Step | Action                                   |
| ---- | ---------------------------------------- |
| 01   | Register or sign in to your account.     |
| 02   | Open Vehicle Detection.                  |
| 03   | Upload a supported traffic video, optionally compressing it first. |
| 04   | Start vehicle detection.                 |
| 05   | View annotated video and vehicle counts. |
| 06   | Check traffic density and analytics.     |
| 07   | Download traffic reports in CSV format.  |

For live monitoring, open the Live Monitoring section, grant browser camera permission, and start the monitoring session.

---

## 📈 Traffic Density Classification

The system uses configurable thresholds to classify traffic based on unique vehicle counts.

| Traffic Level | Classification                                 |
| ------------- | ---------------------------------------------- |
| 🟢 Low        | Vehicle count ≤ LOW_TRAFFIC_MAX                |
| 🟡 Medium     | Between LOW_TRAFFIC_MAX and MEDIUM_TRAFFIC_MAX |
| 🔴 High       | Vehicle count > MEDIUM_TRAFFIC_MAX             |

Default configuration:

```powershell
$env:YOLO_MODEL = "yolov8n.pt"
$env:YOLO_CONFIDENCE = "0.35"
$env:LOW_TRAFFIC_MAX = "5"
$env:MEDIUM_TRAFFIC_MAX = "15"
```

These settings can be customized before starting the application.

---

## 📸 Screenshots

Add actual application screenshots in this section after running the project.

| Dashboard                | Vehicle Detection        |
| ------------------------ | ------------------------ |
| Add dashboard screenshot | Add detection screenshot |

| Traffic Analytics        | Live Monitoring                |
| ------------------------ | ------------------------------ |
| Add analytics screenshot | Add live monitoring screenshot |

---

## 🔍 Technical Notes

- The pretrained COCO model recognizes motorcycles, which the dashboard labels as Bike.
- Auto-rickshaws are counted only when custom model weights provide an explicitly supported class name.
- The tracker uses category-matched bounding-box overlap and tolerates short tracking gaps.
- A vehicle that disappears for a long time or moves abruptly may receive a new tracking ID.
- The same physical vehicle can be counted again in a separate detection session.
- Uploaded and processed videos are stored locally.
- The browser captures camera frames and sends them to the Flask backend for inference.
- The application validates video formats and readability before processing.

**Supported video formats:** MP4, AVI, MOV, MKV, WEBM.

**Maximum upload size:** 500 MB.

---

## 🚀 Future Enhancements

- Custom vehicle detection model for additional vehicle categories.
- Improved multi-object tracking.
- Automatic traffic signal optimization.
- Number plate recognition.
- Accident detection and alerts.
- Emergency vehicle identification.
- Multi-camera traffic monitoring.
- GPU-accelerated inference.
- Cloud-based traffic analytics.

---

## 🔒 Security and Deployment

NexaFlow AI includes password hashing, CSRF protection, protected routes, and environment-based database configuration.

Before public production deployment:

- Configure a strong production secret key.
- Use HTTPS.
- Configure a production WSGI server.
- Restrict database network access.
- Add registration controls and rate limiting.
- Review video upload and storage policies.

The current development configuration is intended for local use and requires additional hardening before public exposure.

---

## 👩‍💻 Developer

**C. Ramya Sree**

B.Tech – Computer Science and Engineering

**Project:** NexaFlow AI – Smart Traffic Monitoring and Vehicle Detection System

---

\<p align="center">
&#x20; \<strong>🚦 NexaFlow AI\</strong>
&#x20; \<br/>
&#x20; \<em>Transforming Traffic Monitoring Through Artificial Intelligence.\</em>
\</p>

\<p align="center">
&#x20; Built with Python, Computer Vision and AI.
\</p>

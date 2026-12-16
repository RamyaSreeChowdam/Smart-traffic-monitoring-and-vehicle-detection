import csv
import io
import json
import logging
import os
import re
import secrets
import time
import uuid
from datetime import datetime
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
from flask import (
    Flask,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from database import db
from detection.detector import VehicleDetector, annotate_frame
from detection.tracker import VehicleTracker
from detection.traffic_analyzer import classify_density, empty_category_counts


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.config["DATABASE_PATH"] = Path(app.config["DATABASE_PATH"])
    app.config["UPLOAD_FOLDER"] = Path(app.config["UPLOAD_FOLDER"])
    app.config["PROCESSED_FOLDER"] = Path(app.config["PROCESSED_FOLDER"])
    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)
    app.config["PROCESSED_FOLDER"].mkdir(parents=True, exist_ok=True)
    if not app.config.get("SECRET_KEY"):
        secret_path = Path(app.instance_path) / ".flask_secret"
        secret_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with secret_path.open("x", encoding="utf-8") as secret_file:
                secret_file.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.config["SECRET_KEY"] = secret_path.read_text(encoding="utf-8").strip()
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    database = db.init_db(
        app.config["MONGODB_URI"],
        app.config["MONGODB_DATABASE"],
        app.config["DATABASE_PATH"],
    )
    app.extensions["vehicle_detector"] = VehicleDetector(
        app.config["MODEL_PATH"], app.config["CONFIDENCE_THRESHOLD"]
    )
    app.extensions["live_sessions"] = {}
    app.extensions["live_lock"] = Lock()

    def csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        return session["_csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def require_login():
        if request.endpoint in {"login", "register", "health", "static"}:
            return None
        if session.get("user_id"):
            return None
        if request.path.startswith("/api/"):
            return jsonify({"error": "Sign in to use this feature."}), 401
        return redirect(url_for("login"))

    @app.errorhandler(413)
    def request_too_large(_error):
        flash("The selected video exceeds the 500 MB upload limit.", "error")
        return redirect(url_for("detection"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            submitted_token = request.form.get("csrf_token", "")
            if not submitted_token or not secrets.compare_digest(
                submitted_token, session.get("_csrf_token", "")
            ):
                abort(400)
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = db.get_user_by_username(database, username)
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                flash("Welcome back.", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "error")
        return render_template("auth.html", register_mode=False)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            submitted_token = request.form.get("csrf_token", "")
            if not submitted_token or not secrets.compare_digest(
                submitted_token, session.get("_csrf_token", "")
            ):
                abort(400)
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not re.fullmatch(r"[A-Za-z0-9._-]{3,32}", username):
                flash(
                    "Username must be 3–32 characters: letters, numbers, dots, dashes, or underscores.",
                    "error",
                )
            elif len(password) < 12 or len(password) > 128:
                flash("Password must be between 12 and 128 characters.", "error")
            elif not db.create_user(
                database,
                username,
                generate_password_hash(password),
            ):
                flash("That username is already taken.", "error")
            else:
                user = db.get_user_by_username(database, username)
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                flash("Account created. You are signed in.", "success")
                return redirect(url_for("dashboard"))
        return render_template("auth.html", register_mode=True)

    @app.post("/logout")
    def logout():
        submitted_token = request.form.get("csrf_token", "")
        if not submitted_token or not secrets.compare_digest(
            submitted_token, session.get("_csrf_token", "")
        ):
            abort(400)
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("login"))

    @app.get("/")
    def dashboard():
        summary = db.dashboard_summary(database)
        return render_template(
            "index.html",
            summary=summary,
            sessions=db.list_sessions(database, limit=6),
            active_page="dashboard",
        )

    @app.get("/detection")
    def detection():
        session_id = request.args.get("session")
        selected = db.get_session(database, session_id) if session_id else None
        return render_template(
            "detection.html",
            selected=selected,
            active_page="detection",
        )

    @app.post("/upload")
    def upload_video():
        video = request.files.get("video")
        if video is None or not video.filename:
            flash("Choose a video file to upload.", "error")
            return redirect(url_for("detection"))
        safe_name = secure_filename(video.filename)
        extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if extension not in app.config["ALLOWED_VIDEO_EXTENSIONS"]:
            flash("Unsupported video format. Use MP4, AVI, MOV, MKV, or WEBM.", "error")
            return redirect(url_for("detection"))

        session_id = str(uuid.uuid4())
        input_path = app.config["UPLOAD_FOLDER"] / f"{session_id}.{extension}"
        try:
            video.save(input_path)
            capture = cv2.VideoCapture(str(input_path))
            valid_video = capture.isOpened() and capture.read()[0]
            capture.release()
            if not valid_video:
                input_path.unlink(missing_ok=True)
                flash("The uploaded file could not be opened as a video.", "error")
                return redirect(url_for("detection"))
            db.create_session(database, session_id, safe_name, "video")
        except Exception:
            input_path.unlink(missing_ok=True)
            current_app.logger.exception("Video upload validation failed")
            flash("The video could not be saved or validated. Please try another file.", "error")
            return redirect(url_for("detection"))

        flash("Video uploaded. Start processing when you are ready.", "success")
        return redirect(url_for("detection", session=session_id))

    @app.post("/process/<session_id>")
    def process_video(session_id):
        session = db.get_session(database, session_id)
        if not session or session["source_type"] != "video":
            abort(404)
        if session["status"] == "completed":
            flash("This video has already been processed.", "info")
            return redirect(url_for("detection", session=session_id))
        if session["status"] == "processing":
            flash("This video is already being processed.", "info")
            return redirect(url_for("detection", session=session_id))

        input_files = list(app.config["UPLOAD_FOLDER"].glob(f"{session_id}.*"))
        if len(input_files) != 1:
            abort(404)
        input_path = input_files[0]
        output_name = f"{session_id}.mp4"
        output_path = app.config["PROCESSED_FOLDER"] / output_name
        if not db.start_processing(database, session_id):
            flash("This video is already being processed or is no longer available.", "info")
            return redirect(url_for("detection", session=session_id))
        capture = cv2.VideoCapture(str(input_path))
        if not capture.isOpened():
            db.fail_session(database, session_id, "Video could not be opened.")
            flash("The video could not be opened for processing.", "error")
            return redirect(url_for("detection", session=session_id))

        tracker = VehicleTracker()
        counted_categories = {}
        writer = None
        frame_index = 0
        last_snapshot_second = -1
        last_snapshot_frame = -1
        fps = capture.get(cv2.CAP_PROP_FPS)
        if not fps or fps < 1:
            fps = 25.0
        try:
            while True:
                has_frame, frame = capture.read()
                if not has_frame:
                    break
                if writer is None:
                    height, width = frame.shape[:2]
                    writer = cv2.VideoWriter(
                        str(output_path),
                        cv2.VideoWriter_fourcc(*"mp4v"),
                        fps,
                        (width, height),
                    )
                    if not writer.isOpened():
                        raise RuntimeError("The processed video output could not be created.")

                detections = tracker.update(app.extensions["vehicle_detector"].detect(frame))
                for item in detections:
                    counted_categories.setdefault(item.track_id, item.category)
                annotate_frame(frame, detections)
                writer.write(frame)

                elapsed_seconds = int(frame_index / fps)
                if (
                    elapsed_seconds % app.config["SNAPSHOT_INTERVAL_SECONDS"] == 0
                    and elapsed_seconds != last_snapshot_second
                ):
                    db.add_snapshot(
                        database,
                        session_id,
                        len(counted_categories),
                    )
                    last_snapshot_second = elapsed_seconds
                    last_snapshot_frame = frame_index
                frame_index += 1

            if frame_index == 0:
                raise RuntimeError("No readable frames were found in the video.")
            if last_snapshot_frame != frame_index - 1:
                db.add_snapshot(
                    database,
                    session_id,
                    len(counted_categories),
                )
            category_counts = empty_category_counts()
            for category in counted_categories.values():
                category_counts[category] += 1
            density = classify_density(
                len(counted_categories),
                app.config["LOW_TRAFFIC_MAX"],
                app.config["MEDIUM_TRAFFIC_MAX"],
            )
            db.finish_session(
                database,
                session_id,
                category_counts,
                density,
                output_name,
            )
            flash("Video processing completed successfully.", "success")
        except Exception as error:
            current_app.logger.exception("Video processing failed for session %s", session_id)
            output_path.unlink(missing_ok=True)
            db.fail_session(database, session_id, str(error))
            flash(f"Video processing failed: {error}", "error")
        finally:
            capture.release()
            if writer is not None:
                writer.release()

        return redirect(url_for("detection", session=session_id))

    @app.get("/media/<session_id>")
    def processed_video(session_id):
        session = db.get_session(database, session_id)
        if not session or session["status"] != "completed" or not session["output_name"]:
            abort(404)
        if session["output_name"] != f"{session_id}.mp4":
            abort(404)
        file_path = app.config["PROCESSED_FOLDER"] / session["output_name"]
        if not file_path.is_file():
            abort(404)
        return send_file(file_path, mimetype="video/mp4", conditional=True)

    @app.get("/live")
    def live():
        return render_template("live.html", active_page="live")

    @app.post("/api/live/start")
    def live_start():
        session_id = str(uuid.uuid4())
        db.create_session(
            database,
            session_id,
            "Browser camera",
            "live",
        )
        with app.extensions["live_lock"]:
            app.extensions["live_sessions"][session_id] = {
                "tracker": VehicleTracker(),
                "counted": {},
                "last_snapshot": time.monotonic(),
            }
        return jsonify({"session_id": session_id})

    @app.post("/api/live/frame/<session_id>")
    def live_frame(session_id):
        with app.extensions["live_lock"]:
            live_session = app.extensions["live_sessions"].get(session_id)
        if live_session is None:
            return jsonify({"error": "Live session is unavailable. Start the camera again."}), 404
        encoded = np.frombuffer(request.get_data(), dtype=np.uint8)
        frame = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if frame is None:
            return jsonify({"error": "Could not decode the camera frame."}), 400
        try:
            detections = live_session["tracker"].update(
                app.extensions["vehicle_detector"].detect(frame)
            )
            for item in detections:
                live_session["counted"].setdefault(item.track_id, item.category)
            annotate_frame(frame, detections)
            encoded_ok, jpeg = cv2.imencode(".jpg", frame)
            if not encoded_ok:
                raise RuntimeError("Could not encode the annotated camera frame.")
            counts = empty_category_counts()
            for category in live_session["counted"].values():
                counts[category] += 1
            now = time.monotonic()
            if now - live_session["last_snapshot"] >= app.config["SNAPSHOT_INTERVAL_SECONDS"]:
                db.add_snapshot(
                    database,
                    session_id,
                    sum(counts.values()),
                )
                live_session["last_snapshot"] = now
            payload = json.dumps(counts)
            response = Response(jpeg.tobytes(), mimetype="image/jpeg")
            response.headers["X-Traffic-Counts"] = payload
            response.headers["X-Traffic-Total"] = str(sum(counts.values()))
            response.headers["X-Traffic-Density"] = classify_density(
                sum(counts.values()),
                app.config["LOW_TRAFFIC_MAX"],
                app.config["MEDIUM_TRAFFIC_MAX"],
            )
            return response
        except Exception as error:
            current_app.logger.exception("Live frame processing failed")
            return jsonify({"error": str(error)}), 500

    @app.post("/api/live/stop/<session_id>")
    def live_stop(session_id):
        with app.extensions["live_lock"]:
            live_session = app.extensions["live_sessions"].pop(session_id, None)
        if live_session is None:
            return jsonify({"error": "Live session was not found."}), 404
        counts = empty_category_counts()
        for category in live_session["counted"].values():
            counts[category] += 1
        db.add_snapshot(database, session_id, sum(counts.values()))
        density = classify_density(
            sum(counts.values()),
            app.config["LOW_TRAFFIC_MAX"],
            app.config["MEDIUM_TRAFFIC_MAX"],
        )
        db.finish_session(database, session_id, counts, density)
        return jsonify({"total": sum(counts.values()), "counts": counts, "density": density})

    @app.get("/analytics")
    def analytics():
        return render_template("analytics.html", active_page="analytics")

    @app.get("/api/analytics")
    def analytics_api():
        return jsonify(db.analytics_data(database))

    @app.get("/reports")
    def reports():
        return render_template(
            "reports.html",
            sessions=db.list_sessions(database),
            active_page="reports",
        )

    @app.get("/reports/export.csv")
    def export_reports():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Session ID",
                "Source",
                "Type",
                "Processing date (UTC)",
                "Status",
                "Total vehicles",
                "Cars",
                "Bikes",
                "Buses",
                "Trucks",
                "Auto-rickshaws",
                "Traffic density",
            ]
        )
        for item in db.list_sessions(database, limit=10000):
            writer.writerow(
                [
                    item["id"],
                    item["source_name"],
                    item["source_type"],
                    item["completed_at"] or item["started_at"],
                    item["status"],
                    item["total_vehicles"],
                    item["car_count"],
                    item["bike_count"],
                    item["bus_count"],
                    item["truck_count"],
                    item["auto_rickshaw_count"],
                    item["density"],
                ]
            )
        response = Response("\ufeff" + output.getvalue(), mimetype="text/csv; charset=utf-8")
        response.headers["Content-Disposition"] = (
            f"attachment; filename=traffic-report-{datetime.now():%Y%m%d-%H%M%S}.csv"
        )
        return response

    @app.get("/about")
    def about():
        return render_template("about.html", active_page="about")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )

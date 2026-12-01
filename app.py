"""
Traffic Signal Recognition & Intelligent Urban Traffic Control System.
Classical Machine Learning Web Application with Flask.

Features:
- Pure Classical Machine Learning inference (HOG + HSV Color Histograms + LBP + SVM / Random Forest)
- Real-time explainability visualizations (HOG orientations, edge detection, color spectrum)
- Interactive Live Signal Junction Controller for traffic authorities
- Hidden URL-only Admin Command Center (/admin) with zero public navigation buttons
- Complete SQLite logging and analytical diagnostics
"""

import os
import sys
import io
import csv
import json
import time
import re
import threading
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, send_file, send_from_directory
)
from werkzeug.utils import secure_filename

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.predictor import TrafficSignalPredictor
from ml_pipeline.dataset_generator import CLASSES
import database as db

# Initialize Flask App
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "traffic_ml_secure_session_key_2026")
app.config['SESSION_PERMANENT'] = False

import socket
import argparse

# Configurations
UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, "data", "uploads")
SAMPLES_FOLDER = os.path.join(PROJECT_ROOT, "data", "samples")
MODELS_FOLDER = os.path.join(PROJECT_ROOT, "models")
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SAMPLES_FOLDER, exist_ok=True)

# Initialize ML Predictor
print("Loading Classical Machine Learning Models...")
predictor = TrafficSignalPredictor(models_dir=MODELS_FOLDER)
print("ML Models & Scalers Loaded Successfully!")

# Start Background Urban Signal Simulation Worker
def _simulation_worker():
    while True:
        try:
            time.sleep(1)
            db.step_simulation_tick()
        except Exception:
            pass

_sim_thread = threading.Thread(target=_simulation_worker, daemon=True)
_sim_thread.start()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# -------------------------------------------------------------
# PUBLIC USER DASHBOARD (NO ADMIN / LOGIN BUTTONS AS REQUESTED)
# -------------------------------------------------------------

def get_gallery_samples():
    """
    Builds structured traffic sign, signal, and marking catalog.
    """
    db_items = db.get_all_gallery_items(only_active=True)
    samples = []
    if db_items:
        for item in db_items:
            samples.append({
                "id": item["id"],
                "filename": item["filename"],
                "class_name": item["class_key"],
                "display_name": item["display_name"],
                "marathi_name": item.get("marathi_name") or "",
                "hindi_name": item.get("hindi_name") or "",
                "category": item["category"],
                "action": item["action"],
                "meaning": item["meaning"] or "",
                "penalty": item["penalty"] or "Standard Discipline",
                "irc_code": item["irc_code"] or "IRC:67",
                "mva_section": item["mva_section"] or "Sec 119 MVA",
                "shape": item["shape"] or "Standard Sign",
                "color": item["color"] or "#3b82f6"
            })
    else:
        if os.path.exists(SAMPLES_FOLDER):
            for f in sorted(os.listdir(SAMPLES_FOLDER)):
                if f.lower().endswith(('.jpg', '.png')) and not f.endswith('_real.jpg'):
                    class_key = f.replace('.jpg', '').replace('.png', '')
                    meta = CLASSES.get(class_key, {})
                    samples.append({
                        "filename": f,
                        "class_name": class_key,
                        "display_name": meta.get("display_name", class_key.replace('_', ' ')),
                        "marathi_name": meta.get("marathi_name", ""),
                        "hindi_name": meta.get("hindi_name", ""),
                        "category": meta.get("category", "general"),
                        "action": meta.get("action", ""),
                        "meaning": meta.get("meaning", ""),
                        "penalty": meta.get("penalty", "Standard Discipline"),
                        "irc_code": meta.get("irc_code", "IRC:67"),
                        "mva_section": meta.get("mva_section", "Sec 119 MVA"),
                        "shape": meta.get("shape", ""),
                        "color": meta.get("color", "#3b82f6")
                    })
    return samples


@app.route('/')
def index():
    """
    Public Welcome & Educational Portal for Indian Traffic Signals & Rules.
    Contains animated hero section, traffic light simulator, comprehensive traffic rules,
    signal meanings, signs encyclopedia, and sidebar navigation.
    """
    samples = get_gallery_samples()
    junctions = db.get_all_junctions()
    primary_signal = db.get_junction_state("JN-MAIN") or (junctions[0] if junctions else None)
    return render_template('index.html', samples=samples, all_classes=CLASSES, junctions=junctions, signal=primary_signal)


@app.route('/recognize')
def recognize():
    """
    Dedicated AI Recognition Console Page.
    Houses the interactive image upload, live webcam scanner, dashcam simulator,
    AI Recognition HUD, and explainability visualizations with scanning animations.
    """
    samples = get_gallery_samples()
    return render_template('recognize.html', samples=samples, all_classes=CLASSES)


@app.route('/api/samples/<filename>')
def serve_sample(filename):
    """
    Serves preloaded sample images for the test gallery.
    """
    return send_from_directory(SAMPLES_FOLDER, filename)


@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Inference API for image uploads, sample tests, or webcam frame captures.
    """
    client_ip = request.remote_addr or "127.0.0.1"
    model_choice = request.form.get("model", "rf")
    source = request.form.get("source", "upload")
    image_name = "unknown.jpg"

    img_input = None

    # Case A: JSON base64 frame (webcam)
    if request.is_json:
        data = request.get_json()
        img_input = data.get("image")
        model_choice = data.get("model", "rf")
        source = data.get("source", "webcam")
        image_name = f"webcam_{int(time.time())}.jpg"
    # Case B: File upload via multipart/form-data
    elif 'file' in request.files:
        file = request.files['file']
        if file and file.filename != '':
            if not allowed_file(file.filename):
                return jsonify({"error": "Unsupported file format. Use JPG, PNG or WebP"}), 400
            safe_name = secure_filename(file.filename)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_name = f"{timestamp}_{safe_name}"
            save_path = os.path.join(UPLOAD_FOLDER, image_name)
            file.save(save_path)
            img_input = save_path
    # Case C: Sample image selection by filename
    elif 'sample_name' in request.form:
        sample_name = secure_filename(request.form.get('sample_name'))
        sample_path = os.path.join(SAMPLES_FOLDER, sample_name)
        if os.path.exists(sample_path):
            img_input = sample_path
            image_name = sample_name
            source = "gallery"

    if img_input is None:
        return jsonify({"error": "No valid image provided for prediction"}), 400

    try:
        # Run ML inference
        result = predictor.predict(img_input, model_key=model_choice, explain=True)

        # Log prediction to SQLite
        db.log_prediction(
            client_ip=client_ip,
            source=source,
            image_name=image_name,
            predicted_class=result["predicted_class"],
            confidence=result["confidence"],
            model_used=result["model_name"],
            latency_ms=result["latency_ms"],
            action=result["action"]
        )

        return jsonify({
            "status": "success",
            "data": result
        })

    except Exception as e:
        return jsonify({"error": f"ML processing error: {str(e)}"}), 500


@app.route('/api/signals/state', methods=['GET'])
def get_signal_state():
    """
    Returns the real-time state of the traffic junction signals.
    Supports junction_id query parameter and returns network telemetry.
    """
    junction_id = request.args.get("junction_id", "JN-MAIN")
    state = db.get_junction_state(junction_id) or db.get_junction_state("JN-MAIN")
    all_juncs = db.get_all_junctions()
    return jsonify({
        "status": "success",
        "signal": state,
        "junctions": all_juncs
    })


# -------------------------------------------------------------
# ADMIN AUTHENTICATION & HIDDEN CONTROL PANEL
# ACCESSIBLE ONLY VIA DIRECT URL PATH (/admin or /admin/login)
# -------------------------------------------------------------

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """
    Dedicated Admin Login Portal.
    No link or button exists on the public website.
    """
    if session.get("admin_logged_in"):
        return redirect(url_for('admin_dashboard'))

    error_msg = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        admin_user = db.verify_admin_login(username, password)
        if admin_user:
            session['admin_logged_in'] = True
            session['admin_user'] = admin_user['username']
            session['admin_role'] = admin_user['role']
            return redirect(url_for('admin_dashboard'))
        else:
            error_msg = "Invalid Admin credentials. Access Denied."

    return render_template('admin_login.html', error=error_msg)


@app.route('/admin')
def admin_dashboard():
    """
    Protected Admin Control Room.
    Enables multi-junction traffic signal control and gallery sign management.
    Prediction & detection logs table is removed per user instruction.
    """
    if not session.get("admin_logged_in"):
        return redirect(url_for('admin_login'))

    analytics = db.get_system_analytics()
    all_junctions = db.get_all_junctions()
    primary_signal = db.get_junction_state("JN-MAIN") or (all_junctions[0] if all_junctions else None)
    gallery_items = db.get_all_gallery_items(only_active=False)

    # Load model benchmark comparisons
    comp_path = os.path.join(MODELS_FOLDER, "model_comparison.json")
    model_benchmarks = {}
    if os.path.exists(comp_path):
        with open(comp_path, "r", encoding="utf-8") as f:
            model_benchmarks = json.load(f)

    return render_template(
        'admin_dashboard.html',
        admin_user=session.get('admin_user', 'Administrator'),
        analytics=analytics,
        junctions=all_junctions,
        signal=primary_signal,
        gallery_items=gallery_items,
        benchmarks=model_benchmarks
    )


@app.route('/admin/logout')
def admin_logout():
    """
    Terminates admin session.
    """
    session.pop('admin_logged_in', None)
    session.pop('admin_user', None)
    session.pop('admin_role', None)
    return redirect(url_for('admin_login'))


@app.route('/admin/api/logout', methods=['POST', 'GET'])
def admin_api_logout():
    """
    Terminates admin session immediately on page unload, leave, or reload beacon.
    """
    session.pop('admin_logged_in', None)
    session.pop('admin_user', None)
    session.pop('admin_role', None)
    session.clear()
    return jsonify({"status": "logged_out", "message": "Admin logged out successfully."}), 200


@app.route('/admin/api/signals/override', methods=['POST'])
def admin_signal_override():
    """
    Allows Admin to manually control & override traffic signals junction-by-junction
    or citywide:
    - Force North-South to Green
    - Force East-West to Green
    - Force All-Red Emergency
    - Pedestrian Walk Phase
    - Flashing Yellow Caution
    - Toggle Auto vs Manual Mode
    - Adjust Green phase timing
    - Citywide All-Red Emergency
    - Citywide Auto-Sync
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() or {}
    action = data.get("action")
    junction_id = data.get("junction_id", "JN-MAIN")

    if action == "emergency_all_city":
        updated_junctions = db.emergency_all_red_all_junctions()
        return jsonify({"status": "success", "junctions": updated_junctions, "signal": updated_junctions[0]})
    elif action == "auto_all_city":
        updated_junctions = db.restore_all_junctions_auto()
        return jsonify({"status": "success", "junctions": updated_junctions, "signal": updated_junctions[0]})

    curr = db.get_junction_state(junction_id)
    if not curr:
        curr = db.get_junction_state("JN-MAIN")
        junction_id = "JN-MAIN"

    if action == "force_ns_green":
        updated = db.update_junction_state(
            junction_id,
            ns_state="GREEN",
            ew_state="RED",
            ped_state="DONOTWALK",
            mode="MANUAL",
            emergency=0,
            timer=curr.get("green_duration", 30)
        )
    elif action == "force_ew_green":
        updated = db.update_junction_state(
            junction_id,
            ns_state="RED",
            ew_state="GREEN",
            ped_state="DONOTWALK",
            mode="MANUAL",
            emergency=0,
            timer=curr.get("green_duration", 30)
        )
    elif action == "emergency_all_red":
        updated = db.update_junction_state(
            junction_id,
            ns_state="RED",
            ew_state="RED",
            ped_state="DONOTWALK",
            mode="MANUAL",
            emergency=1,
            timer=0
        )
    elif action == "pedestrian_walk":
        updated = db.update_junction_state(
            junction_id,
            ns_state="RED",
            ew_state="RED",
            ped_state="WALK",
            mode="MANUAL",
            emergency=0,
            timer=20
        )
    elif action == "caution_flash":
        updated = db.update_junction_state(
            junction_id,
            ns_state="YELLOW",
            ew_state="YELLOW",
            ped_state="DONOTWALK",
            mode="MANUAL",
            emergency=0,
            timer=60
        )
    elif action == "set_auto_mode":
        updated = db.update_junction_state(
            junction_id,
            ns_state="GREEN",
            ew_state="RED",
            ped_state="DONOTWALK",
            mode="AUTO",
            emergency=0,
            timer=curr.get("green_duration", 30)
        )
    elif action == "set_duration":
        new_dur = int(data.get("duration", 30))
        updated = db.update_junction_state(
            junction_id,
            green_duration=new_dur
        )
    else:
        return jsonify({"error": f"Unknown action: {action}"}), 400

    all_juncs = db.get_all_junctions()
    return jsonify({"status": "success", "signal": updated, "junctions": all_juncs})


# -------------------------------------------------------------
# ADMIN JUNCTION MANAGEMENT APIS (ADD / EDIT / DELETE JUNCTION)
# -------------------------------------------------------------

@app.route('/admin/api/junction/add', methods=['POST'])
def admin_junction_add():
    """
    Creates and registers a new traffic signal junction in the metropolitan network.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() if request.is_json else request.form
    j_id = data.get("junction_id", "").strip()
    j_name = data.get("junction_name", "").strip()
    green_dur = data.get("green_duration", 30)
    mode = data.get("mode", "AUTO").strip().upper()

    if not j_id:
        return jsonify({"error": "Junction ID is required (e.g. JN-AIRPORT)"}), 400
    if not j_name:
        return jsonify({"error": "Junction Name is required"}), 400

    try:
        green_dur = int(green_dur)
    except (ValueError, TypeError):
        green_dur = 30

    new_junc, err = db.add_junction(j_id, j_name, green_duration=green_dur, mode=mode)
    if err:
        return jsonify({"error": err}), 400

    all_juncs = db.get_all_junctions()
    return jsonify({
        "status": "success",
        "message": f"Junction '{new_junc['junction_id']}' added successfully.",
        "junction": new_junc,
        "junctions": all_juncs
    })


@app.route('/admin/api/junction/edit/<junction_id>', methods=['POST'])
def admin_junction_edit(junction_id):
    """
    Edits existing junction name, green phase duration, and operating mode.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() if request.is_json else request.form
    j_name = data.get("junction_name", "").strip()
    green_dur = data.get("green_duration")
    mode = data.get("mode", "").strip().upper()

    if not j_name:
        return jsonify({"error": "Junction Name cannot be empty"}), 400

    if green_dur is not None:
        try:
            green_dur = int(green_dur)
        except (ValueError, TypeError):
            green_dur = 30

    updated, err = db.update_junction_info(junction_id, junction_name=j_name, green_duration=green_dur, mode=mode)
    if err:
        return jsonify({"error": err}), 400

    all_juncs = db.get_all_junctions()
    return jsonify({
        "status": "success",
        "message": f"Junction '{junction_id}' updated successfully.",
        "junction": updated,
        "junctions": all_juncs
    })


@app.route('/admin/api/junction/delete/<junction_id>', methods=['POST'])
def admin_junction_delete(junction_id):
    """
    Deletes a junction from the network (enforces at least 1 remaining).
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    success, msg = db.delete_junction(junction_id)
    if not success:
        return jsonify({"error": msg}), 400

    all_juncs = db.get_all_junctions()
    return jsonify({
        "status": "success",
        "message": msg,
        "junctions": all_juncs
    })


# -------------------------------------------------------------
# ADMIN GALLERY MANAGEMENT APIS (ADD / REMOVE SIGNS)
# -------------------------------------------------------------

@app.route('/admin/api/gallery/add', methods=['POST'])
def admin_gallery_add():
    """
    Enables Admin to upload and register a new traffic sign into the public gallery.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    if 'file' not in request.files:
        return jsonify({"error": "No sign image file provided"}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({"error": "Empty file uploaded"}), 400

    display_name = request.form.get("display_name", "New Traffic Sign").strip()
    marathi_name = request.form.get("marathi_name", "").strip()
    hindi_name = request.form.get("hindi_name", "").strip()
    category = request.form.get("category", "mandatory").strip()
    irc_code = request.form.get("irc_code", "IRC:67").strip()
    mva_section = request.form.get("mva_section", "Sec 119 MVA").strip()
    penalty = request.form.get("penalty", "Standard MVA Penalty").strip()
    action = request.form.get("action", "PROCEED WITH CAUTION").strip()
    meaning = request.form.get("meaning", "Indian traffic regulatory notification.").strip()
    shape = request.form.get("shape", "Standard Geometric Profile").strip()
    color = request.form.get("color", "#3b82f6").strip()

    class_key = re.sub(r'[^a-zA-Z0-9_]', '_', display_name).strip('_')
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else 'jpg'
    filename = f"{class_key}.{ext}"
    save_path = os.path.join(SAMPLES_FOLDER, filename)
    file.save(save_path)

    new_id = db.add_gallery_item(
        filename=filename,
        class_key=class_key,
        display_name=display_name,
        marathi_name=marathi_name,
        hindi_name=hindi_name,
        category=category,
        action=action,
        meaning=meaning,
        penalty=penalty,
        irc_code=irc_code,
        mva_section=mva_section,
        shape=shape,
        color=color
    )

    return jsonify({
        "status": "success",
        "message": f"Sign '{display_name}' added to gallery successfully!",
        "item": {
            "id": new_id,
            "filename": filename,
            "display_name": display_name,
            "category": category
        }
    })


@app.route('/admin/api/gallery/delete/<int:item_id>', methods=['POST'])
def admin_gallery_delete(item_id):
    """
    Enables Admin to remove a traffic sign from the public gallery.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    fname = db.delete_gallery_item(item_id)
    return jsonify({
        "status": "success",
        "message": f"Sign removed from gallery successfully.",
        "deleted_filename": fname
    })


@app.route('/admin/api/change-password', methods=['POST'])
@app.route('/admin/api/update-credentials', methods=['POST'])
def admin_change_password():
    """
    Enables logged-in admin to securely change their username, password, or both.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() if request.is_json else request.form
    current_pwd = data.get("current_password", "").strip()
    new_username = data.get("new_username", "").strip()
    new_pwd = data.get("new_password", "").strip()
    confirm_pwd = data.get("confirm_password", "").strip()

    if not current_pwd:
        return jsonify({"error": "Current password is required to authorize changes"}), 400

    username = session.get("admin_user", "srushti@123")

    if new_pwd:
        if len(new_pwd) < 4:
            return jsonify({"error": "New password must be at least 4 characters long"}), 400
        if new_pwd != confirm_pwd:
            return jsonify({"error": "New password and confirmation do not match"}), 400

    if not new_pwd and (not new_username or new_username == username):
        return jsonify({"error": "Please enter a new username or new password to update"}), 400

    success, msg, final_username = db.update_admin_credentials(
        username,
        current_pwd,
        new_username=new_username if (new_username and new_username != username) else None,
        new_password=new_pwd if new_pwd else None
    )
    if not success:
        return jsonify({"error": msg}), 400

    session["admin_user"] = final_username
    return jsonify({
        "status": "success",
        "message": msg,
        "new_username": final_username
    })


@app.route('/admin/api/logs', methods=['GET'])
def admin_get_logs():
    """
    Fetches real-time prediction logs for admin table.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401

    limit = request.args.get('limit', 100, type=int)
    logs = db.get_all_prediction_logs(limit=limit)
    return jsonify({"status": "success", "logs": logs})


@app.route('/admin/export/logs-csv')
def admin_export_logs_csv():
    """
    Generates and downloads CSV file of all prediction logs.
    """
    if not session.get("admin_logged_in"):
        return redirect(url_for('admin_login'))

    logs = db.get_all_prediction_logs(limit=1000)

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow([
        "Log ID", "Timestamp", "Client IP", "Source", "Image Name",
        "Predicted Class", "Confidence", "Model Used", "Latency (ms)", "Recommended Action"
    ])

    for row in logs:
        cw.writerow([
            row["id"], row["timestamp"], row["client_ip"], row["source"],
            row["image_name"], row["predicted_class"], f"{row['confidence']*100:.2f}%",
            row["model_used"], row["latency_ms"], row["action_recommended"]
        ])

    output = io.BytesIO()
    output.write(si.getvalue().encode('utf-8'))
    output.seek(0)

    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"traffic_signal_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    )


@app.route('/admin/model-matrix')
def admin_model_matrix():
    """
    Serves confusion matrix image.
    """
    if not session.get("admin_logged_in"):
        return jsonify({"error": "Unauthorized"}), 401
    return send_from_directory(MODELS_FOLDER, "confusion_matrix.png")


def find_free_port(start_port=5050, max_tries=50):
    """
    Finds the first available port starting from start_port.
    Prevents WinError 10048 or port collision with other local projects.
    """
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
    return start_port


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Traffic Signal Recognition Server")
    parser.add_argument("--port", "-p", type=int, default=None, help="Port to run the server on (default: 5050)")
    parser.add_argument("--host", "-H", type=str, default="0.0.0.0", help="Host address (default: 0.0.0.0)")
    args = parser.parse_args()

    # Strictly default to Port 5050 for this project
    if args.port is not None:
        selected_port = args.port
    elif "PORT" in os.environ:
        selected_port = int(os.environ["PORT"])
    else:
        selected_port = 5050

    print("="*60)
    print("[SYSTEM] TRAFFIC SIGNAL RECOGNITION SERVER")
    print("------------------------------------------------------------")
    print(f"Public User Dashboard: http://127.0.0.1:{selected_port}/")
    print(f"Admin Portal URL:      http://127.0.0.1:{selected_port}/admin")
    print("Default Admin Login:   Username: admin | Password: admin")
    print(f"Port Setting:          Port {selected_port} (Port 5000 is preserved for your other project)")
    print("="*60)
    app.run(host=args.host, port=selected_port, debug=True)

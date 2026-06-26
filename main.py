from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")


def read_data():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def write_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def get_next_id(items):
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


@app.route("/")
def home():
    return jsonify({"message": "Focus Timer API is running"})


@app.route("/subjects", methods=["GET"])
def get_subjects():
    data = read_data()
    return jsonify(data["subjects"])


@app.route("/subjects", methods=["POST"])
def create_subject():
    data = read_data()
    body = request.get_json()

    new_subject = {
        "id": get_next_id(data["subjects"]),
        "name": body["name"]
    }

    data["subjects"].append(new_subject)
    write_data(data)

    return jsonify(new_subject)


@app.route("/subjects/<int:subject_id>", methods=["DELETE"])
def delete_subject(subject_id):
    data = read_data()

    data["subjects"] = [
        subject for subject in data["subjects"]
        if subject["id"] != subject_id
    ]

    write_data(data)
    return jsonify({"success": True})


@app.route("/sessions", methods=["GET"])
def get_sessions():
    data = read_data()

    subject_id = request.args.get("subject_id")
    date_range = request.args.get("range", "all")

    sessions = data["sessions"]

    if subject_id:
        sessions = [
            session for session in sessions
            if session["subject_id"] == int(subject_id)
        ]

    now = datetime.now()

    if date_range == "week":
        start_date = now - timedelta(days=7)
        sessions = [
            session for session in sessions
            if datetime.fromisoformat(session["created_at"]) >= start_date
        ]

    elif date_range == "month":
        start_date = now - timedelta(days=30)
        sessions = [
            session for session in sessions
            if datetime.fromisoformat(session["created_at"]) >= start_date
        ]

    return jsonify(sessions)


@app.route("/sessions", methods=["POST"])
def create_session():
    data = read_data()
    body = request.get_json()

    subject = next(
        subject for subject in data["subjects"]
        if subject["id"] == body["subject_id"]
    )

    new_session = {
        "id": get_next_id(data["sessions"]),
        "subject_id": body["subject_id"],
        "subject_name": subject["name"],
        "duration": body["duration"],
        "created_at": datetime.now().isoformat()
    }

    data["sessions"].append(new_session)
    write_data(data)

    return jsonify(new_session)


@app.route("/sessions/<int:session_id>", methods=["DELETE"])
def delete_session(session_id):
    data = read_data()

    data["sessions"] = [
        session for session in data["sessions"]
        if session["id"] != session_id
    ]

    write_data(data)
    return jsonify({"success": True})


@app.route("/stats", methods=["GET"])
def get_stats():
    data = read_data()
    sessions = data["sessions"]

    total_minutes = sum(session["duration"] for session in sessions)
    total_hours = round(total_minutes / 60, 1)

    now = datetime.now()
    week_start = now - timedelta(days=7)

    sessions_this_week = [
        session for session in sessions
        if datetime.fromisoformat(session["created_at"]) >= week_start
    ]

    by_subject = {}

    for session in sessions:
        name = session["subject_name"]

        if name not in by_subject:
            by_subject[name] = 0

        by_subject[name] += session["duration"]

    by_subject_list = [
        {"name": name, "minutes": minutes}
        for name, minutes in by_subject.items()
    ]

    weekdays = {
        "Mon": 0,
        "Tue": 0,
        "Wed": 0,
        "Thu": 0,
        "Fri": 0,
        "Sat": 0,
        "Sun": 0
    }

    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    for session in sessions:
        date = datetime.fromisoformat(session["created_at"])
        weekday = weekday_names[date.weekday()]
        weekdays[weekday] += session["duration"]

    focused_dates = {
        datetime.fromisoformat(session["created_at"]).date()
        for session in sessions
    }

    streak = 0
    today = datetime.now().date()

    while today - timedelta(days=streak) in focused_dates:
        streak += 1

    return jsonify({
        "streak": streak,
        "total_hours": total_hours,
        "sessions_this_week": len(sessions_this_week),
        "by_subject": by_subject_list,
        "by_weekday": weekdays
    })


if __name__ == "__main__":
    app.run(debug=True)
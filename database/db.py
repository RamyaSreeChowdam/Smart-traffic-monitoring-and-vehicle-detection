import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from detection.traffic_analyzer import empty_category_counts


_SQLITE_MIGRATION_ID = "sqlite-to-mongodb-v1"


def _read_sqlite(database_path):
    database_path = Path(database_path)
    if not database_path.is_file():
        return [], [], []

    connection = sqlite3.connect(str(database_path))
    connection.row_factory = sqlite3.Row
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        users = (
            [dict(row) for row in connection.execute("SELECT * FROM users")]
            if "users" in tables
            else []
        )
        sessions = (
            [dict(row) for row in connection.execute("SELECT * FROM sessions")]
            if "sessions" in tables
            else []
        )
        snapshots = (
            [dict(row) for row in connection.execute("SELECT * FROM count_snapshots")]
            if "count_snapshots" in tables
            else []
        )
        return users, sessions, snapshots
    finally:
        connection.close()


def _migrate_sqlite(database, database_path):
    if database.migrations.find_one({"_id": _SQLITE_MIGRATION_ID}):
        return

    users, sessions, snapshots = _read_sqlite(database_path)
    for user in users:
        username_key = user["username"].casefold()
        database.users.update_one(
            {"_id": username_key},
            {
                "$setOnInsert": {
                    "username": user["username"],
                    "username_key": username_key,
                    "password_hash": user["password_hash"],
                    "created_at": user["created_at"],
                    "legacy_id": user["id"],
                }
            },
            upsert=True,
        )
    if users:
        database.auth_state.update_one(
            {"_id": "initial_account"},
            {"$setOnInsert": {"created_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )

    for item in sessions:
        document = dict(item)
        document["_id"] = document["id"]
        database.sessions.update_one(
            {"_id": document["_id"]},
            {"$setOnInsert": document},
            upsert=True,
        )

    for item in snapshots:
        document = {
            "_id": f"sqlite:{item['id']}",
            "session_id": item["session_id"],
            "captured_at": item["captured_at"],
            "total_vehicles": item["total_vehicles"],
        }
        database.count_snapshots.update_one(
            {"_id": document["_id"]},
            {"$setOnInsert": document},
            upsert=True,
        )

    database.migrations.update_one(
        {"_id": _SQLITE_MIGRATION_ID},
        {"$setOnInsert": {"completed_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )


def init_db(mongodb_uri, database_name, sqlite_path):
    if not mongodb_uri:
        raise RuntimeError(
            "MONGODB_URI is not configured. Copy .env.example to .env and add your "
            "MongoDB Atlas connection string."
        )
    if "REPLACE_WITH_YOUR_DATABASE_PASSWORD" in mongodb_uri:
        raise RuntimeError(
            "Replace REPLACE_WITH_YOUR_DATABASE_PASSWORD in .env with the MongoDB "
            "database user's password before starting NexaFlow AI."
        )
    if not database_name or not database_name.strip():
        raise RuntimeError("MONGODB_DATABASE must contain a valid database name.")

    client = None
    try:
        client = MongoClient(
            mongodb_uri,
            appname="NexaFlow AI",
            serverSelectionTimeoutMS=20000,
            connectTimeoutMS=10000,
        )
        client.admin.command("ping")
        database = client[database_name]
        database.sessions.create_index(
            [("status", ASCENDING), ("completed_at", DESCENDING)],
            name="sessions_status_completed",
        )
        database.sessions.create_index(
            [("started_at", DESCENDING)],
            name="sessions_started",
        )
        database.count_snapshots.create_index(
            [("session_id", ASCENDING), ("captured_at", ASCENDING)],
            name="snapshots_session_time",
        )
        database.users.create_index(
            [("username_key", ASCENDING)],
            unique=True,
            name="users_username_key",
        )
        _migrate_sqlite(database, sqlite_path)
        return database
    except PyMongoError as error:
        if client is not None:
            client.close()
        raise RuntimeError(
            "Could not connect to MongoDB. Check MONGODB_URI, Atlas network access, "
            "and the database user's permissions."
        ) from error
    except sqlite3.Error as error:
        if client is not None:
            client.close()
        raise RuntimeError(
            "MongoDB is reachable, but the existing SQLite database could not be migrated."
        ) from error


def _user_document(user):
    if user is None:
        return None
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "password_hash": user["password_hash"],
    }


def get_user_by_username(database, username):
    return _user_document(
        database.users.find_one({"_id": username.casefold()})
    )


def create_user(database, username, password_hash):
    username_key = username.casefold()
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        database.users.insert_one(
            {
                "_id": username_key,
                "username": username,
                "username_key": username_key,
                "password_hash": password_hash,
                "created_at": created_at,
            }
        )
    except DuplicateKeyError:
        return False
    return True


def create_session(database, session_id, source_name, source_type):
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = "uploaded" if source_type == "video" else "processing"
    database.sessions.insert_one(
        {
            "_id": session_id,
            "id": session_id,
            "source_name": source_name,
            "source_type": source_type,
            "started_at": started_at,
            "completed_at": None,
            "status": status,
            "total_vehicles": 0,
            "car_count": 0,
            "bike_count": 0,
            "bus_count": 0,
            "truck_count": 0,
            "auto_rickshaw_count": 0,
            "density": "Low Traffic",
            "output_name": None,
            "error": None,
        }
    )


def start_processing(database, session_id):
    result = database.sessions.update_one(
        {"_id": session_id, "status": {"$in": ["uploaded", "failed"]}},
        {
            "$set": {
                "status": "processing",
                "error": None,
                "total_vehicles": 0,
                "car_count": 0,
                "bike_count": 0,
                "bus_count": 0,
                "truck_count": 0,
                "auto_rickshaw_count": 0,
                "output_name": None,
            }
        },
    )
    if result.modified_count:
        database.count_snapshots.delete_many({"session_id": session_id})
    return result.modified_count == 1


def finish_session(database, session_id, counts, density, output_name=None):
    counts = dict(empty_category_counts(), **counts)
    total = sum(counts.values())
    completed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    database.sessions.update_one(
        {"_id": session_id},
        {
            "$set": {
                "status": "completed",
                "completed_at": completed_at,
                "total_vehicles": total,
                "car_count": counts["car"],
                "bike_count": counts["bike"],
                "bus_count": counts["bus"],
                "truck_count": counts["truck"],
                "auto_rickshaw_count": counts["auto_rickshaw"],
                "density": density,
                "output_name": output_name,
                "error": None,
            }
        },
    )


def add_snapshot(database, session_id, total_vehicles, captured_at=None):
    captured_at = captured_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    database.count_snapshots.insert_one(
        {
            "session_id": session_id,
            "captured_at": captured_at,
            "total_vehicles": total_vehicles,
        }
    )


def fail_session(database, session_id, message):
    completed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    database.sessions.update_one(
        {"_id": session_id},
        {"$set": {"status": "failed", "completed_at": completed_at, "error": message[:500]}},
    )


def get_session(database, session_id):
    return database.sessions.find_one({"_id": session_id}, {"_id": 0})


def list_sessions(database, limit=100):
    return list(
        database.sessions.find({}, {"_id": 0})
        .sort("started_at", DESCENDING)
        .limit(limit)
    )


def dashboard_summary(database):
    totals_result = list(
        database.sessions.aggregate(
            [
                {"$match": {"status": "completed"}},
                {
                    "$group": {
                        "_id": None,
                        "total": {"$sum": "$total_vehicles"},
                        "car": {"$sum": "$car_count"},
                        "bike": {"$sum": "$bike_count"},
                        "bus": {"$sum": "$bus_count"},
                        "truck": {"$sum": "$truck_count"},
                        "auto_rickshaw": {"$sum": "$auto_rickshaw_count"},
                    }
                },
                {"$project": {"_id": 0}},
            ]
        )
    )
    totals = totals_result[0] if totals_result else {
        "total": 0,
        "car": 0,
        "bike": 0,
        "bus": 0,
        "truck": 0,
        "auto_rickshaw": 0,
    }
    latest = database.sessions.find_one(
        {"status": "completed"},
        {"_id": 0},
        sort=[("completed_at", DESCENDING)],
    )
    session_count = database.sessions.count_documents({"status": "completed"})
    return {
        "total": totals["total"],
        "categories": {
            key: totals[key]
            for key in ("car", "bike", "bus", "truck", "auto_rickshaw")
        },
        "latest": latest,
        "session_count": session_count,
    }


def analytics_data(database):
    categories_result = list(
        database.sessions.aggregate(
            [
                {"$match": {"status": "completed"}},
                {
                    "$group": {
                        "_id": None,
                        "car": {"$sum": "$car_count"},
                        "bike": {"$sum": "$bike_count"},
                        "bus": {"$sum": "$bus_count"},
                        "truck": {"$sum": "$truck_count"},
                        "auto_rickshaw": {"$sum": "$auto_rickshaw_count"},
                    }
                },
                {"$project": {"_id": 0}},
            ]
        )
    )
    categories = categories_result[0] if categories_result else {
        key: 0
        for key in ("car", "bike", "bus", "truck", "auto_rickshaw")
    }
    densities = {
        row["_id"]: row["count"]
        for row in database.sessions.aggregate(
            [
                {"$match": {"status": "completed"}},
                {"$group": {"_id": "$density", "count": {"$sum": 1}}},
            ]
        )
    }
    snapshots = list(
        database.count_snapshots.aggregate(
            [
                {
                    "$lookup": {
                        "from": "sessions",
                        "localField": "session_id",
                        "foreignField": "_id",
                        "as": "session",
                    }
                },
                {"$unwind": "$session"},
                {"$match": {"session.status": "completed"}},
                {"$sort": {"captured_at": DESCENDING}},
                {"$limit": 60},
                {
                    "$project": {
                        "_id": 0,
                        "captured_at": 1,
                        "total_vehicles": 1,
                    }
                },
            ]
        )
    )
    return {
        "categories": categories,
        "densities": densities,
        "timeline": [
            {"time": row["captured_at"], "total": row["total_vehicles"]}
            for row in reversed(snapshots)
        ],
    }

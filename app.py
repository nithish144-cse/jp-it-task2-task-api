"""
Task Management REST API
========================

A simple REST API built with Flask for managing tasks (to-do items).
Data is stored in memory (a Python list) and seeded with 3 sample tasks,
so no database setup is required.

Endpoints
---------
GET    /                Health check -> {"status": "ok", ...}
GET    /tasks           List all tasks
GET    /tasks/<id>      Get one task by id
POST   /tasks           Create a new task        (JSON body, "title" required)
PUT    /tasks/<id>      Update a task            (JSON body, partial update allowed)
DELETE /tasks/<id>      Delete a task

Status codes used
-----------------
200  OK              Successful GET / PUT / DELETE
201  Created         Successful POST
400  Bad Request     Invalid JSON or missing/invalid fields
404  Not Found       Task id does not exist (or unknown route)

All responses are JSON. Errors use the shape: {"error": "<message>"}

Author: Nithish V
Run:    python app.py   (then visit http://127.0.0.1:5000)
"""

from flask import Flask, jsonify, request

app = Flask(__name__)

# ---------------------------------------------------------------------------
# In-memory storage
# ---------------------------------------------------------------------------
# Each task is a dict: {"id": int, "title": str, "description": str,
#                       "completed": bool}
tasks = [
    {
        "id": 1,
        "title": "Learn Flask basics",
        "description": "Understand routes, request handling and JSON responses",
        "completed": True,
    },
    {
        "id": 2,
        "title": "Build Task Management API",
        "description": "Implement CRUD endpoints with proper status codes",
        "completed": False,
    },
    {
        "id": 3,
        "title": "Write API documentation",
        "description": "Document every endpoint with example requests and responses",
        "completed": False,
    },
]

# Counter for generating new ids (always increases, even after deletions)
next_id = 4


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def find_task(task_id):
    """Return the task dict with the given id, or None if not found."""
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None


def error_response(message, status_code):
    """Build a consistent JSON error response."""
    return jsonify({"error": message}), status_code


def validate_task_payload(data, require_title):
    """
    Validate the JSON payload for create/update.

    Returns (cleaned_fields, error_message). If error_message is not None,
    the payload is invalid and cleaned_fields should be ignored.
    """
    if data is None or not isinstance(data, dict):
        return None, "Request body must be valid JSON"

    cleaned = {}

    # title: required on create; if present on update it must be a non-empty string
    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not title.strip():
            return None, "'title' must be a non-empty string"
        cleaned["title"] = title.strip()
    elif require_title:
        return None, "'title' is required"

    # description: optional, must be a string if present
    if "description" in data:
        description = data["description"]
        if not isinstance(description, str):
            return None, "'description' must be a string"
        cleaned["description"] = description

    # completed: optional, must be a boolean if present
    if "completed" in data:
        completed = data["completed"]
        if not isinstance(completed, bool):
            return None, "'completed' must be a boolean (true/false)"
        cleaned["completed"] = completed

    return cleaned, None


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def health_check():
    """Health check endpoint to confirm the API is running."""
    return jsonify(
        {
            "status": "ok",
            "message": "Task Management API is running",
            "endpoints": [
                "GET /tasks",
                "GET /tasks/<id>",
                "POST /tasks",
                "PUT /tasks/<id>",
                "DELETE /tasks/<id>",
            ],
        }
    ), 200


@app.route("/tasks", methods=["GET"])
def get_tasks():
    """Return the list of all tasks."""
    return jsonify({"tasks": tasks, "count": len(tasks)}), 200


@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    """Return a single task by id, or 404 if it does not exist."""
    task = find_task(task_id)
    if task is None:
        return error_response(f"Task with id {task_id} not found", 404)
    return jsonify({"task": task}), 200


@app.route("/tasks", methods=["POST"])
def create_task():
    """
    Create a new task.

    Expected JSON body:
        {"title": "Buy groceries", "description": "Milk, eggs, bread",
         "completed": false}
    Only "title" is required.
    """
    global next_id

    data = request.get_json(silent=True)
    cleaned, error = validate_task_payload(data, require_title=True)
    if error:
        return error_response(error, 400)

    new_task = {
        "id": next_id,
        "title": cleaned["title"],
        "description": cleaned.get("description", ""),
        "completed": cleaned.get("completed", False),
    }
    next_id += 1
    tasks.append(new_task)

    return jsonify({"message": "Task created successfully", "task": new_task}), 201


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    """
    Update an existing task. Partial updates are allowed: send only the
    fields you want to change, e.g. {"completed": true}.
    """
    task = find_task(task_id)
    if task is None:
        return error_response(f"Task with id {task_id} not found", 404)

    data = request.get_json(silent=True)
    cleaned, error = validate_task_payload(data, require_title=False)
    if error:
        return error_response(error, 400)

    if not cleaned:
        return error_response(
            "No valid fields to update. Send at least one of: title, description, completed",
            400,
        )

    task.update(cleaned)
    return jsonify({"message": "Task updated successfully", "task": task}), 200


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """Delete a task by id, or 404 if it does not exist."""
    task = find_task(task_id)
    if task is None:
        return error_response(f"Task with id {task_id} not found", 404)

    tasks.remove(task)
    return jsonify({"message": f"Task with id {task_id} deleted successfully"}), 200


# ---------------------------------------------------------------------------
# Error handlers (keep every error response in JSON)
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def handle_not_found(error):
    return error_response("The requested resource was not found", 404)


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return error_response("Method not allowed for this endpoint", 405)


if __name__ == "__main__":
    # debug=True enables auto-reload during development.
    # Use a production server (e.g. gunicorn) for real deployments.
    app.run(debug=True, host="127.0.0.1", port=5000)

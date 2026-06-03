from flask import Flask, jsonify, request

from storage import TaskStore

app = Flask(__name__)
store = TaskStore()
VALID_STATUSES = ["pending", "in_progress", "done"]
ALLOWED_STATUSES = set(VALID_STATUSES)


def _error(message, status_code):
    return jsonify({"error": message}), status_code


def _validate_task_payload(data, require_title=False):
    if not isinstance(data, dict):
        return 400, {"error": "request body must be a JSON object"}

    has_title = "title" in data
    has_status = "status" in data

    if require_title and not has_title:
        return 400, {"error": "title is required"}

    if not require_title and not (has_title or has_status):
        return 400, {"error": "at least one of title or status must be provided"}

    if has_title:
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            return 400, {"error": "title must be a non-empty string"}

    if has_status and data.get("status") not in ALLOWED_STATUSES:
        return 422, {"error": "invalid status", "valid_statuses": VALID_STATUSES}

    return None


@app.route("/tasks", methods=["GET"])
def list_tasks():
    status = request.args.get("status")
    if status is None:
        return jsonify(store.list_all()), 200
    return jsonify(store.list_by_status(status)), 200


@app.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True)
    if data is None:
        data = {}

    validation_error = _validate_task_payload(data, require_title=True)
    if validation_error:
        status_code, body = validation_error
        return jsonify(body), status_code

    task = store.create(
        title=data.get("title"),
        status=data.get("status", "pending"),
    )
    return jsonify(task), 201


@app.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    task = store.get(task_id)
    if task is None:
        return _error("task not found", 404)
    return jsonify(task), 200


@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    if store.get(task_id) is None:
        return _error("task not found", 404)

    data = request.get_json(silent=True)
    if data is None:
        data = {}

    validation_error = _validate_task_payload(data, require_title=False)
    if validation_error:
        status_code, body = validation_error
        return jsonify(body), status_code

    updated_fields = {}
    if "title" in data:
        updated_fields["title"] = data.get("title")
    if "status" in data:
        updated_fields["status"] = data.get("status")

    task = store.update(task_id, **updated_fields)
    return jsonify(task), 200


@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    if not store.delete(task_id):
        return _error("task not found", 404)
    return "", 204


if __name__ == "__main__":
    app.run(debug=True, port=5000)

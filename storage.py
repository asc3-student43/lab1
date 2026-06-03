from itertools import count


class TaskStore:
    def __init__(self):
        self._tasks = {}
        self._ids = count(1)

    def reset(self):
        self._tasks = {}
        self._ids = count(1)

    def create(self, title, status="pending"):
        task_id = next(self._ids)
        task = {"id": task_id, "title": title, "status": status}
        self._tasks[task_id] = task
        return task

    def get(self, task_id):
        return self._tasks.get(task_id)

    def update(self, task_id, **fields):
        task = self._tasks.get(task_id)
        if task is None:
            return None
        task.update(fields)
        return task

    def delete(self, task_id):
        return self._tasks.pop(task_id, None) is not None

    def list_all(self):
        return list(self._tasks.values())

    def list_by_status(self, status):
        return [task for task in self._tasks.values() if task["status"] == status]

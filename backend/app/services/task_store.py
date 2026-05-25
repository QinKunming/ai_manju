"""
Task Store - File-based persistence for video generation task status
"""
import json
import os
import tempfile
from datetime import datetime, timedelta
from typing import Optional


class TaskStore:
    """File-backed task state store. Each task is a JSON file in store_dir."""

    def __init__(self, store_dir: str = "./temp/tasks"):
        self.store_dir = store_dir
        os.makedirs(store_dir, exist_ok=True)

    def _get_path(self, task_id: str) -> str:
        return os.path.join(self.store_dir, f"{task_id}.json")

    def create(self, task_id: str, task_data: dict) -> None:
        """Create a new task entry."""
        path = self._get_path(task_id)
        self._atomic_write(path, task_data)

    def update(self, task_id: str, **kwargs) -> None:
        """Read-modify-write: merge kwargs into existing task data."""
        path = self._get_path(task_id)
        if not os.path.exists(path):
            return
        data = self._read(path)
        if data is None:
            return
        data.update(kwargs)
        self._atomic_write(path, data)

    def get(self, task_id: str) -> Optional[dict]:
        """Get task data by ID."""
        path = self._get_path(task_id)
        if not os.path.exists(path):
            return None
        return self._read(path)

    def delete(self, task_id: str) -> None:
        """Delete a task entry."""
        path = self._get_path(task_id)
        if os.path.exists(path):
            os.remove(path)

    def list_all(self) -> list[dict]:
        """List all task entries."""
        tasks = []
        if not os.path.exists(self.store_dir):
            return tasks
        for filename in os.listdir(self.store_dir):
            if filename.endswith('.json'):
                path = os.path.join(self.store_dir, filename)
                data = self._read(path)
                if data:
                    tasks.append(data)
        return tasks

    def cleanup(self, max_age_hours: int = 24) -> int:
        """Remove task entries older than max_age_hours. Returns count of removed entries."""
        removed = 0
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        if not os.path.exists(self.store_dir):
            return removed
        for filename in os.listdir(self.store_dir):
            if not filename.endswith('.json'):
                continue
            path = os.path.join(self.store_dir, filename)
            data = self._read(path)
            if data is None:
                os.remove(path)
                removed += 1
                continue
            created_at = data.get("created_at", "")
            if created_at:
                try:
                    created_time = datetime.fromisoformat(created_at)
                    if created_time < cutoff:
                        os.remove(path)
                        removed += 1
                except (ValueError, TypeError):
                    pass
            else:
                # No created_at, use file modification time
                try:
                    mtime = datetime.fromtimestamp(os.path.getmtime(path))
                    if mtime < cutoff:
                        os.remove(path)
                        removed += 1
                except OSError:
                    pass
        return removed

    def _read(self, path: str) -> Optional[dict]:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def _atomic_write(self, path: str, data: dict) -> None:
        """Write data to file atomically using temp file + rename."""
        dir_name = os.path.dirname(path)
        os.makedirs(dir_name, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix='.json')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise


# Global instance
task_store = TaskStore()

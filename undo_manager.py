
import json
import shutil
from pathlib import Path
from datetime import datetime

from database.history import HistoryDatabase


class UndoManager:
    """Records file movements and restores them safely."""

    def __init__(self, history_file=None):
        if history_file is None:
            project_root = Path(__file__).resolve().parent.parent
            history_file = project_root / "logs" / "undo_history.json"

        self.history_file = Path(history_file)
        self.history_file.parent.mkdir(parents=True, exist_ok=True)

        self.database = HistoryDatabase()
        self.history = self.load_history()

    def load_history(self):
        if not self.history_file.exists():
            return []

        try:
            with open(self.history_file, "r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (json.JSONDecodeError, OSError):
            return []

    def save_history(self):
        temporary_file = self.history_file.with_suffix(".tmp")

        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(self.history, file, indent=4)

        temporary_file.replace(self.history_file)

    def record_move(self, original_path, destination_path):
        """Record a successfully completed movement."""

        record = {
            "original_path": str(Path(original_path).resolve()),
            "destination_path": str(Path(destination_path).resolve()),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "undone": False
        }

        self.history.append(record)
        self.save_history()

        return record

    def record_organization(self, results):
        """Record successful movements from organizer results."""

        recorded = 0

        for item in results.get("moved", []):

            if item.get("dry_run", True):
                continue

            original = item.get("original_path")

            if not original:
                continue

            self.record_move(
                original,
                item["destination"]
            )

            recorded += 1

        return recorded

    def get_history(self):
        return self.history.copy()

    def undo_last_move(self):
        """Restore the latest file movement."""

        for record in reversed(self.history):

            if record.get("undone", False):
                continue

            original = Path(record["original_path"])
            destination = Path(record["destination_path"])

            if not destination.exists():
                return {
                    "success": False,
                    "message": f"Organized file not found: {destination}"
                }

            if original.exists():
                return {
                    "success": False,
                    "message": f"Original location already contains a file: {original}"
                }

            try:
                original.parent.mkdir(parents=True, exist_ok=True)

                shutil.move(
                    str(destination),
                    str(original)
                )

                record["undone"] = True
                record["undone_at"] = datetime.now().isoformat(
                    timespec="seconds"
                )

                self.save_history()

                # Record the undo operation in SQLite.
                self.database.add_file_operation(
                    file_name=original.name,
                    original_path=destination,
                    destination_path=original,
                    category="Undo",
                    operation="undo",
                    status="completed"
                )

                return {
                    "success": True,
                    "message": f"Restored: {original.name}",
                    "original_path": str(original)
                }

            except Exception as error:
                return {
                    "success": False,
                    "message": str(error)
                }

        return {
            "success": False,
            "message": "No movements available to undo."
        }

    def undo_all(self):
        """Undo all available movements, newest first."""

        results = []

        while True:
            result = self.undo_last_move()
            results.append(result)

            if not result["success"]:
                break

        return results

    def clear_history(self):
        """Clear movement history without deleting files."""

        self.history = []
        self.save_history()


if __name__ == "__main__":

    manager = UndoManager()

    print("\nSMART FILE ORGANIZER - UNDO MANAGER")
    print("=" * 45)

    history = manager.get_history()

    print(f"Recorded movements: {len(history)}")

    if history:
        print("\nRecent movements:")

        for record in history[-5:]:
            status = "Undone" if record.get("undone") else "Active"

            print(
                f"{record['original_path']} -> "
                f"{record['destination_path']} [{status}]"
            )

    else:
        print("No movement history found.")

    print("\nUndo Manager initialized successfully.")

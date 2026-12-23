
import sqlite3
from pathlib import Path
from datetime import datetime


class HistoryDatabase:
    """Stores Smart File Organizer activity using SQLite."""

    def __init__(self, database_path=None):

        if database_path is None:
            project_root = Path(__file__).resolve().parent.parent
            database_path = project_root / "database" / "organizer.db"

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        self.create_tables()

    def connect(self):
        """Create a database connection."""

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def create_tables(self):
        """Create database tables if they do not exist."""

        with self.connect() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS file_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL,
                    original_path TEXT NOT NULL,
                    destination_path TEXT NOT NULL,
                    category TEXT,
                    operation TEXT NOT NULL,
                    status TEXT DEFAULT 'completed',
                    operation_date TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS duplicate_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_hash TEXT NOT NULL,
                    file_paths TEXT NOT NULL,
                    duplicate_count INTEGER DEFAULT 0,
                    wasted_space INTEGER DEFAULT 0,
                    scan_date TEXT NOT NULL
                )
            """)

            connection.commit()

    def add_file_operation(
        self,
        file_name,
        original_path,
        destination_path,
        category,
        operation="move",
        status="completed"
    ):
        """Save a file operation."""

        operation_date = datetime.now().isoformat(
            timespec="seconds"
        )

        with self.connect() as connection:

            cursor = connection.execute("""
                INSERT INTO file_history (
                    file_name,
                    original_path,
                    destination_path,
                    category,
                    operation,
                    status,
                    operation_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                file_name,
                str(original_path),
                str(destination_path),
                category,
                operation,
                status,
                operation_date
            ))

            connection.commit()
            return cursor.lastrowid

    def get_file_history(self, limit=100):
        """Get recent file operations."""

        with self.connect() as connection:

            rows = connection.execute("""
                SELECT * FROM file_history
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def add_duplicate_scan(
        self,
        file_hash,
        file_paths,
        duplicate_count,
        wasted_space
    ):
        """Save a duplicate detection result."""

        scan_date = datetime.now().isoformat(
            timespec="seconds"
        )

        paths_text = "\n".join(
            str(path) for path in file_paths
        )

        with self.connect() as connection:

            cursor = connection.execute("""
                INSERT INTO duplicate_history (
                    file_hash,
                    file_paths,
                    duplicate_count,
                    wasted_space,
                    scan_date
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                file_hash,
                paths_text,
                duplicate_count,
                wasted_space,
                scan_date
            ))

            connection.commit()
            return cursor.lastrowid

    def get_duplicate_history(self, limit=100):
        """Get recent duplicate detection records."""

        with self.connect() as connection:

            rows = connection.execute("""
                SELECT * FROM duplicate_history
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def get_statistics(self):
        """Get application activity statistics."""

        with self.connect() as connection:

            total_operations = connection.execute("""
                SELECT COUNT(*) FROM file_history
                WHERE status = 'completed'
            """).fetchone()[0]

            total_duplicates = connection.execute("""
                SELECT COALESCE(SUM(duplicate_count), 0)
                FROM duplicate_history
            """).fetchone()[0]

            total_wasted_space = connection.execute("""
                SELECT COALESCE(SUM(wasted_space), 0)
                FROM duplicate_history
            """).fetchone()[0]

            categories = connection.execute("""
                SELECT category, COUNT(*) AS total
                FROM file_history
                WHERE status = 'completed'
                GROUP BY category
                ORDER BY total DESC
            """).fetchall()

            return {
                "total_operations": total_operations,
                "total_duplicates": total_duplicates,
                "total_wasted_space": total_wasted_space,
                "categories": [dict(row) for row in categories]
            }

    # ==================== CLEAR HISTORY ====================

    def clear_file_history(self):
        """Delete all file operation history."""

        with self.connect() as connection:
            connection.execute("DELETE FROM file_history")
            connection.commit()

    def clear_duplicate_history(self):
        """Delete all duplicate scan history."""

        with self.connect() as connection:
            connection.execute("DELETE FROM duplicate_history")
            connection.commit()

    def clear_all_history(self):
        """Delete all history records from both tables."""

        with self.connect() as connection:

            connection.execute("DELETE FROM file_history")
            connection.execute("DELETE FROM duplicate_history")

            connection.commit()

    # ==================== TEST ====================


if __name__ == "__main__":

    database = HistoryDatabase()

    print("\n" + "=" * 50)
    print("       SMART FILE ORGANIZER DATABASE")
    print("=" * 50)

    print("\nDatabase initialized successfully!")

    print(f"Database location: {database.database_path}")

    statistics = database.get_statistics()

    print("\nDATABASE STATISTICS")
    print("-" * 35)

    print(
        f"Total file operations: "
        f"{statistics['total_operations']}"
    )

    print(
        f"Duplicate files detected: "
        f"{statistics['total_duplicates']}"
    )

    print(
        f"Potential wasted space: "
        f"{statistics['total_wasted_space']} bytes"
    )

    print("\nDatabase test completed successfully!")
    print("=" * 50)

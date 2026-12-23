
import shutil
import os
from pathlib import Path
from datetime import datetime


class LocalStorage:
    """Manages local computer files and folders."""

    def __init__(self):
        self.current_folder = None

    def select_folder(self, folder_path):
        """Select and validate a local folder."""
        folder = Path(folder_path).expanduser().resolve()

        if not folder.exists():
            return {
                "success": False,
                "message": "Folder does not exist."
            }

        if not folder.is_dir():
            return {
                "success": False,
                "message": "Selected path is not a folder."
            }

        self.current_folder = folder

        return {
            "success": True,
            "message": "Folder selected successfully.",
            "path": str(folder)
        }

    def list_files(self, folder_path=None, include_subfolders=False):
        """List files in a folder."""

        folder = (
            Path(folder_path).expanduser().resolve()
            if folder_path
            else self.current_folder
        )

        if folder is None or not folder.is_dir():
            return {
                "success": False,
                "files": [],
                "folders": [],
                "errors": ["Invalid folder path."]
            }

        files = []
        folders = []
        errors = []

        try:
            items = folder.rglob("*") if include_subfolders else folder.iterdir()

            for item in items:
                try:
                    if item.is_symlink():
                        continue

                    if item.is_file():
                        stat = item.stat()

                        files.append({
                            "name": item.name,
                            "path": str(item),
                            "extension": item.suffix.lower(),
                            "size": stat.st_size,
                            "modified": datetime.fromtimestamp(
                                stat.st_mtime
                            ).strftime("%Y-%m-%d %H:%M:%S")
                        })

                    elif item.is_dir():
                        folders.append({
                            "name": item.name,
                            "path": str(item)
                        })

                except OSError as error:
                    errors.append(f"{item}: {error}")

        except OSError as error:
            errors.append(str(error))

        return {
            "success": True,
            "files": files,
            "folders": folders,
            "total_files": len(files),
            "total_folders": len(folders),
            "errors": errors
        }

    def get_disk_space(self, path=None):
        """Get disk storage information."""

        target = Path(
            path or self.current_folder or Path.home()
        ).expanduser().resolve()

        try:
            usage = shutil.disk_usage(target)

            return {
                "success": True,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "used_percentage": round(
                    usage.used / usage.total * 100, 2
                ) if usage.total else 0
            }

        except OSError as error:
            return {
                "success": False,
                "message": str(error)
            }

    def get_file_info(self, file_path):
        """Get detailed information about a file."""

        file = Path(file_path).expanduser().resolve()

        if not file.exists() or not file.is_file():
            return {
                "success": False,
                "message": "File does not exist."
            }

        try:
            stat = file.stat()

            return {
                "success": True,
                "name": file.name,
                "path": str(file),
                "extension": file.suffix.lower(),
                "size": stat.st_size,
                "created": datetime.fromtimestamp(
                    stat.st_ctime
                ).strftime("%Y-%m-%d %H:%M:%S"),
                "modified": datetime.fromtimestamp(
                    stat.st_mtime
                ).strftime("%Y-%m-%d %H:%M:%S")
            }

        except OSError as error:
            return {
                "success": False,
                "message": str(error)
            }

    def move_file(self, source_path, destination_path):
        """Move a file without overwriting an existing file."""

        source = Path(source_path).expanduser().resolve()
        destination = Path(destination_path).expanduser().resolve()

        if not source.exists() or not source.is_file():
            return {
                "success": False,
                "message": "Source file does not exist."
            }

        if destination.exists():
            return {
                "success": False,
                "message": "Destination already exists."
            }

        try:
            destination.parent.mkdir(parents=True, exist_ok=True)

            shutil.move(str(source), str(destination))

            return {
                "success": True,
                "message": "File moved successfully.",
                "destination": str(destination)
            }

        except OSError as error:
            return {
                "success": False,
                "message": str(error)
            }

    def create_folder(self, folder_path):
        """Create a new folder."""

        folder = Path(folder_path).expanduser().resolve()

        try:
            folder.mkdir(parents=True, exist_ok=True)

            return {
                "success": True,
                "message": "Folder created successfully.",
                "path": str(folder)
            }

        except OSError as error:
            return {
                "success": False,
                "message": str(error)
            }

    def format_size(self, size):
        """Convert bytes to readable storage units."""

        size = float(size)

        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} PB"


if __name__ == "__main__":

    storage = LocalStorage()

    print("\n" + "=" * 50)
    print("          LOCAL STORAGE MANAGER")
    print("=" * 50)

    folder_path = input(
        "\nEnter a folder path to test: "
    ).strip().strip('"')

    result = storage.select_folder(folder_path)

    if result["success"]:

        print("\nFolder selected successfully!")
        print(f"Path: {result['path']}")

        scan = storage.list_files()

        print("\nFOLDER CONTENTS")
        print("-" * 35)

        print(f"Total files: {scan['total_files']}")
        print(f"Total folders: {scan['total_folders']}")

        for file in scan["files"][:10]:
            print(
                f"{file['name']} - "
                f"{storage.format_size(file['size'])}"
            )

        disk = storage.get_disk_space(folder_path)

        if disk["success"]:
            print("\nDISK SPACE")
            print("-" * 35)
            print(f"Total: {storage.format_size(disk['total'])}")
            print(f"Used: {storage.format_size(disk['used'])}")
            print(f"Free: {storage.format_size(disk['free'])}")
            print(f"Used: {disk['used_percentage']}%")

    else:
        print(f"\nError: {result['message']}")

    print("\nLocal storage test completed.")
    print("=" * 50)

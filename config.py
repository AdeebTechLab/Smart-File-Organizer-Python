
from pathlib import Path

# ==========================================
# APPLICATION INFORMATION
# ==========================================

APP_NAME = "Smart File Organizer"
APP_VERSION = "1.0.0"

# ==========================================
# APPLICATION THEME
# ==========================================

COLORS = {
    "background": "#071827",
    "sidebar": "#0B2032",
    "panel": "#10283B",
    "card": "#15344B",
    "primary": "#2696DC",
    "secondary": "#91A8B9",
    "white": "#F3F7FB",
    "success": "#27AE60",
    "danger": "#E74C3C",
    "warning": "#F39C12"
}

# ==========================================
# FILE CATEGORIES
# ==========================================

FILE_CATEGORIES = {
    "Images": [
        ".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".gif", ".bmp", ".dib",
        ".tif", ".tiff", ".webp", ".heic", ".heif", ".avif", ".ico", ".icns",
        ".svg", ".eps", ".ai", ".psd", ".raw", ".cr2", ".cr3", ".nef",
        ".arw", ".dng", ".orf", ".rw2", ".pef", ".xcf"
    ],
    "Documents": [
        ".pdf", ".doc", ".docx", ".docm", ".dot", ".dotx", ".txt", ".rtf",
        ".odt", ".ott", ".pages", ".tex", ".latex", ".md", ".markdown",
        ".rst", ".wpd", ".wps", ".msg", ".eml", ".odf", ".oxps", ".xps"
    ],
    "Spreadsheets": [
        ".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".ods", ".ots",
        ".csv", ".tsv", ".numbers", ".dbf"
    ],
    "Presentations": [
        ".ppt", ".pptx", ".pptm", ".pps", ".ppsx", ".pot", ".potx",
        ".odp", ".otp", ".key"
    ],
    "Videos": [
        ".mp4", ".m4v", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm",
        ".mpeg", ".mpg", ".mpe", ".mpv", ".3gp", ".3g2", ".mts", ".m2ts",
        ".vob", ".ogv", ".divx", ".asf", ".rm", ".rmvb"
    ],
    "Audio": [
        ".mp3", ".wav", ".aac", ".m4a", ".flac", ".ogg", ".oga", ".wma",
        ".aiff", ".aif", ".mid", ".midi", ".opus", ".amr", ".ape", ".alac",
        ".ac3", ".dts", ".mka"
    ],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".zst",
        ".tgz", ".tbz", ".tbz2", ".txz", ".lz", ".lzma", ".lzh", ".cab",
        ".iso", ".img", ".dmg", ".vhd", ".vhdx", ".ova", ".ovf"
    ],
    "Code and Development": [
        ".py", ".pyw", ".pyc", ".pyo", ".ipynb", ".java", ".class", ".jar",
        ".kt", ".kts", ".scala", ".groovy", ".js", ".jsx", ".mjs", ".cjs",
        ".ts", ".tsx", ".html", ".htm", ".css", ".scss", ".sass", ".less",
        ".php", ".phtml", ".rb", ".erb", ".go", ".rs", ".swift", ".m", ".mm",
        ".c", ".h", ".cpp", ".hpp", ".cc", ".cs", ".fs", ".vb", ".sql",
        ".sh", ".bash", ".zsh", ".ps1", ".psm1", ".bat", ".cmd", ".lua",
        ".r", ".R", ".pl", ".pm", ".dart", ".ex", ".exs", ".clj", ".cljs",
        ".hs", ".lhs", ".elm", ".vue", ".svelte", ".astro", ".json", ".jsonc",
        ".xml", ".xsd", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
        ".properties", ".env", ".lock", ".gradle", ".make", ".mk", ".cmake",
        ".dockerfile", ".tf", ".hcl", ".proto", ".graphql", ".gql"
    ],
    "Fonts": [
        ".ttf", ".otf", ".woff", ".woff2", ".eot", ".fon", ".fnt", ".pfb", ".pfm"
    ],
    "Databases": [
        ".db", ".db3", ".sqlite", ".sqlite3", ".mdb", ".accdb", ".mdf",
        ".ldf", ".bson", ".parquet", ".avro"
    ],
    "Design and 3D": [
        ".blend", ".fbx", ".obj", ".stl", ".3ds", ".dae", ".gltf", ".glb",
        ".step", ".stp", ".iges", ".igs", ".dwg", ".dxf", ".skp", ".max",
        ".ma", ".mb", ".c4d", ".3mf", ".amf", ".sldprt", ".sldasm", ".f3d",
        ".f3z", ".ipt", ".iam", ".indd", ".idml", ".afdesign", ".afphoto",
        ".afpub", ".xcf", ".kra", ".ase", ".aseprite"
    ],
    "Installers and Applications": [
        ".exe", ".msi", ".msix", ".appx", ".appxbundle", ".msp", ".app",
        ".apk", ".aab", ".ipa", ".deb", ".rpm", ".appimage", ".dylib", ".dll",
        ".so", ".sys", ".drv", ".ocx", ".com"
    ],
    "Backups and Data": [
        ".bak", ".backup", ".old", ".tmp", ".temp", ".dat", ".data", ".bin",
        ".log", ".dmp", ".dump", ".cache", ".sav", ".save", ".patch", ".diff"
    ],
    "Ebooks": [
        ".epub", ".mobi", ".azw", ".azw3", ".azw4", ".kfx", ".djvu", ".djv",
        ".cbr", ".cbz", ".cb7", ".cbt"
    ],
    "Subtitles and Playlists": [
        ".srt", ".ass", ".ssa", ".sub", ".vtt", ".sbv", ".mpl", ".m3u",
        ".m3u8", ".pls", ".xspf"
    ],
    "Certificates and Keys": [
        ".cer", ".crt", ".der", ".pem", ".p12", ".pfx", ".p7b", ".p7c",
        ".p7s", ".csr", ".keytab", ".pub", ".asc", ".gpg", ".sig"
    ],
    "Other Files": []  # Unknown extensions and files without an extension.
}

# ==========================================
# APPLICATION DIRECTORIES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

ASSETS_DIR = BASE_DIR / "assets"
LOGS_DIR = BASE_DIR / "logs"
CREDENTIALS_DIR = BASE_DIR / "credentials"

DATABASE_DIR = BASE_DIR / "database"

# ==========================================
# CLOUD STORAGE PROVIDERS
# ==========================================

CLOUD_PROVIDERS = {
    "Google Drive": {
        "enabled": True,
        "connected": False
    },

    "OneDrive": {
        "enabled": True,
        "connected": False
    },

    "Dropbox": {
        "enabled": True,
        "connected": False
    }
}

# ==========================================
# ORGANIZATION SETTINGS
# ==========================================

ORGANIZATION_SETTINGS = {
    "prevent_overwrite": True,
    "handle_duplicates": True,
    "preserve_original_files": False,
    "create_category_folders": True,
    "include_subfolders": False,
    "dry_run": True
}

# ==========================================
# SUPPORTED STORAGE TYPES
# ==========================================

STORAGE_TYPES = [
    "Computer Storage",
    "Google Drive",
    "OneDrive",
    "Dropbox"
]

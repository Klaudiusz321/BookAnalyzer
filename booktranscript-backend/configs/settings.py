import os
from pathlib import Path
from dotenv import load_dotenv

# Załaduj .env (jeśli istnieje)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

# --- Ustawienia aplikacji ---
APP_NAME = os.getenv("APP_NAME", "bookanalyzer-api")
APP_ENV = os.getenv("APP_ENV", "dev")

# Limity
MAX_PAGES_FREE = int(os.getenv("MAX_PAGES_FREE", "200"))
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "50"))

# Lokalny storage na uploady/cache
STORAGE_DIR = os.getenv("STORAGE_DIR", str(Path(__file__).resolve().parent.parent / "storage"))

# --- Database ---
# SQLite database is always enabled for local development.
# The DB file lives at STORAGE_DIR/local.db
DB_BACKEND = os.getenv("DB_BACKEND", "sqlite")  # "sqlite" (local) or "supabase" (cloud)

# Legacy Supabase vars – kept so old .env files don't crash
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SUPABASE_SCHEMA = os.getenv("SUPABASE_SCHEMA", "public")
SUPABASE_STORAGE_BUCKET = os.getenv("SUPABASE_STORAGE_BUCKET", "")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# For local dev, database is always enabled
ENABLE_DB = True
# Keep backward compat alias
ENABLE_SUPABASE = ENABLE_DB

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("ACDES_DB", os.path.join(BASE_DIR, "acdes.db"))
# Change this in production (set the environment variable ACDES_ADMIN_KEY)
ADMIN_KEY = os.environ.get("ACDES_ADMIN_KEY", "admin-secret-key")

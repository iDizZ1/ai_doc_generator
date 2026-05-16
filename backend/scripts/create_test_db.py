from pathlib import Path
import os
import sys

import psycopg2
from psycopg2 import sql

root = Path(__file__).resolve().parents[1]
env_path = root / ".env"
if not env_path.exists():
    print(".env not found", file=sys.stderr)
    sys.exit(1)

for line in env_path.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    if "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

name = os.environ.get("POSTGRES_TEST_DB", "ai_doc_generator_test")

conn = psycopg2.connect(
    host=os.environ["POSTGRES_SERVER"],
    port=os.environ["POSTGRES_PORT"],
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    dbname="postgres",
)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
if cur.fetchone():
    print(f"OK: database {name!r} already exists")
else:
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    print(f"OK: database {name!r} created")
cur.close()
conn.close()

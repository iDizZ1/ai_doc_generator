import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session


def _hard_reset(engine) -> None:
    with engine.connect() as conn:
        conn = conn.execution_options(isolation_level="AUTOCOMMIT")
        try:
            conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
            conn.execute(text("SET search_path TO public"))
        except Exception:
            pass

        conn.execute(
            text(
                """
DO $$
DECLARE r record;
BEGIN
  FOR r IN (
    SELECT n.nspname AS nsp, t.typname AS typ
    FROM pg_type t
    JOIN pg_namespace n ON n.oid = t.typnamespace
    WHERE t.typname = ANY (ARRAY[
      'users','refresh_tokens','repositories','analysis_jobs','documentation','repository_files'
    ])
  ) LOOP
    EXECUTE format('DROP TYPE IF EXISTS %I.%I CASCADE', r.nsp, r.typ);
  END LOOP;
END $$;
                """
            )
        )


@pytest.fixture(scope="session")
def _postgres_ok():
    from app.database.connection import engine
    from app.models.user import Base
    from sqlalchemy.exc import IntegrityError

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"Нет доступа к тестовой БД: {exc}")

    for _ in range(2):
        _hard_reset(engine)
        try:
            Base.metadata.create_all(bind=engine, checkfirst=True)
            break
        except IntegrityError:
            continue
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_db(_postgres_ok):
    from app.database.connection import engine
    from app.models.user import Base

    table_names = [t.name for t in Base.metadata.sorted_tables]
    if table_names:
        with engine.connect() as conn:
            conn = conn.execution_options(isolation_level="AUTOCOMMIT")
            conn.execute(text("TRUNCATE " + ", ".join(table_names) + " RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def db_session(_postgres_ok) -> Session:
    from app.database.connection import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(_postgres_ok):
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def user_headers(client: TestClient):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": "lab_user@example.com",
            "password": "password123",
            "full_name": "Lab User",
        },
    )
    assert r.status_code == 201, r.text
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "lab_user@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client: TestClient, db_session: Session):
    from app.models.user import User

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "lab_admin@example.com",
            "password": "password123",
            "full_name": "Lab Admin",
        },
    )
    u = db_session.query(User).filter(User.email == "lab_admin@example.com").first()
    assert u
    u.role = "admin"
    db_session.commit()
    db_session.expire_all()

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "lab_admin@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

import os, tempfile

folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = "sqlite:///" + folder.name + "/test.db"
if os.getenv("TWIGGY_TEST_PG") == "1":
    import psycopg, uuid
    from alembic.config import Config
    from alembic.command import upgrade

    host = "127.0.0.1:55433"
    dbname = "test_" + uuid.uuid4().hex
    with psycopg.connect(
        "postgresql://twiggy@" + host + "/postgres", autocommit=True
    ) as connection:
        connection.execute("CREATE DATABASE " + dbname)
    os.environ["DATABASE_URL"] = "postgresql+psycopg://twiggy@" + host + "/" + dbname
    upgrade(Config("alembic.ini"), "head")
from backend.app.db import *

if engine.dialect.name == "sqlite":
    meta.create_all(engine)
seed()
seed()

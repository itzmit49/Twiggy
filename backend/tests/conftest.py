import os, tempfile

folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = "sqlite:///" + folder.name + "/test.db"
from backend.app.db import *

meta.create_all(engine)
seed()
seed()

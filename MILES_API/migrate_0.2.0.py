"""Transactional migration to MILES_API schema v2."""

import sqlite3
import os
from contextlib import closing
from app.services.schema import initialize_schema


def migrate_v020(db_path: str) -> bool:

    try:
        directory = os.path.dirname(db_path)

        if directory:
            os.makedirs(directory, exist_ok=True)

        with closing(sqlite3.connect(
            db_path, timeout=10
        )) as conn:

            initialize_schema(conn)

        print("Migration v0.2.0 successful")
        return True

    except Exception as exc:
        print("Migration rejected:", exc)
        return False


if __name__ == "__main__":
    success = migrate_v020("./data/miles.db")
    exit(0 if success else 1)

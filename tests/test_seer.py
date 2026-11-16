import os
import glob
import sqlite3
import subprocess
import py_compile
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")

def test_python_scripts_syntax():
    py_files = glob.glob(os.path.join(SCRIPTS_DIR, "*.py"))
    assert len(py_files) > 0
    for py_file in py_files:
        py_compile.compile(py_file, doraise=True)

def test_fish_scripts_syntax():
    fish_files = glob.glob(os.path.join(SCRIPTS_DIR, "*.fish"))
    assert len(fish_files) > 0
    for fish_file in fish_files:
        res = subprocess.run(["fish", "-n", fish_file], capture_output=True, text=True)
        assert res.returncode == 0, f"Fish syntax error in {fish_file}: {res.stderr}"

def test_sqlite_schema_and_fts_triggers(tmp_path):
    db_file = tmp_path / "test_seer.db"
    conn = sqlite3.connect(str(db_file))
    cursor = conn.cursor()

    # Core table
    cursor.execute("""
    CREATE TABLE scripts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        path TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        extension TEXT,
        shebang TEXT,
        description TEXT,
        last_run DATETIME,
        run_count INTEGER DEFAULT 0,
        mtime REAL NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # FTS5 table
    cursor.execute("""
    CREATE VIRTUAL TABLE scripts_fts USING fts5(
        path,
        name,
        description,
        content='scripts',
        content_rowid='id'
    );
    """)

    # Triggers
    cursor.execute("""
    CREATE TRIGGER scripts_ai AFTER INSERT ON scripts BEGIN
        INSERT INTO scripts_fts(rowid, path, name, description) VALUES (new.id, new.path, new.name, new.description);
    END;
    """)
    cursor.execute("""
    CREATE TRIGGER scripts_ad AFTER DELETE ON scripts BEGIN
        INSERT INTO scripts_fts(scripts_fts, rowid, path, name, description) VALUES('delete', old.id, old.path, old.name, old.description);
    END;
    """)
    cursor.execute("""
    CREATE TRIGGER scripts_au AFTER UPDATE ON scripts BEGIN
        INSERT INTO scripts_fts(scripts_fts, rowid, path, name, description) VALUES('delete', old.id, old.path, old.name, old.description);
        INSERT INTO scripts_fts(rowid, path, name, description) VALUES (new.id, new.path, new.name, new.description);
    END;
    """)
    conn.commit()

    # Insert script
    cursor.execute("INSERT INTO scripts (path, name, extension, mtime, description) VALUES (?, ?, ?, ?, ?)",
                   ("/home/test/backup.sh", "backup.sh", ".sh", 1700000000.0, "Automated database backup routine"))
    conn.commit()

    # Verify FTS search
    cursor.execute("SELECT name FROM scripts_fts WHERE scripts_fts MATCH 'backup'")
    rows = cursor.fetchall()
    assert len(rows) == 1
    assert rows[0][0] == "backup.sh"

    # Update description and search new term
    cursor.execute("UPDATE scripts SET description = 'Nightly cloud backup' WHERE name = 'backup.sh'")
    conn.commit()
    cursor.execute("SELECT name FROM scripts_fts WHERE scripts_fts MATCH 'cloud'")
    rows = cursor.fetchall()
    assert len(rows) == 1

    # Delete and verify FTS empty
    cursor.execute("DELETE FROM scripts WHERE name = 'backup.sh'")
    conn.commit()
    cursor.execute("SELECT name FROM scripts_fts WHERE scripts_fts MATCH 'backup'")
    rows = cursor.fetchall()
    assert len(rows) == 0

    conn.close()

def test_dashboard_package_integrity():
    pkg_file = os.path.join(REPO_ROOT, "seer-dashboard", "package.json")
    assert os.path.exists(pkg_file)
    with open(pkg_file, "r") as f:
        content = f.read()
    assert "seer-dashboard" in content
    assert "vite" in content

#!/usr/bin/env python3
"""Build a D1-compatible ECDICT SQL import and a local SQLite size preview.

Uses only Python's standard library. The source CSV is not copied into Git.
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from pathlib import Path

COLUMNS = (
    "word", "phonetic", "definition", "translation", "pos", "collins",
    "oxford", "tag", "bnc", "frq", "exchange", "detail", "audio"
)
NUMERIC = {"collins", "oxford", "bnc", "frq"}
MAX_STATEMENT_BYTES = 80_000
BATCH_ROWS = 30

SCHEMA = """
CREATE TABLE ecdict_words (
  id INTEGER PRIMARY KEY,
  word TEXT NOT NULL,
  phonetic TEXT,
  definition TEXT,
  translation TEXT,
  pos TEXT,
  collins INTEGER,
  oxford INTEGER,
  tag TEXT,
  bnc INTEGER,
  frq INTEGER,
  exchange TEXT,
  detail TEXT,
  audio TEXT
);
"""

def clean_text(value: object) -> str:
    return str(value or "").replace("\x00", "").strip()

def as_int(value: object):
    raw = clean_text(value)
    if not raw:
        return None
    try:
        return int(float(raw))
    except (TypeError, ValueError):
        return None

def sql_value(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"

def row_values(row: dict, row_id: int):
    values = {"id": row_id}
    for name in COLUMNS:
        raw = row.get(name, "")
        values[name] = as_int(raw) if name in NUMERIC else clean_text(raw)
    if not values["word"]:
        return None
    return tuple([values["id"]] + [values[name] for name in COLUMNS])

def main():
    parser = argparse.ArgumentParser(description="Prepare ECDICT CSV for Cloudflare D1.")
    parser.add_argument("csv_file", help="Path to the upstream ecdict.csv file")
    parser.add_argument("--sql-out", default="ecdict-data.sql", help="Generated SQL import file")
    parser.add_argument("--preview-db", default="ecdict-preview.sqlite3", help="Local SQLite preview database")
    parser.add_argument("--max-db-mb", type=float, default=450.0,
                        help="Do not generate SQL if the indexed preview exceeds this size; 0 disables the guard (default: 450 MB)")
    args = parser.parse_args()

    source = Path(args.csv_file)
    if not source.is_file():
        parser.error(f"CSV file not found: {source}")

    sql_path = Path(args.sql_out)
    if sql_path.exists():
        sql_path.unlink()

    preview = Path(args.preview_db)
    if preview.exists():
        preview.unlink()
    conn = sqlite3.connect(str(preview))
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute(SCHEMA)

    insert_sql = "INSERT INTO ecdict_words (id, " + ", ".join(COLUMNS) + ") VALUES (" + ",".join("?" for _ in range(14)) + ")"
    count = 0
    skipped = 0
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = {str(h or "").strip().lower() for h in (reader.fieldnames or [])}
            missing = {"word", "translation", "definition"} - headers
            if missing:
                raise ValueError("CSV header is missing required columns: " + ", ".join(sorted(missing)))

            batch = []
            for source_row in reader:
                count += 1
                values = row_values({str(k or "").strip().lower(): v for k, v in source_row.items()}, count)
                if values is None:
                    skipped += 1
                    continue
                if any(isinstance(v, str) and len(v.encode("utf-8")) > 1_900_000 for v in values):
                    raise ValueError(f"Row {count} contains a field too large for D1.")
                batch.append(values)
                if len(batch) >= 1000:
                    conn.executemany(insert_sql, batch)
                    batch.clear()
            if batch:
                conn.executemany(insert_sql, batch)

        conn.execute("CREATE INDEX idx_ecdict_words_word_nocase ON ecdict_words(word COLLATE NOCASE)")
        conn.execute("CREATE TABLE ecdict_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO ecdict_meta(key,value) VALUES (?,?)",
                     ("source", "skywind3000/ECDICT · MIT License"))
        conn.commit()

        db_bytes = preview.stat().st_size
        db_mb = db_bytes / (1024 * 1024)
        print(f"CSV rows read: {count:,}")
        print(f"Dictionary rows imported to preview: {count - skipped:,}")
        print(f"Empty-word rows skipped: {skipped:,}")
        print(f"Indexed SQLite preview size: {db_mb:.1f} MB")
        print(f"Preview database: {preview.resolve()}")

        if args.max_db_mb > 0 and db_mb > args.max_db_mb:
            print(f"STOP: preview is larger than the {args.max_db_mb:.0f} MB safety threshold.", file=sys.stderr)
            print("Do not import this dataset into a 500 MB D1 database. Review a smaller dataset or a different storage plan.", file=sys.stderr)
            return 2

        sql_path = Path(args.sql_out)
        columns = "id, " + ", ".join(COLUMNS)
        with sql_path.open("w", encoding="utf-8", newline="\n") as out:
            out.write("-- ECDICT data import generated locally. See THIRD_PARTY_NOTICES.md.\n")
            cursor = conn.execute(f"SELECT {columns} FROM ecdict_words ORDER BY id")
            batch_sql = []
            for record in cursor:
                tuple_sql = "(" + ",".join(sql_value(v) for v in record) + ")"
                if len(tuple_sql.encode("utf-8")) > MAX_STATEMENT_BYTES:
                    raise ValueError("A single row exceeds D1's SQL statement size limit.")
                candidate = f"INSERT INTO ecdict_words ({columns}) VALUES\n" + ",\n".join(batch_sql + [tuple_sql]) + ";"
                if batch_sql and (len(batch_sql) >= BATCH_ROWS or len(candidate.encode("utf-8")) > MAX_STATEMENT_BYTES):
                    out.write(f"INSERT INTO ecdict_words ({columns}) VALUES\n" + ",\n".join(batch_sql) + ";\n")
                    batch_sql = [tuple_sql]
                else:
                    batch_sql.append(tuple_sql)
            if batch_sql:
                out.write(f"INSERT INTO ecdict_words ({columns}) VALUES\n" + ",\n".join(batch_sql) + ";\n")
            out.write("INSERT OR REPLACE INTO ecdict_meta(key,value) VALUES ('source','skywind3000/ECDICT · MIT License');\n")

        print(f"D1 SQL import file: {sql_path.resolve()}")
        print(f"SQL import size: {sql_path.stat().st_size / (1024 * 1024):.1f} MB")
        print("Next: apply migrations/0001_ecdict_schema.sql, import this SQL file, then apply migrations/0002_ecdict_indexes.sql.")
        return 0
    finally:
        conn.close()

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Convert Open English WordNet GWN-LMF XML(.gz) into small D1 SQL batches.

Uses only Python's standard library. The source dataset is never copied into Git.
"""
import argparse
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BATCH_ROWS = 15000
TABLES = ("synsets", "senses", "relations")


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def sql_text(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("\x00", "").replace("'", "''") + "'"


def insert(table, columns, values):
    return "INSERT OR REPLACE INTO wordnet_" + table + " (" + ",".join(columns) + ") VALUES (" + ",".join(sql_text(v) for v in values) + ");\n"


class BatchWriter:
    def __init__(self, out_dir, table, columns):
        self.out_dir = out_dir
        self.table = table
        self.columns = columns
        self.count = 0
        self.part = 0
        self.handle = None
        self.bytes_written = 0

    def write(self, values):
        if self.handle is None or self.count % BATCH_ROWS == 0:
            if self.handle:
                self.handle.close()
            self.part += 1
            path = self.out_dir / f"wordnet-{self.table}-{self.part:03d}.sql"
            self.handle = path.open("w", encoding="utf-8", newline="\n")
        statement = insert(self.table, self.columns, values)
        self.handle.write(statement)
        self.count += 1
        self.bytes_written += len(statement.encode("utf-8"))

    def close(self):
        if self.handle:
            self.handle.close()
            self.handle = None


def open_source(path):
    if path.suffix.lower() == ".gz":
        return gzip.open(path, "rb")
    return path.open("rb")


def main():
    parser = argparse.ArgumentParser(description="Prepare Open English WordNet 2025 SQL batches for Cloudflare D1.")
    parser.add_argument("source", help="Path to english-wordnet-2025.xml.gz (or uncompressed XML)")
    parser.add_argument("--out", default="wordnet-import", help="Output folder (default: wordnet-import)")
    parser.add_argument("--max-output-mb", type=int, default=450, help="Stop if generated SQL exceeds this size (default: 450 MB)")
    args = parser.parse_args()

    source = Path(args.source).expanduser()
    out_dir = Path(args.out).expanduser()
    if not source.is_file():
        parser.error(f"Source file not found: {source}")
    if args.max_output_mb < 1:
        parser.error("--max-output-mb must be at least 1")

    out_dir.mkdir(parents=True, exist_ok=True)
    writers = {
        "synsets": BatchWriter(out_dir, "synsets", ["synset_id", "ili", "pos", "definition", "examples"]),
        "senses": BatchWriter(out_dir, "senses", ["sense_id", "lemma", "lemma_norm", "pos", "synset_id", "lexical_entry_id"]),
        "relations": BatchWriter(out_dir, "relations", ["source_synset_id", "relation_type", "target_synset_id"]),
    }

    counts = {"synsets": 0, "senses": 0, "relations": 0}
    total_bytes = 0
    lexicon_seen = False

    try:
        with open_source(source) as stream:
            for event, elem in ET.iterparse(stream, events=("end",)):
                tag = local_name(elem.tag)
                if tag == "LexicalEntry":
                    lemma_elem = next((child for child in elem if local_name(child.tag) == "Lemma"), None)
                    if lemma_elem is not None:
                        lemma = lemma_elem.attrib.get("writtenForm", "").strip()
                        pos = lemma_elem.attrib.get("partOfSpeech", "")
                        if lemma:
                            for child in elem:
                                if local_name(child.tag) == "Sense":
                                    sense_id = child.attrib.get("id")
                                    synset_id = child.attrib.get("synset")
                                    if sense_id and synset_id:
                                        writers["senses"].write((sense_id, lemma, lemma.casefold(), pos, synset_id, elem.attrib.get("id")))
                                        counts["senses"] += 1
                    elem.clear()
                elif tag == "Synset":
                    synset_id = elem.attrib.get("id")
                    if synset_id:
                        definition = ""
                        examples = []
                        relations = []
                        for child in elem:
                            child_tag = local_name(child.tag)
                            if child_tag == "Definition":
                                definition = "".join(child.itertext()).strip()
                            elif child_tag == "Example":
                                example = "".join(child.itertext()).strip()
                                if example:
                                    examples.append(example)
                            elif child_tag == "SynsetRelation":
                                rel_type = child.attrib.get("relType")
                                target = child.attrib.get("target")
                                if rel_type and target:
                                    relations.append((synset_id, rel_type, target))
                        writers["synsets"].write((synset_id, elem.attrib.get("ili"), elem.attrib.get("partOfSpeech"), definition, json.dumps(examples, ensure_ascii=False)))
                        counts["synsets"] += 1
                        for relation in relations:
                            writers["relations"].write(relation)
                            counts["relations"] += 1
                    elem.clear()
                elif tag == "Lexicon":
                    lexicon_seen = True
                    elem.clear()

                if sum(w.bytes_written for w in writers.values()) > args.max_output_mb * 1024 * 1024:
                    raise RuntimeError(f"Generated SQL exceeded {args.max_output_mb} MB. No import has been performed; remove the output folder and review the source/limit.")

    except Exception as exc:
        for writer in writers.values():
            writer.close()
        raise

    for writer in writers.values():
        writer.close()

    if not lexicon_seen or not counts["synsets"] or not counts["senses"]:
        raise SystemExit("The file did not look like a supported GWN-LMF WordNet XML file. No database changes were made.")

    total_bytes = sum(w.bytes_written for w in writers.values())
    manifest = {
        "source_file": source.name,
        "format": "GWN-LMF XML",
        "synsets": counts["synsets"],
        "senses": counts["senses"],
        "relations": counts["relations"],
        "sql_bytes": total_bytes,
        "batch_rows": BATCH_ROWS,
        "load_order": ["synsets", "senses", "relations"],
        "note": "Import only after reviewing Cloudflare D1 storage and daily write quotas."
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    print(f"SQL batches saved in: {out_dir.resolve()}")
    print("No Cloudflare database was contacted or changed.")


if __name__ == "__main__":
    main()

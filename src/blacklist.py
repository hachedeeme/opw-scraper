import json
from pathlib import Path

BLACKLIST_PATH = Path(__file__).resolve().parent.parent / "config" / "blacklist.json"


def load_entries(path: Path = BLACKLIST_PATH) -> list[str | dict]:
  if not path.exists():
    return []
  return json.loads(path.read_text(encoding="utf-8"))


def entry_name(entry: str | dict) -> str:
  if isinstance(entry, str):
    return entry
  return entry["name"]


def load_names(path: Path = BLACKLIST_PATH) -> set[str]:
  return {entry_name(entry) for entry in load_entries(path)}


def add_entry(entry: dict, path: Path = BLACKLIST_PATH) -> None:
  name = entry.get("name") or entry["answer"]
  stored: dict[str, str] = {"name": name}
  if entry.get("source"):
    stored["source"] = entry["source"]
  entries = load_entries(path)
  if any(entry_name(item) == name for item in entries):
    return
  entries.append(stored)
  _write(entries, path)


def pop_entry(path: Path = BLACKLIST_PATH) -> str | dict | None:
  entries = load_entries(path)
  if not entries:
    return None
  removed = entries.pop()
  _write(entries, path)
  return removed


def _write(entries: list[str | dict], path: Path) -> None:
  path.write_text(
    json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
  )

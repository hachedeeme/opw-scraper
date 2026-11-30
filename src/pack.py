import argparse
import json
import sys
from pathlib import Path

from blacklist import load_names
from image_files import character_id
from images import SLOTS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHARACTERS_JSON = DATA_DIR / "characters_with_images.json"

PACKS = {
  "manga": {
    "id": "one-piece-manga",
    "title": "One Piece (manga)",
    "output": DATA_DIR / "pack-manga.json",
  },
  "anime": {
    "id": "one-piece-anime",
    "title": "One Piece (anime)",
    "output": DATA_DIR / "pack-anime.json",
  },
}

PACK_PROMPT = "¿Quién es?"


def card_images(local_images: dict | None, type: str) -> list[str]:
  if not local_images:
    return []
  slots = local_images.get(type) or {}
  return [path for slot in SLOTS if (path := slots.get(slot))]


def to_pack(
  characters: list[dict],
  type: str,
  excluded_names: set[str] | None = None,
) -> dict:
  spec = PACKS[type]
  excluded = excluded_names or set()
  cards = []
  for character in characters:
    images = card_images(character.get("local_images"), type)
    if not images or character["name"] in excluded:
      continue
    link = character["link"]
    cards.append(
      {
        "id": character_id(link),
        "answer": character["name"],
        "images": images,
        "source": link,
      }
    )
  return {
    "id": spec["id"],
    "title": spec["title"],
    "prompt": PACK_PROMPT,
    "cards": cards,
  }


def missing_images(pack: dict, data_dir: Path) -> list[str]:
  missing = []
  for card in pack["cards"]:
    for rel in card["images"]:
      if not (data_dir / rel).is_file():
        missing.append(rel)
  return missing


def main() -> None:
  parser = argparse.ArgumentParser(
    description="Convierte characters_with_images.json a packs de manga y anime."
  )
  parser.add_argument("--input", type=Path, default=CHARACTERS_JSON)
  parser.add_argument("--manga-output", type=Path, default=PACKS["manga"]["output"])
  parser.add_argument("--anime-output", type=Path, default=PACKS["anime"]["output"])
  args = parser.parse_args()

  characters = json.loads(args.input.read_text(encoding="utf-8"))
  excluded = load_names()
  outputs = {"manga": args.manga_output, "anime": args.anime_output}
  missing: list[str] = []
  for type, output in outputs.items():
    pack = to_pack(characters, type, excluded)
    blacklisted = sum(
      1
      for character in characters
      if card_images(character.get("local_images"), type)
      and character["name"] in excluded
    )
    omitted = len(characters) - len(pack["cards"]) - blacklisted
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
      json.dumps(pack, ensure_ascii=False, indent=2) + "\n",
      encoding="utf-8",
    )
    pack_missing = missing_images(pack, DATA_DIR)
    missing += pack_missing
    print(f"Cartas escritas: {len(pack['cards'])} en {output.name}")
    print(f"Personajes omitidos: {omitted}")
    print(f"En blacklist: {blacklisted}")
    print(f"Imágenes faltantes: {len(pack_missing)} {pack_missing}")
  if missing:
    sys.exit(1)


if __name__ == "__main__":
  main()

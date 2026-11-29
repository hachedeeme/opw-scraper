import argparse
import json
import sys
from pathlib import Path

from blacklist import load_names
from image_files import character_id

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHARACTERS_JSON = DATA_DIR / "characters_with_images.json"
PACK_JSON = DATA_DIR / "pack.json"

IMAGE_KEYS = ("manga", "pre_timeskip", "post_timeskip")

PACK_ID = "one-piece"
PACK_TITLE = "One Piece"
PACK_PROMPT = "¿Quién es?"


def card_images(local_images: dict | None) -> list[str]:
  if not local_images:
    return []
  return [path for key in IMAGE_KEYS if (path := local_images.get(key))]


def to_pack(characters: list[dict], excluded_names: set[str] | None = None) -> dict:
  excluded = excluded_names or set()
  cards = []
  for character in characters:
    images = card_images(character.get("local_images"))
    if not images:
      continue
    link = character["link"]
    card_id = character_id(link)
    if character["name"] in excluded:
      continue
    cards.append(
      {
        "id": card_id,
        "answer": character["name"],
        "images": images,
        "source": link,
      }
    )
  return {
    "id": PACK_ID,
    "title": PACK_TITLE,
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
    description="Convierte characters_with_images.json a un pack genérico."
  )
  parser.add_argument("--input", type=Path, default=CHARACTERS_JSON)
  parser.add_argument("--output", type=Path, default=PACK_JSON)
  args = parser.parse_args()

  characters = json.loads(args.input.read_text(encoding="utf-8"))
  excluded = load_names()
  pack = to_pack(characters, excluded)
  blacklisted = sum(
    1
    for character in characters
    if card_images(character.get("local_images")) and character["name"] in excluded
  )
  omitted = len(characters) - len(pack["cards"]) - blacklisted

  args.output.parent.mkdir(parents=True, exist_ok=True)
  args.output.write_text(
    json.dumps(pack, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
  )

  missing = missing_images(pack, DATA_DIR)
  print(f"Cartas escritas: {len(pack['cards'])} en {args.output.name}")
  print(f"Personajes omitidos: {omitted}")
  print(f"En blacklist: {blacklisted}")
  print(f"Imágenes faltantes: {len(missing)} {missing}")
  if missing:
    sys.exit(1)


if __name__ == "__main__":
  main()

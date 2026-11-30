import argparse
import json
from pathlib import Path
from urllib.parse import quote, unquote

from bs4 import BeautifulSoup
from curl_cffi import requests

from blacklist import load_names
from fetch import Fetcher
from image_files import download_images
from images import TYPES, parse_images

BASE_URL = "https://onepiece.fandom.com"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PAGES_DIR = DATA_DIR / "pages"
CHARACTERS_HTML = DATA_DIR / "List_of_Canon_Characters.html"
CHARACTERS_JSON = DATA_DIR / "characters.json"
IMAGES_JSON = DATA_DIR / "characters_with_images.json"
RAW_IMAGES_DIR = DATA_DIR / "raw_images"
IMAGES_DIR = DATA_DIR / "images"


def parse_characters(html: str) -> list[dict[str, str]]:
  soup = BeautifulSoup(html, "html.parser")
  table = soup.find("table")
  if table is None:
    raise SystemExit("No se encontró ninguna tabla en el HTML.")

  characters: dict[str, dict[str, str]] = {}
  for row in table.find_all("tr"):
    link = row.find("a")
    if link is None or not link.get("title"):
      continue
    name = link["title"]
    if "List of Canon Characters" in name:
      continue
    url = BASE_URL + link["href"]
    characters.setdefault(url, {"name": name, "link": url})
  return list(characters.values())


def _lacks(images: dict | None, type: str) -> bool:
  if not images:
    return True
  return not any(images[type].values())


def page_cache_path(link: str) -> Path:
  slug = unquote(link.rsplit("/wiki/", 1)[1])
  return PAGES_DIR / f"{quote(slug, safe='')}.html"


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--limit", type=int, default=None)
  args = parser.parse_args()

  fetcher = Fetcher()
  image_fetcher = Fetcher(delay=(0.3, 0.8))

  html = fetcher.get_html(f"{BASE_URL}/wiki/List_of_Canon_Characters", CHARACTERS_HTML)
  characters = parse_characters(html)
  excluded = load_names()
  blacklisted = [c for c in characters if c["name"] in excluded]
  characters = [c for c in characters if c["name"] not in excluded]
  CHARACTERS_JSON.write_text(
    json.dumps(characters, ensure_ascii=False, indent=2),
    encoding="utf-8",
  )
  print(f"{len(characters)} personajes en la lista")
  print(f"En blacklist: {len(blacklisted)}")

  if args.limit is not None:
    characters = characters[: args.limit]

  results = []
  failed = []
  failed_images = []
  for i, character in enumerate(characters, start=1):
    print(f"[{i}/{len(characters)}] {character['name']}")
    try:
      page = fetcher.get_html(character["link"], page_cache_path(character["link"]))
    except requests.exceptions.RequestException as e:
      print(f"  ERROR: {e}")
      failed.append(character["name"])
      continue

    images = parse_images(page)
    local_images = download_images(
      character["link"], images, image_fetcher, RAW_IMAGES_DIR, IMAGES_DIR
    )
    if images and local_images:
      failed_images += [
        f"{character['name']}:{type}:{slot}"
        for type, slots in images.items()
        for slot, url in slots.items()
        if url and not local_images[type][slot]
      ]
    results.append({**character, "images": images, "local_images": local_images})

  IMAGES_JSON.write_text(
    json.dumps(results, ensure_ascii=False, indent=2),
    encoding="utf-8",
  )

  print(f"\nGuardados {len(results)} en {IMAGES_JSON.name}")
  for type in TYPES:
    missing = sum(1 for result in results if _lacks(result["images"], type))
    print(f"Sin imagen de {type}: {missing}")
  print(f"Páginas fallidas: {len(failed)} {failed}")
  print(f"Imágenes fallidas: {len(failed_images)} {failed_images}")


if __name__ == "__main__":
  main()

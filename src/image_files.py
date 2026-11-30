import hashlib
from io import BytesIO
from pathlib import Path

from curl_cffi import requests
from PIL import Image

from fetch import Fetcher

MAX_SIZE = (600, 800)
QUALITY = 80


def character_id(link: str) -> str:
  return hashlib.sha1(link.encode("utf-8")).hexdigest()[:8]


def file_key(type: str, slot: str) -> str:
  if slot == "single":
    return type
  return f"{type}_{slot}"


def compress(data: bytes, dest: Path) -> None:
  with Image.open(BytesIO(data)) as img:
    if img.mode not in ("RGB", "RGBA"):
      img = img.convert("RGBA")
    img.thumbnail(MAX_SIZE)  # no agranda, solo reduce
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, "WEBP", quality=QUALITY, method=6)


def download_images(
  link: str,
  urls: dict[str, dict[str, str | None]] | None,
  fetcher: Fetcher,
  raw_dir: Path,
  out_dir: Path,
) -> dict[str, dict[str, str | None]] | None:
  if urls is None:
    return None

  char_id = character_id(link)
  paths: dict[str, dict[str, str | None]] = {}
  for type, slots in urls.items():
    paths[type] = {}
    for slot, url in slots.items():
      if url is None:
        paths[type][slot] = None
        continue

      key = file_key(type, slot)
      name = f"{char_id}_{key}.webp"
      dest = out_dir / type / name
      try:
        if not dest.exists():
          data = fetcher.get_bytes(url, raw_dir / type / f"{char_id}_{key}.orig")
          compress(data, dest)
      except (requests.exceptions.RequestException, OSError) as e:
        print(f"  ERROR con imagen {type}:{slot}: {e}")
        paths[type][slot] = None
        continue
      paths[type][slot] = f"{out_dir.name}/{type}/{name}"
  return paths

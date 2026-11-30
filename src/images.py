from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup

# Título de la pestaña en la wiki -> (tipo, clave)
TABS = {
  "Manga": ("manga", "single"),
  "Manga pre-timeskip": ("manga", "pre_timeskip"),
  "Manga post-timeskip": ("manga", "post_timeskip"),
  "Anime": ("anime", "single"),
  "Anime pre-timeskip": ("anime", "pre_timeskip"),
  "Anime post-timeskip": ("anime", "post_timeskip"),
}

TYPES = ("manga", "anime")
SLOTS = ("single", "pre_timeskip", "post_timeskip")


def clean_url(url: str) -> str:
  # Sacamos el ?cb=... para que apunte siempre a la última versión
  parts = urlsplit(url)
  return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def parse_images(html: str) -> dict[str, dict[str, str | None]] | None:
  soup = BeautifulSoup(html, "html.parser")
  infobox = soup.select_one("aside.portable-infobox")
  if infobox is None:
    return None

  images: dict[str, dict[str, str | None]] = {
    type: dict.fromkeys(SLOTS) for type in TYPES
  }
  for link in infobox.select("a.image[title]"):
    tab = TABS.get(link["title"])
    if tab is None or not link.get("href"):
      continue
    type, slot = tab
    if images[type][slot] is None:
      images[type][slot] = clean_url(link["href"])

  if not any(url for slots in images.values() for url in slots.values()):
    return None
  return images

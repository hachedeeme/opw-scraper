import json

from blacklist import entry_name, load_entries
from fetch import Fetcher
from main import BASE_URL, CHARACTERS_JSON, parse_characters


def _blacklist_keys(entries: list[str | dict]) -> tuple[set[str], set[str]]:
  links: set[str] = set()
  names: set[str] = set()
  for entry in entries:
    if isinstance(entry, str):
      names.add(entry)
      continue
    source = entry.get("source")
    if source:
      links.add(source)
    else:
      names.add(entry_name(entry))
  return links, names


def _rejected(character: dict[str, str], links: set[str], names: set[str]) -> bool:
  return character["link"] in links or character["name"] in names


def main() -> None:
  if not CHARACTERS_JSON.is_file():
    raise SystemExit(f"No está {CHARACTERS_JSON}")

  saved = json.loads(CHARACTERS_JSON.read_text(encoding="utf-8"))
  html = Fetcher().download_html(f"{BASE_URL}/wiki/List_of_Canon_Characters")
  wiki = parse_characters(html)
  links, names = _blacklist_keys(load_entries())
  saved_by_link = {character["link"]: character for character in saved}
  wiki_links = {character["link"] for character in wiki}

  new = [
    character
    for character in wiki
    if character["link"] not in saved_by_link and not _rejected(character, links, names)
  ]
  renamed = [
    (saved_by_link[character["link"]]["name"], character["name"], character["link"])
    for character in wiki
    if character["link"] in saved_by_link
    and saved_by_link[character["link"]]["name"] != character["name"]
  ]
  missing = [character for character in saved if character["link"] not in wiki_links]

  print(f"Nuevos: {len(new)}")
  for character in new:
    print(f"  {character['name']}")
    print(f"  {character['link']}")
  print(f"Mismo link, otro nombre: {len(renamed)}")
  for old, new_name, link in renamed:
    print(f"  {old} -> {new_name}")
    print(f"  {link}")
  print(f"En la lista y no en la tabla: {len(missing)}")
  for character in missing:
    print(f"  {character['name']}")
    print(f"  {character['link']}")
  print(f"En blacklist: {len(load_entries())}")


if __name__ == "__main__":
  main()

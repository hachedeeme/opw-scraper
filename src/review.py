import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from blacklist import add_entry, entry_name, load_entries, load_names, pop_entry
from pack import CHARACTERS_JSON, DATA_DIR, PACKS, to_pack

HOST = "127.0.0.1"
PORT = 8765
CURSOR_PATH = DATA_DIR / "review_index"
IMAGES_DIR = (DATA_DIR / "images").resolve()

PAGE = """\
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Revisar pack</title>
<style>
  body { font-family: sans-serif; margin: 24px; }
  .images { display: flex; gap: 12px; height: 70vh; }
  .images img { flex: 1; min-width: 0; object-fit: contain; }
  .actions { display: flex; gap: 8px; margin-top: 16px; }
  a { word-break: break-all; }
</style>
</head>
<body>
<p id="status"></p>
<h1 id="name"></h1>
<p><a id="link" href=""></a></p>
<div class="images" id="images"></div>
<div class="actions">
  <button id="drop" type="button">Sacar (s)</button>
  <button id="undo" type="button">Deshacer (u)</button>
  <button id="prev" type="button">Anterior (←)</button>
  <button id="next" type="button">Siguiente (→)</button>
</div>
<script>
const status = document.querySelector("#status");
const name = document.querySelector("#name");
const link = document.querySelector("#link");
const images = document.querySelector("#images");

function render(state) {
  const card = state.card;
  status.textContent = card
    ? state.index + " / " + state.pending
      + " en juego · " + state.blacklisted + " en la blacklist"
    : "No quedan cartas para revisar. "
      + state.blacklisted + " en la blacklist";
  name.textContent = card ? card.answer : "";
  link.textContent = card ? card.source : "";
  link.href = card ? card.source : "";
  images.replaceChildren();
  for (const path of (card ? card.images : [])) {
    const img = document.createElement("img");
    img.src = "/" + path;
    img.alt = "";
    images.append(img);
  }
  document.querySelector("#drop").disabled = !card;
  document.querySelector("#prev").disabled = !card;
  document.querySelector("#next").disabled = !card;
  document.querySelector("#undo").disabled = state.blacklisted === 0;
}

async function act(path) {
  const state = await fetch(path, {method: "POST"}).then((r) => r.json());
  render(state);
}

document.querySelector("#drop").onclick = () => act("/api/drop");
document.querySelector("#undo").onclick = () => act("/api/undo");
document.querySelector("#prev").onclick = () => act("/api/prev");
document.querySelector("#next").onclick = () => act("/api/next");
document.addEventListener("keydown", (event) => {
  if (event.key === "s") act("/api/drop");
  else if (event.key === "u") act("/api/undo");
  else if (event.key === "ArrowLeft") act("/api/prev");
  else if (event.key === "ArrowRight") act("/api/next");
});
fetch("/api/state").then((r) => r.json()).then(render);
</script>
</body>
</html>
"""


class ReviewSession:
  def __init__(self, cards: list[dict]) -> None:
    self.cards = cards
    self.index = _load_index()
    self.lock = threading.Lock()

  def payload(self) -> dict:
    with self.lock:
      return self._payload()

  def drop(self) -> dict:
    with self.lock:
      cards = self._pending()
      if cards:
        self.index %= len(cards)
        add_entry(cards[self.index])
      return self._stored_payload()

  def undo(self) -> dict:
    with self.lock:
      removed = pop_entry()
      if removed is not None:
        name = entry_name(removed)
        for index, card in enumerate(self._pending()):
          if card["answer"] == name:
            self.index = index
            break
      return self._stored_payload()

  def move(self, step: int) -> dict:
    with self.lock:
      cards = self._pending()
      if cards:
        self.index = (self.index + step) % len(cards)
      return self._stored_payload()

  def _pending(self) -> list[dict]:
    excluded = load_names()
    return [card for card in self.cards if card["answer"] not in excluded]

  def _payload(self) -> dict:
    cards = self._pending()
    blacklisted = len(load_entries())
    if not cards:
      return {
        "card": None,
        "index": 0,
        "pending": 0,
        "blacklisted": blacklisted,
      }
    self.index %= len(cards)
    return {
      "card": cards[self.index],
      "index": self.index + 1,
      "pending": len(cards),
      "blacklisted": blacklisted,
    }

  def _stored_payload(self) -> dict:
    result = self._payload()
    self._save_index()
    return result

  def _save_index(self) -> None:
    CURSOR_PATH.parent.mkdir(parents=True, exist_ok=True)
    CURSOR_PATH.write_text(str(self.index), encoding="utf-8")


def _load_index() -> int:
  try:
    return int(CURSOR_PATH.read_text(encoding="utf-8").strip())
  except (OSError, ValueError):
    return 0


def _image_file(url_path: str) -> Path | None:
  relative = unquote(url_path).lstrip("/")
  candidate = (DATA_DIR / relative).resolve()
  if candidate.is_file() and candidate.is_relative_to(IMAGES_DIR):
    return candidate
  return None


class Handler(BaseHTTPRequestHandler):
  session: ReviewSession

  def do_GET(self) -> None:
    path = urlsplit(self.path).path
    if path in ("/", "/index.html"):
      body = PAGE.encode()
      self._send(body, "text/html; charset=utf-8")
      return
    if path == "/api/state":
      self._json(self.session.payload())
      return
    image = _image_file(path)
    if image is not None:
      self._send(image.read_bytes(), "image/webp")
      return
    self.send_error(404)

  def do_POST(self) -> None:
    path = urlsplit(self.path).path
    if path == "/api/drop":
      self._json(self.session.drop())
    elif path == "/api/undo":
      self._json(self.session.undo())
    elif path == "/api/next":
      self._json(self.session.move(1))
    elif path == "/api/prev":
      self._json(self.session.move(-1))
    else:
      self.send_error(404)

  def log_message(self, format: str, *args: object) -> None:
    return

  def _json(self, payload: dict) -> None:
    self._send(
      json.dumps(payload).encode(),
      "application/json; charset=utf-8",
    )

  def _send(self, body: bytes, content_type: str) -> None:
    self.send_response(200)
    self.send_header("Content-Type", content_type)
    self.send_header("Content-Length", str(len(body)))
    self.end_headers()
    self.wfile.write(body)


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--type", choices=tuple(PACKS), default="manga")
  args = parser.parse_args()

  if not CHARACTERS_JSON.is_file():
    raise SystemExit(f"No está {CHARACTERS_JSON}")
  characters = json.loads(CHARACTERS_JSON.read_text(encoding="utf-8"))
  cards = to_pack(characters, args.type)["cards"]
  Handler.session = ReviewSession(cards)
  server = ThreadingHTTPServer((HOST, PORT), Handler)
  url = f"http://{HOST}:{PORT}/"
  print(f"Visor en {url}")
  threading.Timer(0.3, lambda: webbrowser.open(url)).start()
  try:
    server.serve_forever()
  except KeyboardInterrupt:
    print("\nBye")


if __name__ == "__main__":
  main()

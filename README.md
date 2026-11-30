# opw-scraper

Scraper de la wiki de One Piece (Fandom) que genera la base de datos para un juego personal de adivinar personajes.

## Qué hace

1. Baja la página `List of Canon Characters` y extrae nombre y link de cada personaje (sin repetidos).
2. Baja la página de cada personaje y busca en el infobox las imágenes de manga y de anime.
3. Descarga esas imágenes, las redimensiona y las comprime a WebP.
4. Escribe `data/characters_with_images.json` con las rutas locales.

Todo se cachea en disco: cada página y cada imagen se baja una sola vez. Si el script se corta, se relanza y retoma desde donde quedó.

## Requisitos

- [uv](https://docs.astral.sh/uv/)
- Python 3.12 (fijado con `uv python pin 3.12`)

## Instalación

```bash
git clone <repo> opw-scraper
cd opw-scraper
uv sync
```

`uv sync` crea el `.venv` e instala las dependencias de runtime (`beautifulsoup4`, `curl_cffi`, `pillow`) y de desarrollo (`ruff`).

## Uso

Desde la raíz del repo:

```bash
# Prueba rápida con los primeros 20 personajes
uv run python src/main.py --limit 20

# Corrida completa (la primera vez tarda, ver "Tiempos")
uv run python src/main.py
```

Al terminar imprime un resumen:

```
Guardados 776 en characters_with_images.json
Sin imagen de manga: 50
Sin imagen de anime: 79
Páginas fallidas: 0 []
Imágenes fallidas: 0 []
```

Si hay páginas o imágenes fallidas, alcanza con volver a ejecutar el comando: solo se reintenta lo que falta.

### Estilo de código

El proyecto usa [ruff](https://docs.astral.sh/ruff/) con **indentación de 2 espacios**:

```bash
uv run ruff format .
uv run ruff check . --fix
```

## Formato de salida

`data/characters_with_images.json` es una lista de objetos:

```json
{
  "name": "Monkey D. Luffy",
  "link": "https://onepiece.fandom.com/wiki/Monkey_D._Luffy",
  "images": {
    "manga": {
      "single": null,
      "pre_timeskip": "https://.../Monkey_D._Luffy_Manga_Pre_Timeskip_Infobox.png/revision/latest",
      "post_timeskip": "https://.../Monkey_D._Luffy_Manga_Post_Timeskip_Infobox.png/revision/latest"
    },
    "anime": {
      "single": null,
      "pre_timeskip": "https://.../Monkey_D._Luffy_Anime_Pre_Timeskip_Infobox.png/revision/latest",
      "post_timeskip": "https://.../Monkey_D._Luffy_Anime_Post_Timeskip_Infobox.png/revision/latest"
    }
  },
  "local_images": {
    "manga": {
      "single": null,
      "pre_timeskip": "images/manga/3f9a1c2e_manga_pre_timeskip.webp",
      "post_timeskip": "images/manga/3f9a1c2e_manga_post_timeskip.webp"
    },
    "anime": {
      "single": null,
      "pre_timeskip": "images/anime/3f9a1c2e_anime_pre_timeskip.webp",
      "post_timeskip": "images/anime/3f9a1c2e_anime_post_timeskip.webp"
    }
  }
}
```

Reglas del formato:

- `images` tiene las URLs originales de Fandom, sin el parámetro `?cb=...`, que apuntan siempre a la última versión.
- `local_images` tiene la misma forma, con rutas **relativas a `data/`**.
- Cada tipo tiene `single`, `pre_timeskip` y `post_timeskip`. Una pestaña `Manga` o `Anime` llena `single`. Las pestañas pre y post llenan esas claves y dejan `single` en `null`.
- Un tipo sin pestañas reconocidas queda con las tres claves en `null`. Si ningún tipo tiene URL, `images` y `local_images` quedan en `null`.
- Pestañas que no son manga ni anime (`NoPicAvailable`, retratos, etc.) se ignoran.
- Si una imagen individual falla al descargar, su entrada en `local_images` queda en `null`, pero la URL sigue en `images`.
- Los archivos van en `images/<tipo>/` y `raw_images/<tipo>/`. El nombre usa los primeros 8 caracteres del SHA-1 del link. Una pestaña sola es `<id>_manga.webp` o `<id>_anime.webp`. Pre y post llevan el tipo: `<id>_manga_pre_timeskip.webp`, `<id>_manga_post_timeskip.webp`, `<id>_anime_pre_timeskip.webp`, `<id>_anime_post_timeskip.webp`.

`data/characters.json` es la lista base (solo `name` y `link`).

## Pack genérico

`src/pack.py` convierte esa lista al formato que consume adb-guesser-app. No baja nada ni mueve imágenes: lee el JSON y escribe `data/pack-manga.json` y `data/pack-anime.json`.

```bash
uv run python src/pack.py
```

`--input`, `--manga-output` y `--anime-output` cambian las rutas. Por defecto lee `data/characters_with_images.json`.

```json
{
  "id": "one-piece-manga",
  "title": "One Piece (manga)",
  "prompt": "¿Quién es?",
  "cards": [
    {
      "id": "3f9a1c2e",
      "answer": "Monkey D. Luffy",
      "images": [
        "images/manga/3f9a1c2e_manga_pre_timeskip.webp",
        "images/manga/3f9a1c2e_manga_post_timeskip.webp"
      ],
      "source": "https://onepiece.fandom.com/wiki/Monkey_D._Luffy"
    }
  ]
}
```

- El pack de anime tiene `"id": "one-piece-anime"` y `"title": "One Piece (anime)"`. Cada carta lista solo las imágenes de ese tipo.
- `id` de cada carta es el mismo hash de 8 caracteres del nombre de archivo.
- `images` lista solo las rutas locales que existen, en orden `single`, `pre_timeskip`, `post_timeskip`. Siguen siendo relativas a `data/`.
- Se omite un personaje en el pack donde no tiene ninguna imagen local. El orden del resto es el de la lista de origen.
- Si alguna ruta no está en disco, el script lo imprime y termina con error.
- Los nombres de `blacklist.json` tampoco entran, en los dos packs. El resumen dice cuántos sacó por eso.

## Blacklist

`blacklist.json`, en la raíz del scraper, lista las cartas que no van al pack. Está fuera de `data/` para poder commitearlo. Empieza vacío.

```json
[
  "A O",
  {
    "name": "Monkey D. Luffy",
    "source": "https://onepiece.fandom.com/wiki/Monkey_D._Luffy"
  }
]
```

El filtro compara el nombre tal como figura en la lista de la wiki. Una entrada puede ser el nombre solo, para anotarlo a mano, o un objeto con `name` y `source` cuando la marca el visor.

Para marcarlas viendo la imagen y el nombre:

```bash
uv run python src/review.py
uv run python src/review.py --type anime
```

Abre `http://127.0.0.1:8765/`. Sin `--type` revisa el pack de manga. Sacar (`s`) agrega la carta y pasa a la siguiente que sigue en juego. Deshacer (`u`) quita la última marca. Anterior (`←`) y siguiente (`→`) recorren las que no están marcadas. El lugar donde quedaste se guarda en `data/review_index`.

`src/main.py` saca esos nombres al armar la lista inicial, antes de escribir `characters.json` y de bajar páginas. `src/pack.py` también los omite al escribir los dos packs, así no hace falta scrapear de nuevo. Los webp que ya estaban en `data/images/` se quedan, para poder revertir una marca sin re-descargar.

## Números actuales

| Dato | Valor |
|---|---|
| Personajes en la lista (sin repetidos) | 1547 |
| En blacklist, fuera del JSON | 771 |
| Guardados en `characters_with_images.json` | 776 |
| Sin imagen de manga | 50 |
| Sin imagen de anime | 79 |
| Cartas en `pack-manga.json` | 726 |
| Cartas en `pack-anime.json` | 697 |
| Peso de `data/images/` (WebP) | 91 MB |
| Peso de `data/raw_images/` (originales) | 279 MB |

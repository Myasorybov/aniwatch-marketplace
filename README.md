# AniWatch Marketplace

Официальный репозиторий плагинов, источников манги и тем для **AniWatch** (`v0.5.0+`).

## Подключение в AniWatch

Откройте вкладку **Маркет → Источники** и нажмите **GitHub AniWatch** (или вставьте URL вручную):

```text
https://raw.githubusercontent.com/Myasorybov/aniwatch-marketplace/main/index.json
```

## Каталог пакетов

### Источники манги (вдохновлены Mihon / Keiyoushi, Kotatsu, Aidoku, Suwayomi)
| Пакет | Языки | Описание |
|---|---|---|
| **MangaDex** (`mangadex-source`) | RU, EN, UK, JP, ZH, KO, ES, FR | Официальный REST API MangaDex, главы и переводы |
| **MangaShi (RU)** (`mangashi-source`) | RU | Русский каталог манги, манхвы и маньхуа |
| **Dynasty Scans** (`dynasty-scans-source`) | EN | Архив манги и ваншотов с открытым JSON API |
| **E-Hentai (18+)** (`ehentai-source`) | RU, EN, JP, ZH, KO | Архив манги и додзинси (с фильтром безопасности) |
| **nhentai API v2 (18+)** (`nhentai-source`) | RU, EN, JP, ZH, UK | Каталог додзинси и манги через API v2 |

### Видеоисточники и плагины плеера
| Пакет | Описание |
|---|---|
| **Hentasis Archive (18+)** (`hentasis-source`) | Видеокаталог 18+ с русской озвучкой |
| **Перерыв после трёх серий** (`break`) | Пауза автоперехода после 3 серий подряд |
| **Перерыв после двух серий** (`break-two`) | Пауза автоперехода после 2 серий подряд |

### Темы Liquid Glass
- **Sakura Night**, **Sakura Bloom**, **Lagoon**, **Hello Kitty Pink**, **Hello Kitty Neon**, **Starry Night**, **Aurora Waves**
- **Tokyo Midnight**, **Catppuccin Mocha**, **Crimson Velvet** *(эксклюзивы GitHub-каталога)*

## Пересборка `index.json`

```bash
python3 scripts/registry.py packages index.json
```

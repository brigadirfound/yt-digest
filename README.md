# yt-digest

![yt-digest](assets/cover.jpg)

[![Tests](https://github.com/brigadirfound/yt-digest/actions/workflows/ci.yml/badge.svg)](https://github.com/brigadirfound/yt-digest/actions/workflows/ci.yml)

Лёгкая CLI-утилита на Python для массовой выгрузки расшифровок YouTube-роликов по ссылкам, файлу со списком или поисковым запросам (с фильтрацией по просмотрам и сортировкой).

Готовый результат сохраняется в `transcripts/<video_id>.txt` с заголовком, каналом и разбивкой по таймкодам (~30 секунд на абзац), плюс общий реестр `transcripts/index.tsv`. Удобно скармливать в LLM для быстрого ресёрча ниши, разбора конкурентов или подготовки конспектов.

## Возможности

- Извлечение ID из любых форматов ссылок (`watch?v=`, `youtu.be/`, `shorts/`, `embed/` или голый 11-символьный ID).
- Поиск видео напрямую по запросам YouTube (`-q`) с сортировкой (`rel`, `views`, `views_year`) и отсевом по минимальному числу просмотров (`--min-views`).
- Автоматическое склеивание субтитров в читаемые абзацы с таймкодами `[MM:SS]` (приоритет языков: `ru`, `en`, `uk`).
- Пропуск уже скачанных роликов и сводный лог статусов в `transcripts/index.tsv`.

## Установка

```bash
pip install -r requirements.txt
```

## Примеры использования

```bash
# По прямым ссылкам
python yt_digest.py "https://youtu.be/dQw4w9WgXcQ" "https://www.youtube.com/watch?v=jNQXAC9IVRw"

# По поисковому запросу: топ-10 по просмотрам за год от 50 000 просмотров
python yt_digest.py -q "telegram bot llm agent" -n 10 -s views_year --min-views 50000

# Из текстового файла со ссылками (по одной на строку)
python yt_digest.py -f links.txt
```

## Тесты

```bash
python -m unittest discover -s tests -v
```

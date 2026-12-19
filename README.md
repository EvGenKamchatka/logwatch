# Logwatch — уведомления о событиях сети MikroTik в Telegram и MAX

Раз в минуту читает журналы роутеров через обёртку `ros-ro` (учётка
`watch_log_bot`, только чтение), фильтрует важное (критичные ошибки, подборы
паролей, DNS-ошибки, обрывы туннелей), следит за доступностью роутеров
(5 неудачных опросов подряд ≈ «лежит») и шлёт алерты в Telegram и MAX.
Опционально LLM (GigaChat через gpt2giga) переписывает сводку человеческим
текстом.

Дизайн: `kimi-knowledge-bundle/docs/superpowers/specs/2026-12-19-mikrotik-logwatch-design.md`.
План: там же в `docs/superpowers/plans/`.

## Запуск с ноутбука (разработка)

```
python3 -m logwatch --routers "..\kimi-knowledge-bundle\projects\mikrotik-tools\сеть\устройства.ini" \
  --secrets secrets.env --state state.json \
  --ros-ro "..\kimi-knowledge-bundle\projects\mikrotik-tools\bin\ros-ro" [--once] [--dry-notify]
```

`--dry-notify` печатает алерты вместо отправки, `--once` — один проход.

## Секреты

`secrets.env` (0600, не в git):

```
TELEGRAM_TOKEN=...
MAX_TOKEN=...
GIGACHAT_URL=     # пусто = LLM выключен
```

Токены берутся из `_private\credentials` (Telegram — <файл-токена-telegram>,
MAX — первая строка <файл-токена-max>). Пароль роутеров ros-ro читает сам:
при старте генерируются runtime-профили под `watch_log_bot`
(секрет `../../../_private/credentials/watch_log_bot.pass` от каталога
mikrotik-tools — на сервере `_private` кладётся рядом с клоном комплекта).

## Первый запуск

Боты не могут написать первыми: владелец шлёт любое сообщение боту в
Telegram и в MAX — chat_id подхватывается в ближайший цикл.

## Добавить роутер

Новый профиль в `устройства.ini` комплекта + рестарт контейнера.

## Деплой на server

См. `compose.yaml`: список файлов для копирования в его шапке. Контейнер
живёт рядом с gpt2giga, LLM — через `http://127.0.0.1:18090/v1`.

## Проверено на живой сети

19.12.2026, ноутбук владельца, опрос 23 живых роутеров сети через ros-ro:
23/24 курсоров встали (mt-atom офлайн — unreachable без падения цикла),
алертов при первом прогоне нет (история молчит, как задумано). Дым поймал
два дефекта до деплоя: профили без `auth=password` (KeyError в ros-ro) и
ведущий пробел строк журнала (парсер молчал).

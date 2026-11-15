# Deadlock Animations

MIT · [GitHub](https://github.com/RomaGrach/deadlock-animations)

Два навыка для **Codex и Claude Code**: постановочные сцены S2FM и захват игровых реплеев Deadlock. Windows x64. Рисованные диалоги в пакет не входят.

| Навык | Когда выбирать |
|---|---|
| `s2fm-deadlock` | Герои, готовые движения/локальная MoMask, DMX, камеры, свет, частицы и фоновый рендер |
| `deadlock-reels` | Локальные `.dem`, POV, игровые моменты, вертикальный монтаж |

Это пакет навыков **с исходниками собственного S2FM MCP-моста и очереди ресурсов**, а не установщик игры. Чистая установка S2FM требует отдельной подготовки совместимого SDK и native bridge. Игра, SDK, DLL, веса и чужая музыка не включены. Установка навыка сама по себе не означает готовность рендера.

## Быстрый старт

1. Распакуйте/клонируйте репозиторий. Для больших зависимостей и рендеров выберите диск с запасом места.
2. Установите навыки в рабочий проект (Python 3.12):

```powershell
python scripts/install_skills.py --agent codex --scope project --project D:/MyDeadlockProject
# либо Claude Code:
python scripts/install_skills.py --agent claude --scope project --project D:/MyDeadlockProject
```

Скрипт копирует оба самодостаточных skill-каталога, отказывается перезаписывать существующие. Для глобальной установки используйте `--scope user` или явный `--destination`. Поддерживается `--dry-run`.

3. Скопируйте `config/machine.example.json` в `config/machine.local.json`, заполните реальные абсолютные пути.
4. Выполните диагностику, которая не запускает игру, модели, MCP или GPU:

```powershell
python scripts/doctor.py --config config/machine.local.json --mode replay
python scripts/doctor.py --config config/machine.local.json --mode s2fm
```

5. Прочитайте [установку](docs/INSTALL_RU.md), затем [первую проверку](docs/FIRST_RUN_RU.md). Передайте агенту абсолютный путь конфигурации. **Зелёный doctor проверяет файлы и версии, а не совместимость игры и качество картинки.**

## Плагин

Claude Code может загрузить этот каталог как плагин:

```powershell
claude --plugin-dir D:/Tools/deadlock-animations
```

Для локального marketplace: `claude plugin marketplace add D:/Tools/deadlock-animations`, затем `claude plugin install deadlock-animations@deadlock-animations-marketplace`.
После публикации вместо локального пути можно указать GitHub `owner/repo`. Проверяйте `claude plugin validate .` установленной версией клиента.

Включены `.codex-plugin/plugin.json` и `.agents/plugins/marketplace.json` для Codex; надёжный запасной путь — установка skill-каталогов скриптом выше. Форматы упаковки сверены с [OpenAI plugins](https://github.com/openai/plugins) и [Claude plugin reference](https://code.claude.com/docs/en/plugins-reference). Полный импорт интерфейсом обоих клиентов на чистом ПК ещё не проверен.

Плагин намеренно не регистрирует eager MCP, hooks или автозапуск. S2FM MCP вызывается явно после настройки; чтение навыка не грузит GPU.

## Что прочитать

- [Приложения, зависимости, развёртывание S2FM](docs/INSTALL_RU.md)
- [Производительность и владение ресурсами](docs/PERFORMANCE_RU.md)
- [Проверки и устранение ошибок](docs/FIRST_RUN_RU.md)
- [Происхождение и границы подтверждения](docs/PROVENANCE_RU.md)
- [Сторонние компоненты](THIRD_PARTY_NOTICES.md)

## Запросы агенту

«Используй s2fm-deadlock. Конфиг: D:/Tools/deadlock-animations/config/machine.local.json. Проверь зависимости без запуска GPU, затем собери короткую сцену с двумя героями, готовым mocap и движущейся камерой. Сначала проверь 2 секунды, потом полный рендер. Не переключай мой рабочий стол».

«Используй deadlock-reels. Конфиг: …; локальный replay: …; игрок: … . Предложи моменты по реальным событиям, проверь один короткий захват и портретную обрезку, затем собери ролик».

## Проверка репозитория

```powershell
python scripts/validate_package.py
python -m unittest discover -s tests -v
```

Пакет подготовлен 16 ноября 2026. Совместимость native ABI, Dolly и игры перепроверяется после обновлений. Нулевая нагрузка во время рендера не обещается.

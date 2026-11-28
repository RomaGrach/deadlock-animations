# Deadlock Animations

**Постановочные сцены и игровые ролики Deadlock с Codex и Claude Code.**

[![Проверки GitHub Actions](https://github.com/RomaGrach/deadlock-animations/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/RomaGrach/deadlock-animations/actions/workflows/validate.yml)

**Windows x64** · **Версия 0.3.0** · [MIT](LICENSE)

[Быстрый старт](#быстрый-старт) · [Примеры запросов](#примеры-запросов) · [Документация](#документация)

| Навык | Что можно сделать |
| --- | --- |
| [**s2fm-deadlock**](skills/s2fm-deadlock/SKILL.md) | Поставить сцену в Source 2 Filmmaker. Перенести движение на героя, настроить мимику, реквизит, камеру и свет, проверить короткий фоновый рендер. |
| [**deadlock-reels**](skills/deadlock-reels/SKILL.md) | Найти моменты в локальном реплее `.dem`, снять POV выбранного игрока через Dolly и собрать вертикальный ролик. |

## Быстрый старт

Понадобятся **Windows x64**, драйвер видеокарты и установленный в Steam Deadlock, доступный в вашем аккаунте. Для записи реплеев нужен **NVIDIA NVENC**.

Скачайте [ZIP](https://github.com/RomaGrach/deadlock-animations/archive/refs/heads/main.zip) или клонируйте репозиторий. Откройте PowerShell в папке пакета и выполните команду.

```powershell
.\setup.ps1 -Features all -Agent both
```

| Если вам нужно | Параметр |
| --- | --- |
| Только сцены S2FM | `-Features s2fm` |
| Только игровые реплеи | `-Features replay` |
| S2FM и локальная генерация движения по тексту | `-Features momask` |
| Навыки только для одного агента | `-Agent codex` или `-Agent claude` |
| Зависимости для уже установленного плагина | `-Agent none` |
| Выбрать диск для SDK и кэшей | `-Root D:\DeadlockAnimations` |

Установщик загружает зависимости для выбранного режима. Для S2FM он готовит отдельный SDK, собирает MCP-мост и создаёт пустой DMX-шаблон. Для реплеев он настраивает Dolly и FFmpeg. Игровые файлы предоставляет ваша установка Steam.

1. Откройте `setup-report.json` в каталоге установки и проверьте результаты этапов.
2. Передайте агенту путь к `machine.local.json` из того же каталога.
3. Попросите короткую пробу на 1–3 секунды и просмотрите её перед полным рендером или захватом.

Параметры SDK, повтор прерванной загрузки и настройка Windows описаны в [инструкции по установке](docs/INSTALL_RU.md).

<details>
<summary>Установка как плагина</summary>

Для Codex в репозитории есть манифесты [плагина](.codex-plugin/plugin.json) и [marketplace](.agents/plugins/marketplace.json). Для установки навыков напрямую используйте `setup.ps1 -Agent codex`.

В Claude Code выполните две команды, чтобы добавить marketplace и установить плагин.

```text
/plugin marketplace add RomaGrach/deadlock-animations
/plugin install deadlock-animations@deadlock-animations-marketplace
```

Затем из скачанной копии репозитория запустите `setup.ps1 -Features all -Agent none`, чтобы подготовить зависимости. MCP запускается по запросу.

</details>

## Примеры запросов

**Постановочная сцена**

> Используй `s2fm-deadlock` и мой `machine.local.json`. Поставь сцену, где один герой передаёт другому предмет. Подбери движение, покажи передачу крупным планом и сначала отрендери короткую пробу, чтобы проверить кисти, положение предмета и кадрирование.

**Ролик из реплея**

> Используй `deadlock-reels`, мой `machine.local.json` и файл `.dem`. Найди моменты с выбранным игроком, сними короткую пробу от его лица и проверь, что в вертикальном кадре видны действие и HUD. Затем собери ролик.

## Профили рендера Reels

Профили **Fast** и **Full** сохраняют вертикальные кадры в EXR-RLE и собирают MP4 через NVENC при его наличии. [Установка, запуск и сравнение профилей](docs/REELS_RENDER_RU.md).

## Что нового в 0.3.0

- [Выбор источника движения](skills/s2fm-deadlock/references/motion-selection.md) помогает подобрать игровую анимацию, mocap или генерацию. Для отдельно установленного NVIDIA Kimodo есть подготовка траектории и преобразование SOMA BVH для импорта.
- [Постановка и камера](skills/s2fm-deadlock/references/staging-camera.md) описывает, как проверить попадание контрольных точек в кадр и выбрать участки для короткого превью.
- [Реквизит и проверка сцены](skills/s2fm-deadlock/references/performance.md) охватывает хват, мимику и запекание передачи предмета между руками через MCP.

## Документация

| Задача | Руководство |
| --- | --- |
| Установить пакет или выбрать отдельные компоненты | [Установка на Windows](docs/INSTALL_RU.md) |
| Сделать пробный рендер или устранить ошибку | [Первый запуск и диагностика](docs/FIRST_RUN_RU.md) |
| Сократить число прогонов и управлять нагрузкой | [Производительность](docs/PERFORMANCE_RU.md) |
| Проверить происхождение зависимостей и объём тестирования | [Источники](docs/PROVENANCE_RU.md) · [Сторонние компоненты](THIRD_PARTY_NOTICES.md) · [Проверки](VALIDATION.md) |

<details>
<summary>Проверки для разработчиков</summary>

```powershell
python scripts/validate_package.py
python -m unittest discover -s tests -v
```

CI проверяет целостность пакета и установку базовых инструментов на Windows. Совместимость SDK, игры и драйвера проверяется коротким запуском на вашем ПК.

</details>

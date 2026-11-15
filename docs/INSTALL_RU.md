# Установка на другом компьютере

## Что требуется

| Компонент | Реплеи | S2FM | Откуда |
|---|---|---|---|
| Windows x64, драйвер GPU, Steam и доступ к Deadlock | Да | Ресурсы игры | Собственная установка Steam |
| Python 3.12 x64 | Да | MCP/очередь | [python.org](https://www.python.org/downloads/windows/) |
| FFmpeg + FFprobe, одна папка | Да | Да | [FFmpeg](https://ffmpeg.org/download.html) |
| Dolly source + portable одного тега | Да | Нет | [upstream releases](https://github.com/cravvnn/deadlock-dolly/releases) |
| VirtualDesktop helper для версии Windows | Да | Нет | [MScholtes/VirtualDesktop](https://github.com/MScholtes/VirtualDesktop) |
| Совместимый SDK с S2FM и ресурсами | Нет | Да | Установить отдельно; ниже |
| Python 3.8 x64 + PySide2/shiboken2 5.15.2.1 | Нет | Native Qt bridge | [Python](https://www.python.org/downloads/windows/) / PyPI |
| ValveResourceFormat CLI | Нет | Каталог/декодирование моделей | [Source 2 Viewer](https://github.com/ValveResourceFormat/ValveResourceFormat/releases) |
| MSVC x64 Build Tools (cl/link) | Нет | Сборка bridge DLL | [Microsoft](https://visualstudio.microsoft.com/visual-cpp-build-tools/) |
| MoMask, PyTorch/CUDA, checkpoints | Нет | Только text-to-motion | [MoMask](https://github.com/EricGuo5513/momask-codes) |

Базовая целевая машина прошлых проверок: RTX 3060 12 ГиБ, RAM 32 ГиБ. Это **не минимальные требования** и не гарантия отсутствия лагов. Конкретные версии зафиксированы в исходном конвейере; обновление требует новой проверки.

## Навыки и конфигурация

`scripts/install_skills.py` копирует оба навыка в `.agents/skills` для Codex или `.claude/skills` для Claude Code. User scope: домашние каталоги этих же имён. Он не меняет агентские настройки, не включает MCP и не загружает зависимости. Не устанавливайте одновременно плагин и копии с теми же именами — возможны дубли.

Пути храните только в `config/machine.local.json` (игнорируется Git). `source`, `bundle`, `game`, `virtual_desktop`, `python_deps` нужны record.py. `runtime_root`, `sdk_root`, `project_root`, `python312_home`, `python38_home`, `ffmpeg`, `ffprobe`, `resource_desk` нужны S2FM. Примеры D: замените реальными путями. Для native C/Valve-конвертера используйте короткие ASCII-пути без кавычек, новой строки и завершающего слэша. FFprobe должен лежать рядом с FFmpeg: так работает текущий bridge.

## Реплеи

1. Установите Deadlock через Steam, получите `.dem` средствами игры. Один match ID не скачивает файл.
2. Скачайте Dolly source и portable **одного тега**, сверьте upstream digest. Пакетный record.py использует private API **v0.7.22-beta**; прежняя проверка была с build 6860. Это не поддержка текущей игры. Сначала используйте реальный compatibility preflight. Для нового тега адаптируйте API в отдельной копии и проведите короткую проверку; не меняйте pin/hash игры для обхода отказа.
3. Установите зависимости из этого тега в отдельный Python 3.12 environment или каталог `python_deps`. Исторически дополнительно использовался `soundfile==0.13.1`. Не смешивайте код и native DLL из разных релизов.
4. Укажите совместимый VirtualDesktop helper. Создайте отдельный виртуальный desktop; проверьте его наличие. `job.desktop` — **с 1**, CLI helper — **с 0**. Никогда не переключайте активный desktop скриптом.
5. Без `--record` record.py проверяет игру/демо/Dolly; затем сделайте один короткий захват. Исходная HUD-композиция рассчитана на 2560×1440; для другого размера измените layout, проверьте превью. Тест 1080p не доказывает правильность старой обрезки.

## S2FM runtime

**Граница переноса:** исходный хост использует отдельно настроенный CSDK 13 с настоящими ресурсами Deadlock и offline policy. В репозитории нет дистрибутива SDK и ссылки на непроверенный переупакованный бинарник. Установка Steam Deadlock сама по себе не устанавливает совместимый S2FM. [S2FM Mod Pack](https://github.com/TVConstantine/S2FM_Mod_Pack) — reference ABI/дополнительные средства, а не замена SDK. Получите совместимую установку отдельно и убедитесь, что доступ к ней и ресурсам у вас есть. Если её нет, агент должен назвать этот конкретный блокер, а не обещать автоматическую установку.

1. Заполните конфиг. Materialize создаёт **новый runtime_root** и не пишет в SDK/Steam:

```powershell
python scripts/materialize_runtime.py --config config/machine.local.json
```

Каталог не должен существовать; при повторной настройке выберите новый каталог и сохраните прежний. В шаблонах заменяются только заранее объявленные пути. `resource_desk` может указывать на уже используемую общую очередь; вторая очередь для одной GPU недопустима. Новая копия диспетчера создаётся в runtime_root/resource-desk, но не запускается автоматически.

2. Создайте Python 3.12 venv в `<runtime>/s2fm-file-mcp/.venv`, установите его requirements.txt. `mcp==2.3.0` — используемый API, не FastMCP 1.x. Установите runtime38-requirements.txt через Python 3.8 с `--target <runtime>/s2fm-file-mcp/runtime38`. Внутрипроцессный Qt использует отдельный Python 3.8; не подменяйте его 3.12.
3. Установите Source2Viewer-CLI и его соседние файлы в `<runtime>/s2fm-file-mcp/tools/vrf20/`; не копируйте один EXE без зависимостей. Версия 20 использовалась раньше; новое декодирование квалифицируйте заново.
4. В x64 Native Tools Command Prompt соберите `native/bridge.c`:

```text
cl /nologo /LD /O2 bridge.c /link /DEF:s2fm_mcp.def /OUT:s2fm_mcp.dll user32.lib
```

Рабочая папка — `<runtime>/s2fm-file-mcp/native`. Исходный `bridge.c` материализован с путями **этого ПК**. DLL прежнего компьютера использовать нельзя. Исходник ToolSystem2_001 зависит от ABI; совместимость с другим SDK не гарантирована.
5. Только в собственной SDK-копии: скопируйте DLL в `game/bin/win64/tools/s2fm_mcp.dll`. Сохраните резервные копии `game/bin/enginetools.txt` и `game/bin/sdkenginetools.txt`; в `m_EngineTools` по реальному KV3-синтаксису данного SDK добавьте запись `m_Name = "s2fm_mcp"`, `m_FriendlyName = "S2FM MCP background bridge"`, `m_Library = "tools/s2fm_mcp.dll"`, `m_AssetTypes = []`. Steam-установку не изменяйте. Подготовьте рабочий addon `deadlock_sfm_check` с совместимыми ресурсами. Наличие этих файлов проверяет doctor, их семантику подтверждает реальный импорт/рендер.
6. Worker сохраняет исходную проверку **SDK-scoped offline policy**: ожидает `sdk/_guard_tools/csdk_net_probe.exe` (копия Python 3.12 python.exe) и запрет исходящих соединений executable-файлов SDK. Probe использует установленный `python312_home`, запускает `guard/tools/probe_network.py` и ожидает WinError 10013 для двух тестовых адресов. `guard/wfp_offline.py` содержит существующую реализацию WFP по executable; она требует admin для установки/удаления фильтров, сохраняет `wfp_rules.json`, `--remove` отменяет свои фильтры. **Materialize/doctor её не запускают.** Перед применением проверьте SDK-путь и действующие ограничения компьютера. Не отключайте защиту и не удаляйте чужие правила. Если установка ограничений не разрешена, остановитесь на точном блокере. Worker/editor всегда запускаются обычным пользователем.
7. Создайте `project_root/MCP_Copies`, сохраните совместимую одношотовую DMX-сцену с картой и камерой в отдельном проекте; это исходный шаблон. Шаблон с игровыми ресурсами в Git не включён. Его подготовка в установленном редакторе — первоначальный шаг пользователя/администратора; дальнейшие сцены агент ведёт через MCP в фоне. `dmxconvert.exe` должен читать и обратно преобразовывать эту сцену.
8. Проверьте `doctor --mode s2fm`, затем каталог через `call.py --output ...`. Весь рабочий цикл выполняйте одним `--calls-file`. Для stdio MCP при ручном подключении: command=`<bridge>/.venv/Scripts/python.exe`, args=`["-X","utf8","<bridge>/server.py"]`, cwd=`<bridge>`. Автоподключение не требуется; один явный call.py сохраняет on-demand поведение.

## MoMask (необязателен)

В runtime включён wrapper `motion-generation/momask-local/generate.py`, но не окружение и веса. Клонируйте официальный MoMask в соседний `repo`, создайте `.venv` по upstream-зависимостям, установите официальные HumanML3D checkpoints в `repo/checkpoints/t2m` и CLIP ViT-B/32 в `weights/clip/ViT-B-32.pt`. wrapper `--check` перечисляет недостающие файлы без GPU. Исходный проверенный MoMask commit: `94a6636c9c463b7a9414c3401a6f1b67e6c51824`. Подберите PyTorch под драйвер/карту; не переносите CUDA wheels вслепую.

Запишите installation_manifest.json с фактическими URL, версиями, хешами, результатом wrapper `--check` и отдельным smoke generation. Не копируйте прежний статус «installed» как свой результат. При генерации MCP сам использует очередь ресурсов; готовый BVH/JSON затем переносится в реальную сцену и проверяется рендером. Веса не включены; права на них/данные проверяются отдельно от MIT исходников. Для первого S2FM-теста используйте встроенную Sequence: она не требует MoMask, CMU или Blender.

## Кодировщик

Адаптер record.py использует NVIDIA h264_nvenc: для захвата требуется совместимая NVIDIA GPU/драйвер, либо отдельно адаптированный и проверенный код захвата. Для монтажа в edit JSON можно задать `"video_encoder": "libx264"` — CPU без NVENC. Значение по умолчанию — h264_nvenc. Маленький CPU smoke-тест не измеряет скорость итогового 1080×1920/60 ролика.

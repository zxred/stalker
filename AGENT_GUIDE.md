# Stalker: рабочая база Flax 1.13.7015.2

Система и ПО описаны в [ENVIRONMENT.md](ENVIRONMENT.md). Проект: `GameProject/GameProject.flaxproj`, стартовая сцена: `Content/Scenes/Main.scene`, игровой код: `Source/Game/Bootstrap.cs` (оба пути относительно GameProject). Файлы правил сборки оканчиваются на `.Build.cs`. Две ссылки с именами `.Target.cs` оставлены для удобства. Blender 4.3.2 в проверенной системе: `/usr/bin/blender`.

## Начать на Linux x64

Команды выполняются из корня клона. Нужны Git LFS, Python 3.11+, .NET 10 SDK и зависимости из ENVIRONMENT.md. Используйте движок, только если ваша лицензия это разрешает.

```sh
./setup_engine.sh
python3 tools/check-linux.py
```

Обязательная первая команда ./setup_engine.sh проверяет имеющуюся установку либо скачивает у Flax две закреплённые версии архивов, проверяет SHA-256 и восстанавливает все 1272 файла (763631446 байт). Путь редактора: `./engine/linux/Binaries/Editor/Linux/Release/FlaxEditor`. Проект не обращается к движку, установленному на личном ПК. `tools/check-linux.py` запускает редактор без GUI, проверяет загрузку скомпилированной сборки C# с Bootstrap и останавливает тестовый процесс. В Linux это проверено. Для обычного интерактивного запуска:

```sh
./engine/linux/Binaries/Editor/Linux/Release/FlaxEditor -project GameProject
```

Используйте относительный путь из корня: в протестированной сборке абсолютный Unix-путь после `-project` дал «Missing project path». Проверить комплект: `python3 tools/audit_repo.py`

## Windows x64 Release

Наличие Windows Platform Data в Linux **не** включает Windows cooker: штатный Linux Editor при `-build Release.Windows` дошёл до компиляции C#, затем вернул код 1 с «Build platform Windows x64 is not supported». См. [регистрацию платформ](https://github.com/FlaxEngine/FlaxEngine/blob/1.13.7015.2/Source/Editor/Editor.Build.cs#L70-L86) и [проверку cooker](https://github.com/FlaxEngine/FlaxEngine/blob/1.13.7015.2/Source/Editor/Cooker/GameCooker.cpp#L409-L419). Готовая версия 0.3.1 собрана Windows Editor через Wine. Запускайте `Windows-x64/GameProject.exe` со всеми файлами из его папки. См. [проверки](Docs/FLAX.md).

На Windows x64 с Git и PowerShell 7: `./tools/test-windows.ps1`. Скрипт загружает проверенные по хешам Editor для Windows + Windows Platform Data + .NET SDK, вызывает штатный `Binaries/Editor/Win64/Release/FlaxEditor.exe -project GameProject -headless -mute -null -std -build Release.Windows`, проверяет архитектуру EXE, запускает игру с тестовым флагом и требует сообщение от Bootstrap. В успешной smoke-проверке `BuildTest` удаляется, остаётся отчёт в `.flax-stage/windows-receipt.json`.

CI: GitHub → Actions → **Windows x64 smoke build** → Run workflow (нужно подтвердить наличие прав на эту версию). Файл `.github/workflows/windows-smoke.yml`. В этой задаче Windows runner не запускался; достоверный признак успеха — зелёный job с квитанцией, а не просто скачанный FlaxGame.exe.

## Перед публикацией

В публичный репозиторий не выкладывайте бинарники или исходники Flax: храните только свою игру, сценарии и контрольные суммы. Полное дерево можно передавать только если это разрешено действующей лицензией и все получатели имеют необходимые права. Проверьте [FAQ Flax](https://flaxengine.com/faq/) и [лицензию](https://flaxengine.com/licensing/). Пакеты Flax берутся только с официального сервера. Не заносите в Git кеш, SDK или каталоги сборки. [Документация](https://docs.flaxengine.com/) · [исходники документации](https://github.com/FlaxEngine/FlaxDocs) · [командная строка редактора](https://docs.flaxengine.com/manual/editor/advanced/command-line-access.html).

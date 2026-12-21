# Среда создания базы Flax

Проверено в облаке: Debian GNU/Linux 13 (trixie), x86-64. Это не установки на ПК разработчика. В репозитории ОС, системные пакеты, Blender и .NET не считаются файлами Flax.

| Инструмент | Проверено / путь |
|---|---|
| Blender | **4.3.2**, `/usr/bin/blender`; проверить `blender --version` |
| Flax | последний стабильный релиз из официального каталога лаунчера `1.13.7015.2`, набор бинарников `Package_1_13_07015` |
| Linux Editor | `engine/linux/Binaries/Editor/Linux/Release/FlaxEditor` (ELF x86-64) |
| Flax.Build | `engine/linux/Binaries/Tools/Flax.Build` |
| Windows x64 platform data | `engine/linux/Source/Platforms/Windows/Binaries/Game/x64/{Debug,Development,Release}/` |
| .NET | SDK 10.0.405 linux-x64, runtime 10.0.16, официальный архив Microsoft, проверен SHA-512 |
| Clang / LLD | Debian 19.1.7; `clang`, `ld.lld` |
| Утилиты | Git LFS 3.6.1, curl 8.14.1, Info-ZIP UnZip 6.00 |

Система облака не даёт прав администратора. Штатный apt не получил блокировку `/var/lib/dpkg/lock-frontend`; это не обходилось модификацией системных каталогов. Подписанные Debian-пакеты были получены `apt-get update`/`apt-get download` с ключами архива Debian и распакованы `dpkg-deb -x` в **временный пользовательский sysroot**. X11 (Xlib, Xcursor, Xinerama) и Vulkan проверены программой на C: заголовки скомпилированы Clang, программа слинкована LLD и выполнилась с кодом 0. `ldd` у редактора разрешил все динамические библиотеки; установлен `libcurl-gnutls.so.4`.

На новом Debian/Ubuntu с административным доступом для системных пакетов:

```sh
sudo apt-get update
sudo apt-get install clang lld git-lfs curl unzip libx11-dev libxcursor-dev libxinerama-dev libvulkan1 libvulkan-dev
```

[Linux installation, включая требование .NET 10 и libcurl](https://docs.flaxengine.com/manual/get-started/linux.html). Поставьте SDK 10 в PATH из репозитория дистрибутива/Microsoft либо через официальный [SDK Linux x64](https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-linux-x64.tar.gz), проверив SHA-512 `04194d97c08e371b9a91fa0617ad23dc6b228d3f7c776201c01af1433d569f95f3f30c88c6617c3bbc70f54eb8b4c4333a8b02bdb3ec80fb684dce54e2a37da5`. [Официальный индекс хешей Microsoft](https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json). Если архив распакован в пользовательский каталог, установите `DOTNET_ROOT` на него, добавьте его в `PATH`, проверьте `dotnet --version`.

## Состав движка

В проверенной сборочной среде все **1 272 файла** из двух официальных пакетов совпали по SHA-256 с соответствующими распакованными файлами. Перекомпиляция движка из C++ не использовалась. Сохраняются также отладочная и Development-конфигурации из пакета. Это полный поставляемый набор Linux Editor + Windows Platform Data, не исходное дерево разработчиков Flax и не платформы Android/macOS/Linux Player и т.д.

| Официальный пакет | Байт | SHA-256 |
|---|---:|---|
| [FlaxEditorLinux.zip](https://vps3.flaxengine.com/store/builds/Package_1_13_07015/FlaxEditorLinux.zip) | 232730263 | `ee1406c35e0048ba11423e2ec52978d28e18da5fd02a42db96963ac3100b80fc` |
| [Windows.zip](https://vps3.flaxengine.com/store/builds/Package_1_13_07015/Windows.zip) | 32656357 | `01780dd721143092c31d42210835cb7868b38b02ba3b835db0b02ae981138e4c` |

Точная версия подтверждена [каталогом официального лаунчера](https://api.flaxengine.com/launcher/engine) и [анонсом 1.13.2](https://flaxengine.com/blog/flax-1-13-2-released/); GitHub `/releases/latest` на момент проверки ещё указывал на 1.13.1. Бинарники взяты с сервера Flax, а не с зеркала. Условия передачи Flax Editor/Engine другим лицам см. в [FAQ](https://flaxengine.com/faq/) и [лицензии Flax](https://flaxengine.com/licensing/). Файл Windows `FlaxGame.exe` из platform data сам по себе не доказывает, что проект был собран: результат headless-проверки описывается отдельно в `AGENT_GUIDE.md`.

## Проверка 0.3.1

Для Windows x64 использованы Windows Editor Flax 1.13.7015.2, Windows Platform Data этой версии, .NET SDK 10.0.405 и Wine 10. Движок собрал проект с параметрами `-project GameProject -headless -mute -null -std -build Release.Windows`. Графическая проверка запускала клиент с DirectX 11 через DXVK 2.6.2 на llvmpipe в отдельном виртуальном дисплее. См. [памятку](Docs/FLAX.md).

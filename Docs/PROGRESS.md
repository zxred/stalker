# ККЗ «Прометей» — контрольная точка первой итерации

![Предпросмотр из Blender Cycles, 1600 × 900](Frames/foyer.png)

Кадр выше получен в Blender 4.3.2 с тестовым освещением, отражающим покрытием пола и объёмным рассеянием. При 24 сэмплах шумоподавление сглаживает мелкую фактуру. В игровом рендере Flax освещение ещё требует настройки. На первом запуске D3D11 под Wine витраж виден, но интерьер слишком тёмный.

## Что сохранено

- Сцена `GameProject/Content/Scenes/Main.scene` объединяет фойе, кассы, аппаратную, лестницу, амфитеатр и сцену. В ней 13 статических моделей, 7 878 инстансов в Foliage и 273 коллайдера. Импортировано 118 ресурсов.
- В `GameProject/Content/Prometheus` лежат игровые ассеты. Исходные текстуры и фотосканы получены из [Poly Haven](https://polyhaven.com/license) под CC0. Имена исходников перечислены в `tools/art/fetch_sources.py`. Для Open Sans приложена [лицензия](../tools/art/LICENSE-OpenSans.txt).
- Windows Editor 1.13.7015.2 под Wine собрал Windows x64 Release из этой сцены с нулём ошибок. Проверка с `-headless -null -mute -std -stalker-bootstrap-smoke` загрузила сцену и завершилась с кодом 0. Это проверка загрузки. У сборки пока фиксированная камера и нет управления.
- Следующий шаг первой итерации — проверить назначение материалов и яркость света на реальном кадре Flax, затем добавить контроллер с инерцией, фонарик с подготовленными IES и звуком, меню и проверить движение во всех зонах. Затем собрать и проверить игровой билд. Вторая и третья итерации ещё впереди. Замеров GTX 1650 пока нет.

## Пересборка ассетов

Для открытия готового проекта достаточно установки движка по [инструкции](../AGENT_GUIDE.md). Генератор нужен при изменениях в геометрии, картах и графах. Для него нужны Blender 4.3.2, Python с NumPy, Pillow и SciPy, шрифты Open Sans и DejaVu Sans Mono. Из корня репозитория выполняются следующие команды.

```sh
python3 tools/art/fetch_sources.py
python3 tools/art/prepare.py
python3 tools/art/sound.py
blender -b --factory-startup --python-exit-code 1 --python tools/art/cinema.py
./engine/linux/Binaries/Editor/Linux/Release/FlaxEditor -project GameProject -std -headless -null -mute -prometheus-import
```

Последняя команда перезаписывает Main.scene из шаблона и данных Blender. Ручные изменения сцены предварительно сохраните. Файлы генератора лежат в `.flax-stage` и не входят в Git. Для офлайн-кадра используйте `FINAL=1 blender -b .flax-stage/Prometheus.blend --python-exit-code 1 --python tools/art/preview.py`. Сборки Blender с Open Image Denoise поддерживают добавочный параметр окружения `OIDN=1`. Кадр вверху обработан отдельным Intel Open Image Denoise 2.5.1.

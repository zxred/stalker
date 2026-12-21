# Проверка света и камеры в Flax 1.13.7015.2

## Если фонарь переключается, а на стене темно

1. В [Debug View](https://docs.flaxengine.com/manual/graphics/debugging-tools/debug-view.html) выберите **Shading Model**. В этой версии зелёный показывает Lit, розовый показывает Unlit. В старой сборке даже стены были розовыми. Проверьте также Normals и Diffuse.
2. Создавайте основу графа через [MaterialInfo.CreateDefault()](https://github.com/FlaxEngine/FlaxEngine/blob/1.13.7015.2/Source/Engine/Graphics/Materials/MaterialInfo.cs). Нулевое значение MaterialInfo.Default даёт Unlit. Такой материал виден за счёт Emissive и игнорирует свет. См. [Shading Models](https://docs.flaxengine.com/manual/graphics/materials/shading-models/index.html) и [Material Inputs](https://docs.flaxengine.com/manual/graphics/materials/material-inputs.html). В проекте пять исключений — стекло, линза, фон за окном, пыль и лучи.
3. Проверьте [Spot Light](https://docs.flaxengine.com/manual/graphics/lighting/light-types/spot-light.html), флаг SpotLights камеры и [IES](https://docs.flaxengine.com/manual/graphics/lighting/ies-profiles.html). Flax умножает мощность на TextureMultiplier профиля. У нас это учтено в BodyCamera.MeterBeam. Луч проверяет расстояние до препятствия и уменьшает мощность вблизи. Прозрачный витраж использует собственную сетку в DrawPass.Depth для [теней](https://docs.flaxengine.com/manual/graphics/lighting/shadows.html).
4. Проверяйте [адаптацию экспозиции](https://docs.flaxengine.com/manual/graphics/post-effects/eye-adaptation.html) после смены помещения. При оценке резкости можно независимо выключить [AA](https://docs.flaxengine.com/manual/graphics/post-effects/anti-aliasing.html) и оптику.

## Ввод

На Windows в режиме Locked движок обнуляет MousePositionDelta при возврате курсора в центр. В [Input.cpp](https://github.com/FlaxEngine/FlaxEngine/blob/1.13.7015.2/Source/Engine/Input/Input.cpp#L1166-L1171) оси обновляются до этого. Используйте [Virtual Input](https://docs.flaxengine.com/manual/input/virtual-input.html) и GetAxisRaw для Look X и Look Y. Короткие нажатия F и ПКМ сохраняются до следующего OnUpdate через события Input. Удержание не повторяет переключение.

## Как воспроизвести проверку

В корне клона откройте PowerShell. Для анализа PNG нужны Python, Pillow и NumPy.

```powershell
Start-Process .\Windows-x64\GameProject.exe -ArgumentList "-prometheus-light-test -quality=1 -d3d11 -mute" -Wait
python tools/check_lighting.py
```

Команда сохраняет восемь PNG в новой папке под `%LOCALAPPDATA%\zxred\Prometheus\Screenshots`. Можно передать путь к ней параметром скрипта. Сравнение центра с боковыми участками помогает отличить локальное пятно от изменения экспозиции. Числа описывают яркость пикселей на шкале 0–255. Это относительная проверка изображения.

| Средние, 960 × 540 | Выкл. | Вкл. |
|---|---:|---:|
| Стена у касс | 107,3 | 219,1 |
| Кресла | 29,2 | 95,7 |
| Проектор | 1,4 | 55,3 |

На участке пола в фойе 0,75% пикселей ярче 220. На афише вблизи доля выше 246 составила 0%. Ввод проверялся отдельно в окне игры, поскольку автоматическая серия управляет фонарём программно.

Среда проверки — Windows x64 Release под Wine, DXVK 2.6.2 и программный Vulkan llvmpipe. Библиотеки совместимости в игру не включены. Для измерения скорости и видеопамяти на видеокарте используйте режим из [PLAY.txt](PLAY.txt).

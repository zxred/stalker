using System;
using FlaxEngine;
using FlaxEngine.GUI;

namespace Stalker
{
    // One transparent overlay. The same row geometry is used for lettering, pointer and keyboard focus.
    internal sealed class RecorderMenu : Control
    {
        private static readonly Color Ink = new(.955f, .941f, .89f, 1);
        private static readonly Color Red = new(.95f, .091f, .04f, 1);
        private static readonly Color Muted = new(.885f, .91f, .92f, .69f);
        private const float Step = 59, MenuTop = 318, MenuLeft = 108, Track = MenuLeft + 238, Span = 244;
        private readonly Bootstrap _game;
        private readonly RecorderSettings _settings;
        private Float2 _lastMouse = new(-1, -1);
        private int _selected, _drag = -1;
        private bool _adjust;
        private Font _display, _button, _fine, _small;
        private float _fontScale;
        private float ScaleFactor => MathF.Max(.1f, MathF.Min(Width / 1024, Height / 720));
        private float Origin => (Height - ScaleFactor * 720) * .5f;
        private int Count => _adjust ? 4 : 3;

        internal RecorderMenu(Bootstrap game, UICanvas canvas)
        {
            _game = game;
            _settings = game.Options;
            AutoFocus = false;
            Parent = canvas.GUI;
            AnchorPreset = AnchorPresets.StretchAll;
            Offsets = Margin.Zero;
        }

        internal void Open()
        {
            _adjust = false;
            _selected = 0;
            _drag = -1;
            _lastMouse = Input.MousePosition;
            Visible = true;
        }

        private void Back()
        {
            if (_adjust)
            {
                _settings.Save();
                _adjust = false;
                _selected = 1;
            }
            else if (_game.Started)
                _game.Enter();
        }

        private void Activate(int row, int direction)
        {
            if (!_adjust)
            {
                if (row == 0) _game.Enter();
                if (row == 1)
                {
                    _adjust = true;
                    _selected = 0;
                }
                if (row == 2) Engine.RequestExit(0);
                return;
            }
            if (row == 3)
                Back();
            else if (row == 0)
            {
                int count = RecorderSettings.Names.Length;
                _settings.Profile = (_settings.Profile + direction + count) % count;
                _settings.Apply();
            }
            else
                _settings.SetLevel(row, (row == 1 ? _settings.Mouse : _settings.Volume) + direction * 5);
        }

        internal void Navigate()
        {
            if (Input.GetKeyDown(KeyboardKeys.Escape))
            {
                Back();
                return;
            }
            if (Input.GetKeyDown(KeyboardKeys.ArrowUp) || Input.GetKeyDown(KeyboardKeys.W))
                _selected = (_selected + Count - 1) % Count;
            if (Input.GetKeyDown(KeyboardKeys.ArrowDown) || Input.GetKeyDown(KeyboardKeys.S))
                _selected = (_selected + 1) % Count;
            bool left = Input.GetKeyDown(KeyboardKeys.ArrowLeft) || Input.GetKeyDown(KeyboardKeys.A);
            bool right = Input.GetKeyDown(KeyboardKeys.ArrowRight) || Input.GetKeyDown(KeyboardKeys.D);
            if (Input.GetKeyDown(KeyboardKeys.Return) || (_adjust && _selected < 3 && (left || right)))
            {
                Activate(_selected, left ? -1 : 1);
                return;
            }
            var p = Input.MousePosition;
            float x = p.X / ScaleFactor;
            float y = (p.Y - Origin) / ScaleFactor;
            int row = (int)MathF.Floor((y - MenuTop + 12) / Step);
            bool inside = row >= 0 && row < Count && x > MenuLeft - 25 && x < MenuLeft + (_adjust ? 573 : 236);
            if (inside && (p != _lastMouse || Input.GetMouseButtonDown(MouseButton.Left)))
                _selected = row;
            _lastMouse = p;
            if (inside && Input.GetMouseButtonDown(MouseButton.Left))
            {
                if (_adjust && (row == 1 || row == 2))
                    _drag = x >= Track - 10 ? row : -1;
                else
                    Activate(row, _adjust && x < Track + Span / 2 ? -1 : 1);
            }
            if (!Input.GetMouseButton(MouseButton.Left))
                _drag = -1;
            if (_drag >= 0)
                _settings.SetLevel(_drag, (int)MathF.Round((x - Track) * 100 / Span));
        }

        public override void Draw()
        {
            if (!_game.LightFace.IsLoaded || !_game.MediumFace.IsLoaded || Height < 1)
                return;
            float scale = ScaleFactor, origin = Origin;
            if (MathF.Abs(scale - _fontScale) > .001f)
            {
                _display = _game.LightFace.CreateFont(43 * scale);
                _button = _game.LightFace.CreateFont(18 * scale);
                _fine = _game.MediumFace.CreateFont(10 * scale);
                _small = _game.LightFace.CreateFont(14 * scale);
                _fontScale = scale;
            }
            void Bar(float x, float y, float w, float h, Color ink) =>
                Render2D.FillRectangle(new Rectangle(x * scale, origin + y * scale, w * scale, Math.Max(1, h * scale)), ink);
            void Label(Font font, string caption, float x, float y, Color ink) =>
                Render2D.DrawText(font, caption, ink, new Float2(MathF.Round(x * scale), MathF.Round(origin + y * scale)));
            var shade = new Color(.004f, .008f, .012f, _adjust ? .93f : .8f);
            var edge = new Color(.004f, .008f, .012f, 0);
            Render2D.FillRectangle(new Rectangle(0, 0, MathF.Min(Width, (_adjust ? 1060 : 795) * scale), Height),
                shade, edge, edge, shade);
            Bar(MenuLeft, 83, 8, 8, new Color(Red.R, Red.G, Red.B, .74f + .24f * MathF.Sin(_game.Clock * 3)));
            Label(_fine, "REC   //   PRIPYAT   //   PROMETHEUS", MenuLeft + 19, 77, Ink);
            Label(_display, _adjust ? "НАСТРОЙКИ" : "ПРОМЕТЕЙ", MenuLeft - 3, 177, Ink);
            Label(_fine, _adjust ? "ПАРАМЕТРЫ ЗАПИСИ" : "КИНОТЕАТР     /     ПРИПЯТЬ", MenuLeft + 2, 255, Muted);
            for (int i = 0; i < Count; i++)
            {
                float y = MenuTop + Step * i;
                bool focus = i == _selected;
                var color = focus ? Ink : Muted;
                if (focus)
                    Bar(MenuLeft - 22, y + 16, 11, 2, Red);
                if (!_adjust)
                {
                    var text = i == 0 ? (_game.Started ? "ПРОДОЛЖИТЬ" : "ВОЙТИ") : i == 1 ? "НАСТРОЙКИ" : "ВЫХОД";
                    Label(_button, text, MenuLeft, y, color);
                    continue;
                }
                string title = i switch { 0 => "Графика", 1 => "Чувствительность", 2 => "Громкость", _ => "НАЗАД" };
                Label(_small, title, MenuLeft, y + 3, color);
                if (i == 0)
                {
                    Label(_small, "‹", Track, y + 2, color);
                    Label(_small, RecorderSettings.Names[_settings.Profile], Track + 24, y + 3, color);
                    Label(_small, "›", Track + Span, y + 2, color);
                }
                if (i == 1 || i == 2)
                {
                    int level = i == 1 ? _settings.Mouse : _settings.Volume;
                    Bar(Track, y + 17, Span, 1, new Color(1, 1, 1, .24f));
                    Bar(Track, y + 17, Span * level / 100, 2, color);
                    Bar(Track + Span * level / 100 - 1, y + 12, 3, 12, focus ? Red : Ink);
                    Label(_fine, level.ToString(), Track + Span + 18, y + 8, color);
                }
            }
            Label(_fine, _adjust ? "←  →    ИЗМЕНИТЬ      /      ESC    НАЗАД" :
                "WASD    ХОДЬБА       SHIFT    БЕГ       ПРОБЕЛ    ПРЫЖОК       F    ФОНАРЬ       ESC    МЕНЮ",
                MenuLeft, 619, Muted);
        }
    }
}

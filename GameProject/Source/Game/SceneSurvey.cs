using System;
using System.IO;
using FlaxEngine;

namespace Stalker
{
    // Repeatable views. The normal player settings file stays untouched.
    internal sealed class SceneSurvey
    {
        private static readonly (string Name, Vector3 Eye, Vector3 Target, bool Torch)[] Shots =
        {
            ("01-foyer", new Vector3(659, 143, 429), new Vector3(-110, 229, -737), false),
            ("02-stalls", new Vector3(-27, 159, 1477), new Vector3(0, 40, 3535), true),
            ("03-projection", new Vector3(557, 489, 1152), new Vector3(222, 478, 1343), true),
            ("04-mosaic", new Vector3(-285, 96, -154), new Vector3(98, 251, -796), false),
            ("05-stage", new Vector3(756, -17, 3503), new Vector3(-204, 73, 2317), true),
        };

        // Same emitter, IES, post stack and lens as a new game. Unlike the
        // benchmark, each pair fixes the eye and target while the lamp changes.
        internal static bool LightTest => Engine.CommandLine.Contains("-prometheus-light-test");
        private static readonly (string Name, Vector3 Eye, Vector3 Target, bool Torch)[] LightChecks =
        {
            ("wall_off", new Vector3(697,158,238), new Vector3(705,157,600), false),
            ("wall_on", new Vector3(697,158,238), new Vector3(705,157,600), true),
            ("poster", new Vector3(701,158,433), new Vector3(705,157,600), true),
            ("foyer", new Vector3(659,143,429), new Vector3(-110,229,-737), false),
            ("seats_off", new Vector3(626,160,1437), new Vector3(549,21,1847), false),
            ("seats_on", new Vector3(626,160,1437), new Vector3(549,21,1847), true),
            ("booth_off", new Vector3(557,489,1152), new Vector3(222,478,1343), false),
            ("booth_on", new Vector3(557,489,1152), new Vector3(222,478,1343), true),
        };
        private readonly (string Name, Vector3 Eye, Vector3 Target, bool Torch)[] _views;
        private readonly bool _lightTest;
        private readonly Bootstrap _game;
        private readonly FrameAudit _audit;
        private bool _finished;
        private readonly string _folder;
        private int _index, _start;
        private string _pending;

        internal static int Profile(bool benchmark)
        {
            if (!benchmark && !LightTest) return 3;
            for (int i = 0; i < RecorderSettings.Names.Length; i++)
                if (Engine.CommandLine.Contains("-quality=" + i))
                    return i;
            return 1;
        }

        internal SceneSurvey(Bootstrap game, bool benchmark)
        {
            _game = game;
            _lightTest = !benchmark && LightTest;
            _views = _lightTest ? LightChecks : Shots;
            _folder = Path.GetFullPath(Path.Combine(Globals.ProductLocalFolder,
                benchmark ? "Benchmarks" : "Screenshots", DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")));
            Directory.CreateDirectory(_folder);
            Screen.CursorVisible = false;
            if (!Screen.IsFullscreen)
                Screen.GameWindowMode = GameWindowMode.FullscreenBorderless;
            MainRenderTask.Instance.RenderScale = 1;
            if (benchmark)
            {
                Graphics.UseVSync = false;
                Time.DrawFPS = Time.UpdateFPS = 0;
                _audit = new FrameAudit(_folder, game.Options.Profile);
            }
            else if (!_lightTest)
            {
                game.Options.Filter = 0;
                game.Options.Lens = false;
                game.Options.ApplyOptics();
            }
            Next();
        }

        private void Next()
        {
            var shot = _views[_index];
            var view = _game.View;
            view.Position = shot.Eye;
            view.LookAt(shot.Target, Vector3.Up);
            var size = Screen.Size;
            float aspect = size.Y > 0 ? size.X / (float)size.Y : 16f / 9;
            view.FieldOfView = Bootstrap.VerticalFov(aspect);
            _game.Rig.PlaceLight(shot.Torch);
            _game.Optics.Update(aspect);
            _start = MainRenderTask.Instance.FrameCount;
            _pending = null;
            if (_lightTest)
                Debug.Log($"Prometheus: light test {shot.Name}, quality {_game.Options.Profile}, power {_game.Rig.Torch.Brightness:F3}");
            else if (_audit == null)
                Debug.Log($"Prometheus: {shot.Name} ultra, native, AA off, lens off");
            else
                _audit.Begin(shot.Name);
        }

        private void Advance()
        {
            if (++_index == _views.Length)
            {
                _finished = true;
                Engine.RequestExit(0);
            }
            else
                Next();
        }

        internal void Tick()
        {
            if (_finished) return;
            if (Input.GetKeyDown(KeyboardKeys.Escape))
            {
                Engine.RequestExit(0);
                return;
            }
            if (_audit != null)
            {
                _game.Sound.Update(Math.Clamp(Time.UnscaledDeltaTime, .0001f, .09f));
                if (_audit.Sample()) Advance();
                return;
            }
            var frames = MainRenderTask.Instance.FrameCount - _start;
            int settle = _lightTest ? (_index == 0 ? 36 : 14) : (_index == 0 ? 100 : 48);
            if (frames < settle)
                return;
            if (_pending == null)
            {
                _pending = Path.Combine(_folder, _views[_index].Name + ".png");
                Debug.Log($"Prometheus: capture {_pending}, viewport {Screen.Size}");
                Screenshot.Capture(_pending);
            }
            else if (CompletePng(_pending))
                Advance();
            else if (frames > 700)
            {
                Debug.LogError("Screenshot readback timed out.");
                Engine.RequestExit(2);
            }
        }

        private static bool CompletePng(string path)
        {
            // The async encoder creates a file before it writes IEND.
            if (!File.Exists(path)) return false;
            try
            {
                using var input = File.OpenRead(path);
                if (input.Length < 33) return false;
                input.Seek(-8, SeekOrigin.End);
                return input.ReadByte() == 'I' && input.ReadByte() == 'E' &&
                       input.ReadByte() == 'N' && input.ReadByte() == 'D';
            }
            catch (IOException)
            {
                return false;
            }
        }
    }
}

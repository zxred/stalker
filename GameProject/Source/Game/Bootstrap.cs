using System;
using FlaxEngine;
using Press = Stalker.PlayerButtons.Press;

namespace Stalker
{
    /// <summary>Starts the title shot, creates the character rig and owns the pause menu.</summary>
    public sealed class Bootstrap : Script
    {
        /// <summary>Open Sans Light with Cyrillic glyphs.</summary>
        public FontAsset LightFace;
        /// <summary>Recorder status and control legends.</summary>
        public FontAsset MediumFace;
        /// <summary>Angular distribution of the simulated LED reflector.</summary>
        public IESProfile Reflector;
        /// <summary>Mechanical detent of the flashlight switch.</summary>
        public AudioClip SwitchSound;
        /// <summary>Ordered by room, physical surface, then shoe strike.</summary>
        public AudioClip[] Steps;
        /// <summary>Drops, acoustic baffles and loose wall plaster.</summary>
        public AudioClip[] Distant;
        /// <summary>Seamless wind loop at the broken windows.</summary>
        public AudioClip Wind;
        /// <summary>Low recorder noise.</summary>
        public AudioClip Recorder;
        /// <summary>The same camera travels through the title and gameplay.</summary>
        public Camera View;
        /// <summary>Low sun outside the coloured south facade.</summary>
        public DirectionalLight Sun;
        /// <summary>Suspended dust illuminated by the sun and flashlight.</summary>
        public ExponentialHeightFog Mist;
        /// <summary>Recorder lens, exposure and lighting settings.</summary>
        public PostFxVolume Post;
        /// <summary>Batch of wind-driven plaster motes and spores.</summary>
        public StaticModel Dust;
        /// <summary>Light scattered at the broken windows and projection ports.</summary>
        public StaticModel Rays;

        internal RecorderSettings Options { get; private set; }
        internal BodyCamera Rig { get; private set; }
        internal Soundscape Sound { get; private set; }
        internal LampOptics Optics { get; private set; }
        internal bool Started { get; private set; }
        internal bool Testing { get; private set; }
        internal float Clock { get; private set; }
        private bool _menu = true, _skipMouse, _checked;
        private RecorderMenu _overlay;
        private readonly PlayerButtons _buttons = new();
        private SceneSurvey _survey;
        private Foliage _instances;
        private float _aspect;
        private Vector3 _menuStart;
        private Quaternion _menuRotation;

        /// <inheritdoc />
        public override void OnEnable()
        {
            if (!Engine.IsHeadless) _buttons.Listen();
        }

        /// <inheritdoc />
        public override void OnDisable()
        {
            if (!Engine.IsHeadless) _buttons.Stop();
        }

        /// <inheritdoc />
        public override void OnStart()
        {
            Testing = Engine.CommandLine.Contains("-stalker-bootstrap-smoke") || Engine.CommandLine.Contains("-prometheus-test");
            try
            {
                _instances = Actor.GetChild<Foliage>();
                if (!View || !LightFace || !MediumFace || !Sun || !Reflector || !SwitchSound || !Post || !Mist || !_instances || !Dust || !Rays)
                    throw new InvalidOperationException("The level is missing recorder references.");
                bool benchmark = Engine.CommandLine.Contains("-prometheus-benchmark");
                bool survey = !Testing && (benchmark || SceneSurvey.LightTest || Engine.CommandLine.Contains("-prometheus-shots"));
                if (survey && (Engine.IsHeadless || GPUDevice.Instance.RendererType == RendererType.Null))
                    throw new InvalidOperationException("The survey requires the graphical player.");
                Options = new RecorderSettings(this, _instances, survey ? SceneSurvey.Profile(benchmark) : -1);
                Rig = new BodyCamera(this);
                Sound = new Soundscape(this);
                Optics = new LampOptics(this);
                TitleShot();
                if (survey)
                    _survey = new SceneSurvey(this, benchmark);
                else if (!Engine.IsHeadless)
                {
                    var canvas = new UICanvas { Name = "Recorder", RenderMode = CanvasRenderMode.ScreenSpace, Parent = Actor };
                    _overlay = new RecorderMenu(this, canvas);
                    ShowMenu();
                }
                Debug.Log($"Prometheus: {_instances.InstancesCount} instances, {_instances.FoliageTypesCount} instance types");
                Debug.Log("Stalker: bootstrap ready");
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                Engine.RequestExit(1);
            }
        }

        internal static float VerticalFov(float aspect) =>
            2 * MathF.Atan(MathF.Tan(50 * Mathf.DegreesToRadians) / Math.Clamp(aspect, 1, 3.6f))
                * Mathf.RadiansToDegrees;

        private void TitleShot()
        {
            float t = Clock * .119f;
            View.Position = new Vector3(678 + 106 * MathF.Sin(t), 152 + 12 * MathF.Sin(t * .75f), 354 + 90 * MathF.Cos(t));
            var focus = new Vector3(-124 + 85 * MathF.Sin(t * .74f), 201 + 13 * MathF.Cos(t), -770);
            View.LookAt(focus, Vector3.Up);
        }

        private void ShowMenu()
        {
            _menuStart = View.Position;
            _menuRotation = View.Orientation;
            _menu = true;
            if (!Engine.IsHeadless)
            {
                Screen.CursorLock = CursorLockMode.None;
                Screen.CursorVisible = true;
                _overlay.Open();
            }
        }

        internal void Enter()
        {
            if (!Started)
            {
                var spawn = View.Position;
                spawn.Y = 4;
                Rig.Body.Position = spawn;
                var forward = View.Forward;
                Rig.SetLook(MathF.Atan2(forward.X, forward.Z) * Mathf.RadiansToDegrees,
                    -MathF.Asin(Math.Clamp(forward.Y, -1, 1)) * Mathf.RadiansToDegrees);
                Rig.Snap();
                Started = true;
            }
            else
            {
                View.Position = _menuStart;
                View.Orientation = _menuRotation;
            }
            _menu = false;
            _skipMouse = true;
            if (!Engine.IsHeadless)
            {
                _overlay.Visible = false;
                Screen.CursorVisible = false;
                Screen.CursorLock = CursorLockMode.Locked;
            }
        }

        /// <inheritdoc />
        public override void OnUpdate()
        {
            if (Rig == null)
                return;
            float dt = Math.Clamp(Time.UnscaledDeltaTime, .0001f, .09f);
            Clock += dt;
            if (_survey != null)
            {
                try
                {
                    _survey.Tick();
                }
                catch (Exception ex)
                {
                    Debug.LogException(ex);
                    Engine.RequestExit(1);
                }
                return;
            }
            if (Testing)
            {
                if (!_checked)
                {
                    _checked = true;
                    try
                    {
                        Enter();
                        WalkTest.Run(this, _instances, Engine.CommandLine.Contains("-prometheus-test"));
                        Engine.RequestExit(0);
                    }
                    catch (Exception ex)
                    {
                        Debug.LogException(ex);
                        Engine.RequestExit(1);
                    }
                }
                return;
            }

            var pressed = _buttons.Read();
            if (Input.GetKey(KeyboardKeys.Alt) && (pressed & Press.Confirm) != 0)
            {
                Screen.GameWindowMode = Screen.GameWindowMode == GameWindowMode.Windowed
                    ? GameWindowMode.FullscreenBorderless : GameWindowMode.Windowed;
                return;
            }
            Sound.Update(dt);
            var size = Screen.Size;
            float aspect = size.Y > 0 ? size.X / (float)size.Y : 16f / 9;
            if (MathF.Abs(aspect - _aspect) > .001f)
            {
                // Camera.FieldOfView is vertical. Preserve the horizontal 100 degree lens on widescreen.
                _aspect = aspect;
                View.FieldOfView = VerticalFov(aspect);
            }
            if (_menu)
            {
                if (!Started)
                    TitleShot();
                _overlay?.Navigate(pressed);
            }
            else if ((pressed & Press.Back) != 0)
                ShowMenu();
            else
            {
                Rig.InputStep(dt, Options.Sensitivity, _skipMouse, pressed);
                _skipMouse = false;
            }
            Optics.Update(_aspect);
        }

        /// <inheritdoc />
        public override void OnDestroy()
        {
            if (!Engine.IsHeadless)
            {
                Screen.CursorLock = CursorLockMode.None;
                Screen.CursorVisible = true;
            }
            _overlay?.Dispose();
            Optics?.Dispose();
        }
    }
}

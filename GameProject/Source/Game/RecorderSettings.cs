using System;
using System.IO;
using FlaxEngine;

namespace Stalker
{
    internal sealed class RecorderSettings
    {
        internal static readonly string[] Names = { "Низкие", "Средние", "Высокие", "Ультра-фотореализм" };
        internal int Profile = 1;
        internal int Mouse = 45;
        internal int Volume = 75;
        internal float Sensitivity => .026f + Mouse * .00205f;
        private readonly Bootstrap _game;
        private readonly Foliage _props;
        private readonly float[] _distances;
        private static string PathName => Path.Combine(Globals.ProductLocalFolder, "prometheus.ini");

        internal RecorderSettings(Bootstrap game, Foliage props)
        {
            _game = game;
            _props = props;
            _distances = new float[_props.FoliageTypesCount];
            for (int i = 0; i < _distances.Length; i++)
                _distances[i] = _props.GetFoliageType(i).CullDistance;
            if (!game.Testing)
                Read();
            Apply();
        }

        private void Read()
        {
            try
            {
                if (!File.Exists(PathName))
                    return;
                foreach (var line in File.ReadAllLines(PathName))
                {
                    var pair = line.Split('=');
                    if (pair.Length != 2 || !int.TryParse(pair[1], out int value))
                        continue;
                    if (pair[0] == "quality") Profile = Math.Clamp(value, 0, Names.Length - 1);
                    if (pair[0] == "mouse") Mouse = Math.Clamp(value, 0, 100);
                    if (pair[0] == "volume") Volume = Math.Clamp(value, 0, 100);
                }
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            {
                Debug.LogWarning("Cannot read recorder settings: " + ex.Message);
            }
        }

        internal void Save()
        {
            if (_game.Testing)
                return;
            try
            {
                Directory.CreateDirectory(Globals.ProductLocalFolder);
                File.WriteAllText(PathName + ".tmp", $"quality={Profile}\nmouse={Mouse}\nvolume={Volume}\n");
                File.Move(PathName + ".tmp", PathName, true);
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            {
                Debug.LogWarning("Cannot save recorder settings: " + ex.Message);
            }
        }

        internal void SetLevel(int row, int value)
        {
            value = Math.Clamp(value, 0, 100);
            if (row == 1) Mouse = value;
            if (row == 2)
            {
                Volume = value;
                Audio.MasterVolume = Volume * .01f;
            }
        }

        internal void Apply()
        {
            var profile = (Quality)Profile;
            Graphics.ShadowsQuality = profile;
            Graphics.ShadowMapsQuality = profile;
            Graphics.SSAOQuality = profile;
            Graphics.SSRQuality = profile;
            Graphics.VolumetricFogQuality = profile;
            Graphics.AAQuality = profile;
            Graphics.GlobalSDFQuality = (Quality)Math.Max(0, Profile - 1);
            Graphics.GIQuality = (Quality)Math.Max(0, Profile - 1);
            Graphics.GIProbesSpacing = Profile switch { 0 => 320, 1 => 240, 2 => 190, _ => 146 };
            Graphics.GlobalSurfaceAtlasResolution = Profile <= 1 ? 1024 : 2048;
            var flags = ViewFlags.DefaultGame & ~(ViewFlags.MotionBlur | ViewFlags.LensFlares);
            if (Profile == 0)
                flags &= ~(ViewFlags.SSR | ViewFlags.GI | ViewFlags.GlobalSDF | ViewFlags.ContactShadows);
            _game.View.RenderFlags = flags;
            _game.Sun.ShadowsDistance = Profile switch { 0 => 2550, 1 => 3800, 2 => 4900, _ => 5600 };
            _game.Sun.CascadeCount = Profile switch { 0 => 2, 3 => 4, _ => 3 };
            _game.Mist.VolumetricFogEnable = Profile >= 1;
            _game.Rays.IsActive = Profile > 0;
            _game.Dust.IsActive = Profile > 0;
            _game.Mist.VolumetricFogDistance = Profile switch { 0 => 1600, 1 => 2250, 2 => 2950, _ => 3600 };
            var gi = _game.Post.GlobalIllumination;
            gi.Mode = Profile == 0 ? GlobalIlluminationMode.None : GlobalIlluminationMode.DDGI;
            gi.Distance = Profile switch { 0 => 2000, 1 => 3000, 2 => 3900, _ => 4550 };
            gi.IndirectResolution = Profile == 3 ? ResolutionMode.Full : ResolutionMode.Half;
            _game.Post.GlobalIllumination = gi;
            var ssr = _game.Post.ScreenSpaceReflections;
            ssr.Intensity = Profile switch { 0 => 0, 1 => .82f, 2 => .95f, _ => 1 };
            ssr.RayTracePassResolution = Profile == 3 ? ResolutionMode.Full : ResolutionMode.Half;
            ssr.ResolvePassResolution = Profile >= 2 ? ResolutionMode.Full : ResolutionMode.Half;
            ssr.ResolveSamples = Profile >= 2 ? 4 : 2;
            _game.Post.ScreenSpaceReflections = ssr;
            var aa = AntiAliasingSettings.Default;
            aa.OverrideFlags = AntiAliasingSettingsOverride.All;
            aa.Mode = Profile == 0 ? AntialiasingMode.FastApproximateAntialiasing : AntialiasingMode.TemporalAntialiasing;
            aa.TAA_Sharpness = .43f;
            aa.TAA_MotionBlending = .63f;
            _game.Post.AntiAliasing = aa;
            var scale = Profile switch { 0 => .56f, 1 => .79f, 2 => .94f, _ => 1.12f };
            for (int i = 0; i < _distances.Length; i++)
            {
                var type = _props.GetFoliageType(i);
                // Don't reveal the sky behind the suspended grid on low profiles.
                type.CullDistance = _distances[i] >= 5000 ? _distances[i] : _distances[i] * scale;
            }
            _props.UpdateCullDistance();
            Audio.MasterVolume = Volume * .01f;
        }
    }
}

#if FLAX_EDITOR
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using FlaxEngine;

namespace Stalker
{
    public sealed partial class PrometheusImporter
    {
        private static float Number(string text) => float.Parse(text, CultureInfo.InvariantCulture);

        private static Transform ReadPose(string[] fields, int start)
        {
            float Read(int i) => Number(fields[start + i]);
            return new Transform(new Vector3(Read(0), Read(1), Read(2)),
                Quaternion.Normalize(new Quaternion(Read(3), Read(4), Read(5), Read(6))),
                new Float3(Read(7), Read(8), Read(9)));
        }

        private void CreateScene()
        {
            var template = Path.Combine(Globals.ProjectFolder, "..", "tools", "art", "base.scene");
            foreach (var previous in Level.Scenes)
                if (previous.Name == "Main")
                    Level.UnloadScene(previous);
            var scene = Level.LoadSceneFromBytes(File.ReadAllBytes(template)) ?? throw new InvalidDataException(template);
            var building = new EmptyActor { Name = "Architecture", Parent = scene };
            var solids = new EmptyActor { Name = "Collision", Parent = scene };
            foreach (var pair in _assets.Where(e => e.Value is Model && !e.Key.StartsWith("Prop_")))
            {
                var shell = new StaticModel
                {
                    Name = pair.Key,
                    Model = (Model)pair.Value,
                    StaticFlags = StaticFlags.FullyStatic,
                    Parent = building,
                };
                if (pair.Key is "Exterior" or "Facade_Glass")
                {
                    var entries = shell.Entries;
                    for (int i = 0; i < entries.Length; i++)
                        entries[i].ShadowsMode = ShadowsCastingMode.None;
                    shell.Entries = entries;
                }
            }

            var repeated = new Foliage { Name = "Seating, structure and debris", StaticFlags = StaticFlags.FullyStatic };
            var groups = File.ReadLines(Path.Combine(_bake, "instances.tsv"))
                .Select(s => s.Split('\t')).GroupBy(r => r[0]);
            foreach (var group in groups)
            {
                var index = repeated.FoliageTypesCount;
                repeated.AddFoliageType((Model)_assets[group.Key]);
                var type = repeated.GetFoliageType(index);
                type.CullDistance = group.Max(r => Number(r[1]));
                type.CullDistanceRandomRange = Math.Min(120, type.CullDistance * .04f);
                type.UseDensityScaling = false;
                if (group.Key.StartsWith("Prop_Notice") || group.Key.StartsWith("Prop_Glass"))
                    type.ShadowsMode = ShadowsCastingMode.None;
                foreach (var entry in group)
                {
                    var instance = new FoliageInstance { Type = (ushort)index, Transform = ReadPose(entry, 2) };
                    repeated.AddInstance(ref instance);
                }
            }
            repeated.RebuildClusters();
            repeated.Parent = scene;
            foreach (var row in File.ReadLines(Path.Combine(_bake, "colliders.tsv")))
            {
                var data = row.Split('\t');
                var pose = ReadPose(data, 1);
                _ = new BoxCollider
                {
                    Name = data[0],
                    StaticFlags = StaticFlags.FullyStatic,
                    Position = pose.Translation,
                    Orientation = pose.Orientation,
                    Size = pose.Scale * 100,
                    Parent = solids,
                };
            }

            var play = scene.GetScript<Bootstrap>();
            play.LightFace = (FontAsset)_assets["Light"];
            play.MediumFace = (FontAsset)_assets["Semibold"];
            play.Reflector = (IESProfile)_assets["Reflector"];
            play.SwitchSound = (AudioClip)_assets["Switch"];
            play.View = scene.GetChild<Camera>();
            play.View.Position = new Vector3(695, 168, 370);
            play.View.LookAt(new Vector3(-120, 183, -795));
            play.View.NearPlane = 4;
            play.View.FarPlane = 8300;
            play.View.FieldOfView = 68;
            play.View.RenderFlags = ViewFlags.DefaultGame & ~(ViewFlags.MotionBlur | ViewFlags.LensFlares);
            CreateLighting(scene, play);
            var bytes = Level.SaveSceneToBytes(scene, true);
            if (bytes == null || bytes.Length == 0)
                throw new IOException("Empty scene");
            File.WriteAllBytes(Path.Combine(Globals.ProjectContentFolder, "Scenes", "Main.scene"), bytes);
            Debug.Log($"Prometheus: scene {bytes.Length} bytes, {repeated.InstancesCount} instances, {solids.ChildrenCount} solid shapes");
            Level.UnloadScene(scene);
        }

        private void CreateLighting(Scene scene, Bootstrap play)
        {
            play.Sun = new DirectionalLight
            {
                Name = "16.48 · sun through the mosaic",
                Orientation = Quaternion.LookRotation(new Float3(.34f, -.37f, 1).Normalized),
                Position = new Vector3(-340, 480, -810),
                Color = new Color(1f, .773f, .49f, 1),
                Brightness = 17.5f,
                SourceAngle = .64f,
                ShadowsMode = ShadowsCastingMode.All,
                ShadowsDistance = 5200,
                ShadowsFadeDistance = 450,
                ShadowsNormalOffsetScale = 1.8f,
                ShadowsDepthBias = .00055f,
                ContactShadowsLength = .025f,
                CastVolumetricShadow = true,
                VolumetricScatteringIntensity = .9f,
                CascadeCount = 3,
                Parent = scene,
            };
            _ = new Sky
            {
                Name = "September",
                SunLight = play.Sun,
                SunDiscScale = 1.3f,
                SunPower = 5,
                Parent = scene,
            };
            // Cold spill from the courtyard. Keep the projector booth outside its effective radius.
            _ = new SkyLight
            {
                Name = "Open sky · foyer",
                Mode = SkyLight.Modes.CustomTexture,
                AdditiveColor = new Color(.26f, .348f, .405f, 1),
                Brightness = .62f,
                Position = new Vector3(0, 70, -565),
                Radius = 1690,
                Parent = scene,
            };
            _ = new SkyLight
            {
                Name = "Auditorium · roof gaps",
                Mode = SkyLight.Modes.CustomTexture,
                AdditiveColor = new Color(.039f, .066f, .091f, 1),
                Brightness = .37f,
                Position = new Vector3(-130, 185, 2945),
                Radius = 1930,
                Parent = scene,
            };
            play.Mist = new ExponentialHeightFog
            {
                Name = "Plaster suspension",
                Position = new Vector3(0, 100, 0),
                FogDensity = .018f,
                FogHeightFalloff = .08f,
                FogInscatteringColor = new Color(.025f, .037f, .052f, 1),
                FogMaxOpacity = .62f,
                DirectionalInscatteringLight = play.Sun,
                DirectionalInscatteringColor = new Color(.21f, .158f, .10f, 1),
                DirectionalInscatteringExponent = 16,
                VolumetricFogEnable = true,
                VolumetricFogDistance = 3300,
                VolumetricFogScatteringDistribution = .43f,
                VolumetricFogExtinctionScale = 1.3f,
                Parent = scene,
            };
            play.Post = new PostFxVolume { Name = "Chest recorder · 100°", IsBounded = false, Parent = scene };
            var gi = GlobalIlluminationSettings.Default;
            gi.OverrideFlags = GlobalIlluminationSettingsOverride.All;
            gi.Mode = GlobalIlluminationMode.DDGI;
            gi.Distance = 3900;
            gi.IndirectResolution = ResolutionMode.Half;
            gi.BounceIntensity = .76f;
            gi.Intensity = .84f;
            play.Post.GlobalIllumination = gi;
            var ao = AmbientOcclusionSettings.Default;
            ao.OverrideFlags = AmbientOcclusionSettingsOverride.All;
            ao.Enabled = true;
            ao.Radius = 46;
            ao.Intensity = 1.15f;
            play.Post.AmbientOcclusion = ao;
            var tone = ToneMappingSettings.Default;
            tone.OverrideFlags = ToneMappingSettingsOverride.All;
            tone.Mode = ToneMappingMode.ACES;
            play.Post.ToneMapping = tone;
            var bloom = BloomSettings.Default;
            bloom.OverrideFlags = BloomSettingsOverride.All;
            bloom.Enabled = true;
            bloom.Intensity = .24f;
            bloom.Threshold = 1.12f;
            play.Post.Bloom = bloom;
            var sensor = EyeAdaptationSettings.Default;
            sensor.OverrideFlags = EyeAdaptationSettingsOverride.All;
            sensor.Mode = EyeAdaptationMode.AutomaticHistogram;
            sensor.MinBrightness = .092f;
            sensor.MaxBrightness = 2.4f;
            sensor.SpeedUp = 3.8f;
            sensor.SpeedDown = 1.55f;
            play.Post.EyeAdaptation = sensor;
            var lens = CameraArtifactsSettings.Default;
            lens.OverrideFlags = CameraArtifactsSettingsOverride.All;
            lens.GrainAmount = .012f;
            lens.GrainParticleSize = 1.1f;
            lens.ChromaticDistortion = .18f;
            lens.VignetteIntensity = .34f;
            play.Post.CameraArtifacts = lens;
            var reflections = ScreenSpaceReflectionsSettings.Default;
            reflections.OverrideFlags = ScreenSpaceReflectionsSettingsOverride.All;
            reflections.Intensity = .93f;
            reflections.TraceMode = ReflectionsTraceMode.ScreenTracing;
            play.Post.ScreenSpaceReflections = reflections;
            play.Post.AddPostFxMaterial((Material)_assets["lens"]);
        }
    }
}
#endif

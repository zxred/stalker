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
                if (pair.Key.StartsWith("Shell_"))
                {
                    var entries = shell.Entries;
                    var slots = shell.Model.MaterialSlots;
                    foreach (var mesh in shell.Model.LODs[0].Meshes)
                    {
                        int index = mesh.MaterialSlotIndex;
                        entries[index].Material = (Material)_assets[slots[index].Name];
                    }
                    shell.Entries = entries;
                }
                if (pair.Key is "Exterior" or "Facade_Glass" || pair.Key.StartsWith("FX_"))
                {
                    var entries = shell.Entries;
                    for (int i = 0; i < entries.Length; i++)
                        entries[i].ShadowsMode = ShadowsCastingMode.None;
                    shell.Entries = entries;
                }
                if (pair.Key == "Facade_Glass")
                {
                    // The forward glass shader cannot cast coloured shadows in the
                    // deferred light pass. Reuse its exact triangles in the shadow
                    // map only. Broken cells admit full sunlight, the low-energy
                    // coloured transmission is added by the floor material.
                    var shade = new StaticModel
                    {
                        Name = "Surviving panes · sun occlusion",
                        Model = shell.Model,
                        DrawModes = DrawPass.Depth,
                        StaticFlags = StaticFlags.FullyStatic,
                        Parent = building,
                    };
                    var panes = shade.Entries;
                    for (int i = 0; i < panes.Length; i++)
                    {
                        panes[i].Material = (Material)_assets["cloth"]; // opaque and two-sided
                        panes[i].ShadowsMode = ShadowsCastingMode.All;
                    }
                    shade.Entries = panes;
                }
                if (pair.Key.StartsWith("FX_"))
                {
                    shell.DrawModes = DrawPass.Forward;
                    shell.BoundsScale = 1.15f;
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
                bool small = group.Key.StartsWith("Prop_Notice") || group.Key.StartsWith("Prop_Glass");
                bool backed = group.Key == "Prop_BrickFace"; // solid wall underneath
                if (small || backed || group.Key.StartsWith("Prop_Spall"))
                    type.ShadowsMode = ShadowsCastingMode.None;
                if (small || backed || type.CullDistance <= 2300)
                    type.DrawModes &= ~(DrawPass.GlobalSDF | DrawPass.GlobalSurfaceAtlas | DrawPass.MotionVectors);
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
                    Material = (JsonAsset)_assets[data[0]],
                    StaticFlags = StaticFlags.FullyStatic,
                    Position = pose.Translation,
                    Orientation = pose.Orientation,
                    Size = pose.Scale * 100,
                    Parent = solids,
                };
            }

            // These thin physical surfaces are ray-query targets only and never stop the capsule.
            var patches = new EmptyActor { Name = "Water and broken glass", Parent = scene };
            foreach (var line in File.ReadLines(Path.Combine(_bake, "contacts.tsv")))
            {
                var f = line.Split('\t');
                _ = new BoxCollider
                {
                    Name = f[0], Layer = 2, IsTrigger = true, StaticFlags = StaticFlags.FullyStatic,
                    Material = (JsonAsset)_assets[f[0]],
                    Position = new Vector3(Number(f[1]), Number(f[3]), Number(f[2])) * 100,
                    Size = new Float3(Number(f[4]), .006f, Number(f[5])) * 100,
                    Parent = patches,
                };
            }

            var play = scene.GetScript<Bootstrap>();
            play.LightFace = (FontAsset)_assets["Light"];
            play.MediumFace = (FontAsset)_assets["Semibold"];
            play.Reflector = (IESProfile)_assets["Reflector"];
            play.SwitchSound = (AudioClip)_assets["Switch"];
            play.Wind = (AudioClip)_assets["Wind"];
            play.Recorder = (AudioClip)_assets["Recorder"];
            play.Steps = (from room in Enum.GetNames<Soundscape.Room>()
                          from surface in Enum.GetNames<Soundscape.Surface>()
                          from variation in Enumerable.Range(0, 4)
                          select (AudioClip)_assets[$"Step{room}{surface}{variation}"]).ToArray();
            play.Distant = new[] { "Drop0", "Drop1", "Drop2", "Steel0", "Steel1", "Plaster" }
                .Select(s => (AudioClip)_assets["Distant" + s]).ToArray();
            play.View = scene.GetChild<Camera>();
            play.Dust = (StaticModel)building.GetChild("FX_Motes");
            play.Rays = (StaticModel)building.GetChild("FX_Transmission");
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
            void Probe(string key, Vector3 position, float radius, float intensity)
            {
                _ = new EnvironmentProbe
                {
                    Name = key,
                    CustomProbe = (CubeTexture)_assets[key],
                    UpdateMode = EnvironmentProbe.ProbeUpdateMode.Manual,
                    Position = position,
                    Radius = radius,
                    Brightness = intensity,
                    BlendDistance = 205,
                    Parent = scene,
                };
            }
            Probe("FoyerProbe", new Vector3(0, 132, -85), 1620, .87f);
            Probe("StallsProbe", new Vector3(0, 72, 2545), 1740, .6f);
            play.Sun = new DirectionalLight
            {
                Name = "16.48 · sun through the mosaic",
                Orientation = Quaternion.LookRotation(new Float3(.34f, -.37f, 1).Normalized),
                Position = new Vector3(-340, 480, -810),
                Color = new Color(1f, .773f, .49f, 1),
                Brightness = 7.8f,
                SourceAngle = .59f,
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
                CustomTexture = (CubeTexture)_assets["FoyerProbe"],
                AdditiveColor = new Color(.06f, .085f, .122f, 1),
                Brightness = .39f,
                Position = new Vector3(0, 70, -565),
                Radius = 1690,
                Parent = scene,
            };
            _ = new SkyLight
            {
                Name = "Auditorium · roof gaps",
                Mode = SkyLight.Modes.CustomTexture,
                CustomTexture = (CubeTexture)_assets["StallsProbe"],
                AdditiveColor = new Color(.046f, .074f, .102f, 1),
                Brightness = .55f,
                Position = new Vector3(-130, 185, 2945),
                Radius = 1930,
                Parent = scene,
            };
            // Broad, non-shadowing bounce lights tied to real openings. DDGI can take
            // several frames to converge, and the low preset has no probe grid.
            void Spill(string name, Vector3 position, Color color, float energy, float radius)
            {
                _ = new PointLight
                {
                    Name = name,
                    Position = position,
                    Color = color,
                    Brightness = energy,
                    UseInverseSquaredFalloff = false,
                    FallOffExponent = 2.25f,
                    Radius = radius,
                    ShadowsMode = ShadowsCastingMode.None,
                    VolumetricScatteringIntensity = .035f,
                    IndirectLightingIntensity = .12f,
                    // Diffuse bounce has no visible bulb to be reflected by the water.
                    SourceRadius = 24,
                    MinRoughness = .75f,
                    ViewDistance = 4000,
                    Parent = scene,
                };
            }
            Spill("Courtyard · west", new Vector3(-697, 269, -565), new Color(.64f, .8f, 1, 1), .48f, 940);
            Spill("Courtyard · east", new Vector3(580, 252, -519), new Color(1, .84f, .65f, 1), .63f, 1000);
            Spill("Mosaic · bounce", new Vector3(-55, 110, 88), new Color(.79f, .89f, 1, 1), .18f, 810);
            foreach (int side in new[] { -1, 1 })
                Spill("Spill into stalls", new Vector3(side * 891, 161, 984), new Color(.83f, .89f, 1, 1), .63f, 615);
            Spill("Torn roof · stalls", new Vector3(365, 402, 2550), new Color(.52f, .72f, .92f, 1), .54f, 1190);
            Spill("Stage left · spill", new Vector3(-745, 95, 3480), new Color(1, .733f, .47f, 1), .72f, 875);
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
            bloom.Intensity = .115f;
            bloom.Threshold = 1.35f;
            play.Post.Bloom = bloom;
            var sensor = EyeAdaptationSettings.Default;
            sensor.OverrideFlags = EyeAdaptationSettingsOverride.All;
            sensor.Mode = EyeAdaptationMode.AutomaticHistogram;
            // Meter above the shadows, leaving room for highlights at the broken windows.
            sensor.HistogramLowPercent = 61;
            sensor.HistogramHighPercent = 85;
            sensor.MinBrightness = .069f;
            sensor.MaxBrightness = 1.5f;
            sensor.PostExposure = -.18f;
            sensor.SpeedUp = 3.8f;
            sensor.SpeedDown = 1.55f;
            play.Post.EyeAdaptation = sensor;
            var lens = CameraArtifactsSettings.Default;
            lens.OverrideFlags = CameraArtifactsSettingsOverride.All;
            lens.GrainAmount = .005f;
            lens.GrainParticleSize = 1.1f;
            lens.ChromaticDistortion = .009f;
            lens.VignetteIntensity = .245f;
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

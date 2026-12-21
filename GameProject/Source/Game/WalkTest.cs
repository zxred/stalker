using System;
using FlaxEngine;

namespace Stalker
{
    // Opt-in packaged-game acceptance test. No teleports between checkpoints, no mocked collision results.
    internal static class WalkTest
    {
        private const float Tick = 1f / 60;

        private static void Require(bool condition, string message)
        {
            if (!condition)
                throw new InvalidOperationException("Prometheus test: " + message);
        }

        internal static void Run(Bootstrap game, Foliage instances, bool full)
        {
            var rig = game.Rig;
            Require(instances.InstancesCount > 7500 && instances.FoliageTypesCount >= 20, "missing instance data");
            Require(game.LightFace.ContainsChar('П') && game.MediumFace.ContainsChar('Я'), "menu font lacks Cyrillic");
            Require(game.Reflector.TextureMultiplier > 0 && rig.Torch.IESTexture == game.Reflector, "missing IES profile");
            Require(game.Post.PostFxMaterials.Materials.Length > 0, "lens not referenced");
            var lookX = Input.GetAxisConfigByName("Look X");
            var lookY = Input.GetAxisConfigByName("Look Y");
            Require(lookX.Axis == InputAxisType.MouseX && lookY.Axis == InputAxisType.MouseY &&
                    lookX.Sensitivity == 1 && lookY.Sensitivity == 1, "missing mouse axes");
            void Settle(int count = 24)
            {
                for (int i = 0; i < count; i++)
                    rig.Step(Tick, 0, 0, false, false);
            }
            Settle();
            Require(rig.Grounded && MathF.Abs(rig.Body.Position.Y) < 3, "invalid spawn " + rig.Body.Position);
            Require((game.View.RenderFlags & ViewFlags.SpotLights) != 0, "spot lighting disabled");
            var shell = game.Actor.GetChild("Architecture");
            Require(shell, "missing architecture");
            int checkedMeshes = 0;
            foreach (var actor in shell.GetChildren<StaticModel>())
            {
                if (!actor.Name.StartsWith("Shell_", StringComparison.Ordinal)) continue;
                Require(actor.Model && !actor.Model.WaitForLoaded(3000), "unloaded " + actor.Name);
                var meshes = actor.Model.LODs[0].Meshes;
                for (int i = 0; i < meshes.Length; ++i)
                {
                    var mat = actor.GetMaterial(i, 0);
                    Require(mat && !mat.WaitForLoaded(3000) && mat.Info.ShadingModel == MaterialShadingModel.Lit,
                        $"surface cannot receive flashlight on {actor.Name}, mesh {i}");
                    checkedMeshes++;
                }
            }
            Require(checkedMeshes >= 10, "missing shell meshes");
            // A complete key tap may be queued in a single frame on a streamed client.
            var buttons = new PlayerButtons();
            void ReadButtons() => rig.InputStep(Tick, game.Options.Sensitivity, true, buttons.Read());
            buttons.KeyDown(KeyboardKeys.F);
            buttons.KeyUp(KeyboardKeys.F);
            ReadButtons();
            ReadButtons();
            Require(rig.Lit && rig.Torch.IsActiveInHierarchy && rig.Torch.Brightness > 0, "F tap not retained");
            game.Optics.Update(16f / 9);
            Require(game.Optics.Aligned, "material controls not linked to the flashlight");
            rig.SetLook(rig.Yaw + 80, 2);
            rig.Step(Tick, 0, 0, false, false);
            Require(rig.Torch.IsActive && Vector3.Dot(game.View.Forward, rig.Torch.Forward) < .9f, "no flashlight inertia");
            Settle(32);
            Require(Vector3.Dot(game.View.Forward, rig.Torch.Forward) > .99f, "flashlight not tracking");
            buttons.MouseDown(Float2.Zero, MouseButton.Right);
            buttons.MouseUp(Float2.Zero, MouseButton.Right);
            ReadButtons();
            Require(!rig.Lit, "right mouse tap");
            buttons.KeyDown(KeyboardKeys.F);
            ReadButtons();
            buttons.KeyDown(KeyboardKeys.F);
            ReadButtons();
            Require(rig.Lit, "F auto-repeat");
            buttons.Reset();
            buttons.KeyDown(KeyboardKeys.F);
            buttons.KeyUp(KeyboardKeys.F);
            ReadButtons();
            game.Optics.Update(16f / 9);
            Debug.Log($"Prometheus: {checkedMeshes} lit meshes, F tap, hold and secondary switch passed");
            Require(!rig.Torch.IsActive, "flashlight remains enabled");
            Debug.Log($"Prometheus: smoke passed, feet {rig.Body.Position}, IES gain {game.Reflector.TextureMultiplier:F3}");
            if (!full)
                return;

            Require(game.Steps?.Length == 48 && game.Distant?.Length == 6, "incorrect sound palette size");
            void AudioCheck(AudioClip clip)
            {
                Require(clip && !clip.WaitForLoaded(3000) && clip.Length > .15f && clip.Info.SampleRate == 44100,
                    "invalid sound asset " + clip);
            }
            foreach (var clip in game.Steps) AudioCheck(clip);
            foreach (var clip in game.Distant) AudioCheck(clip);
            AudioCheck(game.SwitchSound);
            AudioCheck(game.Wind);
            AudioCheck(game.Recorder);
            void SurfaceAt(Vector3 position, Soundscape.Surface expected)
            {
                var actual = Soundscape.Ground(position);
                Require(actual == expected, $"expected {expected}, heard {actual} at {position}");
            }
            SurfaceAt(new Vector3(695, 0, 440), Soundscape.Surface.Concrete);
            SurfaceAt(new Vector3(368, 0, -94), Soundscape.Surface.Water);
            SurfaceAt(new Vector3(113, 0, -648), Soundscape.Surface.Glass);
            SurfaceAt(new Vector3(764, -178, 3635), Soundscape.Surface.Wood);
            Debug.Log("Prometheus: 57 clips and four physical surface raycasts passed");

            for (int i = 0; i < instances.FoliageTypesCount; i++)
            {
                var model = instances.GetFoliageType(i).Model;
                Require(model && !model.WaitForLoaded(3000) && model.LODs.Length >= 2,
                    "missing instanced geometry or far LOD " + i);
                Require(model.LODs[0].ScreenSize > model.LODs[1].ScreenSize &&
                        model.LODs[^1].ScreenSize > model.MinScreenSize, "invalid LOD thresholds " + i);
            }
            var menu = new RecorderMenu(game, null);
            try
            {
                menu.Activate(1, 1);
                int sensitivity = game.Options.Mouse;
                int volume = game.Options.Volume;
                menu.Activate(1, 1);
                menu.Activate(2, -1);
                Require(game.Options.Mouse == sensitivity + 5 && game.Options.Volume == volume - 5, "menu sliders");
                menu.Activate(1, -1);
                menu.Activate(2, 1);
                menu.Activate(3, -1);
                menu.Activate(3, -1);
                menu.Activate(4, -1);
                Require(game.Post.AntiAliasing.Mode == AntialiasingMode.None &&
                        (game.View.RenderFlags & (ViewFlags.AntiAliasing | ViewFlags.CameraArtifacts)) == 0,
                        "unfiltered camera");
                menu.Activate(3, 1);
                menu.Activate(3, 1);
                menu.Activate(4, 1);
                menu.Activate(5, 1);
                Require(game.Post.AntiAliasing.Mode == AntialiasingMode.SubpixelMorphologicalAntialiasing &&
                        game.Post.PostFxMaterials.Materials[0] != null, "lens recovery");
            }
            finally
            {
                menu.Dispose();
            }
            var frames = new System.Collections.Generic.List<double>();
            for (int i = 0; i < 98; i++) frames.Add(10);
            frames.Add(15);
            frames.Add(25);
            var metrics = FrameAudit.Summarize(frames);
            Require(Math.Abs(metrics.Fps - 100000.0 / 1020) < .001 && metrics.P95 == 10 && metrics.P99 == 15,
                "frame statistics");
            Debug.Log("Prometheus: menu, lens, mesh LODs and benchmark math passed");

            for (int p = 0; p < RecorderSettings.Names.Length; p++)
            {
                game.Options.Profile = p;
                game.Options.Apply();
                Require(game.Mist.VolumetricFogEnable == (p > 0), "invalid fog profile");
                Require(game.Post.GlobalIllumination.Mode == (p > 0 ? GlobalIlluminationMode.DDGI : GlobalIlluminationMode.None),
                    "invalid GI profile");
            }
            int footsteps = 0, landings = 0;
            rig.Footfall += (_, _, landing) => { if (landing) landings++; else footsteps++; };
            rig.Step(Tick, 0, 0, false, true);
            Settle(15);
            Require(rig.Body.Position.Y > 30 && !rig.Grounded, "jump failed");
            Settle(48);
            Require(rig.Grounded && landings > 0, "landing failed");

            void Walk(float x, float z, float height, string place)
            {
                for (int i = 0; i < 1200; i++)
                {
                    var p = rig.Body.Position;
                    float dx = x - p.X, dz = z - p.Z, d = MathF.Sqrt(dx * dx + dz * dz);
                    if (d < 3)
                        break;
                    rig.SetLook(MathF.Atan2(dx, dz) * Mathf.RadiansToDegrees, 0);
                    rig.Step(Tick, 0, MathF.Min(1, d / 28), false, false);
                }
                Settle();
                var point = rig.Body.Position;
                Require(Vector3.Distance(point, new Vector3(x, height, z)) < 8 && rig.Grounded,
                    $"blocked at {place}, reached {point}, wanted {x} {height} {z}");
                Require(Physics.RayCast(point + Vector3.Up * 21, Vector3.Down, out RayCastHit floor, 32, 1, false),
                    "no walkable surface under " + place);
                Debug.Log($"Prometheus: walk {place} {point}, {floor.Collider.Name}");
            }

            Walk(891, 464, 0, "east foyer");
            Walk(891, 1240, 0, "east door");
            Walk(0, 1360, 0, "back row");
            Walk(0, 3220, -272, "centre aisle");
            Walk(764, 3250, -272, "stage foot");
            Walk(764, 3635, -178, "stage");
            Walk(764, 3250, -272, "stage exit");
            Walk(-891, 3250, -272, "west stalls");
            Walk(-891, 1270, 0, "west aisle");
            Walk(-891, 461, 0, "west door");
            Walk(576, 464, 0, "box office door");
            Walk(576, 887, 0, "staff corridor");
            Walk(-336, 884, 0, "ticket desks");
            Walk(576, 885, 0, "staff exit");
            Walk(576, 464, 0, "return to foyer");
            Walk(1247, 464, 0, "stair foot");
            Walk(1247, 1389, 336, "upper landing");
            Walk(1048, 1389, 336, "booth threshold");
            Walk(1048, 1196, 336, "equipment lockers");
            Walk(0, 1196, 336, "projectors");
            Walk(0, 1360, 336, "viewing port");
            Walk(0, 1196, 336, "booth");
            Walk(1048, 1196, 336, "lockers");
            Walk(1048, 1389, 336, "booth exit");
            Walk(1247, 1389, 336, "stair head");
            Walk(1247, 470, 0, "foyer");
            Require(footsteps > 135, "stride cycle not linked to distance");
            Require(game.Sound.SurfacesHeard == 15, "missing steps on route, surface mask " + game.Sound.SurfacesHeard);
            Debug.Log($"Prometheus: route passed, {footsteps} steps, {landings} landings");
        }
    }
}

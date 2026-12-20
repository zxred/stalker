using System;
using FlaxEngine;

namespace Stalker
{
    internal sealed class Soundscape
    {
        internal enum Surface { Concrete, Water, Glass, Wood }
        internal enum Room { Foyer, Hall, Booth }

        private readonly Bootstrap _game;
        private readonly Random _random;
        private readonly AudioSource[] _feet = new AudioSource[9];
        private readonly AudioSource[] _echo = new AudioSource[3];
        private readonly AudioSource _wind, _recorder;
        private float _nextDrop = 4.7f, _nextMetal = 17.4f, _nextChips = 9.6f;
        private int _voice, _last = -1;
        internal int SurfacesHeard { get; private set; }

        internal Soundscape(Bootstrap game)
        {
            _game = game;
            _random = game.Testing ? new Random(1986) : new Random();
            var mixer = new EmptyActor { Name = "Interior acoustics", Parent = game.Actor };
            AudioSource Make(string name, bool spatial = false) => new AudioSource
            {
                Name = name,
                AllowSpatialization = spatial,
                PlayOnStart = false,
                DopplerFactor = 0,
                MinDistance = 408,
                Attenuation = .72f,
                Parent = mixer,
            };
            for (int i = 0; i < _feet.Length; i++)
                _feet[i] = Make("Footsteps " + i);
            for (int i = 0; i < _echo.Length; i++)
                _echo[i] = Make("Distant " + i, true);
            _wind = Make("Air through the facade");
            _wind.Clip = game.Wind;
            _wind.Volume = .14f;
            _wind.IsLooping = true;
            _recorder = Make("Microphone preamp");
            _recorder.Clip = game.Recorder;
            _recorder.IsLooping = true;
            _recorder.Volume = .023f;
            if (!game.Testing)
            {
                _wind.Play();
                _recorder.Play();
            }
            game.Rig.Footfall += OnFootfall;
        }

        internal static Room Space(Vector3 point)
        {
            if (point.Y > 225 && point.Z > 630)
                return Room.Booth;
            if (point.Z >= 990)
                return Room.Hall;
            return point.Z > 620 && MathF.Abs(point.X) < 730 ? Room.Booth : Room.Foyer;
        }

        internal static Surface Ground(Vector3 foot)
        {
            // Include layer 2 trigger skins, skip the layer 1 character capsule.
            if (Physics.RayCast(foot + Vector3.Up * 24, Vector3.Down, out RayCastHit hit, 51, 0b101, true))
            {
                var physical = hit.Material ?? (hit.Collider as Collider)?.Material.Instance;
                if (physical != null)
                {
                    if (physical.Tag == "Water") return Surface.Water;
                    if (physical.Tag == "Glass") return Surface.Glass;
                    if (physical.Tag == "Wood") return Surface.Wood;
                }
            }
            return Surface.Concrete;
        }

        private void OnFootfall(Vector3 point, float sprint, bool landing)
        {
            var surface = Ground(point);
            SurfacesHeard |= 1 << (int)surface;
            int variation = (_last + 1 + _random.Next(3)) % 4;
            _last = variation;
            int index = ((int)Space(point) * 4 + (int)surface) * 4 + variation;
            var clip = _game.Steps[index];
            if (!clip || _game.Testing)
                return;
            var source = _feet[_voice++ % _feet.Length];
            source.Stop();
            source.Clip = clip;
            source.Volume = (.46f + sprint * .146f + (landing ? .15f : 0)) * Range(.85f, 1.05f);
            source.Pitch = Range(.934f, 1.07f) * (landing ? .89f : 1);
            source.Pan = (_voice & 1) == 1 ? -.09f : .09f;
            source.Play();
        }

        private float Range(float min, float max) => min + (max - min) * _random.NextSingle();

        private void OneShot(int emitter, int index, Vector3 at, float volume)
        {
            var src = _echo[emitter];
            src.Stop();
            src.Clip = _game.Distant[index];
            src.Position = at;
            src.Volume = volume;
            src.Pitch = Range(.82f, 1.09f);
            src.Play();
        }

        internal void Update(float dt)
        {
            Vector3 ear = _game.View.Position;
            float outdoors = Math.Clamp((1080 - ear.Z) / 1540, 0, 1);
            float gain = .029f + .194f * outdoors;
            _wind.Volume += (gain - _wind.Volume) * (1 - MathF.Exp(-1.5f * dt));
            _recorder.Volume = _game.Started ? .026f : .011f;
            if ((_nextDrop -= dt) <= 0)
            {
                var target = ear.Z > 1750 ? new Vector3(128, -269, 3325) :
                    ear.Z > 680 ? new Vector3(-295, 4, 1253) : new Vector3(368, 3, -96);
                OneShot(0, _random.Next(3), target, Range(.18f, .34f));
                _nextDrop = Range(4.5f, 15.6f);
            }
            if ((_nextMetal -= dt) <= 0)
            {
                OneShot(1, 3 + _random.Next(2), new Vector3(Range(-700, 700), 616, Range(1510, 3110)), .38f);
                _nextMetal = Range(23, 58);
            }
            if ((_nextChips -= dt) <= 0)
            {
                OneShot(2, 5, new Vector3(ear.X > 0 ? 1012 : -1012, ear.Y + 95, ear.Z + Range(-452, 609)), .22f);
                _nextChips = Range(13, 39);
            }
        }
    }
}

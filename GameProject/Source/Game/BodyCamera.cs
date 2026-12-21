using System;
using FlaxEngine;
using Press = Stalker.PlayerButtons.Press;

namespace Stalker
{
    // Flax uses centimetres. The body and stairs share one physical space and the lens
    // follows foot height through a short spring, independent of the controller's contact skin.
    internal sealed class BodyCamera
    {
        private const float WalkSpeed = 182, RunSpeed = 398, Gravity = 972;
        private const float LensHeight = 158;
        private readonly Camera _view;
        private readonly AudioSource _switch;
        private readonly IESProfile _ies;
        private Vector3 _velocity;
        private float _fallSpeed, _phase, _load, _breath, _lean, _kick, _recoil, _stepSmoothing;
        private float _warmup, _sprint, _yaw, _pitch, _sinceFootfall = 1;
        private float _power;
        private bool _onFloor, _lit;
        private int _foot;
        internal readonly CharacterController Body;
        internal readonly SpotLight Torch;
        internal bool Lit => _lit;
        internal bool Grounded => _onFloor;
        internal float Speed => _velocity.Length;
        internal float Yaw => _yaw;
        internal event Action<Vector3, float, bool> Footfall;

        internal BodyCamera(Bootstrap game)
        {
            _view = game.View;
            _ies = game.Reflector;
            Body = new CharacterController
            {
                Name = "Visitor",
                OriginMode = CharacterController.OriginModes.Base,
                AutoGravity = false,
                Radius = 26,
                Height = 122,
                SlopeLimit = 49,
                StepOffset = 24,
                MinMoveDistance = .001f,
                ContactOffset = 1.6f,
                Layer = 1,
                Position = new Vector3(695, 4, 366),
                Parent = game.Actor,
            };
            Torch = new SpotLight
            {
                Name = "Reflector · LED",
                IsActive = false,
                Color = new Color(.83f, .923f, 1, 1),
                Radius = 3060,
                InnerConeAngle = 15.8f,
                OuterConeAngle = 25.8f,
                SourceRadius = 1.7f,
                IESTexture = _ies,
                UseIESBrightness = false,
                UseInverseSquaredFalloff = true,
                CastVolumetricShadow = true,
                VolumetricScatteringIntensity = .86f,
                ShadowsMode = ShadowsCastingMode.All,
                ShadowsDistance = 3100,
                ShadowsNormalOffsetScale = 1.15f,
                ShadowsDepthBias = .006f,
                IndirectLightingIntensity = .12f,
                Parent = game.Actor,
            };
            _ = new AudioListener { Name = "Microphone", Parent = _view, LocalPosition = Vector3.Zero, LocalOrientation = Quaternion.Identity };
            _switch = new AudioSource
            {
                Name = "Detent",
                PlayOnStart = false,
                Clip = game.SwitchSound,
                AllowSpatialization = false,
                Volume = .54f,
                Parent = _view,
                LocalPosition = Vector3.Zero,
            };
            SetLook(-145, 1);
            Snap();
        }

        internal void SetLook(float yaw, float pitch)
        {
            _yaw = Mathf.Repeat(yaw + 180f, 360) - 180f;
            _pitch = Math.Clamp(pitch, -84, 84);
        }

        internal void Snap()
        {
            _view.Position = Body.Position + Vector3.Up * LensHeight;
            _view.Orientation = Quaternion.Euler(_pitch, _yaw, 0);
            Torch.Orientation = _view.Orientation;
            Torch.Position = _view.Position;
        }

        internal void Toggle()
        {
            _lit = !_lit;
            _warmup = 0;
            _power = 0;
            Torch.IsActive = _lit;
            _switch.Pitch = _lit ? 1f : .89f;
            _switch.Stop();
            _switch.Play();
        }

        internal void PlaceLight(bool lit)
        {
            _lit = Torch.IsActive = lit;
            Torch.Orientation = _view.Orientation;
            Torch.Position = _view.Position + Vector3.Transform(new Vector3(13, -15, 8), _view.Orientation);
            _power = lit ? MeterBeam() : 0;
            Torch.Brightness = _power;
        }

        private float MeterBeam()
        {
            // Limit the hotspot at close range. Test the actual emitter, excluding
            // the player and the thin water/glass footstep triggers. The IES gain
            // is applied by Flax in addition to the inverse-square attenuation.
            const float distance = 765;
            float gain = 1;
            if (Physics.RayCast(Torch.Position, Torch.Forward, out RayCastHit hit, distance, 1, false))
                gain = Math.Clamp(hit.Distance / distance, .043f, 1);
            return 126 * gain * gain / MathF.Max(.001f, _ies.TextureMultiplier);
        }

        private static float Smooth(float speed, float dt) => 1 - MathF.Exp(-speed * dt);

        internal void InputStep(float dt, float sensitivity, bool skipMouse, Press pressed)
        {
            float Axis(KeyboardKeys positive, KeyboardKeys negative) =>
                (Input.GetKey(positive) ? 1 : 0) - (Input.GetKey(negative) ? 1 : 0);
            // Flax records the virtual axes before Locked recentres the mouse.
            // On Windows recentering clears MousePositionDelta before OnUpdate.
            var delta = skipMouse ? Float2.Zero : new Float2(Input.GetAxisRaw("Look X"), Input.GetAxisRaw("Look Y"));
            SetLook(_yaw + delta.X * sensitivity, _pitch + delta.Y * sensitivity);
            if ((pressed & (Press.Lamp | Press.Secondary)) != 0)
                Toggle();
            Step(dt, Axis(KeyboardKeys.D, KeyboardKeys.A), Axis(KeyboardKeys.W, KeyboardKeys.S),
                Input.GetKey(KeyboardKeys.Shift), (pressed & Press.Jump) != 0);
        }

        // Test route and live controls use the same integrator, including acceleration and capsule sweeps.
        internal void Step(float dt, float lateral, float forward, bool sprint, bool jump)
        {
            var heading = Quaternion.Euler(0, _yaw, 0);
            var local = new Vector3(lateral, 0, forward);
            if (local.LengthSquared > 1)
                local.Normalize();
            bool running = sprint && forward > 0;
            var target = Vector3.Transform(local, heading) * (running ? RunSpeed : WalkSpeed);
            float accel = !_onFloor ? 427 : local.LengthSquared > 0 ? 1150 : 1510;
            if (jump && _onFloor)
            {
                _fallSpeed = 338;
                _onFloor = false;
            }

            // Avoid tunnelling through doorway jambs on slow frames. Integrate in at most 16.7 ms steps.
            int parts = Math.Max(1, (int)MathF.Ceiling(dt * 60));
            float delta = dt / parts;
            float distance = 0;
            bool landed = false;
            for (int i = 0; i < parts; i++)
            {
                _velocity = Vector3.MoveTowards(_velocity, target, accel * delta);
                var before = Body.Position;
                _fallSpeed = _onFloor ? -82 : MathF.Max(-1190, _fallSpeed - Gravity * delta);
                var flags = Body.Move((_velocity + Vector3.Up * _fallSpeed) * delta);
                if ((flags & CharacterController.CollisionFlags.Above) != 0 && _fallSpeed > 0)
                    _fallSpeed = 0;
                bool grounded = (flags & CharacterController.CollisionFlags.Below) != 0;
                var travel = Body.Position - before;
                if (grounded)
                {
                    if (!_onFloor && _fallSpeed < -135)
                    {
                        _recoil -= MathF.Min(204, -_fallSpeed * .56f);
                        landed = true;
                    }
                    if (_onFloor && MathF.Abs(travel.Y) > 2.5f)
                        _stepSmoothing = Math.Clamp(_stepSmoothing - travel.Y, -19, 19);
                    _fallSpeed = 0;
                    distance += MathF.Sqrt(travel.X * travel.X + travel.Z * travel.Z);
                }
                _onFloor = grounded;
            }
            if (Body.Position.Y < -720)
            {
                Body.Position = new Vector3(695, 4, 366);
                _velocity = Vector3.Zero;
                _fallSpeed = _kick = _recoil = _stepSmoothing = 0;
            }

            float actualSpeed = distance / MathF.Max(.0001f, dt);
            _sprint += ((running && actualSpeed > 215 ? 1 : 0) - _sprint) * Smooth(6, dt);
            _load += (Math.Clamp(actualSpeed / WalkSpeed, 0, 1) - _load) * Smooth(12, dt);
            _lean += (-lateral * 1.9f - _lean) * Smooth(8, dt);
            _breath += dt * (1.48f + _sprint * 1.3f);
            _phase = (_phase + MathF.PI * distance / (74 + 35 * _sprint)) % MathF.Tau;
            int side = _phase < MathF.PI ? 0 : 1;
            // The stance transition and the stair impact can be only a frame apart.
            _sinceFootfall += dt;
            if (_sinceFootfall >= .115f && (landed || (side != _foot && _onFloor)))
            {
                Footfall?.Invoke(Body.Position, _sprint, landed);
                _sinceFootfall = 0;
            }
            _foot = side;

            for (int i = 0; i < parts; i++)
            {
                _recoil += (-303 * _kick - 24 * _recoil) * delta;
                _kick += _recoil * delta;
            }
            _stepSmoothing *= MathF.Exp(-13 * dt);
            float weight = _load * (1 + _sprint * .52f);
            float breath = MathF.Sin(_breath) * (1 - _load * .64f);
            float hip = MathF.Sin(_phase);
            float stride = MathF.Sin(_phase * 2 - .76f);
            var eyeOffset = new Vector3(hip * 2.45f * weight + breath * .25f,
                LensHeight + _kick + _stepSmoothing + breath * .56f + stride * 1.88f * weight,
                MathF.Cos(_phase * 2) * weight * .68f);
            _view.Position = Body.Position + Vector3.Transform(eyeOffset, heading);
            float pitch = _pitch - .13f * breath + .42f * weight * stride - _kick * .23f + .62f * _sprint;
            float yaw = _yaw + .39f * weight * MathF.Sin(_phase + .58f);
            float roll = _lean + .85f * weight * hip + .09f * MathF.Cos(_breath);
            _view.Orientation = Quaternion.Euler(pitch, yaw, roll);
            var wrist = Quaternion.Euler(pitch + 1.6f + .55f * breath + .92f * stride * weight,
                yaw - 1.25f + weight * .7f * hip, roll);
            Torch.Orientation = Quaternion.Slerp(Torch.Orientation, wrist, Smooth(12.5f - _sprint * 3, dt));
            Torch.Position = _view.Position + Vector3.Transform(new Vector3(13, -15 + hip * weight * 1.7f, 8), _view.Orientation);
            if (_lit)
            {
                _warmup += dt;
                float gain = _warmup < .04f ? .63f : _warmup < .075f ? .22f : _warmup < .116f ? 1.08f : 1;
                float desiredPower = MeterBeam();
                // Dim promptly on approach. Recover gradually when leaving a doorway.
                float rate = desiredPower < _power ? 31 : 9;
                _power = _power == 0 ? desiredPower : MathF.Min(desiredPower * 1.24f, Mathf.Lerp(_power, desiredPower, Smooth(rate, dt)));
                Torch.Brightness = _power * gain;
            }
        }
    }
}

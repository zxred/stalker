using System;
using FlaxEngine;

namespace Stalker
{
    // One instance for the entire dust cloud and one for the lens. Light motion is
    // computed once per frame, never once per particle or individual surface.
    internal sealed class LampOptics : IDisposable
    {
        private readonly Bootstrap _game;
        private readonly MaterialInstance _air, _lens;
        private readonly MaterialParameter _emitter, _axis, _beam;
        private bool _visible, _enabled;
        internal bool Aligned => _beam != null && _axis != null && _emitter != null;

        internal LampOptics(Bootstrap game)
        {
            _game = game;
            _air = game.Dust.CreateAndSetVirtualMaterialInstance(0);
            var original = game.Post.PostFxMaterials.Materials[0];
            if (!_air || !original || original.WaitForLoaded(3000))
                throw new InvalidOperationException("Missing camera or atmospheric material");
            _lens = original.CreateVirtualInstance();
            game.Post.RemovePostFxMaterial(original);
            SetLens(game.Options.Lens);
            _emitter = _air.GetParameter("Emitter");
            _axis = _air.GetParameter("Axis");
            _beam = _lens.GetParameter("Beam");
            if (!Aligned)
            {
                Debug.LogWarning("Dynamic lens and dust controls unavailable.");
                return;
            }
            _emitter.IsOverride = _axis.IsOverride = _beam.IsOverride = true;
            _visible = true;
            Update(16f / 9);
        }

        internal void SetLens(bool active)
        {
            if (_enabled == active)
                return;
            _enabled = active;
            if (active)
                _game.Post.AddPostFxMaterial(_lens);
            else
                _game.Post.RemovePostFxMaterial(_lens);
        }

        internal void Update(float aspect)
        {
            bool lit = _game.Rig.Lit;
            if (!Aligned || (!lit && !_visible))
                return;
            _visible = lit;
            var light = _game.Rig.Torch;
            var origin = light.Position;
            var axis = light.Forward;
            var relative = Vector3.Transform(axis, Quaternion.Invert(_game.View.Orientation));
            _emitter.Value = new Float4(origin.X, origin.Y, origin.Z, lit ? 1f : 0f);
            _axis.Value = new Float4(axis.X, axis.Y, axis.Z, 0);
            _beam.Value = lit ? new Float4(relative.X, relative.Y, relative.Z, aspect) : new Float4(0, 0, 0, aspect);
        }

        public void Dispose()
        {
            if (_air) FlaxEngine.Object.Destroy(_air);
            if (_lens)
            {
                if (_game.Post) SetLens(false);
                FlaxEngine.Object.Destroy(_lens);
            }
        }
    }
}

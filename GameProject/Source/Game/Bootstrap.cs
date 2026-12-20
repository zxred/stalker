using FlaxEngine;

namespace Stalker
{
    /// <summary>First component on the starter scene; emits one runtime readiness marker.</summary>
    public sealed class Bootstrap : Script
    {
        public FontAsset LightFace;
        public FontAsset MediumFace;
        public IESProfile Reflector;
        public AudioClip SwitchSound;
        public Camera View;
        public DirectionalLight Sun;
        public ExponentialHeightFog Mist;
        public PostFxVolume Post;

        /// <inheritdoc />
        public override void OnStart()
        {
            Debug.Log("Stalker: bootstrap ready");
            // CI uses an explicit flag; everyday play does not exit.
            if (Engine.CommandLine.Contains("-stalker-bootstrap-smoke"))
                Engine.RequestExit(0);
        }
    }
}

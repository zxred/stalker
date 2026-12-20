using Flax.Build;

public sealed class GameEditorTarget : GameProjectEditorTarget
{
    public override void Init()
    {
        base.Init();
        Modules.Add("Game");
    }
}

using Flax.Build;

public sealed class GameTarget : GameProjectTarget
{
    public override void Init()
    {
        base.Init();
        Modules.Add("Game");
    }
}

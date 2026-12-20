using Flax.Build;

public sealed class Game : GameModule
{
    public override void Init()
    {
        base.Init();
        BuildNativeCode = false;
    }
}

using Modding;
using UnityEngine;

namespace RLBridge;

public class RLBridge : Mod{
    public RLBridge() : base("RLBridge"){}
    public override string GetVersion() => "0.1";
    public override void Initialize(){
        Log("RLBridge loaded");
        ModHooks.HeroUpdateHook += OnHeroUpdate;
    }

    void OnHeroUpdate(){}
}
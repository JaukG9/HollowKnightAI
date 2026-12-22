using System;
using System.Net.Sockets;
using Modding;
using UnityEngine;

namespace RLBridge;

public class RLBridge : Mod{
    readonly UdpClient udp = new();

    public RLBridge() : base("RLBridge"){}
    public override string GetVersion() => "v0.1";
    public override void Initialize(){
        Log("RLBridge loaded");

        udp.Connect("127.0.0.1", 5005);

        ModHooks.HeroUpdateHook += OnHeroUpdate;
    }

    public void OnHeroUpdate(){
        var hero = HeroController.instance;
        if(hero == null) return;

        Vector2 pos = hero.transform.position;
        Vector2 vel = hero.GetComponent<Rigidbody2D>().velocity;
        bool grounded = hero.cState.onGround;
        int hp = PlayerData.instance.health;
        string scene = GameManager.instance.sceneName;

        string msg = FormattableString.Invariant($"{pos.x:F3},{pos.y:F3},{vel.x:F3},{vel.y:F3},{(grounded ? 1 : 0)},{hp},{scene}");
        byte[] data = System.Text.Encoding.UTF8.GetBytes(msg);
        udp.Send(data, data.Length);
    }
}
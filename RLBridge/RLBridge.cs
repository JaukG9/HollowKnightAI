using System;
using System.IO;
using System.Linq;
using System.Net.Sockets;
using System.Reflection;
using InControl;
using Modding;
using UnityEngine;

namespace RLBridge;

public class RLBridge : Mod{
    readonly UdpClient udp = new();
    readonly PropertyInfo loading = typeof(DebugMod.BindableFunctions).Assembly.GetType("DebugMod.SaveState").GetProperty("loadingSavestate");

    public RLBridge() : base("RLBridge"){}
    public override string GetVersion() => "v0.1";
    public override void Initialize(){
        Log("RLBridge loaded");

        udp.Connect("127.0.0.1", 5005);

        // keep running when game is unfocused
        Application.runInBackground = true;
        InputManager.SuspendInBackground = false;
        InputManager.AttachDevice(new VirtualController());

        ModHooks.HeroUpdateHook += OnHeroUpdate;
    }

    public void OnHeroUpdate(){
        var hero = HeroController.instance;
        if(hero == null || (bool)loading.GetValue(null)) return;

        // data from the player
        Vector2 pos = hero.transform.position;
        Vector2 vel = hero.GetComponent<Rigidbody2D>().velocity;
        bool grounded = hero.cState.onGround;
        int hp = PlayerData.instance.health;

        // data from the current scene
        string scene = GameManager.instance.sceneName;
        float[] dist = new float[16];
        int terrain = 1 << 8;
        for(int i = 0; i < 16; i++){
            float theta = i * Mathf.PI / 8;
            Vector2 direction = new(Mathf.Cos(theta), Mathf.Sin(theta));
            var intersection = Physics2D.Raycast(pos, direction, 15f, terrain);
            dist[i] = intersection.collider != null ? intersection.distance : 15f;
        }
        var formattedDist = dist.Select(d => d.ToString("F3", System.Globalization.CultureInfo.InvariantCulture));

        float[] enemies = Enumerable.Repeat(15f, 20).ToArray();
        var nearby = Physics2D.OverlapCircleAll(pos, 15f, 1 << 11)
            .Where(c => c.GetComponent<HealthManager>() != null)
            .Select(c => (Vector2) c.transform.position - pos)
            .Distinct().OrderBy(d => d.magnitude).Take(10).ToArray();
        for(int i = 0; i < nearby.Length; i++){
            enemies[2 * i] = nearby[i].x;
            enemies[2 * i + 1] = nearby[i].y;
        }
        var formattedEnemies = enemies.Select(d => d.ToString("F3", System.Globalization.CultureInfo.InvariantCulture));

        // pass data to python
        string msg = FormattableString.Invariant($"{pos.x:F3},{pos.y:F3},{vel.x:F3},{vel.y:F3},{(grounded ? 1 : 0)},{hp},{scene},{string.Join(",",formattedDist)},{Time.timeAsDouble:F3},{string.Join(",",formattedEnemies)}");
        byte[] data = System.Text.Encoding.UTF8.GetBytes(msg);
        udp.Send(data, data.Length);
    }
}
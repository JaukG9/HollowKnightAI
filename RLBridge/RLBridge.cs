using System;
using System.Collections.Generic;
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

    // how many times each object was hit, and when it was last hit
    readonly Dictionary<Collider2D, (int count, float time)> objects = new();
    int nailHits = 0;
    int enemyHits = 0;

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
        ModHooks.SlashHitHook += OnSlashHit;
    }

    // doors and breakable floors
    bool IsBreakable(Collider2D c) => c.gameObject.layer == 8
        && (c.GetComponent<Breakable>() != null || c.name == "Door" || c.name.StartsWith("Break Floor"));

    // count hits on things that matter (so not grass, poles or statues)
    public void OnSlashHit(Collider2D other, GameObject slash){
        bool enemy = other.GetComponent<HealthManager>() != null;
        bool breakable = IsBreakable(other);
        bool hittable = other.GetComponent<DamageHero>() != null || other.GetComponent<HealthCocoon>() != null
            || other.GetComponent<GeoRock>() != null || other.name == "Chest";
        if(!enemy && !breakable && !hittable) return;

        // spikes and stuff only count once per attempt, so they can't be farmed
        int max = enemy || breakable ? 5 : 1;
        bool seen = objects.TryGetValue(other, out var last);
        if(seen && (last.count >= max || Time.time - last.time < 0.3f)) return; // this runs every frame of a slash

        objects[other] = (last.count + 1, Time.time);
        if(enemy) enemyHits++;
        else nailHits++;
    }

    public void OnHeroUpdate(){
        var hero = HeroController.instance;
        if(hero == null || (bool)loading.GetValue(null)) return;

        // data from the player
        Vector2 pos = hero.transform.position;
        Vector2 vel = hero.GetComponent<Rigidbody2D>().velocity;
        bool grounded = hero.cState.onGround;
        int hp = PlayerData.instance.health;
        int soul = PlayerData.instance.MPCharge;

        // data from the current scene
        string scene = GameManager.instance.sceneName;
        float[] dist = new float[16];
        float[] spikes = new float[16];
        int terrain = 1 << 8;
        // spikes are triggers, so the raycast has to be told to hit them
        var filter = new ContactFilter2D{useTriggers = true, useLayerMask = true, layerMask = 1 << 17};
        var hits = new List<RaycastHit2D>();
        for(int i = 0; i < 16; i++){
            float theta = i * Mathf.PI / 8;
            Vector2 direction = new(Mathf.Cos(theta), Mathf.Sin(theta));
            var intersection = Physics2D.Raycast(pos, direction, 15f, terrain);
            dist[i] = intersection.collider != null ? intersection.distance : 15f;

            // closest spike, unless there's a wall in front of it
            Physics2D.Raycast(pos, direction, filter, hits, dist[i]);
            spikes[i] = hits.Where(h => h.collider.GetComponent<DamageHero>() != null)
                .Select(h => h.distance).DefaultIfEmpty(15f).Min();
        }
        var formattedDist = dist.Select(d => d.ToString("F3", System.Globalization.CultureInfo.InvariantCulture));

        float[] enemies = Enumerable.Repeat(15f, 20).ToArray();
        int[] names = new int[10]; // 1 = vengefly, -1 = crawlid, 0 = anything else or empty
        var nearby = Physics2D.OverlapCircleAll(pos, 15f, 1 << 11)
            .Where(c => c.GetComponent<HealthManager>() != null)
            .Select(c => (offset: (Vector2) c.transform.position - pos, name: c.name.StartsWith("Buzzer") ? 1 : c.name.StartsWith("Crawler") ? -1 : 0))
            .Distinct().OrderBy(e => e.offset.magnitude).Take(10).ToArray();
        for(int i = 0; i < nearby.Length; i++){
            enemies[2 * i] = nearby[i].offset.x;
            enemies[2 * i + 1] = nearby[i].offset.y;
            names[i] = nearby[i].name;
        }
        var formattedSpikes = spikes.Select(d => d.ToString("F3", System.Globalization.CultureInfo.InvariantCulture));
        var formattedEnemies = enemies.Select(d => d.ToString("F3", System.Globalization.CultureInfo.InvariantCulture));

        // closest breakable (the game turns its collider off once it's broken)
        Vector2 breakable = Physics2D.OverlapCircleAll(pos, 15f, terrain).Where(IsBreakable)
            .Select(c => c.ClosestPoint(pos) - pos).OrderBy(d => d.magnitude)
            .DefaultIfEmpty(new Vector2(15f, 15f)).First();

        // pass data to python
        string msg = FormattableString.Invariant($"{pos.x:F3},{pos.y:F3},{vel.x:F3},{vel.y:F3},{(grounded ? 1 : 0)},{hp},{scene},{string.Join(",",formattedDist)},{Time.timeAsDouble:F3},{string.Join(",",formattedEnemies)},{string.Join(",",formattedSpikes)},{string.Join(",",names)},{nailHits},{breakable.x:F3},{breakable.y:F3},{enemyHits},{soul}");
        byte[] data = System.Text.Encoding.UTF8.GetBytes(msg);
        udp.Send(data, data.Length);
    }
}
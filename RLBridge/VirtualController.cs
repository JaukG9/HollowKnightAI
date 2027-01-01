using System.Globalization;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using DebugMod;
using InControl;
using Modding;
using UnityEngine;

namespace RLBridge;

public class VirtualController : InputDevice{
    readonly UdpClient udp = new(new IPEndPoint(IPAddress.Loopback, 5006));
    readonly InputControlType[] buttons = {InputControlType.DPadLeft, InputControlType.DPadRight,
        InputControlType.Action1, InputControlType.Action3, InputControlType.DPadUp, InputControlType.Action2,
        InputControlType.DPadDown};
    bool[] pressed = new bool[7];
    float lastMsg;
    bool paused;
    GameObject waypoints;

    public VirtualController() : base("RLBridge"){
        foreach(var b in buttons) AddControl(b, b.ToString());
    }

    // numbers after the command name
    float[] Numbers(string msg) => msg.Split(',').Skip(1)
        .Select(n => float.Parse(n, CultureInfo.InvariantCulture)).ToArray();

    void DrawWaypoints(float[] p){
        Object.Destroy(waypoints);
        waypoints = new GameObject("Waypoints");
        Object.DontDestroyOnLoad(waypoints);

        // a 0.3 wide square at each waypoint
        var square = Sprite.Create(Texture2D.whiteTexture, new Rect(0, 0, 3, 3), new Vector2(0.5f, 0.5f), 10);
        for(int i = 0; i < p.Length; i += 2){
            var point = new GameObject("Waypoint").AddComponent<SpriteRenderer>();
            point.transform.parent = waypoints.transform;
            point.transform.position = new Vector3(p[i], p[i + 1], 0);
            point.sprite = square;
            point.color = Color.cyan;
            point.sortingLayerName = "Over";
        }
    }

    public override void Update(ulong tick, float dt){
        while(udp.Available > 0){
            IPEndPoint sender = null;
            string msg = System.Text.Encoding.UTF8.GetString(udp.Receive(ref sender));
            if(msg == "load") BindableFunctions.LoadState();
            else if(msg.StartsWith("tp")){
                var p = Numbers(msg);
                var hero = HeroController.instance;
                hero.transform.position = new Vector3(p[0], p[1], hero.transform.position.z);
                hero.SetHazardRespawn(hero.transform.position, true);
            }else if(msg.StartsWith("hurt")){
                var p = Numbers(msg);
                HeroController.instance.TakeHealth((int) p[0]);
                HeroController.instance.AddMPCharge((int) p[1]);
            }else if(msg == "full_health") HeroController.instance.MaxHealth();
            else if(msg.StartsWith("points")) DrawWaypoints(Numbers(msg));
            else if(msg == "pause") paused = true;
            else if(msg == "resume"){
                paused = false;
                Time.timeScale = ReflectionHelper.GetField<DebugMod.DebugMod, float>("CurrentTimeScale");
            }else pressed = msg.Split(',').Select(p => p == "1").ToArray();
            lastMsg = Time.realtimeSinceStartup;
        }

        if(paused) Time.timeScale = 0;
        if(Time.realtimeSinceStartup - lastMsg > 0.5f) pressed = new bool[7];

        for(int i = 0; i < 7; i++) UpdateWithState(buttons[i], pressed[i], tick, dt);
    }
}
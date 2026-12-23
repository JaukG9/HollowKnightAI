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
    readonly InputControlType[] buttons = {InputControlType.DPadLeft, InputControlType.DPadRight, InputControlType.Action1, InputControlType.Action3};
    bool[] pressed = new bool[4];
    float lastMsg;
    bool paused;

    public VirtualController() : base("RLBridge"){
        foreach(var b in buttons) AddControl(b, b.ToString());
    }

    public override void Update(ulong tick, float dt){
        while(udp.Available > 0){
            IPEndPoint sender = null;
            string msg = System.Text.Encoding.UTF8.GetString(udp.Receive(ref sender));
            if(msg == "load") BindableFunctions.LoadState();
            else if(msg == "pause") paused = true;
            else if(msg == "resume"){
                paused = false;
                Time.timeScale = ReflectionHelper.GetField<DebugMod.DebugMod, float>("CurrentTimeScale");
            }
            else pressed = msg.Split(',').Select(p => p == "1").ToArray();
            lastMsg = Time.realtimeSinceStartup;
        }

        if(paused) Time.timeScale = 0;
        if(Time.realtimeSinceStartup - lastMsg > 0.5f) pressed = new bool[4];

        for(int i = 0; i < 4; i++) UpdateWithState(buttons[i], pressed[i], tick, dt);
    }
}
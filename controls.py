import socket

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
held = set()

# send commands to the game
def send(msg):
    sock.sendto(msg.encode(), ("127.0.0.1", 5006))

# change the state of a key
def set_key(key, down):
    if down:
        held.add(key)
    else:
        held.discard(key)

# make the knight do something
def act(move, jump, attack, interact):
    set_key("left", move == 1)
    set_key("right", move == 2)
    set_key("z", jump == 1)
    set_key("x", attack in (1, 2) and "x" not in held)
    set_key("up", attack == 2 and "x" in held)
    set_key("a", attack == 3)
    set_key("down", interact == 1)
    send(",".join("1" if k in held else "0" for k in ["left", "right", "z", "x", "up", "a", "down"]))

# release all keys
def release_all():
    held.clear()
    send("0,0,0,0,0,0,0")

def pause():
    send("pause")

def resume():
    send("resume")

def teleport(x, y):
    send(f"tp,{x},{y}")

# start with less health and some soul
def hurt(masks, soul):
    send(f"hurt,{masks},{soul}")

# refill all masks
def full_health():
    send("full_health")

def load_state():
    send("load")
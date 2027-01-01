import socket

# recieve info (from the C# program) on port 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", 5005))

# get the current state of the knight and scene (CSV)
def current_state():
    sock.settimeout(2.0)
    data, _ = sock.recvfrom(4096)
    sock.setblocking(False)

    try:
        while True:
            data, _ = sock.recvfrom(4096)
    except BlockingIOError:
        pass

    return data.decode().split(",")

# return a dictionary of state values
def get_state():
    while True:
        try:
            state = current_state()
            break
        except socket.timeout:
            pass

    return {
        "x": float(state[0]),
        "y": float(state[1]),
        "vx": float(state[2]),
        "vy": float(state[3]),
        "grounded": state[4] == "1",
        "hp": int(state[5]),
        "scene": state[6],
        "rays": [float(r) for r in state[7:23]],
        "time": float(state[23]),
        "enemies": [float(e) for e in state[24:44]],
        "spikes": [float(d) for d in state[44:60]],
        "names": [int(n) for n in state[60:70]],
        "hits": int(state[70]),
        "breakable": [float(d) for d in state[71:73]],
        "enemy_hits": int(state[73]),
        "soul": int(state[74]),
        "damage_dealt": int(state[75]),
        "killed": state[76].split("|"),
        "facing": int(state[77]),
        "fight_enemies": [state[78:85], state[85:92], state[92:99]],  # specifically for fights
        "attacks": [float(atk) for atk in state[99:115]],
        "bench": [float(b) for b in state[115:117]],
        "resting": state[117] == "1"
    }

# wait for some amount of in-game seconds (works with timescale)
def wait(seconds):
    s = get_state()
    end = s["time"] + seconds

    while s["time"] < end:
        s = get_state()

    return s

# testing for data printing, disabled unless run as main
if __name__ == "__main__":
    while True:
        try:
            print(current_state())
        except socket.timeout:
            print("No data...")
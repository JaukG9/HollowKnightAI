import socket

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
held = set()

def send(msg):
    sock.sendto(msg.encode(), ("127.0.0.1", 5006))

def set_key(key, down):
    if down:
        held.add(key)
    else:
        held.discard(key)

def act(move, jump, attack):
    set_key('left', move == 1)
    set_key('right', move == 2)
    set_key('z', jump == 1)
    set_key('x', attack > 0 and 'x' not in held)
    set_key('up', attack == 2 and 'x' in held) # hold up for an upslash
    send(','.join('1' if k in held else '0' for k in ['left', 'right', 'z', 'x', 'up']))

def release_all():
    held.clear()
    send('0,0,0,0,0')

def pause():
    send('pause')

def resume():
    send('resume')

def teleport(x, y):
    send(f'tp,{x},{y}')

def load_state():
    send('load')
import time
import pydirectinput

pydirectinput.PAUSE = 0
held = set()

def set_key(key, down):
    if down and key not in held:
        pydirectinput.keyDown(key)
        held.add(key)
    elif not down and key in held:
        pydirectinput.keyUp(key)
        held.remove(key)

def act(move, jump, attack):
    set_key('left', move == 1)
    set_key('right', move == 2)
    set_key('z', jump == 1)
    set_key('x', attack == 1 and 'x' not in held)

def release_all():
    for k in list(held):
        set_key(k, False)

def load_state():
    pydirectinput.keyDown("f11")
    time.sleep(0.05)
    pydirectinput.keyUp("f11")
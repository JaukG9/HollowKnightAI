import socket
import time
import pydirectinput

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", 5005))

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

while True:
    try:
        print(current_state())
    except socket.timeout:
        print("No data...")
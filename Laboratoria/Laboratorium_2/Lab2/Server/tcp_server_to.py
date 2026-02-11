import sys
import errno
import socket
from socket import *
import struct


HOST = "0.0.0.0"
BUFSIZE = 1024
TIMEOUT = 5.0
HEADER_SIZE = 11


def Work():
    return True


if len(sys.argv) < 2:
    print("no port, using 8000")
    port = 8000
else:
    port = int(sys.argv[1])

print("Will listen on ", HOST, ":", port)


s = socket(AF_INET, SOCK_STREAM)
s.bind((HOST, port))
s.settimeout(TIMEOUT)
s.listen(5)

while Work():
    try:
        conn, addr = s.accept()
    except timeout:
        continue
    with conn:
        print("Connect from: ", addr)
        received = b""
        seg_received = 0
        linked_list = []
        i = 0
        while True:
            data = conn.recv(BUFSIZE)
            if not data:
                break
            received += data
            seg_received += 1
            while True:
                if len(received) < HEADER_SIZE:
                    break
                text_len = received[0]
                total_len = HEADER_SIZE + text_len
                if len(received) < total_len:
                    break
                element = received[:total_len]
                received = received[total_len:]

                _, short_val, id, next_id = struct.unpack(
                    "!BHII", element[:HEADER_SIZE]
                )
                text_data = element[HEADER_SIZE:].decode("ascii")
                linked_list.append((id, next_id, short_val, text_data))
                print(
                    f"{linked_list[i]} Łączna liczba odebranych segmentów {seg_received}"
                )
                i += 1

    print("Connection closed by client")

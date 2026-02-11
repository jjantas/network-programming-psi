import socket
import sys
import time
import struct
import io
import random
import string

HOST = "z17_python_server_cw2"
BUFSIZE = 8


class Node:
    def __init__(self, id, short_val, text):
        self.id = id
        self.short_val = short_val
        self.text = text
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        self.next_id = 0

    def append(self, short_val, text):
        new_node = Node(self.next_id, short_val, text)
        self.next_id += 1
        if self.head is None:
            self.head = new_node
        else:
            current = self.head
            while current.next is not None:
                current = current.next
            current.next = new_node

    def __iter__(self):
        current = self.head
        while current is not None:
            yield current
            current = current.next


def create_list():
    ll = LinkedList()
    for i in range(20000):
        value_short = random.randint(0, 32000)
        text_length = random.randint(0, 100)
        text = "".join(random.choices(string.ascii_letters, k=text_length))
        ll.append(value_short, text)
    return ll


if len(sys.argv) < 3:
    print("no port and/or host, using localhost:8000")
    port = 8000
    host = HOST
else:
    host = sys.argv[1]
    port = int(sys.argv[2])

linked_list = create_list()

buffer = io.BytesIO()
node = linked_list.head
while node:
    encoded = node.text.encode("ascii")
    next_id = node.next.id if node.next is not None else 0xFFFFFFFF
    buffer.write(struct.pack("!BHII", len(encoded), node.short_val, node.id, next_id))
    buffer.write(encoded)
    node = node.next

payload = buffer.getvalue()

print("Will connect to", host, ":", port)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((host, port))
    for i in range(0, len(payload), BUFSIZE):
        chunk = payload[i : i + BUFSIZE]
        s.sendall(chunk)
        print("Sending", len(chunk), "bytes")
        time.sleep(1)

print("Client finished.")

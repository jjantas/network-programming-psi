import socket
import struct
import sys

BUF_SIZE = 70000


def build_datagram(total_len: int) -> bytes:
    if total_len < 2:
        raise ValueError("total_len must be >= 2")

    buf = bytearray(total_len)
    buf[0:2] = struct.pack("!H", total_len)
    for i in range(2, total_len):
        buf[i] = ord('A') + ((i - 2) % 26)
    return bytes(buf)


def main():
    host = sys.argv[1] if len(sys.argv) >= 2 else "z17_udp_py_server"
    port = int(sys.argv[2]) if len(sys.argv) >= 3 else 9000

    sizes = [100, 200, 1000, 2000]

    print(f"[CLIENT] host={host}, port={port}")
    print(f"[CLIENT] sizes={sizes}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    sock.connect((host, port))

    try:
        for total_len in sizes:
            dgram = build_datagram(total_len)
            print(f"[CLIENT] sending {total_len} bytes")
            try:
                sock.send(dgram)
            except OSError as e:
                print(f"[CLIENT] send error: {e}")
                continue

            try:
                resp = sock.recv(1)
            except socket.timeout:
                print("[CLIENT] !!! timeout – no response")
                continue
            except OSError as e:
                print(f"[CLIENT] recv error: {e}")
                continue

            if not resp:
                print("[CLIENT] empty response")
            else:
                try:
                    txt = resp.decode("ascii")
                except Exception:
                    txt = repr(resp)
                print(f"[CLIENT] server response: {txt}")

    except KeyboardInterrupt:
        print("\n[CLIENT] interrupted (Ctrl+C).")
    finally:
        sock.close()


if __name__ == "__main__":
    main()

import socket
import struct
import sys

BUF_SIZE = 70000
DEFAULT_PORT = 8000


def validate_datagram(data: bytes):
    """
    Sprawdza:
    - co najmniej 2 bajty
    - pierwsze 2 bajty = deklarowana całkowita długość datagramu (big-endian)
    - wzór A-Z od bajtu 2 do declared_len-1
    Zwraca: (valid: bool, declared_len: int, info: str)
    """
    if len(data) < 2:
        return False, 0, f"too_short_total={len(data)}"

    (declared_len,) = struct.unpack("!H", data[:2])

    if declared_len > BUF_SIZE:
        return False, declared_len, f"declared_len>{BUF_SIZE}"

    actual_len = len(data)
    if declared_len != actual_len:
        return False, declared_len, f"len_mismatch=declared:{declared_len},actual:{actual_len}"

    for i in range(2, declared_len):
        expected = ord('A') + ((i - 2) % 26)
        if data[i] != expected:
            return False, declared_len, f"invalid_char_at={i}"

    return True, declared_len, "ok"


def main():
    if len(sys.argv) > 2:
        print(f"Usage: {sys.argv[0]} [port]", file=sys.stderr)
        sys.exit(1)

    if len(sys.argv) == 2:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Nieprawidłowy port: {sys.argv[1]}", file=sys.stderr)
            sys.exit(1)
    else:
        port = DEFAULT_PORT
        print(f"No port given, using default {port}")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_addr = ("0.0.0.0", port)

    try:
        sock.bind(server_addr)
    except OSError as e:
        print(f"bind() failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"bind() successful on {server_addr}")
    print("waiting for packets...")

    try:
        while True:
            data, peer_addr = sock.recvfrom(BUF_SIZE)
            print("recvfrom ok")

            valid, declared_len, info = validate_datagram(data)

            host, peer_port = peer_addr
            print(f"Received {declared_len} bytes from {host}:{peer_port}")
            print(f"Validation: valid={valid}, info={info}")

            if valid:
                print("Datagram is valid")
                reply = b"Y"
            else:
                print("Datagram is invalid")
                reply = b"N"

            try:
                sock.sendto(reply, peer_addr)
            except OSError as e:
                print(f"sendto() error: {e}", file=sys.stderr)

            print("---")

    except KeyboardInterrupt:
        print("\nSERVER: interrupted (Ctrl+C).")
    finally:
        sock.close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# UDP server for PSI task 1.1
# Styl wzorowany na przykładach z wykładu (udp_server.py, tcp_server_2.py)

import socket
import struct
import sys

BSIZE = 65535
DEFAULT_PORT = 9000


def verify_pattern(data: bytes) -> bool:
    """
    Sprawdza, czy payload ma postać cyklicznego wzorca A-Z.
    """
    for i, b in enumerate(data):
        expected = ord('A') + (i % 26)
        if b != expected:
            return False
    return True


def main():
    # Ustalenie portu
    if len(sys.argv) < 2:
        port = DEFAULT_PORT
    else:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]}", file=sys.stderr)
            sys.exit(1)

    # HOST = '' -> nasluch na wszystkich interfejsach, tak jak AI_PASSIVE w C
    HOST = ''

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.bind((HOST, port))
        except OSError as e:
            print(f"bind: {e}", file=sys.stderr)
            sys.exit(1)

        print(f"UDP server listening on port {port}")
        sys.stdout.flush()

        while True:
            try:
                data, address = s.recvfrom(BSIZE)
            except OSError as e:
                print(f"recvfrom: {e}", file=sys.stderr)
                continue

            nread = len(data)
            if nread < 2:
                print(f"Datagram too short ({nread} bytes)")
                continue

            # Pierwsze 2 bajty = dlugosc calego datagramu (w sieciowej kolejnosci bajtow)
            (net_total_len,) = struct.unpack("!H", data[:2])
            total_len = net_total_len  # unpack() zwraca int w kolejności hosta

            print(f"Received datagram: nread={nread}, header_total_len={total_len}")

            resp_text = None

            if total_len < 2:
                resp_text = "ERR_LEN"
                print("Header total_len < 2", file=sys.stderr)
            elif total_len != nread:
                resp_text = "ERR_LEN"
                print(f"Length mismatch: header={total_len}, actual={nread}", file=sys.stderr)
            else:
                payload = data[2:]
                payload_len = len(payload)
                if not verify_pattern(payload):
                    resp_text = "ERR_CONTENT"
                    print("Content verification failed", file=sys.stderr)
                else:
                    resp_text = "OK"
                    print(f"Datagram verified OK (payload_len={payload_len})")

            resp_payload_len = len(resp_text)
            resp_total_len = 2 + resp_payload_len

            if resp_total_len > BSIZE:
                print(f"Response too long ({resp_total_len}), skipping send", file=sys.stderr)
                continue

            # 2 bajty reprezentujace dlugosc calego datagramu + tekst ASCII
            outbuf = struct.pack("!H", resp_total_len) + resp_text.encode("ascii")

            try:
                nsent = s.sendto(outbuf, address)
            except OSError as e:
                print(f"sendto: {e}", file=sys.stderr)
            else:
                print(f"Sent response '{resp_text}' ({nsent} bytes)")
                sys.stdout.flush()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSERVER: interrupted (Ctrl+C).")

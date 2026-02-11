# PSI - Klient UDP do zadania 1.1

import socket
import struct
import sys

BSIZE = 65535


def Usage(prog):
    print(f"Usage: {prog} <server_addr> <port>")
    sys.exit(1)


def fill_pattern(payload_len: int) -> bytes:
    """
    Zwraca okreslona ilosc bajtow odpowiadajacych cyklicznemu A-Z
    """
    buf = bytearray(payload_len)
    for i in range(payload_len):
        buf[i] = ord('A') + (i % 26)
    return bytes(buf)


def main():
    if len(sys.argv) < 3:
        Usage(sys.argv[0])

    server_host = sys.argv[1]
    try:
        server_port = int(sys.argv[2])
    except ValueError:
        print(f"Invalid port: {sys.argv[2]}", file=sys.stderr)
        sys.exit(1)

    print(f"UDP client will send to {server_host}:{server_port}")

    # Rozmiary PAYLOADU (bez 2 bajtow naglowka)
    payload_sizes = [1, 1000, 5000, 10000, 30000, 50000, 60000, 65502, 65503, 65504, 65505, 65506, 65507]

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for idx, payload_len in enumerate(payload_sizes, start=1):
            total_len = 2 + payload_len # rozmiar PAYLOUDU + 2 bajty naglowka

            if total_len > BSIZE:
                print(f"Skipping payload size {payload_len}: total_len={total_len} > BSIZE")
                continue

            header = struct.pack("!H", total_len)
            payload = fill_pattern(payload_len)
            buf = header + payload

            print(f"\nSending datagram #{idx}: payload_len={payload_len}, total_len={total_len}")

            try:
                nsent = s.sendto(buf, (server_host, server_port))
            except OSError as e:
                print(f"sendto error: {e}")
                continue

            print(f"Sent {nsent} bytes")

            # Odbior odpowiedzi od serwera
            try:
                resp, resp_addr = s.recvfrom(BSIZE)
            except OSError as e:
                print(f"recvfrom error: {e}")
                continue

            nread = len(resp)
            if nread < 2:
                print(f"Response too short ({nread} bytes)")
                continue

            (net_resp_total_len,) = struct.unpack("!H", resp[:2])
            resp_total_len = net_resp_total_len

            print(f"Response: nread={nread}, header_total_len={resp_total_len}")

            if resp_total_len < 2:
                print("Response header_total_len < 2")
                continue

            resp_payload_len = resp_total_len - 2
            actual_payload = nread - 2

            if resp_payload_len > actual_payload:
                print(
                    f"Response length mismatch: "
                    f"header_payload={resp_payload_len}, actual_payload={actual_payload}"
                )
                continue

            # tekst odpowiedzi (OK, ERR_LEN, ERR_CONTENT)
            text_bytes = resp[2:2 + resp_payload_len]
            try:
                resp_text = text_bytes.decode("ascii")
            except UnicodeDecodeError:
                resp_text = repr(text_bytes)

            print(f"Server response: \"{resp_text}\"")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCLIENT: interrupted (Ctrl+C).")

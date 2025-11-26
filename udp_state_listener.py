"""UDP listener for Fanuc LR Mate 200iD control box state packets.

This script binds to the compute's network interface and decodes packets that
contain a leading ASCII "F" byte followed by 36 little-endian doubles.
"""
import argparse
import socket
import struct
import sys
from typing import Iterable, Tuple

HEADER_FORMAT = "<36d"
EXPECTED_SIZE = struct.calcsize(HEADER_FORMAT)


def parse_state_packet(data: bytes) -> Tuple[float, ...]:
    if len(data) != EXPECTED_SIZE:
        raise ValueError(
            f"Unexpected packet size: got {len(data)}, expected {EXPECTED_SIZE}."
        )

    values = struct.unpack(HEADER_FORMAT, data)
    return tuple(values)



def receive_states(bind_ip: str, bind_port: int) -> Iterable[Tuple[float, ...]]:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind((bind_ip, bind_port))
        except OSError as exc:
            print(f"Failed to bind {bind_ip}:{bind_port}: {exc}", file=sys.stderr)
            sys.exit(1)

        print(
            f"Listening for state packets on {bind_ip}:{bind_port} (expected {EXPECTED_SIZE} bytes)",
            file=sys.stderr,
        )

        while True:
            data, addr = sock.recvfrom(EXPECTED_SIZE + 64)
            print(f"RAW packet from {addr}, len={len(data)}")   # <--- ADD THIS

            try:
                yield parse_state_packet(data)
            except ValueError as exc:
                print(f"Discarding packet from {addr}: {exc}", file=sys.stderr)
                continue



def format_state(values: Tuple[float, ...]) -> str:
    return ", ".join(f"{v:.6f}" for v in values)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=("Listen for Fanuc control box state packets (36 little-endian doubles).")
    )
    parser.add_argument(
        "--ip",
        default="192.168.1.234",  # I'd recommend all interfaces
        help="IP address to bind (compute's IP).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=9600,
        help="UDP port to bind for receiving state packets.",
    )

    args = parser.parse_args()

    try:
        for values in receive_states(args.ip, args.port):
            print(f"Values: {format_state(values)}")
    except KeyboardInterrupt:
        print("\nStopping listener.")


if __name__ == "__main__":
    main()

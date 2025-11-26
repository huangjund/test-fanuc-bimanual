"""UDP listener for Fanuc LR Mate 200iD control box state packets.

This script binds to the compute's network interface and decodes packets that
contain a leading ASCII "F" byte followed by 36 little-endian doubles.
"""
import argparse
import socket
import struct
import sys
from typing import Iterable, Tuple

HEADER_FORMAT = "<c36d"
EXPECTED_SIZE = struct.calcsize(HEADER_FORMAT)


def parse_state_packet(data: bytes) -> Tuple[bytes, Tuple[float, ...]]:
    """Parse a state packet from the control box.

    The expected layout is:
    - 1 byte ASCII character (should be b"F")
    - 36 double-precision floating point values (little-endian)

    Args:
        data: Raw bytes received from the control box.

    Returns:
        A tuple with the leading byte and a tuple of 36 decoded floats.

    Raises:
        ValueError: If the packet size does not match the expected layout or if
            the header byte is unexpected.
    """
    if len(data) != EXPECTED_SIZE:
        raise ValueError(
            f"Unexpected packet size: got {len(data)}, expected {EXPECTED_SIZE}."
        )

    header, *values = struct.unpack(HEADER_FORMAT, data)
    if header != b"F":
        raise ValueError(
            f"Unexpected header byte: {header!r}, expected b'F'."
        )

    return header, tuple(values)


def receive_states(bind_ip: str, bind_port: int) -> Iterable[Tuple[bytes, Tuple[float, ...]]]:
    """Yield parsed state packets received over UDP."""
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
            try:
                yield parse_state_packet(data)
            except ValueError as exc:
                print(f"Discarding packet from {addr}: {exc}", file=sys.stderr)
                continue


def format_state(values: Tuple[float, ...]) -> str:
    return ", ".join(f"{v:.6f}" for v in values)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Listen for Fanuc control box state packets (header 'F' + 36 little-"
            "endian doubles)."
        )
    )
    parser.add_argument(
        "--ip",
        default="192.168.1.234",
        help="IP address to bind (compute's IP).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=15000,
        help="UDP port to bind for receiving state packets.",
    )

    args = parser.parse_args()

    try:
        for header, values in receive_states(args.ip, args.port):
            print(f"Header: {header.decode(errors='ignore')}, Values: {format_state(values)}")
    except KeyboardInterrupt:
        print("\nStopping listener.")


if __name__ == "__main__":
    main()

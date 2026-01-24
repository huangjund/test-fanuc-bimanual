import argparse
import json
import socket
import time
from typing import Any, Iterable, Optional


def _extract_points(payload: Any) -> Optional[list[list[float]]]:
    if isinstance(payload, list):
        if all(isinstance(item, (list, tuple)) and len(item) == 3 for item in payload):
            return [[float(v) for v in item] for item in payload]
        return None

    if not isinstance(payload, dict):
        return None

    for key in ("points", "landmarks", "joints"):
        points = payload.get(key)
        if isinstance(points, list):
            if all(isinstance(item, (list, tuple)) and len(item) == 3 for item in points):
                return [[float(v) for v in item] for item in points]

    for key in ("hand", "hands"):
        hand_payload = payload.get(key)
        if isinstance(hand_payload, dict):
            return _extract_points(hand_payload)
        if isinstance(hand_payload, list) and hand_payload:
            return _extract_points(hand_payload[0])

    return None


def _normalize_message(raw_bytes: bytes, source: tuple[str, int]) -> Optional[bytes]:
    try:
        decoded = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None

    points = _extract_points(decoded)
    if points is None:
        return None

    normalized = {
        "timestamp": time.time(),
        "points": points,
        "source": {"ip": source[0], "port": source[1]},
    }
    return json.dumps(normalized).encode("utf-8")


def relay(args: argparse.Namespace) -> None:
    listen_addr = (args.listen_ip, args.listen_port)
    forward_addr = (args.forward_ip, args.forward_port)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver, socket.socket(
        socket.AF_INET, socket.SOCK_DGRAM
    ) as sender:
        receiver.bind(listen_addr)
        receiver.settimeout(0.5)
        print(f"[relay] Listening on {listen_addr[0]}:{listen_addr[1]}")
        print(f"[relay] Forwarding to {forward_addr[0]}:{forward_addr[1]}")
        print("[relay] Waiting for Manus Core packets... (Ctrl+C to stop)")

        while True:
            try:
                data, addr = receiver.recvfrom(args.max_packet_size)
            except socket.timeout:
                continue

            payload = data
            if args.expect_json:
                normalized = _normalize_message(data, addr)
                if normalized is None:
                    if args.drop_unparsed:
                        print("[relay] Skipping packet (unable to parse JSON points)")
                        continue
                else:
                    payload = normalized

            sender.sendto(payload, forward_addr)
            if args.log_packets:
                print(f"[relay] forwarded {len(payload)} bytes from {addr[0]}:{addr[1]}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Receive Manus Core UDP packets and forward them to another UDP target. "
            "Optionally normalize JSON packets into a {points:[...]} payload for plotting."
        )
    )
    parser.add_argument("--listen-ip", default="0.0.0.0", help="IP to bind for incoming data")
    parser.add_argument("--listen-port", type=int, default=27015, help="Port to receive Manus Core data")
    parser.add_argument("--forward-ip", default="127.0.0.1", help="IP to forward packets to")
    parser.add_argument("--forward-port", type=int, default=27016, help="Port to forward packets to")
    parser.add_argument(
        "--expect-json",
        action="store_true",
        help="Parse incoming payload as JSON and normalize to {points:[...]} before forwarding",
    )
    parser.add_argument(
        "--drop-unparsed",
        action="store_true",
        help="Drop packets that cannot be parsed when --expect-json is set",
    )
    parser.add_argument(
        "--log-packets",
        action="store_true",
        help="Log each forwarded packet",
    )
    parser.add_argument(
        "--max-packet-size",
        type=int,
        default=8192,
        help="Maximum UDP packet size to receive",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    relay(args)


if __name__ == "__main__":
    main()

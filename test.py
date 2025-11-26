import argparse
import socket
import time


def listen_on_port(port: int, timeout: float, robot_ip: str | None) -> bool:
    """
    Bind to a single UDP port and wait briefly for any packet.
    Returns True if any packet (optionally from robot_ip) is received.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        try:
            # Listen on all interfaces on this port
            sock.bind(("", port))
        except OSError as exc:
            # Port already in use or other bind error
            print(f"[SKIP] Port {port} bind failed: {exc}")
            return False

        try:
            data, addr = sock.recvfrom(4096)
        except socket.timeout:
            # Nothing arrived during timeout
            return False
        except OSError as exc:
            print(f"[ERROR] Port {port} recv error: {exc}")
            return False

        src_ip, src_port = addr
        if robot_ip is not None and src_ip != robot_ip:
            # Packet from someone else; ignore
            print(f"[INFO] Port {port} got packet from {src_ip}, "
                  f"expected {robot_ip}, ignoring.")
            return False

        # We got data (from the robot, if robot_ip set)
        preview = data[:32]
        print(
            f"[HIT] Port {port} received {len(data)} bytes "
            f"from {src_ip}:{src_port}  data={preview!r}"
        )
        return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Sweep a range of UDP ports and report which ones receive data. "
            "Useful to discover which port a robot/controller is sending to."
        )
    )
    parser.add_argument(
        "--start",
        type=int,
        default=1000,
        help="Start of UDP port range (default: 1000)",
    )
    parser.add_argument(
        "--end",
        type=int,
        default=10000,
        help="End of UDP port range (inclusive, default: 10000)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=0.05,
        help="Listen time per port in seconds (default: 0.05)",
    )
    parser.add_argument(
        "--robot-ip",
        default="192.168.1.100",
        help="Expected source IP (robot). Use '' to accept any (default: 192.168.1.100)",
    )

    args = parser.parse_args()
    robot_ip = args.robot_ip.strip() or None

    total_ports = args.end - args.start + 1
    print(
        f"Sweeping UDP ports {args.start}-{args.end} "
        f"(~{total_ports * args.timeout:.1f}s worst case)..."
    )
    print(f"Filtering by robot IP: {robot_ip or 'ANY'}")
    print("Make sure the robot is continuously sending UDP while this runs.\n")

    t0 = time.time()
    hits = 0

    for port in range(args.start, args.end + 1):
        if listen_on_port(port, args.timeout, robot_ip):
            hits += 1
            # Optional: break after first hit if you only care about one port
            # break

    elapsed = time.time() - t0
    print(
        f"\nDone. Scanned {total_ports} ports in {elapsed:.2f}s. "
        f"Ports with data: {hits}"
    )


if __name__ == "__main__":
    main()

import argparse
import json
import socket
from typing import Iterable, Optional

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation

HAND_CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (0, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (0, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
]


def parse_points(payload: bytes) -> Optional[np.ndarray]:
    try:
        decoded = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None

    if not isinstance(decoded, dict):
        return None

    points = decoded.get("points")
    if not isinstance(points, list) or len(points) < 5:
        return None

    try:
        array = np.array(points, dtype=float)
    except (TypeError, ValueError):
        return None

    if array.ndim != 2 or array.shape[1] != 3:
        return None

    return array


def update_plot(
    frame: int,
    sock: socket.socket,
    points_holder: dict[str, np.ndarray],
    scatter: plt.Artist,
    lines: list[plt.Line2D],
    args: argparse.Namespace,
) -> list[plt.Artist]:
    while True:
        try:
            data, _addr = sock.recvfrom(args.max_packet_size)
        except socket.timeout:
            break

        points = parse_points(data)
        if points is None:
            continue

        if args.scale != 1.0:
            points = points * args.scale
        if args.mirror_x:
            points[:, 0] = -points[:, 0]

        points_holder["points"] = points

    points = points_holder.get("points")
    if points is None:
        return []

    scatter._offsets3d = (points[:, 0], points[:, 1], points[:, 2])

    for line, (start, end) in zip(lines, HAND_CONNECTIONS):
        segment = points[[start, end], :]
        line.set_data(segment[:, 0], segment[:, 1])
        line.set_3d_properties(segment[:, 2])

    return [scatter, *lines]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot a real-time 3D hand skeleton from UDP JSON packets."
    )
    parser.add_argument("--listen-ip", default="0.0.0.0", help="IP to bind for incoming UDP")
    parser.add_argument("--listen-port", type=int, default=27016, help="Port to bind for incoming UDP")
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Scale factor applied to incoming points (useful for mm->m conversion)",
    )
    parser.add_argument(
        "--mirror-x",
        action="store_true",
        help="Mirror the X axis (useful when the hand appears flipped)",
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
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.listen_ip, args.listen_port))
    sock.settimeout(0.01)

    fig = plt.figure(figsize=(6, 6))
    ax = fig.add_subplot(111, projection="3d")
    ax.set_title("Manus Hand Stream")
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z")

    points_holder: dict[str, np.ndarray] = {"points": np.zeros((21, 3), dtype=float)}

    scatter = ax.scatter(
        points_holder["points"][:, 0],
        points_holder["points"][:, 1],
        points_holder["points"][:, 2],
        c="tab:blue",
        s=20,
    )

    lines = []
    for start, end in HAND_CONNECTIONS:
        segment = points_holder["points"][[start, end], :]
        line, = ax.plot(segment[:, 0], segment[:, 1], segment[:, 2], c="tab:orange")
        lines.append(line)

    ax.set_xlim(-0.2, 0.2)
    ax.set_ylim(-0.2, 0.2)
    ax.set_zlim(-0.2, 0.2)

    animation = FuncAnimation(
        fig,
        update_plot,
        fargs=(sock, points_holder, scatter, lines, args),
        interval=16,
        blit=False,
    )

    print(
        f"[plotter] Listening on {args.listen_ip}:{args.listen_port} for JSON packets..."
    )
    plt.show()


if __name__ == "__main__":
    main()

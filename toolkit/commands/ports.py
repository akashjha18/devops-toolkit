"""List local listening TCP and UDP sockets."""

import socket

import psutil


def _proto_label(sock_type):
    if sock_type == socket.SOCK_STREAM:
        return "tcp"
    if sock_type == socket.SOCK_DGRAM:
        return "udp"
    return "other"


def configure(parser):
    parser.add_argument("--proto", choices=("any", "tcp", "udp"), default="any",
                        help="filter by socket protocol (default: any)")
    parser.add_argument("--port", type=int, default=None,
                        help="filter to a single local port (1..65535)")


def run(args):
    if args.port is not None and not 1 <= args.port <= 65535:
        raise ValueError("port must be in 1..65535")

    kind = "inet" if args.proto == "any" else args.proto
    try:
        connections = psutil.net_connections(kind=kind)
    except psutil.AccessDenied as exc:
        raise RuntimeError("insufficient permissions to inspect network sockets") from exc

    seen = set()
    listeners = []
    for conn in connections:
        proto = _proto_label(conn.type)
        if proto == "tcp" and conn.status != psutil.CONN_LISTEN:
            continue
        if not conn.laddr:
            continue
        address, port = conn.laddr.ip, conn.laddr.port
        if args.port is not None and port != args.port:
            continue
        key = (proto, port, address)
        if key in seen:
            continue
        seen.add(key)
        listeners.append({
            "proto": proto,
            "address": address,
            "port": port,
            "pid": conn.pid,
        })

    listeners.sort(key=lambda item: (item["proto"], item["port"], item["address"]))
    return {
        "proto": args.proto,
        "count": len(listeners),
        "listeners": listeners,
        "ok": True if args.port is None else bool(listeners),
    }

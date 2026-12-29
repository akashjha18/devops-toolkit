"""Report local network interface status, MTU, and IP addresses."""

import socket

import psutil


def configure(parser):
    parser.add_argument("--include-loopback", action="store_true",
                        help="include loopback addresses in output")
    parser.add_argument("--up-only", action="store_true",
                        help="include only interfaces currently marked up")


def run(args):
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    interfaces = []

    for name in sorted(addrs):
        stat = stats.get(name)
        is_up = bool(stat.isup) if stat else False
        if args.up_only and not is_up:
            continue

        ipv4, ipv6 = [], []
        for entry in addrs[name]:
            if entry.family == socket.AF_INET:
                if not args.include_loopback and entry.address.startswith("127."):
                    continue
                ipv4.append(entry.address)
            elif entry.family == socket.AF_INET6:
                addr = entry.address.split("%", 1)[0]
                if not args.include_loopback and addr == "::1":
                    continue
                ipv6.append(addr)

        if not args.include_loopback and not ipv4 and not ipv6 and name.lower().startswith(("lo", "loopback")):
            continue

        interfaces.append({
            "name": name,
            "is_up": is_up,
            "mtu": stat.mtu if stat else None,
            "speed_mbps": stat.speed if stat else None,
            "ipv4": sorted(set(ipv4)),
            "ipv6": sorted(set(ipv6)),
        })

    return {
        "count": len(interfaces),
        "interfaces": interfaces,
        "ok": True,
    }

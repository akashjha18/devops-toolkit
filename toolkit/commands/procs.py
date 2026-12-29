"""Report top host processes by CPU or memory without exposing command lines."""

import psutil


def configure(parser):
    parser.add_argument("--sort", choices=("cpu", "memory"), default="cpu",
                        help="sort descending by cpu or memory percent (default: cpu)")
    parser.add_argument("--limit", type=int, default=10,
                        help="maximum processes to return, 1..50 (default: 10)")
    parser.add_argument("--name", default=None,
                        help="optional case-insensitive process name substring filter")


def run(args):
    if not 1 <= args.limit <= 50:
        raise ValueError("--limit must be between 1 and 50")

    needle = args.name.strip().lower() if args.name else None
    rows = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = proc.info
            name = info.get("name") or ""
            if needle and needle not in name.lower():
                continue
            rows.append({
                "pid": info["pid"],
                "name": name,
                "cpu_percent": round(float(info.get("cpu_percent") or 0.0), 2),
                "memory_percent": round(float(info.get("memory_percent") or 0.0), 2),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    key_name = "cpu_percent" if args.sort == "cpu" else "memory_percent"
    rows.sort(key=lambda item: (-item[key_name], item["pid"]))
    selected = rows[:args.limit]
    return {
        "sort": args.sort,
        "count": len(selected),
        "total_matched": len(rows),
        "processes": selected,
        "ok": True,
    }

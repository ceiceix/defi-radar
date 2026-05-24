#!/usr/bin/env python3
"""
defi-radar — Crypto BD Ecosystem Intelligence Tool
Real-time DeFi protocol analysis for BD decision-making.
Data: DefiLlama API (no API key required)
"""

import sys
import requests
from datetime import datetime

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    console = Console()
    RICH = True
except ImportError:
    console = None
    RICH = False

LLAMA = "https://api.llama.fi"

CHAINS = {
    "arbitrum": "Arbitrum",
    "base": "Base",
    "optimism": "Optimism",
    "ethereum": "Ethereum",
    "polygon": "Polygon",
    "solana": "Solana",
    "zksync": "zkSync Era",
    "scroll": "Scroll",
    "linea": "Linea",
    "berachain": "Berachain",
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def fetch(url: str):
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"API error: {e}")
        sys.exit(1)


def fmt_tvl(n: float) -> str:
    if n >= 1e9:
        return f"${n/1e9:.2f}B"
    if n >= 1e6:
        return f"${n/1e6:.1f}M"
    return f"${n/1e3:.0f}K"


def fmt_pct(v) -> str:
    if v is None:
        return "N/A"
    sign = "+" if v > 0 else ""
    return f"{sign}{v:.1f}%"


def pct_style(v) -> str:
    """Rich color tag based on positive/negative value."""
    if v is None:
        return "dim"
    return "green" if v > 0 else "red"


def get_chain_protocols(chain_display: str) -> list[dict]:
    """Fetch all protocols on a chain, sorted by chain TVL descending."""
    data = fetch(f"{LLAMA}/protocols")
    chain_lower = chain_display.lower()
    out = []
    for p in data:
        chains_lower = [c.lower() for c in (p.get("chains") or [])]
        if chain_lower in chains_lower:
            chain_tvl = (p.get("chainTvls") or {}).get(chain_display, 0) or 0
            out.append({
                "name": p.get("name", ""),
                "slug": p.get("slug", ""),
                "category": p.get("category") or "—",
                "tvl": chain_tvl,
                "tvl_total": p.get("tvl") or 0,
                "change_1d": p.get("change_1d"),
                "change_7d": p.get("change_7d"),
                "change_1m": p.get("change_1m"),
                "chains": p.get("chains") or [],
            })
    return sorted(out, key=lambda x: x["tvl"], reverse=True)


def resolve_chain(arg: str) -> str:
    return CHAINS.get(arg.lower(), arg.capitalize())


# ── Commands ─────────────────────────────────────────────────────────────────

def cmd_scan(chain_arg: str, top: int = 20) -> None:
    """List top protocols on a chain with TVL and growth metrics."""
    chain = resolve_chain(chain_arg)
    print(f"\nFetching {chain} data...\n")
    protocols = get_chain_protocols(chain)[:top]

    if not protocols:
        print(f"No protocols found for: {chain}")
        return

    if RICH:
        t = Table(
            title=f"{chain} — Top {len(protocols)} Protocols",
            box=box.ROUNDED, show_lines=False,
        )
        t.add_column("#", style="dim", width=3)
        t.add_column("Protocol", style="bold cyan", min_width=20)
        t.add_column("Category", style="dim", width=16)
        t.add_column("TVL (chain)", justify="right", style="green", width=12)
        t.add_column("1D", justify="right", width=8)
        t.add_column("7D", justify="right", width=8)
        t.add_column("1M", justify="right", width=8)
        for i, p in enumerate(protocols, 1):
            t.add_row(
                str(i), p["name"], p["category"], fmt_tvl(p["tvl"]),
                f"[{pct_style(p['change_1d'])}]{fmt_pct(p['change_1d'])}[/]",
                f"[{pct_style(p['change_7d'])}]{fmt_pct(p['change_7d'])}[/]",
                f"[{pct_style(p['change_1m'])}]{fmt_pct(p['change_1m'])}[/]",
            )
        console.print(t)
    else:
        print(f"{'#':<3} {'Protocol':<22} {'Category':<16} {'TVL':>12} {'1D':>8} {'7D':>8} {'1M':>8}")
        print("─" * 80)
        for i, p in enumerate(protocols, 1):
            print(f"{i:<3} {p['name']:<22} {p['category']:<16} "
                  f"{fmt_tvl(p['tvl']):>12} {fmt_pct(p['change_1d']):>8} "
                  f"{fmt_pct(p['change_7d']):>8} {fmt_pct(p['change_1m']):>8}")

    total = sum(p["tvl"] for p in protocols)
    print(f"\nTotal TVL (top {len(protocols)}): {fmt_tvl(total)}")
    print(f"Source: DefiLlama  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")


def cmd_targets(chain_arg: str, top: int = 15) -> None:
    """Score protocols as BD targets: TVL weight + growth momentum."""
    chain = resolve_chain(chain_arg)
    print(f"\nScoring BD targets on {chain}...\n")

    protocols = get_chain_protocols(chain)
    candidates = [p for p in protocols if p["tvl"] > 500_000 and p["change_7d"] is not None]

    if not candidates:
        print("Not enough data to score targets.")
        return

    max_tvl = candidates[0]["tvl"]
    for p in candidates:
        tvl_score = (p["tvl"] / max_tvl) * 60
        growth_score = min(40, max(0, p["change_7d"] * 1.5))
        p["score"] = round(tvl_score + growth_score, 1)

    targets = sorted(candidates, key=lambda x: x["score"], reverse=True)[:top]

    if RICH:
        t = Table(
            title=f"{chain} — BD Target Scoring  [dim](TVL 60% + Growth 40%)[/]",
            box=box.ROUNDED,
        )
        t.add_column("Score", justify="center", style="bold yellow", width=7)
        t.add_column("Protocol", style="bold cyan", min_width=20)
        t.add_column("Category", style="dim", width=16)
        t.add_column("TVL", justify="right", style="green", width=12)
        t.add_column("7D Growth", justify="right", width=10)
        t.add_column("Signal", style="dim")
        for p in targets:
            signals = []
            if p["tvl"] > 50_000_000:
                signals.append("large TVL")
            if p["change_7d"] > 15:
                signals.append("rapid growth")
            elif p["change_7d"] > 5:
                signals.append("positive momentum")
            t.add_row(
                str(p["score"]), p["name"], p["category"], fmt_tvl(p["tvl"]),
                f"[{pct_style(p['change_7d'])}]{fmt_pct(p['change_7d'])}[/]",
                ", ".join(signals) or "stable",
            )
        console.print(t)
        console.print(Panel(
            "Score = TVL dominance (60%) + 7-day growth momentum (40%)\n"
            "Use this list to prioritize BD outreach — higher score = stronger case.",
            style="dim", title="Scoring note",
        ))
    else:
        print(f"{'Score':<7} {'Protocol':<22} {'Category':<16} {'TVL':>12} {'7D':>8}")
        print("─" * 68)
        for p in targets:
            print(f"{p['score']:<7} {p['name']:<22} {p['category']:<16} "
                  f"{fmt_tvl(p['tvl']):>12} {fmt_pct(p['change_7d']):>8}")
    print()


def cmd_compare(slug1: str, slug2: str) -> None:
    """Side-by-side protocol comparison for BD evaluation."""
    print(f"\nFetching protocol data...\n")
    all_protocols = fetch(f"{LLAMA}/protocols")
    slug_map = {p.get("slug", ""): p for p in all_protocols}

    d1 = slug_map.get(slug1)
    d2 = slug_map.get(slug2)

    def suggest(slug: str) -> str:
        matches = [p.get("slug") for p in all_protocols if slug in (p.get("slug") or "")]
        return f"  Did you mean: {', '.join(matches[:5])}" if matches else ""

    if not d1:
        print(f"Protocol not found: '{slug1}'{suggest(slug1)}")
        return
    if not d2:
        print(f"Protocol not found: '{slug2}'{suggest(slug2)}")
        return

    rows = [
        ("Name",       d1.get("name", slug1),              d2.get("name", slug2)),
        ("Category",   d1.get("category") or "—",           d2.get("category") or "—"),
        ("Total TVL",  fmt_tvl(d1.get("tvl") or 0),        fmt_tvl(d2.get("tvl") or 0)),
        ("1D Change",  fmt_pct(d1.get("change_1d")),        fmt_pct(d2.get("change_1d"))),
        ("7D Change",  fmt_pct(d1.get("change_7d")),        fmt_pct(d2.get("change_7d"))),
        ("1M Change",  fmt_pct(d1.get("change_1m")),        fmt_pct(d2.get("change_1m"))),
        ("# Chains",   len(d1.get("chains") or []),         len(d2.get("chains") or [])),
        ("Chains",
            ", ".join((d1.get("chains") or [])[:5]),
            ", ".join((d2.get("chains") or [])[:5])),
    ]

    n1 = d1.get("name", slug1)
    n2 = d2.get("name", slug2)

    if RICH:
        t = Table(title=f"{n1}  vs  {n2}", box=box.ROUNDED)
        t.add_column("Metric", style="dim", min_width=12)
        t.add_column(n1, style="bold cyan", min_width=18)
        t.add_column(n2, style="bold magenta", min_width=18)
        for label, v1, v2 in rows:
            t.add_row(label, str(v1), str(v2))
        console.print(t)
    else:
        print(f"{'Metric':<14} {n1:<22} {n2:<22}")
        print("─" * 58)
        for label, v1, v2 in rows:
            print(f"{label:<14} {str(v1):<22} {str(v2):<22}")
    print()


def cmd_report(chain_arg: str) -> None:
    """Generate a BD-ready ecosystem summary report."""
    chain = resolve_chain(chain_arg)
    print(f"\nGenerating {chain} ecosystem report...\n")

    protocols = get_chain_protocols(chain)
    if not protocols:
        print(f"No data for: {chain}")
        return

    total_tvl = sum(p["tvl"] for p in protocols)
    top10 = protocols[:10]

    cats: dict[str, float] = {}
    for p in protocols:
        cats[p["category"]] = cats.get(p["category"], 0) + p["tvl"]
    top_cats = sorted(cats.items(), key=lambda x: x[1], reverse=True)[:5]

    with_growth = [p for p in protocols if p["change_7d"] is not None and p["tvl"] > 1_000_000]
    growth_leaders = sorted(with_growth, key=lambda x: x["change_7d"], reverse=True)[:5]

    date_str = datetime.now().strftime("%Y-%m-%d")

    if RICH:
        console.print(Panel(
            f"[bold]{chain} Ecosystem — BD Report[/]\n"
            f"Date: {date_str}  |  Source: DefiLlama",
            style="bold blue",
        ))

        ov = Table(title="Overview", box=box.SIMPLE)
        ov.add_column("Metric", style="dim")
        ov.add_column("Value", style="bold")
        ov.add_row("Total Ecosystem TVL", fmt_tvl(total_tvl))
        ov.add_row("Active Protocols", str(len(protocols)))
        console.print(ov)

        tp = Table(title="Top 10 by TVL", box=box.SIMPLE)
        tp.add_column("#", width=3)
        tp.add_column("Protocol", style="cyan")
        tp.add_column("Category", style="dim")
        tp.add_column("TVL", justify="right", style="green")
        tp.add_column("7D", justify="right")
        for i, p in enumerate(top10, 1):
            c7 = p["change_7d"]
            tp.add_row(str(i), p["name"], p["category"], fmt_tvl(p["tvl"]),
                       f"[{pct_style(c7)}]{fmt_pct(c7)}[/]")
        console.print(tp)

        gl = Table(title="7D Growth Leaders  (BD Opportunity Signal)", box=box.SIMPLE)
        gl.add_column("Protocol", style="cyan")
        gl.add_column("Category", style="dim")
        gl.add_column("TVL", justify="right", style="green")
        gl.add_column("7D Growth", justify="right", style="bold green")
        for p in growth_leaders:
            gl.add_row(p["name"], p["category"], fmt_tvl(p["tvl"]), fmt_pct(p["change_7d"]))
        console.print(gl)

        ct = Table(title="TVL by Category", box=box.SIMPLE)
        ct.add_column("Category", style="dim")
        ct.add_column("TVL", justify="right", style="green")
        ct.add_column("Share", justify="right")
        for cat, tvl in top_cats:
            ct.add_row(cat, fmt_tvl(tvl), f"{tvl/total_tvl*100:.1f}%")
        console.print(ct)

    else:
        print(f"=== {chain} Ecosystem BD Report | {date_str} ===")
        print(f"Total TVL: {fmt_tvl(total_tvl)}  |  Protocols: {len(protocols)}\n")
        print("TOP 10 BY TVL")
        for i, p in enumerate(top10, 1):
            print(f"  {i:2}. {p['name']:<22} {fmt_tvl(p['tvl']):>10}  7D: {fmt_pct(p['change_7d'])}")
        print("\nGROWTH LEADERS (7D)")
        for p in growth_leaders:
            print(f"  {p['name']:<24} {fmt_pct(p['change_7d']):>8}  TVL: {fmt_tvl(p['tvl'])}")
        print("\nTVL BY CATEGORY")
        for cat, tvl in top_cats:
            print(f"  {cat:<20} {fmt_tvl(tvl):>10}  {tvl/total_tvl*100:.1f}%")
    print()


# ── Entry point ───────────────────────────────────────────────────────────────

HELP = """defi-radar — Crypto BD Ecosystem Intelligence
=============================================
Commands:
  scan <chain>               Top protocols by TVL + growth metrics
  targets <chain>            BD target scoring (TVL × growth momentum)
  compare <slug1> <slug2>    Side-by-side protocol comparison
  report <chain>             Full ecosystem BD report

Supported chains:
  arbitrum, base, optimism, ethereum, polygon, solana, zksync, scroll, linea, berachain

Examples:
  python defi_radar.py scan arbitrum
  python defi_radar.py targets base
  python defi_radar.py compare uniswap curve
  python defi_radar.py report arbitrum

Data: DefiLlama (real-time, no API key required)
"""


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(HELP)
        return

    cmd = args[0].lower()

    if cmd == "scan":
        cmd_scan(args[1] if len(args) > 1 else "arbitrum")
    elif cmd == "targets":
        cmd_targets(args[1] if len(args) > 1 else "arbitrum")
    elif cmd == "compare":
        if len(args) < 3:
            print("Usage: python defi_radar.py compare <slug1> <slug2>")
            print("Example: python defi_radar.py compare uniswap aave")
        else:
            cmd_compare(args[1], args[2])
    elif cmd == "report":
        cmd_report(args[1] if len(args) > 1 else "arbitrum")
    else:
        print(f"Unknown command: '{cmd}'\n")
        print(HELP)


if __name__ == "__main__":
    main()

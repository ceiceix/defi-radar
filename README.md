# defi-radar

I got tired of jumping between DefiLlama tabs every time I wanted to answer "what's actually growing on Arbitrum right now." So I built this.

It's a CLI that pulls live DeFi protocol data and formats it the way I think about BD — not just TVL rankings, but which protocols are gaining momentum and which ones make sense to actually talk to.

No API key needed. Data is from DefiLlama.

---

## Install

```bash
pip install requests rich
```

---

## Usage

**Scan a chain's ecosystem**
```bash
python defi_radar.py scan arbitrum
python defi_radar.py scan base
```
Shows top protocols by TVL with 1D/7D/1M change. Good for a quick read of what's happening.

**BD target scoring**
```bash
python defi_radar.py targets arbitrum
```
Scores protocols by TVL weight (60%) + 7-day growth (40%). The idea is: you want protocols that are big enough to matter and growing fast enough to be motivated. Not a perfect formula, but it's better than vibes.

**Compare two protocols**
```bash
python defi_radar.py compare uniswap-v3 aave-v3
```
Side by side. Useful when you're trying to decide which integration to pitch first, or just want context before a call.

Slugs come from DefiLlama — if you get "not found", the tool will suggest close matches.

**Full ecosystem report**
```bash
python defi_radar.py report arbitrum
python defi_radar.py report base
```
Overview + top 10 + growth leaders + TVL by category. I use this for weekly ecosystem reviews.

---

## Supported chains

`arbitrum` `base` `optimism` `ethereum` `polygon` `solana` `zksync` `scroll` `linea` `berachain`

---

## Notes

- TVL data updates every few hours on DefiLlama's end, so don't expect second-by-second accuracy
- The BD scoring is opinionated — it weights growth heavily, so small protocols with a spike will sometimes rank above large stable ones. Adjust to taste.
- `compare` uses the full protocols list, so it's a bit slow on first load

---

## Why

I'm interested in how ecosystems grow and which protocols drive that growth. This is the tool I wanted to have before calls with protocol teams.

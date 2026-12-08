from __future__ import annotations


def scale_buckets(buckets: dict[str, int], target: int, fallback: str) -> dict[str, int]:
    total = sum(buckets.values())
    if total == 0:
        scaled = dict.fromkeys(buckets, 0)
        scaled[fallback] = target
        return scaled
    scaled = {name: value * target // total for name, value in buckets.items()}
    remainders = {name: value * target % total for name, value in buckets.items()}
    missing = target - sum(scaled.values())
    for name in sorted(remainders, key=lambda key: remainders[key], reverse=True)[:missing]:
        scaled[name] += 1
    return scaled
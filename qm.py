"""Small standard-library Quine-McCluskey reference for N-variable functions."""
from itertools import combinations


def covers(pi, m):
    value, mask = pi
    return ((m ^ value) & ~mask) == 0


def qm(minterms, nvars):
    """Return sorted unique prime implicants as (value, mask) tuples."""
    limit = 1 << nvars
    current = {(int(m), 0) for m in minterms}
    if any(m < 0 or m >= limit for m, _ in current):
        raise ValueError("minterm outside variable range")
    primes = set()
    while current:
        used, following = set(), set()
        for left, right in combinations(sorted(current), 2):
            v1, m1 = left
            v2, m2 = right
            # QM terms may combine only when their don't-care positions agree.
            if m1 != m2:
                continue
            diff = (v1 ^ v2) & ~m1
            if diff and (diff & (diff - 1)) == 0:
                used.update((left, right))
                following.add((v1 & ~diff, m1 | diff))
        primes.update(current - used)
        current = following
    return sorted(primes)


def minimal_cover(primes, minterms):
    """Choose essentials, then greedily maximize newly covered minterms."""
    mins = sorted(set(minterms))
    if not mins:
        return []
    primes = sorted(set(primes))
    selected = set()
    for m in mins:
        owners = [i for i, pi in enumerate(primes) if covers(pi, m)]
        if len(owners) == 1:
            selected.add(owners[0])
    covered = {m for i in selected for m in mins if covers(primes[i], m)}
    while len(covered) < len(mins):
        choices = [(sum(covers(pi, m) and m not in covered for m in mins), i)
                   for i, pi in enumerate(primes) if i not in selected]
        gain, best = max(choices, default=(0, -1))
        if gain == 0:
            raise ValueError("prime implicants do not cover the requested minterms")
        selected.add(best)
        covered.update(m for m in mins if covers(primes[best], m))
    return [primes[i] for i in sorted(selected)]


def solve(minterms, nvars):
    primes = qm(minterms, nvars)
    return primes, minimal_cover(primes, minterms)


if __name__ == "__main__":
    from sop import sop_string
    mins = [0, 1, 2, 4, 5]
    primes, cover = solve(mins, 3)
    print("minterms:", mins)
    print("primes:", primes)
    print("cover:", cover)
    print("SOP:", sop_string(cover))

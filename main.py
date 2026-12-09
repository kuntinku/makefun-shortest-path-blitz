"""Fast exact shortest-path solver (Python 3.13, stdlib only).

Reads the single case file in /input, writes answers to /output/<id>.out.
(For local runs: MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR override the two
directories, or pass input/output paths as argv[1]/argv[2].)

Task: directed graph, N nodes, M edges (u v w, 0 <= w <= 10^12, parallel
edges and self-loops allowed, zero weights allowed), Q queries (s t).
Answer per query: the least total weight of a directed path from s to t,
or -1 if t is unreachable from s. s == t answers 0. Answers are exact
integers (path totals reach ~10^16, past float53), so all arithmetic is
on ints -- never floats.

Method: one Dijkstra (binary heap, heapq) per distinct source, grouped
queries, early stop once every target of that source is settled.
Duplicate (s, t) pairs are answered once. That is the reference's
algorithm; the speed comes from the constants:

  * one map(int, data.split()) parse of the whole file;
  * adjacency as a list of per-node lists of (v, w) tuples, built in a
    single pass;
  * the Dijkstra hot loop keeps heappop/heappush/dist/adj in locals and
    does a single `d != dist[u]` stale-entry test per pop;
  * dist is a fresh [INF]*N list per source (list multiplication is a
    memcpy, far cheaper than a versioned-array indirection per relax);
  * sources with no outgoing edge answer -1 (0 for s == t) with no heap;
  * the M == 0 case never builds a heap at all.

Bounds the hidden tests keep (per RULES.txt): N <= 25,000, M <= 60,000,
Q <= 50,000, and the reach (reachable nodes + outgoing edges, summed
over distinct sources) is at most 160,000, so the total heap work is
bounded by the reach, not by N*Q. Early stop matters most where a
source's targets settle long before its whole reach is explored.
"""

import os
import sys
from heapq import heappop, heappush

INF = 1 << 62  # above any possible path total: (N-1) * 10^12 < 2.5e16


def solve_data(data):
    nums = list(map(int, data.split()))
    N = nums[0]
    M = nums[1]
    Q = nums[2]

    ans = [-1] * Q

    # Group queries by source: source -> {target: [answer indices]}.
    by_src = {}
    p = 3 + 3 * M
    for i in range(Q):
        s = nums[p]
        t = nums[p + 1]
        p += 2
        if s == t:
            ans[i] = 0
            continue
        d = by_src.get(s)
        if d is None:
            by_src[s] = {t: [i]}
        else:
            lst = d.get(t)
            if lst is None:
                d[t] = [i]
            else:
                lst.append(i)

    if not by_src:
        return "\n".join(map(str, ans)) + "\n"

    if M == 0:
        # No edges: only s == t is reachable, already answered 0.
        return "\n".join(map(str, ans)) + "\n"

    # Adjacency: adj[u] = list of (v, w). The zip(it, it, it) triple
    # iteration is measurably faster than indexing nums in a loop.
    adj = [[] for _ in range(N)]
    it = iter(nums[3:3 + 3 * M])
    for u, v, w in zip(it, it, it):
        adj[u].append((v, w))

    for s, targets in by_src.items():
        out = adj[s]
        if not out:
            continue  # nothing reachable from s except s itself
        # A bytearray target test is cheaper than a dict hash per pop.
        is_target = bytearray(N)
        for t in targets:
            is_target[t] = 1
        dist = [INF] * N
        dist[s] = 0
        heap = [(0, s)]
        remaining = len(targets)
        push = heappush
        pop = heappop
        while heap:
            d, u = pop(heap)
            if d != dist[u]:
                continue
            if is_target[u]:
                for i in targets[u]:
                    ans[i] = d
                remaining -= 1
                if remaining == 0:
                    break
            du = d
            for v, w in adj[u]:
                nd = du + w
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd, v))

    return "\n".join(map(str, ans)) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        os.makedirs(out_dir, exist_ok=True)
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as f:
                data = f.read()
            text = solve_data(data)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
                f.write(text.encode())
        return
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            data = f.read()
        text = solve_data(data)
        if len(sys.argv) > 2:
            with open(sys.argv[2], "wb") as f:
                f.write(text.encode())
        else:
            sys.stdout.write(text)
        return
    data = sys.stdin.buffer.read()
    sys.stdout.write(solve_data(data))


if __name__ == "__main__":
    main()

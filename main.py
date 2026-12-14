import os
import sys

BIT = [1 << i for i in range(40)]
BL = int.bit_length


def greedy_clique_from(adjH, P, start):
    clique = BIT[start]
    P &= adjH[start]
    cnt = 1
    while P:
        v = -1
        vd = -1
        q = P
        while q:
            b = q & -q
            u = BL(b) - 1
            d = (adjH[u] & P).bit_count()
            if d > vd:
                vd = d
                v = u
            q ^= b
        clique |= BIT[v]
        cnt += 1
        P &= adjH[v]
    return cnt, clique


def improve_clique(adjH, P, clique):
    improved = True
    while improved:
        improved = False
        outside = P & ~clique
        q = outside
        while q and not improved:
            b = q & -q
            x = BL(b) - 1
            q ^= b
            nonnb = clique & ~adjH[x]
            if nonnb and (nonnb & (nonnb - 1)) == 0:
                rest = clique & ~nonnb
                cand = outside & adjH[x] & ~b
                qq = cand
                while qq:
                    bb = qq & -qq
                    z = BL(bb) - 1
                    qq ^= bb
                    if rest & ~adjH[z] == 0:
                        clique = rest | b | bb
                        improved = True
                        break
    return clique.bit_count(), clique


def strong_lb(adjH, P):
    degs = []
    q = P
    while q:
        b = q & -q
        u = BL(b) - 1
        degs.append(((adjH[u] & P).bit_count(), u))
        q ^= b
    degs.sort(reverse=True)
    best = 0
    best_clique = 0
    for _, s in degs[:6]:
        c, cl = greedy_clique_from(adjH, P, s)
        if c > best:
            best = c
            best_clique = cl
    c, cl = improve_clique(adjH, P, best_clique)
    return max(best, c)


def mcq(adjH, P):
    best = strong_lb(adjH, P)
    bufs = {}

    def expand(P, depth):
        nonlocal best
        while P:
            reduced = False
            q = P
            while q:
                b = q & -q
                v = BL(b) - 1
                miss = P & ~adjH[v] & ~b
                if not miss:
                    depth += 1
                    P ^= b
                    reduced = True
                    break
                if miss & (miss - 1) == 0:
                    depth += 1
                    P &= ~(b | miss)
                    reduced = True
                    break
                q ^= b
            if not reduced:
                break
        if not P:
            if depth > best:
                best = depth
            return
        buf = bufs.get(depth)
        if buf is None:
            buf = ([0] * 40, [0] * 40)
            bufs[depth] = buf
        verts, colors = buf
        nv = 0
        rest = P
        color = 0
        while rest:
            color += 1
            avail = rest
            while avail:
                b = avail & -avail
                v = BL(b) - 1
                verts[nv] = v
                colors[nv] = color
                nv += 1
                rest ^= b
                avail &= ~adjH[v] & ~b
        for i in range(nv - 1, -1, -1):
            if depth + colors[i] <= best:
                return
            v = verts[i]
            newP = P & adjH[v]
            if newP:
                expand(newP, depth + 1)
            elif depth + 1 > best:
                best = depth + 1
            P &= ~BIT[v]

    expand(P, 0)
    return best


def mis(adj, P):
    adjH = [0] * 40
    q = P
    while q:
        b = q & -q
        v = BL(b) - 1
        adjH[v] = P & ~adj[v] & ~b
        q ^= b
    return mcq(adjH, P)


def max_matching(adj, lefts, n):
    match_l = [-1] * n
    match_r = [-1] * n
    dist = [0] * n

    def bfs():
        queue = []
        for u in lefts:
            if match_l[u] < 0:
                dist[u] = 0
                queue.append(u)
            else:
                dist[u] = -1
        found = False
        for u in queue:
            du = dist[u] + 1
            nb = adj[u]
            while nb:
                b = nb & -nb
                w = BL(b) - 1
                nb ^= b
                mu = match_r[w]
                if mu < 0:
                    found = True
                elif dist[mu] < 0:
                    dist[mu] = du
                    queue.append(mu)
        return found

    def dfs(u):
        nb = adj[u]
        while nb:
            b = nb & -nb
            w = BL(b) - 1
            nb ^= b
            mu = match_r[w]
            if mu < 0 or (dist[mu] == dist[u] + 1 and dfs(mu)):
                match_l[u] = w
                match_r[w] = u
                return True
        dist[u] = -1
        return False

    matching = 0
    while bfs():
        for u in lefts:
            if match_l[u] < 0 and dfs(u):
                matching += 1
    return matching


def vertex_cover_size(n, adj):
    total = 0
    unseen = (1 << n) - 1
    color = [-1] * n
    while unseen:
        start = BL(unseen & -unseen) - 1
        comp = 0
        bipartite = True
        lefts = []
        stack = [start]
        color[start] = 0
        comp |= BIT[start]
        while stack:
            u = stack.pop()
            cu = color[u]
            if cu == 0:
                lefts.append(u)
            nb = adj[u]
            while nb:
                b = nb & -nb
                w = BL(b) - 1
                nb ^= b
                if color[w] < 0:
                    color[w] = cu ^ 1
                    comp |= b
                    stack.append(w)
                elif color[w] == cu:
                    bipartite = False
        unseen &= ~comp
        size = comp.bit_count()
        if size == 1:
            continue
        if bipartite:
            total += max_matching(adj, lefts, n)
        else:
            total += size - mis(adj, comp)
    return total


def read_input():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR")
    path = None
    for d in (in_dir, "/input"):
        if d and os.path.isdir(d):
            names = sorted(os.listdir(d))
            for nm in names:
                if nm.endswith(".in"):
                    path = os.path.join(d, nm)
                    break
            if path is None and names:
                path = os.path.join(d, names[0])
            if path is not None:
                break
    if path is not None:
        with open(path, "rb") as f:
            return f.read(), os.path.splitext(os.path.basename(path))[0]
    return sys.stdin.buffer.read(), None


def main():
    data, stem = read_input()
    nums = list(map(int, data.split()))
    out = []
    if nums:
        t = nums[0]
        i = 1
        B = BIT
        for _ in range(t):
            n = nums[i]
            m = nums[i + 1]
            i += 2
            adj = [0] * n
            for _ in range(m):
                u = nums[i]
                v = nums[i + 1]
                i += 2
                adj[u] |= B[v]
                adj[v] |= B[u]
            out.append(str(vertex_cover_size(n, adj)))
    text = "\n".join(out)
    if text:
        text += "\n"
    if stem is None:
        sys.stdout.write(text)
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, stem + ".out"), "w") as f:
            f.write(text)


main()

#!/usr/bin/env python3
"""Mini générateur de QR code, sans rien installer (octets, correction M, versions 1 à 6 : jusqu'à 106 caractères).
   QrMini.matrice("https://github.com/sica-sys") → liste de listes de booléens (True = carré noir)
   QrMini.svg("…", couleur="#000") → un <svg> prêt à coller dans une page web      Test : python3 QrMini.py"""
import sys

# version → (mots de code au total, octets de correction par bloc, nombre de blocs)
VERSIONS = {1: (26, 10, 1), 2: (44, 16, 1), 3: (70, 26, 1), 4: (100, 18, 2), 5: (134, 24, 2), 6: (172, 16, 4)}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}

EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x; LOG[_x] = _i; _x <<= 1
    if _x & 0x100: _x ^= 0x11D
for _i in range(255, 512): EXP[_i] = EXP[_i - 255]


def _mul(a, b): return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def _rs(data, n):
    """octets de correction Reed-Solomon (n octets) pour data"""
    g = [1]
    for i in range(n):
        ng = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            ng[j] ^= c; ng[j + 1] ^= _mul(c, EXP[i])
        g = ng
    r = [0] * n
    for b in data:
        f = b ^ r[0]; r = r[1:] + [0]
        for i in range(n): r[i] ^= _mul(g[i + 1], f)
    return r


def _choisir(n_octets):
    for v, (tot, ec, bl) in VERSIONS.items():
        if n_octets <= tot - ec * bl - 2: return v
    raise ValueError("texte trop long pour ce mini QR (106 caractères maximum)")


def _donnees(octets, v):
    tot, ec, bl = VERSIONS[v]; nd = tot - ec * bl
    bits = "0100" + format(len(octets), "08b") + "".join(format(b, "08b") for b in octets)
    bits += "0" * min(4, nd * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    cw = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    while len(cw) < nd: cw.append(pad[(len(cw) - len(bits) // 8) % 2])
    # blocs + entrelacement
    par = nd // bl; blocs = [cw[i * par:(i + 1) * par] for i in range(bl)]
    ecs = [_rs(b, ec) for b in blocs]
    out = []
    for i in range(par):
        for b in blocs: out.append(b[i])
    for i in range(ec):
        for e in ecs: out.append(e[i])
    return out


def _format_bits(mask):
    d = (0 << 3) | mask                       # niveau M = 00
    r = d << 10
    for i in range(14, 9, -1):
        if (r >> i) & 1: r ^= 0x537 << (i - 10)
    return ((d << 10) | r) ^ 0x5412


def _construire(octets, v, mask):
    n = 17 + 4 * v
    M = [[None] * n for _ in range(n)]; F = [[False] * n for _ in range(n)]

    def poser(x, y, val): M[y][x] = val; F[y][x] = True
    for (cx, cy) in ((0, 0), (n - 7, 0), (0, n - 7)):          # 3 repères carrés
        for dy in range(-1, 8):
            for dx in range(-1, 8):
                x, y = cx + dx, cy + dy
                if 0 <= x < n and 0 <= y < n:
                    on = 0 <= dx <= 6 and 0 <= dy <= 6 and (dx in (0, 6) or dy in (0, 6) or (2 <= dx <= 4 and 2 <= dy <= 4))
                    poser(x, y, on)
    for i in range(8, n - 8): poser(i, 6, i % 2 == 0); poser(6, i, i % 2 == 0)     # lignes de synchro
    pos = ALIGN[v]
    for cy in pos:
        for cx in pos:
            if F[cy][cx]: continue
            for dy in range(-2, 3):
                for dx in range(-2, 3): poser(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
    poser(8, n - 8, True)                                          # module sombre
    fb = _format_bits(mask)
    for i in range(15):                                            # informations de format (zones réservées)
        b = bool((fb >> i) & 1)
        a = (8, [0, 1, 2, 3, 4, 5, 7, 8][i]) if i < 8 else ([8, 7, 5, 4, 3, 2, 1, 0][i - 8], 8)
        poser(a[0], a[1], b)
        c = (n - 1 - i, 8) if i < 8 else (8, n - 15 + i)
        poser(c[0], c[1], b)
    poser(8, n - 8, True)
    bits = [(cw >> k) & 1 for cw in _donnees(octets, v) for k in range(7, -1, -1)]
    bits += [0] * (VERSIONS[v][0] * 8 - len(bits) + (7 if v >= 2 else 0))
    k = 0; x = n - 1; haut = True
    while x > 0:
        if x == 6: x -= 1
        for i in range(n):
            y = n - 1 - i if haut else i
            for dx in (0, 1):
                xx = x - dx
                if not F[y][xx]:
                    b = bits[k] if k < len(bits) else 0; k += 1
                    m = [(xx + y) % 2 == 0, y % 2 == 0, xx % 3 == 0, (xx + y) % 3 == 0, (y // 2 + xx // 3) % 2 == 0,
                         (xx * y) % 2 + (xx * y) % 3 == 0, ((xx * y) % 2 + (xx * y) % 3) % 2 == 0, ((xx + y) % 2 + (xx * y) % 3) % 2 == 0][mask]
                    M[y][xx] = bool(b) ^ m
        x -= 2; haut = not haut
    return M


def _penalite(M):
    n = len(M); p = 0
    for g in (M, [list(c) for c in zip(*M)]):
        for ligne in g:
            run = 1
            for i in range(1, n):
                if ligne[i] == ligne[i - 1]:
                    run += 1
                    if run == 5: p += 3
                    elif run > 5: p += 1
                else: run = 1
    for y in range(n - 1):
        for x in range(n - 1):
            if M[y][x] == M[y][x + 1] == M[y + 1][x] == M[y + 1][x + 1]: p += 3
    noir = sum(map(sum, M)) * 100 // (n * n)
    return p + abs(noir - 50) // 5 * 10


def matrice(texte):
    octets = texte.encode("utf-8"); v = _choisir(len(octets))
    return min((_construire(octets, v, m) for m in range(8)), key=_penalite)


def svg(texte, couleur="#000", marge=0):
    M = matrice(texte); n = len(M) + 2 * marge
    d = "".join("M%d %dh1v1h-1z" % (x + marge, y + marge) for y, l in enumerate(M) for x, b in enumerate(l) if b)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" shape-rendering="crispEdges">'
            '<path d="%s" fill="%s"/></svg>') % (n, n, d, couleur)


if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "https://github.com/sica-sys"
    for l in matrice(t): print("".join("██" if b else "  " for b in l))

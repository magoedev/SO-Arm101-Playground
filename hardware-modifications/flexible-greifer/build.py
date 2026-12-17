# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "manifold3d", "matplotlib"]
# ///
"""Weiche Aufsteckfinger für den SO-101-Greifer.  Aufruf: uv run build.py

Erzeugt alle STL-Dateien in Druckausrichtung (stl/) und vorschau.png, rechnet die
Steifigkeit ab und prüft Kollisionen gegen die Originalteile.
Koordinaten: x = Schließrichtung, y = Länge (Spitze bei -82), z = Breite; Ursprung = Drehachse.
"""
import urllib.request
from pathlib import Path
import numpy as np
from manifold3d import Manifold, Mesh, CrossSection, JoinType

# ---------- Parameter (mm) ----------
OBJEKT = 27.0          # Kantenlänge, für die die Kontaktfläche parallel steht
SPIEL = 0.25           # Luft zwischen Hülse und Backe
SPIEL_SCHIENE = 0.2    # Luft zwischen Fingerfuß und Schiene
WAND = 2.0             # Wangen der Hülse
FINGER_BREITE = 18.0
FINGER_TIEFE = 80.0    # Reichweite ab Drehachse (feste Backe: 81)
BAUCH = 10.0           # Wölbung des Federbogens, größer = weicher
VARIANTEN = {"weich": (1.2, 0.8), "mittel": (1.2, 1.2), "fest": (1.6, 1.2)}  # Kontaktwand, Bogen
E_TPU = 40.0           # MPa, Annahme für TPU 95A (real etwa 25-60)
POLSTER_WAND = 1.2
POLSTER_SPIEL = 0.1
# ---------- Lage der Teile ----------
Y0, Y1 = -25.0, -61.2          # Hülse sitzt zwischen den Absätzen der Backe (-22 / -62)
X_FRONT, X_HAUT = -12.4, -14.0 # Vorderseite Hülse / Vorderseite Fingersockel
FUESSE = [(-27.0, -40.0), (-45.5, -58.5)]
STIFTE = [(0.8, -38.8), (-0.3, -48.7)]
PIVOT = np.array([20.2, 24.35]) # Drehachse im Koordinatensystem der festen Backe (x, z), aus URDF
LIPPE = -7.9                   # vorderste Fläche der festen Backe
X_POLSTER = LIPPE + POLSTER_WAND

HIER = Path(__file__).parent
REPO = "https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/STL/SO101/Individual/"


def original(name):
    p = HIER / ".cache" / name
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(REPO + name, p)
    b = p.read_bytes()
    n = int.from_bytes(b[80:84], "little")
    return np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].astype(float)


def solid(tri):
    v, inv = np.unique(tri.reshape(-1, 3).round(4), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return Manifold(Mesh(v.astype(np.float32), f.astype(np.uint32)))


def schnitt(tri, ax, c, maske=None):
    """Konvexe Hülle des Querschnitts als CrossSection in den beiden übrigen Achsen."""
    d = tri[:, :, ax] - c
    pts = []
    for i in range(3):
        j = (i + 1) % 3
        m = d[:, i] * d[:, j] < 0
        t = (d[m, i] / (d[m, i] - d[m, j]))[:, None]
        pts.append(tri[m, i] + t * (tri[m, j] - tri[m, i]))
    p = np.delete(np.vstack(pts), ax, axis=1)
    if maske:
        p = p[maske(p)]
    return CrossSection.hull_points(p)


def schlauch(tri, ax, a, b, offset, maske=None, clip=None):
    """Körper entlang Achse ax aus um `offset` vergrößerten Querschnitten."""
    n = int(np.ceil(abs(b - a)))
    cs = np.linspace(a, b, n + 1)
    ringe = []
    for c in cs:
        s = schnitt(tri, ax, c + 0.0037, maske).offset(offset, JoinType.Round, 2.0, 32)
        if clip:
            s = s ^ clip(c, s)
        q = np.vstack(s.to_polygons())
        ringe.append(np.insert(q, ax, c, axis=1))
    return Manifold.batch_boolean([Manifold.hull_points(np.vstack(r)) for r in zip(ringe[:-1], ringe[1:])], OP_ADD)


from manifold3d import OpType  # noqa: E402
OP_ADD = OpType.Add


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prisma(poly, z0, z1):
    p = np.array(poly, float)
    fl = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))
    return Manifold.extrude(CrossSection([p if fl > 0 else p[::-1]]), z1 - z0).translate([0, 0, z0])


def band(linie, dicke, b):
    """Wand konstanter Dicke entlang einer Linie, mit runden Enden."""
    teile = []
    kreis = np.c_[np.cos(np.linspace(0, 2 * np.pi, 24, endpoint=False)), np.sin(np.linspace(0, 2 * np.pi, 24, endpoint=False))] * dicke / 2
    for p, q in zip(linie[:-1], linie[1:]):
        teile.append(CrossSection.hull_points(np.vstack([p + kreis, q + kreis])))
    s = CrossSection.batch_boolean(teile, OP_ADD)
    return Manifold.extrude(s, b).translate([0, 0, -b / 2])


def fuss(y0, y1, sp, z0, z1):
    """Schwalbenschwanz (y0 > y1): an der Mündung schmal, innen 1.2 mm je Seite breiter."""
    t = X_FRONT + 2.2 + sp
    return prisma([(X_FRONT - 0.01, y0 + sp), (t, y0 + 1.2 + sp), (t, y1 - 1.2 - sp), (X_FRONT - 0.01, y1 - sp)], z0, z1)


# ---------- Greifwinkel und Fingerform ----------
def greifwinkel(obj):
    q = np.radians(25)
    for _ in range(60):
        f = PIVOT[0] + X_HAUT * np.cos(q) - Y0 * np.sin(q) - (X_POLSTER + obj)
        q -= f / (-X_HAUT * np.sin(q) - Y0 * np.cos(q))
    return q


Q = greifwinkel(OBJEKT)
S, C = np.sin(Q), np.cos(Q)
A = np.array([X_HAUT, Y0 - 0.6])
T = A + (FINGER_TIEFE + S * A[0] + C * A[1]) * np.array([-S, -C])
B = np.array([X_HAUT, -58.0])


def bogen(p, q, bauch, n=30):
    t = np.linspace(0, 1, n + 1)[:, None]
    d = q - p
    m = np.array([-d[1], d[0]]) / np.hypot(*d)
    return p + t * d + 4 * bauch * t * (1 - t) * m


HAUT, BOGEN = bogen(A, T, 0, 40), bogen(B, T, BAUCH)


def kraft(t_haut, t_bogen, weg=5.0):
    """Lineares 2D-Rahmenmodell, starre Platte drückt auf die vorderen ~27 mm."""
    N, idx, el = [], {}, []

    def nid(p):
        k = tuple(np.round(p, 4))
        if k not in idx:
            idx[k] = len(N)
            N.append(p)
        return idx[k]
    for l, t in ((HAUT, t_haut), (BOGEN, t_bogen)):
        el += [(nid(a), nid(b), t) for a, b in zip(l[:-1], l[1:])]
    n = 3 * len(N)
    K = np.zeros((n, n))
    for i, j, t in el:
        d = N[j] - N[i]
        L = np.hypot(*d)
        c, s = d / L
        a, b = E_TPU * FINGER_BREITE * t / L, E_TPU * FINGER_BREITE * t**3 / 12 / L**3
        k = np.array([[a, 0, 0, -a, 0, 0], [0, 12 * b, 6 * b * L, 0, -12 * b, 6 * b * L], [0, 6 * b * L, 4 * b * L * L, 0, -6 * b * L, 2 * b * L * L],
                      [-a, 0, 0, a, 0, 0], [0, -12 * b, -6 * b * L, 0, 12 * b, -6 * b * L], [0, 6 * b * L, 2 * b * L * L, 0, -6 * b * L, 4 * b * L * L]])
        R = np.zeros((6, 6))
        R[:2, :2] = R[3:5, 3:5] = [[c, s], [-s, c]]
        R[2, 2] = R[5, 5] = 1
        ix = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        K[np.ix_(ix, ix)] += R.T @ k @ R
    for p in (A, B):
        for k in range(3):
            K[3 * nid(p) + k, 3 * nid(p) + k] += 1e7
    akt = [nid(p) for p in HAUT[20:]]
    while True:
        Z = np.zeros((len(akt), n))
        for r, i in enumerate(akt):
            Z[r, 3 * i:3 * i + 2] = (-C, S)
        lam = np.linalg.solve(np.block([[K, Z.T], [Z, np.zeros((len(akt),) * 2)]]), np.r_[np.zeros(n), -weg * np.ones(len(akt))])[n:]
        neu = [i for i, l in zip(akt, lam) if l > 0]
        if len(neu) == len(akt):
            return lam.sum()
        akt = neu


# ---------- Teile ----------
def huelse(jaw):
    def clip(y, s):   # hinten offen: Wangen enden kurz vor der Rückseite und rasten über die Rundung
        hinten = s.bounds()[2] - WAND - SPIEL - 0.8
        return CrossSection.square([hinten + 50, 100]).translate([-50, -50])
    aussen = schlauch(jaw, 1, Y0, Y1, SPIEL + WAND, clip=clip)
    platte = box(X_FRONT, -7.0, Y1, Y0, -FINGER_BREITE / 2 - 1.8, FINGER_BREITE / 2 + 1.8)
    h = (aussen + platte) ^ box(X_FRONT, 50, Y1, Y0, -50, 50)
    h -= schlauch(jaw, 1, Y0 + 1, Y1 - 0.7, SPIEL)
    for y0, y1 in FUESSE:
        ym = (y0 + y1) / 2
        h -= fuss(y0, y1, SPIEL_SCHIENE, -FINGER_BREITE / 2 - 0.2, 50)          # Schiene, einseitig offen
        h += box(X_FRONT + 1.95, X_FRONT + 2.6, ym - 2.5, ym + 2.5, FINGER_BREITE / 2 + 0.3, FINGER_BREITE / 2 + 1.5)  # Rastnase
    for x, y in STIFTE:
        h -= Manifold.cylinder(100, 0.85, 0.85, 24, True).translate([x, y, 0])
    return h


def finger(t_haut, t_bogen):
    b = FINGER_BREITE
    f = box(X_HAUT, X_FRONT, -60.0, Y0, -b / 2, b / 2)
    # Wandmitte so versetzen, dass die Außenfläche der Kontaktwand auf der Solllinie liegt
    f += band(HAUT + np.array([C, -S]) * t_haut / 2, t_haut, b) + band(BOGEN + np.array([C, -S]) * t_haut / 2, t_bogen, b)
    f = f.trim_by_plane([-1, 0, 0], -X_FRONT)
    for y0, y1 in FUESSE:
        f += fuss(y0, y1, 0, -b / 2, b / 2)
    return f


def polster(fest):
    maske = lambda p: p[:, 0] < 0
    z0, z1 = 60.0, 104.0
    a = schlauch(fest, 2, z0, z1, POLSTER_SPIEL + POLSTER_WAND, maske)
    a += box(-11.6, X_POLSTER, -8, 8, z0, z1)
    a = a.trim_by_plane([-1, 0, 0], -X_POLSTER)
    return a - schlauch(fest, 2, z0 - 1, z1 + 0.6, POLSTER_SPIEL, maske)


# ---------- Ausgabe ----------
def stl(m, name):
    b = m.bounding_box()
    m = m.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])
    g = m.to_mesh()
    t = np.asarray(g.vert_properties)[:, :3][np.asarray(g.tri_verts)]
    r = np.zeros(len(t), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    r["v"] = t
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    r["n"] = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    (HIER / "stl" / f"{name}.stl").write_bytes(b"\0" * 80 + len(t).to_bytes(4, "little") + r.tobytes())
    b = m.bounding_box()
    print(f"  {name:22s} {b[3]-b[0]:5.1f} x {b[4]-b[1]:5.1f} x {b[5]-b[2]:5.1f} mm  {m.volume()/1000:5.1f} cm3  Koerper: {len(m.decompose())}  Status: {m.status()}")


def in_fest(m, q):
    """Bewegliche Seite bei Öffnungswinkel q ins System der festen Backe drehen."""
    c, s = np.cos(q), np.sin(q)
    return m.transform(np.array([[c, -s, 0, PIVOT[0]], [0, 0, -1, 0.2], [-s, -c, 0, PIVOT[1]]]))


def main():
    jaw_t, fest_t = original("Moving_Jaw_SO101.stl"), original("Wrist_Roll_Follower_SO101.stl")
    jaw, fest = solid(jaw_t), solid(fest_t)
    print("Originale:", jaw.status(), fest.status(), f"| Greifwinkel fuer {OBJEKT:.0f} mm: {np.degrees(Q):.1f} Grad")
    (HIER / "stl").mkdir(exist_ok=True)
    h, p = huelse(jaw_t), polster(fest_t)
    fs = {k: finger(*v) for k, v in VARIANTEN.items()}
    print("Teile (Druckausrichtung):")
    stl(h.rotate([0, -90, 0]), "huelse")
    stl((h ^ box(-50, 50, -54, -36, -50, 50)).rotate([0, -90, 0]), "passprobe_huelse")
    for k, f in fs.items():
        stl(f, f"finger_{k}")
    stl(p, "polster")
    print("Rechnerische Kraft bei 5 mm Eindruecken:", {k: f"{kraft(*v):.2f} N" for k, v in VARIANTEN.items()})
    f = fs["mittel"]
    print("Ueberschneidung mm3  Huelse/Backe %.2f  Finger/Huelse %.2f  Finger/Backe %.2f  Polster/Backe %.2f" % (
        (h ^ jaw).volume(), (f ^ h).volume(), (f ^ jaw).volume(), (p ^ fest).volume()))
    print("Winkel | Huelse gegen feste Seite | Finger gegen feste Seite (mm3)")
    for g in (0, 5, 10, 15, 20, 25, 30, 45, 60, 80, 100):
        q = np.radians(g)
        print(f"  {g:4d} | {(in_fest(h, q) ^ (fest + p)).volume():8.1f} | {(in_fest(f, q) ^ (fest + p)).volume():8.1f}")
    print("Einschieben Finger (z-Versatz: Ueberschneidung, nur Rastnase erlaubt):", {d: round((f.translate([0, 0, d]) ^ h).volume(), 1) for d in (0, 1, 3, 9, 18)})
    print("Abziehen nach vorn blockiert durch Schwalbenschwanz (x-Versatz -1):", round((f.translate([-1, 0, 0]) ^ h).volume(), 1))
    print("Huelse aufrasten (x-Versatz: Ueberschneidung):", {d: round((h.translate([-d, 0, 0]) ^ jaw).volume(), 1) for d in (0, 1, 2, 4, 8, 14)})
    print("Huelse laengs verschoben (Anschlag):", {d: round((h.translate([0, d, 0]) ^ jaw).volume(), 1) for d in (-2, 4)})
    vorschau(jaw, fest, h, f, p)


def vorschau(jaw, fest, h, f, p):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    ob = box(X_POLSTER, X_POLSTER + OBJEKT, -OBJEKT / 2, OBJEKT / 2, PIVOT[1] + 81 - OBJEKT, PIVOT[1] + 81)
    szene = [(fest, "#b9bec4"), (in_fest(jaw, Q), "#8f979f"), (in_fest(h, Q), "#f28c28"), (in_fest(f, Q), "#2a9d8f"), (p, "#2a9d8f"), (ob, "#5b3a29")]
    einzeln = [(h, "#f28c28"), (f, "#2a9d8f")]

    def male(ax, sz, e, a, titel):
        alle, col = [], []
        for m, c in sz:
            g = m.to_mesh()
            t = np.asarray(g.vert_properties)[:, :3][np.asarray(g.tri_verts)]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            k = (0.55 + 0.45 * np.abs(n @ np.array([0.5, -0.6, 0.62])))[:, None]
            alle.append(t)
            col.append(np.clip(np.array(matplotlib.colors.to_rgb(c)) * k, 0, 1))
        t = np.vstack(alle)
        ax.add_collection3d(Poly3DCollection(t, facecolors=np.vstack(col)))
        lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2]))
        ax.set_box_aspect(hi - lo)
        ax.view_init(e, a)
        ax.set_proj_type("ortho")
        ax.set_axis_off()
        ax.set_title(titel)
    fig = plt.figure(figsize=(15, 13))
    for i, (sz, e, a, t) in enumerate([(szene, 0, -90, "Seitenansicht, Dominostein gegriffen"), (szene, 20, -55, "Schrägansicht"),
                                       (einzeln, 25, 130, "Hülse (orange) mit Finger"), (einzeln, 35, 20, "Hülse von hinten")]):
        male(fig.add_subplot(2, 2, i + 1, projection="3d"), sz, e, a, t)
    plt.tight_layout()
    plt.savefig(HIER / "vorschau.png", dpi=80)


if __name__ == "__main__":
    main()

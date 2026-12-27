#!/usr/bin/env python3
"""
Draws the whole profile: one long sheet of paper with a hand-drawn git branch
running down it. Every sheet is made twice, wide (laptop) and narrow (phone).

    python scripts/draw.py            draw everything
    python scripts/draw.py activity   draw only the contribution sheet (daily job)

All text becomes shapes, so it looks the same on every device.
"""
import base64, datetime, json, math, os, random, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "art")

# ======================= EDIT THIS, then run the script =======================
INTRO = "Full-stack and AI developer in Pune. I take web products from an empty folder to a live link."

LINKS = [("portfolio", "PORTFOLIO", "visit"), ("linkedin", "LINKEDIN", "say hello"),
         ("cv", "MY CV", "one page"), ("email", "EMAIL", "write to me")]

# newest first; the first one is the current job
WORK = [
    ("Raveblue", "Full Stack Developer Intern", "Aug 2026 to now", "currently here",
     "Building CRM and HRMS products, and handling client projects."),
    ("Ateion", "Full Stack Developer Intern", "Jan to Mar 2026", "led a team of three",
     "Built the company website from scratch. Pages load about 30% faster."),
    ("Infosys Springboard", "AI Intern", "Oct to Dec 2025", "my first internship",
     "Built language tools and 5+ REST APIs. About 40% less manual text work."),
]

PROJECTS = [
    ("summarix", "Summarix", "start with this one",
     "Drop in up to ten documents, get one summary, then question them.", "React, FastAPI, Qdrant, Redis, AWS"),
    ("melodai", "MelodAI", "what's your mood?",
     "Pick a mood and get a playlist to match.", "React, Django, MongoDB"),
    ("votechain", "VoteChain", "one person, one vote",
     "College elections where the smart contract enforces the rules.", "Solidity, Hardhat, Node.js, ethers.js"),
    ("expensly", "Expensly", "watch the food bar",
     "A budget tracker that warns you before you overspend.", "Node.js, Express, MongoDB, Chart.js"),
]

TOOLS = [
    ("what people see", "React, TypeScript, JavaScript, Tailwind CSS"),
    ("how the parts talk", "Node.js, Express, FastAPI, Django"),
    ("what it remembers", "MongoDB, SQL, Redis, Qdrant"),
    ("the clever bit", "Vector search, LLMs, LangChain"),
    ("rules nobody can bend", "Solidity, Hardhat, ethers.js"),
    ("and it's live!", "Docker, Terraform, GitHub Actions, AWS"),
]

FIRST = ("Nov 2023", "Started B.E. Computer Engineering at Pune University. Final year now.")
# ==============================================================================

INK, HOT, DEEP, GREY = "#111", "#ff4d12", "#c93a05", "#5c5c5c"

CSS = """
@keyframes in{from{opacity:0}}
@keyframes up{from{opacity:0;transform:translateY(26px)}}
@keyframes draw{from{stroke-dashoffset:1}}
@keyframes type{from{transform:scaleX(0)}}
@keyframes blink{50%{opacity:0}}
@keyframes pulse{from{transform:scale(1);opacity:.7}to{transform:scale(3.2);opacity:0}}
@keyframes run{from{offset-distance:0%;opacity:1}90%{opacity:1}to{offset-distance:100%;opacity:0}}
@keyframes bar{50%{transform:scaleY(.35)}}
@keyframes nod{50%{transform:rotate(-5deg)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes fill{0%,15%{transform:scaleX(.25)}60%,100%{transform:scaleX(1)}}
.up{animation:up .7s cubic-bezier(.2,.8,.2,1) both}.in{animation:in .6s both}
.d{stroke-dasharray:1;animation:draw 1.1s ease-out both}
.b{transform-box:fill-box}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.mo{display:none}}
""".replace("\n", "")


# ---------- text as shapes ----------
class Face:
    def __init__(self, file, **loc):
        self.f = TTFont(os.path.join(ROOT, "fonts", file + ".ttf"))
        self.gs = self.f.getGlyphSet(location=loc or None)
        self.cmap, self.upm = self.f.getBestCmap(), self.f["head"].unitsPerEm
        self.kern = self._kern()

    def _kern(self):
        if "GPOS" not in self.f:
            return []
        t = self.f["GPOS"].table
        ids = {i for r in t.FeatureList.FeatureRecord if r.FeatureTag == "kern" for i in r.Feature.LookupListIndex}
        subs = []
        for i in sorted(ids):
            for s in t.LookupList.Lookup[i].SubTable:
                s = getattr(s, "ExtSubTable", s)
                if s.LookupType == 2:
                    subs.append((s, set(s.Coverage.glyphs)))
        return subs

    def pair(self, a, b):
        for s, cov in self.kern:
            if a not in cov:
                continue
            if s.Format == 1:
                for r in s.PairSet[s.Coverage.glyphs.index(a)].PairValueRecord:
                    if r.SecondGlyph == b:
                        return getattr(r.Value1, "XAdvance", 0) or 0
            else:
                r = s.Class1Record[s.ClassDef1.classDefs.get(a, 0)].Class2Record[s.ClassDef2.classDefs.get(b, 0)]
                return getattr(r.Value1, "XAdvance", 0) or 0
        return 0

    def lay(self, text, size, track=0):
        k, x, out, prev = size / self.upm, 0, [], None
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                raise SystemExit(f"the font has no character {ch!r} (in {text!r})")
            if prev:
                x += (self.pair(prev, g) + track * self.upm) * k
            out.append((g, x))
            x += self.gs[g].width * k
            prev = g
        return out, x, k

    def width(self, text, size, track=0):
        return self.lay(text, size, track)[1]


BIG = Face("AnekLatin", wght=800, wdth=75)
MID = Face("AnekLatin", wght=700, wdth=100)
TXT = Face("AnekLatin", wght=500, wdth=100)
MONO = Face("JetBrainsMono", wght=600) if "fvar" in TTFont(os.path.join(ROOT, "fonts", "JetBrainsMono.ttf")) else Face("JetBrainsMono")
HAND = Face("ReenieBeanie")


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if "." in f"{v:.1f}" else str(v)


GLYPHS, SPANS = {}, []          # letters used, and where text sits, on the sheet being drawn


def text(face, s, x, y, size, fill=INK, anchor="start", track=0, attr="", check=True):
    glyphs, w, k = face.lay(s, size, track)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    if check:
        SPANS.append((s, x, x + w, y - size * .7, y))
    use = ""
    for g, gx in glyphs:
        if (face, g) not in GLYPHS:
            pen = SVGPathPen(face.gs, ntos=lambda v: str(round(v)))
            face.gs[g].draw(pen)
            GLYPHS[face, g] = (f"g{len(GLYPHS)}", pen.getCommands())
        name, d = GLYPHS[face, g]
        if d:
            use += f'<use href="#{name}" x="{round(gx / k)}"/>'
    extra = f' stroke="{fill}" stroke-width="{face.upm * .014:.0f}"' if face is HAND else ""
    return f'<g fill="{fill}"{extra} transform="translate({num(x)} {num(y)}) scale({k:.5f} {-k:.5f})" {attr}>{use}</g>'


def wrap(face, s, size, width):
    def split(room):
        lines, cur = [], ""
        for word in s.split():
            t = (cur + " " + word).strip()
            if cur and face.width(t, size) > room:
                lines.append(cur)
                cur = word
            else:
                cur = t
        return lines + [cur]
    best = split(width)
    while width > 80:                                # even lines, no single word left over
        width -= 6
        t = split(width)
        if len(t) > len(best) or max(face.width(l, size) for l in t) > width:
            break
        best = t
    return best


def para(face, s, x, y, size, width, lead=1.32, fill=INK):
    ls = wrap(face, s, size, width)
    return "".join(text(face, l, x, y + i * size * lead, size, fill) for i, l in enumerate(ls)), y + (len(ls) - 1) * size * lead


# ---------- pencil ----------
class Sheet:
    def __init__(self, name, w, h, seed=None):
        self.name, self.w, self.h, self.p = name, w, h, []
        self.r = random.Random(seed or name)

    def add(self, *s):
        self.p += s

    def pts(self, x1, y1, x2, y2, amp):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 45))
        out = []
        for i in range(n + 1):
            t = i / n
            j = 0 if i in (0, n) else amp
            out.append((x1 + (x2 - x1) * t + self.r.uniform(-j, j), y1 + (y2 - y1) * t + self.r.uniform(-j, j)))
        return out

    @staticmethod
    def smooth(p):
        d = f"M{num(p[0][0])} {num(p[0][1])}"
        for i in range(1, len(p) - 1):
            mx, my = (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2
            d += f"Q{num(p[i][0])} {num(p[i][1])} {num(mx)} {num(my)}"
        return d + f"L{num(p[-1][0])} {num(p[-1][1])}"

    def line(self, x1, y1, x2, y2, c=INK, w=2, amp=1.1, attr=""):
        return f'<path d="{self.smooth(self.pts(x1, y1, x2, y2, amp))}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" {attr}/>'

    def box(self, x, y, w, h, c=INK, sw=2, fill="none", amp=.9, attr=""):
        o = lambda: self.r.uniform(-1.6, 1.6)
        d = ""
        for a, b, e, f in ((x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)):
            d += self.smooth(self.pts(a + o() * .5, b + o() * .5, e + o() * .5, f + o() * .5, amp))
        bg = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{fill}"/>' if fill != "none" else ""
        return f'<g {attr}>{bg}<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/></g>'

    def scribble(self, x, y, w, h, gap, c=HOT, sw=1.8):
        """zigzag pencil shading inside a box"""
        p, t, side = [], 0, 0
        while t <= w + h:
            a = (x + min(t, w), y + max(0, t - w))
            b = (x + max(0, t - h), y + min(t, h))
            for q in ((a, b) if side else (b, a)):
                p.append((q[0] + self.r.uniform(-.5, .5), q[1] + self.r.uniform(-.5, .5)))
            side ^= 1
            t += gap
        return f'<path d="M{"L".join(num(a)+" "+num(b) for a, b in p)}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'

    def dot(self, x, y, r=9, fill="#fff", c=INK, sw=4):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>'

    def main(self, x, y1=0, y2=None, attr=""):
        return self.line(x, y1, x, self.h if y2 is None else y2, INK, 4, 1, attr)

    def save(self, alt, top=False, bottom=False, left=True, right=True):
        w, h, m = self.w, self.h, 5
        L = self.pts(m, h, m, 0, .9) if left else [(0, h), (0, 0)]
        R = self.pts(w - m, 0, w - m, h, .9) if right else [(w, 0), (w, h)]
        if top:
            L[-1], R[0] = (m, m), (w - m, m)
        base = [R[-1], L[0]]
        if bottom:                                   # torn edge
            n = w // 22
            R[-1], L[0] = (w - m, h - 20), (m, h - 20)
            base = [R[-1]] + [(w - m - (w - 2 * m) * i / n, h - (6 if i % 2 else 21) + self.r.uniform(-4, 4)) for i in range(1, n)] + [L[0]]
        for t, a, b, _, d in SPANS:                  # nothing may run off the paper
            if b > w - (8 if right else 2) or a < 0 or d > h - 8:
                raise SystemExit(f"{self.name}: {t!r} does not fit ({a:.0f} to {b:.0f} of {w}, {d:.0f} of {h} down)")
        for i, (t, a, b, c, d) in enumerate(SPANS):
            for t2, a2, b2, c2, d2 in SPANS[i + 1:]:
                if min(b, b2) - max(a, a2) > 1 and min(d, d2) - max(c, c2) > 1:
                    raise SystemExit(f"{self.name}: {t!r} touches {t2!r}")
        letters = "".join(f'<path id="{n}" d="{d}"/>' for n, d in GLYPHS.values() if d)
        GLYPHS.clear()
        SPANS.clear()
        poly = lambda p: "L".join(f"{num(a)} {num(b)}" for a, b in p)
        edge = ""
        if left: edge += "M" + poly(L)
        if top: edge += "M" + poly(self.pts(m, m, w - m, m, .9))
        if right: edge += "M" + poly(R)
        if bottom: edge += "M" + poly(base)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{alt}">'
               f'<style>{CSS}</style><defs>{letters}</defs><path fill="#fff" d="M{poly(L + R + base)}Z"/>{"".join(self.p)}'
               f'<path d="{edge}" fill="none" stroke="#8a8a8a" stroke-width="1.6" stroke-linejoin="round"/></svg>')
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, self.name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)


# sizes that differ between laptop and phone
class Wide: W, X, T, END, tag = 880, 64, 116, 836, ""
class Slim: W, X, T, END, tag = 400, 30, 58, 378, "-phone"


def title(s, v, words, note, y):
    """section heading, sitting on a commit"""
    size = 66 if v is Wide else 50
    x = v.T
    size = min(size, size * (v.END - x) / BIG.width(words, size, -.012))
    s.add(s.dot(v.X, y - size * .3), text(BIG, words, x, y, size, track=-.012))
    w = BIG.width(words, size, -.012)
    if v is Wide:
        s.add(text(HAND, note, x + w + 22, y - 6, 40, DEEP))
        return y
    s.add(text(HAND, note, x, y + 32, 32, DEEP))
    return y + 32


def hero(v):
    wide = v is Wide
    s = Sheet("hero" + v.tag, v.W, 526 if wide else 732)
    H, X, T = s.h, v.X, v.T
    y0 = 62 if wide else 44
    pw = 356 if wide else 280
    ph = pw * 758 / 640
    px, py = (v.W - pw - 22, H - ph + 4) if wide else (v.W - pw - 14, H - ph + 4)
    # halftone sun behind the portrait
    cx, cy, R, g = px + pw * .5, py + ph * .47, pw * .5 + 8, 13
    dots = ""
    for i in range(-20, 21):
        for j in range(-20, 21):
            dx, dy = (i + (j % 2) / 2) * g, j * g * .87
            q = math.hypot(dx, dy) / R
            if q < 1:
                dots += f'<circle cx="{num(cx+dx)}" cy="{num(cy+dy)}" r="{num(5.6*(1-q)**.6+.5)}"/>'
    s.add(f'<g fill="{HOT}" class="in" style="animation-delay:.5s">{dots}</g>')
    img = base64.b64encode(open(os.path.join(ROOT, "portrait.webp"), "rb").read()).decode()
    s.add(f'<image class="up" style="animation-delay:.25s" href="data:image/webp;base64,{img}" x="{num(px)}" y="{num(py)}" width="{pw}" height="{num(ph)}"/>')
    s.add(s.main(X, y0, attr='pathLength="1" class="d"'))
    s.add(f'<circle class="b mo" cx="{X}" cy="{y0}" r="9" fill="{HOT}" style="transform-origin:center;animation:pulse 2s ease-out infinite"/>', s.dot(X, y0, 10, HOT))
    s.add(text(MONO, "HEAD", T, y0 + 7, 20), text(HAND, "you are here", T + 64, y0 + 9, 36, DEEP))
    size = 168 if wide else 112
    room = (px - T + 34) if wide else (v.END - T)
    size = min(size, size * room / BIG.width("PRAJWAL", size, -.015))
    y1 = y0 + (38 if wide else 26) + size * .72
    y2 = y1 + size * .82
    s.add(f'<g class="up">{text(BIG, "PRAJWAL", T-4, y1, size, track=-.015)}</g>',
          f'<g class="up" style="animation-delay:.12s">{text(BIG, "SHINDE.", T-4, y2, size, HOT, track=-.015)}</g>')
    fs = 22
    body, yb = para(TXT, INTRO, T, y2 + 42, fs, (px - T + 10) if wide else (v.END - T))
    s.add(f'<g class="in" style="animation-delay:.4s">{body}</g>')
    # a tiny terminal line that types itself
    yt = yb + (46 if wide else 44)
    cw = MONO.width("$ git push", 21)
    s.add(f'<clipPath id="t"><rect class="b" x="{T}" y="{num(yt-24)}" width="{num(cw)}" height="34" style="transform-origin:left;animation:type 1s steps(10) .9s both"/></clipPath>',
          f'<g clip-path="url(#t)">{text(MONO, "$ git push", T, yt, 21)}</g>',
          f'<g class="in" style="animation-delay:2s">{text(HAND, "it\'s live!", T + cw + (20 if wide else 14), yt + 3, 40, DEEP)}</g>')
    s.add(s.line(6, H - 1, v.W - 6, H - 1, INK, 2))
    s.save("Prajwal Shinde. " + INTRO, top=True)


def links(v):
    w = v.W // 2
    for i, (key, word, note) in enumerate(LINKS):
        wide, left = v is Wide, i % 2 == 0
        s = Sheet(f"link-{key}{v.tag}", w, 74 if wide else 78)
        x = (v.T if wide else 50) if left else (26 if wide else 14)
        if left:
            s.add(s.main(v.X), s.line(w, 0, w, s.h, INK, 2, 0))
        fs = 23 if wide else 18
        base = 46 if wide else 34
        s.add(text(MONO, "[", x, base, fs, DEEP), text(MONO, word, x + fs * 1.2, base, fs),
              text(MONO, "]", x + fs * 1.2 + MONO.width(word, fs) + fs * .6, base, fs, DEEP))
        end = x + fs * 2.4 + MONO.width(word, fs)
        if wide:
            s.add(text(HAND, note, end + 14, base + 3, 35, DEEP))
        else:
            s.add(text(HAND, note, x + fs * 1.2, base + 27, 29, DEEP))
        s.add(s.line(6 if left else 0, s.h - 1, w if left else w - 6, s.h - 1, INK, 2))
        s.save(word.title(), left=left, right=not left)


def work(v):
    wide = v is Wide
    s = Sheet("work" + v.tag, v.W, 10)
    X, T = v.X, v.T
    bx = X + (34 if wide else 0)
    y = title(s, v, "WHERE I’VE WORKED", "newest first", 96 if wide else 70)
    y += 74 if wide else 62
    out = []
    TT = T + (24 if wide else 0)
    for i, (name, role, when, note, did) in enumerate(WORK):
        now, top = i == 0, y
        ns = 46 if wide else 40
        out.append(text(BIG, name.upper(), TT, y, ns, HOT if now else INK, track=-.01))
        nx = TT + BIG.width(name.upper(), ns, -.01)
        if wide:
            out.append(text(HAND, note, nx + 16, y - 2, 36, DEEP))
            out.append(text(MID, role, TT, y + 33, 21))
            out.append(text(MONO, when, TT + MID.width(role, 21) + 18, y + 32, 18, GREY))
            b, yb = para(TXT, did, TT, y + 62, 21, v.END - TT)
        else:
            yy = y
            out.append(text(HAND, note, TT, y + 31, 32, DEEP))
            out.append(text(MID, role, TT, yy + 62, 21))
            out.append(text(MONO, when, TT, yy + 88, 17, GREY))
            b, yb = para(TXT, did, TT, yy + 118, 21, v.END - TT)
        out.append(b)
        cy = top - ns * .32
        if wide:                                   # a side branch for every job
            low = yb + 6
            if now:
                d = f"M{X} {num(low+26)}C{X} {num(low)} {bx} {num(low+4)} {bx} {num(low-22)}L{bx} {num(cy)}"
            else:
                d = f"M{X} {num(low+26)}C{X} {num(low)} {bx} {num(low+4)} {bx} {num(low-22)}L{bx} {num(cy+4)}C{bx} {num(cy-22)} {X} {num(cy-14)} {X} {num(cy-38)}"
            s.add(f'<path d="{d}" fill="none" stroke="{HOT}" stroke-width="4" stroke-linecap="round" pathLength="1" class="d" style="animation-delay:{.3+.25*i}s"/>')
            s.add(f'<circle class="mo" r="4.5" fill="{INK}" style="offset-path:path(\'{d}\');animation:run 3.6s {1.5+i*1.2}s ease-in-out infinite both"/>')
        if now:
            out.append(f'<circle class="b mo" cx="{bx}" cy="{num(cy)}" r="9" fill="{HOT}" style="transform-origin:center;animation:pulse 2s ease-out infinite"/>')
        out.append(s.dot(bx, round(cy, 1), 9, HOT if now else "#fff", INK if not wide else HOT if not now else INK))
        y = yb + (98 if wide else 76)
    s.h = int(y - (36 if wide else 26))
    s.p.insert(0, s.main(X))
    s.add(*out)
    s.add(s.line(6, s.h - 1, v.W - 6, s.h - 1, INK, 2))
    s.save("Where I have worked: " + " ".join(f"{n}, {r}, {w}. {d}" for n, r, w, _, d in WORK))


# ---------- one little drawing per project, 190 x 130 ----------
def art_summarix(s):
    o = ""
    for i, a in enumerate((-9, -2, 5)):
        ls = "".join(s.line(12, 20 + k * 13, 46 - (k % 2) * 10, 20 + k * 13, GREY, 2, .4) for k in range(4))
        o += f'<g transform="translate({4+i*13} {24-i*7}) rotate({a} 28 40)">{s.box(0, 0, 58, 78, fill="#fff")}{ls}</g>'
    o += f'<g>{s.line(100, 62, 122, 62, HOT, 3.5, .5)}{s.line(114, 54, 123, 62, HOT, 3.5, 0)}{s.line(114, 70, 123, 62, HOT, 3.5, 0)}</g>'
    o += s.box(132, 24, 52, 74, fill="#fff", sw=2.6)
    o += f'<rect class="b" x="139" y="50" width="38" height="13" fill="{HOT}" opacity=".85" style="transform-origin:left;animation:fill 4s ease-in-out infinite alternate"/>'
    return o + s.line(140, 40, 176, 40, INK, 2.4, .4) + s.line(140, 74, 176, 74, INK, 2.4, .4) + s.line(140, 86, 162, 86, INK, 2.4, .4)


def art_melodai(s):
    o = f'<circle cx="62" cy="64" r="54" fill="{INK}"/>'
    o += "".join(f'<circle cx="62" cy="64" r="{r}" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="1.4"/>' for r in (47, 40, 33))
    o += f'<g style="transform-origin:62px 64px;animation:spin 5s linear infinite"><path d="M62 14A50 50 0 0 1 97 28L82 44A28 28 0 0 0 62 36Z" fill="#fff" opacity=".2"/><circle cx="62" cy="64" r="21" fill="{HOT}"/><path d="M53 66q9 9 18 0M56 58v.1M68 58v.1" stroke="{INK}" stroke-width="3.4" stroke-linecap="round" fill="none"/></g>'
    for i, h in enumerate((38, 66, 50, 84, 44)):
        o += f'<rect class="b" x="{130+i*12}" y="{106-h}" width="8" height="{h}" fill="{HOT if i==3 else INK}" style="transform-origin:bottom;animation:bar {1+.17*i:.2f}s ease-in-out infinite"/>'
    return o


def art_votechain(s):
    o = ""
    for i in range(3):
        x, hot = 4 + i * 64, i == 2
        o += s.box(x, 44, 46, 46, fill=HOT if hot else "#fff", sw=2.8)
        o += f'<path d="M{x+12} 67l8 9 15-18" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        if i < 2:
            o += f'<rect x="{x+42}" y="60" width="26" height="14" rx="7" fill="#fff" stroke="{INK}" stroke-width="2.8"/>'
    return o + f'<g class="b" style="transform-origin:bottom;animation:nod 2.4s ease-in-out infinite">{s.box(138, 6, 34, 26, fill="#fff")}{s.line(145, 16, 165, 16, INK, 2, .3)}{s.line(145, 24, 158, 24, INK, 2, .3)}</g>'


def art_expensly(s):
    o = s.line(8, 112, 184, 112, INK, 2.8) + s.line(8, 112, 8, 14, INK, 2.8)
    for i, h in enumerate((44, 30, 82, 54)):
        x, hot = 24 + i * 40, i == 2
        o += (f'<g class="b" style="transform-origin:bottom;animation:nod 1.4s ease-in-out infinite">' if hot else "<g>") + s.scribble(x, 110 - h, 26, h, 5 if hot else 9, HOT if hot else INK, 3 if hot else 1.8) + s.box(x, 110 - h, 26, h) + "</g>"
    return o + text(MID, "!", 117, 20, 30, DEEP, "middle", check=False)


ART = dict(summarix=art_summarix, melodai=art_melodai, votechain=art_votechain, expensly=art_expensly)


def projects(v):
    wide = v is Wide
    s = Sheet("projects" + v.tag, v.W, 122 if wide else 118)
    s.add(s.main(v.X))
    title(s, v, "THINGS I BUILT", "open one for the code", 88 if wide else 68)
    s.add(s.line(6, s.h - 1, v.W - 6, s.h - 1, INK, 2))
    s.save("Things I built. Open one for the code.")
    for i, (key, name, note, line, stack) in enumerate(PROJECTS):
        s = Sheet(f"project-{key}{v.tag}", v.W, 198 if wide else 10)
        T = v.T
        o = []
        if wide:
            o.append(text(BIG, name.upper(), T, 72, 56, track=-.01))
            o.append(text(HAND, note, T + BIG.width(name.upper(), 56, -.01) + 18, 70, 36, DEEP))
            b, yb = para(TXT, line, T, 108, 22, 490)
            o.append(b)
            o.append(text(MONO, stack, T, yb + 34, 17, GREY))
            o.append(f'<g transform="translate({v.END-196} 26)">{ART[key](s)}</g>')
            cy = 54
        else:
            o.append(text(BIG, name.upper(), T, 60, 52, track=-.01))
            o.append(text(HAND, note, T, 92, 32, DEEP))
            o.append(f'<g transform="translate({T} 104)">{ART[key](s)}</g>')
            o.append(text(MONO, "code", v.END - 30, 178, 19, DEEP, "end") + s.line(v.END - 24, 172, v.END - 2, 172, DEEP, 3, .3) + s.line(v.END - 10, 164, v.END - 2, 172, DEEP, 3, 0) + s.line(v.END - 10, 180, v.END - 2, 172, DEEP, 3, 0))
            b, yb = para(TXT, line, T, 262, 22, v.END - T)
            o.append(b)
            for l in wrap(MONO, stack, 17, v.END - T):
                yb += 29
                o.append(text(MONO, l, T, yb, 17, GREY))
            s.h = int(yb + 26)
            cy = 43
        s.add(s.main(v.X), *o, s.dot(v.X, cy, 9, "#fff", HOT))
        s.add(s.line(6, s.h - 1, v.W - 6, s.h - 1, INK, 2))
        s.save(f"{name}: {line} Built with {stack}.")


def tools(v):
    wide = v is Wide
    s = Sheet("tools" + v.tag, v.W, 10)
    y = title(s, v, "WHAT I BUILD WITH", "and what it's for", 96 if wide else 70) + (56 if wide else 50)
    for note, t in TOOLS:
        if wide:
            s.add(text(HAND, note, v.T, y, 38, DEEP), text(MID, t, v.T + 304, y - 3, 23))
            y += 47
        else:
            s.add(text(HAND, note, v.T, y, 33, DEEP))
            b, yb = para(MID, t, v.T, y + 28, 21, v.END - v.T)
            s.add(b)
            y = yb + 48
    s.h = int(y - (14 if wide else 18))
    s.p.insert(0, s.main(v.X))
    s.add(s.line(6, s.h - 1, v.W - 6, s.h - 1, INK, 2))
    s.save("What I build with: " + "; ".join(t for _, t in TOOLS))


def activity(v):
    wide = v is Wide
    data = json.load(open(os.path.join(ROOT, "data", "contributions.json")))
    days = [(datetime.date.fromisoformat(d["date"]), d["count"]) for d in data["days"]]
    sunday = lambda d: d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    weeks = 53 if wide else 26
    start = sunday(days[-1][0]) - datetime.timedelta(weeks=weeks - 1)
    days = [d for d in days if d[0] >= start]
    total = sum(c for _, c in days)
    s = Sheet("activity" + v.tag, v.W, 10, seed="pencil")
    y = title(s, v, "ONE YEAR IN PENCIL" if wide else "SIX MONTHS IN PENCIL", "redrawn every day", 96 if wide else 64)
    step = (v.END - v.T) / weeks
    top, c = y + (62 if wide else 54), step - (3 if wide else 2.6)
    seen, first = -9, True
    for d, n in days:
        col, row = (sunday(d) - start).days // 7, (d.weekday() + 1) % 7
        x, yy = v.T + col * step, top + row * step
        if d.day <= 7 and row == 0 and col - seen > 2 and col < weeks - 1:
            s.add(text(HAND, d.strftime("%b").lower(), x, top - 10, 28, GREY))
            seen = col
        s.add(f'<rect x="{num(x)}" y="{num(yy)}" width="{num(c)}" height="{num(c)}" fill="none" stroke="#d2d2d2" stroke-width="1"/>')
        if n:                                      # more commits, heavier pencil
            s.add(s.scribble(x, yy, c, c, 6 if n == 1 else 4 if n <= 3 else 2.6, HOT if n <= 3 else DEEP, 1.7 if n <= 3 else 2.4))
    yb = top + 7 * step + 34
    s.add(text(MID, f"{total} contributions" if wide else f"{total} contributions in six months", v.T, yb, 23))
    if wide:
        s.add(text(HAND, "the harder the pencil, the busier the day", v.END, yb, 34, DEEP, "end"))
    else:
        yb += 32
        s.add(text(HAND, "harder pencil = busier day", v.T, yb, 32, DEEP))
    s.h = int(yb + 34)
    s.p.insert(0, s.main(v.X))
    s.add(s.line(6, s.h - 1, v.W - 6, s.h - 1, INK, 2))
    s.save(f"{total} GitHub contributions in the last {'year' if wide else 'six months'}")


def first(v):
    wide = v is Wide
    s = Sheet("first" + v.tag, v.W, 10)
    y = 92 if wide else 66
    size = 66 if wide else 50
    cy = y - size * .3
    s.add(s.main(v.X, 0, cy), s.dot(v.X, round(cy, 1), 12, HOT))
    s.add(text(BIG, "FIRST COMMIT", v.T, y, size, track=-.012))
    if wide:
        s.add(text(HAND, "where it all started", v.T + BIG.width("FIRST COMMIT", size, -.012) + 22, y - 6, 40, DEEP))
    else:
        y += 32
        s.add(text(HAND, "where it all started", v.T, y, 32, DEEP))
    y += 44
    s.add(text(MONO, FIRST[0], v.T, y, 18, GREY))
    b, y = para(TXT, FIRST[1], v.T, y + 32, 22, v.END - v.T)
    s.add(b)
    y += 66
    fs = 26 if wide else 21
    s.add(text(MONO, "[", v.T, y, fs, DEEP), text(MONO, "PUT ME TO WORK", v.T + fs * 1.2, y, fs), text(MONO, "]", v.T + fs * 1.8 + MONO.width("PUT ME TO WORK", fs), y, fs, DEEP))
    if wide:
        s.add(text(HAND, "the next commit could be yours", v.T + fs * 3 + MONO.width("PUT ME TO WORK", fs), y + 3, 40, DEEP))
    else:
        y += 34
        s.add(text(HAND, "next commit could be yours", v.T, y, 32, DEEP))
    s.h = int(y + 66)
    s.save(f"First commit, {FIRST[0]}. {FIRST[1]} Put me to work.", bottom=True)


if __name__ == "__main__":
    jobs = [activity] if sys.argv[1:] == ["activity"] else [hero, links, work, projects, tools, activity, first]
    for job in jobs:
        for v in (Wide, Slim):
            job(v)
    print("drew", ", ".join(j.__name__ for j in jobs))

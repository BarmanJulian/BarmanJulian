#!/usr/bin/env python3
"""Genera las imágenes SVG (tema claro y oscuro) del README de perfil de Julian Barman.

Estética inspirada en los perfiles de Matías Borsini y Aahil Khan (tarjetas con
sombra desplazada, grilla de fondo y etiquetas en monoespaciada).

Requisitos: pip install fonttools pillow
Uso:        python scripts/render_profile.py
Los textos se editan en la sección CONTENIDO de abajo.
"""
import base64, html, io, pathlib, re
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT, LOGOS, FONTS, COVERS = ROOT / "assets", ROOT / "assets" / "tech-logos", ROOT / "scripts" / "fonts", ROOT / "assets" / "covers"

# ----------------------------------------------------------------------------- CONTENIDO
LINKEDIN = "https://www.linkedin.com/in/julian-barman-8714b9292"
HERO = dict(
    etiqueta="JN DESARROLLO DE SOFTWARE / LUQUE, CÓRDOBA",
    nombre="Julian Barman",
    rol="Desarrollador de Software",
    techs=[("React", "react"), ("TypeScript", "typescript"), ("Node.js", "nodejs"), ("Claude API", "claude")],
    actual_titulo="Freelance en JN Desarrollo de Software",
    actual_sub="Etapa final de la Tecnicatura Superior en Desarrollo de Software",
    archivo="julian.js",
    codigo=[
        [("k", "const "), ("i", "julian"), ("p", " = {")],
        [("p", "  rol: "), ("s", "'dev web'"), ("p", ",")],
        [("p", "  foco: "), ("s", "'a medida'"), ("p", ",")],
        [("p", "  ia: ["), ("s", "'Claude'"), ("p", ", "), ("s", "'Groq'"), ("p", "],")],
        [("p", "  base: "), ("s", "'Luque, Cba'"), ("p", ",")],
        [("p", "};")],
    ],
)
BOTONES = {
    "btn-linkedin": dict(icono="in", titulo="LINKEDIN", sub="Contacto profesional"),
    "btn-portafolio": dict(icono="</>", titulo="PORTAFOLIO", sub="Proyectos y demos"),
}
CABECERAS = {
    "about-head": ("PERFIL / SOBRE MÍ", "Sobre mí", "WEB · IA · REDES"),
    "work-head": ("PROYECTOS / 02 DESARROLLOS", "Proyectos destacados", "2025 - 2026"),
}
PROYECTOS = {
    "work-coop": dict(
        num="01", tipo="SITIO WEB INSTITUCIONAL", titulo="Cooperativa de Luque",
        desc=["Sitio y panel de administración para una cooperativa", "de servicios: facturas, noticias, servicios y mapa."],
        nota=["Proyecto real para un cliente, publicado en", "Cloudflare Pages con contenido en Supabase."],
        chips=[("React", "react"), ("TypeScript", "typescript"), ("Tailwind", "tailwindcss"), ("Supabase", "supabase")],
        tag="REPOSITORIO PRIVADO", captura="coop-home.jpg"),
    "work-cheques": dict(
        num="02", tipo="AUTOMATIZACIÓN CON IA", titulo="Gestión de cheques con IA",
        desc=["De la foto del cheque a un dashboard: la IA lee", "los datos y el sistema los valida y los guarda."],
        nota=["Lectura con Claude o Groq, validación de CUIT", "y fechas, y 17 tests automáticos."],
        chips=[("Node.js", "nodejs"), ("Claude API", "claude"), ("SQLite", "sqlite"), ("Postman", "postman")],
        tag="DEMO EN VIVO", captura="cheques-dashboard.jpg"),
}
STACK = [
    ("Lenguajes", [("JavaScript", "javascript"), ("TypeScript", "typescript"), ("HTML", "html5"), ("CSS", "css3"), ("Python", "python"), ("SQL", None)]),
    ("Frontend", [("React", "react"), ("Vite", "vitejs"), ("Tailwind CSS", "tailwindcss"), ("shadcn/ui", "shadcnui")]),
    ("Backend y datos", [("Node.js", "nodejs"), ("Supabase", "supabase"), ("PostgreSQL", "postgresql"), ("SQLite", "sqlite")]),
    ("IA y automatización", [("Claude API", "claude"), ("Groq", None), ("n8n", "n8n")]),
    ("Herramientas", [("Git", "git"), ("GitHub", "github"), ("VS Code", "vscode"), ("Postman", "postman"), ("Cloudflare", "cloudflare")]),
    ("Redes y seguridad", [("Fibra óptica", None), ("Redes FTTH", None), ("Ciberseguridad", None)]),
]
FOOTER = dict(etiqueta="CONTACTO / NUEVOS PROYECTOS", titulo="Hablemos de tu próximo proyecto.",
              sub="Escribime por LinkedIn o a barmanjuliannahuel@gmail.com")

# ----------------------------------------------------------------------------- ESTILO
W = 840
THEMES = {
    "dark": dict(paper="#1A1B26", surface="#16161E", ink="#C0CAF5", muted="#A9B1D6", subtle="#858EBA",
                 accent="#E0AF68", accent_text="#E0AF68", border="#C0CAF5", grid="rgba(192,202,245,0.07)",
                 line="#42465E", on_accent="#16161E"),
    "light": dict(paper="#F7F5EE", surface="#FFFFFF", ink="#161616", muted="#4F514B", subtle="#7A7C73",
                  accent="#FACC00", accent_text="#9A7400", border="#161616", grid="rgba(22,22,22,0.07)",
                  line="#D7D5CC", on_accent="#161616"),
}
FONT_FILES = {"G4": "space-grotesk-latin-400-normal.woff", "G5": "space-grotesk-latin-500-normal.woff",
              "G7": "space-grotesk-latin-700-normal.woff", "M4": "space-mono-latin-400-normal.woff",
              "M7": "space-mono-latin-700-normal.woff"}
MONO_LOGOS = {"github", "shadcnui"}          # logos negros: se pintan con el color de tinta
SI_COLORS = {"claude": "#D97757", "n8n": "#EA4B71"}  # Simple Icons: color de marca

_fonts = {k: TTFont(FONTS / f) for k, f in FONT_FILES.items()}


def width(text, font, size, spacing=0.0):
    f = _fonts[font]; cmap = f.getBestCmap(); hmtx = f["hmtx"]; upm = f["head"].unitsPerEm
    w = sum(hmtx[cmap.get(ord(c), cmap.get(32))][0] for c in text)
    return w * size / upm + spacing * len(text)


class Canvas:
    def __init__(self, t):
        self.t, self.parts, self.used = t, [], {}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, font, size, fill, spacing=0, anchor="start"):
        self.used.setdefault(font, set()).update(s)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text xml:space="preserve" x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}"{ls} text-anchor="{anchor}">{html.escape(s)}</text>')
        return width(s, font, size, spacing)

    def card(self, x, y, w, h, fill=None, shadow=6, rx=14, grid=True):
        t = self.t
        self.add(f'<rect x="{x+shadow}" y="{y+shadow}" width="{w}" height="{h}" rx="{rx}" fill="{t["border"]}"/>')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill or t["paper"]}"/>')
        if grid:
            self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#grid)"/>')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{t["border"]}" stroke-width="2"/>')

    def logo(self, x, y, name, size=16):
        svg = (LOGOS / f"{name}.svg").read_text()
        if name in MONO_LOGOS or name in SI_COLORS:
            color = self.t["ink"] if name in MONO_LOGOS else SI_COLORS[name]
            svg = re.sub(r'fill="#[0-9a-fA-F]{3,6}"', "", svg)
            svg = svg.replace("<path ", f'<path fill="{color}" ')
        data = base64.b64encode(svg.encode()).decode()
        self.add(f'<image x="{x}" y="{y}" width="{size}" height="{size}" href="data:image/svg+xml;base64,{data}"/>')

    def chip(self, x, y, label, logo, h=28):
        t = self.t
        w = width(label, "G5", 12.5) + (40 if logo else 22)
        self.add(f'<rect x="{x+3}" y="{y+3}" width="{w:.1f}" height="{h}" rx="8" fill="{t["border"]}"/>')
        self.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="8" fill="{t["surface"]}" stroke="{t["border"]}" stroke-width="1.5"/>')
        if logo:
            self.logo(x + 10, y + 6, logo)
        self.text(x + (32 if logo else 11), y + 18.5, label, "G5", 12.5, t["ink"])
        return w

    def chips(self, x, y, items, max_x, gap=10, row_h=40):
        cx, cy = x, y
        for label, logo in items:
            w = width(label, "G5", 12.5) + (40 if logo else 22)
            if cx + w > max_x and cx > x:
                cx, cy = x, cy + row_h
            self.chip(cx, cy, label, logo)
            cx += w + gap
        return cy + row_h

    def render(self, w, h, title):
        t = self.t
        faces = []
        for font, chars in self.used.items():
            opts = subset.Options(); opts.flavor = "woff"; opts.layout_features = ["kern", "liga"]
            ft = TTFont(FONTS / FONT_FILES[font]); sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)) + " "); sub.subset(ft)
            buf = io.BytesIO(); ft.flavor = "woff"; ft.save(buf)
            fam = {"G": "'Space Grotesk'", "M": "'Space Mono'"}[font[0]]
            faces.append(f"@font-face{{font-family:{font};src:url(data:font/woff;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff');}}")
        style = "".join(faces)
        defs = (f'<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
                f'<path d="M40 0V40H0" fill="none" stroke="{t["grid"]}"/></pattern></defs>')
        body = "".join(self.parts)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
                f'<title>{html.escape(title)}</title>{defs}<style>{style}</style>{body}</svg>')


def cover(name, w, h):
    im = Image.open(COVERS / name).convert("RGB")
    r = max(w * 2 / im.width, h * 2 / im.height)
    im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    left, top = 0, 0
    im = im.crop((left, top, left + w * 2, top + h * 2))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=72, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


# ----------------------------------------------------------------------------- PIEZAS
def hero(t):
    c = Canvas(t); H = 354
    c.card(2, 2, W - 10, H - 10)
    c.text(44, 50, HERO["etiqueta"], "M4", 11, t["subtle"], spacing=2)
    c.text(42, 118, HERO["nombre"], "G7", 48, t["ink"])
    c.text(44, 158, HERO["rol"], "G7", 21, t["accent_text"])
    x = 44
    for i, (label, logo) in enumerate(HERO["techs"]):
        if i:
            x += c.text(x + 8, 192, "/", "M4", 13, t["subtle"]) + 16
        c.logo(x, 179, logo); x += 22
        x += c.text(x, 192, label, "M4", 13, t["muted"])
    c.add(f'<line x1="44" y1="220" x2="500" y2="220" stroke="{t["line"]}" stroke-width="1.5"/>')
    c.text(44, 254, "ACTUALMENTE", "M4", 11, t["subtle"], spacing=2)
    c.text(44, 282, HERO["actual_titulo"], "G5", 16, t["ink"])
    c.text(44, 310, HERO["actual_sub"], "G4", 13.5, t["muted"])
    # ventana de código
    wx, wy, ww, wh = 548, 66, 252, 252
    c.card(wx, wy, ww, wh, fill=t["surface"], shadow=5, rx=10, grid=False)
    for i, col in enumerate((t["accent"], t["subtle"], t["subtle"])):
        c.add(f'<circle cx="{wx+20+i*15}" cy="{wy+22}" r="4.5" fill="{col}"/>')
    c.text(wx + 74, wy + 26, HERO["archivo"], "M4", 12, t["muted"])
    c.add(f'<line x1="{wx}" y1="{wy+42}" x2="{wx+ww}" y2="{wy+42}" stroke="{t["line"]}"/>')
    colors = {"k": t["accent_text"], "i": t["ink"], "p": t["ink"], "s": t["muted"]}
    for n, line in enumerate(HERO["codigo"]):
        y = wy + 76 + n * 31
        c.text(wx + 16, y, f"{n+1:02d}", "M4", 12, t["subtle"])
        x = wx + 46
        for kind, s in line:
            x += c.text(x, y, s, "M4", 12, colors[kind])
    return c.render(W, H, "Julian Barman, desarrollador de software")


def boton(t, d):
    c = Canvas(t); w, h = 238, 60
    c.card(2, 2, w - 8, h - 8, fill=t["surface"], shadow=4, rx=10, grid=False)
    c.add(f'<rect x="14" y="14" width="26" height="26" rx="5" fill="{t["accent"]}"/>')
    size = 13 if len(d["icono"]) <= 2 else 10
    c.text(27, 31.5, d["icono"], "M7", size, t["on_accent"], anchor="middle")
    c.text(52, 24, d["titulo"], "M4", 12, t["ink"], spacing=1)
    c.text(52, 40, d["sub"], "G4", 10.5, t["muted"])
    c.add(f'<path d="M206 20 L214 27 L206 34" fill="none" stroke="{t["accent_text"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    return c.render(w, h, d["titulo"])


def cabecera(t, d):
    etiqueta, titulo, derecha = d
    c = Canvas(t); H = 92
    c.card(2, 2, W - 10, H - 12)
    c.text(30, 32, etiqueta, "M4", 11, t["accent_text"], spacing=2)
    c.text(28, 66, titulo, "G7", 26, t["ink"])
    c.text(W - 40, 56, derecha, "M4", 11, t["muted"], spacing=1, anchor="end")
    return c.render(W, H, titulo)


def proyecto(t, d):
    c = Canvas(t); H = 276
    c.card(2, 2, W - 10, H - 10)
    c.text(28, 40, d["num"], "M4", 12, t["accent_text"])
    c.text(74, 40, d["tipo"], "M4", 10.5, t["subtle"], spacing=2)
    c.text(28, 84, d["titulo"], "G7", 26, t["ink"])
    for i, l in enumerate(d["desc"]):
        c.text(28, 116 + i * 20, l, "G4", 14, t["muted"])
    for i, l in enumerate(d["nota"]):
        c.text(28, 172 + i * 18, l, "G4", 12.5, t["accent_text"] if i == 0 else t["muted"])
    c.chips(28, 200, d["chips"], 510)
    tw = width(d["tag"], "M4", 9, 1.5) + 24
    c.add(f'<rect x="28" y="240" width="{tw:.1f}" height="20" rx="4" fill="none" stroke="{t["subtle"]}"/>')
    c.text(40, 253.5, d["tag"], "M4", 9, t["muted"], spacing=1.5)
    # captura
    cx, cy, cw, ch = 540, 32, 262, 196
    c.card(cx, cy, cw, ch, fill=t["surface"], shadow=5, rx=10, grid=False)
    c.add(f'<clipPath id="cap"><rect x="{cx+8}" y="{cy+8}" width="{cw-16}" height="{ch-16}" rx="6"/></clipPath>')
    c.add(f'<image x="{cx+8}" y="{cy+8}" width="{cw-16}" height="{ch-16}" clip-path="url(#cap)" preserveAspectRatio="xMidYMin slice" '
          f'href="data:image/jpeg;base64,{cover(d["captura"], cw-16, ch-16)}"/>')
    return c.render(W, H, d["titulo"])


def stack(t):
    c = Canvas(t)
    y = 128
    rows = []
    for cat, items in STACK:
        probe = Canvas(t); end = probe.chips(220, y, items, W - 50)
        rows.append((cat, items, y)); y = end + 8
    H = y + 30
    c.card(2, 2, W - 10, H - 10)
    c.text(44, 52, "STACK / HERRAMIENTAS", "M4", 11, t["accent_text"], spacing=2)
    c.text(42, 90, "Tecnologías", "G7", 28, t["ink"])
    for cat, items, ry in rows:
        c.text(44, ry + 19, cat.upper(), "M4", 10.5, t["subtle"], spacing=1.5)
        c.chips(220, ry, items, W - 50)
    return c.render(W, H, "Tecnologías")


def footer(t):
    c = Canvas(t); H = 160
    c.card(2, 2, W - 10, H - 10)
    c.text(32, 42, FOOTER["etiqueta"], "M4", 11, t["accent_text"], spacing=2)
    c.text(30, 88, FOOTER["titulo"], "G7", 27, t["ink"])
    c.text(32, 118, FOOTER["sub"], "G4", 14, t["muted"])
    # monograma
    mx, my = 712, 38
    c.card(mx, my, 72, 72, fill=t["accent"], shadow=5, rx=10, grid=False)
    c.text(mx + 36, my + 46, "JN", "G7", 28, t["on_accent"], anchor="middle")
    return c.render(W, H, "Contacto")


def main():
    jobs = {"hero": hero, "stack": stack, "footer": footer}
    jobs.update({k: (lambda t, d=d: boton(t, d)) for k, d in BOTONES.items()})
    jobs.update({k: (lambda t, d=d: cabecera(t, d)) for k, d in CABECERAS.items()})
    jobs.update({k: (lambda t, d=d: proyecto(t, d)) for k, d in PROYECTOS.items()})
    for name, fn in jobs.items():
        for mode, t in THEMES.items():
            (OUT / f"{name}-{mode}.svg").write_text(fn(t), encoding="utf-8")
    print(f"{len(jobs) * 2} SVG generados en {OUT}")


if __name__ == "__main__":
    main()

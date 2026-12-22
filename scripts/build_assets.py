"""Draws the profile README graphics (light and dark) into assets/.

    pip install fonttools uharfbuzz
    python scripts/build_assets.py

Text is converted to outlines, because GitHub does not load web fonts in images.
Font: Archivo, under the SIL Open Font License.
"""
import io
import math
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

TEAL, MINT, CORAL, INK = "#0B4A41", "#2FEFD6", "#FF7A59", "#0C1F1B"

THEMES = {
    "light": dict(paper="#EAF5F2", ink=INK, muted="#48625C", line="#C3DAD4", wire=TEAL,
                  tag="#0B6456", box="#FFFFFF", button=TEAL, button_ink="#FFFFFF"),
    "dark": dict(paper=TEAL, ink="#FFFFFF", muted="#B4D6CF", line="#1D6A5E", wire=MINT,
                 tag=MINT, box="#0C1F1B", button=MINT, button_ink=INK),
}


class Font:
    def __init__(self, name):
        tt = TTFont(ROOT / "scripts" / "fonts" / f"{name}.woff")
        tt.flavor = None
        raw = io.BytesIO()
        tt.save(raw)
        self.glyphs, self.order = tt.getGlyphSet(), tt.getGlyphOrder()
        self.upem = tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(raw.getvalue()))

    def outline(self, text, x, y, size, anchor="start", track=0):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        k = size / self.upem
        width = sum(p.x_advance * k + track * size for p in buf.glyph_positions)
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            shift = (k, 0, 0, -k, x + pos.x_offset * k, y - pos.y_offset * k)
            self.glyphs[self.order[info.codepoint]].draw(TransformPen(pen, shift))
            x += pos.x_advance * k + track * size
        return pen.getCommands(), width


FONTS = {n: Font(n) for n in ("head", "body", "medium")}


def text(s, x, y, size, fill, font="body", anchor="start", track=0):
    d, _ = FONTS[font].outline(s, x, y, size, anchor, track)
    return f'<path fill="{fill}" d="{d}"/>'


def width_of(s, size, font="body", track=0):
    return FONTS[font].outline(s, 0, 0, size, track=track)[1]


def svg(w, h, label, body, style=""):
    css = f"<style>{style}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if style else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{css}{body}</svg>\n')


def panel(w, h, t):
    return f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="4" fill="{t["paper"]}" stroke="{t["line"]}"/>'


# --- header: one phone call, looping -----------------------------------------

LOOP = 9  # seconds


def window(name, start, end, off, on, prop="opacity", fade=2):
    """Keyframes that hold `on` between two percentages of the loop."""
    return (f"@keyframes {name}{{0%,{max(start - fade, 0)}%{{{prop}:{off}}}{start}%,{end}%{{{prop}:{on}}}"
            f"{min(end + fade, 100)}%,100%{{{prop}:{off}}}}}")


# Loudness of the two spoken lines, measured from the audio behind the banners.
CALLER = [32, 91, 87, 96, 96, 79, 61, 4, 78, 100, 76, 4, 30, 13, 32, 61, 64, 58, 48,
          44, 31, 78, 63, 66, 54, 97, 77, 50, 2, 0, 44, 64, 65, 52, 40, 29, 25, 18]
AGENT = [52, 92, 92, 100, 82, 80, 76, 37, 20, 11, 2, 9, 30, 62, 94, 81, 89, 91, 30,
         15, 45, 87, 100, 96, 100, 91, 50, 15, 6, 5, 6, 2, 0, 0, 13, 10, 5, 3]


def waveform(x, y, levels, colour, cls):
    bars = "".join(
        f'<rect x="{x + i * 6}" y="{y - max(3, v * .74) / 2:.1f}" width="4" height="{max(3, v * .74):.1f}" rx="1" '
        f'style="animation-delay:-{i * 7 % 10 / 10}s"/>' for i, v in enumerate(levels))
    return f'<g class="{cls}" fill="{colour}"><g class="bars">{bars}</g></g>'


def header():
    w, h, mid, white = 860, 380, 262, "#FFFFFF"
    style = (
        ".bars rect{transform-box:fill-box;transform-origin:center;animation:talk .5s ease-in-out infinite alternate}"
        "@keyframes talk{from{transform:scaleY(.55)}to{transform:scaleY(1)}}"
        + window("heard", 3, 32, .55, 1) + window("spoken", 62, 95, .55, 1)
        + window("s1", 35, 42, 0, 1) + window("s2", 45, 52, 0, 1) + window("s3", 55, 62, 0, 1)
        + f".heard{{animation:heard {LOOP}s linear infinite}}.spoken{{animation:spoken {LOOP}s linear infinite}}"
        + "".join(f".s{i}{{opacity:0;animation:s{i} {LOOP}s linear infinite}}" for i in (1, 2, 3))
    )
    b = [
        f'<rect width="{w}" height="{h}" rx="6" fill="{TEAL}"/>',
        text("Ali Ahmed", 37, 104, 88, white, "head", track=-.02),
        text("AI Engineer (Voice AI & Agents)", 41, 152, 27, white, "medium"),
        f'<path d="M0 {mid}H40" stroke="{CORAL}" stroke-width="2"/>',
        f'<path d="M820 {mid}H{w}" stroke="{MINT}" stroke-width="2"/>',
        waveform(41, mid, CALLER, CORAL, "heard"), waveform(593, mid, AGENT, MINT, "spoken"),
        '<g class="heard">', text("Can I book Tuesday at ten?", 41, 336, 19, CORAL, "medium"), "</g>",
        '<g class="spoken">', text("Done. You’re booked.", 593, 336, 19, MINT, "medium"), "</g>",
    ]
    for i, name in enumerate(["STT", "LLM", "TTS"], 1):
        cx = 351 + (i - 1) * 90
        b += [f'<path d="M{cx - 59} {mid}h28m-7-6l7 6l-7 6" fill="none" stroke="{white}" stroke-width="2"/>',
              text(name, cx, mid + 7, 20, white, "medium", "middle"),
              f'<g class="s{i}"><rect x="{cx - 30}" y="{mid - 19}" width="60" height="38" rx="4" fill="{white}"/>',
              text(name, cx, mid + 7, 20, TEAL, "medium", "middle"), "</g>"]
    b.append(f'<path d="M557 {mid}h28m-7-6l7 6l-7 6" fill="none" stroke="{white}" stroke-width="2"/>')
    return svg(w, h, "Ali Ahmed, AI Engineer (Voice AI & Agents). A looping phone call: the caller asks to book "
               "Tuesday at ten, speech to text, a language model and text to speech run in turn, and the agent "
               "says it is booked.", "".join(b), style)


# --- small pieces ------------------------------------------------------------

def heading(label, t):
    """Section title with a small burst of speech in front."""
    w = math.ceil(width_of(label, 24, "head")) + 48
    bars = "".join(f'<rect x="{i * 7}" y="{17 - v / 2}" width="4" height="{v}" rx="1" fill="{c}"/>'
                   for i, (v, c) in enumerate([(10, CORAL), (26, CORAL), (16, CORAL), (22, t["wire"]), (8, t["wire"])]))
    return svg(w, 34, label, bars + text(label, 46, 25.5, 24, t["ink"], "head"))


def button(label, primary, t):
    w = math.ceil(width_of(label, 16, "medium")) + 34
    fill, ink, edge = (t["button"], t["button_ink"], t["button"]) if primary else (t["paper"], t["ink"], t["line"])
    return svg(w, 38, label, f'<rect x=".5" y=".5" width="{w - 1}" height="37" rx="4" fill="{fill}" stroke="{edge}"/>'
               + text(label, w / 2, 24.5, 16, ink, "medium", "middle"))


def certificate(w, issuer, lines, t):
    b = [panel(w, 132, t), text(issuer, 20, 32, 15, t["muted"])]
    b += [text(s, 20, 60 + i * 23, 19, t["ink"], "medium") for i, s in enumerate(lines)]
    b += [text("Verify", 20, 115, 15, t["tag"], "medium"),
          f'<path d="M70 114l7-7m-6 0h6v6" fill="none" stroke="{t["tag"]}" stroke-width="1.7"/>']
    return svg(w, 132, f"{' '.join(lines)}, {issuer}. Verify certificate.", "".join(b))


def art_logiflow(t):
    """A shipping document fanning out into the app's six AI tools."""
    b = [f'<rect x="30" y="32" width="92" height="120" rx="3" fill="{t["box"]}" stroke="{t["ink"]}" stroke-width="1.5"/>']
    for i, n in enumerate([44, 64, 56, 64, 38, 60, 50]):
        b.append(f'<path d="M44 {52 + i * 13}h{n}" stroke="{CORAL if i in (0, 4) else t["muted"]}" '
                 f'stroke-width="{4 if i == 0 else 2}" opacity="{1 if i in (0, 4) else .55}"/>')
    for i, s in enumerate(["document chat", "contract review", "shipment risk",
                           "route planning", "document drafts", "assistant"]):
        y = 25 + i * 27
        b += [f'<path d="M122 92C170 92 170 {y} 214 {y}" fill="none" stroke="{t["wire"]}" stroke-width="1.5"/>',
              f'<circle cx="214" cy="{y}" r="4" fill="{t["wire"]}"/>', text(s, 228, y + 5.5, 17, t["ink"])]
    return "".join(b)


def art_depot(t):
    """A container yard with one box being lifted into its slot."""
    b = [f'<path d="M24 162H384" stroke="{t["ink"]}" stroke-width="1.5"/>',
         f'<path d="M50 162V22H358V162M50 34H358" fill="none" stroke="{t["muted"]}" stroke-width="1.5"/>']

    def box(x, y, hot=False):
        fill, ink = (CORAL, INK) if hot else (t["box"], t["ink"])
        ribs = "".join(f"M{x + 10 + i * 9} {y + 6}v18" for i in range(7))
        return (f'<rect x="{x}" y="{y}" width="74" height="30" fill="{fill}" stroke="{ink}" stroke-width="1.5"/>'
                f'<path d="{ribs}" stroke="{ink}" opacity=".45"/>')

    for col, n in enumerate([3, 2, 1]):
        b += [box(66 + col * 78, 132 - r * 30) for r in range(n)]
    b += [f'<g class="lift"><path d="M317 34V60M300 72L317 60L334 72" fill="none" stroke="{t["ink"]}" stroke-width="1.5"/>',
          box(280, 72, True), "</g>"]
    return "".join(b)


def art_voice_agent(t):
    """The caller's voice turning into a booked slot in a calendar."""
    b = [f'<rect x="{26 + i * 7}" y="{92 - v / 2}" width="4.5" height="{v}" rx="1" fill="{CORAL}"/>'
         for i, v in enumerate([12, 46, 70, 58, 24, 8, 40, 64, 52, 30, 60, 78, 44, 18, 34, 26, 10])]
    b.append(f'<path d="M156 92h34m-8-7l8 7l-8 7" fill="none" stroke="{t["wire"]}" stroke-width="2"/>')
    b.append(f'<rect x="206" y="24" width="176" height="136" rx="3" fill="{t["box"]}" stroke="{t["ink"]}" stroke-width="1.5"/>')
    for col, day in enumerate(["Mon", "Tue", "Wed", "Thu"]):
        x = 214 + col * 41
        b.append(text(day, x + 18, 46, 14, t["ink"], "medium", "middle"))
        for row in range(4):
            y = 56 + row * 25
            if (col, row) == (1, 1):
                b.append(f'<g class="book"><rect x="{x}" y="{y}" width="37" height="20" rx="2" fill="{MINT}" stroke="{INK}"/>'
                         f'<path d="M{x + 12} {y + 10}l5 5l9-10" fill="none" stroke="{INK}" stroke-width="2.2"/></g>')
            else:
                taken = (col, row) in {(0, 0), (0, 2), (2, 1), (2, 3), (3, 0)}
                b.append(f'<rect x="{x}" y="{y}" width="37" height="20" rx="2" fill="{t["line"]}" opacity="{1 if taken else .4}"/>')
    return "".join(b)


VOICE_AGENT = ("Voice Agent Demo", "Python · Pipecat · FastAPI · Deepgram · Groq")
BOOKING = (".book{transform-box:fill-box;transform-origin:center;animation:book 5s ease-out infinite}"
           "@keyframes book{0%,20%{transform:scale(0)}28%{transform:scale(1.15)}33%,100%{transform:none}}")


def voice_agent_wide(t):
    w, h, x = 820, 186, 430
    name, stack = VOICE_AGENT
    blurb = ["Takes a spoken call in the browser, checks", "a calendar, books the slot and shows how", "long each reply took."]
    b = [panel(w, h, t), art_voice_agent(t), f'<path d="M408 1V{h - 1}" stroke="{t["line"]}"/>',
         text(name, x, 45, 21, t["ink"], "head")]
    b += [text(s, x, 74 + i * 22, 16.5, t["muted"]) for i, s in enumerate(blurb)]
    b.append(text(stack, x, 158, 15, t["tag"], "medium"))
    return svg(w, h, f"{name}. {' '.join(blurb)} {stack}.", "".join(b), BOOKING)


def project(name, blurb, stack, art, t, style=""):
    w, h = 408, 330
    b = [panel(w, h, t), art(t), f'<path d="M1 184H{w - 1}" stroke="{t["line"]}"/>',
         text(name, 20, 219, 21, t["ink"], "head")]
    b += [text(s, 20, 247 + i * 22, 16.5, t["muted"]) for i, s in enumerate(blurb)]
    b.append(text(stack, 20, 308, 15, t["tag"], "medium"))
    return svg(w, h, f"{name}. {' '.join(blurb)} {stack}.", "".join(b), style)


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header(), encoding="utf-8")
    for theme, t in THEMES.items():
        pieces = {
            "h-build": heading("What I build", t),
            "h-work": heading("Selected work", t),
            "h-experience": heading("Experience", t),
            "h-certifications": heading("Certifications", t),
            "h-stack": heading("Stack", t),
            "link-portfolio": button("Portfolio", True, t),
            "link-linkedin": button("LinkedIn", False, t),
            "link-email": button("Email", False, t),
            "link-x": button("X", False, t),
            "cert-claude-code": certificate(268, "Anthropic", ["Claude Code", "in Action"], t),
            "cert-claude-api": certificate(268, "Anthropic", ["Building with the", "Claude API"], t),
            "cert-mcp": certificate(268, "Anthropic", ["Model Context Protocol:", "Advanced Topics"], t),
            "cert-adk": certificate(408, "Google Cloud", ["Engineer AI Agents with", "Agent Development Kit (ADK)"], t),
            "cert-agents": certificate(408, "Hugging Face", ["Hugging Face", "Agents Course"], t),
            "work-voice-agent": voice_agent_wide(t),
            "work-voice-agent-small": project(
                VOICE_AGENT[0], ["Takes a spoken call in the browser, checks a", "calendar, books the slot and times each reply."],
                VOICE_AGENT[1], art_voice_agent, t, BOOKING),
            "work-logiflow": project(
                "LogiFlow", ["Freight platform with six LLM tools that read", "documents, review contracts and flag risk."],
                "Next.js · TypeScript · Genkit · Gemini", art_logiflow, t),
            "work-gct": project(
                "Gulf Container Terminal", ["Depot software used every day: tracking,", "EIRs, gate control, invoicing and reports."],
                "Next.js · Node.js · PostgreSQL", art_depot, t,
                ".lift{animation:lift 5s ease-in-out infinite alternate}"
                "@keyframes lift{0%,15%{transform:none}85%,100%{transform:translateY(-8px)}}"),
        }
        for name, content in pieces.items():
            (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()

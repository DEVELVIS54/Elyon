"""Moteur de rendu des CV (ReportLab).

La mise en page est pilotée par une « fiche de style » : celle d'un thème
analysé par l'IA (CVTheme.design_spec) ou celle d'un modèle intégré
(cvgen.presets). Trois archétypes sont disponibles :

- single-column : en-tête typographique, sections sur toute la largeur ;
- sidebar       : colonne latérale colorée (photo, contact, compétences) ;
- header-band   : grand bandeau de couleur en tête de la première page.
"""
import io
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from PIL import ImageDraw
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, FrameBreak,
                                KeepTogether, NextPageTemplate, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

from .presets import get_preset

PAGE_W, PAGE_H = A4

# (corps, gras, titres)
FONT_MAP = {
    'modern': ('Helvetica', 'Helvetica-Bold', 'Helvetica-Bold'),
    'classic': ('Times-Roman', 'Times-Bold', 'Times-Bold'),
    'technical': ('Helvetica', 'Helvetica-Bold', 'Courier-Bold'),
    'bold': ('Helvetica', 'Helvetica-Bold', 'Helvetica-Bold'),
}

SPACING_MULTIPLIER = {'compact': 0.75, 'comfortable': 1.0, 'spacious': 1.3}

MONTHS_FR = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.',
             'août', 'sept.', 'oct.', 'nov.', 'déc.']

WHITE = colors.white
INK = colors.HexColor('#1F2328')
MUTED = colors.HexColor('#5B6270')
HAIRLINE = colors.HexColor('#E3E6EB')
TRACK = colors.HexColor('#E5E7EB')
BULLET_MARKERS = ('-', '•', '*', '–')


# --------------------------------------------------------------------------
# Couleurs
# --------------------------------------------------------------------------

def _hex(value, fallback):
    try:
        return colors.HexColor(value)
    except Exception:
        return colors.HexColor(fallback)


def _lum(c):
    def ch(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red) + 0.7152 * ch(c.green) + 0.0722 * ch(c.blue)


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _darken(c, factor):
    return colors.Color(c.red * factor, c.green * factor, c.blue * factor)


def _mix(c, other, t):
    return colors.Color(c.red + (other.red - c.red) * t,
                        c.green + (other.green - c.green) * t,
                        c.blue + (other.blue - c.blue) * t)


# --------------------------------------------------------------------------
# Texte
# --------------------------------------------------------------------------

def _t(value):
    """Échappe le texte utilisateur pour les Paragraph ReportLab."""
    return escape(str(value or '')).replace('\n', '<br/>')


def _fr_date(d):
    return f"{MONTHS_FR[d.month - 1]} {d.year}" if d else ''


def _period(start, end, current=False, open_label="aujourd'hui"):
    end_label = open_label if (current or not end) else _fr_date(end)
    return f"{_fr_date(start)} – {end_label}"


def _clean_url(url):
    for prefix in ('https://', 'http://', 'www.'):
        if url.startswith(prefix):
            url = url[len(prefix):]
    return url.rstrip('/')


# --------------------------------------------------------------------------
# Fiche de style
# --------------------------------------------------------------------------

def _resolve_spec(profile):
    theme = getattr(profile, 'cv_theme', None)
    spec = dict(get_preset(getattr(profile, 'cv_preset', '')))
    if theme:
        if not theme.is_analyzed and theme.reference_image:
            try:
                theme.analyze()
            except Exception:
                pass
        if theme.design_spec:
            spec.update({k: v for k, v in theme.design_spec.items() if v})

    palette = [p for p in (spec.get('palette') or []) if isinstance(p, str)]
    accent = _hex(palette[0] if palette else '#E8231A', '#E8231A')
    custom = getattr(profile, 'cv_accent', '')
    if custom and not theme:
        accent = _hex(custom, '#E8231A')

    dark = _hex(palette[1], '#1F2A37') if len(palette) > 1 else colors.HexColor('#1F2A37')
    if _contrast(dark, WHITE) < 4.5:
        dark = _darken(accent, 0.32)

    # Couleur des titres sur fond blanc : l'accent seulement s'il reste lisible
    heading = accent if _contrast(accent, WHITE) >= 3 else _darken(accent, 0.55)
    band = accent if _contrast(accent, WHITE) >= 4.5 else dark

    body_font, bold_font, heading_font = FONT_MAP.get(spec.get('typography_mood'), FONT_MAP['modern'])
    return {
        'archetype': spec.get('layout_archetype', 'sidebar'),
        'mood': spec.get('typography_mood', 'modern'),
        'accent': accent,
        'dark': dark,
        'heading': heading,
        'band': band,
        'body_font': body_font,
        'bold_font': bold_font,
        'heading_font': heading_font,
        'm': SPACING_MULTIPLIER.get(spec.get('spacing'), 1.0),
        'photo': _round_photo(profile),
    }


def _round_photo(profile):
    """Photo recadrée en carré puis découpée en cercle (PNG avec transparence)."""
    if not getattr(profile, 'photo', None):
        return None
    try:
        profile.photo.open('rb')
        try:
            data = profile.photo.read()
        finally:
            profile.photo.close()
        img = PILImage.open(io.BytesIO(data)).convert('RGB')
        side = min(img.size)
        left, top = (img.width - side) // 2, (img.height - side) // 2
        img = img.crop((left, top, left + side, top + side)).resize((480, 480))
        mask = PILImage.new('L', (480, 480), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 479, 479), fill=255)
        out = PILImage.new('RGBA', (480, 480), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask)
        buf = io.BytesIO()
        out.save(buf, format='PNG')
        buf.seek(0)
        return ImageReader(buf)
    except Exception:
        return None


# --------------------------------------------------------------------------
# Éléments graphiques
# --------------------------------------------------------------------------

class SectionTitle(Flowable):
    """Titre de section : capitales espacées + trait d'accent + filet."""

    def __init__(self, text, font, color, accent, line=HAIRLINE, size=10, space_before=14):
        super().__init__()
        self.text, self.font, self.color = text.upper(), font, color
        self.accent, self.line, self.size = accent, line, size
        self.space_before = space_before

    def wrap(self, aw, ah):
        self.aw = aw
        self.height = self.space_before + self.size + 9
        return aw, self.height

    def draw(self):
        c = self.canv
        text = c.beginText(0, 7)
        text.setFont(self.font, self.size)
        text.setFillColor(self.color)
        text.setCharSpace(1.1)
        text.textOut(self.text)
        c.drawText(text)
        c.setLineWidth(0.6)
        c.setStrokeColor(self.line)
        c.line(0, 0.5, self.aw, 0.5)
        c.setLineWidth(2.2)
        c.setStrokeColor(self.accent)
        c.line(0, 0.5, 16 * mm, 0.5)


class SkillBar(Flowable):
    """Nom de compétence + jauge de niveau (1 à 5)."""

    def __init__(self, name, level, font, text_color, track, fill, size=9):
        super().__init__()
        self.name, self.font, self.size = name, font, size
        self.level = max(1, min(5, int(level or 3)))
        self.text_color, self.track, self.fill = text_color, track, fill

    def wrap(self, aw, ah):
        self.aw = aw
        self.height = self.size + 11
        return aw, self.height

    def draw(self):
        c = self.canv
        name = self.name
        while len(name) > 1 and stringWidth(name, self.font, self.size) > self.aw:
            name = name[:-2] + '…'
        c.setFont(self.font, self.size)
        c.setFillColor(self.text_color)
        c.drawString(0, 8, name)
        c.setFillColor(self.track)
        c.roundRect(0, 0, self.aw, 3.2, 1.6, stroke=0, fill=1)
        c.setFillColor(self.fill)
        c.roundRect(0, 0, self.aw * self.level / 5, 3.2, 1.6, stroke=0, fill=1)


class _PhotoFlowable(Flowable):
    def __init__(self, image, size, ring):
        super().__init__()
        self.image, self.size, self.ring = image, size, ring

    def wrap(self, aw, ah):
        return self.size + 3 * mm, self.size + 3 * mm

    def draw(self):
        c = self.canv
        half = self.size / 2 + 1.5 * mm
        c.setFillColor(self.ring)
        c.circle(half, half, half, stroke=0, fill=1)
        c.drawImage(self.image, 1.5 * mm, 1.5 * mm, self.size, self.size, mask='auto')


# --------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------

def _styles(r, on_dark=False):
    m = r['m']
    big = 30 if r['mood'] == 'bold' else 26
    text = WHITE if on_dark else INK
    soft = colors.HexColor('#D5DAE1') if on_dark else MUTED
    return {
        'name': ParagraphStyle('name', fontName=r['bold_font'], fontSize=big, leading=big * 1.08,
                               textColor=text, spaceAfter=4),
        'role': ParagraphStyle('role', fontName=r['body_font'], fontSize=12.5, leading=16,
                               textColor=soft if on_dark else r['heading'], spaceAfter=2),
        'body': ParagraphStyle('body', fontName=r['body_font'], fontSize=9.6, leading=14 * max(0.95, min(m, 1.1)),
                               textColor=text),
        'entry': ParagraphStyle('entry', fontName=r['bold_font'], fontSize=10.5, leading=13.5,
                                textColor=text),
        'org': ParagraphStyle('org', fontName=r['body_font'], fontSize=9.6, leading=13,
                              textColor=soft if on_dark else r['heading']),
        'date': ParagraphStyle('date', fontName=r['body_font'], fontSize=8.8, leading=13.5,
                               textColor=soft, alignment=TA_RIGHT),
        'bullet': ParagraphStyle('bullet', fontName=r['body_font'], fontSize=9.4, leading=13.2,
                                 textColor=text, leftIndent=10, bulletIndent=1, bulletFontSize=8,
                                 bulletColor=r['accent']),
        'small': ParagraphStyle('small', fontName=r['body_font'], fontSize=8.8, leading=12.5,
                                textColor=soft, wordWrap='CJK'),
        'label': ParagraphStyle('label', fontName=r['bold_font'], fontSize=7.6, leading=10,
                                textColor=soft),
        'value': ParagraphStyle('value', fontName=r['body_font'], fontSize=9, leading=12.5,
                                textColor=text, wordWrap='CJK', spaceAfter=6),
    }


def _title(text, r, on_dark=False, first=False):
    color = WHITE if on_dark else r['heading']
    accent = r['accent'] if not on_dark or _contrast(r['accent'], r['dark']) >= 2 else WHITE
    line = colors.Color(1, 1, 1, alpha=0.18) if on_dark else HAIRLINE
    return SectionTitle(text, r['heading_font'], color, accent, line=line,
                        space_before=0 if first else 15 * r['m'])


# --------------------------------------------------------------------------
# Blocs de contenu
# --------------------------------------------------------------------------

def _description(text, s):
    """Une ligne commençant par « - », « • » ou « * » devient une puce."""
    flow = []
    for raw in (text or '').splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(BULLET_MARKERS):
            flow.append(Paragraph(_t(line.lstrip(''.join(BULLET_MARKERS)).strip()), s['bullet'], bulletText='•'))
        else:
            flow.append(Paragraph(_t(line), s['body']))
    return flow


def _entry(title, org, period, description, s, width, r):
    head = Table([[Paragraph(_t(title), s['entry']), Paragraph(_t(period), s['date'])]],
                 colWidths=[width - 38 * mm, 38 * mm])
    head.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    block = [head]
    if org:
        block.append(Paragraph(_t(org), s['org']))
    block.append(Spacer(1, 3))
    block += _description(description, s)
    block.append(Spacer(1, 9 * r['m']))
    return block


def _section(title_flowable, items):
    """Garde le titre avec la première entrée (pas de titre orphelin en bas de page)."""
    if not items:
        return []
    first, rest = items[0], items[1:]
    return [KeepTogether([title_flowable, Spacer(1, 7)] + first)] + [f for item in rest for f in item]


def _experience_items(profile, s, width, r):
    items = []
    for exp in profile.experiences.all():
        org = ' · '.join(b for b in [exp.company, exp.location] if b)
        items.append(_entry(exp.title, org, _period(exp.start_date, exp.end_date, exp.is_current),
                            exp.description, s, width, r))
    return items


def _education_items(profile, s, width, r):
    items = []
    for edu in profile.educations.all():
        items.append(_entry(edu.degree, edu.school, _period(edu.start_date, edu.end_date, open_label='en cours'),
                            edu.description, s, width, r))
    return items


def _skills_grid(profile, r, width, cols=3):
    skills = list(profile.skills.all())
    if not skills:
        return None
    bars = [SkillBar(sk.name, sk.level, r['body_font'], INK, TRACK, r['accent']) for sk in skills]
    rows = [bars[i:i + cols] for i in range(0, len(bars), cols)]
    rows[-1] += [''] * (cols - len(rows[-1]))
    table = Table(rows, colWidths=[width / cols] * cols)
    table.setStyle(TableStyle([
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 14),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    return table


def _links_para(profile, s):
    links = profile.social_links.all()
    if not links:
        return None
    return [Paragraph(f'<b>{_t(l.get_platform_display())}</b>&nbsp;&nbsp;'
                      f'<link href="{escape(l.url)}">{_t(_clean_url(l.url))}</link>', s['small'])
            for l in links]


def _main_sections(profile, r, s, width, with_skills=True, with_links=True):
    flow = []
    first = True
    if profile.bio:
        flow += [_title('Profil', r, first=first), Spacer(1, 7), Paragraph(_t(profile.bio), s['body'])]
        first = False
    exp = _experience_items(profile, s, width, r)
    if exp:
        flow += _section(_title('Expériences professionnelles', r, first=first), exp)
        first = False
    edu = _education_items(profile, s, width, r)
    if edu:
        flow += _section(_title('Formation', r, first=first), edu)
        first = False
    if with_skills:
        grid = _skills_grid(profile, r, width)
        if grid:
            flow += [KeepTogether([_title('Compétences', r, first=first), Spacer(1, 8), grid])]
            first = False
    if with_links:
        links = _links_para(profile, s)
        if links:
            flow += [KeepTogether([_title('Liens', r, first=first), Spacer(1, 7)] + links)]
    return flow


def _contact_line(profile, s):
    bits = [b for b in [profile.email_public, profile.phone, profile.location, profile.availability] if b]
    if not bits:
        return None
    return Paragraph('&nbsp;&nbsp;|&nbsp;&nbsp;'.join(_t(b) for b in bits), s['small'])


def _no_pad():
    return {'leftPadding': 0, 'rightPadding': 0, 'topPadding': 0, 'bottomPadding': 0}


def _doc(buffer, profile):
    name = profile.full_name or profile.user.username
    return BaseDocTemplate(buffer, pagesize=A4, title=f"CV – {name}", author=name,
                           leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0)


# --------------------------------------------------------------------------
# Archétypes
# --------------------------------------------------------------------------

def _build_sidebar(buffer, profile, r):
    side_w = 66 * mm
    pad = 10 * mm
    main_x = side_w + 11 * mm
    main_w = PAGE_W - main_x - 14 * mm
    photo_h = 38 * mm if r['photo'] else 0
    side_top = PAGE_H - 14 * mm - (photo_h + 9 * mm if photo_h else 0)

    def paint_side(c, doc, first):
        c.saveState()
        c.setFillColor(r['dark'])
        c.rect(0, 0, side_w, PAGE_H, stroke=0, fill=1)
        c.setFillColor(r['accent'])
        c.rect(side_w, 0, 1.6 * mm, PAGE_H, stroke=0, fill=1)
        if first and r['photo']:
            x = (side_w - photo_h) / 2
            y = PAGE_H - 14 * mm - photo_h
            c.setFillColor(r['accent'])
            c.circle(x + photo_h / 2, y + photo_h / 2, photo_h / 2 + 1.6 * mm, stroke=0, fill=1)
            c.drawImage(r['photo'], x, y, photo_h, photo_h, mask='auto')
        c.restoreState()

    first_tpl = PageTemplate(id='first', frames=[
        Frame(pad, 14 * mm, side_w - 2 * pad, side_top - 14 * mm, id='side', **_no_pad()),
        Frame(main_x, 14 * mm, main_w, PAGE_H - 30 * mm, id='main', **_no_pad()),
    ], onPage=lambda c, d: paint_side(c, d, True))
    later_tpl = PageTemplate(id='later', frames=[
        Frame(main_x, 14 * mm, main_w, PAGE_H - 30 * mm, id='main2', **_no_pad()),
    ], onPage=lambda c, d: paint_side(c, d, False))

    sd = _styles(r, on_dark=True)
    s = _styles(r)

    side = [NextPageTemplate('later')]
    contact = [(lbl, val) for lbl, val in [('E-mail', profile.email_public), ('Téléphone', profile.phone),
                                            ('Localisation', profile.location)] if val]
    first = True
    if contact:
        side += [_title('Contact', r, on_dark=True, first=True), Spacer(1, 8)]
        for lbl, val in contact:
            side += [Paragraph(lbl.upper(), sd['label']), Paragraph(_t(val), sd['value'])]
        first = False
    skills = list(profile.skills.all())
    if skills:
        side += [_title('Compétences', r, on_dark=True, first=first), Spacer(1, 8)]
        track = colors.Color(1, 1, 1, alpha=0.22)
        fill = r['accent'] if _contrast(r['accent'], r['dark']) >= 1.8 else WHITE
        side += [SkillBar(sk.name, sk.level, r['body_font'], WHITE, track, fill) for sk in skills]
        first = False
    links = profile.social_links.all()
    if links:
        side += [_title('Liens', r, on_dark=True, first=first), Spacer(1, 8)]
        for l in links:
            side += [Paragraph(_t(l.get_platform_display()).upper(), sd['label']),
                     Paragraph(f'<link href="{escape(l.url)}">{_t(_clean_url(l.url))}</link>', sd['value'])]
        first = False
    if profile.availability:
        side += [_title('Disponibilité', r, on_dark=True, first=first), Spacer(1, 8),
                 Paragraph(_t(profile.availability), sd['value'])]

    main = [Paragraph(_t(profile.full_name or profile.user.username), s['name'])]
    if profile.profession:
        main.append(Paragraph(_t(profile.profession), s['role']))
    main.append(Spacer(1, 16 * r['m']))
    main += _main_sections(profile, r, s, main_w, with_skills=False, with_links=False)

    doc = _doc(buffer, profile)
    doc.addPageTemplates([first_tpl, later_tpl])
    doc.build(side + [FrameBreak()] + main)


def _build_header_band(buffer, profile, r):
    margin = 17 * mm
    band_h = 52 * mm if r['photo'] else 46 * mm
    width = PAGE_W - 2 * margin
    sd = _styles(r, on_dark=True)
    s = _styles(r)

    def paint_band(c, doc):
        c.saveState()
        c.setFillColor(r['band'])
        c.rect(0, PAGE_H - band_h, PAGE_W, band_h, stroke=0, fill=1)
        c.setFillColor(_mix(r['band'], WHITE, 0.3))
        c.rect(0, PAGE_H - band_h, PAGE_W, 1.6 * mm, stroke=0, fill=1)
        text_w = width - (42 * mm if r['photo'] else 0)
        block = [Paragraph(_t(profile.full_name or profile.user.username), sd['name'])]
        if profile.profession:
            block.append(Paragraph(_t(profile.profession), sd['role']))
        contact = _contact_line(profile, sd)
        if contact:
            block.append(contact)
        heights = [p.wrap(text_w, band_h)[1] + p.getSpaceAfter() for p in block]
        y = PAGE_H - band_h / 2 + sum(heights) / 2
        for p, h in zip(block, heights):
            y -= h
            p.drawOn(c, margin, y + p.getSpaceAfter())
        if r['photo']:
            size = 34 * mm
            x = PAGE_W - margin - size
            py = PAGE_H - band_h / 2 - size / 2
            c.setFillColor(WHITE)
            c.circle(x + size / 2, py + size / 2, size / 2 + 1.2 * mm, stroke=0, fill=1)
            c.drawImage(r['photo'], x, py, size, size, mask='auto')
        c.restoreState()

    first_tpl = PageTemplate(id='first', frames=[
        Frame(margin, 15 * mm, width, PAGE_H - band_h - 25 * mm, **_no_pad())], onPage=paint_band)
    later_tpl = PageTemplate(id='later', frames=[
        Frame(margin, 15 * mm, width, PAGE_H - 30 * mm, **_no_pad())])

    doc = _doc(buffer, profile)
    doc.addPageTemplates([first_tpl, later_tpl])
    doc.build([NextPageTemplate('later')] + _main_sections(profile, r, s, width))


def _build_single_column(buffer, profile, r):
    margin = 20 * mm
    width = PAGE_W - 2 * margin
    s = _styles(r)

    ident = [Paragraph(_t(profile.full_name or profile.user.username), s['name'])]
    if profile.profession:
        ident.append(Paragraph(_t(profile.profession), s['role']))
    contact = _contact_line(profile, s)
    if contact:
        ident += [Spacer(1, 4), contact]

    if r['photo']:
        size = 30 * mm
        header = Table([[ident, _PhotoFlowable(r['photo'], size, r['accent'])]],
                       colWidths=[width - size - 6 * mm, size + 6 * mm])
    else:
        header = Table([[ident]], colWidths=[width])
    header.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (-1, 0), (-1, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LINEBELOW', (0, 0), (-1, 0), 2.2, r['accent']),
    ]))

    def paint(c, doc):
        c.saveState()
        c.setFillColor(r['accent'])
        c.rect(0, PAGE_H - 5 * mm, PAGE_W, 5 * mm, stroke=0, fill=1)
        c.restoreState()

    tpl = PageTemplate(id='page', frames=[Frame(margin, 16 * mm, width, PAGE_H - 36 * mm, **_no_pad())],
                       onPage=paint)
    doc = _doc(buffer, profile)
    doc.addPageTemplates([tpl])
    doc.build([header, Spacer(1, 18 * r['m'])] + _main_sections(profile, r, s, width))


ARCHETYPE_BUILDERS = {
    'single-column': _build_single_column,
    'sidebar': _build_sidebar,
    'header-band': _build_header_band,
}


def build_cv_pdf(profile):
    buffer = io.BytesIO()
    r = _resolve_spec(profile)
    builder = ARCHETYPE_BUILDERS.get(r['archetype'], _build_sidebar)
    builder(buffer, profile, r)
    buffer.seek(0)
    return buffer

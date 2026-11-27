"""Build the canonical game specifications; reject overflowing pages before publishing."""

import argparse
import json
import re
import shutil
import subprocess
from html import escape
from pathlib import Path

from PIL import Image, ImageOps
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "documents/specifications/specifications.json"
PROPOSALS = ROOT / "documents/proposals/manifest.json"
PUBLIC_ROOT = "https://kuon-haruto.github.io/portfolio/"
OUTPUT = ROOT / "launcher/test-output/specifications"
W, H = A4
MARGIN = 40
WIDTH = W - MARGIN * 2
INK = colors.HexColor("#202D36")
MUTED = colors.HexColor("#52636C")
TEAL = colors.HexColor("#087E83")
LINE = colors.HexColor("#CCDADE")


def register_fonts():
    pdfmetrics.registerFont(TTFont("Meiryo", "C:/Windows/Fonts/meiryo.ttc", subfontIndex=0))
    pdfmetrics.registerFont(TTFont("MeiryoBold", "C:/Windows/Fonts/meiryob.ttc", subfontIndex=0))
    pdfmetrics.registerFontFamily("Meiryo", normal="Meiryo", bold="MeiryoBold")


def para(text, size=10.2, bold=False, color=INK):
    return Paragraph(escape(text), ParagraphStyle(
        "text", fontName="MeiryoBold" if bold else "Meiryo",
        fontSize=size, leading=size * 1.48, textColor=color,
        wordWrap="CJK", alignment=TA_LEFT, splitLongWords=True,
    ))


class Page:
    def __init__(self, pdf, game, number, heading, reviewed):
        self.pdf = pdf
        self.game = game
        self.number = number
        self.y = H - 40
        bookmark = f"section-{number}"
        pdf.bookmarkPage(bookmark)
        pdf.addOutlineEntry(heading, bookmark)
        pdf.setFillColor(TEAL)
        pdf.rect(0, H - 9, W, 9, fill=1, stroke=0)
        kind = "仕様案・制作中" if game.get("draft") else "仕様案・未実装" if game.get("conceptImage") else "ゲーム仕様書"
        self.text(kind + "  /  " + game["title"], size=10, color=MUTED, gap=8)
        self.text(heading, size=22, bold=True, gap=12)
        pdf.setStrokeColor(LINE)
        pdf.line(MARGIN, self.y, W - MARGIN, self.y)
        self.y -= 13
        pdf.setFont("Meiryo", 8)
        pdf.setFillColor(MUTED)
        team = "制作体制未確定" if game["team"] is None else f"制作人数 {game['team']}人"
        pdf.drawString(MARGIN, 28, f"資料確認日 {reviewed}  |  {team}")
        if number == 1:
            label = "対応する企画書を開く"
            x = W / 2
            pdf.setFillColor(TEAL)
            pdf.drawString(x, 28, label)
            pdf.linkURL(PUBLIC_ROOT + game["proposalPath"],
                        (x, 25, x + pdf.stringWidth(label, "Meiryo", 8), 38))
            pdf.setFillColor(MUTED)
        pdf.drawRightString(W - MARGIN, 28, f"{number} / {2 + (len(game['changes']) + 1) // 2}")

    def room(self, height):
        if self.y - height < 53:
            raise ValueError(f"Page overflow: {self.game['id']} p{self.number} ({height:.1f}pt at {self.y:.1f})")

    def text(self, text, size=10.2, bold=False, color=INK, gap=6):
        block = para(text, size, bold, color)
        # Reserve room for Japanese hanging punctuation at the right edge.
        _, height = block.wrap(WIDTH - 10, H)
        self.room(height)
        block.drawOn(self.pdf, MARGIN, self.y - height)
        self.y -= height + gap

    def heading(self, text):
        self.text(text, size=12, bold=True, color=TEAL, gap=7)

    def table(self, rows, label_width=118, size=10.0):
        blocks = [[para(a, size, True), para(b, size)] for a, b in rows]
        table = Table(blocks, colWidths=[label_width, WIDTH - label_width])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EDF4F4")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        _, height = table.wrap(WIDTH, H)
        self.room(height)
        table.drawOn(self.pdf, MARGIN, self.y - height)
        self.y -= height + 12

    def overview(self):
        game = self.game
        if game.get("draft"):
            self.text(game["intent"], size=12, gap=12)
            return
        if game.get("conceptImage"):
            path = ROOT / game["conceptImage"]
            description = para(game["intent"], 10.8)
            _, height = description.wrap(WIDTH - 220, H)
            note = para(game["conceptNote"], 9) if game.get("conceptNote") else None
            note_height = note.wrap(WIDTH - 230, H)[1] if note else 0
            row_height = max(147, height + 8 + note_height)
            self.room(row_height)
            self.pdf.drawImage(str(path), MARGIN, self.y - 118, 200, 118,
                               preserveAspectRatio=True, anchor="sw", mask="auto")
            self.pdf.setFont("Meiryo", 8)
            self.pdf.drawString(MARGIN, self.y - 132, "企画時の資料（実装画面ではありません）")
            description.drawOn(self.pdf, MARGIN + 220, self.y - height)
            if note:
                note.drawOn(self.pdf, MARGIN + 220, self.y - height - 8 - note_height)
            self.y -= row_height
            return
        icon_path = ROOT / "files/game-icons" / game["icon"]
        if not game.get("image"):
            label = para(game["genre"], 10, True)
            description = para(game["intent"], 10.8)
            column = 120
            _, lh = label.wrap(WIDTH - column, H)
            _, th = description.wrap(WIDTH - column, H)
            row_h = max(100, lh + th + 10)
            self.room(row_h)
            self.pdf.drawImage(str(icon_path), MARGIN, self.y - 100, 100, 100, mask="auto")
            label.drawOn(self.pdf, MARGIN + column, self.y - lh)
            description.drawOn(self.pdf, MARGIN + column, self.y - lh - th - 10)
            self.y -= row_h + 12
            return
        image_path = ROOT / "files/images" / game["image"]
        iw, ih = Image.open(image_path).size
        image_w = 222
        image_h = min(132, image_w * ih / iw)
        image_w = image_h * iw / ih
        description = para(game["intent"], 10.8)
        column = 244
        _, th = description.wrap(WIDTH - column, H)
        notes = [(x, y, para(f"{index}. {note}", 9))
                 for index, (x, y, note) in enumerate(game.get("screenNotes", []), 1)]
        note_heights = [note.wrap(WIDTH - column - 10, H)[1] for _, _, note in notes]
        row_h = max(image_h, 48 + th + sum(height + 4 for height in note_heights))
        self.room(row_h)
        self.pdf.drawImage(str(image_path), MARGIN, self.y - image_h,
                           image_w, image_h, preserveAspectRatio=True, mask="auto")
        self.pdf.drawImage(str(icon_path), MARGIN + column, self.y - 38, 38, 38,
                           preserveAspectRatio=True, anchor="c", mask="auto")
        label = para(game["genre"], 10, True)
        _, lh = label.wrap(WIDTH - column - 48, H)
        label.drawOn(self.pdf, MARGIN + column + 48, self.y - lh - 4)
        description.drawOn(self.pdf, MARGIN + column, self.y - 48 - th)
        note_y = self.y - 48 - th
        for index, ((x, y, note), height) in enumerate(zip(notes, note_heights), 1):
            mx, my = MARGIN + x * image_w, self.y - y * image_h
            self.pdf.setFillColor(TEAL)
            self.pdf.setStrokeColor(colors.white)
            self.pdf.circle(mx, my, 6, fill=1, stroke=1)
            self.pdf.setFont("MeiryoBold", 7)
            self.pdf.setFillColor(colors.white)
            self.pdf.drawCentredString(mx, my - 2.5, str(index))
            note_y -= height + 4
            note.drawOn(self.pdf, MARGIN + column, note_y)
        self.y -= row_h + 12

    def finish(self):
        self.pdf.showPage()

    def timeline(self, steps):
        width = WIDTH / len(steps)
        blocks = [(para(label, 10, True, TEAL), para(body, 9.5)) for label, body in steps]
        heights = [title.wrap(width - 20, H)[1] + body.wrap(width - 20, H)[1]
                   for title, body in blocks]
        height = max(heights) + 24
        self.room(height)
        for index, (title, body) in enumerate(blocks):
            x = MARGIN + index * width
            self.pdf.setFillColor(colors.HexColor("#EDF4F4"))
            self.pdf.rect(x, self.y - height, width - 4, height, fill=1, stroke=0)
            title_height = title.wrap(width - 20, H)[1]
            body_height = body.wrap(width - 20, H)[1]
            title.drawOn(self.pdf, x + 8, self.y - 8 - title_height)
            body.drawOn(self.pdf, x + 8, self.y - 12 - title_height - body_height)
        self.y -= height + 12


def build_game(game, reviewed):
    rule_names = {}
    for label, _ in game["rules"]:
        match = re.match(r"^([A-Z]+-\d+)\s+(.+)$", label)
        if match:
            rule_names[match[1]] = match[2]

    def readable(text):
        def rule_reference(match):
            prefix, first, last = match.groups()
            name = rule_names.get(f"{prefix}-{first}", "関連ルール")
            if last is None:
                return name
            return name + "・" + rule_names.get(f"{prefix}-{last}", "関連ルール")

        text = re.sub(r"\b([A-Z]+)-(\d+)(?:[〜・](\d+))?", rule_reference, text)
        return re.sub(r"\bS(\d+)\b", r"資料\1", text)

    def readable_rows(rows):
        return [(readable(re.sub(r"^[A-Z]+-\d+\s+", "", label)), readable(body))
                for label, body in rows]

    path = OUTPUT / game["pdf"]
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle(game["title"] + " ゲーム仕様書")
    pdf.setAuthor("ゲーム企画")
    pdf.setSubject("現行ルール・確認項目・仕様変更の経緯と引き継ぎ")

    concept = bool(game.get("conceptImage") or game.get("draft"))
    p = Page(pdf, game, 1, "01  遊び方と提案ルール" if concept else "01  遊び方と現行ルール", reviewed)
    p.text(game["title"], size=18, bold=True, gap=5)
    team = "制作体制未確定" if game["team"] is None else f"制作人数 {game['team']}人"
    p.text(f"{team}  |  {game['platform']}", size=9.5, color=MUTED, gap=12)
    p.overview()
    p.text(game["scope"], size=9, color=MUTED, gap=10)
    p.heading("進行の流れ")
    p.text(game["flow"], gap=10)
    p.table(readable_rows(game["inputs"]), label_width=96)
    p.heading("基本ルール")
    p.table(readable_rows(game["rules"]), label_width=112)
    p.finish()

    p = Page(pdf, game, 2, "02  判定・データ・確認項目", reviewed)
    if game.get("timeline"):
        p.heading(game.get("timelineTitle", "発射から成功音まで"))
        p.timeline(game["timeline"])
    p.heading("試作に向けた条件案" if concept else "実装・資料で確認した条件")
    p.table(readable_rows(game["details"]))
    p.heading("変更時に確認すること")
    p.table(readable_rows(game["checks"]))
    p.heading("未確定・追加確認")
    for item in game["open"]:
        p.text("・" + item, size=10)
    p.finish()

    p = Page(pdf, game, 3, "03  変更の経緯と引き継ぎ", reviewed)
    p.text("変更前・背景・変更後・影響範囲を記録する。更新時も過去の判断を消さずに追記し、理由が未確認の変更は区別する。", size=9.5, color=MUTED, gap=10)
    for index, change in enumerate(game["changes"]):
        if index and index % 2 == 0:
            p.finish()
            number = 3 + index // 2
            p = Page(pdf, game, number, f"{number:02}  変更記録と参照資料", reviewed)
        p.heading(change["title"])
        p.text(change["status"], size=8.7, color=MUTED, gap=5)
        p.table([(label, readable(change[key])) for label, key in [
            ("変更前", "before"), ("背景・理由", "reason"),
            ("変更後", "after"), ("影響範囲", "impact"),
        ]], label_width=89, size=9.5)
        p.text("確認根拠：" + readable(change["evidence"]), size=8, color=MUTED, gap=9)
    p.heading("次の担当者へ")
    p.text(game["handoff"], size=9.5, gap=8)
    p.text("参照した資料", size=9, bold=True, gap=3)
    for source in game["sources"]:
        p.text(readable(source), size=8, color=MUTED, gap=2)
    p.finish()
    pdf.save()
    reader = PdfReader(path)
    if len(reader.pages) != 2 + (len(game['changes']) + 1) // 2:
        raise ValueError(f"Unexpected page count: {path}")
    for index, page in enumerate(reader.pages):
        text = page.extract_text()
        if len(text) < (200 if game.get("draft") else 350) or "制作期間" in text:
            raise ValueError(f"Incomplete or invalid content: {path} p{index + 1}")
    return path


def render_review(paths, poppler):
    for path in paths:
        prefix = OUTPUT / path.stem
        subprocess.run([poppler, "-scale-to", "1100", "-png", str(path), str(prefix)], check=True)
        count = len(PdfReader(path).pages)
        sheet = Image.new("RGB", (790 * count, 1120), "#dce1e3")
        for index in range(count):
            with Image.open(OUTPUT / f"{path.stem}-{index + 1}.png") as page:
                image = ImageOps.contain(page.convert("RGB"), (770, 1100))
                sheet.paste(image, (10 + index * 790, 10))
        sheet.save(OUTPUT / f"{path.stem}-review.jpg", quality=92)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true", help="Update canonical local PDFs after validation")
    parser.add_argument("--only", nargs="+", help="Build only the listed game IDs")
    parser.add_argument("--render", metavar="PDFTOPPM", help="Render pages and review sheets with Poppler")
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    proposal_paths = {deck["id"]: deck["pdf"] for deck in json.loads(PROPOSALS.read_text(encoding="utf-8"))}
    for game in data["games"]:
        game["proposalPath"] = proposal_paths[game["id"]]
    register_fonts()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    games = [game for game in data["games"] if not args.only or game["id"] in args.only]
    if args.only and set(args.only) != {game["id"] for game in games}:
        parser.error("unknown game ID")
    paths = [build_game(game, game.get("reviewedOn", data["reviewedOn"])) for game in games]
    if args.render:
        render_review(paths, args.render)
    if args.publish:
        for path in paths:
            shutil.copyfile(path, ROOT / "files" / path.name)
    print(f"Validated {len(paths)} documents / {sum(len(PdfReader(path).pages) for path in paths)} pages. "
          + ("Canonical local PDFs updated." if args.publish else "Drafts ready for visual review."))


if __name__ == "__main__":
    main()

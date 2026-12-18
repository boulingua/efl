#!/usr/bin/env python3
"""Build English CEFR learner sheets, teaching keys and slides from the unit pages.

Run from the course root with the Boulingua website and v1.1.0 illustrations
checked out alongside it. Requires PyYAML, PyMuPDF, fonttools and CairoSVG.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import cairosvg
import pymupdf as pdf
import yaml


INK = (20 / 255, 43 / 255, 58 / 255)
TEAL = (23 / 255, 118 / 255, 65 / 255)
GREEN = (61 / 255, 188 / 255, 116 / 255)
PALE = (232 / 255, 247 / 255, 238 / 255)
RULE = (.67, .75, .77)
MARK = Path("../website/static/images/avatar.png")
ART = Path("../illustrations")
PLATES = {p["id"]: p for p in json.loads((ART / "plates.json").read_text())}
FONTS = {name: pdf.Font(fontfile=str(Path("_materials/fonts") / f"SourceSans3-{name}.otf"))
         for name in ("Regular", "Bold")}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    _, front, body = path.read_text().split("---\n", 2)
    meta = yaml.safe_load(front)
    if meta["page_type"] != "unit":
        return None

    def grab(pattern):
        found = re.findall(pattern, body, re.M)
        if len(found) != 1:
            raise ValueError(f"{path}: {pattern}")
        return found[0].strip()

    return dict(meta=meta, title=meta["title"].split(" — ", 1)[1],
                goal=grab(r"^\*\*Today (.*?)\*\*"),
                entry=grab(r"^\*\*Picture .*?\*\* (.*)"),
                words=grab(r"^\*([^*\n]+)\.\*$").split(", "),
                source=grab(r"^> (.*)"), language=grab(r"^\*\*Language focus\.\*\* (.*)"),
                q1=grab(r"^1\. (.*)"), q2=grab(r"^2\. (.*)"),
                repair=grab(r"^A first draft says (.*)"),
                task=grab(r"^\*\*Your task\.\*\* (.*)"),
                length=grab(r"^Aim for (.*?words\.)"),
                read_key=grab(r"^\*\*1\.\*\* (.*)"), fix=grab(r"^\*\*2\.\*\* (.*)"),
                model=grab(r"^\*\*Possible response to the production task\.\*\* (.*)"),
                challenge=grab(r"^\*\*A second turn\.\*\* (.*)") if meta["cefr_level"].startswith("A")
                else grab(r"^### 4 · Respond to a challenge\n\n(.*)"),
                seminar=(grab(r"^\*\*A second voice\.\*\* (.*)"),
                         grab(r"^\*\*Question for the panel\.\*\* (.*)"),
                         grab(r"^\*\*Editorial decision\.\*\* (.*)")) if meta["cefr_level"]=="C1" else None,
                check=re.findall(r"^- \[ \] (.*)", body, flags=re.M))


def plate(number):
    info = PLATES[number]
    path = ART / info["path"]
    if digest(path) != info["sha256"] or 'id="credit"' not in path.read_text():
        raise ValueError(f"Check the licensed original for plate {number}")
    return cairosvg.svg2png(bytestring=path.read_bytes(), output_width=960, output_height=560)


class Material:
    def __init__(self, data, kind, picture):
        self.data, self.kind, self.picture = data, kind, picture
        self.doc = pdf.open()
        self.slides = kind == "presentation"
        self.width, self.height = (960, 540) if self.slides else (595.28, 841.89)
        self.n = data["meta"]["unit_nr"]
        self.lev = data["meta"]["cefr_level"]
        self.art = data["meta"]["cartoon"]
        self.right = self.width - 44

    def text(self, x, y, msg, width=None, size=13, bold=False, colour=INK):
        name = "Bold" if bold else "Regular"
        font = FONTS[name]
        limit = width if width is not None else self.right - x
        line = ""
        lines = []
        for word in msg.split():
            test = (line + " " + word).strip()
            if font.text_length(test, fontsize=size) > limit:
                if not line or font.text_length(word, fontsize=size) > limit:
                    raise ValueError(f"Long word at {x},{y}: {word}")
                lines.append(line)
                line = word
            else:
                line = test
        lines.append(line)
        for line in lines:
            if y > self.height - 44:
                raise ValueError(f"{self.data['title']} overflows on {self.kind}: {line}")
            self.p.insert_text((x, y), line, fontname=name, fontsize=size, color=colour)
            y += size * 1.28
        return y

    def page(self, heading, label, art=False):
        self.p = self.doc.new_page(width=self.width, height=self.height)
        for name, font in FONTS.items():
            self.p.insert_font(fontname=name, fontbuffer=font.buffer)
        self.p.insert_image(pdf.Rect(44, 21, 76, 53), filename=str(MARK))
        self.text(85, 44, "boulingua", size=21, bold=True)
        self.text(self.right-170, 43, f"EFL   /   {self.lev}   /   UNIT {self.n:02d}   /   {label}", size=11, bold=True, colour=TEAL)
        self.p.draw_line((44, 65), (self.right, 65), color=GREEN, width=2)
        limit = (450 if self.slides else 276) if art else self.right-44
        y = self.text(44, 108, heading, limit, 32 if self.slides else 26, True)
        if art:
            x = 533 if self.slides else 335
            top = 120 if self.slides else 78
            area = pdf.Rect(x, top, self.right, top+(self.right-x)*7/12)
            self.p.insert_image(area, stream=self.picture)
            self.p.insert_link({"kind":pdf.LINK_URI, "from":area,
                                    "uri":f"https://github.com/boulingua/illustrations/blob/v1.1.0/plates/{self.art}.svg"})
        foot = self.height - 38
        self.p.draw_line((44, foot), (self.right, foot), color=GREEN, width=1)
        footer = f"S. Le Boulanger   ·   Boulingua   ·   CC BY-SA 4.0   /   English {self.lev}   ·   Unit {self.n:02d}   ·   Illustration {self.art}"
        self.p.insert_text((44, foot+18), footer, fontname="Regular", fontsize=10, color=INK)
        self.p.insert_text((self.right-11, foot+18), str(len(self.doc)), fontname="Bold", fontsize=10, color=INK)
        rect = pdf.Rect(44, foot+4, 295, foot+23)
        self.p.insert_link({"kind":pdf.LINK_URI, "from":rect, "uri":"https://creativecommons.org/licenses/by-sa/4.0/"})
        return y

    def section(self, y, text):
        self.p.draw_rect((44, y-15, 49, y+1), color=None, fill=GREEN)
        return self.text(58, y, text, size=16, bold=True)+3

    def rules(self, y, count, gap=26):
        for i in range(count):
            if y > self.height-50:
                raise ValueError(f"Writing line out of bounds in {self.data['title']}")
            self.p.draw_line((44, y), (self.right, y), color=RULE, width=.6)
            y += gap
        return y

    def sheet(self, teacher):
        d = self.data
        label = "TEACHER" if teacher else "LEARNER"
        y = self.page(d["title"], label, art=True)
        y = self.text(44, y+2, d["goal"], 271, 14, True, TEAL)
        y = self.text(44, max(233, y+8), d["entry"])
        y = self.section(y+11, "1   /   Read for meaning")
        y = self.text(44, y, d["source"], size=14)
        y = self.section(y+11, "2   /   Build a word bank")
        y = self.text(44, y, "Add an example or a short explanation for each expression.")
        for term in d["words"]:
            self.text(44, y+6, term, 171, 13, True)
            self.p.draw_line((221, y+9), (self.right, y+9), color=RULE, width=.6)
            y += 26
        y = self.section(y+14, "3   /   Find two clues")
        for i, question in enumerate([d["q1"], d["q2"]], 1):
            y = self.text(44, y, f"{i}.  {question}")
            y = self.rules(y+5, 2 if self.lev in ("A1", "A2") else 1)
        y = self.page("From a draft to a message", label)
        y = self.section(y+7, "4   /   Repair the draft")
        y = self.text(44, y, d["language"])
        y = self.text(44, y+8, d["repair"], size=14, bold=True)
        y = self.text(44, y+4, "Rewrite this line. Mark one change and tell a partner why you made it.")
        y = self.rules(y+6, 2)
        y = self.section(y+8, "5   /   Speak with a partner")
        y = self.text(44, y, d["challenge"])
        y = self.section(y+8, "6   /   Your turn")
        y = self.text(44, y, d["task"]+" Aim for "+d["length"], size=14)
        y = self.text(44, y+2, "Use the space for a plan or a first draft. Continue on another page if needed.")
        self.rules(y+7, int((644-y-7)//26)+1)
        y = self.section(680, "7   /   Check your work")
        for c in d["check"][:3]:
            self.p.draw_rect((44, y-9, 53, y), color=TEAL, width=.85)
            y = self.text(63, y, c, size=12)+5
        if d["seminar"]:
            y = self.page("Seminar discussion", label)
            for head, text in zip(["A second voice", "Question for the panel", "Editorial decision"], d["seminar"]):
                y = self.section(y+10, head)
                y = self.text(44, y, text, size=14)
                y = self.rules(y+7, 2)
            y = self.section(y+8, "Oral defence")
            self.text(44, y, "Defend your wording for ninety seconds. Quote both accounts, consider an objection and name one reason to revisit your decision.")
        if teacher:
            y = self.page("Teaching notes and key", label)
            y = self.section(y+6, "Read and discuss")
            y = self.text(44, y, d["read_key"], size=14)
            y = self.text(44, y+5, "Ask learners to point to a phrase for each answer. Accept a paraphrase with the same meaning.")
            y = self.section(y+14, "Repair")
            y = self.text(44, y, d["fix"], size=14)
            y = self.section(y+14, "A possible response")
            y = self.text(44, y, d["model"], size=14)
            y = self.section(y+14, "Respond to the learner")
            y = self.text(44, y, "Check the task requirements first. Mark one successful choice of wording and one sentence that needs clarification. Invite a spoken revision before a second draft.")
            link = "https://boulingua.github.io/efl/"+d["meta"]["exam"]["page"]+"/"
            self.text(44, y+22, "Open the separate practice paper and marking guide", size=13, bold=True, colour=TEAL)
            self.p.insert_link({"kind":pdf.LINK_URI, "from":pdf.Rect(44,y+6,450,y+29),"uri":link})

    def deck(self):
        d = self.data
        y = self.page(d["title"], "ACTIVATE", True)
        y = self.text(44, y+12, d["goal"], 460, 26, True, TEAL)
        self.text(44, y+20, d["entry"], 460, 23)
        prompts = [
            ("INPUT", "Read for meaning", d["source"]),
            ("PRACTISE", "Find two clues", d["q1"]+" "+d["q2"]),
            ("PRACTISE", "Repair the draft", d["repair"]),
            ("PRACTISE", "A new condition", d["challenge"]),
            ("PRODUCE", "Your turn", d["task"]),
            ("REFLECT", "What can you do now?", d["check"][0])]
        if d["seminar"]:
            prompts.insert(5, ("SEMINAR", "A second voice", d["seminar"][0]))
        for label, heading, text in prompts:
            y = self.page(heading, label) + 22
            y = self.text(44, y, text, size=22 if label in ("INPUT", "SEMINAR") else 28)
            if label == "INPUT":
                self.text(44, y+17, "  ·  ".join(d["words"]), size=19, bold=True, colour=TEAL)
            elif label == "SEMINAR":
                self.text(44, y + 19, d["seminar"][1], size=20, colour=TEAL)
            elif label == "REFLECT":
                for c in d["check"][1:]:
                    y = self.text(44, y+14, c, size=22, colour=TEAL)
            else:
                hint = {"Find two clues":"Quote the words that support your answers. Compare them with a partner.",
                        "A new condition":"Use three cue words. Give a spoken response, then invite a follow-up question.",
                        "Repair the draft":d["language"],"Your turn":"Aim for "+d["length"]+" Read your work aloud and revise one sentence."}[heading]
                self.p.draw_rect((44, y+22, self.right, y+142), color=None, fill=PALE)
                self.text(63, y+62, hint, self.right-82, 22, True, TEAL)

    def write(self, lock):
        if self.slides:
            self.deck()
        else:
            self.sheet(self.kind == "worksheet_teacher")
        title = self.data["meta"]["title"]
        self.doc.set_metadata(dict(title=title, author="S. Le Boulanger",
                                   subject=f"EFL · {self.lev} · {title} · {self.kind}",
                                   keywords=f"Boulingua, EFL, {self.lev}, {self.kind}, CC BY-SA 4.0",
                                   creator="Boulingua", producer="Boulingua"))
        self.doc.subset_fonts()
        dest = Path("static") / self.data["meta"][self.kind]["file"].removeprefix("/efl/")
        self.doc.save(dest, garbage=4, deflate=True, no_new_id=True)
        self.doc.close()
        thumb = dest.with_suffix(".png")
        with pdf.open(dest) as doc:
            p = doc[0]
            p.get_pixmap(matrix=pdf.Matrix(1000/p.rect.width, 1000/p.rect.width)).save(thumb)
        lock[str(dest)] = dict(pdf_sha256=digest(dest), png_sha256=digest(thumb), standard="1000px", width=1000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", default="*", choices=["A1","A2","B1","B2","C1"])
    args = parser.parse_args()
    lockfile = Path("thumbnails.lock.json")
    lock = json.loads(lockfile.read_text())
    for path in sorted(Path("content").glob(f"kurs-{args.level.lower()}/units/*/index.md")):
        data = read(path)
        if data:
            picture = plate(data["meta"]["cartoon"])
            for kind in ("worksheet", "worksheet_teacher", "presentation"):
                Material(data, kind, picture).write(lock)
    lockfile.write_text(json.dumps(lock, indent=2, sort_keys=True)+"\n")

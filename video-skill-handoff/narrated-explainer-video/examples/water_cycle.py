"""The water cycle: a non-math explainer built from flow boxes, notes and a loop arrow (light theme).
python water_cycle.py <kokoro-folder> [out-folder]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from board import Board, Video
from lesson import Lesson
from general_pack import flow

b = Board("light")
with b.part("title"):
    b.text(80, 50, "The water cycle", 58, bold=True)
    b.text(82, 130, "how water keeps moving between the ground and the sky", 28, "muted")

steps = ["Evaporation", "Condensation", "Precipitation", "Collection"]
boxes = flow(b, steps, x=70, y=330, w=300, h=130, gap=90, size=32, bold=True)
notes = ["the sun's heat turns water into vapor", "vapor cools into droplets that form clouds",
         "heavy droplets fall as rain or snow", "water gathers in rivers, lakes and oceans"]
for i, ((x, y, w, h), n) in enumerate(zip(boxes, notes)):
    with b.part(f"step{i + 1}"):
        b.text(x + w / 2, y + h + 22, n, 24, "muted", w=w - 10, align="center")

(x1, y1, w1, h1), (x4, y4, w4, h4) = boxes[0], boxes[-1]
with b.part("loop"):                        # back from Collection to Evaporation, under the notes
    b.curve([(x4 + w4 / 2, y4 + h4 + 110), (x4 + w4 / 2 - 140, y4 + h4 + 230), ((x1 + x4 + w4) / 2, y1 + h1 + 260),
             (x1 + w1 / 2 + 140, y1 + h1 + 230), (x1 + w1 / 2, y1 + h1 + 112)], "accent", 4)
    b.arrow(x1 + w1 / 2 + 6, y1 + h1 + 130, x1 + w1 / 2, y1 + h1 + 110, "accent", 4)
    b.text((x1 + x4 + w4) / 2, y1 + h1 + 270, "and around again", 28, "accent", align="center", bold=True)

SCRIPT = """
# The water cycle
[draw title 1.2s] Water on Earth moves in a never ending loop called the water cycle.
First, the sun heats oceans and lakes, [draw step1] and water evaporates into vapor.
High in the sky, [draw arrow2 0.6s] the vapor cools and condenses into tiny droplets, [draw step2] forming clouds.
When the droplets grow heavy, [draw arrow3 0.6s] they fall as rain or snow. [draw step3]
The water [draw arrow4 0.6s] collects in rivers, lakes and oceans, [draw step4]
[draw loop 2s] and the whole cycle [trace loop] starts again. [wait 1.5]
"""
if __name__ == "__main__":
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "out_water"); out.mkdir(exist_ok=True)
    L = Lesson("The water cycle")
    L.scene("The water cycle", b, SCRIPT)                 # one scene is a short piece; add more scenes for a longer one
    L.narrate(sys.argv[1], workdir=out)
    if not L.check():
        L.contact_sheets(out / "sheets")
        L.render(out / "water_cycle.mp4")

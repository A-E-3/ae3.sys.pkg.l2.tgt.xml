#!/usr/bin/env python3
"""Do the shell's band and the page's region occupy two layers, not one box?

The item's Done-when, as three assertions read off a rendered page:

  1. Every one of the shell's menubar controls answers its own point.
     `elementFromPoint` at a control's own centre returns that control or a
     descendant of it. Never which class came back: `ui-pagetitle` occurs twice
     in the page's skins and never in skin-jsclient, so a shared class name
     tells nobody anything. Never the first control alone: a band that clips its
     content leaves the later controls unreachable while the first still
     answers.
  2. The page's region starts at or below the shell band's bottom edge, so the
     two boxes do not overlap.
  3. The page's region has a height above zero on a rendered page classed
     `ae3="true"`, at every text size the check varies. A band that grows to
     the viewport passes both older assertions while leaving the page empty.

The page is rendered offscreen in WebKit at a fixed viewport, and the page's own
text size is varied across the cases. No window opens and no browser is started
on the desktop.

Run it with no arguments from anywhere:

    <this folder>/check-bands.py

It reads the two templates it measures as `../show.xsl.tpl` and
`../style.css.tpl`, and its own readings come from `band-shape-probe.js` beside
it. Pass `--xsl <path>` or `--css <path>` to measure a copy instead, which is how
the shape's red is reproduced from a pre-change template. The template is
transformed with `xsltproc`, the stylesheet is inlined in place of the page's own
`<link>`, and the result is rendered. The page's other assets come from the
served origin, because neither template under test nor the shell's scripts are
touched here.

It prints one row per case and exits 0 only when every row matches the verdict
it must have. A green overall run therefore rests on cases that must fail.
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKIN = os.path.dirname(HERE)
SHOW = os.path.join(SKIN, "show.xsl.tpl")
STYLE = os.path.join(SKIN, "style.css.tpl")
PROBE = os.path.join(HERE, "band-shape-probe.js")
DRIVER_SWIFT = os.path.join(HERE, "wk-paint.swift")
XSLTPROC = "/usr/bin/xsltproc"
BASE = "https://ndss002.ndm9.xyz/"
WIDTH, HEIGHT, SETTLE = "1280", "800", "4000"


def fixture(body, client_attrs, zoom="window"):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<index title="Band shape check" zoom="%s">\n'
            '\t<client id="check" %s/>\n%s\n</index>\n' % (zoom, client_attrs, body))


FIELDS = ('\t<preview depthLimit="1" zoom="row" layout="form" variant="form">\n'
          '\t\t<fields>\n\t\t\t<field name="one" type="string" title="One"/>\n'
          '\t\t</fields>\n\t</preview>')
ROWS = "\t<rows>\n%s\t</rows>" % "".join(
    '\t\t<div style="height:60px">row %d</div>\n' % n for n in range(1, 21))
# A page whose own script throws while it renders. The shell's chrome is outside
# the page's box, so it answers either way.
THROWING = ('\t<rows>\n\t\t<div style="height:60px">before</div>\n'
            '\t\t<script>throw new Error("page render failed");</script>\n\t</rows>')
# A page that replaces its own region's whole content. Under a shape that
# re-parents the shell into the region, this takes the shell with it.
WIPING = ('\t<rows>\n\t\t<div style="height:60px">before</div>\n'
          '\t\t<script>document.querySelector(".pg-root").innerHTML = "";</script>\n\t</rows>')

# One row per case: the fixture, the verdict the case must read, and the page's
# own text size in points. The theme sizes body, html and td, so a case that
# varies the text size sets all three, exactly as a themed page reads it. The
# sizes straddle 21pt and 22pt, where a band fixed at 22px starts clipping its
# own controls.
CASES = [
    ("framed page, ae3=true", fixture(FIELDS, 'ae3="true"'), "green", None),
    ("framed page, taller than the region", fixture(ROWS, 'ae3="true"'), "green", None),
    ("framed page, document zoom", fixture(ROWS, 'ae3="true" format="document"'), "green", None),
    ("framed page, the page throws", fixture(THROWING, 'ae3="true"'), "green", None),
    ("framed page, the page wipes its region", fixture(WIPING, 'ae3="true"'), "green", None),
    ("class with no ae3 attribute", fixture(FIELDS, ""), "unreachable", None),
    ("ae3=r", fixture(FIELDS, 'ae3="r"'), "unreachable", None),
    ("clean", fixture(FIELDS, 'format="clean"'), "unreachable", None),
] + [
    ("framed page, page text %dpt" % pagePt, fixture(FIELDS, 'ae3="true"'), "green", pagePt)
    for pagePt in (13, 18, 21, 22, 24, 30, 36)
]

CONTROL_PASS = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; height: 100%; }
body { display: flex; flex-flow: column nowrap; }
#band { position: relative; flex: 0 0 auto; width: 100%; height: 1.833em; min-height: 22px; overflow: hidden; background: #aaa; }
.pg-root { flex: 1 1 auto; min-height: 0; }
</style></head><body>
<div id="band"><a class="ui-button" href="#"><button>One</button></a><a class="ui-button" href="#"><button>Two</button></a><a class="ui-button" href="#"><button>Three</button></a></div>
<div class="pg-root"><h1>control</h1></div>
</body></html>
"""

CONTROL_OVERLAP = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; height: 100%; }
#band { position: absolute; left: 0; top: 0; width: 100%; height: 22px; overflow: hidden; background: #aaa; }
.pg-root { position: relative; height: 100%; }
</style></head><body>
<div id="band"><a class="ui-button" href="#"><button>One</button></a><a class="ui-button" href="#"><button>Two</button></a><a class="ui-button" href="#"><button>Three</button></a></div>
<div class="pg-root"><h1>control</h1></div>
</body></html>
"""

CONTROL_COVERED = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; height: 100%; }
#band { position: absolute; left: 0; top: 0; width: 100%; height: 22px; overflow: visible; background: #aaa; }
.pg-root { position: relative; margin-top: 22px; height: calc(100% - 22px); }
#cover { position: absolute; left: 0; top: 0; width: 200px; height: 22px; background: #fff; z-index: 5; }
</style></head><body>
<div id="band"><a class="ui-button" href="#"><button>One</button></a><a class="ui-button" href="#"><button>Two</button></a><a class="ui-button" href="#"><button>Three</button></a></div>
<div class="pg-root"><h1>control</h1></div>
<div id="cover"></div>
</body></html>
"""

# Known-positive control for assertion 1 under a grown text size. The band is a
# fixed 22px, exactly as the delivered rule had it, and the text is 24pt. This
# is the landed defect itself, in a control, so the instrument is shown able to
# see it without a copy of the pre-change template.
CONTROL_CLIPPED = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body, td { margin: 0; padding: 0; height: 100%; font-size: 24pt; }
body { display: flex; flex-flow: column nowrap; }
#band { position: relative; flex: 0 0 auto; width: 100%; height: 22px; overflow: hidden; background: #aaa; }
.pg-root { flex: 1 1 auto; min-height: 0; }
</style></head><body>
<div id="band"><a class="ui-button" href="#"><button style="font-size:24pt">One</button></a><a class="ui-button" href="#"><button style="font-size:24pt">Two</button></a><a class="ui-button" href="#"><button style="font-size:24pt">Three</button></a></div>
<div class="pg-root"><h1>control</h1></div>
</body></html>
"""

# Known-positive control for assertion 3. The band is the top band, the region
# sits below it, and the region has no height, so the page has no box. Both older
# assertions hold here, which is what makes this row prove the third one alone.
CONTROL_EMPTY = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; height: 100%; }
body { display: flex; flex-flow: column nowrap; }
#band { position: relative; flex: 0 0 auto; width: 100%; height: 1.833em; min-height: 22px; overflow: hidden; background: #aaa; }
.pg-root { position: relative; flex: 0 0 auto; width: 100%; height: 0; min-height: 0; overflow: hidden; }
</style></head><body>
<div id="band"><a class="ui-button" href="#"><button>One</button></a></div>
<div class="pg-root"><h1>control</h1></div>
</body></html>
"""

# The instrument's own controls. Each one fixes what its row proves: a case that
# must pass, and one that must fail each assertion on its own.
CONTROLS = [
    ("control: band above region", CONTROL_PASS, "green"),
    ("control: region overlaps band", CONTROL_OVERLAP, "red"),
    ("control: another element covers the point", CONTROL_COVERED, "red"),
    ("control: 22px band at 24pt clips its controls", CONTROL_CLIPPED, "red"),
    ("control: band takes the viewport, region empty", CONTROL_EMPTY, "red"),
]


def strip_tpl(text):
    # The ACM.TPL renderer's own markers are not part of what it serves.
    return re.sub(r"<%[\s\S]*?%>", "", text)


def run_cases(engine, show, style, cache):
    """Every case, and the count that is not as expected. Leaves the folder as
    it found it: the cache is removed by the caller, never left in the tree."""
    xsl_text = strip_tpl(open(show, encoding="utf-8").read())
    css_text = strip_tpl(open(style, encoding="utf-8").read())
    xsl_path = os.path.join(cache, "subject.xsl")
    with open(xsl_path, "w", encoding="utf-8") as handle:
        handle.write(xsl_text)

    rows = 0
    bad = 0
    for label, xml, expected, pagePt in CASES:
        reply = os.path.join(cache, "reply.xml")
        with open(reply, "w", encoding="utf-8") as handle:
            handle.write(xml)
        turned = subprocess.run([XSLTPROC, "--nonet", xsl_path, reply],
                                capture_output=True, text=True)
        if turned.returncode != 0:
            print("ERROR: xsltproc %d on %s: %s"
                  % (turned.returncode, label, turned.stderr.strip()[:300]))
            return rows, bad + 1
        html = turned.stdout
        marker = 'href="/!/skin/skin-standard-xml/style.css"'
        if marker not in html:
            print("ERROR: %s produced no link to the stylesheet under test, so nothing was inlined" % label)
            return rows, bad + 1
        # The stylesheet under test replaces the page's own, so the render reads
        # this file and not whatever a host serves today. A case's text size is
        # set after it, because the theme declares the size these three carry.
        #
        # Each block is its own <style> element, and each names its own arm. One
        # element holding both lets the sheet under test swallow the size block:
        # a sheet ending in an unopened comment close makes the engine discard
        # the next rule, so the case then reads the size it never set.
        styleBlocks = [css_text]
        if pagePt:
            styleBlocks.append("body, html, td { font-size: %dpt; }" % pagePt)
        armTags = []
        for index, block in enumerate(styleBlocks):
            arm = "sheet" if index == 0 else "text"
            armTags.append('<style data-arm="%s">\n%s\n</style>\n' % (arm, block))
        html = html.replace("</head>", "".join(armTags) + "</head>", 1)
        page = os.path.join(cache, "page.html")
        with open(page, "w", encoding="utf-8") as handle:
            handle.write(html)
        reading = read_case(engine, page)
        if reading is None:
            return rows, bad + 1
        verdict, note = verdict_of(reading)
        if pagePt:
            note = "%s; size won by %s" % (note, winner_text(reading))
        rows += 1
        as_expected = verdict == expected
        if pagePt and as_expected and not size_arrived(reading, pagePt):
            # A case that reads the right shape for a size it never set proves
            # nothing. The guard is a fault of the reading, so it reads red.
            as_expected = False
            verdict = "red"
            note = "the case's own text size never applied; %s won" % winner_text(reading)
        bad += 0 if as_expected else 1
        print("%-46s %-12s %s" % (label, verdict, note))

    for label, html, expected in CONTROLS:
        page = os.path.join(cache, "control.html")
        with open(page, "w", encoding="utf-8") as handle:
            handle.write(html)
        reading = read_case(engine, page)
        if reading is None:
            return rows, bad + 1
        verdict, note = verdict_of(reading)
        rows += 1
        bad += 0 if verdict == expected else 1
        print("%-46s %-12s %s" % (label, verdict, note))
    return rows, bad


def build_engine(cache):
    """The WebKit driver, compiled once into the run's own cache folder.

    A check that cannot reach its subject fails loudly. A missing compiler is
    that, never a pass.
    """
    engine = os.path.join(cache, "wk-paint")
    if os.path.exists(engine):
        return engine
    built = subprocess.run(["/usr/bin/swiftc", "-O", DRIVER_SWIFT, "-o", engine],
                           capture_output=True, text=True)
    if built.returncode != 0:
        print("ERROR: swiftc failed, so no page can be rendered")
        print(built.stderr.strip()[:400])
        sys.exit(2)
    return engine


def read_case(engine, page):
    run = subprocess.run([engine, "--html", page, "--base", BASE, "--js", PROBE,
                          "--width", WIDTH, "--height", HEIGHT, "--settle-ms", SETTLE],
                         capture_output=True, text=True, timeout=180)
    for line in run.stdout.splitlines():
        if line.startswith("JS-RESULT: "):
            return json.loads(line[11:])
    print("ERROR: the engine returned no reading")
    print((run.stdout + run.stderr).strip()[:400])
    return None


def winner_text(reading):
    """The declaration the engine applied, in the words a reader can act on."""
    cascade = reading.get("cascade") or {}
    winner = cascade.get("winner")
    if not winner:
        return "no matching font-size declaration"
    return "%s -> %s (from %s)" % (winner["selector"], winner["value"], winner["from"])


def size_arrived(reading, page_pt):
    """Did the case's own text size win, rather than merely fail to be noticed?

    A case whose size block never became a rule reads green on a sheet that
    drops it, which is the fault this arm exists to catch. The winner must be
    the block's own declaration, and the computed size must match it.
    """
    cascade = reading.get("cascade") or {}
    winner = cascade.get("winner")
    arms = cascade.get("arms") or {}
    if not winner or winner.get("from") != "arm:text":
        return False
    if winner.get("value") != "%dpt" % page_pt:
        return False
    if not arms.get("text", {}).get("parsed", False):
        return False
    return True


def verdict_of(reading):
    """The three assertions, and the words a reader can act on."""
    if not reading["shellPresent"] or not reading["controlCount"]:
        return "unreachable", "the page emits no shell root, so no assertion can be put"
    if not reading["regionPresent"]:
        return "red", "the page's region (.pg-root) never entered the document"
    faults = []
    unanswered = reading["unanswered"]
    if unanswered:
        faults.append("%d of %d menubar controls do not answer their own point: %s"
                      % (len(unanswered), reading["controlCount"],
                         ", ".join("#%d at %s,%s returns %s" % (
                             reading["controls"][i]["index"],
                             reading["controls"][i]["point"]["x"],
                             reading["controls"][i]["point"]["y"],
                             reading["controls"][i]["hit"]) for i in unanswered)))
    if not reading["regionBelowBand"]:
        faults.append("the region starts at y=%s, above the band's bottom at y=%s"
                      % (reading["regionRect"]["t"], reading["shellRect"]["b"]))
    if not reading["regionHeight"]:
        faults.append("the region's height is %s, so the page has no box"
                      % reading["regionHeight"])
    if faults:
        return "red", "; ".join(faults)
    return "green", "band y%s-%s, region y%s-%s, %d of %d controls answer" % (
        reading["shellRect"]["t"], reading["shellRect"]["b"],
        reading["regionRect"]["t"], reading["regionRect"]["b"],
        reading["controlCount"], reading["controlCount"])


def main():
    show, style = SHOW, STYLE
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--xsl" and i + 1 < len(args):
            show = args[i + 1]
        elif args[i] == "--css" and i + 1 < len(args):
            style = args[i + 1]
        i += 1
    for need in (show, style, PROBE, DRIVER_SWIFT):
        if not os.path.exists(need):
            print("ERROR: missing %s" % need)
            return 2
    if not os.path.exists(XSLTPROC):
        print("ERROR: %s is missing, so the template cannot be transformed" % XSLTPROC)
        return 2

    # One folder for this run's compiled driver and rendered pages, under the
    # invoking workspace's own temp. A run with no workspace cannot render, and
    # says so rather than writing into the system temp folder.
    app = os.environ.get("MMDAPP")
    if not app:
        print("ERROR: MMDAPP is unset, so there is nowhere in the workspace to render from")
        return 2
    cache = os.path.join(app, ".local", "temp", "bandShapeCheck")
    os.makedirs(cache, exist_ok=True)

    engine = build_engine(cache)
    try:
        rows, bad = run_cases(engine, show, style, cache)
    finally:
        # The folder held the rendered pages and the compiled driver. Nothing it
        # holds is a result, so it goes with the run that made it.
        shutil.rmtree(cache, ignore_errors=True)
    print("%d rows, %d not as expected" % (rows, bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

"""Patcher of fb2: the one of the kit, fb1/tools/apply_fb2.py, with the lights and the clock of fb2.

build.py finds this module before the kit's, because fb2-3.5/tools comes first on its path; the size
folders have the same build.py.  The kit does the pictures, fonts, components, flags and RSSI
bars.  What is different here:
  - fxtimer moves the lanes of a page (fb2_fx.py), each behind its gate, and lights the tiles of the
    modes that are linked, which stand still;
  - the atlas they are cut from is several pictures, sheets, because it is so high;
  - at 800x480 the plates are cut into pieces that pages share, or they would not fit (fb2_shared.py);
  - a page without lanes would have no fxtimer; now all have some;
  - fxtimer lights the neon texts of a page (fb2_trials.py) and shows the clock (fb2_clock.py); on
    MMDVM it also works out the UTC row, and sets the colour of the temperature (fb2_temp.py);
  - what the driver of the screen writes and the theme does not show (fb2_driver.py);
  - texts that are too long for their box run through it (fb2_scroll.py);
  - the page Callers, which src35 does not have, and b1 of MMDVM, which opens it instead of
    rebooting the hotspot;
  - the selectors, a page per mode, which the tiles of MMDVM open, and b0 of MMDVM, which unlinks
    instead of switching the hotspot off (fb2_select.py);
  - the page Map with a caller on the globe, which a row of Callers opens (fb2_map.py): it is not in the layout, because
    nothing on it is like on the other pages;
  - the name of the hotspot's software, on the boot page and on Info (fb2_host.py);
  - the encoding of the project, which is that of the fonts, UTF-8 (fb2_fonts.py);
  - the buttons on Info that restart the driver of the screen and MMDVMHost, with two taps (fb2_restart.py).
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import tempfile
import tomllib

from PIL import Image

import fb2_clock
import fb2_driver
import fb2_fonts
import fb2_host
import fb2_map
import fb2_restart
import fb2_scroll
import fb2_select
import fb2_temp
import fb2_trials
import fb_plate as F
import panel_font
from fb2_sizes import LARGE, SMALL
from fb_plate import REPO, TOOLS

_spec = importlib.util.spec_from_file_location(
    "kit_apply", os.path.join(REPO, "fb1", "tools", "apply_fb2.py"))
kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kit)

GATE, LIT = "fxs2", "fxs{}"     # int variables: gate open; the lane painted a light last time
FIRST_LIT = 3
SHOWN = "still{}"               # variables of the page, so 0 whenever it opens: the border painted last, 1 is the bright one
STEP, OWN_STEP = "fxs0", "fxt{}"       # int variables: tick of the lap; that of a shorter lap
BLANK = int(kit.BLANK_FLAG.rpartition("-")[2])  # number of the picture that is no flag
PIECE = "bg{}"                  # components: the pieces of a plate after the first one, see share_plates()
CALLERS = "Callers"
REBOOT = ('on b1.down:\n  printh 2A\n  printh F1\n  print "sudo reboot"\n'
          '  printh FF\n  printh FF\n  printh FF\n')
POWEROFF = ('on b0.down:\n  printh 2A\n  printh F1\n  print "sudo poweroff"\n'
            '  printh FF\n  printh FF\n  printh FF\n')


def cut_sheets(png, rows):
    """Cut the atlas into sheets of so many rows.  The kit has put the whole of it last into the list of pictures: the
    first sheet takes that place, the others follow it.  Returns the number of the first one."""
    app_path = os.path.join(kit.OUTDIR, "app.toml")
    app = kit.read(app_path)
    pictures = tomllib.loads(app)["pictures"]
    first = len(pictures) - 1
    with Image.open(os.path.join(TOOLS, png)) as im:
        for n, top in enumerate(range(0, im.height, rows)):
            name = f"picture-{first + n:04d}"
            assert (name in pictures) == (n == 0), f"{name}: the atlas is not the last picture"
            im.crop((0, top, im.width, min(top + rows, im.height))).save(
                os.path.join(kit.OUTDIR, "pictures", name + ".png"))
            pictures += [name] if n else []
    kit.write(app_path, kit.set_list(app, "pictures", pictures))
    print(f"atlas: pictures {first} to {len(pictures) - 1}")
    return first


def on_sheet(crop, first, rows):
    """A crop as xpic wants it: with the row on its sheet, and the number of that, the first of which is picture `first`."""
    *rest, row = map(int, crop.split(","))
    assert row // rows == (row + rest[3] - 1) // rows, f"{crop}: on two sheets"
    return ",".join(map(str, (*rest, row % rows, first + row // rows)))


def on_sheets(lanes, first, rows):
    """Lanes with their crops like that."""
    def args(crops):
        return [on_sheet(crop, first, rows) for crop in crops]
    return [{**lane, "steps": [args(step) for step in lane["steps"]], "plain": args(lane["plain"])} for lane in lanes]


def chain(steps, step=STEP):
    """Paint one step of a lane.  Steps come in groups of ten, so a tick compares some thirty
    times at most, not once per step."""
    code = []
    for first in range(0, len(steps), 10):
        group = []
        for n in range(first, min(first + 10, len(steps))):
            group += kit.block(f"{step}=={n}", [f"xpic {crop}" for crop in steps[n]])
        code += kit.block(f"{step}>={first}", kit.block(f"{step}<{first + 10}", group))
    return code


def own_steps(lanes, lap):
    """Lengths of the shorter laps -> the variable that counts them."""
    return {n: OWN_STEP.format(i) for i, n in
            enumerate(sorted({len(lane["steps"]) for lane in lanes} - {lap, 1}))}


def moving(lanes):
    """The lanes with a gate and a light that circles behind it; the others with a gate stand still."""
    return [lane for lane in lanes if lane["gate"] and len(lane["steps"]) > 1]


def standing(lanes):
    return [lane for lane in lanes if lane["gate"] and len(lane["steps"]) == 1]


def gate_code(gate, idle):
    """Whether a gate is open, into GATE.  One field: it shows something other than the texts of an idle host.  Several:
    one of them shows anything; they belong to our helper, which writes no such texts."""
    if isinstance(gate, str):
        return [f"{GATE}=1"] + [line for text in ("", *idle) for line in kit.block(f'{gate}.txt=="{text}"', [f"{GATE}=0"])]
    return [f"{GATE}=0"] + [line for field in gate for line in kit.block(f'{field}.txt!=""', [f"{GATE}=1"])]


def fx_code(lanes, idle, lap):
    """The event of fxtimer.  All pages count the same ticks, fxs0.  Lanes with a shorter lap take
    the remainder.  Those that run all the time and have the same lap share one chain of comparisons, so
    the home page does not look for the tick once per light."""
    if not lanes:
        return []
    code = ["fxs0++"] + kit.block(f"fxs0>={lap}", ["fxs0=0"])
    own = own_steps(lanes, lap)
    code += [f"{step}=fxs0%{n}" for n, step in own.items()]
    together = {}
    for lane in lanes:
        if not lane["gate"]:
            together.setdefault(len(lane["steps"]), []).append(lane["steps"])
    for n, steps in together.items():
        code += chain([sum(of_tick, []) for of_tick in zip(*steps)], own.get(n, STEP))
    for n, lane in enumerate(moving(lanes), FIRST_LIT):
        code += gate_code(lane["gate"], idle)
        code += kit.block(f"{GATE}==1", chain(lane["steps"], own.get(len(lane["steps"]), STEP)))
        # the call is over: the border at rest once
        code += kit.block(f"{GATE}==0&&{LIT.format(n)}==1", [f"xpic {crop}" for crop in lane["plain"]])
        code += [f"{LIT.format(n)}={GATE}"]
    for n, lane in enumerate(standing(lanes)):
        code += gate_code(lane["gate"], idle)
        shown = SHOWN.format(n) + ".val"        # nothing moves here: paint it when it changes, not at every tick
        code += kit.block(f"{GATE}!={shown}", [f"{shown}={GATE}", *(
            line for on, crops in ((1, lane["steps"][0]), (0, lane["plain"]))
            for line in kit.block(f"{GATE}=={on}", [f"xpic {crop}" for crop in crops]))])
    return code


def event(page, name):
    """The code of an event, "" if the page has none."""
    m = re.search(r"^on %s:[ \t]*\n(.*?)(?=^on |\Z)" % re.escape(name), kit.read(kit.nx(page)),
                  re.M | re.S)
    return m[1] if m else ""


def end_event(page, name, code):
    """Put code last in an event the page has.  kit.add_event() puts it first."""
    old = event(page, name)
    assert old, f"{page}.nx has no {name}"
    body = old.rstrip()
    new = body + "".join(f"\n  {line}" for line in code) + old[len(body):]
    kit.write(kit.nx(page), kit.read(kit.nx(page)).replace(old, new, 1))


def neon_code(page, neons, running):
    """The code of the fields in neon, with the numbers their fonts have in the project."""
    fonts = tomllib.loads(kit.read(os.path.join(kit.OUTDIR, "app.toml")))["fonts"]
    end_event(page, "fxtimer.timer", fb2_trials.neon_code(
        neons, {name: n for n, name in enumerate(fonts)}, running))
    edit_components(page, lambda comps: comps + fb2_trials.variables(neons, comps))


def slim_home():
    """For a screen with little memory: every page pays for what is global.  So the fields of the home page that fxtimer fills
    itself, from others, are not kept there while another page is open.  The call and the frequencies are back when the page is
    drawn, the clock and the temperature with the first tick."""
    filled = {*fb2_trials.STEADY, fb2_temp.SHOWN, fb2_clock.ZONE_CELL, *fb2_clock.LOCAL, *fb2_clock.CELLS}
    edit_components("MMDVM", lambda comps: [
        {k: v for k, v in c.items() if k != "vscope" or c["name"] not in filled} for c in comps])
    kit.add_event("MMDVM", "MMDVM.load", [f"{field}.txt={source}.txt" for field, source in fb2_trials.STEADY.items()])


def share_plates():
    """For a screen whose plates do not all fit into the flash: every page gets its plate in pieces, which it shares with other
    pages, see fb2_shared.py.  The first piece takes the place of the plate, the others follow it, below all else on the page,
    and the numbers of the plates in the list of pictures go to the first pieces."""
    import fb2_shared                           # not above: it needs numpy, and the other screens do without
    app_path = os.path.join(kit.OUTDIR, "app.toml")
    app = kit.read(app_path)
    lists = tomllib.loads(app)
    pictures, docs, plates, numbers_free, stored = lists["pictures"], {}, {}, [], {}
    for page in lists["pages"]:
        docs[page] = tomllib.loads(kit.read(os.path.join(kit.OUTDIR, "pages", page + ".page.toml")))
        first = docs[page]["component"][0]
        assert [first[k] for k in "xywh"] == [0, 0, F.DW, F.DH], f"{page}: {first['name']} is not its plate"
        with Image.open(os.path.join(kit.OUTDIR, "pictures", first["pic"] + ".png")) as im:
            plates[page] = im.convert("RGB")
        numbers_free.append(first["pic"])
    alike = [page for page, timers in kit.FLAG_TIMERS.items() if timers is kit.ONE_CALLER], list(fb2_select.PAGE.values())
    colours, boxes = fb2_shared.cut(plates, alike)
    for page, doc in docs.items():
        plate, own, pieces = plates[page], "#%06X" % colours[page], []
        again = Image.new("RGB", plate.size, own)
        for n, box in enumerate(boxes[page]):
            part = plate.crop(box)
            look = part.size, part.tobytes()
            if look not in stored:
                if numbers_free:
                    stored[look] = numbers_free.pop(0)
                else:
                    stored[look] = f"picture-{len(pictures):04d}"
                    pictures.append(stored[look])
                part.save(os.path.join(kit.OUTDIR, "pictures", stored[look] + ".png"))
            pieces.append({"name": PIECE.format(n) if n else doc["component"][0]["name"], "type": "picture",
                           **dict(zip("xywh", (*box[:2], *part.size))), "pic": stored[look]})
            again.paste(part, box[:2])
        assert again.tobytes() == plate.tobytes(), f"{page}: the pieces do not make the plate"
        kit.write(os.path.join(kit.OUTDIR, "pages", page + ".page.toml"),
                  kit.dump_page({**doc["page"], "bco": own}, pieces + doc["component"][1:]))
    assert not numbers_free, "fewer pieces than plates"
    kit.write(app_path, kit.set_list(app, "pictures", pictures))
    size = sum(wide * high * 2 for (wide, high), _ in stored)
    print(f"plates: {len(stored)} pieces, {max(map(len, boxes.values()))} on a page at most, {size} bytes instead of "
          f"{len(plates) * F.DW * F.DH * 2}")


def from_plate(page, box):
    """The crops that bring back a part of the plate of a page, as xpic wants them: from the plate, or from the pieces of it."""
    with open(os.path.join(kit.OUTDIR, "pages", page + ".page.toml"), "rb") as fh:
        comps = tomllib.load(fh)["component"]
    (x, y, w, h), out, area = box, [], 0
    for c in comps:
        if c is comps[0] or re.fullmatch(PIECE.format(r"\d+"), c["name"]):
            left, top = max(x, c["x"]), max(y, c["y"])
            wide, high = min(x + w, c["x"] + c["w"]) - left, min(y + h, c["y"] + c["h"]) - top
            if wide > 0 and high > 0:
                out.append(",".join(map(str, (left, top, wide, high, left - c["x"], top - c["y"], int(c["pic"].rpartition("-")[2])))))
                area += wide * high
    assert area == w * h, f"{page}: not all of {box} is on its plate"
    return out


def drop_timer(page):
    """Take fxtimer off a page that has nothing to move."""
    src = re.sub(r"^on fxtimer\.timer:[ \t]*\n.*?(?=^on |\Z)", "", kit.read(kit.nx(page)),
                 flags=re.M | re.S)
    src = re.sub(r"^  fxtimer\.tim=\d+\n", "", src, flags=re.M)
    src = re.sub(r"^on [\w.]+:[ \t]*\n\s*(?=^on |\Z)", "", src, flags=re.M)     # empty events
    kit.write(kit.nx(page), src.rstrip("\n") + "\n" if src.strip() else "")


def edit_components(page, change):
    path = os.path.join(kit.OUTDIR, "pages", page + ".page.toml")
    doc = tomllib.loads(kit.read(path))
    kit.write(path, kit.dump_page(doc["page"], change(doc["component"])))


def add_pages(pages, src, dest):
    """Copy the base project and give the copy an empty page for each one it lacks, at the END of
    the list: the order is the page number.  The kit fills them like the others, but it can add text fields only; so
    the flags are here from the start, blank ones.  Our buttons, there and on pages of the base, wear a picture of
    the base until own_pictures() has theirs.  Returns the names of the pages."""
    shutil.copytree(src, dest)
    app_path = os.path.join(dest, "app.toml")
    app = kit.read(app_path)
    have = tomllib.loads(app)["pages"]
    added = [page for page in pages if page not in have]
    for page in pages:
        buttons = [{"name": name, "type": "button", "sta": 2, "pic": kit.BLANK_FLAG, "txt": ""}
                   for name in pages[page]["own"]]
        path = os.path.join(dest, "pages", page + ".page.toml")
        if page in added:
            flags = [{"name": name, "type": "picture", "pic": kit.BLANK_FLAG}
                     for name, c in pages[page]["components"].items() if c["type"] == "picture"]
            kit.write(path, kit.dump_page(
                {"name": page, "type": "page", "x": 0, "y": 0, "w": 0, "h": 0, "bco": "#000000"},
                buttons + flags))
        elif buttons:
            doc = tomllib.loads(kit.read(path))
            kit.write(path, kit.dump_page(doc["page"], doc["component"] + buttons))
    kit.write(app_path, kit.set_list(app, "pages", have + added))
    return added


def add_pictures(pngs):
    """Append pictures to the list, button -> file.  Returns their names, which end with their numbers."""
    app_path = os.path.join(kit.OUTDIR, "app.toml")
    app, names = kit.read(app_path), {}
    pictures = tomllib.loads(app)["pictures"]
    for button, png in pngs.items():
        names[button] = f"picture-{len(pictures):04d}"
        assert names[button] not in pictures, f"{names[button]} exists already"
        shutil.copyfile(os.path.join(TOOLS, png),
                        os.path.join(kit.OUTDIR, "pictures", names[button] + ".png"))
        pictures.append(names[button])
    kit.write(app_path, kit.set_list(app, "pictures", pictures))
    return names


def own_pictures(page, own):
    """Append the pictures of our buttons on a page to the list, and put them on.  Returns their numbers."""
    names = add_pictures(own)
    edit_components(page, lambda comps: [
        {**c, "pic": names[c["name"]], "pic2": names[c["name"]]} if c["name"] in names else c
        for c in comps])
    return numbers(names)


def numbers(names):
    """The numbers event code knows pictures by."""
    return {button: int(name.rpartition("-")[2]) for button, name in names.items()}


def tint_var(field):
    """The variable that keeps the text a tinted field had last time."""
    return "last" + field


def tint_code(tints):
    """Colour of the fields that name a mode, set only when their text has changed."""
    code = []
    for field, colours in tints.items():
        last = tint_var(field)
        body = [f"{last}.txt={field}.txt", f"{field}.pco=65535"]        # an unknown mode is white
        for text, colour in colours.items():
            body += kit.block(f'{field}.txt=="{text}"',
                              [f"{field}.pco={fb2_temp.panel_colour(colour)}"])
        code += kit.block(f"{field}.txt!={last}.txt", body)
    return code


def callers_code(info):
    """The ways to the page Callers and back, and the colours of its modes."""
    src = kit.read(kit.nx("MMDVM"))
    assert REBOOT in src, "MMDVM.nx: the reboot event of b1 is not as expected"
    kit.write(kit.nx("MMDVM"), src.replace(REBOOT, f"on b1.up:\n  page {CALLERS}\n", 1))
    kit.add_event(CALLERS, "b0.up", ["page MMDVM"])
    kit.add_event(CALLERS, "fxtimer.timer", tint_code(info["tints"]))
    edit_components(CALLERS, lambda comps: comps + [
        {"name": tint_var(field), "type": "variable", "sta": 1, "txt": "",
         "txt_maxl": info["components"][field]["txt_maxl"]} for field in info["tints"]])


def rows_code(info):
    """The rows of Callers open the page Map.  They are global now, so that it can read them, and so that they are still there
    when it goes back."""
    rows = {name for row in range(1, fb2_map.ROWS + 1) for name in (*fb2_map.row_fields(row), f"{fb2_map.FLAG}{row}")}
    edit_components(CALLERS, lambda comps: [{**c, "vscope": 1} if c["name"] in rows else c for c in comps]
                    + fb2_select.touch_areas(info["touch"]))
    for name, code in fb2_map.callers_events(BLANK).items():
        kit.add_event(CALLERS, name, code)


def map_page(model):
    """The page Map itself, with its fonts and pictures, all of them behind those of the other pages.  model: any font of the
    screen."""
    import fb2_earth                            # not above: it needs scipy, and the tests import this file without it
    fb2_earth.build(model, F.OUT)
    app_path = os.path.join(kit.OUTDIR, "app.toml")
    app = kit.read(app_path)
    lists = tomllib.loads(app)
    files = fb2_map.write_fonts(model, F.OUT)
    for name, path in files.items():
        shutil.copyfile(path, os.path.join(kit.OUTDIR, "fonts", name + ".zi"))
    fonts = lists["fonts"] + list(files)
    kit.write(app_path, kit.set_list(kit.set_list(app, "fonts", fonts), "pages", lists["pages"] + [fb2_map.PAGE]))
    with open(os.path.join(F.OUT, fb2_earth.FILE), encoding="ascii") as fh:
        maps = json.load(fh)
    days = [fb2_earth.DAY.format(n) for n in range(len(maps["sides"]) + len(maps["states"]))]
    names = add_pictures({name: os.path.join(F.OUT, name) for name in (fb2_earth.SPACE, *days)})
    kit.write(os.path.join(kit.OUTDIR, "pages", fb2_map.PAGE + ".page.toml"), kit.dump_page(
        {"name": fb2_map.PAGE, "type": "page", "x": 0, "y": 0, "w": F.DW, "h": F.DH, "bco": F.P["bg"]},
        fb2_map.components(names[fb2_earth.SPACE])))
    at = numbers(names)
    code = fb2_map.events({name: n for n, name in enumerate(fonts)}, {"space": at[fb2_earth.SPACE], "day": at[days[0]]}, BLANK, maps["number"])
    for name, lines in code.items():
        kit.add_event(fb2_map.PAGE, name, lines)
    shutil.copyfile(os.path.join(F.OUT, fb2_earth.FILE), os.path.join(os.path.dirname(TOOLS), "host", fb2_earth.FILE))
    print(f"page {fb2_map.PAGE}: maps {maps['number']}, pictures {at[fb2_earth.SPACE]} to {at[days[-1]]}, fonts {len(lists['fonts'])} to {len(fonts) - 1}")


def in_badge(page, answer, crop):
    """The code that shows the answer to UNLINK on the badge of a page.  answer: from the layout; crop: turns one of its
    crops into the arguments of xpic."""
    fonts = tomllib.loads(kit.read(os.path.join(kit.OUTDIR, "app.toml")))["fonts"]
    return fb2_select.badge_code(answer["box"], crop(answer["empty"]), from_plate(page, answer["box"]),
                                 fonts.index(answer["font"]), *(fb2_temp.panel_colour(answer[k]) for k in ("color", "fill")))


def selector_code(pages, crop):
    """The selectors, the ways to them, and the buttons Unlink Reflector and UNLINK.  crop: as for in_badge()."""
    src = kit.read(kit.nx("MMDVM"))
    assert POWEROFF in src, "MMDVM.nx: the power-off event of b0 is not as expected"
    kit.write(kit.nx("MMDVM"), src.replace(POWEROFF, "", 1))
    jobs = [("MMDVM", fb2_select.home_events(), fb2_select.variables(home=True))]
    jobs += [(page, fb2_select.events(key), fb2_select.variables()) for key, page in fb2_select.PAGE.items()]
    for key in fb2_select.SELECT:
        events, variables = fb2_select.mode_events(key), fb2_select.variables(home=True)
        if "answer" in pages[key]:
            events["fxtimer.timer"] += in_badge(key, pages[key]["answer"], crop)
            variables += fb2_select.badge_variables()
        jobs.append((key, events, variables))
    for page, events, variables in jobs:
        for name, code in events.items():
            kit.add_event(page, name, code)
        edit_components(page, lambda comps: comps + variables + fb2_select.touch_areas(pages[page]["touch"]))


def host_code():
    """The field for the name of the hotspot's software: global, so it lasts and can be written from every page.  And the
    line on Info that is made from it."""
    edit_components(fb2_host.PAGE, lambda comps: [
        {**c, "vscope": 1} if c["name"] == fb2_host.FIELD else c for c in comps])
    kit.add_event("Info", "fxtimer.timer", fb2_host.credit_code())
    edit_components("Info", lambda comps: comps + fb2_host.variables())


def restart_code(info):
    """The buttons on Info that restart something, with their second pictures.  After those of the new pages, so that no
    number of an older picture changes."""
    page = fb2_restart.PAGE
    rest, again = own_pictures(page, info["own"]), numbers(add_pictures(info["again"]))
    for name, code in fb2_restart.events(rest, again).items():
        kit.add_event(page, name, code)
    edit_components(page, lambda comps: comps + fb2_restart.variables())


def apply(layout_name):
    with open(os.path.join(TOOLS, layout_name), encoding="utf-8") as fh:
        layout = json.load(fh)
    anim, pages = layout["anim"], layout["pages"]
    for name, path in layout["fonts"].items():  # those the build has drawn, if it ran before, not now
        F._zi.setdefault(name, panel_font.ZiFont(os.path.join(TOOLS, path)))
    laps, idle, lap, sheet = anim["laps"], anim["idle"], anim["lap"], anim["sheet"]
    kit.fx_code = lambda lanes, atlas: fx_code(on_sheets(lanes, atlas, sheet), idle, lap)
    said, base = io.StringIO(), kit.SRC
    with tempfile.TemporaryDirectory() as scratch:
        kit.SRC = os.path.join(scratch, "base")
        added = add_pages(pages, base, kit.SRC)
        try:
            with contextlib.redirect_stdout(said):
                kit.apply(layout_name)
        finally:                                # "steps" are lanes here
            kit.SRC = base
            print(re.sub(r"lights in (\d+) steps", r"lanes: \1", said.getvalue()), end="")
    app_path = os.path.join(kit.OUTDIR, "app.toml")
    kit.write(app_path, kit.set_key(kit.read(app_path), "encoding", fb2_fonts.ENCODING))
    if SMALL:
        slim_home()
    first = cut_sheets(anim["atlas"], sheet)    # before any other picture, their numbers are in the code already
    if LARGE:
        share_plates()
    for page in added:
        own_pictures(page, pages[page]["own"])
    print("new pages:", ", ".join(added))

    lits = max(len(moving(lanes)) for lanes in laps.values())
    program = os.path.join(kit.OUTDIR, "program.nx")
    src, old = kit.read(program), "int fxs0=0,fxs1=0\n"
    assert old in src, "program.nx: the variables of the kit are not where they were"
    names = [GATE] + [LIT.format(FIRST_LIT + i) for i in range(lits)] + [fb2_scroll.COUNT]
    names += sorted({step for lanes in laps.values() for step in own_steps(lanes, lap).values()})
    clock = (fb2_clock.TICKS, *fb2_clock.HANDS, fb2_clock.HANDS_OFF, fb2_clock.SHOWN_ORDER)
    maps = fb2_map.made_for(F.DW, F.DH)
    kit.write(program, src.replace(old, old + "".join(
        "int " + ",".join(f"{n}=0" for n in line) + "\n" for line in (names, clock))
        + fb2_select.program_line() + "\n" + (fb2_map.program_line() + "\n") * maps, 1))

    for page, lanes in laps.items():
        if not lanes:
            drop_timer(page)
            edit_components(page, lambda comps: [c for c in comps if c["name"] != "fxtimer"])
        if standing(lanes):
            edit_components(page, lambda comps: comps + [
                {"name": SHOWN.format(n), "type": "variable", "sta": 0, "val": 0} for n in range(len(standing(lanes)))])
    for page, fields in anim["scroll"].items():
        if fields:
            assert laps[page], f"{page}: running texts need fxtimer"
            kit.add_event(page, "fxtimer.timer", fb2_scroll.scroll_code(fields))
            edit_components(page, lambda comps: fb2_scroll.components(comps, fields))
    for page, neons in anim["neon"].items():
        neon_code(page, neons, anim["scroll"][page])
    callers_code(pages[CALLERS])
    if maps:
        rows_code(pages[CALLERS])
    selector_code(pages, lambda crop: on_sheet(crop, first, sheet))
    host_code()
    restart_code(pages[fb2_restart.PAGE])
    kit.add_event("MMDVM", "fxtimer.timer", fb2_trials.steady_code() + fb2_temp.temp_code() + fb2_clock.home_code())
    edit_components("MMDVM", lambda comps: comps + fb2_clock.home_variables() + fb2_driver.variables(home=True) + [
        {"name": n, "type": "variable", "sta": 1, "txt": "", "txt_maxl": maxl} for n, maxl in fb2_temp.TEXT_VARS.items()] + [
        {"name": n, "type": "variable", "sta": 0, "val": 0} for n in fb2_temp.NUMBER_VARS])
    for page in fb2_clock.CORNERS:
        host = page in fb2_clock.HOST_WRITES
        kit.add_event(page, "fxtimer.timer", fb2_clock.corner_code(host))
        edit_components(page, lambda comps: comps + fb2_clock.corner_variables(host)
                        + (fb2_driver.variables(brief=SMALL) if host else []))
    for page in laps:                           # last, so that no component gets another number
        edit_components(page, lambda comps: comps + [fb2_driver.touch_area()])
    for page in laps:
        path = os.path.join(kit.OUTDIR, "pages", page + ".page.toml")
        have = [c["name"] for c in tomllib.loads(kit.read(path))["component"]]
        assert len(have) == len(set(have)), f"{page}: two components have the same name"
    if maps:
        map_page(next(iter(F._zi.values())))

    print("event code, bytes: page, fxtimer, whole page")
    for page in laps:
        print(f"  {page:8}{len(event(page, 'fxtimer.timer').encode()):8}"
              f"{len(kit.read(kit.nx(page)).encode()):8}")

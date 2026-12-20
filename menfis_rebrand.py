#!/usr/bin/env python3
"""
Menfis rebrand for a SmartTube fork.

Run from the repository root (the folder that contains `smarttubetv/` and `common/`):

    python3 menfis_rebrand.py

What it does (safe to run repeatedly):
  1. Renames the app to "Menfis" and gives it its own package id (app.menfis.tv),
     so it installs next to the original apps instead of replacing them.
  2. Removes every visible "YouTube" label from the strings (all languages).
  3. Repaints the theme: black background, violet accents (the default
     "Dark Grey" scheme, the Red scheme and the Teal scheme all become violet).
  4. Generates new black/violet icon, banner and logos.
  5. Switches off the original app's updater (it would offer to install SmartTube).
  6. Removes Firebase config (telemetry, and it is tied to the old package id).

Ads: SmartTube has no ad code at all, and SponsorBlock is on by default.
"""
import glob
import os
import re
import sys

NEW_APP_ID = "app.menfis.tv"
APP_NAME = "Menfis"

# Violet palette
V500 = "#8B5CF6"
V600 = "#7C3AED"
V700 = "#6D28D9"
V800 = "#5B21B6"
V900 = "#2E1065"
V300 = "#C4B5FD"
V200 = "#DDD6FE"
INK = "#0B0712"      # near black with a hint of violet
CARD = "#150C26"     # dark violet for cards

changes = []


def log(msg):
    changes.append(msg)
    print(msg)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def find_one(*candidates):
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


# ---------------------------------------------------------------- gradle ----
def patch_gradle():
    path = find_one("smarttubetv/build.gradle")
    if not path:
        log("!! smarttubetv/build.gradle not found - run this from the repo root")
        sys.exit(1)
    text = read(path)
    orig = text

    text = re.sub(r'(defaultConfig\s*\{[^}]*?applicationId\s*")[^"]+(")', r'\g<1>app.menfis\g<2>', text, count=1, flags=re.S)
    # stable flavor gets the new id (this is the flavor we build)
    text, n1 = re.subn(r'(ststable\s*\{\s*applicationId\s*")[^"]+(")',
                       r'\g<1>%s\g<2>' % NEW_APP_ID, text)
    # keep the other flavors from clashing with the original apps
    text = re.sub(r'(stbeta\s*\{\s*applicationId\s*")[^"]+(")',
                  r'\g<1>app.menfis.beta\g<2>', text)
    text = re.sub(r'(stfdroid\s*\{\s*applicationId\s*")[^"]+(")',
                  r'\g<1>app.menfis.fdroid\g<2>', text)
    # apk file name
    text, n2 = re.subn(r'def project = "SmartTube"', 'def project = "Menfis"', text)

    if text != orig:
        write(path, text)
    log("gradle: applicationId -> %s (%s), apk name -> Menfis (%s)" % (NEW_APP_ID, "ok" if n1 else "NOT FOUND", "ok" if n2 else "NOT FOUND"))

    gs = "smarttubetv/google-services.json"
    if os.path.exists(gs):
        os.remove(gs)
        log("removed %s (Firebase is tied to the old package id)" % gs)


# --------------------------------------------------------------- strings ----
def set_string(path, name, value):
    """Replace the text of <string name="..."> keeping CDATA if it was used."""
    text = read(path)
    pat = re.compile(r'(<string\b[^>]*\bname="%s"[^>]*>)(.*?)(</string>)' % re.escape(name), re.S)
    m = pat.search(text)
    if not m:
        return False
    inner = m.group(2)
    new_inner = "<![CDATA[%s]]>" % value if "CDATA" in inner else value
    text = text[:m.start()] + m.group(1) + new_inner + m.group(3) + text[m.end():]
    write(path, text)
    return True


def patch_app_name():
    n = 0
    for path in glob.glob("smarttubetv/src/*/res/values/strings.xml"):
        for key in ("app_name", "browse_title"):
            if set_string(path, key, APP_NAME):
                n += 1
    log("strings: app_name/browse_title set to %s in %d places" % (APP_NAME, n))


# Hand-written replacements where just swapping the word would read wrong.
HAND = {
    "values": {
        "create_playlist_note": "NOTE: It won\\'t be seen in other apps",
        "add_device_view_description": "To link the device enter this code in the video app on your phone in section Settings/Watch on TV\\nNOTE: This only works with the Gboard keyboard!",
        "remote_control_dial": "Show in cast list (DIAL)",
    },
    "values-ru": {
        "create_playlist_note": "ВНИМАНИЕ: Его не будет видно в других приложениях",
        "add_device_view_description": "Чтобы привязать устройство, введите этот код в видеоприложении на телефоне в разделе Настройки/Смотреть на ТВ\\nПРИМЕЧАНИЕ. Работает только с клавиатурой Gboard.",
        "remote_control_dial": "Показывать в списке трансляции (DIAL)",
    },
}

YT_RE = re.compile(r'(?<![/.A-Za-z0-9_])You ?[Tt]ube(?![A-Za-z0-9_]*\.(?:com|be)\b)')


def patch_strings():
    hand = 0
    for folder, items in HAND.items():
        path = "common/src/main/res/%s/strings.xml" % folder
        if os.path.exists(path):
            for k, v in items.items():
                if set_string(path, k, v):
                    hand += 1
    swapped = 0
    files = glob.glob("common/src/main/res/*/strings.xml") + glob.glob("smarttubetv/src/main/res/*/strings.xml")
    for path in files:
        text = read(path)
        new, n = YT_RE.subn(APP_NAME, text)
        if n:
            write(path, new)
            swapped += n
    log("strings: %d hand-written texts, %d other 'YouTube' words replaced with %s" % (hand, swapped, APP_NAME))


# ---------------------------------------------------------------- colors ----
COLORS_COMMON = {
    "red": V500,
    "semi_red": V600,
    "light_red": V300,
    "dark_red": V800,
    "leanback": V600,
    "grey": "#1A1226",
}

COLORS_TV = {
    "fastlane_background": V600,
    "fastlane_background_dark": V900,
    "search_opaque": V600,
    "card_default_background": V600,
    "card_default_background_dark": V900,
    "shelf_background": "#17101F",
    "shelf_background_dark": "#000000",
    "scheme_grey_background": INK,
    "scheme_grey_background_dark": INK,
    "scheme_grey_card_background_dark": CARD,
    "scheme_red_background": INK,
    "scheme_red_shelf_background_dark": "#000000",
    "scheme_red_card_background_dark": V900,
    "primary_dark": V800,
    "primary_light": V200,
    "primary": V600,
    "icon_alt_background": "#2A1F51",
}


def set_colors(path, mapping):
    if not os.path.exists(path):
        log("!! %s not found" % path)
        return
    text = read(path)
    done = 0
    for name, value in mapping.items():
        pat = re.compile(r'(<color\s+name="%s"\s*>)[^<]*(</color>)' % re.escape(name))
        text, n = pat.subn(r"\g<1>%s\g<2>" % value, text)
        done += n
    write(path, text)
    log("colors: %s -> %d of %d values changed" % (path, done, len(mapping)))


def patch_colors():
    set_colors("common/src/main/res/values/colors.xml", COLORS_COMMON)
    set_colors("smarttubetv/src/main/res/values/colors.xml", COLORS_TV)


# --------------------------------------------------------------- updater ----
UPDATE_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string-array name="update_urls">
        <!-- Menfis: updater disabled (original one would offer to install SmartTube) -->
        <item>https://127.0.0.1/menfis_no_updates.json</item>
    </string-array>
</resources>
"""


def patch_updater():
    n = 0
    for path in glob.glob("common/src/*/res/values/update_urls.xml"):
        if "/main/" in path:
            continue
        write(path, UPDATE_XML)
        n += 1
    log("updater: disabled in %d flavor files" % n)


def patch_old_ids():
    """If some xml still hardcodes an old applicationId, point it at the new one."""
    old_ids = ["org.smarttube.stable", "org.smarttube.beta", "app.smarttube.stable", "app.smarttube.fdroid"]
    n = 0
    for root, _, files in os.walk("."):
        if "/.git" in root or "/build" in root:
            continue
        for fn in files:
            if not fn.endswith(".xml"):
                continue
            path = os.path.join(root, fn)
            try:
                text = read(path)
            except Exception:
                continue
            new = text
            for old in old_ids:
                new = new.replace(old, NEW_APP_ID)
            if new != text:
                write(path, new)
                n += 1
                log("old package id replaced in %s" % path)
    if not n:
        log("old package ids: none hardcoded in xml files")


# ----------------------------------------------------------------- icons ----
def make_icons():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        log("!! Pillow is not installed, icons were not changed (pip install pillow)")
        return

    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    def tv_mark(size, body, letter, with_stand=True, bg=None):
        """TV with a bold M on the screen. Drawn at 4x and scaled down for smooth edges."""
        k = 4
        s = size * k
        img = Image.new("RGBA", (s, s), bg if bg else (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # screen
        x0, y0 = 0.03 * s, 0.10 * s
        x1, y1 = 0.97 * s, 0.78 * s
        d.rounded_rectangle([x0, y0, x1, y1], radius=0.11 * s, fill=body)
        # stand
        if with_stand:
            d.rounded_rectangle([0.18 * s, 0.86 * s, 0.82 * s, 0.94 * s], radius=0.04 * s, fill=body)
        # letter M as a thick round-joined polyline
        t = 0.085 * s
        lx0, lx1 = 0.28 * s, 0.72 * s
        ly0, ly1 = 0.25 * s, 0.63 * s
        pts = [(lx0, ly1), (lx0, ly0), ((lx0 + lx1) / 2, ly0 + (ly1 - ly0) * 0.62), (lx1, ly0), (lx1, ly1)]
        d.line(pts, fill=letter, width=int(t), joint="curve")
        r = t / 2
        for (px, py) in (pts[0], pts[-1], pts[1], pts[3]):
            d.ellipse([px - r, py - r, px + r, py + r], fill=letter)
        return img.resize((size, size), Image.LANCZOS)

    white = (255, 255, 255, 255)
    violet = rgb(V600) + (255,)
    grey = (156, 163, 175, 255)

    def banner(w, h):
        bg = rgb(INK)
        img = Image.new("RGB", (w, h), bg)
        mark = tv_mark(int(h * 0.50), violet, white)
        font = None
        for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                   "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"):
            if os.path.exists(fp):
                try:
                    font = ImageFont.truetype(fp, int(h * 0.20))
                    break
                except Exception:
                    pass
        d = ImageDraw.Draw(img)
        if font:
            text = "menfis"
            tw = d.textlength(text, font=font)
            gap = int(h * 0.06)
            total = mark.width + gap + tw
            x = int((w - total) / 2)
            img.paste(mark, (x, int((h - mark.height) / 2)), mark)
            d.text((x + mark.width + gap, h / 2), text, font=font, fill=rgb(V300), anchor="lm")
        else:
            m = tv_mark(int(h * 0.62), violet, white)
            img.paste(m, (int((w - m.width) / 2), int((h - m.height) / 2)), m)
        return img

    targets = {
        "app_icon.png": lambda: tv_mark(320, violet, white),
        "app_icon_alt.png": lambda: tv_mark(320, violet, white),
        "app_logo.png": lambda: tv_mark(180, violet, white),
        "app_logo_semi_red.png": lambda: tv_mark(180, violet, white),
        "app_logo_semi_grey.png": lambda: tv_mark(180, grey, (20, 20, 20, 255)),
        "app_banner.png": lambda: banner(640, 360),
    }
    n = 0
    for path in glob.glob("smarttubetv/src/*/res/mipmap-nodpi*/*.png"):
        name = os.path.basename(path)
        if name in targets:
            img = targets[name]()
            if name == "app_banner.png":
                # keep the original canvas size
                try:
                    w, h = Image.open(path).size
                except Exception:
                    w, h = 640, 360
                img = banner(w, h)
            img.save(path)
            n += 1
    log("icons: %d image files regenerated" % n)


def main():
    if not os.path.isdir("smarttubetv") or not os.path.isdir("common"):
        print("Run this from the repo root (folder with smarttubetv/ and common/).")
        sys.exit(1)
    patch_gradle()
    patch_app_name()
    patch_strings()
    patch_colors()
    patch_updater()
    patch_old_ids()
    make_icons()
    print("\nDone: Menfis rebrand applied (%d steps)." % len(changes))


if __name__ == "__main__":
    main()

"""Porównuje znaczenie dwóch konfiguracji Klippera (tak jak czyta je Klipper: include, nadpisywanie, SAVE_CONFIG)."""
import configparser, glob, io, os, re, sys

def load(path, seen=None):
    d = os.path.dirname(path)
    txt = open(path).read()
    out = []
    for line in txt.splitlines():
        m = re.match(r"^\s*\[include\s+(.+?)\]\s*$", line)
        if m:
            for p in sorted(glob.glob(os.path.join(d, m.group(1)))):
                out.append(load(p))
        else:
            out.append(line)
    return "\n".join(out)

def parse(path):
    txt = load(path)
    auto = ""
    if "#*# <----" in txt:
        i = txt.index("#*# <----"); auto = txt[i:]; txt = txt[:i]
        auto = "\n".join(l[4:] if l.startswith("#*# ") else l[3:] for l in auto.splitlines()[2:] if l.startswith("#*#"))
    res = {}
    for chunk in (txt, auto):
        cp = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(";", "#"))
        cp.read_file(io.StringIO(chunk))
        for s in cp.sections():
            res.setdefault(s, {}).update({k: v for k, v in cp.items(s)})
    return res

a, b = parse(sys.argv[1]), parse(sys.argv[2])
diff = 0
for s in sorted(set(a) | set(b)):
    if s not in a or s not in b:
        print("SEKCJA tylko w", "starym" if s in a else "nowym", ":", s); diff += 1; continue
    for k in sorted(set(a[s]) | set(b[s])):
        va = re.sub(r"\s+", " ", a[s].get(k, "<brak>")).strip(); vb = re.sub(r"\s+", " ", b[s].get(k, "<brak>")).strip()
        if va != vb:
            print("RÓŻNICA", s, k, "|", va[:80], "|", vb[:80]); diff += 1
print("sekcji:", len(a), "/", len(b), "różnic:", diff)

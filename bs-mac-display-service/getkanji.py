"""Makes data/japanese.otf: Noto Sans JP Bold with only the letters the Japanese lessons use. Run it again when lessons.py has a new kanji.

  python3 bs-mac-display-service/getkanji.py /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc

It needs fonttools, and Debian's fonts-noto-cjk. The font is Adobe's and Google's, under the SIL Open Font License 1.1: data/japanese-OFL.txt."""
import os
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))


def letters():
    with open(os.path.join(HERE, "lessons.py"), encoding="utf-8") as f:
        used = {c for c in f.read() if ord(c) > 0x2fff}
    return sorted(used | {chr(c) for c in range(0x3041, 0x30ff) if unicodedata.name(chr(c), "")} | set(" \u3000\u3001\u3002\uff01\uff1f\u201c\u201d\u30fc0123456789"))


if __name__ == "__main__":
    from fontTools import subset
    options = subset.Options(font_number=0, layout_features=[], hinting=False, name_IDs=[0, 1, 2, 3, 4, 5, 6, 13, 14], notdef_outline=True)
    f = subset.load_font(sys.argv[1], options)
    s = subset.Subsetter(options)
    s.populate(text="".join(letters()))
    s.subset(f)
    subset.save_font(f, os.path.join(HERE, "data", "japanese.otf"), options)

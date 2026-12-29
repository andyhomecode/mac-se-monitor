"""What the government calls the things it sells, as somebody would say it. "(5) IBM Wheelwriter 6 Series II typewriters" is 5 IBM Wheelwriter 6 Series II Typewriters, and "KC-10 AIRCRAFT, SN: 86-0031" is a KC-10 Aircraft."""
import re

LOUD = set("""IBM GE HP GPS GNSS VHF UHF LCD LED TV DVD VCR CPU UPS HVAC HEPA AC DC MRI CT EKG ECG IV DNA PCR USB UV XL XXL HD USA US NASA FEMA NOAA USGS FBI DEA CNC ATV UTV RV SUV MRE MREs GMC RAM BMW JLG CAT DJI VHS
            UAV LLC II III IV VI ABUS RMS PCB GSP BET AET PRP PS EZ TX FM AM RF XRF ICP MS LC HPLC ID PC LT XLT GT SST ST SD LS LTZ MHU HMMWV NVG EOD SCBA PPE CPR ALS AED AMSCO VIDAS DRS USTDS SS TIPS NC KVA KW HRN KC CH UH GEM""".split())
SMALL = {"and", "or", "of", "with", "for", "the", "a", "an", "in", "to", "from", "by", "at", "x"}
SHORT = {"misc": "Miscellaneous", "eqmt": "Equipment", "equip": "Equipment", "cradenza": "Credenza", "lattitude": "Latitude", "broher": "Brother", "recumbant": "Recumbent", "excelerator": "Excelerator", "analyser": "Analyzer"}


def _word(w, first, shouted):
    bare = w.strip("(),.:;&/\"'")
    if bare.lower() in SHORT:
        return w.replace(bare, SHORT[bare.lower()]).replace("Miscellaneous.", "Miscellaneous")
    if set(re.split("[/-]", bare)) <= LOUD or bare.upper() in LOUD and shouted and len(bare) > 1 or any(c.isdigit() for c in bare):
        return w
    if bare.lower() in SMALL and not first:
        return w.lower()
    if shouted and bare.isupper() or bare.islower():
        return re.sub(r"[a-z]+(?:'[a-z]+)?", lambda m: m[0].capitalize(), w.lower())
    return w


def called(name):
    """What to call it."""
    name = " ".join(re.sub(r"\bw/\s*", "with ", name.replace("|", " "), flags=re.I).split())
    name = re.sub(r"\((?:\d+ )?lot\w* ?\d*\)|\(\s*\)", " ", name, flags=re.I)
    name = re.sub(r"[,;]?\s*\b(?:serial (?:number|no)|hull (?:registry )?(?:number|no)|tail number|vin|s/?n|hrn|mfr|mdl)\b\.?\s*[:#]\s*(?:[-\w]*\d[-\w]*(?:\s*\(\w+\))?)?", " ", name, flags=re.I)
    name = re.sub(r"^\W*est\.?\s*(\d+)\s*(?:ea\b)?[\s,.]*", r"About \1 ", name, flags=re.I)
    name = re.sub(r"^\(\s*(\d+)\s*\)\s*", r"\1 ", name)
    name = re.sub(r"^(\d+)\s*ea(?:ch)?\b[\s,.]*", r"\1 ", name, flags=re.I)
    name = re.sub(r"^1 (?=\D)", "", name)
    name = re.sub(r"(.+?):\s*one lot$", r"\1", name, flags=re.I)
    name = re.sub(r"\s+-+\s+(?:\d{5,}\s+(?:-\s+)?)?", ": ", name.strip(" -,.;:"), count=1)
    name = re.sub(r"\s+-+\s+|\s{2,}", " ", name)
    letters = [c for c in name if c.isalpha()]
    shouted = sum(c.isupper() for c in letters) > .7 * len(letters)
    out = [_word(w, not k, shouted or w.isupper() and len(w) > 5) for k, w in enumerate(name.split())]
    return " ".join(out).replace(" ,", ",").strip(" -,;:") or "Something"

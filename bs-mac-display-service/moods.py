"""How Wall Street seems, going by the VIX, in an adverb and an adjective that don't get out much.

Any adverb goes with any adjective from the same row, so there are over a thousand of them, and the same two seldom come round twice."""
import random

# Up to what VIX, how, and what. Its long average is about 19; it was over 80 in 2008 and 2020
MOODS = (
    (12, "comatosely pharmaceutically glacially cadaverously monastically vegetatively embarrassingly geologically tectonically catatonically narcotically soporifically",
     "placid torpid horizontal becalmed anesthetized somnolent inert upholstered unconscious marinated"),
    (16, "suspiciously implausibly bovinely smugly preposterously narcotically insouciantly complacently butterily lacustrinely languorously uncannily",
     "serene unruffled mellow tranquil unbothered phlegmatic becalmed composed nonchalant blithe unperturbed sedate"),
    (20, "decorously ostensibly gingerly nominally tepidly vaguely politely tentatively faintly imperceptibly debatably outwardly",
     "fidgety apprehensive sanguine dyspeptic querulous composed twitchy ruffled pensive uneasy peckish"),
    (25, "visibly fretfully audibly peevishly palpably moistly unbecomingly squirmily caffeinatedly conspicuously clammily pricklily",
     "skittish jittery restive antsy fraught clammy nettled jumpy rattled perturbed tremulous"),
    (32, "lugubriously tremulously flagrantly hectically sweatily volubly operatically febrilely quaveringly turbulently melodramatically swooningly",
     "aghast neurotic flustered distraught overwrought discombobulated agitated frazzled unglued disconsolate"),
    (45, "histrionically convulsively shriekingly cataclysmically frothingly abjectly pyrotechnically galvanically volcanically stratospherically",
     "frantic unmoored hysterical terrified berserk delirious petrified apoplectic bedeviled"),
    (1e9, "apocalyptically biblically incandescently thermonuclearly cosmically eschatologically vesuvially seismically gothically irretrievably",
     "unhinged doomed panicked demented aghast cataleptic pandemoniacal obliterated berserk"))


def pick(vix, seed):
    """("Suspiciously", "tranquil"). The same for the same reading."""
    how, what = next((how.split(), what.split()) for most, how, what in MOODS if vix < most)
    r = random.Random(round(seed))
    how, what = r.choice(how), r.choice(what)
    return how.capitalize(), what

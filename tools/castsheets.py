"""SIDE BRANCH desk/castsheets-23dec ONLY, never merged: the seven people of Set One drawn on the free machine, inside the month's free credit. No Sheet, nothing bought.
front = whole body from the front, three tries each (Ming-Image); views = a side view and a near face of each chosen front (Qwen edit), from tools/castpick/<ID>.jpg.
Doors, in this order: the two keys are there; the account's own meter can be read; meter + this run's most stays under STOP. Else nothing is started."""
import json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import cloud_pictures as CP, freemotion as FM, storypics as SP

STOP = 28.0                     # USD of the month's 30: the pipeline's own stop (FREE_MOTION_USD_MONTH)
PEOPLE = {
 "YOU": "The young man: a grown man of about twenty-seven, slim, a mop of black curls, round thin-rimmed glasses, big dark-brown eyes, thick black eyebrows, warm light-brown skin, clean shaven, a soft chunky-knit MOSS-GREEN cardigan over a cream T-shirt, dark-grey trousers that end above the ankles. On his right foot one BROWN leather shoe; on his left foot no shoe at all, only a thick bright ORANGE knitted sock.",
 "LILY": "The little sister: a cheerful girl of nine, small, a mop of black curls, big dark-brown eyes, warm light-brown skin, a wide smile with one gap between the front teeth, a yellow raincoat-style school dress over a striped long-sleeved shirt, thick grey tights, shiny RED rubber boots, a crescent moon cut out of SILVER cardboard hanging on a string in front of her chest.",
 "MAYA": "The young woman: a grown woman of about twenty-six, short dark hair cut at the chin, brown skin, big dark eyes, thick clear eyebrows, a yellow pencil behind her right ear, a long COBALT-BLUE coat, buttoned, black trousers, white sneakers.",
 "GRUBB": "The boss: a grown man of fifty-eight, broad and heavy, bald, a big grey-brown moustache, small stern eyes under bushy eyebrows, pink cheeks, a grey suit, a white shirt, a wide WINE-RED necktie with a pattern of small yellow ducks, black shoes.",
 "FRANK": "The window washer: an old man of sixty-eight, wiry, a full WHITE beard, laughing blue eyes with deep laughter lines, a flat grey cap, SKY-BLUE dungarees over a white shirt with rolled-up sleeves, brown work boots, a RED bucket standing on the floor beside his foot.",
 "LADY": "The stern old lady: a woman of about seventy, small and upright, silver hair in a bun, half-moon spectacles, pursed lips, a dark-green hat with a bunch of three big red CHERRIES on its brim, a long plum-purple coat with a round collar, a brown handbag held in the crook of one arm, buckled shoes."}
DOG = "Biscuit: a small round sandy-coloured dog, thick soft fur, one ear standing up and the other ear hanging down, big shiny dark eyes, a dark button nose, short legs, a curled tail, no collar."
LOOK = SP.STYLE.split(" One clear")[0]; PLAIN = " Plain cream studio background, nothing else in the picture, no text."
DOG_SHEET = f"Character reference picture, one single dog, its whole body from ears to paws, standing on four legs, turned a little to the side, its face to the camera, large in the picture. {DOG} {LOOK}{PLAIN}"
SAME = "The same {who} as in picture 1: exactly the same face, hair, colours and every piece of clothing. "
SIDE = SAME + "Now seen exactly from the side, in profile, facing left, whole body from head to feet, standing. " + LOOK + PLAIN
NEAR = SAME + "Now a near portrait from the front: head and shoulders fill the picture, eyes to the camera, a warm lively expression. " + LOOK + PLAIN


def orders(what):
    if what == "front":
        return "scene", [{"key": k, "words": SP.SHEET.format(words=w), "refs": [], "seeds": 3, "w": SP.SW, "h": SP.SH} for k, w in PEOPLE.items()] + [{"key": "BISCUIT", "words": DOG_SHEET, "refs": [], "seeds": 3, "w": SP.SW, "h": SP.SH}]
    at = os.path.join(os.path.dirname(os.path.abspath(__file__)), "castpick"); out = []
    for k in [*PEOPLE, "BISCUIT"]:
        who = "dog" if k == "BISCUIT" else "person"
        for name, words in (("side", SIDE), ("near", NEAR)):
            out.append({"key": f"{k}-{name}", "words": words.format(who=who).replace("head and shoulders fill", "its head fills" if who == "dog" else "head and shoulders fill"), "refs": [os.path.join(at, k + ".jpg")], "seeds": 1, "w": SP.W, "h": SP.H, "no": SP.NOT_THIS})
    return "edit", out


def meter():
    """USD of this month on the account's own meter, or None."""
    code = "import modal; print(float(modal.Workspace.from_context().billing.summary().metered_cost))"
    try: return float(subprocess.run([FM._py(), "-c", code], env=FM._env(), capture_output=True, text=True, timeout=90).stdout.strip().splitlines()[-1])
    except Exception: return None


def main(what):
    make, jobs = orders(what); no = []; send, files, keys = FM._order(make, jobs, "castset1", no=no); rate = CP.MODELS[make]["usd_s"]
    secs = CP.pictures_s(make, send); most = round(min(CP.MODELS[make]["most"], secs * 1.2 * rate), 3); print(f"{what}: {len(send)} orders, {sum(j['tries'] for j in send)} pictures, about USD {secs * rate:.2f}, at most {most:.2f}; left out: {no or 'none'}", flush=True)
    if "--dry" in sys.argv: return 0
    if not all(os.environ.get(k) for k in FM.KEYS): print("the machine's keys: MISSING on GitHub; nothing is started"); return 2
    if not FM._py(): print("no client here; nothing is started"); return 2
    gone = meter()
    if gone is None: print("the keys are there, but the meter could not be read; nothing is started"); return 3
    room = STOP - gone; print(f"keys: there. Room under the stop: USD {room:.2f}", flush=True)
    if "--meter" in sys.argv: return 0
    if most > room: print("too little room; nothing is started"); return 4
    d = tempfile.mkdtemp(prefix="cast_"); out = os.path.join("out", "cast"); os.makedirs(out, exist_ok=True); limit = secs * 1.5 + FM.BUSY_S
    with open(os.path.join(d, "in.json"), "w") as f:
        json.dump({"what": make, "make": make, "jobs": send, "files": files, "remakes": 0, "allow": most, "limit": limit, "busy": FM.BUSY_S, "ahead": 0.0, "drop": 0.0, "stop": STOP, "alone": True}, f)
    FM._child(d, limit + 30, most, "cloud_pictures.py"); r = {}
    try: r = json.load(open(os.path.join(d, "report.json")))
    except (OSError, ValueError): pass
    n = 0
    for x in r.get("takes") or []:
        src = os.path.join(d, f"t{x['i']}_{x['take']}.jpg")
        if os.path.isfile(src): shutil.copy(src, os.path.join(out, f"{keys[x['i']]}_{x['take'] + 1}{'_' + x['fault'] if x['fault'] else ''}.jpg")); n += 1
    print(f"{n} pictures came home; USD {r.get('usd', -1):.3f} counted; closed {r.get('closed')}; why '{r.get('why')}' {r.get('err') or ''}; model in after {r.get('load_s', 0)} s"); return 0 if n else 5


if __name__ == "__main__": sys.exit(main(sys.argv[1]))

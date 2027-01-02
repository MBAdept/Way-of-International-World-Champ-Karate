"""Cast of the game: the player, 35 opponents and Mona, and the prompts for their
character turnaround sheets (generated with Higgsfield, Seedream 5.5, 16:9, 2K).

All figures are original designs. They share one drawing style and one pose so
the sheets read as one cast; body measurements and clothing differ, the moveset
is the same for everyone.

    python3 tools/characters/cast.py            # writes art/characters/cast.json
    python3 tools/characters/cast.py --batches DIR [--skip id,id]
                                                # also writes Higgsfield batch
                                                # request files (12 jobs each,
                                                # 4 variants per figure; job
                                                # index = figure * 4 + variant)
"""
import json
import os
import sys

VARIANTS = 4
MODEL = dict(model="seedream_5_5", aspect_ratio="16:9", resolution="2k", use_case="characters")

OPENING = (
    "Character turnaround model sheet, four consistent full-body views in a row: front view, "
    "three-quarter view, side profile facing right, and back view, evenly spaced at equal scale, "
    "identical original character in all four views, pure white seamless background, professional "
    "character sheet presentation for a hand-drawn 2D side-view martial arts fighting game"
)
RENDER = (
    "hand-drawn 2D fighting game character art, semi-realistic adult anatomy at about seven and a "
    "half heads tall, clean confident dark ink lineart with varied line weight, cel shading with two "
    "tones of shadow and soft painted highlights, hand-painted cloth folds that show the weight of "
    "the fabric, clear readable silhouette, orthographic model sheet"
)
POSE = (
    "standing upright in a relaxed neutral stance with arms loose at the sides and empty open hands, "
    "both feet flat on the ground, the whole figure in frame from the top of the head to the soles "
    "of the feet"
)
TAIL = (
    "neutral even concept-art lighting, professional character concept art, high detail, sharp, 4K, "
    "no text, no labels, no watermark, no logos, no frame borders, no bag, no branding, no extra "
    "characters, no background props, no weapons, no harsh shadows, no distorted anatomy, no extra "
    "fingers, no babyface, no overly youthful rounded proportions"
)
EYES = "naturally muted catchlights, no oversized specular glare in the iris"


def C(id, label, who, face, eyes, hair, body, wear):
    return dict(id=id, label=label, who=who, face=face, eyes=eyes, hair=hair, body=body, wear=wear)


CAST = [
    C("player", "Spielerfigur",
      "a man aged 24 of East Asian descent with light warm skin",
      "oval face with a defined jaw, straight nose, calm focused expression, clean-shaven",
      "dark brown eyes, straight dark brows",
      "short black hair with a side-swept fringe and a slightly tousled top, natural matte finish",
      "1.76 m tall, slim athletic build",
      "white heavy cotton karate gi, the jacket wrapped left over right with a deep V neckline, sleeves "
      "to mid-forearm, trousers ending just above the ankles, plain white belt tied in a flat square "
      "knot with two equal hanging ends, barefoot, no jewelry"),
    C("opp01", "Der Riese", "a man aged 29 of Swedish descent with fair skin",
      "long narrow face, high cheekbones, short trimmed blond beard",
      "pale blue-grey eyes, light blond brows",
      "long straight blond hair tied in a low ponytail, smooth finish",
      "2.02 m tall, long-limbed lanky build with very long arms and legs",
      "black heavyweight karate gi with sleeves to the wrist, brown belt, barefoot"),
    C("opp02", "Der alte Meister", "a man aged 63 of Okinawan Japanese descent with weathered light tan skin",
      "square face with deep lines, thin grey moustache",
      "dark brown eyes, sparse grey brows",
      "short grey crew cut, matte finish",
      "1.62 m tall, compact wiry build with a slightly forward-leaning posture",
      "well-worn unbleached off-white canvas karate gi, frayed black belt faded to grey at the edges, "
      "barefoot"),
    C("opp03", "Der Koloss", "a man aged 34 of Samoan descent with tan brown skin",
      "broad round face, wide nose, full lips, clean-shaven",
      "dark brown eyes, thick black brows",
      "long wavy black hair tied in a top bun, natural sheen",
      "1.90 m tall, very heavy powerful build of about 140 kg with a thick neck",
      "sleeveless deep indigo karate gi top with frayed armholes, black karate trousers, black belt, "
      "barefoot"),
    C("opp04", "Rot", "a man aged 27 of Senegalese descent with deep dark brown skin",
      "angular face, high cheekbones, short boxed beard",
      "dark brown eyes, strong black brows",
      "shaved head, smooth matte scalp",
      "1.88 m tall, muscular athletic build with broad shoulders",
      "red karate gi with sleeves to mid-forearm, black belt, barefoot"),
    C("opp05", "Blauer Wirbel", "a woman aged 23 of Korean descent with light skin",
      "heart-shaped face, small straight nose, determined expression",
      "dark brown eyes, straight black brows",
      "long straight black hair in a high ponytail with a straight fringe, silky finish",
      "1.64 m tall, slim agile build",
      "royal blue karate gi, black belt, barefoot"),
    C("opp06", "Wirbelwind", "a woman aged 31 of Afro-Brazilian descent with medium brown skin",
      "round face, broad nose, full lips, warm confident expression",
      "dark brown eyes, arched dark brows",
      "voluminous curly dark brown hair tied back in a thick puff, natural defined curls",
      "1.70 m tall, athletic toned build",
      "white karate gi with the sleeves rolled to the elbow, purple belt, red cloth wristbands, barefoot"),
    C("opp07", "Der Kranich", "a man aged 58 of Chinese descent with light skin",
      "long oval face, high cheekbones, long thin white goatee",
      "dark brown eyes, long white brows",
      "white hair pulled back into a short low knot, smooth finish",
      "1.68 m tall, lean slightly stooped build",
      "dark grey silk jacket with a mandarin collar and cloth frog buttons, buttoned closed, long sleeves "
      "to the wrist, wide black cotton trousers, black cloth sash, black cloth slip-on shoes"),
    C("opp08", "Straßenkid", "a man aged 19 of Canadian descent with fair skin",
      "narrow face, cocky grin, clean-shaven",
      "blue eyes, thin brown brows",
      "short spiky brown hair, stiff spiky finish",
      "1.70 m tall, slim wiry build",
      "white karate jacket with the sleeves torn off at the shoulders and frayed edges, plain grey "
      "cotton sweatpants with elastic cuffs at the ankles, orange belt, red hand wraps around knuckles "
      "and wrists, barefoot"),
    C("opp09", "Der Brocken", "a man aged 41 of Irish descent with fair freckled skin",
      "broad face, flattened nose, full ginger beard",
      "green eyes, bushy ginger brows",
      "short ginger hair, matte finish",
      "1.83 m tall, heavy-set build with a solid belly",
      "navy blue karate gi with sleeves to mid-forearm, black belt, elastic support bandage on the right "
      "knee over the trouser leg, barefoot"),
    C("opp10", "Die Lange", "a woman aged 27 of Nigerian descent with dark brown skin",
      "oval face, high cheekbones, full lips, poised expression",
      "dark brown eyes, defined black brows",
      "long black box braids gathered into a high ponytail",
      "1.80 m tall, tall long-legged athletic build",
      "charcoal grey karate gi, black belt, barefoot"),
    C("opp11", "Der Fels", "a man aged 36 of Iranian descent with olive skin",
      "square face, strong nose, thick black moustache",
      "dark brown eyes, heavy black brows",
      "short wavy black hair swept back, light natural sheen",
      "1.78 m tall, stocky barrel-chested build",
      "white heavyweight karate gi, red-and-white panelled belt, barefoot"),
    C("opp12", "Die Klinge", "a woman aged 45 of German descent with fair skin",
      "lean angular face, thin lips, cool expression",
      "grey-blue eyes, light brows",
      "short silver-blonde pixie cut, matte finish",
      "1.72 m tall, lean sinewy build",
      "white karate gi with black trim along the lapels, black belt, barefoot"),
    C("opp13", "Der Schnelle", "a man aged 24 of Thai descent with light brown skin",
      "narrow face, sharp jaw, clean-shaven",
      "dark brown eyes, straight black brows",
      "short black undercut with a slicked top, light sheen",
      "1.68 m tall, lean muscular build",
      "sleeveless white karate top, black karate trousers, white cotton wraps around the ankles, blue "
      "fingerless sparring mitts, black belt, barefoot"),
    C("opp14", "Der Ausbilder", "a man aged 44 of Dutch descent with fair skin",
      "wide face, heavy jaw, grey stubble and a short grey goatee",
      "light blue eyes, pale brows",
      "bald head with grey stubble, matte scalp",
      "1.86 m tall, heavy bear-like build",
      "black short-sleeved cotton t-shirt, khaki cargo trousers, black belt tied over the t-shirt at the "
      "waist, barefoot"),
    C("opp15", "Goldsaum", "a woman aged 34 of Indian descent with medium brown skin",
      "oval face, straight nose, calm stern expression",
      "dark brown eyes, thick arched black brows",
      "long thick black hair in a single braid down the back, glossy finish",
      "1.60 m tall, compact strong build",
      "maroon karate gi with gold embroidered trim at the lapels and cuffs, black belt, barefoot"),
    C("opp16", "Der Schwertlose", "a man aged 30 of Japanese descent with light skin",
      "long face, straight nose, serene expression, clean-shaven",
      "dark brown eyes, straight black brows",
      "long black hair tied in a high topknot, smooth finish",
      "1.80 m tall, lean tall build",
      "white karate jacket tucked into dark indigo pleated wide trousers (hakama) tied at the waist, "
      "barefoot"),
    C("opp17", "Der Läufer", "a man aged 22 of Kenyan descent with dark brown skin",
      "narrow face, high cheekbones, clean-shaven",
      "dark brown eyes, thin black brows",
      "very short black hair, matte finish",
      "1.85 m tall, very slender long-limbed runner's build",
      "white karate gi, green belt, barefoot"),
    C("opp18", "Die Kleine", "a woman aged 38 of Andean Peruvian descent with medium brown skin",
      "round face, broad cheekbones, steady expression",
      "dark brown eyes, straight black brows",
      "straight black hair cut to the chin and tucked behind the ears, glossy finish",
      "1.55 m tall, short solid build",
      "dark green karate gi, brown belt, barefoot"),
    C("opp19", "Der Lebemann", "a man aged 47 of English descent with fair skin",
      "oval face, prominent nose, salt-and-pepper stubble",
      "brown eyes, dark brows",
      "slicked-back salt-and-pepper hair, glossy finish",
      "1.75 m tall, slightly paunchy middle-aged build",
      "black karate gi, red belt, thin gold chain around the neck, barefoot"),
    C("opp20", "Der Ringer", "a man aged 26 of Mongolian descent with light tan skin",
      "broad flat face, wide cheekbones, clean-shaven",
      "dark brown eyes, thick black brows",
      "black hair shaved at the sides with a short top, matte finish",
      "1.79 m tall, broad heavy wrestler's build",
      "dark blue heavy double-weave gi, black belt, barefoot"),
    C("opp21", "Die Tänzerin", "a woman aged 25 of French descent with fair skin",
      "oval face, small nose, relaxed confident expression",
      "hazel eyes, softly arched brown brows",
      "shoulder-length wavy auburn hair tied in a half-up knot, soft finish",
      "1.68 m tall, slim toned build",
      "white karate gi, blue belt, black elastic ankle supports, barefoot"),
    C("opp22", "Der Turm", "a man aged 33 of African American descent with dark brown skin",
      "long face, strong jaw, thin moustache and chin beard",
      "brown eyes, straight black brows",
      "short high-top fade, matte finish",
      "1.91 m tall, tall muscular build",
      "light grey karate gi with short sleeves, black belt, black wristbands, barefoot"),
    C("opp23", "Der Bär", "a man aged 55 of Turkish descent with olive skin",
      "wide face, heavy cheeks, large grey moustache",
      "dark brown eyes, thick grey-black brows",
      "thick black-grey hair combed back, matte finish",
      "1.73 m tall, stocky heavy build with a broad belly",
      "dark brown heavy cotton karate gi, black belt, barefoot"),
    C("opp24", "Die Wespe", "a woman aged 29 of Filipino descent with light brown skin",
      "small heart-shaped face, sharp expression",
      "dark brown eyes, straight black brows",
      "short black bob haircut, sleek finish",
      "1.57 m tall, petite wiry build",
      "crimson karate jacket, black karate trousers, black belt, barefoot"),
    C("opp25", "Der junge Bulle", "a man aged 21 of Polish descent with fair skin",
      "broad square face, short nose, clean-shaven",
      "blue eyes, light brows",
      "short blond buzz cut, matte finish",
      "1.94 m tall, tall heavy broad build",
      "white karate gi, yellow belt, barefoot"),
    C("opp26", "Der Stratege", "a man aged 39 of Egyptian descent with light brown skin",
      "oval face, straight nose, neat black beard",
      "dark brown eyes, dark brows",
      "short curly black hair, natural finish",
      "1.81 m tall, athletic build",
      "sand-beige karate gi, black belt, barefoot"),
    C("opp27", "Die Lehrerin", "a woman aged 52 of Japanese descent with light skin",
      "narrow face, fine lines around the eyes, composed expression",
      "dark brown eyes, thin black brows",
      "grey-streaked black hair in a tight low bun, smooth finish",
      "1.58 m tall, slim upright build",
      "dark navy karate gi, black belt with worn edges, barefoot"),
    C("opp28", "Der Wanderer", "a man aged 28 of Aboriginal Australian descent with dark brown skin",
      "broad face, wide nose, full curly beard",
      "brown eyes, thick dark brows",
      "curly dark brown hair to the ears, natural finish",
      "1.84 m tall, lean muscular build",
      "white karate gi with frayed sleeve ends, brown belt, barefoot"),
    C("opp29", "Die Sturmfront", "a woman aged 22 of Ukrainian descent with fair skin",
      "oval face, high cheekbones, focused expression",
      "blue-grey eyes, light brown brows",
      "long straight blonde hair in a braided ponytail, smooth finish",
      "1.76 m tall, tall athletic build",
      "sky-blue karate gi, black belt, barefoot"),
    C("opp30", "Der Trainer", "a man aged 44 of Cuban descent with medium brown skin",
      "round face, broad nose, trimmed grey beard",
      "brown eyes, dark brows",
      "short grey-black curly hair, matte finish",
      "1.69 m tall, compact barrel-chested build",
      "white karate jacket worn open over a black tank top, black karate trousers, black belt, barefoot"),
    C("opp31", "Der Schatten", "a man aged 35 of Indonesian descent with light brown skin",
      "narrow face, thin moustache",
      "dark brown eyes, thin black brows",
      "shoulder-length black hair tied back, smooth finish, red cloth headband around the forehead",
      "1.66 m tall, small lean build",
      "black karate gi, black belt, barefoot"),
    C("opp32", "Die Hünin", "a woman aged 40 of Scottish descent with fair skin",
      "strong square face, freckles, resolute expression",
      "green eyes, copper brows",
      "long wavy copper-red hair in a low ponytail, natural finish",
      "1.82 m tall, tall broad strong build",
      "bottle-green karate gi, black belt, barefoot"),
    C("opp33", "Der Großvater", "a man aged 60 of Black South African descent with deep brown skin",
      "broad face, wide nose, short grey beard",
      "dark brown eyes, grey brows",
      "short grey hair, matte finish",
      "1.77 m tall, solid heavy build",
      "white karate gi, black belt with a gold embroidered edge, barefoot"),
    C("opp34", "Der lange Arm", "a man aged 31 of Spanish descent with olive skin",
      "long oval face, aquiline nose, short dark stubble",
      "dark brown eyes, dark arched brows",
      "curly black hair to the shoulders, natural sheen",
      "1.87 m tall, lean long-limbed build",
      "dark grey karate gi with the sleeves rolled to the elbow, black belt, barefoot"),
    C("opp35", "Die Faust", "a woman aged 26 of Moroccan descent with light olive skin",
      "oval face, straight nose, determined expression",
      "dark brown eyes, thick dark brows",
      "dark curly hair in a high bun, natural defined curls",
      "1.66 m tall, compact muscular build",
      "white karate gi, brown belt, red fingerless sparring mitts, barefoot"),
]


# Figures that came later, made from the sheet of another one: two sheets of
# `prompt` with `reference`, then each of them once more with `edit`, because the
# first ones still had the strands of the reference.
MONA = dict(
    C("mona", "Mona", "a woman aged 24 of Korean descent with light skin",
      "oval face, small straight nose, friendly confident expression with a hint of a smile, glasses with "
      "rounded rectangular lenses in a thin slim black frame",
      "dark brown eyes, softly arched black brows",
      "long straight black hair in one high ponytail, short straight fringe, no strands in front of the ears",
      "1.65 m tall, slim athletic build",
      "pale mint green heavy cotton karate gi over a plain white crew-neck shirt, black belt, barefoot"),
    variants=2, reference="opp05/opp05_1.jpg",
    prompt=(
        "Character turnaround model sheet, four consistent full-body views in a row: front view, three-quarter "
        "view, side profile facing right, and back view, evenly spaced at equal scale, identical original "
        "character in all four views, pure white seamless background. Keep the layout, the poses, the scale and "
        "the hand-drawn ink and cel shading style of the reference sheet, but draw a new character who only "
        "resembles the woman in it: a woman aged 24 of Korean descent with light skin, oval face, small straight "
        "nose, friendly confident expression with a hint of a smile, dark brown eyes, softly arched black brows. "
        "She wears glasses: rounded rectangular lenses in a thin slim black frame, thin black temples running "
        "straight back to the ears, clear lenses without glare, the eyes fully visible behind them, the glasses "
        "identical in the front, three-quarter and side view. Hair: long straight black hair pulled back tightly "
        "into one high ponytail, with a short straight fringe that ends at the temples. No loose strands, no "
        "sidelocks, no hair in front of the ears: the temples, cheeks and ears are completely free and both ears "
        "are fully visible. Body 1.65 m tall, slim athletic adult build. She wears a pale mint green heavy cotton "
        "karate gi, jacket and trousers in the same pastel mint green, the jacket wrapped left over right over a "
        "plain white crew-neck shirt, sleeves to mid-forearm, trousers ending just above the ankles, black belt "
        "tied in a flat square knot, barefoot. Hand-drawn 2D fighting game character art, semi-realistic adult "
        "anatomy at about seven and a half heads tall, clean confident dark ink lineart with varied line weight, "
        "cel shading with two tones of shadow and soft painted highlights, standing upright in a relaxed neutral "
        "stance with arms loose at the sides and empty open hands, both feet flat on the ground, the whole figure "
        "in frame from the top of the head to the soles of the feet, neutral even lighting, no text, no labels, no "
        "watermark, no logos, no extra characters, no props, no harsh shadows, no distorted anatomy, no extra "
        "fingers, no babyface, no overly youthful rounded proportions."),
    edit=(
        "Edit this character sheet. In all four views remove the two long thin strands of black hair that hang down "
        "from the temples in front of the ears beside the cheeks (the sidelocks). Where they were, draw the bare "
        "skin of the temple, cheek and jaw with the same cel shading, so that the cheeks and both ears are "
        "completely free. The fringe on the forehead stays and ends at the height of the glasses; behind it all "
        "hair is combed back tightly over the ears into the high ponytail. Also in the back view no strands hang "
        "down beside the neck. Keep everything else exactly as it is: the face, the glasses with the thin black "
        "frame, the fringe, the ponytail, the mint green karate gi, the black belt, the poses, the positions, the "
        "size, the line work, the colours and the white background."))
LATER = [MONA]


def prompt(c):
    return ", ".join([
        OPENING, c["who"], c["face"], c["eyes"] + ", " + EYES, c["hair"], RENDER, c["body"],
        c["wear"] + ", no bag", POSE, TAIL]) + "."


def main():
    root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
    out = os.path.join(root, "art", "characters")
    os.makedirs(out, exist_ok=True)
    cast = [dict(c, prompt=prompt(c)) for c in CAST]
    with open(os.path.join(out, "cast.json"), "w", encoding="utf-8") as f:
        json.dump(dict(model=MODEL, variants=VARIANTS, cast=cast, later=LATER), f, ensure_ascii=False, indent=1)
    print("cast.json: %d figures, %d later ones" % (len(cast), len(LATER)))
    if "--batches" in sys.argv:
        bdir = sys.argv[sys.argv.index("--batches") + 1]
        os.makedirs(bdir, exist_ok=True)
        skip = sys.argv[sys.argv.index("--skip") + 1].split(",") if "--skip" in sys.argv else []
        items = [dict(index=i * VARIANTS + v, params=dict(MODEL, prompt=c["prompt"]))
                 for i, c in enumerate(cast) if c["id"] not in skip for v in range(VARIANTS)]
        for b in range(0, len(items), 12):
            with open(os.path.join(bdir, "batch_%02d.json" % (b // 12)), "w", encoding="utf-8") as f:
                json.dump(dict(requests=items[b:b + 12]), f, ensure_ascii=False)
        print("%d requests in %d batches" % (len(items), (len(items) + 11) // 12))


if __name__ == "__main__":
    main()

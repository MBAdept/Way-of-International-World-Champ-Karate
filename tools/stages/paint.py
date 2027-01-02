"""Finish a rendered stage: painted sky, brushwork, colours.

    /opt/bl/bin/python tools/stages/paint.py sevilla|krakau|machu_picchu|madagaskar day|night [small]
    /opt/bl/bin/python tools/stages/paint.py dojo morning|noon|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py memphis day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py bukhansan morning|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py sydney day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py sakkara day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py bryggen day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py copacabana day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py istanbul day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py toronto day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py namibia day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py wien day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py kolkata day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py negril day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py sumapaz day|evening|night [small]
    /opt/bl/bin/python tools/stages/paint.py wien day|evening|night front x0,x1,y0,y1
                    (what stands in front of the fountain: cut out of the finished picture along
                    the outline that wien.py TIME --front 20 --part x0,x1,y0,y1 --scale 1 draws)

Reads build/stages/<place>_<time>.png, writes assets/stages/<place>_<tag|abend>.jpg,
for the dojo _morgen, _mittag, _abend, _nacht, for Madagaskar _tag, _nacht, for Memphis, Sydney, Sakkara, Bryggen, Copacabana, Istanbul, Toronto, Namibia, Vienna, Kolkata, Negril and Sumapaz _tag, _abend, _nacht,
for Bukhansan _morgen, _abend, _nacht (with
"small" only a preview next to the input).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
NAME = {"day": "_tag", "night": "_abend"}
DOJO = {"morning": "_morgen", "noon": "_mittag", "evening": "_abend", "night": "_nacht"}
DARK = ("evening", "night")
# sky of every place: seeds of the clouds, how much of them, colours by height
# (0 = top, 1 = horizon), moon (column, height, radius of the full size picture).
# "stars": times with stars and moon, if not every dark one
# "names": endings of the files, if not NAME
# "rain": the time with low, heavy clouds
# "covers": other amount of clouds for a time (lower = more of them)
# "sun": a setting sun (time, column, height, radius)
# "clear": boxes in the full picture without brushwork (left, top, right, bottom); "skyline": none along the edge of the sky either
# "nebula": instead of moon and simple stars a Milky Way: two points of its middle line,
# its width and the bright cloud on it (column, height, size), all in the full picture;
# "when": only at this time
SKY = {
    "sevilla": {
        "seed": (9, 4), "cover": 0.50, "moon": (950, 270, 34),
        "day": [(0, (66, 118, 176)), (0.4, (112, 160, 204)), (0.75, (170, 200, 220)), (1.0, (240, 222, 190))],
        "night": [(0, (9, 14, 44)), (0.35, (18, 30, 82)), (0.65, (48, 56, 122)), (0.85, (122, 84, 124)), (1.0, (226, 128, 92))],
        "glow": [(0, (30, 36, 84)), (0.6, (92, 70, 124)), (1, (240, 132, 96))]},
    "krakau": {
        "seed": (23, 17), "cover": 0.44, "moon": (1985, 250, 40),
        "day": [(0, (58, 112, 182)), (0.45, (108, 164, 214)), (0.8, (176, 208, 228)), (1.0, (232, 232, 220))],
        "night": [(0, (12, 12, 40)), (0.35, (26, 28, 80)), (0.62, (74, 54, 118)), (0.82, (164, 84, 116)), (1.0, (244, 150, 92))],
        "glow": [(0, (40, 34, 82)), (0.55, (128, 70, 122)), (0.85, (232, 110, 96)), (1, (252, 168, 104))]},
    "machu_picchu": {
        "seed": (41, 6), "cover": 0.47, "moon": (690, 215, 36),
        "day": [(0, (38, 96, 176)), (0.4, (84, 150, 212)), (0.75, (158, 200, 228)), (1.0, (222, 232, 232))],
        "night": [(0, (12, 10, 38)), (0.24, (34, 26, 82)), (0.40, (104, 54, 114)), (0.54, (206, 96, 102)), (0.68, (250, 162, 96)), (1.0, (252, 196, 130))],
        "glow": [(0, (44, 32, 80)), (0.35, (138, 66, 116)), (0.55, (244, 122, 92)), (1, (255, 190, 118))]},
    "dojo": {                                            # only the middle of the picture shows sky, from 0.5 to 0.9
        "seed": (57, 63), "cover": 0.46, "moon": (1282, 376, 22), "stars": ("night",),
        "morning": [(0, (150, 176, 212)), (0.55, (178, 198, 222)), (0.75, (244, 214, 196)), (1.0, (255, 226, 190))],
        "noon": [(0, (44, 110, 190)), (0.5, (78, 150, 214)), (0.8, (150, 198, 230)), (1.0, (214, 230, 236))],
        "evening": [(0, (70, 48, 104)), (0.5, (150, 74, 112)), (0.64, (232, 112, 84)), (0.80, (255, 176, 96)), (1.0, (255, 214, 140))],
        "night": [(0, (8, 12, 40)), (0.5, (14, 24, 70)), (0.75, (34, 48, 108)), (1.0, (76, 80, 140))],
        "glow": [(0, (80, 40, 90)), (0.5, (190, 84, 110)), (0.7, (255, 140, 96)), (1, (255, 200, 130))],
        "night_glow": [(0, (20, 28, 66)), (0.6, (50, 62, 118)), (1, (92, 96, 156))]},
    "madagaskar": {
        "seed": (71, 12), "cover": 0.53, "stars": (), "names": {"day": "_tag", "night": "_nacht"},
        "nebula": {"line": ((800, 700), (1190, -60)), "width": 200, "heart": (965, 380, 260), "seed": 5},
        "day": [(0, (52, 104, 172)), (0.35, (104, 156, 204)), (0.65, (188, 204, 206)), (0.85, (248, 214, 164)), (1.0, (255, 200, 132))],
        "night": [(0, (6, 9, 30)), (0.4, (10, 19, 56)), (0.75, (20, 40, 92)), (0.92, (42, 66, 118)), (1.0, (74, 84, 126))],
        "glow": [(0, (14, 20, 50)), (0.7, (30, 44, 88)), (1, (70, 72, 112))]},
    "memphis": {
        "seed": (83, 29), "cover": 0.45, "stars": ("night",), "moon": (905, 215, 34), "sun": ("evening", 1245, 592, 46), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"},
        "day": [(0, (52, 116, 190)), (0.45, (104, 164, 216)), (0.8, (176, 208, 228)), (1.0, (226, 230, 222))],
        "evening": [(0, (46, 38, 98)), (0.30, (98, 58, 126)), (0.52, (196, 84, 112)), (0.72, (250, 132, 84)), (0.88, (255, 182, 98)), (1.0, (255, 214, 140))],
        "night": [(0, (8, 10, 34)), (0.45, (14, 20, 62)), (0.75, (34, 38, 96)), (0.92, (74, 58, 116)), (1.0, (110, 78, 120))],
        "glow": [(0, (92, 50, 108)), (0.4, (206, 84, 112)), (0.65, (255, 134, 92)), (1, (255, 204, 130))],
        "night_glow": [(0, (20, 26, 62)), (0.6, (52, 50, 106)), (1, (112, 80, 122))]},
    "bukhansan": {
        "seed": (97, 35), "cover": 0.47, "stars": ("night",), "moon": (905, 215, 36), "clear": ((1030, 545, 1242, 648),), "names": {"morning": "_morgen", "evening": "_abend", "night": "_nacht"},
        "morning": [(0, (74, 132, 200)), (0.40, (128, 176, 218)), (0.66, (206, 212, 220)), (0.84, (252, 216, 184)), (1.0, (255, 222, 180))],
        "evening": [(0, (54, 44, 108)), (0.28, (104, 64, 134)), (0.52, (200, 92, 122)), (0.74, (248, 142, 104)), (0.90, (255, 186, 120)), (1.0, (255, 210, 150))],
        "night": [(0, (8, 11, 36)), (0.45, (14, 22, 66)), (0.75, (30, 40, 98)), (0.92, (66, 58, 112)), (1.0, (104, 78, 112))],
        "glow": [(0, (104, 56, 116)), (0.4, (214, 92, 122)), (0.65, (255, 142, 108)), (1, (255, 204, 140))],
        "night_glow": [(0, (20, 28, 64)), (0.6, (46, 52, 104)), (1, (98, 76, 112))]},
    "sydney": {
        "seed": (113, 52), "cover": 0.43, "stars": ("night",), "moon": (2075, 222, 32), "clear": ((930, 552, 1092, 640),), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"},
        "day": [(0, (28, 100, 190)), (0.40, (70, 150, 222)), (0.72, (142, 200, 236)), (1.0, (216, 236, 240))],
        "evening": [(0, (40, 42, 104)), (0.30, (84, 62, 138)), (0.52, (176, 82, 128)), (0.72, (244, 128, 98)), (0.88, (255, 178, 104)), (1.0, (255, 212, 142))],
        "night": [(0, (6, 9, 32)), (0.45, (12, 20, 62)), (0.75, (28, 38, 96)), (0.92, (58, 56, 116)), (1.0, (92, 74, 120))],
        "glow": [(0, (86, 52, 118)), (0.4, (214, 88, 124)), (0.65, (255, 138, 100)), (1, (255, 206, 140))],
        "night_glow": [(0, (18, 26, 62)), (0.6, (42, 50, 104)), (1, (90, 74, 118))]},
    "sakkara": {
        "seed": (131, 77), "cover": 0.52, "stars": ("night",), "moon": (1890, 262, 44), "clear": ((1580, 614, 1724, 698),), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"},
        "day": [(0, (48, 112, 186)), (0.40, (92, 158, 212)), (0.72, (154, 198, 224)), (0.90, (222, 222, 204)), (1.0, (244, 226, 188))],
        "evening": [(0, (44, 46, 112)), (0.28, (96, 66, 138)), (0.50, (188, 92, 122)), (0.70, (246, 142, 92)), (0.87, (255, 190, 104)), (1.0, (255, 220, 148))],
        "night": [(0, (6, 10, 36)), (0.45, (12, 22, 66)), (0.75, (28, 42, 100)), (0.92, (60, 60, 112)), (1.0, (104, 82, 108))],
        "glow": [(0, (98, 56, 122)), (0.4, (222, 96, 112)), (0.65, (255, 148, 92)), (1, (255, 210, 136))],
        "night_glow": [(0, (18, 28, 64)), (0.6, (44, 54, 106)), (1, (98, 82, 112))]},
    "bryggen": {
        "seed": (151, 91), "cover": 0.45, "stars": ("night",), "moon": (262, 196, 30), "clear": ((1006, 626, 1156, 696),), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"night": 0.60}, "rain": "evening",
        "day": [(0, (44, 108, 184)), (0.40, (92, 156, 214)), (0.72, (158, 202, 228)), (1.0, (224, 234, 234))],
        "evening": [(0, (66, 76, 108)), (0.30, (98, 108, 140)), (0.60, (134, 142, 170)), (0.88, (162, 160, 178)), (1.0, (182, 168, 174))],
        "night": [(0, (6, 14, 38)), (0.40, (8, 30, 58)), (0.70, (14, 62, 78)), (0.90, (26, 92, 92)), (1.0, (44, 104, 100))],
        "glow": [(0, (72, 78, 106)), (0.5, (104, 108, 136)), (1, (164, 152, 164))],
        "night_glow": [(0, (16, 34, 62)), (0.6, (26, 66, 84)), (1, (50, 96, 100))]},
    "copacabana": {
        "seed": (173, 29), "cover": 0.46, "stars": ("night",), "moon": (1236, 214, 30), "clear": ((700, 622, 936, 716), (336, 500, 596, 562)), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"night": 0.62},
        "day": [(0, (20, 94, 192)), (0.38, (52, 146, 226)), (0.72, (128, 200, 240)), (1.0, (214, 238, 240))],
        "evening": [(0, (52, 56, 132)), (0.28, (104, 82, 164)), (0.52, (190, 108, 164)), (0.74, (248, 146, 140)), (0.90, (255, 184, 142)), (1.0, (232, 172, 168))],
        "night": [(0, (8, 8, 34)), (0.42, (16, 20, 66)), (0.72, (36, 34, 100)), (0.90, (72, 50, 118)), (1.0, (112, 70, 122))],
        "glow": [(0, (112, 78, 150)), (0.4, (232, 118, 152)), (0.65, (255, 158, 130)), (1, (255, 212, 168))],
        "night_glow": [(0, (22, 24, 66)), (0.6, (56, 46, 108)), (1, (110, 72, 122))]},
    "istanbul": {
        "seed": (191, 43), "cover": 0.47, "stars": (), "clear": ((955, 618, 1168, 702), (715, 680, 838, 724), (1535, 575, 1880, 705), (1195, 625, 1255, 680)), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "rain": "night",
        "day": [(0, (40, 110, 196)), (0.40, (86, 160, 222)), (0.72, (158, 206, 234)), (1.0, (228, 236, 230))],
        "evening": [(0, (58, 48, 120)), (0.28, (118, 72, 148)), (0.52, (214, 100, 132)), (0.74, (252, 150, 104)), (0.90, (255, 196, 118)), (1.0, (255, 220, 158))],
        "night": [(0, (30, 32, 72)), (0.30, (44, 46, 92)), (0.60, (70, 66, 112)), (0.88, (104, 88, 124)), (1.0, (130, 104, 128))],
        "glow": [(0, (112, 62, 128)), (0.4, (232, 104, 128)), (0.65, (255, 152, 108)), (1, (255, 212, 148))],
        "night_glow": [(0, (54, 52, 92)), (0.6, (92, 78, 116)), (1, (134, 106, 126))]},
    "toronto": {
        "seed": (211, 66), "cover": 0.45, "stars": ("night",), "moon": (1060, 200, 34), "clear": ((700, 560, 950, 668), (596, 720, 832, 808), (1838, 538, 2106, 602), (872, 706, 932, 766)), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"night": 0.60},
        "day": [(0, (22, 92, 184)), (0.38, (62, 146, 218)), (0.72, (136, 196, 232)), (1.0, (222, 236, 234))],
        "evening": [(0, (44, 48, 116)), (0.28, (94, 70, 146)), (0.50, (190, 92, 136)), (0.72, (246, 138, 102)), (0.88, (255, 188, 108)), (1.0, (255, 222, 152))],
        "night": [(0, (6, 10, 38)), (0.42, (12, 24, 72)), (0.72, (26, 44, 104)), (0.90, (54, 64, 122)), (1.0, (96, 84, 128))],
        "glow": [(0, (96, 58, 128)), (0.4, (226, 98, 124)), (0.65, (255, 148, 100)), (1, (255, 212, 142))],
        "night_glow": [(0, (18, 30, 68)), (0.6, (42, 58, 110)), (1, (92, 84, 126))]},
    "namibia": {
        "seed": (233, 18), "cover": 0.56, "stars": (), "clear": ((308, 706, 616, 842),), "skyline": True, "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"evening": 0.54}, "sun": ("evening", 1732, 470, 44),
        "nebula": {"line": ((2230, 690), (1130, -60)), "width": 210, "heart": (1560, 250, 270), "seed": 17, "when": "night"},
        "day": [(0, (14, 74, 170)), (0.35, (44, 124, 208)), (0.70, (116, 182, 228)), (1.0, (214, 228, 226))],
        "evening": [(0, (58, 46, 116)), (0.26, (116, 66, 136)), (0.48, (212, 92, 112)), (0.68, (252, 138, 82)), (0.86, (255, 190, 100)), (1.0, (255, 220, 146))],
        "night": [(0, (5, 8, 30)), (0.4, (9, 17, 54)), (0.72, (18, 34, 88)), (0.90, (40, 52, 112)), (1.0, (82, 74, 118))],
        "glow": [(0, (118, 60, 116)), (0.4, (236, 104, 108)), (0.65, (255, 150, 88)), (1, (255, 212, 138))],
        "night_glow": [(0, (14, 20, 52)), (0.7, (30, 42, 90)), (1, (76, 70, 114))]},
    "wien": {
        "seed": (251, 74), "cover": 0.44, "stars": ("night",), "moon": (1960, 236, 36), "clear": ((1196, 318, 1364, 364), (868, 630, 1048, 698), (472, 642, 548, 702)), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"night": 0.58},
        "day": [(0, (34, 104, 190)), (0.40, (82, 158, 222)), (0.72, (156, 206, 236)), (1.0, (232, 238, 228))],
        "evening": [(0, (52, 50, 122)), (0.28, (108, 76, 152)), (0.52, (206, 106, 138)), (0.74, (250, 156, 110)), (0.90, (255, 200, 124)), (1.0, (255, 224, 164))],
        "night": [(0, (7, 11, 40)), (0.40, (14, 25, 76)), (0.70, (30, 44, 108)), (0.90, (66, 64, 124)), (1.0, (112, 88, 126))],
        "glow": [(0, (106, 64, 132)), (0.4, (230, 110, 130)), (0.65, (255, 158, 112)), (1, (255, 216, 154))],
        "night_glow": [(0, (20, 30, 70)), (0.6, (50, 58, 112)), (1, (112, 90, 126))]},
    "kolkata": {
        "seed": (277, 39), "cover": 0.49, "stars": ("night",), "moon": (560, 250, 34), "sun": ("evening", 1846, 470, 42), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"night": 0.60},
        "day": [(0, (56, 122, 190)), (0.38, (104, 166, 214)), (0.70, (178, 206, 220)), (0.88, (244, 222, 184)), (1.0, (252, 220, 170))],
        "evening": [(0, (70, 44, 112)), (0.26, (136, 62, 128)), (0.48, (224, 88, 104)), (0.68, (254, 138, 78)), (0.86, (255, 188, 96)), (1.0, (255, 220, 144))],
        "night": [(0, (10, 8, 38)), (0.40, (24, 18, 72)), (0.70, (50, 34, 104)), (0.90, (94, 52, 116)), (1.0, (140, 76, 112))],
        "glow": [(0, (128, 58, 112)), (0.4, (240, 100, 102)), (0.65, (255, 148, 84)), (1, (255, 212, 136))],
        "night_glow": [(0, (30, 24, 70)), (0.6, (70, 46, 108)), (1, (136, 78, 112))]},
    "negril": {
        "seed": (311, 58), "cover": 0.47, "stars": ("night",), "moon": (1330, 236, 36), "sun": ("evening", 1426, 636, 50), "clear": ((1206, 480, 1700, 690),), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"evening": 0.50, "night": 0.62},
        "day": [(0, (16, 92, 192)), (0.38, (46, 146, 226)), (0.72, (122, 202, 240)), (1.0, (214, 240, 240))],
        "evening": [(0, (52, 40, 110)), (0.26, (118, 58, 134)), (0.48, (216, 82, 108)), (0.68, (252, 126, 76)), (0.86, (255, 180, 84)), (1.0, (255, 222, 132))],
        "night": [(0, (6, 9, 36)), (0.42, (12, 22, 72)), (0.72, (22, 42, 106)), (0.90, (42, 62, 128)), (1.0, (70, 84, 140))],
        "glow": [(0, (112, 52, 112)), (0.4, (232, 92, 104)), (0.65, (255, 142, 80)), (1, (255, 212, 126))],
        "night_glow": [(0, (16, 28, 68)), (0.6, (36, 56, 116)), (1, (74, 88, 142))]},
    "sumapaz": {
        "seed": (347, 41), "cover": 0.42, "stars": ("night",), "clear": ((366, 654, 630, 748),), "sun": ("evening", 1616, 370, 44), "moon": (1440, 190, 30), "names": {"day": "_tag", "evening": "_abend", "night": "_nacht"}, "covers": {"evening": 0.52, "night": 0.70},
        "nebula": {"line": ((60, 520), (760, -60)), "width": 200, "heart": (330, 250, 260), "seed": 23, "when": "night"},
        "day": [(0, (62, 112, 176)), (0.38, (106, 158, 208)), (0.72, (164, 198, 222)), (1.0, (224, 232, 232))],
        "evening": [(0, (48, 42, 112)), (0.24, (108, 62, 138)), (0.44, (204, 88, 116)), (0.62, (250, 138, 86)), (0.80, (255, 192, 100)), (1.0, (255, 226, 150))],
        "night": [(0, (4, 7, 28)), (0.4, (9, 17, 56)), (0.72, (18, 34, 92)), (0.90, (34, 52, 116)), (1.0, (60, 74, 132))],
        "glow": [(0, (112, 54, 118)), (0.4, (232, 98, 108)), (0.65, (255, 150, 84)), (1, (255, 216, 136))],
        "night_glow": [(0, (14, 22, 56)), (0.7, (30, 46, 98)), (1, (62, 76, 130))]},
}


def fbm(h, w, base, octaves, seed, stretch=2.6):
    """Smooth noise 0..1, wider than high."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        c = base / 2 ** o
        n = r.random((int(h / c) + 3, int(w / (c * stretch)) + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC))
        tot += amp
        amp *= 0.52
    return out / tot


def gradient(y, stops):
    """Colour by height, stops = [(y 0..1, (r, g, b))]."""
    p = [s[0] for s in stops]
    return np.stack([np.interp(y, p, [s[1][k] for s in stops]) for k in range(3)], -1)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def nebula(h, w, look):
    """The Milky Way: glowing clouds along a line, dark lanes of dust in them."""
    k = w / 2880
    (ax, ay), (bx, by) = look["line"]
    Y, X = np.mgrid[:h, :w].astype(np.float32) / k
    X -= 320                                             # canvas columns, as in the game
    n = math.hypot(bx - ax, by - ay)
    along, across = ((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / n, ((X - ax) * (by - ay) - (Y - ay) * (bx - ax)) / n

    def noise(size, octaves, seed, folded=False):
        """fbm, pulled out of shape by two others: threads instead of balls. folded: sharp ridges."""
        m = int(120 * k)
        a = np.pad(fbm(h, w, size * k, octaves, look["seed"] + seed, 1.0), m, mode="reflect") if m < min(h, w) else None
        dx, dy = (((fbm(h, w, 190 * k, 4, look["seed"] + seed + q, 1.0) - 0.5) * 2.0 * m).astype(int) for q in (50, 51))
        yy, xx = np.mgrid[:h, :w]
        a = a[(yy + m + dy).clip(0, h + 2 * m - 1), (xx + m + dx).clip(0, w + 2 * m - 1)]
        return 1 - np.abs(2 * a - 1) * 2.4 if folded else a

    big, fine = noise(260, 7, 0), noise(90, 6, 1)
    hx, hy, size = look["heart"]
    heart = np.exp(-(((X - hx) / size) ** 2 + ((Y - hy) / size) ** 2))
    wide = look["width"] * (0.80 + 0.55 * heart)
    d = (across + 150 * (big - 0.5)) / wide
    band = np.exp(-d * d)
    cloud = band * (0.25 + 0.75 * smooth(0.55 * fine + 0.45 * big, 0.34, 0.68))
    rift = np.exp(-((across + 130 * (noise(300, 5, 2) - 0.5) + 34 * np.sin(along / 120)) / (wide * 0.26)) ** 2)   # the long dark rift
    dust = np.clip(rift * smooth(noise(130, 6, 3), 0.36, 0.60) * 0.95 + band * smooth(noise(120, 7, 4, True), 0.72, 0.98) * 0.55, 0, 0.88)
    rose = band * smooth(noise(170, 6, 5), 0.52, 0.74) * (0.5 + 0.5 * fine)
    warm = heart[..., None]
    out = (np.exp(-(d / 2.3) ** 2) * 0.60)[..., None] * np.array([24, 44, 96])
    out = out + (cloud * (1 - dust) * 0.80)[..., None] * (np.array([84, 112, 178]) * (1 - warm) + np.array([206, 166, 150]) * warm)
    out = out + (rose * (1 - 0.6 * dust))[..., None] * np.array([124, 36, 88])
    out = out + (np.exp(-(d / 0.45) ** 2) * heart * (1 - dust) * smooth(fine, 0.38, 0.66))[..., None] * np.array([70, 62, 54])
    return out * smooth(1.18 - Y / 660, 0.10, 0.55)[..., None], band * (1 - 0.8 * dust)


def starfield(h, w, look, free):
    """Points of light where the sky is free, most of them in the Milky Way. Also returns the brightest: column, height (canvas), radius."""
    k = w / 2880
    r = np.random.default_rng(look["seed"] + 20)
    _, band = nebula(h // 4, w // 4, look)
    st, bright = np.zeros((h, w, 3), np.float32), []
    tints = np.array([[0.80, 0.88, 1.0], [1.0, 1.0, 1.0], [1.0, 0.90, 0.74], [0.74, 0.84, 1.0]])
    for x, y, b, keep, c in zip(r.uniform(4, w - 4, 15000), r.uniform(2, 650 * k, 15000), r.random(15000), r.random(15000), r.integers(0, 4, 15000)):
        i, j = int(y), int(x)
        if keep > 0.16 + 0.84 * band[min(i // 4, len(band) - 1), min(j // 4, band.shape[1] - 1)] or free[i, j] < 0.97:
            continue
        dim = 1 - 0.75 * max(0.0, y / (660 * k) - 0.45) / 0.55
        size = (0.55 + 0.35 * b + (1.5 * (b - 0.985) / 0.015 if b > 0.985 else 0)) * max(k, 0.55)
        power = (45 + 150 * b ** 3) * dim
        q = int(size * 4) + 1
        i0, i1, j0, j1 = max(i - q, 0), min(i + q + 1, h), max(j - q, 0), min(j + q + 1, w)
        yy, xx = np.mgrid[i0:i1, j0:j1]
        dd = (yy + 0.5 - y) ** 2 + (xx + 0.5 - x) ** 2
        spot = np.exp(-dd / (2 * size * size)) + (0.16 * np.exp(-dd / (12 * size * size)) if b > 0.985 else 0)
        st[i0:i1, j0:j1] += (spot * power)[..., None] * tints[c]
        if b > 0.985:
            bright.append((round(x / k) - 320, round(y / k), round(float(size / k), 1)))
    return st * free[..., None], bright


def sky(h, w, time, look):
    night = time in DARK
    stars = night and time in look.get("stars", DARK)
    v = w / 2.4                                          # height of the view, the picture reaches further down
    y = np.arange(h) / (v * 0.55)                        # 1 = horizon
    s = gradient(y, look[time])
    s = np.repeat(s[:, None, :], w, 1).astype(np.float32)
    n = fbm(h, w, v * 0.34, 6, look["seed"][night])
    wisp = fbm(h, w, v * 0.10, 5, 31, 7.0)
    yy = np.clip(y, 0, 1)[:, None]
    if night:
        cover = look.get("covers", {}).get(time, look["cover"])
        a = smooth(n * 0.6 + wisp * 0.4, cover, cover + 0.18) * (0.15 + 0.6 * yy) * 0.75
        col = gradient(y, look.get(time + "_glow", look["glow"]))[:, None, :]
    if stars:
        r = np.random.default_rng(2)
        k = int(260 * w / 2880)
        sx, sy, sb = r.integers(0, w, k), (r.random(k) ** 1.5 * v * 0.36).astype(int), r.random(k) ** 2 * 170 + 40
        st = np.zeros((h, w), np.float32)
        st[sy, sx] = sb
        soft = Image.fromarray(st.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9 * w / 2880 + 0.2))
        st = st + np.asarray(soft, np.float32) * 2.2
        s += (st * (1 - a) * (1 - yy))[..., None] * np.array([0.95, 0.97, 1.0])
    if not night:
        a = smooth(n * 0.72 + wisp * 0.28, look["cover"], look["cover"] + 0.20) * (0.35 + 0.65 * yy) * 0.9
        dy, dx = int(v * 0.02), int(v * 0.03)
        lit = smooth(n - np.pad(n, ((dy, 0), (dx, 0)), mode="edge")[:h, :w], -0.05, 0.05)[..., None]
        col = np.array([206, 208, 222]) * (1 - lit) + np.array([255, 244, 224]) * lit
    if look.get("rain") == time:                         # torn banks, one over the other, lit from below by the town
        wide = np.asarray(Image.fromarray(fbm(h // 2, w // 5, v * 0.20, 6, look["seed"][1] + 3, 1.0).astype(np.float32)).resize((w, h), Image.BICUBIC))
        bank = wide * 0.62 + n * 0.20 + wisp * 0.18
        dy = int(v * 0.018)
        rim = smooth(bank - np.pad(bank, ((0, dy), (0, 0)), mode="edge")[dy:], -0.06, 0.06)[..., None]
        a = smooth(bank, 0.34, 0.60) * 0.92
        col = (s * 0.72 + np.array([6, 8, 18])) * (1 - rim) + (s * 1.20 + np.array([12, 10, 8])) * rim
    s = s * (1 - a[..., None]) + col * a[..., None]
    if look.get("sun", ("",))[0] == time:
        cx, cy, q = (c * w / 2880 for c in look["sun"][1:])
        Y, X = np.mgrid[:h, :w]
        d = np.hypot(X - cx, Y - cy)
        s += (np.exp(-d / (q * 6)) * 80 + np.exp(-d / (q * 1.6)) * 60)[..., None] * np.array([1.0, 0.72, 0.40])
        m = np.clip(q - d + 0.5, 0, 1)[..., None]
        s = s * (1 - m) + np.array([255, 240, 196]) * m
    if night and "nebula" in look and look["nebula"].get("when", time) == time:
        s += nebula(h, w, look["nebula"])[0]
    if stars:                                            # moon
        cx, cy, q = (c * w / 2880 for c in look["moon"])
        Y, X = np.mgrid[:h, :w]
        d = np.hypot(X - cx, Y - cy)
        s += (np.exp(-d / (q * 3.2)) * 70)[..., None] * np.array([0.9, 0.95, 1.0])
        m = np.clip(q - d + 0.5, 0, 1)[..., None]
        face = 236 + 26 * (fbm(h, w, q * 0.9, 3, 8, 1.0) - 0.5)[..., None] * np.array([1.6, 1.6, 1.3])
        s = s * (1 - m) + face * np.array([1.0, 0.98, 0.92]) * m
    return s


def boxmean(a, r):
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0)), mode="constant"), 0, np.float64), 1)
    k = r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def brush(img, r):
    """Kuwahara filter: every pixel takes the mean of its calmest quarter -
    flat dabs of colour, sharp edges."""
    h, w, _ = img.shape
    p = np.pad(img, ((r, r), (r, r), (0, 0)), mode="edge")
    lum = p @ np.array([0.3, 0.59, 0.11])
    mean = np.stack([boxmean(p[..., k], r) for k in range(3)], -1)
    var = boxmean(lum * lum, r) - boxmean(lum, r) ** 2
    best, out = None, None
    for dy in (0, r):
        for dx in (0, r):
            v, m = var[dy:dy + h, dx:dx + w], mean[dy:dy + h, dx:dx + w]
            if best is None:
                best, out = v.copy(), m.copy()
            else:
                t = v < best
                best[t], out[t] = v[t], m[t]
    return out


def front(place, time, part):
    """What stands in front of moving water, with a soft edge, as a picture of its own."""
    x0, x1, y0, y1 = (int(v) for v in part.split(","))
    d = os.path.join(REPO, "assets", "stages")
    name = place + SKY[place]["names"][time]
    line = Image.open(os.path.join(REPO, "build", "stages", "%s_%s_part.png" % (place, time))).getchannel("A").resize((x1 - x0, y1 - y0), Image.LANCZOS)
    piece = Image.open(os.path.join(d, name + ".jpg")).convert("RGB").crop((x0 + 320, y0, x1 + 320, y1))
    piece.putalpha(line.filter(ImageFilter.GaussianBlur(0.6)))
    piece.save(os.path.join(d, name + "_vorn.webp"), quality=90, method=6)
    print(name + "_vorn", piece.size, os.path.getsize(os.path.join(d, name + "_vorn.webp")) // 1024, "KB")


def main():
    if "front" in sys.argv:
        return front(sys.argv[1], sys.argv[2], sys.argv[sys.argv.index("front") + 1])
    place, time, small = sys.argv[1], sys.argv[2], "small" in sys.argv
    night = time in DARK
    tag = (DOJO if place == "dojo" else SKY[place].get("names", NAME))[time]
    src = os.path.join(REPO, "build", "stages", "%s_%s%s.png" % (place, time, "_small" if small else ""))
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    a = np.asarray(im, np.float32)
    rgb, al = a[..., :3], a[..., 3:] / 255
    out = rgb * al + sky(h, w, time, SKY[place]) * (1 - al)
    if night:                                            # lamps and lit walls glow
        hot = np.clip(out - 205, 0, 50) * 5.1 * al
        g = np.asarray(Image.fromarray(hot.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 160)), np.float32)
        out = 255 - (255 - out.clip(0, 255)) * (1 - g / 255 * 0.5)
    r = max(1, round(w / 960))
    clear = np.zeros((h, w, 1), np.float32)              # writing stays readable
    for box in SKY[place].get("clear", ()):
        x0, y0, x1, y1 = (round(c * w / 2880) for c in box)
        clear[y0:y1, x0:x1] = 1
    if SKY[place].get("skyline"):                        # long smooth ridges against the sky: no teeth
        soft = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 1440)), np.float32)[..., None] / 255
        clear = np.maximum(clear, (soft * (1 - soft) * 12).clip(0, 1))
    if clear.any():
        clear = np.asarray(Image.fromarray((clear[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 720)), np.float32)[..., None] / 255
    k = 0.25 + 0.75 * clear
    out = brush(out, r) * (1 - k) + out * k
    if night and "nebula" in SKY[place] and SKY[place]["nebula"].get("when", time) == time:                 # on top of the brushwork, it would wipe them away
        stars, bright = starfield(h, w, SKY[place]["nebula"], 1 - al[..., 0])
        out = out + stars
        print("brightest stars:", sorted(bright, key=lambda q: -q[2])[:60])
    # a little contrast, more colour, darker towards the lower edge
    x = out / 255
    x = x + (0.10 if night else 0.14) * (x - x * x) * (2 * x - 1) * 4 * 0.5
    grey = (x @ np.array([0.3, 0.59, 0.11]))[..., None]
    x = grey + (x - grey) * (1.08 if night else 1.16)
    yy = (np.arange(h) / (w / 2.4))[:, None, None]
    x *= 1 - 0.28 * smooth(yy, 0.72, 1.05)
    res = Image.fromarray((x * 255).clip(0, 255).astype(np.uint8))
    if small:
        res.save(src.replace(".png", ".jpg"), quality=92)
    else:
        d = os.path.join(REPO, "assets", "stages")
        os.makedirs(d, exist_ok=True)
        res.save(os.path.join(d, place + tag + ".jpg"), quality=91, subsampling=0)
        print(place + tag, res.size, os.path.getsize(os.path.join(d, place + tag + ".jpg")) // 1024, "KB")


if __name__ == "__main__":
    main()

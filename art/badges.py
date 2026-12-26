"""The badges in the Trophy Room: a plate shaped by the universe, a rim shaped by how rare it is, and
an original picture made of small cubes on the front."""

import math

from studio import bricks, mix, rgb, scatter, shade, sun

INKS = {
    "y": "#ffd23f", "o": "#ff8f1f", "r": "#e8383d", "b": "#2f6bdc", "c": "#5fe0ff", "w": "#fff6e6",
    "g": "#5fbf4a", "d": "#2f7d3e", "k": "#262247", "p": "#9b5cf0", "s": "#c9d3e6", "n": "#9a5a34", "m": "#ff7fb0",
}  # fmt: skip
GLOWS = "c"
# Nine rows of nine cubes, one letter for each colour.
PICTURES = {
    "naruto": {
        "first": "rrrrrrrrr .rkkkkkr. rrrrrrrrr .r.....r. .r.....r. .r.....r. .r.....r. .r.....r. .k.....k.",
        "dare": "nnnnnnnnn .wwwwwww. .wkkkkww. .wwwwwww. .wkkkkkw. .wwwwwww. .wwwwrrw. .wwwwrrw. nnnnnnnnn",
        "journey": "....y.... .y..y..y. ..y...y.. ...yyy... y.yyyyy.y ..ooooo.. rrrrrrrrr .rrrrrrr. ..rrrrr..",
        "comeback": "......ggg ....ggggg ...gggdgg ..gggdggg ..ggdggg. .ggdgggg. .gdgggg.. .dggg.... d........",
        "week": "...yyy... ..yyy.... .yyy..... .yyy...w. .yyy..... .yyy..... .yyyy...y ..yyyyyy. ...yyyy..",
        "month": "....w.... ...www... ...wsw... ..wssss.. ..sssss.. .ssssgss. .ssgggss. sggggggss ggggddggg",
        "rank_2": "....s.... ....s.... ...sss... ..sskss.. ssskkksss ..sskss.. ...sss... ....s.... ....s....",
        "rank_3": "....r.... ....rr... ..r.rr... ..rrror.. .rrooorr. .rroyorr. .royyyor. ..oyyyo.. ...yyy...",
        "rank_4": "s.......s ss.....ss .ss...ss. ..ss.ss.. ...sss... ..ss.ss.. .oo...oo. noo...oon n.......n",
        "rank_5": "....k.... ..kkkkk.. .rrrrrrr. rroyyyorr royywyyor rroyyyorr .rrrrrrr. ..kkkkk.. ...y.y...",
        "gym_first": "rrrrrrrrr rkkkkkkkr rkyyyyykr rkyyyyykr rkyywyykr rkyyyyykr rkyyyyykr rkyyyyykr rkyyyyykr",
        "workouts_10": "......... ......... ss.....ss ssn...nss ssnnnnnss ssn...nss ss.....ss ......... .........",
        "five_days": "y...y...y ry.ryr.yr .r..r..r. ......... ..y...y.. ..ry.yr.. ...r.r... .nnnnnnn. nnnnnnnnn",
        "record": "....y.... ...yyy... ..yyyyy.. ....y.... ....y.... .rr.y.... .rr.y.bb. .rr.y.bb. nnnnnnnnn",
        "steps": ".nn...... .nnn..... .n.n...ww .nnn..www nnnnn.w.w yyyyy.www .....wwww .....yyyy .........",
        "quests": "nnnnnnnnn nwwnyynwn nwwnyynwn nnnnnnnnn nyynwwnyn nyynwwnyn nnnnrnnnn nwwnnnwwn nnnnnnnnn",
        "boss": "w.......w ww.....ww .wrrrrrw. .rrrrrrr. rykrrrkyr rrrrrrrrr .rwkkkwr. .rwkkkwr. ..rrrrr..",
    },
    "avengers": {
        "first": "..s.s.s.. .bbbbbbb. sbkkkkkbs .bkccckb. sbkcccks. .bkcccksb sbkkkkkb. .bbbbbbbs ..s.s.s..",
        "dare": ".......yy ......yyy ....y..y. .gg..y... .ggbbyy.. .ggbbrr.. .ggbbrr.. .ggbbrr.. sssssssss",
        "journey": "bbbb.bbbb bccb.bccb bccb.bccb bbbb.bbbb ......... bbbb.yyyy bccb.ywwy bccb.ywwy bbbb.yyyy",
        "comeback": "....c.... ....c.... .cc.c.cc. cc..c..cc c...c...c c.......c cc.....cc .cc...cc. ..ccccc..",
        "week": "...sss... .sssssss. .skkkkks. .sgggggs. .skkkkks. .sgggggs. .skkkkks. .sgggggs. .sssssss.",
        "month": "..c...c.. .c.c.c.c. c...c...c .c.ooo.c. ..coyoc.. .c.ooo.c. c...c...c .c.c.c.c. ..c...c..",
        "rank_2": "....y.... ...yyy... ..yy.yy.. .yy...yy. yy..y..yy ...yyy... ..yy.yy.. .yy...yy. yy.....yy",
        "rank_3": "s.......s ss.....ss sss...sss ssss.ssss .ssscsss. ..ssssss. ...sss... ....s.... .........",
        "rank_4": "..bbbbb.. .bbggbbb. bggggbbbb bgggbbggb bbggbbggg bbbgbbggg bbbbbbbgb .bbgbbbb. ..bbbbb..",
        "rank_5": "....y.... ....y.... .y..w..y. ..yywyy.. yywwwwwyy ..yywyy.. .y..w..y. ....y.... ....y....",
        "gym_first": "sssssssss skkkkkkks skcccccks skcccccks skcwwwcks skcccccks skcccccks skcccccks sssssssss",
        "workouts_10": "......... bb.....bb bbs...sbb bbs...sbb bbscccsbb bbs...sbb bbs...sbb bb.....bb .........",
        "five_days": "......... cc....... cc.cc.... cc.cc.cc. ......... yy.yy.... yy.yy.... ......... bbbbbbbbb",
        "record": "........y .......yy ......y.y ..y..y... .y.yy.... y...y.... ......... sssssssss bbbbbbbbb",
        "steps": "......... sss...... ssss..... bsssss... bbbssssss bbbbbbbbs ccccccccc ......... c.cc.ccc.",
        "quests": "bbbbbbbbb bggcccccb bbbbbbbbb bggcccccb bbbbbbbbb bggcccccb bbbbbbbbb byycccccb bbbbbbbbb",
        "boss": ".yy...yy. yyyybyyyy ..bbbbb.. .bkkkkkb. bkrrkrrkb bkkkkkkkb bkkyyykkb .bkkkkkb. ..bbbbb..",
    },
    "harry_potter": {
        "first": "....y.... ...yyy... ...yoy... ....o.... ...www... ...www... ...www... ...www... .yyyyyyy.",
        "dare": "....pp... ...ppp... ...ppp... ..pppp... ..ppppp.. ..yyyyy.. .ppppppp. ppppppppp .........",
        "journey": "y.y...y.y o.o...o.o w.w...w.w w.w...w.w w.w...w.w wyw...wyw .yyyyyyy. ....y.... ..yyyyy..",
        "comeback": ".......mm ......mmm .....mmw. ....mmwm. ...mmwmm. ...mwmm.. ..nwm.... .n....... k........",
        "week": "yyyyyyyyy .w.....w. .woooooo. ..woooow. ....o.... ..w.o.w.. .w..o..w. .wooooow. yyyyyyyyy",
        "month": "y..www..y ..wwwww.. .wwwwwsw. .wwsswww. .wwsswww. .wwwwwww. .wwwwsww. ..wwwww.. y..www..y",
        "rank_2": "......... ..ccccc.. .cwcccbc. ccwcccbcc .ccccccb. ..ccccb.. ...ccb... ....c.... .........",
        "rank_3": "........n .......nn ......nn. .....nn.. ...rnn... ..oorn... .oooo.... oooo..... oo.......",
        "rank_4": ".n.....n. .nnnnnnn. .nyynyyn. .nkynykn. .nnnonnn. nnwwwwwnn nnwnwnwnn .nwwwwwn. ..oo.oo..",
        "rank_5": "yyyyyyyyy y.ywyyy.y y.ywyyy.y .yywyyyy. ..yyyyy.. ...yyy... ....y.... ...yyy... ..nnnnn..",
        "gym_first": "...sss... ..sssss.. .ssnnnss. .snnnnns. .snnnnns. .snnnyns. .snnnnns. .snnnnns. sssssssss",
        "workouts_10": "......... ..kk.kk.. .kkkkkkk. kkykkkykk kkykkkykk .kkkkkkk. ..kk.kk.. ....y.... ...yyy...",
        "five_days": "y.y.y.y.y o.o.o.o.o w.w.w.w.w w.w.w.w.w w.w.w.w.w w.w.w.w.w yyyyyyyyy ....y.... ...yyy...",
        "record": "....y.... ..yyyyy.. .yy.r.yy. .y.rrr.y. yy.rrr.yy .y.rrr.y. .yy.r.yy. ..yyyyy.. ....y....",
        "steps": "nn....... nnn...... nnn...... nnn...... nnnn..... nnnnnnn.. nnnnnnnnn yyyyyyyyy kk.....kk",
        "quests": "..ppppp.. .ppyyypp. .pyywyyp. .pywwwyp. .pyywyyp. .ppyyypp. ..ppppp.. ..pp.pp.. .pp...pp.",
        "boss": "...mmm..w ..mmmmmw. .mmmmmm.. .wwwwww.. pppppppp. pykppykp. pppppppp. .pwwwwp.. ..pppp...",
    },
}
RARITY = {
    "first": "common", "dare": "uncommon", "journey": "uncommon", "comeback": "uncommon", "week": "rare", "month": "epic",
    "rank_2": "uncommon", "rank_3": "rare", "rank_4": "epic", "rank_5": "legendary",
    "quests": "rare", "gym_first": "common", "workouts_10": "rare", "five_days": "rare", "record": "uncommon", "steps": "uncommon", "boss": "epic",
}  # fmt: skip
RIMS = {"common": "#b8703c", "uncommon": "#b9c6dd", "rare": "#ffb01f", "epic": "#a566ff", "legendary": "#ffb70f"}
PLATES = {"naruto": "#6e2b4a", "avengers": "#1d5088", "harry_potter": "#443587"}
REACH = 8.2


def inside(universe, x, z, size):
    """The outline: a round coin, a six-sided plate or a shield."""
    if universe == "naruto":
        return math.hypot(x, z) <= size
    if universe == "avengers":
        return abs(x) <= size * 0.94 and abs(x) * 0.55 + abs(z) <= size * 1.12
    if z > -size * 0.2:
        return abs(x) <= size * 0.9 and z <= size * 0.92
    return abs(x) <= size * 0.9 * math.sqrt(max(0, 1 - ((z + size * 0.2) / (size * 0.95)) ** 2))


def badge(universe, key):
    rarity = RARITY[key]
    pick, boxes = scatter(len(key) * 7 + len(universe)), []
    rim, plate = rgb(RIMS[rarity]), rgb(PLATES[universe])
    cells = [n / 2 for n in range(-24, 25)]
    for x in cells:
        for z in cells:
            if not inside(universe, x, z, REACH):
                continue
            edge = not inside(universe, x, z, REACH - 1.6)
            boxes.append(((x, 1.0, z), (0.5, 1.4, 0.5), shade("#1c1a4d", pick.uniform(0.9, 1.1))))
            if edge:
                light = mix(shade(rim, 0.78), shade(rim, 1.12), (z + REACH) / REACH / 2)
                boxes.append(((x, -0.1, z), (0.5, 1.5, 0.5), shade(light, pick.uniform(0.96, 1.04))))
            else:
                light = mix(shade(plate, 0.75), shade(plate, 1.35), (z + REACH) / REACH / 2)
                boxes.append(((x, 0.3, z), (0.5, 0.8, 0.5), shade(light, pick.uniform(0.94, 1.06))))
    for row, line in enumerate(PICTURES[universe][key].split()):
        for col, ink in enumerate(line):
            if ink == ".":
                continue
            x, z = (col - 4) * 1.14, (4 - row) * 1.14 + (0.5 if universe == "harry_potter" else 0)
            color, kind = shade(INKS[ink], 1.1 - row * 0.03), "glow" if ink in GLOWS else "paint"
            boxes.append(((x, -0.65, z), (1.14, 1.5, 1.14), color, kind))
    boxes += extras(universe, rarity, pick)
    bricks(boxes, texel=0.25, lean=0.3, bevel=0.06)
    sun((-0.2, 1.0, -0.4), "#fff1d6", 0.7, 10)


def extras(universe, rarity, pick):
    """What hangs on a badge: a ribbon or a hook, and more the rarer it is."""
    boxes = []
    if universe == "naruto":  # two cloth tails below
        for side in (-1, 1):
            for n in range(9):
                boxes.append(((side * (2.6 + n * 0.22), 1.5, -7.2 - n * 0.5), (2.2, 0.5, 0.5), shade("#d8342f", pick.uniform(0.85, 1.1))))
    elif universe == "avengers":  # bolts
        for x, z in ((-6.4, 4.4), (6.4, 4.4), (-6.4, -4.4), (6.4, -4.4)):
            boxes.append(((x, -1.0, z), (1.1, 0.6, 1.1), "#e8f1ff", "metal"))
    else:  # a wax seal and its ribbon
        for n in range(7):
            boxes.append(((-1.7, 1.6, -7.0 - n * 0.55), (2.0, 0.5, 0.5), shade("#7a2340", pick.uniform(0.9, 1.1))))
            boxes.append(((1.7, 1.6, -7.0 - n * 0.45), (2.0, 0.5, 0.5), shade("#94304f", pick.uniform(0.9, 1.1))))
    if rarity in ("rare", "epic", "legendary"):  # gems around the rim
        gem = {"rare": "#ff5a4d", "epic": "#ffd84a", "legendary": "#ff5a4d"}[rarity]
        for x, z in ((0, 7.5), (0, -7.5)) if universe != "harry_potter" else ((-6.6, 6.7), (6.6, 6.7)):
            boxes.append(((x, -1.1, z), (1.5, 0.9, 1.5), gem, "glow"))
    if rarity in ("epic", "legendary"):  # wings of the same metal
        for side in (-1, 1):
            for feather in range(4):
                for n in range(5 - feather // 2):
                    at = (side * (7.6 + n * 0.95), 0.8 - feather * 0.12, 4.4 - feather * 1.7 + n * 0.8)
                    boxes.append((at, (1.0, 0.8, 1.8), shade(RIMS[rarity], (1.08 if n % 2 else 0.95) - feather * 0.1)))
    if rarity == "legendary":  # a crown
        top = 6.9 if universe == "harry_potter" else 7.4
        boxes.append(((0, 0.4, top + 0.5), (8.6, 1.3, 1.2), "#f0a81e"))
        for x, tall in ((-3.6, 2.0), (-1.8, 1.4), (0, 3.0), (1.8, 1.4), (3.6, 2.0)):
            boxes.append(((x, 0.4, top + 1 + tall / 2), (1.7, 1.2, tall), "#ffd84a"))
            boxes.append(((x, 0.4, top + 1.4 + tall), (0.9, 0.9, 0.9), "#7ff0ff", "glow"))
    return boxes

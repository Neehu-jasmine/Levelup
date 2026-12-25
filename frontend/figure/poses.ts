/**
 * Every exercise as two poses the figure moves between. Angles are in degrees: 0 points down,
 * 90 points right, 180 points up. In side view the figure faces right.
 */
export type Limb = [upper: number, lower: number];
export type Pose = {
  torso: number;
  arms: [Limb, Limb];
  legs: [Limb, Limb];
  /** Shortens the thighs, for someone sitting and facing us. */
  thigh?: number;
  /** How far they stand off the floor, on their toes. */
  rise?: number;
};
export type Move = {
  view: "front" | "side";
  from: Pose;
  to: Pose;
  /** Seconds for one full there and back. */
  beat: number;
  prop?: "wall" | "stool" | "bench" | "rig" | "sled";
  /** What is in their hands. A pole is a bar without plates, and `one` is one dumbbell in both hands. */
  hold?: "dumbbells" | "one" | "near" | "barbell" | "pole" | "band" | "hips";
  /** Where the cable or band in their hands goes. */
  line?: "up" | "front" | "feet" | "sides";
};

const both = (limb: Limb): [Limb, Limb] => [limb, limb];
const mirrored = ([upper, lower]: Limb): [Limb, Limb] => [[-upper, -lower], [upper, lower]];

const STAND = mirrored([7, 3]);
const SIT_FACING = { legs: mirrored([24, 4]), thigh: 0.42 };
const SIT_SIDE = both([88, 0]);
const LIE = 270;
const KNEES_UP: Limb = [135, 45];

const move = (view: Move["view"], beat: number, from: Pose, to: Pose, prop?: Move["prop"], more: Pick<Move, "hold" | "line"> = {}): Move => ({
  view, beat, from, to, prop, ...more,
});

const FEET_DOWN = both([100, 0]); // lying on a bench
const HANGING = both([0, 0]);
const TO_CHEST: Limb = [14, -132];
const press = (hold: Move["hold"], legs: Pick<Pose, "legs" | "thigh"> = { legs: STAND }, line?: Move["line"]) => move("front", 3,
  { torso: 180, arms: mirrored([64, 172]), ...legs },
  { torso: 180, arms: mirrored([152, 178]), ...legs }, legs.thigh ? "stool" : undefined, { hold, line });
const benchPress = (hold: Move["hold"], bench = true) => move("side", 3,
  { torso: LIE, arms: both([58, 180]), legs: bench ? FEET_DOWN : both(KNEES_UP) },
  { torso: LIE, arms: both([176, 180]), legs: bench ? FEET_DOWN : both(KNEES_UP) }, bench ? "bench" : undefined, { hold });
const curl = (hold: Move["hold"], line?: Move["line"]) => move("side", 2.8,
  { torso: 180, arms: both([4, 16]), legs: both([4, -4]) },
  { torso: 180, arms: both([8, 146]), legs: both([4, -4]) }, undefined, { hold, line });
const pullDown = (hold: Move["hold"], legs: Pick<Pose, "legs" | "thigh">, line?: Move["line"]) => move("front", 3,
  { torso: 180, arms: mirrored([146, 160]), ...legs },
  { torso: 180, arms: mirrored([52, 150]), ...legs }, legs.thigh ? "stool" : undefined, { hold, line });
const seatedRow = (line: Move["line"]) => move("side", 2.8,
  { torso: 172, arms: both([72, 88]), legs: both([92, 88]) },
  { torso: 184, arms: both([-34, 92]), legs: both([92, 88]) }, undefined, { line });

/** Standing ready, with both fists up. */
const guard = move("front", 1.8,
  { torso: 175, arms: [[-48, 74], [50, 152]], legs: [[-42, -10], [36, 16]] },
  { torso: 174, arms: [[-42, 82], [45, 157]], legs: [[-47, -4], [41, 11]] },
);
const march = (lift: number, beat: number) => move("side", beat,
  { torso: 178, arms: [[-35, 40], [35, 110]], legs: [[lift, lift - 85], [-4, -8]] },
  { torso: 178, arms: [[35, 110], [-35, 40]], legs: [[-4, -8], [lift, lift - 85]] },
);

const MOVES: Record<string, Move> = {
  "Wall push-ups": move("side", 3,
    { torso: 168, arms: both([82, 88]), legs: both([-12, -12]) },
    { torso: 155, arms: both([42, 128]), legs: both([-25, -25]) }, "wall"),
  "Glute bridges": move("side", 3.4,
    { torso: LIE, arms: both([90, 90]), legs: both(KNEES_UP) },
    { torso: 294, arms: both([72, 72]), legs: both([100, 42]) }),
  "Chair squats": move("side", 3.4,
    { torso: 180, arms: both([30, 60]), legs: both([6, -4]) },
    { torso: 158, arms: both([80, 92]), legs: both([82, -12]) }, "stool"),
  "Heel slides": move("side", 4,
    { torso: LIE, arms: both([90, 90]), legs: [KNEES_UP, KNEES_UP] },
    { torso: LIE, arms: both([90, 90]), legs: [KNEES_UP, [92, 88]] }),
  "Side-lying leg lifts": move("side", 3,
    { torso: LIE, arms: [[230, 300], [80, 60]], legs: both([90, 90]) },
    { torso: LIE, arms: [[230, 300], [80, 60]], legs: [[90, 90], [128, 128]] }),
  "Push-ups": move("side", 2.8,
    { torso: 112, arms: both([0, 0]), legs: both([-68, -68]) },
    { torso: 98, arms: both([-72, 52]), legs: both([-82, -82]) }),
  "Squats": move("front", 3,
    { torso: 180, arms: mirrored([40, 120]), legs: mirrored([18, 18]) },
    { torso: 180, arms: mirrored([62, 150]), legs: mirrored([60, -14]) }),
  "Forearm plank": move("side", 4,
    { torso: 101, arms: both([0, 90]), legs: both([-79, -79]) },
    { torso: 103, arms: both([0, 90]), legs: both([-77, -77]) }),
  "Single-leg bridges": move("side", 3.4,
    { torso: LIE, arms: both([90, 90]), legs: [KNEES_UP, [112, 112]] },
    { torso: 294, arms: both([72, 72]), legs: [[100, 42], [104, 104]] }),
  "Reverse lunges": move("side", 3.2,
    { torso: 180, arms: both([20, 70]), legs: [[2, 0], [-2, -4]] },
    { torso: 178, arms: both([30, 100]), legs: [[-14, -76], [76, -4]] }),
  "Seated punches": move("side", 1.1,
    { torso: 180, arms: [[84, 92], [-30, 110]], legs: SIT_SIDE },
    { torso: 178, arms: [[-30, 110], [84, 92]], legs: SIT_SIDE }, "stool"),
  "Seated arm circles": move("front", 2.4,
    { torso: 180, arms: mirrored([50, 50]), ...SIT_FACING },
    { torso: 180, arms: mirrored([120, 150]), ...SIT_FACING }, "stool"),
  "Seated marches": move("side", 1.6,
    { torso: 180, arms: [[-25, 50], [30, 100]], legs: [[112, 10], [86, 0]] },
    { torso: 180, arms: [[30, 100], [-25, 50]], legs: [[86, 0], [112, 10]] }, "stool"),
  "Seated side reaches": move("front", 2.2,
    { torso: 172, arms: [[-30, -20], [110, 118]], ...SIT_FACING },
    { torso: 188, arms: [[-110, -118], [30, 20]], ...SIT_FACING }, "stool"),
  "March on the spot": march(78, 1.3),
  "Side steps": move("front", 1.6,
    { torso: 178, arms: mirrored([30, 100]), legs: mirrored([5, 3]) },
    { torso: 182, arms: mirrored([60, 130]), legs: mirrored([24, 22]) }),
  "Jumping jacks": move("front", 1.1,
    { torso: 180, arms: mirrored([14, 8]), legs: mirrored([4, 3]) },
    { torso: 180, arms: mirrored([116, 150]), legs: mirrored([28, 26]) }),
  "High knees": march(98, 0.8),
  "Fast feet": march(38, 0.5),
  "Seated side bends": move("front", 4,
    { torso: 160, arms: [[-160, -140], [30, 0]], ...SIT_FACING },
    { torso: 200, arms: [[-30, 0], [160, 140]], ...SIT_FACING }, "stool"),
  "Chest opener": move("side", 4,
    { torso: 180, arms: both([-18, -18]), legs: both([2, -2]) },
    { torso: 188, arms: both([-46, -40]), legs: both([2, -2]) }),
  "Lying leg stretch": move("side", 4.4,
    { torso: LIE, arms: both([140, 110]), legs: [[92, 88], [150, 120]] },
    { torso: LIE, arms: both([148, 116]), legs: [[92, 88], [172, 172]] }),
  "Seated twists": move("front", 4,
    { torso: 176, arms: [[-70, 60], [30, -80]], ...SIT_FACING },
    { torso: 184, arms: [[-30, 80], [70, -60]], ...SIT_FACING }, "stool"),
  "Calf stretch": move("side", 4,
    { torso: 166, arms: both([82, 92]), legs: [[-28, -28], [34, -10]] },
    { torso: 160, arms: both([74, 100]), legs: [[-31, -31], [42, -16]] }, "wall"),
  "Lying hip stretch": move("side", 4,
    { torso: LIE, arms: both([110, 100]), legs: [KNEES_UP, [128, 200]] },
    { torso: LIE, arms: both([120, 110]), legs: [[148, 60], [140, 212]] }),
  "Slow belly breathing": move("front", 10,
    { torso: 180, arms: mirrored([30, -50]), ...SIT_FACING },
    { torso: 180, arms: mirrored([37, -46]), ...SIT_FACING }, "stool"),
  "Shoulder rolls": move("front", 2.4,
    { torso: 180, arms: mirrored([14, 4]), legs: STAND },
    { torso: 180, arms: mirrored([38, -14]), legs: STAND }),
  "Easy breathing": move("front", 8,
    { torso: 180, arms: mirrored([18, 8]), legs: STAND },
    { torso: 180, arms: mirrored([96, 128]), legs: STAND }),
  "Gentle side reach": move("front", 4,
    { torso: 164, arms: [[-160, -140], [20, 6]], legs: mirrored([13, 11]) },
    { torso: 196, arms: [[-20, -6], [160, 140]], legs: mirrored([13, 11]) }),
  "Slow it down": move("front", 8,
    { torso: 180, arms: mirrored([22, -30]), ...SIT_FACING },
    { torso: 180, arms: mirrored([27, -27]), ...SIT_FACING }, "stool"),
  "Goblet squats": move("front", 3.2,
    { torso: 180, arms: mirrored(TO_CHEST), legs: mirrored([18, 18]) },
    { torso: 180, arms: mirrored(TO_CHEST), legs: mirrored([60, -14]) }, undefined, { hold: "one" }),
  "Barbell squats": move("side", 3.4,
    { torso: 180, arms: both([-46, 178]), legs: both([6, -4]) },
    { torso: 150, arms: both([-78, 160]), legs: both([84, -20]) }, undefined, { hold: "barbell" }),
  "Leg press": move("side", 3.2,
    { torso: 212, arms: both([10, 40]), legs: both([150, 50]) },
    { torso: 212, arms: both([10, 40]), legs: both([112, 98]) }, "sled"),
  "Band squats": move("front", 3,
    { torso: 180, arms: mirrored([24, 168]), legs: mirrored([18, 18]) },
    { torso: 180, arms: mirrored([30, 168]), legs: mirrored([60, -14]) }, undefined, { line: "feet" }),
  "Leg extensions": move("side", 2.8,
    { torso: 186, arms: both([-8, 14]), legs: both([88, -6]) },
    { torso: 186, arms: both([-8, 14]), legs: both([88, 80]) }, "stool"),
  "Romanian deadlifts": move("side", 3.4,
    { torso: 180, arms: both([8, 6]), legs: both([4, -4]) },
    { torso: 112, arms: HANGING, legs: both([-8, -14]) }, undefined, { hold: "dumbbells" }),
  "Barbell deadlifts": move("side", 3.4,
    { torso: 122, arms: HANGING, legs: both([46, -30]) },
    { torso: 180, arms: both([10, 8]), legs: both([4, -4]) }, undefined, { hold: "barbell" }),
  "Walking lunges": move("side", 3,
    { torso: 180, arms: HANGING, legs: [[2, 0], [-2, -4]] },
    { torso: 178, arms: HANGING, legs: [[-14, -76], [76, -4]] }, undefined, { hold: "dumbbells" }),
  "Hip thrusts": move("side", 3.2,
    { torso: LIE, arms: both([80, 100]), legs: both(KNEES_UP) },
    { torso: 294, arms: both([66, 92]), legs: both([100, 42]) }, undefined, { hold: "hips" }),
  "Band side walks": move("front", 1.8,
    { torso: 178, arms: mirrored([30, 100]), legs: mirrored([14, 6]) },
    { torso: 182, arms: mirrored([40, 110]), legs: mirrored([32, 18]) }),
  "Leg curls": move("side", 2.8,
    { torso: 90, arms: both([40, 60]), legs: both([-90, -92]) },
    { torso: 90, arms: both([40, 60]), legs: both([-90, -190]) }, "bench"),
  "Standing calf raises": move("side", 2.4,
    { torso: 180, arms: both([4, 10]), legs: both([2, -2]) },
    { torso: 180, arms: both([4, 10]), legs: both([1, -1]), rise: 13 }, undefined, { hold: "dumbbells" }),
  "Dumbbell bench press": benchPress("dumbbells"),
  "Barbell bench press": benchPress("barbell"),
  "Machine chest press": move("side", 2.8,
    { torso: 184, arms: both([-24, 96]), legs: SIT_SIDE },
    { torso: 184, arms: both([84, 90]), legs: SIT_SIDE }, "stool", { line: "front" }),
  "Dumbbell floor press": benchPress("dumbbells", false),
  "Cable flys": move("front", 3,
    { torso: 180, arms: mirrored([82, 104]), legs: mirrored([12, 8]) },
    { torso: 180, arms: mirrored([46, -62]), legs: mirrored([12, 8]) }, undefined, { line: "sides" }),
  "Dumbbell shoulder press": press("dumbbells", SIT_FACING),
  "Overhead press": press("barbell"),
  "Machine shoulder press": press("pole", SIT_FACING),
  "Band shoulder press": press(undefined, { legs: STAND }, "feet"),
  "Lateral raises": move("front", 2.8,
    { torso: 180, arms: mirrored([12, 8]), legs: STAND },
    { torso: 180, arms: mirrored([86, 82]), legs: STAND }, undefined, { hold: "dumbbells" }),
  "Band pull-aparts": move("front", 2.6,
    { torso: 180, arms: mirrored([62, -20]), legs: STAND },
    { torso: 180, arms: mirrored([84, 92]), legs: STAND }, undefined, { hold: "band" }),
  "Triceps pushdowns": move("side", 2.6,
    { torso: 176, arms: both([-6, 116]), legs: both([4, -4]) },
    { torso: 174, arms: both([-4, 8]), legs: both([4, -4]) }, undefined, { line: "up" }),
  "Overhead triceps extensions": move("side", 3,
    { torso: 180, arms: both([160, 276]), legs: both([4, -4]) },
    { torso: 180, arms: both([168, 182]), legs: both([4, -4]) }, undefined, { hold: "one" }),
  "Bench dips": move("side", 2.8,
    { torso: 180, arms: both([-10, -4]), legs: both([48, 44]) },
    { torso: 180, arms: both([-72, 22]), legs: both([66, 50]) }, "stool"),
  "Lat pulldowns": pullDown("pole", SIT_FACING, "up"),
  "Pull-ups": move("front", 3.4,
    { torso: 180, arms: mirrored([146, 172]), legs: mirrored([7, -4]) },
    { torso: 180, arms: mirrored([66, 168]), legs: mirrored([10, -10]) }, "rig"),
  "Band pulldowns": pullDown("band", { legs: STAND }),
  "One-arm dumbbell rows": move("side", 2.8,
    { torso: 108, arms: [[14, 24], [0, 0]], legs: [[26, -4], [-18, -24]] },
    { torso: 108, arms: [[14, 24], [-88, 4]], legs: [[26, -4], [-18, -24]] }, undefined, { hold: "near" }),
  "Barbell rows": move("side", 2.8,
    { torso: 118, arms: HANGING, legs: both([18, -18]) },
    { torso: 120, arms: both([-78, 12]), legs: both([18, -18]) }, undefined, { hold: "barbell" }),
  "Seated cable rows": seatedRow("front"),
  "Band rows": seatedRow("feet"),
  "Back extensions": move("side", 3.4,
    { torso: 92, arms: both([60, 170]), legs: both([-90, -90]) },
    { torso: 112, arms: both([78, 190]), legs: both([-88, -90]) }),
  "Face pulls": move("side", 2.6,
    { torso: 182, arms: both([92, 96]), legs: both([8, -8]) },
    { torso: 186, arms: both([70, 158]), legs: both([8, -8]) }, undefined, { line: "front" }),
  "Reverse flys": move("side", 2.8,
    { torso: 112, arms: HANGING, legs: both([18, -18]) },
    { torso: 112, arms: both([-74, -66]), legs: both([18, -18]) }, undefined, { hold: "dumbbells" }),
  "Dumbbell curls": curl("dumbbells"),
  "Cable curls": curl("pole", "front"),
  "Band curls": curl(undefined, "feet"),
  "Dead bugs": move("side", 3.4,
    { torso: LIE, arms: both([180, 180]), legs: both([178, 90]) },
    { torso: LIE, arms: [[180, 180], [250, 256]], legs: [[112, 100], [178, 90]] }),
};

export const moveFor = (exercise?: string): Move => (exercise && MOVES[exercise]) || guard;
export const EXERCISES_WITH_MOVES = Object.keys(MOVES);

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const mixLimbs = (a: [Limb, Limb], b: [Limb, Limb], t: number) =>
  a.map((limb, i) => limb.map((angle, j) => mix(angle, b[i][j], t))) as [Limb, Limb];

/** The pose at a moment between the two, where 0 is `from` and 1 is `to`. */
export function between({ from, to }: Move, t: number): Pose {
  return {
    torso: mix(from.torso, to.torso, t),
    arms: mixLimbs(from.arms, to.arms, t),
    legs: mixLimbs(from.legs, to.legs, t),
    thigh: from.thigh,
    rise: mix(from.rise ?? 0, to.rise ?? 0, t),
  };
}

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
};
export type Move = {
  view: "front" | "side";
  from: Pose;
  to: Pose;
  /** Seconds for one full there and back. */
  beat: number;
  prop?: "wall" | "stool";
};

const both = (limb: Limb): [Limb, Limb] => [limb, limb];
const mirrored = ([upper, lower]: Limb): [Limb, Limb] => [[-upper, -lower], [upper, lower]];

const STAND = mirrored([7, 3]);
const SIT_FACING = { legs: mirrored([24, 4]), thigh: 0.42 };
const SIT_SIDE = both([88, 0]);
const LIE = 270;
const KNEES_UP: Limb = [135, 45];

const move = (view: Move["view"], beat: number, from: Pose, to: Pose, prop?: Move["prop"]): Move => ({
  view, beat, from, to, prop,
});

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
  };
}

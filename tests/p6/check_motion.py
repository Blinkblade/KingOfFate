"""Regression checks for Archer's animation timing. Run from the repository root."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from kofassets import air, sff

BASE = ROOT / "game/chars/archer/archer"
ACTIONS = air.Air.load(str(BASE.with_suffix(".air")))
SPRITES = sff.Sff.load(str(BASE.with_suffix(".sff")))
ZSS = re.sub(r"#.*", "", BASE.with_suffix(".zss").read_text("utf8"))
PARTS = re.split(r"(?mi)^\[statedef\s+(-?\d+)[;\]]", ZSS)
STATES = dict(zip(map(int, PARTS[1::2]), PARTS[2::2]))


class MotionTests(unittest.TestCase):
    def test_projectile_animation_keeps_collision(self):
        projectiles = {int(n) for n in re.findall(r"\bprojanim:\s*(\d+)", ZSS)}
        self.assertIn(3006, projectiles)
        projectiles.remove(3006)  # Impact phase tested separately below.
        self.assertEqual(projectiles, {1005, 1155, 1205, 2700, 3005, *range(3105, 3115)})
        for action in projectiles:
            with self.subTest(action=action):
                frames = ACTIONS.action(action).elements
                if action >= 3105:
                    self.assertEqual([(f.group, f.image, f.time) for f in frames],
                                     [(3120, action - 3105, 4)])
                else:
                    self.assertEqual(len({(f.group, f.image) for f in frames}), 3)
                for name in ("clsn1", "clsn2"):
                    boxes = [getattr(f, name) for f in frames]
                    self.assertTrue(all(boxes))
                    self.assertEqual(len({tuple(tuple(b.to_list()) for b in rects)
                                          for rects in boxes}), 1)
                for f in frames:
                    self.assertEqual(SPRITES.sprite(f.group, f.image).format, 12)

    def test_spiral_release_and_blast(self):
        state = STATES[3000]
        self.assertEqual(state.count("projectile{"), 1)
        self.assertIn("projhits: 3;", state)
        self.assertIn("if animElem = 15 && var(10) = 0", state)
        frames = ACTIONS.action(3000).elements
        self.assertEqual(sum(f.time for f in frames[:14]), 24)
        self.assertEqual(frames[14].image, 12)
        self.assertEqual(sum(f.time for f in frames), 40)
        blast = ACTIONS.action(3006).elements
        self.assertEqual([(f.image,f.time) for f in blast if f.clsn1], [(2,1),(6,1)])
        self.assertFalse(any(f.clsn1 for f in ACTIONS.action(3007).elements))
        for f in blast:
            self.assertEqual(SPRITES.sprite(f.group, f.image).format, 12)
            for rect in f.clsn1:
                self.assertEqual(rect.left+rect.right, 2*f.x)

    def test_draw_to_flight_alignment(self):
        # Measure the outermost opaque point beyond the bow, in sprite pixels.
        def point(group, number):
            sp = SPRITES.sprite(group, number)
            if group == 3000:  # Blade outline in the indexed body palette.
                alpha = [v in (52, 53, 76) for v in SPRITES._resolve_pixels(sp)[1]]
            else:
                alpha = SPRITES.rgba(sp)[0][3::4]
            return max((i % sp.width - sp.axis_x, i // sp.width - sp.axis_y)
                       for i, a in enumerate(alpha) if a)

        tips = [point(3000, n) for n in range(5, 12)]
        self.assertEqual([x for x, y in tips], [157, 163, 170, 179, 197, 218, 241])
        self.assertEqual([y for x,y in tips], [-179] * 7)
        self.assertIn("velocity: 11.1667, 0;", STATES[3000])
        self.assertEqual(STATES[3000].count("pos: 54, -86;"), 2)
        release_y = round(tips[-1][1] * .48)
        release_x = round((tips[-1][0] - point(3005, 0)[0]) * .48)
        self.assertIn(f"offset: {release_x}, {release_y};", STATES[3000])
        self.assertIn(f"pos: 54, {release_y};", STATES[3000])
        for frame in ACTIONS.action(3005).elements:
            self.assertEqual(point(frame.group, frame.image), (frame.clsn1[0].right, 0))

    def test_level_draw_hand_motion(self):
        # Check the hands independently of the blade. Its front edge can
        # stay level even if the old raised-arm pose slips back in.
        hands = []
        for n in range(5, 12):
            sp = SPRITES.sprite(3000, n)
            skin = [(i % sp.width - sp.axis_x, i // sp.width - sp.axis_y)
                    for i, c in enumerate(SPRITES._resolve_pixels(sp)[1])
                    if c in (14, 15, 16, 17)]
            pair = []
            for left, right, height in [(-44, 43, -179), (72, 145, -167)]:
                points = [(x,y) for x,y in skin if left <= x <= right and -189 <= y <= -148]
                self.assertGreater(len(points), 70, n)
                xs, ys = zip(*points)
                self.assertAlmostEqual(sum(ys)/len(ys), height, delta=2)
                pair.append(min(xs))
            hands.append(pair)
        for (rear, front), (next_rear, next_front) in zip(hands, hands[1:]):
            self.assertLess(next_rear, rear)
            self.assertGreaterEqual(next_front, front)
        self.assertGreaterEqual(hands[-1][1] - hands[0][1], 17)
        self.assertGreaterEqual(hands[0][0] - hands[-1][0], 49)

    def test_lower_draw_keeps_standing_pose(self):
        # Compare the soles with the standing recovery pose in AIR coordinates.
        def soles(n):
            sp = SPRITES.sprite(3000, n)
            raw = SPRITES._resolve_pixels(sp)[1]
            return {(i % sp.width-sp.axis_x, i // sp.width-sp.axis_y)
                    for i,c in enumerate(raw) if c and i // sp.width >= sp.axis_y-10}

        standing = soles(14)
        self.assertTrue(standing)
        frames = ACTIONS.action(3000).elements
        for f in frames[5:-1]:
            self.assertEqual((f.x, f.y), (0, 0))
            self.assertEqual(soles(f.image), standing, f.image)
            self.assertEqual([b.to_list() for b in f.clsn2],
                             [b.to_list() for b in frames[0].clsn2])
        # The charge must not follow the removed overhead motion.
        for group, ticks in [(7300,12),(7301,8)]:
            self.assertIn(f"anim: {group};", STATES[3000])
            glow = ACTIONS.action(group).elements
            self.assertEqual(sum(f.time for f in glow), ticks)
            for f in glow:
                self.assertEqual(f.y, 0)
                self.assertFalse(f.clsn1 or f.clsn2)
                self.assertEqual(SPRITES.sprite(f.group, f.image).format, 12)

    def test_draw_recoil(self):
        frames = ACTIONS.action(3000).elements
        self.assertIn("if animElem = 9 {", STATES[3000])
        self.assertEqual(sum(f.time for f in frames[:8]), 12)
        self.assertEqual([(f.image, f.time) for f in frames[12:14]], [(11, 3), (21, 2)])
        self.assertEqual([(f.image, f.time) for f in frames[14:19]],
                         [(12, 1), (17, 1), (18, 2), (19, 2), (13, 2)])
        self.assertEqual([f.image for f in frames[19:]], [14, 22, 15, 16])

        def edge(n, top, bottom, inks):
            sp = SPRITES.sprite(3000, n)
            raw = SPRITES._resolve_pixels(sp)[1]
            return min(i % sp.width - sp.axis_x for i, v in enumerate(raw)
                       if v in inks and top <= i // sp.width - sp.axis_y <= bottom)

        # No one-tick arm extension. Track the wrist, not the hem.
        skin = {14, 15, 16, 17}
        wrist = [edge(n, -206, -148, skin) for n in (11, 21, 12, 17, 18, 19, 13)]
        self.assertTrue(all(abs(a-b) <= 14 for a, b in zip(wrist, wrist[1:])), wrist)
        self.assertTrue(-65 <= min(wrist) <= -50, wrist)
        self.assertLess(edge(14, -170, -145, skin), -38)
        self.assertLess(edge(22, -147, -123, skin), -32)
        self.assertLess(edge(15, -130, -100, skin), -32)
        # Head settles into aim. Cloth continues after the hand has stopped.
        def crown(n):
            sp = SPRITES.sprite(3000, n)
            return SPRITES._resolve_pixels(sp)[1].index(34) // sp.width - sp.axis_y
        self.assertIn(crown(11) - crown(5), range(14, 20))
        self.assertEqual(crown(11), crown(12))
        coat = [edge(n, -125, -40, {8, 9, 10, 11}) for n in (11, 21, 12, 18, 19)]
        self.assertTrue(all(a > b for a, b in zip(coat, coat[1:])), coat)

    def test_nock_and_string(self):
        # Extrapolate from the visible lower strand, independent of pose data.
        # Full draw must meet the palm instead of running through the torso.
        for n in (11, 21, 12):
            sp = SPRITES.sprite(3000, n)
            raw = SPRITES._resolve_pixels(sp)[1]
            def strand(y):
                row = (y + sp.axis_y)*sp.width
                return next(x for x in range(-38, 45)
                            if raw[row + sp.axis_x + x] == 13)
            a, b = strand(-95), strand(-55)
            self.assertAlmostEqual(a - (b-a)*84/40, -33, delta=3)
            self.assertTrue(all(abs(strand(y+1)-strand(y)) <= 1 for y in range(-103, -40)))

    def test_solid_spiral_blade(self):
        # Compare the actual indexed pose to each RGBA projectile. The only
        # permitted colour change on the blade is the travelling reflection.
        for n in (11, 21, 12):
            pose = SPRITES.sprite(3000, n)
            held = SPRITES.rgba(pose)[0]
            for frame in ACTIONS.action(3005).elements:
                sp = SPRITES.sprite(frame.group, frame.image)
                flight = SPRITES.rgba(sp)[0]
                for x in range(12, 242):
                    for y in range(-6, 7):
                        i = 4*((pose.axis_y-179+y)*pose.width + pose.axis_x+x)
                        j = 4*((sp.axis_y+y)*sp.width + sp.axis_x+x-106)
                        pixel = flight[j:j+4]
                        if y == 0:
                            self.assertEqual(pixel[3], 255, f"hole at x={x}")
                        if pixel[3] == 255:
                            self.assertIn(pixel, (held[i:i+4], bytes((236, 231, 210, 255))))

    def test_ubw_layers(self):
        self.assertEqual(STATES[3100].count("projectile{"), 10)
        for i in range(10):
            self.assertEqual(SPRITES.sprite(3105, i).format, 0)
            sprite = SPRITES.sprite(3120, i)
            self.assertGreaterEqual(sprite.height, 160)
            self.assertLessEqual(abs(sprite.height - sprite.axis_y -
                                     ACTIONS.action(3105+i).elements[0].clsn1[0].bottom), 3)
        for i in range(8):
            frames = ACTIONS.action(7320+i).elements
            self.assertEqual({(f.group, f.image) for f in frames}, {(3120, 10+i)})
            self.assertFalse(any(f.clsn1 or f.clsn2 for f in frames))
            self.assertEqual(sum(f.time for f in frames), 33)
            self.assertEqual([f.y for f in frames[:19]], list(range(-648, 1, 36)))
            self.assertTrue(all(f.y == 0 for f in frames[18:]))

    def test_light_follow_through(self):
        # Preserve startup, active ticks and total length while holding the
        # extended pose into recovery without giving it another hitbox.
        for n, start, total, pose, hold in [(230, 8, 20, 5, 3), (400, 6, 21, 4, 5),
                                            (430, 8, 22, 5, 3), (600, 8, 23, 3, 4),
                                            (630, 6, 20, 4, 4)]:
            with self.subTest(state=n):
                ticks = [f for f in ACTIONS.action(n).elements for _ in range(f.time)]
                self.assertEqual(len(ticks), total)
                self.assertEqual([i for i, f in enumerate(ticks) if f.clsn1],
                                 list(range(start, start + 3)))
                end = start + 3
                self.assertEqual([(f.group, f.image) for f in ticks[end-1:end+hold]],
                                 [(n, pose)] * (hold + 1))

    def test_unique_states(self):
        self.assertEqual(len(STATES), len(PARTS[1::2]))

    def test_melee_timing(self):
        for n in [200, 210, 230, 240, 400, 410, 430, 440, 600, 610, 630, 640,
                  250, 251, 252, 253, 260, 261, 262, 263, 264, 266, 267]:
            with self.subTest(state=n):
                self.assertRegex(STATES[n], rf"\banim:\s*{n};")
                frames = ACTIONS.action(n).elements
                first = next(i for i, f in enumerate(frames, 1) if f.clsn1)
                for event in ("explod", "hitDef"):
                    trigger = re.search(
                        rf"if animElem = (\d+) \{{[^{{}}]*\b{event}\{{", STATES[n])
                    self.assertIsNotNone(trigger, event)
                    self.assertEqual(int(trigger[1]), first, event)

    def test_air_heavy_uses_body_sprites(self):
        frames = ACTIONS.action(640).elements
        self.assertTrue(all(SPRITES.sprite(f.group, f.image).height >= 150 for f in frames))
        self.assertEqual([(f.group, f.image) for f in frames if f.clsn1],
                         [(2670, 3), (2670, 4)])
        self.assertEqual([i for i,e in enumerate(f for f in frames for _ in range(f.time))
                          if e.clsn1], [6,7,8,9])

    def test_directional_contact_poses(self):
        for n, group, images, tick, duration in [
            (260, 2600, [4,5], 5, 4), (262, 230, [3,4,5], 12, 4),
            (263, 2670, [3,4], 14, 5), (266, 230, [3,4,5], 5, 4),
        ]:
            with self.subTest(state=n):
                frames = ACTIONS.action(n).elements
                self.assertEqual([(f.group, f.image) for f in frames if f.clsn1],
                                 [(group, i) for i in images])
                ticks = [f for f in frames for _ in range(f.time)]
                self.assertEqual([i for i,f in enumerate(ticks) if f.clsn1],
                                 list(range(tick, tick+duration)))

    def test_low_contacts_and_stance(self):
        for n in [0,11,20,21,400,410,430,440,1000,1150,3000,3100]:
            with self.subTest(state=n):
                low = n in (11,400,410,430,440)
                for frame in ACTIONS.action(n).elements:
                    height = -.48 * min(b.top for b in frame.clsn2)
                    self.assertTrue(65 < height <= 82 if low else 100 < height <= 118)
        for n in [410,430,440]:
            y = int(re.search(r'sparkxy: -?\d+, (-?\d+)', STATES[n])[1])
            for f in ACTIONS.action(n).elements:
                for box in f.clsn1:
                    self.assertTrue(.48*box.top <= y <= .48*box.bottom)

    def test_contact_timing(self):
        for n, start, active, total in [
                (200,4,4,17), (210,10,8,29), (230,8,3,20), (240,8,6,27),
                (400,6,3,21), (410,9,3,27), (430,8,3,22), (440,5,4,19),
                (600,8,3,23), (610,9,3,28), (630,6,3,20), (640,6,4,19),
                (250,4,4,17), (251,10,8,29), (252,8,3,20), (253,8,6,27),
                (260,5,4,20), (261,8,5,29), (262,12,4,18), (263,14,5,29),
                (264,10,5,23), (266,5,4,19), (267,6,5,21),
                (1100,9,3,32), (1300,12,3,29), (1400,12,3,29)]:
            with self.subTest(state=n):
                frames = ACTIONS.action(n).elements
                ticks = [bool(f.clsn1) for f in frames for _ in range(f.time)]
                self.assertEqual(ticks, [False]*start + [True]*active + [False]*(total-start-active))
                trigger = re.search(r"if animElem = (\d+) \{[^{}]*hitDef\{",STATES[n])
                self.assertEqual(sum(f.time for f in frames[:int(trigger[1])-1]),start)

    def test_arrows_follow_diagonal(self):
        for n, slope in [(1155,3/7), (2700,1)]:
            for frame in ACTIONS.action(n).elements:
                for strips in (frame.clsn1,frame.clsn2):
                    self.assertEqual(len(strips),4)
                    for a,b in zip(strips,strips[1:]):
                        self.assertEqual(a.right,b.left)
                    for b in strips:
                        for x in (b.left,b.right):
                            self.assertTrue(b.top <= slope*x <= b.bottom)
        for n in (1150,1200):
            self.assertFalse(any(f.clsn1 for f in ACTIONS.action(n).elements))

    def test_bow_release(self):
        for n, tick in [(265, 22), (1000, 3), (1150, 10)]:
            with self.subTest(state=n):
                frames = ACTIONS.action(n).elements
                trigger = re.search(r"if animElem = (\d+)[^{]*\{[^{}]*projectile\{", STATES[n])
                index = int(trigger[1]) - 1
                self.assertEqual(sum(f.time for f in frames[:index]), tick)
                self.assertEqual(frames[index].image, 9)
        self.assertNotIn("angledraw", STATES[265].lower())
        draw = [f for f in ACTIONS.action(265).elements if f.group == 2690]
        self.assertEqual([f.image for f in draw], list(range(3, 12)))
        for frame in draw:
            sprite = SPRITES.sprite(frame.group, frame.image)
            self.assertEqual((sprite.format, sprite.pal_index), (0, 0))
            self.assertLess(sprite.height, sprite.axis_y, "boots must clear the AIR axis")

    def test_dodge_window(self):
        for n in (110, 115, 117):
            frames = ACTIONS.action(n).elements
            self.assertEqual([bool(f.clsn2) for f in frames for _ in range(f.time)],
                             [False] * 12 + [True] * 8, n)


if __name__ == "__main__":
    unittest.main()

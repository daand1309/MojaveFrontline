"""The committed game scripts match the generator and their blocks are balanced."""
import json
import sys
import re
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gen_runtime as g  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from obscript import Game  # noqa: E402


class TestGeneratedScripts(unittest.TestCase):
    def test_generator_check_finds_missing_stale_and_unexpected_files(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            mismatches = g.generated_file_mismatches(output)
            self.assertIn("missing: " + next(iter(g.SCRIPTS)), mismatches)
            path, build = next(iter(g.SCRIPTS.items()))
            target = output / path
            target.parent.mkdir(parents=True)
            target.write_text(build())
            self.assertNotIn("stale: " + path, g.generated_file_mismatches(output))
            target.write_text(target.read_text() + "\n# stale\n")
            self.assertIn("stale: " + path, g.generated_file_mismatches(output))
            extra = output / "unexpected.txt"
            extra.write_text("extra")
            self.assertIn("unexpected: unexpected.txt", g.generated_file_mismatches(output))

    def test_in_sync_and_balanced(self) -> None:
        self.assertEqual(g.generated_file_mismatches(), [])
        for name, build in g.SCRIPTS.items():
            text = (g.OUT / name).read_text()
            self.assertEqual(text, build(), f"{name}: run tools/gen_runtime.py")
            words = [line.split()[0] for line in text.splitlines() if line.strip()]
            self.assertEqual(words.count("if"), words.count("endif"), name)
            # a parenthesised block is capped at 512 characters in game: no inline functions
            self.assertNotIn("(begin", text, name)
            self.assertLess(max(map(len, text.splitlines())), 500, name)
            if "user_defined_functions" in name:
                self.assertEqual((words.count("begin"), words.count("end")), (1, 1), name)
                # compiled scripts are capped at 16 KB; 24 KB of source stays well below that
                self.assertLess(len(text), 24000, name)

    def test_ncr_fights_only_by_order(self) -> None:
        for slots in g.chunks():
            self.assertNotIn("set iAtk to 1\n", g.tick_chunk(slots))

    def test_a_dead_officer_stalls_the_order(self) -> None:
        for k, (faction, colonel, units) in enumerate(g.COMMANDS):
            text = g.decide(k) + g.pass_down(k)
            for name in (colonel, *(captain for captain, _ in units)):
                if g.officer_form(name):
                    self.assertIn(g.officer_form(name), text, name)     # every link with a real person is watched
            self.assertIn(f"set fT to fT + {g.STALL}", text)

    def test_officers_stand_where_the_ncr_does(self) -> None:
        held = {r["name"] for r in g.REGIONS if r["owner"] == g.NCR}
        self.assertFalse([(n, p) for n, p in g.NEW_OFFICERS if p not in held])

    def test_no_variable_is_named_like_a_command(self) -> None:
        reserved = (g.ROOT / "research/nvse/reserved_names.txt").read_text().lower().split()
        self.assertIn("fsin", reserved)
        for name, build in g.SCRIPTS.items():
            for line in build().splitlines():
                p = line.split()
                if len(p) == 2 and p[0] in ("float", "int", "ref", "string_var"):
                    self.assertNotIn(p[1].lower(), reserved, name)

    def test_nobody_spawns_at_a_marker_height(self) -> None:
        posts = {post for _, post in g.NEW_OFFICERS}
        ground = {r["name"]: r["ground"] for r in g.REGIONS}
        self.assertTrue(all(ground[p][2] != 0 for p in posts))

    def test_road_blocks_leave_a_way_through(self) -> None:
        import forts
        rows = g.FORTS[forts.SITE]
        for name, x, y, _, axis, _ in forts.GATES:
            along, across = (0, 1) if axis == "x" else (1, 0)
            near = [r for r in rows if abs(r[1 + along] - (x, y)[along]) < 250
                    and abs(r[1 + across] - (x, y)[across]) < 900]
            self.assertTrue(near, name)
            self.assertFalse([r for r in near if abs(r[1 + across] - (x, y)[across]) < 80], name)

    def test_ranks_match_the_commands(self) -> None:
        from army_group import companies
        line = [c for c in companies() if c[0].endswith("Company")]
        self.assertEqual(len(line), 11)
        for unit, captain, colonel, _ in line:
            self.assertTrue(captain and captain.startswith("Captain "), unit)
            self.assertTrue(colonel.startswith("Colonel ") and colonel in g.OFFICERS, unit)
        # the officers who pass orders in the game are the ones the army list posts
        for (_, _, _, captain, places), (_, officer, _, spots) in zip(g.UNITS, line):
            self.assertEqual(officer, captain)
            self.assertEqual([g.REGIONS[i]["name"] for i in places], spots)

    def test_everyone_stationed_can_be_sent_back(self) -> None:
        built = sum(g.recall(n).count("MoveTo") for n in range(len(g.RECALL_PARTS)))
        self.assertEqual(built, len(g.POSTS) + 15)

    def test_sergeants_lead_the_patrols(self) -> None:
        for team in g.PATROLS.values():
            self.assertTrue(team[0].startswith("Sergeant ") and len(team) == 3, team)
        self.assertEqual(g.patrol().count("rNpc.SetLinkedReference"), 6)

    def test_companies_have_soldiers_and_walking_lieutenants(self) -> None:
        for site, ring in g.GARRISON["rings"].items():
            men = [r for r in g.GARRISON["props"][site] if r[0].startswith(g.PLUGIN)]
            self.assertGreaterEqual(len(men), 2 * len(ring["who"]), site)
        walked = sum(g.rings(n).count("rNpc.SetLinkedReference") for n in range(len(g.RING_PARTS)))
        self.assertEqual(walked, sum(len(r["who"]) for r in g.GARRISON["rings"].values()))
        self.assertEqual(g.POSTS["Captain Conley"][-1], "1437B9")      # indoors at Mojave Outpost

    def test_every_fortification_is_built(self) -> None:
        built = sum(g.forts(n).count("PlaceAtMe") for n in range(len(g.FORT_PARTS)))
        self.assertEqual(built, sum(map(len, g.FORTS.values())))

    def test_stationed_people_exist(self) -> None:
        self.assertTrue(set(g.POSTS) <= {name for name, _ in g.NEW_OFFICERS})
        self.assertIn("Captain Jinx", g.POSTS)

    def test_platoon_has_three_squads_of_five(self) -> None:
        men = [r[0] for r in g.FORTS["188 Trading Post"] if r[0].startswith(g.PLUGIN)]
        self.assertEqual(len(set(men)), 15)     # everyone has their own record, so their own name

    def test_checkpoints_marked(self) -> None:
        self.assertEqual(len([r for r in g.REGIONS if r["cp"]]), 8)

    def test_places_are_connected_and_first_slots_unchanged(self) -> None:
        self.assertEqual(g.REGIONS[0]["name"], "Primm")
        self.assertEqual(g.REGIONS[9]["name"], "Hoover Dam")
        self.assertEqual(len({r["marker"] for r in g.REGIONS}), len(g.REGIONS))
        seen, todo = {0}, [0]
        while todo:
            for n in set(g.REGIONS[todo.pop()]["near"]) - seen:
                seen.add(n)
                todo.append(n)
        self.assertEqual(len(seen), len(g.REGIONS))

    def test_hqs_and_quest_homes_are_protected(self) -> None:
        for n, slots in enumerate(g.chunks()):
            text = g.tick_chunk(slots)
            for i in slots:
                place = g.REGIONS[i]
                attacked = f'"_MF_O{i}" iAtk' in text
                hq = place["hq"]
                gate = place["name"] == g.RESOURCES[g.NCR]["gate"]              # no gang takes the gate
                self.assertEqual(attacked, not gate and (hq in g.ATTACKERS or not (hq or place["owner"] in g.SAFE)),
                                 place["name"])
        # every faction that can lose ground has a home that holds while any of its leaders lives
        self.assertTrue(set(g.ATTACKERS) <= {r["hq"] for r in g.REGIONS})
        self.assertTrue(set(g.ATTACKERS) <= set(g.LEADERS))



class TestTheWarAsTheScriptsPlayIt(unittest.TestCase):
    """Runs the generated scripts themselves (tests/obscript.py)."""

    def test_standstill_takes_nothing(self) -> None:
        war = Game(1, phase=0).play(30)
        self.assertEqual((war.said("is taken"), war.said("to attack")), (0, 0))
        self.assertTrue(war.said("to fortify") + war.said("to defend"))      # colonels' own calls

    def test_orders_travel_down_the_chain(self) -> None:
        war = Game(2).play(30)
        for text in ("General Oliver orders Colonel", "Aurelius of Phoenix acts without waiting", "tells Captain",
                     "sends", "sits on", "botches", "is fortified"):
            self.assertTrue(war.said(text), text)
        self.assertFalse([l for l in war.log if l.startswith("tick 1: Captain") and "sets up" not in l])   # no order yet

    def test_neither_army_runs_away_with_it(self) -> None:
        start = len(Game().held(g.NCR))
        for seed in range(1, 7):
            war = Game(seed).play(60)
            floor = 0.4 if "Mojave Outpost" in war.held(g.NCR) else 0.2        # losing the gate is a disaster
            self.assertTrue(start * floor <= len(war.held(g.NCR)) <= start * 1.2, (seed, len(war.held(g.NCR))))
            self.assertLessEqual(len(war.held(g.LEGION)), g.cap(g.LEGION), seed)
            self.assertIn("The Fort", war.held(g.LEGION))        # Caesar lives
            self.assertTrue(all(war.aux[f"_MF_G{i}"] >= 0 for i in range(len(g.REGIONS))), seed)

    def test_a_dead_officer_is_noticed(self) -> None:
        war = Game(3)
        war.dead = {g.officer_form("Colonel Moore").split('"')[3]}
        war.play(20)
        self.assertTrue(war.said("Colonel Moore is dead"))


class TestSupply(unittest.TestCase):
    """Stores and supply routes, as the generated scripts play them."""

    def at(self, name: str) -> int:
        return g.INDEX[name]

    def test_everyone_starts_supplied(self) -> None:
        war = Game(1, phase=0).play(1)
        self.assertEqual((war.aux["_MF_Cut1"], war.aux["_MF_Cut2"]), (0, 0))

    def test_manpower_waits_for_the_war(self) -> None:
        war = Game(1, phase=0).play(10)
        self.assertGreater(war.aux["_MF_Man1"], g.RESOURCES[1]["manpower"] - 60)     # only garrison top-ups
        self.assertEqual(war.aux["_MF_Wait1"] + war.aux["_MF_Pool1"], 0)

    def test_the_outpost_is_the_only_way_in(self) -> None:
        war = Game(1)
        war.aux[f"_MF_O{self.at('Mojave Outpost')}"] = 2
        war.aux["_MF_Sup1"] = 0
        war.tick = 3
        war.play(0)
        war.step()
        self.assertTrue(war.said("Mojave Outpost is lost, nothing gets in"))
        self.assertGreaterEqual(war.aux["_MF_Man1"], g.RESOURCES[1]["manpower"])     # nobody comes through
        self.assertEqual(war.aux[f"*_MF_X{self.at('Hoover Dam')}"], 1)              # and the whole army is cut off

    def test_a_cut_road_starves_what_is_behind_it(self) -> None:
        war = Game(1)
        war.aux[f"_MF_O{self.at('HELIOS One')}"] = 2
        war.step()
        cut = {r["name"] for i, r in enumerate(g.REGIONS) if war.aux[f"*_MF_X{i}"] == 1}
        self.assertLessEqual({"188 Trading Post", "Camp McCarran", "Hoover Dam"}, cut)
        self.assertFalse({"Primm", "Camp Searchlight"} & cut)

    def test_nobody_fights_over_nipton_before_the_player_sees_it(self) -> None:
        war = Game(1).play(40)
        i = self.at("Nipton")
        self.assertEqual((war.aux[f"_MF_O{i}"], war.aux[f"_MF_G{i}"]), (0, 0))
        self.assertIn('SetMapMarkerName "[NCR] Nipton"', g.draw_chunk(range(i, i + 1)))
        self.assertIn("player.GetDistance rRuin", g.war_main())

    def test_an_enemy_on_the_long_road_chokes_it_without_closing_it(self) -> None:
        war = Game(1, phase=0)
        war.aux[f"_MF_O{self.at('Novac')}"] = 2
        war.play(1)
        self.assertEqual((war.aux["*_MF_Choke1"], war.aux["_MF_Cut1"]), (1, 0))
        self.assertTrue(war.said("run the gauntlet"))

    def test_stores_stay_in_bounds(self) -> None:
        for seed in range(1, 5):
            war = Game(seed)
            for _ in range(60):
                war.play(1)
                for f in g.CHAIN:
                    self.assertTrue(0 <= war.aux[f"_MF_Sup{f}"] <= g.SUPPLY_CAP, (seed, f, "supplies"))
                    self.assertTrue(g.MORALE_FLOOR <= war.aux[f"_MF_Mor{f}"] <= 100, (seed, f, "morale"))
                    for key in ("Man", "Wait", "Pool"):
                        self.assertGreaterEqual(war.aux[f"_MF_{key}{f}"], 0, (seed, f, key))
                    self.assertLessEqual(war.aux[f"_MF_Wait{f}"], g.WAIT_CAP)

    def test_no_supplies_no_offensive(self) -> None:
        war = Game(2).play(10)
        war.aux["_MF_Sup1"] = 0
        for k, (faction, *_) in enumerate(g.COMMANDS):        # a council held with empty stores
            if faction == g.NCR:
                war.aux[f"_MF_S{k}Act"] = 0
                war.run(f"decide_{k}")
                road_lost = any(war.aux.get(f"*_MF_R{u}L") == 1 for u, unit in enumerate(g.UNITS) if unit[1] == k)
                if not road_lost:                              # winning the road back needs no stores
                    self.assertNotEqual(war.aux[f"_MF_S{k}Act"], 2, k)


class TestLegion(unittest.TestCase):
    """Raids on the road, terror and captives."""

    def test_a_defeat_by_the_legion_hurts_more_and_feeds_it(self) -> None:
        war = Game(1, phase=0).play(1)
        war.aux.update({"*_MF_Lost1": 1, "*_MF_Terror": 1, "*_MF_Burn": 1, "*_MF_Won2": 1})
        before = dict(war.aux)
        war.tick += 1
        war.aux["_MF_Tick"], war.aux["_MF_Day"] = war.tick, war.tick + 9      # no daily ledger in the way
        war.run("cmd_hq")
        self.assertEqual(before["_MF_Mor1"] - war.aux["_MF_Mor1"], 5 + g.TERROR)
        self.assertEqual(before["_MF_Sup1"] - war.aux["_MF_Sup1"], g.BURNED)
        self.assertEqual(war.aux["_MF_Man2"] - before["_MF_Man2"], g.CAPTIVES)

    def test_raids_take_no_ground(self) -> None:
        war = Game(1)
        war.aux["*_MF_Chance"], war.aux["*_MF_P2"] = 100, 42
        before = {i: war.aux[f"_MF_O{i}"] for i in range(len(g.REGIONS))}
        for n in range(len(g.chunks())):
            war.run(f"strike_{n}")
        self.assertTrue(war.said("Legion raiders strike"))
        self.assertEqual(before, {i: war.aux[f"_MF_O{i}"] for i in before})
        self.assertNotIn("set iAtk to 2\n", "".join(g.tick_chunk(s) for s in g.chunks()))

    def test_the_main_host_waits_at_the_fort(self) -> None:
        war = Game(1).play(30)
        self.assertEqual(war.aux[f"_MF_G{g.INDEX['The Fort']}"], g.MAIN_HOST["The Fort"])
        host = [u for u in g.UNITS if u[0] == g.LEGION and g.INDEX["The Fort"] in u[4]]
        self.assertEqual([u[3] for u in host], ["the Fort's decanus"])          # Lanius's host is a command, but only for the Dam
        scout = g.SCRIPTS[f"user_defined_functions/mf/scout_{g.UNITS.index(host[0])}.txt"]()
        self.assertNotIn("; Bitter Springs", scout)                                   # it prices no target but an HQ
        self.assertIn("; Hoover Dam", scout)

    def test_legion_orders_go_on_foot(self) -> None:
        war = Game(1).play(40)
        self.assertTrue(war.said("a Legion runner never arrives"))
        self.assertGreaterEqual(sum(g.delay(g.LEGION, "Dead Sea", "x").count(f"set fT to fT + {g.RUNNER}") for _ in "x"), 1)
        self.assertNotIn(f"set fT to fT + {g.RUNNER}\n", "\n".join(g.delay(g.NCR, "Colonel Moore", "x")))

    def test_the_legion_hunts_the_road(self) -> None:
        said = Game(1)
        said.play(60)
        self.assertTrue(said.said("burn NCR supplies"))
        self.assertTrue(said.said("leaves crosses"))


class TestRaids(unittest.TestCase):
    def test_a_dug_in_post_drives_raiders_off(self) -> None:
        def raided(level: int):
            war = Game(1)
            for i in range(len(g.REGIONS)):
                war.aux[f"_MF_Z{i}"] = level
            war.play(30)
            return war.said("is driven off"), war.said("raiders strike")

        (off_bare, hit_bare), (off_dug, hit_dug) = raided(0), raided(5)
        self.assertGreater(off_bare, 0)
        self.assertGreater(off_dug / (off_dug + hit_dug), off_bare / (off_bare + hit_bare))


class TestWhatTheGameRefused(unittest.TestCase):
    """Constructs that stopped scripts compiling in the real game."""

    def test_no_semicolon_in_text_and_no_bare_command_as_an_argument(self) -> None:
        for name, build in g.SCRIPTS.items():
            for line in build().split("\n"):
                self.assertFalse(re.search(r'"[^"]*;[^"]*"', line), (name, line))
                self.assertFalse(re.search(r'^\s*AuxVarSetFlt "[^"]+" AuxVarGetFlt ', line), (name, line))

    def test_no_empty_branch(self) -> None:
        for name, build in g.SCRIPTS.items():
            lines = [line.strip() for line in build().split("\n") if line.strip()]
            for line, after in zip(lines, lines[1:]):
                if line == "else" or line.startswith(("if ", "elseif ")):
                    self.assertNotIn(after.split()[0], ("else", "elseif", "endif"), (name, line))


class TestMenu(unittest.TestCase):
    def test_first_run_hint_is_logged_without_a_transient_notification(self) -> None:
        text = g.war_main()
        hint = f'WriteStringToFile "mf_ui.log" 1 "Mojave Frontlines ready: {len(g.REGIONS)} places. F10: war report%r"'
        self.assertIn(hint, text)
        self.assertNotIn("MessageExAlt", text)

    def test_mcm_labels_test_override_and_disables_read_only_hotkeys_row(self) -> None:
        text = g.menu()
        self.assertIn('"Force phase (test)"', text)
        self.assertIn('"Automatic (quests)"', text)
        self.assertIn('"Forced: standstill"', text)
        self.assertIn('"War event logs"', text)
        self.assertIn('Events: mf_ops.log + mf_war.log', text)
        self.assertIn('SetMCMFloat 1 3 "_enable" 0', text)
        self.assertNotIn("if fPick == 3", text)
        self.assertIn('"Show report when menu closes"', text)
        self.assertIn('"Show report"', text)
        self.assertIn('"Hotkeys (read-only)"', text)
        self.assertIn('F7 preview, F8 chain, F10 report, F11 test', text)
        self.assertIn('SetMCMFloat 1 7 "_enable" 0', text)
        self.assertNotIn("if fPick == 7", text)

    def test_raid_setting_off_stops_raids_and_runtime_uses_no_transient_messages(self) -> None:
        game = Game(seed=3)
        game.aux["_MF_Raids"] = 2
        for _ in range(30):
            game.step()
        self.assertFalse([line for line in game.log if "raiders strike" in line or "harass" in line])
        for name, build in g.SCRIPTS.items():
            shown = [line for line in build().splitlines() if "MessageExAlt" in line and "failed to load" not in line]
            self.assertFalse(shown, name)


class TestOfficerHunters(unittest.TestCase):
    def test_both_sides_lose_officers_and_orders_slow(self) -> None:
        game = Game(seed=2).play(60)
        self.assertGreater(game.said("an NCR ranger team kills an officer"), 0)
        self.assertGreater(game.said("the frumentarii kills an officer"), 0)
        self.assertGreater(game.said("is short an officer"), 0)
        off = Game(seed=2)
        off.aux["_MF_Raids"] = 2
        self.assertEqual(off.play(30).said("kills an officer"), 0)


    def test_hunters_cannot_touch_anyone_a_quest_needs(self) -> None:
        ours = re.compile(r"_MF_(Officer\d+|Work\d+Lg_0)$")
        killed = 0
        for n in range(len(g.HUNT_PARTS)):
            holds = None
            for line in g.hunt(n).split("\n"):
                if m := re.match(r'\s*set rVic to AuxVarGetRef "([^"]+)"', line):
                    holds = m[1]
                    self.assertRegex(holds, ours)           # only a ref this mod placed
                elif act := re.match(r"\s*(\w+)\.(\w+)$", line):
                    self.assertEqual((act[1], act[2] in ("Kill", "Resurrect")), ("rVic", True), line)
                    killed += act[2] == "Kill"
        self.assertGreater(killed, 0)
        officers = dict(g.NEW_OFFICERS)
        for commanders in g.COMMANDERS.values():
            for who in commanders:
                for key in g.victim(who):
                    if m := re.match(r"_MF_Officer(\d+)", key):
                        self.assertTrue(g.NEW_OFFICERS[int(m[1])][0].startswith("Lieutenant"), key)
        untouchable = {"Legate Lanius", "the Fort's decanus"}          # a quest character, and nobody in the game
        self.assertTrue(all(g.victim(who) for who in g.COMMANDERS[g.LEGION] if who not in untouchable))
        self.assertFalse(any(g.victim(who) for who in untouchable))


class TestCovertWar(unittest.TestCase):
    def test_gangs_rangers_and_terror_bleed_without_taking_ground(self) -> None:
        war = Game(1).play(60)
        for text in ("Fiends harass", "NCR rangers hit", "the Legion leaves crosses at"):
            self.assertTrue(war.said(text), text)
        self.assertFalse(war.said("NCR rangers hit The Fort"))         # the main host is left alone

    def test_nothing_covert_at_standstill(self) -> None:
        war = Game(1, phase=0).play(30)
        self.assertEqual(war.said("harass") + war.said("rangers hit") + war.said("crosses"), 0)


class TestWorksInTheWorld(unittest.TestCase):
    def test_every_ncr_place_without_forts_has_a_layout(self) -> None:
        own = {i for f, _, _, _, places in g.UNITS if f == g.NCR for i in places}
        for i in own:
            name = g.REGIONS[i]["name"]
            if name not in g.FORTS and name != "Hoover Dam":
                self.assertIn("Wp", g.WORKS[name])
                self.assertEqual("Kp" in g.WORKS[name], i in dict(g.ROUTES[g.NCR]), name)

    def test_scripts_place_each_work_once_and_keep_it_in_a_save(self) -> None:
        text = "".join(g.works_script(n) for n in range(len(g.WORK_PARTS)))
        rows = [r for kinds in g.WORKS.values() for work in kinds.values() for r in work]
        self.assertEqual(text.count("PlaceAtMe"), len(rows))
        self.assertEqual(text.count("AuxVarSetRef"), len(rows))     # so each can be removed again
        self.assertEqual(text.count("MarkForDelete"), len(rows))


class TestInitiative(unittest.TestCase):
    def test_captains_build_and_the_works_help(self) -> None:
        war = Game(1).play(60)
        self.assertTrue(war.said("sets up a checkpoint"))
        self.assertTrue(war.said("sets up a watch post"))
        i = next(n for n in range(len(g.REGIONS)) if war.aux.get(f"_MF_Kp{n}"))
        war.aux[f"_MF_O{i}"] = 2
        war.step()
        self.assertEqual(war.aux[f"_MF_Kp{i}"], 0)             # lost with the place

    def test_colonels_only_ask_for_offensives(self) -> None:
        war = Game(1).play(60)
        self.assertTrue(war.said("acts without waiting for General Oliver"))
        self.assertFalse([l for l in war.log if "orders Colonel" in l and not l.endswith("to attack")])


class TestManpowerChart(unittest.TestCase):
    """The Legion's organisation chart is the manpower the war starts with."""

    def test_chart_is_current_and_adds_up(self) -> None:
        import legion_army as legion
        doc, chart = legion.build()
        self.assertEqual((legion.OUT / "LEGION_ARMY.md").read_text(), doc, "run tools/legion_army.py")
        self.assertEqual((legion.OUT / "legion.mermaid").read_text(), chart)
        war = Game(1)
        in_game = sum(war.aux[f"_MF_G{i}"] for i in range(len(g.REGIONS)) if war.aux[f"_MF_O{i}"] == g.LEGION)
        charted = sum(u[3] for u in legion.HOST) + sum(men for *_, places in legion.bands() for _, men in places)
        self.assertEqual(charted, in_game)

    def test_dashboard_counts_men_by_unit(self) -> None:
        import dashboard
        rows = dashboard.unit_men({i: (r["owner"], r["garrison"]) for i, r in enumerate(g.REGIONS)})
        self.assertEqual(len(rows), len(g.UNITS) + 1)
        self.assertIn("main host", [row[2] for row in rows])


if __name__ == "__main__":
    unittest.main()


class TestSiteState(unittest.TestCase):
    def test_capture_scars_a_place_and_is_remembered(self) -> None:
        game = Game(seed=2).play(60)
        places = range(len(g.REGIONS))
        taken = [i for i in places if game.aux.get(f"_MF_Hc{i}", 0) > 0]
        self.assertTrue(taken)
        for i in places:
            if game.aux[f"_MF_Cd{i}"] < 100:
                self.assertIn(i, taken)       # only a capture scars; the Followers' relief can mend it again
            self.assertGreaterEqual(game.aux[f"_MF_Dv{i}"], g.SITES[g.REGIONS[i]["name"]][1])

    def test_site_setup_never_overwrites_a_running_campaign(self) -> None:
        game = Game(seed=1)
        game.step()
        game.aux["_MF_Dv0"] = 5
        game.step()
        self.assertEqual(game.aux["_MF_Dv0"], 5)


class TestConstruction(unittest.TestCase):
    def test_armies_build_with_surplus_supplies_only_and_never_past_the_type_limit(self) -> None:
        game = Game(seed=4)
        for _ in range(240):
            game.step()
            for f in (g.NCR, g.LEGION):
                self.assertGreaterEqual(game.aux.get(f"_MF_Sup{f}", 0), 0)
        grown = 0
        for i, r in enumerate(g.REGIONS):
            kind, start = g.SITES[r["name"]]
            level = game.aux[f"_MF_Dv{i}"]
            self.assertLessEqual(level, g.SITE_TYPES[kind], r["name"])
            grown += level > start
            if r["owner"] not in (g.NCR, g.LEGION) and game.aux[f"_MF_O{i}"] not in (g.NCR, g.LEGION):
                self.assertEqual(level, start, r["name"])     # nobody else builds yet
        self.assertGreater(grown, 0)


class TestLogisticsCorps(unittest.TestCase):
    @staticmethod
    def worst(raids: int) -> float:
        game, worst = Game(seed=3), 0.0
        game.aux["_MF_Raids"] = raids
        for _ in range(60):
            game.step()
            worst = max(worst, game.aux.get("_MF_Lcl", 0))
            assert 0 <= game.aux.get("_MF_Lcl", 0) <= g.LC_MAX
        return worst

    def test_road_raids_thin_the_convoys_and_the_depot_replaces_them(self) -> None:
        self.assertGreater(self.worst(1), 0)                    # raids and the gauntlet destroy convoys
        self.assertGreaterEqual(self.worst(1), self.worst(2))   # fewer raiders, no worse


class TestDepotWagons(unittest.TestCase):
    def test_wagons_show_while_convoys_survive_and_leave_with_them(self) -> None:
        mc = g.INDEX["Camp McCarran"]
        self.assertEqual(set(g.DEPOT_GROUPS), {k for k in g.WORKS["Camp McCarran"] if k.startswith("Lc")})
        text = "".join(g.works_script(n) for n in range(len(g.WORK_PARTS)))
        for kind, limit in g.DEPOT_GROUPS.items():
            self.assertIn(f'_MF_O{mc}" 0 player == {g.NCR} && AuxVarGetFlt "_MF_Lcl" 0 player < {limit}', text)


class TestSoldierPool(unittest.TestCase):
    def test_pool_is_capped_and_only_generic_soldiers_are_pooled(self) -> None:
        sites = g.pool_sites()
        self.assertGreater(sum(n for _, n in sites), g.SOLDIER_CAP)          # the cap really bites
        self.assertLessEqual(max(n for _, n in sites), g.SOLDIER_CAP)         # and every place can fit alone
        text = g.pool_main()
        self.assertEqual(text.count("fBudget - "), len(sites))
        works = "".join(g.works_script(n) for n in range(len(g.WORK_PARTS)))
        pooled = sum(len(r) > 0 for k in g.WORKS.values() for kind, r in k.items() if kind in g.POOLED)
        self.assertEqual(works.count('"*_MF_Near'), pooled)                # each pooled group is gated
        self.assertNotIn("Officer", text)                                  # named officers are never pooled


class TestChainOfCommand(unittest.TestCase):
    def test_f8_lists_every_command_and_counts_vacancies(self) -> None:
        text = g.chain()
        self.assertEqual(text.count(", officers short:"), len(g.COMMANDS))
        self.assertEqual(text.count("has taken over from"), sum(len(g.heirs(n)) for n in g.GONE if g.officer_form(n)))
        for _, colonel, units in g.COMMANDS:
            self.assertIn(colonel, text)
            self.assertTrue(all(c in text for c, _ in units))
        self.assertTrue(all(len(line) < 480 for line in text.splitlines()))
        self.assertIn("SetOnKeyDownEventHandler r2 1 66", g.SCRIPTS["plugins/scripts/ln_mf_ui.txt"]())


class TestSoldiersLiveOffscreen(unittest.TestCase):
    def test_soldiers_follow_the_garrison_and_the_dead_are_counted_off_it(self) -> None:
        works = "".join(g.works_script(n) for n in range(len(g.WORK_PARTS)))
        npcs = sum(r[0].startswith(g.PLUGIN) for k in g.WORKS.values() for kind, rows in k.items()
                   if kind in g.POOLED for r in rows)
        self.assertEqual(works.count("rProp.GetDead == 1"), npcs)          # every pooled soldier is checked on clearing
        self.assertEqual(works.count("if fAlive > "), npcs)                # and only as many appear as the garrison allows
        self.assertEqual(works.count("fAlive to "), len({(i, k) for i, k, _ in sum(g.work_groups(), []) if k in g.POOLED}))
        for group in range(len(g.WORK_PARTS)):                             # statics and tents are not alive
            for line in g.works_script(group).splitlines():
                if "GetDead" in line:
                    self.assertTrue(line.strip().startswith("if rProp.GetDead"))


class TestStripAndFreeside(unittest.TestCase):
    def test_new_places_are_appended_and_every_family_is_a_faction(self) -> None:
        base = [r["name"] for r in json.loads((g.ROOT / "research/geography/regions.json").read_text())]
        self.assertEqual([r["name"] for r in g.REGIONS[:g.BASE_PLACES]], base)     # saves index places by position
        owners = {r["name"]: r["owner"] for r in g.REGIONS[g.BASE_PLACES:]}
        self.assertEqual(owners["Gomorrah"], 14)      # Omertas
        self.assertEqual(owners["Ultra-Luxe"], 15)    # White Glove Society
        self.assertEqual(owners["The Tops"], 16)      # Chairmen
        self.assertEqual(owners["King's School of Impersonation"], 17)
        self.assertEqual(owners["Silver Rush"], 18)   # Van Graffs
        self.assertEqual(owners["Lucky 38"], 3)       # House
        for f in range(14, 19):
            self.assertIn(f, g.FACTIONS)
            self.assertIn(f, g.SAFE)                  # the families hold and defend; nobody can wipe them out

    def test_old_campaign_gets_the_new_places_without_touching_the_old_ones(self) -> None:
        game = Game(seed=1)
        game.aux["_MF_SiteInit"] = 1                  # a save from before the Strip was added
        for i in range(g.BASE_PLACES, len(g.REGIONS)):
            game.aux.pop(f"_MF_O{i}", None)
        game.aux["_MF_Dv0"] = 5
        game.run("sites")
        self.assertEqual(game.aux["_MF_Dv0"], 5)
        self.assertEqual(game.aux[f"_MF_O{g.BASE_PLACES + 1}"], 14)
        self.assertEqual(game.aux["_MF_SiteInit"], 2)

    def test_report_keeps_only_the_intentional_modal_and_logs_details(self) -> None:
        text = g.report()
        self.assertEqual(text.count("MessageBoxEx"), 1)
        self.assertNotIn("MessageExAlt", text)
        self.assertIn('WriteStringToFile "mf_ui.log"', text)
        self.assertLessEqual(len(g.FACTIONS) + 1, 20)  # fPhase plus one count per faction in one MessageBoxEx


class TestFamilies(unittest.TestCase):
    def test_each_family_acts_as_itself_and_stays_bounded(self) -> None:
        game = Game(seed=2).play(120)
        for text in ("Omertas smugglers skim", "Van Graff arms contract", "the Kings patrol Freeside"):
            self.assertGreater(game.said(text), 0, text)
        hurt = Game(seed=2)                                          # the Chairmen answer a hurt Strip garrison: hurt it by hand
        hurt.aux[f"_MF_G{g.INDEX['The Strip']}"] = 2
        for _ in range(40):
            hurt.run("families")
        self.assertGreater(hurt.said("Chairmen security reinforces"), 0)
        for i, r in enumerate(g.REGIONS[g.BASE_PLACES:], g.BASE_PLACES):
            self.assertLessEqual(game.aux[f"_MF_G{i}"], r["garrison"] + 1, r["name"])      # nobody builds an army
            self.assertLessEqual(game.aux[f"_MF_Cd{i}"], 100)
        self.assertLessEqual(game.aux[f"_MF_Sup{g.NCR}"], g.SUPPLY_CAP)


class TestCasinoGuards(unittest.TestCase):
    def test_every_family_place_has_guards_that_join_its_faction(self) -> None:
        from army_group import CASINO_GUARDS, CASINO_POSTS, LEGION_DECANI
        ids = [f for f, *_ in CASINO_GUARDS]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertGreater(min(ids), 0xC10 + len(LEGION_DECANI) - 1)         # never reuses an earlier plugin FormID
        for place, form in CASINO_POSTS.items():
            self.assertIn("Cg", g.WORKS[place], place)
            self.assertTrue(all(r[0].endswith(f"{form:06X}") for r in g.WORKS[place]["Cg"]), place)
        self.assertIn("Cg", g.POOLED)

    def test_pool_looks_at_the_strip_only_when_the_player_is_there(self) -> None:
        text = g.pool_main()
        for world in ("WastelandNV", "TheStripWorldNew", "FreesideWorld"):
            self.assertIn(f"player.GetInWorldspace {world} == 1", text)
        strip = g.INDEX["Gomorrah"]
        block = text.split("player.GetInWorldspace TheStripWorldNew == 1")[1].split("endif\n")[0:0] or text
        self.assertEqual(text.count(f'"*_MF_Near{strip}" 1 0 player'), 1)    # chosen in one worldspace only


class TestLoaderFiles(unittest.TestCase):
    def test_every_file_the_war_loader_compiles_is_generated(self) -> None:
        files = g.SCRIPTS["plugins/scripts/ln_mf_war.txt"]()
        names = re.findall(r'CompileScript "mf\\([a-z_0-9]+)\.txt"', files)
        self.assertGreater(len(names), 100)
        self.assertEqual([n for n in names if f"user_defined_functions/mf/{n}.txt" not in g.SCRIPTS], [])


class TestMapServer(unittest.TestCase):
    def test_map_clears_without_a_heartbeat_and_reads_holders_with_one(self) -> None:
        import os
        import tempfile
        import time
        from pathlib import Path
        import map_server
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertFalse(map_server.state(d)["alive"])                      # nothing written: no save
            (d / "mf_state.txt").write_text("T 8 1.5 2\n\nR 0 1 24\nR torn partial\n\nR 1 2 16\n")
            (d / "mf_alive.txt").write_text("1")
            got = map_server.state(d)
            self.assertEqual(set(got), {"alive", "tick", "holders"})  # preserve the existing state contract
            self.assertEqual((got["alive"], got["tick"], got["holders"][0]), (True, 8, ["NCR", 24]))
            old = time.time() - map_server.STALE - 5
            os.utime(d / "mf_alive.txt", (old, old))
            self.assertFalse(map_server.state(d)["alive"])                      # heartbeat stopped: menu or quit

    def test_catalog_is_static_complete_and_keeps_command_layers_distinct(self) -> None:
        import map_server
        from sim.data import REGIONS as strategic_regions
        from sim.geography import load_regions

        catalog = map_server.catalog()
        sites, _ = load_regions()
        self.assertEqual(catalog["schema_version"], 1)
        self.assertEqual(len(catalog["catalog_hash"]), 64)
        self.assertEqual([row["index"] for row in catalog["sites"]], list(range(61)))
        self.assertEqual({row["name"] for row in catalog["sites"]}, {row["name"] for row in sites})
        self.assertEqual({row["id"] for row in catalog["strategic_regions"]},
                         {row["id"] for row in strategic_regions})
        for row in catalog["sites"]:
            self.assertIn(row["strategic_region"]["basis"], {"anchor", "provisional"})
            self.assertIn(row["strategic_region"]["id"], {r["id"] for r in strategic_regions})
            self.assertTrue(row["ncr_colonel"])
            self.assertIsInstance(row["sectors"], list)  # some sites are in multiple faction sectors
        nipton = next(row for row in catalog["sites"] if row["name"] == "Nipton")
        self.assertEqual({sector["faction"] for sector in nipton["sectors"]}, {1, 2})
        self.assertFalse({"tick", "holders", "owner", "garrison"} & catalog.keys())
        self.assertEqual(map_server.catalog()["catalog_hash"], catalog["catalog_hash"])
        self.assertEqual(len({f["color"] for f in catalog["factions"]}), len(catalog["factions"]))

    def test_http_catalog_state_and_read_only_method_contract(self) -> None:
        import json
        import tempfile
        import threading
        from http.server import HTTPServer
        from pathlib import Path
        from urllib.error import HTTPError
        from urllib.request import Request, urlopen
        import map_server

        with tempfile.TemporaryDirectory() as d:
            server = HTTPServer(("127.0.0.1", 0), map_server.make_handler(Path(d)))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base + "/catalog") as response:
                    catalog = json.loads(response.read())
                    self.assertEqual(response.headers["Content-Type"], "application/json")
                self.assertEqual(catalog["schema_version"], 1)
                with urlopen(base + "/state") as response:
                    self.assertEqual(json.loads(response.read()), {"alive": False})
                with self.assertRaises(HTTPError) as head_denied:
                    urlopen(Request(base + "/catalog", method="HEAD"))
                self.assertEqual(head_denied.exception.code, 405)
                head_denied.exception.close()
                with self.assertRaises(HTTPError) as denied:
                    urlopen(Request(base + "/state", data=b"", method="POST"))
                self.assertEqual(denied.exception.code, 405)
                self.assertEqual(denied.exception.headers["Allow"], "GET")
                denied.exception.close()
                with self.assertRaises(HTTPError) as missing:
                    urlopen(base + "/no-such-route")
                self.assertEqual(missing.exception.code, 404)
                missing.exception.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)


class TestOldestSave(unittest.TestCase):
    def test_a_ten_place_save_starts_the_war_over(self) -> None:
        text = g.SCRIPTS["user_defined_functions/mf/war_tick.txt"]()
        head = text.split("if fVer == 0")[0]
        self.assertIn("if fVer == 1", head)                   # reset to 0 before the new-campaign branch reads it
        self.assertLess(head.index("if fVer == 1"), len(head))
        self.assertIn('AuxVarSetFlt "_MF_Ver" 0 0 player', head)


class TestIntel(unittest.TestCase):
    def test_scouts_record_only_hostile_places_beside_their_own_ground(self) -> None:
        from sim.command import ENEMIES
        owner = [r["owner"] for r in g.REGIONS]
        war = Game(3)
        self.assertFalse(any(war.aux.get(f"_MF_I{f}K{j}") for f in (g.NCR, g.LEGION) for j in range(len(owner))))   # nothing known at the start
        for _ in range(8):
            war.step()
        seen = [(f, j) for f in (g.NCR, g.LEGION) for j in range(len(owner)) if war.aux.get(f"_MF_I{f}K{j}")]
        self.assertTrue({f for f, _ in seen} == {g.NCR, g.LEGION})
        for f, j in seen:
            self.assertGreaterEqual(war.aux[f"_MF_I{f}K{j}"], 1)
            self.assertGreater(war.aux[f"_MF_I{f}T{j}"], 0)
        # the first tick can only record places that were hostile and next to the army on the starting map
        first = Game(3)
        first.step()
        for f in (g.NCR, g.LEGION):
            for j in range(len(owner)):
                if first.aux.get(f"_MF_I{f}K{j}"):
                    self.assertIn(owner[j], ENEMIES[f])
                    agents = f == g.LEGION and j in dict(g.ROUTES[g.NCR])        # Vulpes's frumentarii see the NCR's road from inside
                    self.assertTrue(agents or any(owner[n] == f for n in g.REGIONS[j]["near"]))

    def test_commanders_price_unscouted_targets_at_the_prior(self) -> None:
        text = g.SCRIPTS["user_defined_functions/mf/scout_0.txt"]()
        self.assertIn(f"to {g.PRIOR}", text)
        self.assertNotIn("set fC to g", text)                  # a target is priced from k (believed), never from g (true)


class TestOfficerMinds(unittest.TestCase):
    def test_hsu_obeys_and_despises_everett_defies(self) -> None:
        hsu, everett = g.TRAITS["Colonel Hsu"], g.TRAITS["Colonel Everett"]
        lapse = lambda t: (100 - t[2]) * (100 - t[1]) / 250         # percent a directive lapses, as generated
        self.assertLess(hsu[2], everett[2] + 1)                      # Hsu likes Oliver least
        self.assertLess(lapse(hsu), lapse(everett))                  # but his duty keeps him obeying
        self.assertLess(hsu[0] * (100 - hsu[2]), everett[0] * (100 - everett[2]))   # and he rarely freelances

    def test_losing_ground_costs_loyalty_and_the_leader_can_buy_it_back(self) -> None:
        war = Game(seed=3)
        k = next(n for n, c in enumerate(g.COMMANDS) if c[1] == "Colonel Everett")
        war.aux["_MF_Tick"] = 1
        war.run("loyalty")                                           # first look: records what the region holds
        before = war.aux[f"_MF_Loy{k}"]
        places = {i for _, kk, _, _, pl in g.UNITS if kk == k for i in pl}
        lost = next(i for i in places if war.aux[f"_MF_O{i}"] == g.NCR)
        war.aux[f"_MF_O{lost}"] = g.LEGION
        war.aux["_MF_Tick"] = 2
        war.run("loyalty")
        self.assertLess(war.aux[f"_MF_Loy{k}"], before)
        war.aux[f"_MF_Loy{k}"] = 10
        war.aux["_MF_Sup1"] = 100
        war.aux["_MF_Tick"] = 50
        war.run("loyalty")
        self.assertGreater(war.aux[f"_MF_Loy{k}"], 10)               # Oliver pays for his goodwill
        self.assertEqual(war.aux["_MF_Sup1"], 95)


class TestLanius(unittest.TestCase):
    def test_the_main_host_goes_for_the_dam_only_when_the_story_allows_it(self) -> None:
        k = next(n for n, c in enumerate(g.COMMANDS) if c[1] == "Legate Lanius")
        unit = next(u for u in g.UNITS if u[1] == k)
        place = g.INDEX["Hoover Dam"]
        for allowed in (0, 1):
            war = Game(seed=1)
            war.aux["*_MF_B1"] = allowed
            war.aux["_MF_Tick"] = 40
            war.run(f"scout_{g.UNITS.index(unit)}")
            target = war.aux.get(f"*_MF_R{g.UNITS.index(unit)}T", -1)
            self.assertEqual(target == place, allowed == 1, (allowed, target))

    def test_vulpes_dead_blinds_the_frumentarii(self) -> None:
        self.assertIn("GetDeadCount rOff", g.SCRIPTS["user_defined_functions/mf/intel_0.txt"]())

    def test_the_main_host_takes_no_order_but_an_attack(self) -> None:
        game = Game(seed=1).play(90)
        orders = [line for line in game.log if "Lanius" in line or "the Fort's decanus" in line]
        self.assertFalse([line for line in orders if "fortify" in line or "defend" in line or "men forward" in line])


class TestLoadNotice(unittest.TestCase):
    def test_a_failed_load_shows_on_screen_and_every_load_is_marked(self) -> None:
        text = g.SCRIPTS["plugins/scripts/ln_mf_war.txt"]()
        self.assertIn("war: loading on game day", text)
        self.assertIn("war failed to load", text.split("else")[-1])


def form(name: str) -> str:
    return g.officer_form(name).split('"')[3]


class TestSuccessors(unittest.TestCase):
    def test_a_dead_captain_is_replaced_by_a_named_lieutenant_after_a_wait(self) -> None:
        war = Game(seed=1)
        war.dead = {form("Captain Gorman")}
        war.play(1)
        self.assertEqual(war.said("Captain Gorman is dead"), 1)
        self.assertEqual(war.said("takes over from Captain Gorman"), 0)
        war.play(30)
        lieutenant = g.NEW_OFFICERS[13][0]
        self.assertEqual(war.said(f"{lieutenant} takes over from Captain Gorman"), 1)     # once, and it sticks
        g_ = g.GONE["Captain Gorman"]
        self.assertGreater(war.aux[f"_MF_Skill{g_}"], 0)
        before = war.said("Captain Gorman is dead")
        war.play(10)
        self.assertEqual(war.said("Captain Gorman is dead"), before)                      # no stall once replaced

    def test_a_dead_colonel_is_replaced_by_the_best_living_captain(self) -> None:
        war = Game(seed=1)
        best, second = sorted(("Captain Abbott", "Captain Heffernan"), key=lambda n: -g.SKILL[n])
        war.dead = {form("Colonel Hsu"), form(best)}
        war.play(30)
        self.assertEqual(war.said(f"{second} takes over from Colonel Hsu"), 1)
        k = next(k for k, c in enumerate(g.COMMANDS) if c[1] == "Colonel Hsu")
        self.assertIn(f"_MF_Loy{k}", war.aux)

    def test_a_dead_successor_is_replaced_too(self) -> None:
        war = Game(seed=1)
        best, second = sorted(("Captain Abbott", "Captain Heffernan"), key=lambda n: -g.SKILL[n])
        war.dead = {form("Colonel Hsu")}
        war.play(30)
        war.dead |= {form(best)}
        war.play(30)
        self.assertEqual(war.said(f"{second} takes over from Colonel Hsu"), 1)

    def test_a_command_with_nobody_left_stays_stalled(self) -> None:
        war = Game(seed=1)
        war.dead = {form(n) for n in ("Colonel Hsu", "Captain Abbott", "Captain Heffernan")}
        war.play(30)
        self.assertEqual(war.said("takes over from Colonel Hsu"), 0)


    def test_succession_leaves_the_armies_casualty_count_alone(self) -> None:
        war = Game(seed=1)
        war.dead = {form("Captain Gorman")}
        war.aux["_MF_Dead1"] = 7
        for name in g.SUCCESSION_PARTS:
            war.run(name)
        self.assertEqual(war.aux["_MF_Dead1"], 7)


class TestEnemyMemory(unittest.TestCase):
    def company(self, war: Game) -> tuple[int, int, str]:
        """A company and a place it holds at the start."""
        for u, (faction, _, _, captain, own) in enumerate(g.UNITS):
            for i in own:
                if faction == g.NCR and war.aux[f"_MF_O{i}"] == g.NCR:
                    return u, i, captain
        raise AssertionError("no company")

    def run_memory(self, war: Game) -> None:
        for name in g.MEMORY_PARTS:
            war.run(name)

    def test_a_company_that_loses_men_to_the_courier_calls_for_more_and_keeps_count(self) -> None:
        war = Game(seed=1)
        u, i, captain = self.company(war)
        war.aux[f"_MF_Pool{g.NCR}"], before = 50, war.aux[f"_MF_G{i}"]
        war.aux[f"_MF_Slew{g.NCR}_{i}"] = 3
        self.run_memory(war)
        self.assertEqual(war.aux[f"_MF_G{i}"], before)                       # three is not yet enough
        war.aux[f"_MF_Slew{g.NCR}_{i}"] = 3
        self.run_memory(war)
        self.assertEqual(war.aux[f"_MF_G{i}"], before + g.MEMORY_MEN)
        self.assertEqual(war.aux[f"_MF_Pool{g.NCR}"], 50 - g.MEMORY_MEN)
        self.assertEqual(war.aux[f"_MF_Courier{u}"], 6)
        self.assertEqual(war.said(f"{captain}'s company calls for men"), 1)
        self.run_memory(war)
        self.assertEqual(war.aux[f"_MF_G{i}"], before + g.MEMORY_MEN)        # once, until there are new dead

    def test_with_no_recruits_the_grudge_waits(self) -> None:
        war = Game(seed=1)
        u, i, _ = self.company(war)
        war.aux[f"_MF_Pool{g.NCR}"], war.aux[f"_MF_Slew{g.NCR}_{i}"] = 0, 9
        self.run_memory(war)
        self.assertEqual(war.aux[f"_MF_Grudge{u}"], 9)

    def test_an_officer_counts_once_and_only_if_the_courier_killed_them(self) -> None:
        n = next(n for n, (name, post) in enumerate(g.NEW_OFFICERS) if name.startswith("Lieutenant"))
        for killer, expected in (("player", g.MEMORY_OFFICER), ("a raider", 0)):
            war = Game(seed=1)
            war.aux[f"_MF_Officer{n}"] = "ref"
            war.dead.add("ref")
            war.killers["ref"] = killer
            self.run_memory(war)
            self.run_memory(war)
            self.assertEqual(sum(v for k, v in war.aux.items() if k.startswith("_MF_Courier")), expected, killer)

    def test_cleared_soldiers_report_who_killed_them(self) -> None:
        text = "".join(g.SCRIPTS[f"user_defined_functions/mf/{p}.txt"]() for p in g.WORK_PARTS)
        self.assertIn("set rWho to rProp.GetKiller", text)
        self.assertIn("if rWho == player", text)
        self.assertIn(f'"_MF_Slew{g.LEGION}_', text)

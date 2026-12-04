import json
import math
import os
import tempfile
import unittest
from datetime import date
from unittest.mock import Mock, patch

import pygame

import main
import wiki_sync
from main import Enemy, Game, MAPS, MAP_UNLOCK_COST, TOWER_UNLOCK_WAVES, Tower, WAVES, load_unlocked_maps, save_unlocks


class SandboxModeTest(unittest.TestCase):
    def test_application_window_icon_shows_a_basic_tower(self):
        self.assertEqual(main.APP_ICON.get_size(), (48, 48))
        expected_icon = pygame.Surface((48, 48), pygame.SRCALPHA)
        Tower(24, 24, "basic").draw(expected_icon, show_range=False)
        self.assertEqual(
            pygame.image.tobytes(main.APP_ICON, "RGBA"),
            pygame.image.tobytes(expected_icon, "RGBA"),
        )

    def test_phone_mode_draws_touch_start_and_tower_picker(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        main.draw_map_selection(
            surface,
            "Classic",
            False,
            {"Classic", "Loop", "Cross"},
            0,
            set(),
            "classic",
            phone_mode=True,
        )
        self.assertEqual(
            surface.get_at(
                (main.PHONE_START_BUTTON_RECT.left + 5, main.PHONE_START_BUTTON_RECT.top + 5)
            )[:3],
            (63, 128, 88),
        )
        self.assertEqual(
            surface.get_at(
                (main.PHONE_MODE_BUTTON_RECT.left + 5, main.PHONE_MODE_BUTTON_RECT.top + 5)
            )[:3],
            (73, 132, 88),
        )

        game = Game(MAPS["Classic"], sandbox=True)
        game.win_coins = 5
        controls = main.draw_phone_mode_controls(surface, game, tower_menu_open=True)
        self.assertIn("basic", controls)
        self.assertIn("rapid", controls)
        self.assertIn("close", controls)
        self.assertTrue(main.select_phone_tower(game, "rapid"))
        self.assertEqual(game.selected_tower, "rapid")

    def test_minigames_menu_shows_slot_machine_and_back_button(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        main.draw_map_selection(
            surface,
            "Classic",
            False,
            {"Classic", "Loop", "Cross"},
            0,
            set(),
            "classic",
        )
        self.assertEqual(
            surface.get_at((main.MINIGAMES_BUTTON_RECT.left + 5, main.MINIGAMES_BUTTON_RECT.top + 5))[:3],
            (95, 105, 75),
        )

        main.draw_minigames_menu(
            surface,
            win_coins=20,
            symbols=("ground", "ghost", "medic"),
            message="Now stop slot 2.",
            spinning=True,
            stopped_count=1,
            spin_phase=1,
        )
        self.assertEqual(surface.get_at((0, 0))[:3], (18, 24, 36))
        self.assertEqual(
            surface.get_at((main.MINIGAMES_BACK_RECT.left + 5, main.MINIGAMES_BACK_RECT.top + 5))[:3],
            (85, 105, 145),
        )
        spinning_surface = surface.copy()
        main.draw_minigames_menu(
            surface,
            win_coins=20,
            symbols=("ground", "ghost", "medic"),
            message="Now stop slot 2.",
            spinning=True,
            stopped_count=1,
            spin_phase=0,
        )
        self.assertNotEqual(
            pygame.image.tobytes(spinning_surface, "RGB"),
            pygame.image.tobytes(surface, "RGB"),
        )

    def test_background_music_switches_and_loops_by_screen(self):
        music = Mock()
        with patch.object(main.pygame.mixer, "music", music):
            backstory_track = main.update_background_music(None, True, False)
            self.assertEqual(backstory_track, main.BACKSTORY_MUSIC_PATH)
            music.load.assert_called_once_with(main.BACKSTORY_MUSIC_PATH)
            music.play.assert_called_once_with(-1)

            self.assertEqual(
                main.update_background_music(backstory_track, True, False),
                backstory_track,
            )
            music.load.assert_called_once()

            gameplay_track = main.update_background_music(backstory_track, False, True)
            self.assertEqual(gameplay_track, main.GAMEPLAY_MUSIC_PATH)
            music.load.assert_called_with(main.GAMEPLAY_MUSIC_PATH)
            self.assertEqual(music.play.call_count, 2)

            self.assertIsNone(main.update_background_music(gameplay_track, False, False))
            music.stop.assert_called_once_with()

    @patch("main.save_minigame_balance")
    def test_slot_machine_uses_regular_enemy_symbols_and_pays_matches(self, save_balance):
        self.assertEqual(
            main.SLOT_MACHINE_ENEMIES,
            ("ground", "flyer", "shooter", "lightning", "shielder", "ghost", "medic"),
        )
        self.assertTrue(all(enemy_type in main.BESTIARY for enemy_type in main.SLOT_MACHINE_ENEMIES))
        for enemy_type in main.SLOT_MACHINE_ENEMIES:
            with self.subTest(enemy_image=enemy_type):
                icon_surface = pygame.Surface((64, 64), pygame.SRCALPHA)
                main.draw_slot_machine_enemy(icon_surface, enemy_type, pygame.Rect(0, 0, 64, 64))
                self.assertTrue(any(icon_surface.get_at((x, y)).a for x in range(64) for y in range(64)))

        two_match_rng = Mock()
        two_match_rng.choice.side_effect = ("ground", "ground", "flyer")
        balance, symbols, message, spinning = main.start_slot_machine(
            50, {"Classic", "Loop", "Cross"}, two_match_rng
        )
        self.assertEqual(balance, 40)
        self.assertEqual(symbols, ("ground", "ground", "flyer"))
        self.assertTrue(spinning)
        self.assertIn("slot 1", message)

        stopped_count = 0
        for expected_stop in (1, 2):
            balance, stopped_count, message, completed = main.stop_slot_machine(
                symbols, stopped_count, balance, {"Classic", "Loop", "Cross"}
            )
            self.assertEqual(stopped_count, expected_stop)
            self.assertFalse(completed)
            self.assertIn(f"slot {expected_stop + 1}", message)
        balance, stopped_count, message, completed = main.stop_slot_machine(
            symbols, stopped_count, balance, {"Classic", "Loop", "Cross"}
        )
        self.assertEqual(balance, 50)
        self.assertEqual(stopped_count, 3)
        self.assertTrue(completed)
        self.assertIn("10 win coins", message)

        three_match_rng = Mock()
        three_match_rng.choice.side_effect = ("ghost", "ghost", "ghost")
        balance, symbols, message, spinning = main.start_slot_machine(
            50, {"Classic", "Loop", "Cross"}, three_match_rng
        )
        self.assertEqual(balance, 40)
        self.assertEqual(symbols, ("ghost", "ghost", "ghost"))
        self.assertTrue(spinning)
        stopped_count = 0
        for _ in range(3):
            balance, stopped_count, message, completed = main.stop_slot_machine(
                symbols, stopped_count, balance, {"Classic", "Loop", "Cross"}
            )
        self.assertEqual(balance, 60)
        self.assertTrue(completed)
        self.assertIn("20 win coins", message)

        no_match_symbols = ("ground", "flyer", "medic")
        balance = 40
        stopped_count = 0
        for _ in range(3):
            balance, stopped_count, message, completed = main.stop_slot_machine(
                no_match_symbols, stopped_count, balance, {"Classic", "Loop", "Cross"}
            )
        self.assertEqual(balance, 40)
        self.assertTrue(completed)
        self.assertIn("No match", message)

        balance, symbols, message, spinning = main.start_slot_machine(
            9, {"Classic", "Loop", "Cross"}, Mock()
        )
        self.assertEqual(balance, 9)
        self.assertEqual(symbols, (None, None, None))
        self.assertFalse(spinning)
        self.assertIn("need 10", message)

        reels = ("ground", "flyer", "medic")
        reel_rng = Mock()
        reel_rng.choice.side_effect = ("ghost", "lightning")
        self.assertEqual(
            main.advance_slot_machine_reels(reels, 1, reel_rng),
            ("ground", "ghost", "lightning"),
        )

    def test_slot_machine_saves_the_updated_win_coin_balance(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 10}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            rng = Mock()
            rng.choice.side_effect = ("ghost", "ground", "medic")
            balance, symbols, _, spinning = main.start_slot_machine(
                10, {"Classic", "Loop", "Cross"}, rng
            )
            self.assertEqual(balance, 0)
            self.assertTrue(spinning)
            self.assertEqual(main.load_progress()[1], 0)
            symbols = ("ghost", "ghost", "ghost")
            stopped_count = 0
            for _ in range(3):
                balance, stopped_count, _, completed = main.stop_slot_machine(
                    symbols, stopped_count, balance, {"Classic", "Loop", "Cross"}
                )
            self.assertEqual(balance, 20)
            self.assertTrue(completed)
            self.assertEqual(main.load_progress()[1], 20)
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    @patch("main.save_minigame_balance")
    def test_whack_a_mole_costs_twenty_coins_and_rewards_each_hit(self, save_balance):
        rng = Mock()
        rng.randrange.return_value = 2
        rng.choice.side_effect = ["ghost"]
        (
            win_coins,
            playing,
            time_left,
            score,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            message,
        ) = main.start_whack_a_mole(
            25, {"Classic", "Loop", "Cross"}, rng
        )
        self.assertEqual(win_coins, 5)
        self.assertTrue(playing)
        self.assertEqual(time_left, 30)
        self.assertEqual(score, 0)
        self.assertEqual(target_index, 2)
        self.assertEqual((entity_kind, entity_type), ("monster", "ghost"))
        self.assertEqual((entities_appeared, monsters_appeared), (1, 1))
        self.assertIn("1 win coin", message)
        save_balance.assert_called_once_with(5, {"Classic", "Loop", "Cross"})

        rng.choice.side_effect = [4, "sniper"]
        (
            score,
            win_coins,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            hit,
            coin_delta,
            message,
        ) = main.whack_a_mole_hit(
            main.WHACK_A_MOLE_HOLE_RECTS[2].center,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            score,
            win_coins,
            {"Classic", "Loop", "Cross"},
            rng,
        )
        self.assertTrue(hit)
        self.assertEqual(score, 1)
        self.assertEqual(win_coins, 6)
        self.assertEqual(target_index, 4)
        self.assertEqual((entity_kind, entity_type), ("tower", "sniper"))
        self.assertEqual((entities_appeared, monsters_appeared), (2, 1))
        self.assertEqual(coin_delta, 1)
        self.assertIn("1 point", message)
        self.assertEqual(save_balance.call_count, 2)

        missed_state = main.whack_a_mole_hit(
            main.WHACK_A_MOLE_HOLE_RECTS[2].center,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            score,
            win_coins,
            {"Classic", "Loop", "Cross"},
            rng,
        )
        self.assertEqual(
            missed_state,
            (
                score,
                win_coins,
                target_index,
                entity_kind,
                entity_type,
                entities_appeared,
                monsters_appeared,
                False,
                0,
                "",
            ),
        )
        self.assertEqual(save_balance.call_count, 2)
        save_balance.assert_called_with(6, {"Classic", "Loop", "Cross"})

        rng.choice.side_effect = [1, "ground"]
        self.assertEqual(
            main.update_whack_a_mole_round(
                10,
                0.7,
                target_index,
                entity_kind,
                entity_type,
                entities_appeared,
                monsters_appeared,
                0.1,
                rng,
            ),
            (9.9, 0.0, 1, "monster", "ground", 3, 2, False),
        )
        self.assertEqual(
            main.update_whack_a_mole_round(
                0.1,
                0.2,
                target_index,
                entity_kind,
                entity_type,
                entities_appeared,
                monsters_appeared,
                0.1,
            ),
            (0.0, 0.0, None, None, None, 2, 1, True),
        )

    def test_monster_whack_shows_exactly_twenty_monsters_during_the_round(self):
        rng = main.random.Random(1)
        time_left = main.WHACK_A_MOLE_DURATION
        change_timer = 0.0
        target_index = 0
        entity_kind = "monster"
        entity_type = "ground"
        entities_appeared = 1
        monsters_appeared = 1

        for _ in range(39):
            (
                time_left,
                change_timer,
                target_index,
                entity_kind,
                entity_type,
                entities_appeared,
                monsters_appeared,
                round_complete,
            ) = main.update_whack_a_mole_round(
                time_left,
                change_timer,
                target_index,
                entity_kind,
                entity_type,
                entities_appeared,
                monsters_appeared,
                main.WHACK_A_MOLE_TARGET_INTERVAL,
                rng,
            )
            self.assertFalse(round_complete)

        self.assertEqual(entities_appeared, 40)
        self.assertEqual(monsters_appeared, main.WHACK_A_MOLE_MONSTER_COUNT)
        self.assertEqual(entity_kind, "tower")
        self.assertGreater(time_left, 0)

        self.assertEqual(
            main.choose_whack_a_mole_entity(entities_appeared, rng)[0],
            "tower",
        )

        (
            time_left,
            change_timer,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            round_complete,
        ) = main.update_whack_a_mole_round(
            time_left,
            change_timer,
            target_index,
            entity_kind,
            entity_type,
            entities_appeared,
            monsters_appeared,
            time_left,
            rng,
        )
        self.assertTrue(round_complete)
        self.assertEqual(monsters_appeared, main.WHACK_A_MOLE_MONSTER_COUNT)

    @patch("main.save_minigame_balance")
    def test_hitting_a_tower_below_zero_loses_a_win_coin(self, save_balance):
        rng = Mock()
        rng.choice.side_effect = [2, "ghost"]
        (
            score,
            win_coins,
            target_index,
            kind,
            tower_type,
            entities_appeared,
            monsters_appeared,
            hit,
            coin_delta,
            message,
        ) = (
            main.whack_a_mole_hit(
                main.WHACK_A_MOLE_HOLE_RECTS[1].center,
                1,
                "tower",
                "rapid",
                2,
                1,
                0,
                10,
                {"Classic"},
                rng,
            )
        )
        self.assertTrue(hit)
        self.assertEqual((score, win_coins), (-1, 9))
        self.assertEqual((target_index, kind, tower_type), (2, "monster", "ghost"))
        self.assertEqual(coin_delta, -1)
        self.assertIn("lost 1 win coin", message)
        save_balance.assert_called_once_with(9, {"Classic"})

        save_balance.reset_mock()
        rng.choice.side_effect = [3, "ghost"]
        score, win_coins, _, _, _, _, _, _, coin_delta, _ = main.whack_a_mole_hit(
            main.WHACK_A_MOLE_HOLE_RECTS[2].center,
            2,
            "tower",
            "sniper",
            2,
            1,
            1,
            9,
            {"Classic"},
            rng,
        )
        self.assertEqual((score, win_coins, coin_delta), (0, 9, 0))
        save_balance.assert_not_called()

        rng.choice.side_effect = [4, "basic"]
        score, win_coins, _, _, _, _, _, _, coin_delta, message = main.whack_a_mole_hit(
            main.WHACK_A_MOLE_HOLE_RECTS[3].center,
            3,
            "tower",
            "sniper",
            2,
            1,
            0,
            0,
            {"Classic"},
            rng,
        )
        self.assertEqual((score, win_coins, coin_delta), (-1, 0, 0))
        self.assertIn("No win coins left", message)
        save_balance.assert_not_called()

    @patch("main.save_minigame_balance")
    def test_monster_whack_requires_twenty_coins_and_draws_monsters_towers_and_hammer(
        self, save_balance
    ):
        self.assertEqual(len(main.WHACK_A_MOLE_HOLE_RECTS), 9)
        self.assertEqual(
            {(rect.left, rect.top) for rect in main.WHACK_A_MOLE_HOLE_RECTS},
            {
                (177 + column * 168, 252 + row * 62)
                for row in range(3)
                for column in range(3)
            },
        )
        state = main.start_whack_a_mole(19, {"Classic", "Loop", "Cross"})
        self.assertEqual(state[:5], (19, False, 0.0, 0, None))
        self.assertIn("need 20", state[-1])
        save_balance.assert_not_called()

        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        main.draw_minigames_menu(
            surface,
            win_coins=19,
            selected_minigame="whack_a_mole",
            mole_playing=True,
            mole_time_left=12.4,
            mole_score=3,
            mole_monsters_appeared=7,
            mole_target_index=0,
            mole_entity_kind="monster",
            mole_entity_type="ground",
            cursor_position=(700, 550),
        )
        self.assertEqual(
            surface.get_at(main.WHACK_A_MOLE_HOLE_RECTS[1].center)[:3],
            (28, 22, 20),
        )
        self.assertNotEqual(
            surface.get_at(main.WHACK_A_MOLE_HOLE_RECTS[0].center)[:3],
            (28, 22, 20),
        )
        self.assertNotEqual(surface.get_at((714, 552))[:3], (18, 24, 36))

        main.draw_minigames_menu(
            surface,
            selected_minigame="whack_a_mole",
            mole_playing=True,
            mole_target_index=1,
            mole_entity_kind="tower",
            mole_entity_type="rapid",
            cursor_position=(700, 550),
        )
        self.assertEqual(
            surface.get_at(main.WHACK_A_MOLE_HOLE_RECTS[0].center)[:3],
            (28, 22, 20),
        )
        self.assertNotEqual(
            surface.get_at(main.WHACK_A_MOLE_HOLE_RECTS[1].center)[:3],
            (28, 22, 20),
        )

    def test_phone_touch_events_convert_to_clicks_and_drag_motion(self):
        down = pygame.event.Event(
            pygame.FINGERDOWN,
            {"x": 0.5, "y": 0.25, "finger_id": 1, "touch_id": 0},
        )
        converted_down = main.phone_touch_to_mouse_event(down)
        self.assertEqual(converted_down.type, pygame.MOUSEBUTTONDOWN)
        self.assertEqual(converted_down.pos, (420, 160))
        self.assertEqual(converted_down.button, 1)

        motion = pygame.event.Event(
            pygame.FINGERMOTION,
            {"x": 0.6, "y": 0.5, "dx": 0.1, "dy": 0.25, "finger_id": 1, "touch_id": 0},
        )
        converted_motion = main.phone_touch_to_mouse_event(motion)
        self.assertEqual(converted_motion.type, pygame.MOUSEMOTION)
        self.assertEqual(converted_motion.pos, (504, 320))
        self.assertEqual(converted_motion.rel, (84, 160))

        up = pygame.event.Event(
            pygame.FINGERUP,
            {"x": 0.6, "y": 0.5, "finger_id": 1, "touch_id": 0},
        )
        self.assertEqual(main.phone_touch_to_mouse_event(up).type, pygame.MOUSEBUTTONUP)

    def test_tower_directory_window_opens_or_reuses_running_process(self):
        started_process = object()
        with patch.object(main, "open_tower_directory_window", return_value=started_process) as open_window:
            self.assertIs(main.ensure_tower_directory_window(None, sandbox=True), started_process)
            open_window.assert_called_once_with(True)

            running_process = Mock()
            running_process.poll.return_value = None
            self.assertIs(main.ensure_tower_directory_window(running_process), running_process)
            open_window.assert_called_once_with(True)

            exited_process = Mock()
            exited_process.poll.return_value = 0
            self.assertIs(main.ensure_tower_directory_window(exited_process), started_process)
            open_window.assert_called_with(False)

    def test_seasonal_map_availability_uses_inclusive_annual_date_ranges(self):
        seasonal_map = {
            "path": [(0, 100), (840, 100)],
            "holiday": "Winter holiday",
            "start": (12, 24),
            "end": (1, 2),
            "background": (15, 25, 45),
        }
        with patch.dict(main.SEASONAL_MAPS, {"Winter map": seasonal_map}):
            self.assertTrue(main.is_seasonal_map_available("Winter map", date(2026, 12, 24)))
            self.assertTrue(main.is_seasonal_map_available("Winter map", date(2027, 1, 2)))
            self.assertFalse(main.is_seasonal_map_available("Winter map", date(2027, 1, 3)))
            self.assertFalse(main.is_seasonal_map_available("Winter map", date(2027, 6, 1)))
            self.assertTrue(main.is_map_available_for_play("Winter map", date(2026, 12, 25)))
            self.assertFalse(main.is_map_available_for_play("Winter map", date(2026, 12, 23)))
            self.assertEqual(main.get_map_path("Winter map"), seasonal_map["path"])

    def test_present_maze_is_only_available_christmas_eve_through_boxing_day(self):
        map_name = "present maze"
        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 12, 24)))
        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 12, 25)))
        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 12, 26)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 12, 23)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 12, 27)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2027, 1, 1)))

    def test_boom_boom_is_available_on_lunar_new_year(self):
        lunar_new_year_dates = {
            2025: date(2025, 1, 29),
            2026: date(2026, 2, 17),
            2027: date(2027, 2, 6),
            2028: date(2028, 1, 26),
        }
        for year, new_year in lunar_new_year_dates.items():
            with self.subTest(year=year):
                self.assertEqual(main.lunar_new_year_date(year), new_year)
                self.assertTrue(main.is_seasonal_map_available("boom boom", new_year))
                self.assertFalse(main.is_seasonal_map_available("boom boom", new_year - main.timedelta(days=1)))
                self.assertFalse(main.is_seasonal_map_available("boom boom", new_year + main.timedelta(days=1)))

        self.assertEqual(main.get_map_path("boom boom"), MAPS["Classic"])

    def test_independence_is_available_only_on_july_fourth(self):
        map_name = "Independence!"
        independence_day = date(2026, 7, 4)

        self.assertTrue(main.is_seasonal_map_available(map_name, independence_day))
        self.assertFalse(main.is_seasonal_map_available(map_name, independence_day - main.timedelta(days=1)))
        self.assertFalse(main.is_seasonal_map_available(map_name, independence_day + main.timedelta(days=1)))
        self.assertEqual(main.get_map_path(map_name), MAPS["Classic"])

    def test_easter_bunny_map_is_available_on_easter_sunday(self):
        easter_dates = {
            2025: date(2025, 4, 20),
            2026: date(2026, 4, 5),
            2027: date(2027, 3, 28),
            2028: date(2028, 4, 16),
        }
        map_name = "That's the easter bunny!"
        for year, easter in easter_dates.items():
            with self.subTest(year=year):
                self.assertEqual(main.easter_date(year), easter)
                self.assertTrue(main.is_seasonal_map_available(map_name, easter))
                self.assertFalse(main.is_seasonal_map_available(map_name, easter - main.timedelta(days=1)))
                self.assertFalse(main.is_seasonal_map_available(map_name, easter + main.timedelta(days=1)))
        self.assertEqual(main.get_map_path(map_name), MAPS["Classic"])

    def test_gobble_gobble_is_available_during_us_thanksgiving_week(self):
        map_name = "Gobble Gobble"
        thanksgiving_dates = {
            2025: date(2025, 11, 27),
            2026: date(2026, 11, 26),
            2027: date(2027, 11, 25),
        }
        for year, thanksgiving in thanksgiving_dates.items():
            with self.subTest(year=year):
                self.assertEqual(main.thanksgiving_date(year), thanksgiving)
                self.assertTrue(main.is_seasonal_map_available(map_name, thanksgiving - main.timedelta(days=3)))
                self.assertTrue(main.is_seasonal_map_available(map_name, thanksgiving + main.timedelta(days=3)))
                self.assertFalse(main.is_seasonal_map_available(map_name, thanksgiving - main.timedelta(days=4)))
                self.assertFalse(main.is_seasonal_map_available(map_name, thanksgiving + main.timedelta(days=4)))

    def test_paint_dash_is_available_on_holi_day(self):
        map_name = "paint dash"
        holi_dates = {
            2025: date(2025, 3, 14),
            2026: date(2026, 3, 4),
            2027: date(2027, 3, 22),
            2028: date(2028, 3, 11),
        }
        for year, holi in holi_dates.items():
            with self.subTest(year=year):
                self.assertEqual(main.holi_date(year), holi)
                self.assertTrue(main.is_seasonal_map_available(map_name, holi))
                self.assertFalse(main.is_seasonal_map_available(map_name, holi - main.timedelta(days=1)))
                self.assertFalse(main.is_seasonal_map_available(map_name, holi + main.timedelta(days=1)))

    def test_paint_dash_shoots_closest_living_enemy_every_twenty_seconds(self):
        map_name = "paint dash"
        game = Game(main.get_map_path(map_name), map_name=map_name)
        shooter = game.paint_dash
        farther_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        closest_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        dead_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        farther_enemy.x, farther_enemy.y = 700, 500
        closest_enemy.x, closest_enemy.y = 150, 100
        dead_enemy.x, dead_enemy.y = 110, 110
        dead_enemy.hp = 0
        game.enemies = [farther_enemy, closest_enemy, dead_enemy]
        game.enemies_paused = True

        with patch.object(main.random, "uniform", side_effect=[100, 100]):
            game.update(19.9)
            self.assertFalse(game.paint_dash.visible_timer)
            game.update(0.11)

        self.assertEqual(shooter.visible_timer, 2.0)
        self.assertEqual(len(game.projectiles), 1)
        self.assertIsInstance(game.projectiles[0], main.PaintballProjectile)
        self.assertIs(game.projectiles[0].target, closest_enemy)
        self.assertEqual(game.projectiles[0].damage, 30)

    def test_paint_dash_uses_classic_path_and_only_appears_on_its_map(self):
        paint_dash = Game(main.get_map_path("paint dash"), map_name="paint dash")
        classic = Game(MAPS["Classic"])
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        self.assertEqual(paint_dash.path_points, MAPS["Classic"])
        self.assertIsNotNone(paint_dash.paint_dash)
        self.assertIsNone(classic.paint_dash)
        paint_dash.paint_dash.visible_timer = 1.0
        paint_dash.draw(surface)

        self.assertEqual(paint_dash.background_color, (72, 48, 62))

    def test_paint_dash_draws_holi_decorations_away_from_path(self):
        paint_dash = Game(main.get_map_path("paint dash"), map_name="paint dash")
        classic = Game(MAPS["Classic"])
        paint_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        classic_surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        paint_dash.draw(paint_surface)
        classic.draw(classic_surface)

        self.assertNotEqual(paint_surface.get_at((75, 82))[:3], paint_dash.background_color)
        self.assertEqual(classic_surface.get_at((75, 82))[:3], classic.background_color)
        self.assertEqual(paint_surface.get_at((100, 200))[:3], (180, 140, 80))

    def test_home_screen_decorations_follow_active_seasonal_dates(self):
        self.assertTrue(all(
            seasonal_map.get("decoration_theme")
            for seasonal_map in main.SEASONAL_MAPS.values()
        ))

        event_dates = {
            "present maze": date(2026, 12, 25),
            "Gobble Gobble": main.thanksgiving_date(2026),
            "paint dash": main.holi_date(2026),
            "birthday rush": date(2026, 1, 16),
            "ThRiLlErO": date(2026, 10, 31),
            "muddy mud": date(2026, 4, 22),
            "homework": date(2026, 8, 19),
            "1 fish, 2 fish, pi fish, pie fish": date(2026, 3, 14),
            "hat's away!": date(2026, 3, 17),
            "circle of lamps": main.diwali_date(2026),
            "boom boom": main.lunar_new_year_date(2026),
            "Independence!": date(2026, 7, 4),
            "That's the easter bunny!": main.easter_date(2026),
        }
        for map_name, active_date in event_dates.items():
            with self.subTest(map_name=map_name):
                surface = pygame.Surface((main.WIDTH, main.HEIGHT))
                surface.fill((18, 24, 36))
                original_pixels = pygame.image.tobytes(surface, "RGB")
                Game.draw_home_seasonal_decorations(surface, active_date)
                self.assertNotEqual(pygame.image.tobytes(surface, "RGB"), original_pixels)

        thanksgiving_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        thanksgiving_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            thanksgiving_surface,
            main.thanksgiving_date(2026),
        )
        turkey_colors = {
            thanksgiving_surface.get_at((x, y))[:3]
            for x in range(675, 835)
            for y in range(470, 630)
        }
        self.assertIn((125, 70, 42), turkey_colors)
        home_buttons = (
            main.HOME_COSTUMES_RECT,
            main.ACHIEVEMENTS_BUTTON_RECT,
            main.BESTIARY_BUTTON_RECT,
            main.WIKI_BUTTON_RECT,
            main.PHONE_MODE_BUTTON_RECT,
        )
        self.assertTrue(all(
            not button.colliderect(main.HOME_TURKEY_CLICK_RECT)
            and not button.colliderect(main.HOME_TURKEY_SPEECH_RECT)
            for button in home_buttons
        ))
        active_thanksgiving = main.thanksgiving_date(2026)
        self.assertTrue(
            main.home_turkey_clicked(
                main.HOME_TURKEY_CLICK_RECT.center,
                active_thanksgiving,
            )
        )
        self.assertFalse(
            main.home_turkey_clicked(
                main.HOME_TURKEY_CLICK_RECT.center,
                date(2026, 7, 5),
            )
        )
        self.assertFalse(main.home_turkey_clicked((0, 0), active_thanksgiving))

        speech_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        speech_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            speech_surface,
            active_thanksgiving,
            turkey_speech_visible=True,
        )
        self.assertEqual(
            speech_surface.get_at(
                (main.HOME_TURKEY_SPEECH_RECT.x + 15, main.HOME_TURKEY_SPEECH_RECT.centery)
            )[:3],
            (255, 246, 220),
        )

        christmas_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        christmas_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(christmas_surface, date(2026, 12, 25))
        self.assertEqual(christmas_surface.get_at((12, 22))[:3], (255, 74, 74))
        self.assertEqual(christmas_surface.get_at((828, 22))[:3], (255, 210, 72))
        first_light = main.christmas_light_positions()[0]
        self.assertTrue(
            main.home_christmas_light_clicked(
                (first_light[0], first_light[1] + 14),
                date(2026, 12, 25),
            )
        )
        self.assertEqual(
            main.home_christmas_light_index_at(
                (first_light[0], first_light[1] + 14),
                date(2026, 12, 25),
            ),
            0,
        )
        self.assertFalse(
            main.home_christmas_light_clicked(
                (first_light[0], first_light[1] + 14),
                date(2026, 12, 2),
            )
        )
        light_state = set(range(len(main.christmas_light_positions())))
        light_state.remove(0)
        independent_lights_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        independent_lights_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            independent_lights_surface,
            date(2026, 12, 25),
            christmas_lights_on=light_state,
        )
        first_x, first_y = main.christmas_light_positions()[0]
        second_x, second_y = main.christmas_light_positions()[1]
        self.assertEqual(
            independent_lights_surface.get_at((first_x, first_y + 14))[:3],
            (64, 70, 78),
        )
        self.assertEqual(
            independent_lights_surface.get_at((second_x, second_y + 14))[:3],
            (255, 210, 72),
        )
        unlit_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        unlit_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            unlit_surface,
            date(2026, 12, 25),
            christmas_lights_on=False,
        )
        self.assertEqual(unlit_surface.get_at((12, 22))[:3], (64, 70, 78))

        birthday_date = date(2026, 1, 16)
        first_balloon = main.HOME_BIRTHDAY_BALLOON_POINTS[0]
        second_balloon = main.HOME_BIRTHDAY_BALLOON_POINTS[1]
        self.assertEqual(
            main.home_birthday_balloon_index_at(first_balloon, birthday_date),
            0,
        )
        for index, balloon_position in enumerate(main.HOME_BIRTHDAY_BALLOON_POINTS):
            with self.subTest(balloon_index=index):
                self.assertEqual(
                    main.home_birthday_balloon_index_at(balloon_position, birthday_date),
                    index,
                )
        small_balloon_offset = len(main.HOME_BIRTHDAY_BALLOON_POINTS)
        for index, balloon_position in enumerate(main.HOME_BIRTHDAY_SMALL_BALLOON_POINTS):
            with self.subTest(small_balloon_index=index):
                self.assertEqual(
                    main.home_birthday_balloon_index_at(balloon_position, birthday_date),
                    small_balloon_offset + index,
                )
        self.assertIsNone(
            main.home_birthday_balloon_index_at(first_balloon, date(2026, 1, 15))
        )
        birthday_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        birthday_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            birthday_surface,
            birthday_date,
            birthday_balloons_visible=set(
                range(
                    1,
                    len(main.HOME_BIRTHDAY_BALLOON_POINTS)
                    + len(main.HOME_BIRTHDAY_SMALL_BALLOON_POINTS),
                )
            ),
        )
        self.assertEqual(birthday_surface.get_at(first_balloon)[:3], (18, 24, 36))
        self.assertEqual(birthday_surface.get_at(second_balloon)[:3], (76, 174, 231))
        plain_popped_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        plain_popped_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            plain_popped_surface,
            birthday_date,
            birthday_balloons_visible=set(),
        )
        animated_birthday_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        animated_birthday_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(
            animated_birthday_surface,
            birthday_date,
            birthday_balloons_visible=set(),
            birthday_balloon_pop_animations={
                index: main.HOME_BIRTHDAY_BALLOON_POP_DURATION / 2
                for index in range(
                    len(main.HOME_BIRTHDAY_BALLOON_POINTS)
                    + len(main.HOME_BIRTHDAY_SMALL_BALLOON_POINTS)
                )
            },
        )
        self.assertNotEqual(
            pygame.image.tobytes(animated_birthday_surface, "RGB"),
            pygame.image.tobytes(plain_popped_surface, "RGB"),
        )

        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        surface.fill((18, 24, 36))
        original_pixels = pygame.image.tobytes(surface, "RGB")
        Game.draw_home_seasonal_decorations(surface, date(2026, 7, 5))
        self.assertEqual(pygame.image.tobytes(surface, "RGB"), original_pixels)
        unrelated_turkey_colors = {
            surface.get_at((x, y))[:3]
            for x in range(665, 825)
            for y in range(470, 630)
        }
        self.assertNotIn((125, 70, 42), unrelated_turkey_colors)

        main.draw_map_selection(
            surface,
            "Classic",
            False,
            {"Classic", "Loop", "Cross"},
            0,
            set(),
            "classic",
            seasonal_date=date(2026, 7, 4),
        )
        self.assertNotEqual(surface.get_at((790, 100))[:3], (18, 24, 36))
        main.draw_map_selection(
            surface,
            "Independence!",
            False,
            {"Classic", "Loop", "Cross"},
            0,
            set(),
            "classic",
            seasonal_date=date(2026, 7, 5),
        )
        self.assertEqual(surface.get_at((790, 100))[:3], (18, 24, 36))

        birthday_game = Game(main.get_map_path("birthday rush"), map_name="birthday rush")
        with patch.object(
            Game,
            "draw_home_seasonal_decorations",
            wraps=Game.draw_home_seasonal_decorations,
        ) as home_decorations:
            birthday_game.draw(surface)
        home_decorations.assert_not_called()

    def test_other_active_seasonal_decorations_trigger_click_animations(self):
        examples = (
            ("halloween", date(2026, 10, 31), (710, 128)),
            ("holi", main.holi_date(2026), (685, 120)),
            ("earth_day", date(2026, 4, 22), (748, 397)),
            ("back_to_school", date(2026, 8, 19), (740, 485)),
            ("pi_day", date(2026, 3, 14), (744, 470)),
            ("st_patricks_day", date(2026, 3, 17), (767, 420)),
            ("diwali", main.diwali_date(2026), (570, 580)),
            ("lunar_new_year", main.lunar_new_year_date(2026), (690, 145)),
            ("independence_day", date(2026, 7, 4), (680, 140)),
            ("easter", main.easter_date(2026), (668, 547)),
        )
        for theme, active_date, position in examples:
            with self.subTest(theme=theme):
                target = main.home_seasonal_decoration_at(position, active_date)
                self.assertIsNotNone(target)
                self.assertEqual(target[0], theme)
                self.assertIsNone(main.home_seasonal_decoration_at(position, date(2026, 7, 5)))

        active_date = date(2026, 10, 31)
        effect = (*main.home_seasonal_decoration_at((710, 128), active_date),
                  main.HOME_SEASONAL_CLICK_ANIMATION_DURATION / 2)
        plain_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        animated_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        plain_surface.fill((18, 24, 36))
        animated_surface.fill((18, 24, 36))
        Game.draw_home_seasonal_decorations(plain_surface, active_date)
        Game.draw_home_seasonal_decorations(
            animated_surface,
            active_date,
            seasonal_click_animations=(effect,),
        )
        self.assertNotEqual(
            pygame.image.tobytes(animated_surface, "RGB"),
            pygame.image.tobytes(plain_surface, "RGB"),
        )
        themed_effects = set()
        for theme, active_date, position in examples:
            target = main.home_seasonal_decoration_at(position, active_date)
            themed_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
            themed_surface.fill((18, 24, 36))
            main.draw_home_seasonal_click_animation(
                themed_surface,
                theme,
                (300, 300),
                target[2],
                0.5,
            )
            themed_effects.add(pygame.image.tobytes(themed_surface, "RGB"))
        self.assertEqual(len(themed_effects), len(examples))

    def test_birthday_rush_is_available_only_on_january_sixteenth(self):
        map_name = "birthday rush"

        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 1, 16)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 1, 15)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 1, 17)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 7, 16)))

    def test_birthday_rush_spawns_cakes_falling_onto_the_spiral_path(self):
        game = Game(main.get_map_path("birthday rush"), map_name="birthday rush")
        self.assertEqual(game.path_points, MAPS["Spiral"])
        self.assertGreaterEqual(game.cake_spawn_timer, 7.0)
        self.assertLessEqual(game.cake_spawn_timer, 15.0)

        game.cake_spawn_timer = 0.1
        game.enemies_paused = True
        with patch.object(main.random, "randrange", return_value=1):
            with patch.object(main.random, "uniform", side_effect=[0.5, 120, 10]):
                game.update(0.1)

        cake = game.enemies[0]
        self.assertEqual(cake.type, "cake")
        self.assertTrue(cake.falling)
        self.assertEqual(cake.segment, 1)
        self.assertLess(cake.y, 0)
        self.assertGreater(cake.fall_target[1], 0)
        cake.update(2.0, [])
        self.assertFalse(cake.falling)
        self.assertEqual((cake.x, cake.y), cake.fall_target)

        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        cake.draw(surface)
        self.assertIn("cake", main.BESTIARY)
        self.assertEqual(game.cake_spawn_timer, 10)

    def test_birthday_rush_draws_no_spiral_plants(self):
        birthday_rush = Game(main.get_map_path("birthday rush"), map_name="birthday rush")
        spiral = Game(MAPS["Spiral"], map_name="Spiral")
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        with patch.object(birthday_rush, "draw_grass_texture", wraps=birthday_rush.draw_grass_texture) as draw_plants:
            birthday_rush.draw(surface)
        draw_plants.assert_not_called()

        with patch.object(spiral, "draw_grass_texture", wraps=spiral.draw_grass_texture) as draw_plants:
            spiral.draw(surface)
        draw_plants.assert_called()

    def test_birthday_rush_uses_its_bright_birthday_background(self):
        birthday_rush = Game(main.get_map_path("birthday rush"), map_name="birthday rush")
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        birthday_rush.draw(surface)

        self.assertEqual(birthday_rush.background_color, (255, 225, 175))
        self.assertEqual(surface.get_at((839, 639))[:3], birthday_rush.background_color)

    def test_thrillero_is_available_only_on_halloween(self):
        map_name = "ThRiLlErO"

        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 10, 31)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 10, 30)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 11, 1)))

    def test_muddy_mud_is_available_only_on_earth_day(self):
        map_name = "muddy mud"

        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 4, 22)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 4, 21)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 4, 23)))

    def test_pi_day_fish_map_is_available_only_on_march_fourteenth(self):
        map_name = "1 fish, 2 fish, pi fish, pie fish"

        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 3, 14)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 3, 13)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 3, 15)))

    def test_pi_day_map_has_four_swimming_fish_that_drop_their_enemies_onto_classic_path(self):
        map_name = "1 fish, 2 fish, pi fish, pie fish"
        game = Game(main.get_map_path(map_name), map_name=map_name, sandbox=True)
        classic = Game(MAPS["Classic"], map_name="Classic", sandbox=True)
        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertEqual(len(game.pi_day_fish), 4)
        self.assertEqual(classic.pi_day_fish, [])

        fish_start_positions = [(fish.x, fish.y) for fish in game.pi_day_fish]
        for fish in game.pi_day_fish:
            fish.drop_timer = 0.1
        game.enemies_paused = True
        with patch.object(main.random, "choice", return_value="ground"):
            with patch.object(main.random, "randrange", return_value=1):
                with patch.object(main.random, "uniform", return_value=0.5):
                    game.update(0.1)

        self.assertEqual(len(game.enemies), 5)
        self.assertEqual(
            [enemy.type for enemy in game.enemies],
            ["ground", "ground", "ground", "pi", "pie"],
        )
        self.assertTrue(all(enemy.falling for enemy in game.enemies))
        self.assertNotEqual(
            [(fish.x, fish.y) for fish in game.pi_day_fish],
            fish_start_positions,
        )

        for enemy in game.enemies:
            start = game.path_points[enemy.segment]
            end = game.path_points[enemy.segment + 1]
            self.assertEqual(
                game._distance_to_segment(*enemy.fall_target, *start, *end),
                0,
            )
            landing_point = enemy.fall_target
            enemy.update(10, [])
            self.assertFalse(enemy.falling)
            self.assertEqual((enemy.x, enemy.y), landing_point)
            enemy.update(0.1, [])
            self.assertNotEqual((enemy.x, enemy.y), landing_point)

    def test_pi_and_pie_enemies_have_distinct_drawings(self):
        pi_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="pi")
        pie_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="pie")
        pi_enemy.x = pie_enemy.x = 100
        pi_enemy.y = pie_enemy.y = 100
        pi_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        pie_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        pi_surface.fill((0, 0, 0))
        pie_surface.fill((0, 0, 0))

        pi_enemy.draw(pi_surface)
        pie_enemy.draw(pie_surface)

        self.assertNotEqual(
            pygame.image.tobytes(pi_surface, "RGB"),
            pygame.image.tobytes(pie_surface, "RGB"),
        )
        self.assertEqual(pi_surface.get_at((100, 91))[:3], (255, 245, 220))
        self.assertEqual(pi_surface.get_at((92, 108))[:3], (255, 245, 220))
        self.assertEqual(pi_surface.get_at((107, 108))[:3], (255, 245, 220))
        self.assertIn("pi", main.BESTIARY)
        self.assertIn("pie", main.BESTIARY)

    def test_pi_day_fish_draw_spawn_count_and_special_enemy_markers(self):
        rendered_fish = []
        for fish_index in range(4):
            fish = main.PiDayFish(fish_index, (8.0, 14.0))
            fish.x = 100
            fish.y = 120
            surface = pygame.Surface((main.WIDTH, main.HEIGHT))
            surface.fill((0, 0, 0))
            fish.draw(surface)
            rendered_fish.append(surface)

        marker_area = pygame.Rect(90, 91, 20, 17)
        for surface in rendered_fish[:2]:
            self.assertTrue(any(
                surface.get_at((x, y))[:3] == (255, 255, 255)
                for x in range(marker_area.left + 2, marker_area.right - 2)
                for y in range(marker_area.top + 2, marker_area.bottom - 2)
            ))
        self.assertEqual(rendered_fish[2].get_at((97, 100))[:3], (255, 255, 255))
        self.assertEqual(rendered_fish[3].get_at((101, 98))[:3], (245, 180, 95))

    def test_hats_away_is_available_only_on_st_patricks_day(self):
        map_name = "hat's away!"

        self.assertTrue(main.is_seasonal_map_available(map_name, date(2026, 3, 17)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 3, 16)))
        self.assertFalse(main.is_seasonal_map_available(map_name, date(2026, 3, 18)))

    def test_circle_of_lamps_is_available_on_diwali_in_india(self):
        map_name = "circle of lamps"
        diwali_dates = {
            2025: date(2025, 10, 20),
            2026: date(2026, 11, 8),
            2027: date(2027, 10, 29),
            2028: date(2028, 10, 17),
            2029: date(2029, 11, 5),
            2030: date(2030, 10, 26),
            2031: date(2031, 11, 14),
        }

        for year, diwali in diwali_dates.items():
            with self.subTest(year=year):
                self.assertEqual(main.diwali_date(year), diwali)
                self.assertTrue(main.is_seasonal_map_available(map_name, diwali))
                self.assertFalse(main.is_seasonal_map_available(map_name, diwali - main.timedelta(days=1)))
                self.assertFalse(main.is_seasonal_map_available(map_name, diwali + main.timedelta(days=1)))

    def test_circle_of_lamps_moves_four_lamps_and_lights_towers_on_contact(self):
        map_name = "circle of lamps"
        game = Game(main.get_map_path(map_name), map_name=map_name, sandbox=True)
        classic = Game(MAPS["Classic"], map_name="Classic", sandbox=True)
        tower = Tower(400, 300)
        game.towers.append(tower)
        lamp = game.diwali_lamps[0]
        lamp.x, lamp.y = 370, 300
        lamp.vx, lamp.vy = 100, 0
        initial_position = (lamp.x, lamp.y)

        game.update(0.1)

        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertEqual(len(game.diwali_lamps), 4)
        self.assertEqual(classic.diwali_lamps, [])
        self.assertNotEqual((lamp.x, lamp.y), initial_position)
        self.assertEqual(tower.burning_timer, 10.0)

    def test_burning_tower_requires_forty_dollars_to_extinguish_by_clicking(self):
        game = Game(main.get_map_path("circle of lamps"), map_name="circle of lamps", sandbox=True)
        tower = Tower(200, 200)
        tower.burning_timer = 5.0
        game.towers.append(tower)

        game.money = 39
        self.assertTrue(game.upgrade_tower((200, 200)))
        self.assertEqual(tower.burning_timer, 5.0)
        self.assertEqual(game.money, 39)

        game.money = 40
        self.assertTrue(game.upgrade_tower((200, 200)))
        self.assertEqual(tower.burning_timer, 0.0)
        self.assertEqual(game.money, 0)
        self.assertEqual(tower.health, 120)

    def test_burning_tower_is_destroyed_after_ten_seconds(self):
        game = Game(main.get_map_path("circle of lamps"), map_name="circle of lamps", sandbox=True)
        game.enemies_paused = True
        tower = Tower(400, 300)
        tower.burning_timer = 10.0
        game.towers.append(tower)
        for lamp in game.diwali_lamps:
            lamp.x, lamp.y = 700, 500
            lamp.vx = 0
            lamp.vy = 0

        game.update(9.9)
        self.assertIn(tower, game.towers)
        self.assertAlmostEqual(tower.burning_timer, 0.1)

        game.update(0.1)
        self.assertNotIn(tower, game.towers)

    def test_burning_tower_draws_flames_and_timer(self):
        tower = Tower(200, 200)
        tower.burning_timer = 10.0
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        tower.draw(surface, show_range=False)

        flame_colors = {(225, 65, 20), (255, 185, 45)}
        self.assertTrue(any(
            surface.get_at((x, y))[:3] in flame_colors
            for x in range(175, 226)
            for y in range(175, 200)
        ))

    def test_leprechaun_throws_one_hat_every_twenty_seconds_at_a_random_living_enemy(self):
        leprechaun = main.Leprechaun()
        leprechaun.vx = 0
        leprechaun.vy = 0
        leprechaun.turn_timer = 100
        leprechaun.throw_timer = 20
        first_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        second_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        first_enemy.hp = 0
        coins = []
        explosions = []

        leprechaun.update(19.9, [first_enemy, second_enemy], coins, explosions)
        self.assertIsNone(leprechaun.hat)

        with patch.object(main.random, "choice", return_value=second_enemy):
            leprechaun.update(0.11, [first_enemy, second_enemy], coins, explosions)

        self.assertIsNotNone(leprechaun.hat)
        self.assertIs(leprechaun.hat.target, second_enemy)
        self.assertAlmostEqual(leprechaun.throw_timer, 20.0)

    def test_leprechaun_runs_throws_hat_at_random_enemy_and_does_not_reward_hat_kill(self):
        map_name = "hat's away!"
        game = Game(main.get_map_path(map_name), map_name=map_name, sandbox=True)
        classic = Game(MAPS["Classic"], map_name="Classic", sandbox=True)
        target = Enemy(MAPS["Classic"], speed=0, hp=100, reward=25)
        target.x = game.leprechaun.x + 5
        target.y = game.leprechaun.y - 20
        another_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=25)
        game.enemies = [target, another_enemy]
        game.wave_ready = True
        game.leprechaun.throw_timer = 0.1
        game.leprechaun.turn_timer = 10
        initial_money = game.money
        initial_kills = game.enemy_kills["ground"]
        initial_leprechaun_position = (game.leprechaun.x, game.leprechaun.y)

        with patch.object(main.random, "choice", return_value=target):
            game.update(0.1)

        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertIsNone(classic.leprechaun)
        self.assertNotEqual(
            (game.leprechaun.x, game.leprechaun.y),
            initial_leprechaun_position,
        )
        self.assertEqual(game.money, initial_money)
        self.assertNotIn(target, game.enemies)
        self.assertIn(another_enemy, game.enemies)
        self.assertEqual(game.enemy_kills["ground"], initial_kills + 1)
        self.assertTrue(game.leprechaun_coin_bursts)
        self.assertTrue(any(isinstance(effect, main.Explosion) for effect in game.explosions))

    def test_leprechaun_coin_burst_fades_and_expires_without_collection(self):
        burst = main.LeprechaunCoinBurst(100, 100)
        initial_positions = [(coin["x"], coin["y"]) for coin in burst.coins]

        self.assertTrue(burst.update(0.5))
        self.assertNotEqual(
            [(coin["x"], coin["y"]) for coin in burst.coins],
            initial_positions,
        )
        self.assertFalse(burst.update(2.0))

    def test_boom_boom_launches_a_firework_every_twelve_seconds(self):
        game = Game(main.get_map_path("boom boom"), map_name="boom boom", sandbox=True)
        game.enemies_paused = True
        game.wave_ready = True
        target = Enemy(MAPS["Classic"], speed=0, hp=200, reward=1)
        target.x, target.y = 200, 200
        game.enemies = [target]
        classic = Game(MAPS["Classic"], sandbox=True)

        with patch.object(main.random, "choice", return_value=target):
            with patch.object(main.random, "uniform", return_value=200):
                game.update(11.9)
                self.assertEqual(game.boom_boom_fireworks, [])
                game.update(0.11)

        self.assertEqual(len(game.boom_boom_fireworks), 1)
        self.assertFalse(game.boom_boom_fireworks[0].glitchy)
        self.assertEqual(game.boom_boom_timer, 12.0)
        self.assertEqual(classic.boom_boom_fireworks, [])

    def test_boom_boom_firework_damages_enemies_and_kills_spawn_tower_harming_fireworks(self):
        game = Game(main.get_map_path("boom boom"), map_name="boom boom", sandbox=True)
        tower = Tower(180, 100)
        wounded_enemy = Enemy(MAPS["Classic"], speed=0, hp=200, reward=1)
        killed_enemy = Enemy(MAPS["Classic"], speed=0, hp=80, reward=1)
        wounded_enemy.x, wounded_enemy.y = 60, 100
        killed_enemy.x, killed_enemy.y = 100, 100
        game.towers = [tower]
        game.enemies = [wounded_enemy, killed_enemy]
        game.boom_boom_fireworks = [
            main.SeasonalFirework(0, 100, 200, 100, damage=80)
        ]

        game.update_boom_boom_fireworks(1.0)

        self.assertEqual(wounded_enemy.hp, 120)
        self.assertTrue(killed_enemy.is_dead())
        glitchy_fireworks = [
            firework for firework in game.boom_boom_fireworks if firework.glitchy
        ]
        self.assertEqual(len(glitchy_fireworks), 1)
        self.assertEqual((glitchy_fireworks[0].x, glitchy_fireworks[0].y), (100, 100))

        game.update_boom_boom_fireworks(0.25)
        self.assertEqual(tower.health, 85)

    def test_homework_is_available_during_the_monday_to_sunday_week_containing_august_19(self):
        map_name = "homework"
        expected_ranges = {
            2025: (date(2025, 8, 18), date(2025, 8, 24)),
            2026: (date(2026, 8, 17), date(2026, 8, 23)),
            2027: (date(2027, 8, 16), date(2027, 8, 22)),
        }

        for year, (week_start, week_end) in expected_ranges.items():
            with self.subTest(year=year):
                self.assertTrue(main.is_seasonal_map_available(map_name, week_start))
                self.assertTrue(main.is_seasonal_map_available(map_name, week_end))
                self.assertFalse(main.is_seasonal_map_available(map_name, week_start - main.timedelta(days=1)))
                self.assertFalse(main.is_seasonal_map_available(map_name, week_end + main.timedelta(days=1)))

    def test_homework_reuses_classic_path_and_freezes_three_enemies_on_a_ten_second_cycle(self):
        game = Game(main.get_map_path("homework"), map_name="homework", sandbox=True)
        enemies = [
            Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
            for _ in range(4)
        ]
        for index, enemy in enumerate(enemies):
            enemy.x = 100 + index * 30
            enemy.y = 100
        game.enemies = enemies
        game.wave_ready = True
        game.homework_timer = 0.1

        with patch.object(main.random, "sample", return_value=enemies[:3]) as sample:
            game.update(0.1)

        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertEqual(game.background_color, (48, 57, 78))
        self.assertEqual(sample.call_count, 1)
        self.assertEqual([enemy.homework_frozen_timer for enemy in enemies], [2.9, 2.9, 2.9, 0.0])
        self.assertAlmostEqual(game.homework_timer, 10.0)

    def test_homework_freeze_stops_enemy_and_medic_until_three_seconds_expire(self):
        enemy = Enemy(MAPS["Classic"], speed=100, hp=100, reward=1)
        enemy.x, enemy.y = 100, 100
        enemy.homework_frozen_timer = 3.0
        enemy.update(2.5, [])
        self.assertEqual((enemy.x, enemy.y), (100, 100))
        self.assertAlmostEqual(enemy.homework_frozen_timer, 0.5)

        enemy.update(0.5, [])
        self.assertEqual((enemy.x, enemy.y), (100, 100))
        self.assertEqual(enemy.homework_frozen_timer, 0)
        enemy.update(0.1, [])
        self.assertNotEqual((enemy.x, enemy.y), (100, 100))

        medic = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="medic")
        ally = Enemy(MAPS["Classic"], speed=0, hp=50, reward=1)
        medic.x = ally.x = 100
        medic.y = ally.y = 100
        medic.homework_frozen_timer = 1.0
        medic.heal_touching_allies([medic, ally], 1.0)
        self.assertEqual(ally.hp, 50)

        game = Game(main.get_map_path("homework"), map_name="homework", sandbox=True)
        frozen_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        moving_enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        frozen_enemy.x, frozen_enemy.y = 100, 100
        moving_enemy.x, moving_enemy.y = 110, 100
        frozen_enemy.homework_frozen_timer = 1.0
        game.enemies = [frozen_enemy, moving_enemy]
        game.separate_enemies()
        self.assertEqual((frozen_enemy.x, frozen_enemy.y), (100, 100))
        self.assertNotEqual((moving_enemy.x, moving_enemy.y), (110, 100))

    def test_homework_freeze_draws_an_animated_book_and_pencil(self):
        enemy = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1)
        enemy.homework_frozen_timer = 3.0
        first_frame = pygame.Surface((main.WIDTH, main.HEIGHT))
        second_frame = pygame.Surface((main.WIDTH, main.HEIGHT))

        enemy.draw(first_frame)
        enemy.homework_animation_time = 0.1
        enemy.draw(second_frame)

        self.assertNotEqual(
            pygame.image.tobytes(first_frame, "RGB"),
            pygame.image.tobytes(second_frame, "RGB"),
        )

    def test_muddy_mud_earth_enemies_emerge_off_path_and_join_classic_route(self):
        game = Game(main.get_map_path("muddy mud"), map_name="muddy mud")
        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertGreaterEqual(game.earth_spawn_timer, 8.0)
        self.assertLessEqual(game.earth_spawn_timer, 14.0)
        game.earth_spawn_timer = 0.1
        game.enemies_paused = True

        with patch.object(main.random, "uniform", return_value=100):
            game.update(0.1)

        earth = game.enemies[0]
        self.assertEqual(earth.type, "earth")
        self.assertEqual((earth.x, earth.y), (100, 100))
        self.assertEqual(earth.earth_join_target, (100.0, 200.0))
        self.assertGreater(earth.earth_rumble_timer, 0)
        self.assertEqual(earth.earth_emerge_timer, 0)
        self.assertEqual(game.earth_spawn_timer, 100)

        earth.base_speed = 200
        earth.update(0.5, [])
        self.assertAlmostEqual(earth.earth_rumble_timer, 0.3)
        self.assertEqual(earth.earth_emerge_timer, 0)
        earth.update(0.4, [])
        self.assertEqual(earth.earth_rumble_timer, 0)
        self.assertEqual(earth.earth_emerge_timer, 0.45)
        earth.update(0.5, [])
        earth.update(1.0, [])
        self.assertEqual((earth.x, earth.y), (100.0, 200.0))
        self.assertIsNone(earth.earth_join_target)
        earth.update(0.1, [])
        self.assertGreater(earth.x, 100)

        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        earth.draw(surface)
        self.assertIn("earth", main.BESTIARY)

    def test_earth_enemy_rumble_is_visibly_animated_before_emerging(self):
        earth = Enemy(MAPS["Classic"], speed=5.0, hp=180, reward=18, enemy_type="earth")
        earth.x, earth.y = 200, 200
        earth.earth_rumble_timer = 0.8
        earth.earth_rumble_time = 0.05
        first_frame = pygame.Surface((main.WIDTH, main.HEIGHT))
        second_frame = pygame.Surface((main.WIDTH, main.HEIGHT))

        earth.draw(first_frame)
        earth.earth_rumble_time = 0.12
        earth.draw(second_frame)

        self.assertTrue(earth.earth_rumble_timer > 0)
        self.assertEqual(earth.earth_emerge_timer, 0)
        self.assertNotEqual(
            pygame.image.tobytes(first_frame, "RGB"),
            pygame.image.tobytes(second_frame, "RGB"),
        )

    def test_non_earth_day_maps_do_not_spawn_earth_enemies(self):
        classic = Game(MAPS["Classic"], map_name="Classic")
        self.assertEqual(classic.earth_spawn_timer, 0)
        self.assertFalse(main.SEASONAL_MAPS["ThRiLlErO"].get("earth_spawn_interval"))

    def test_thrillero_reuses_classic_path_and_has_pumpkin_spotlights(self):
        game = Game(main.get_map_path("ThRiLlErO"), map_name="ThRiLlErO")
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertIsNotNone(game.pumpkin_spotlights)
        game.update(1.0)
        self.assertEqual(game.pumpkin_spotlights.time, 1.0)
        game.draw(surface)

        self.assertEqual(surface.get_at((150, 300))[:3], game.background_color)
        self.assertEqual(surface.get_at((300, 300))[:3], (5, 4, 12))

    def test_pumpkin_spotlight_reveals_beams_and_draws_pumpkins(self):
        spotlights = main.PumpkinSpotlights()
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        surface.fill((200, 200, 200))

        spotlights.draw(surface)

        self.assertEqual(surface.get_at((420, 300))[:3], (5, 4, 12))
        self.assertEqual(surface.get_at((134, 300))[:3], (200, 200, 200))
        self.assertEqual(surface.get_at((220, 300))[:3], (5, 4, 12))
        self.assertNotEqual(surface.get_at((134, 45))[:3], (200, 200, 200))

    def test_gobble_gobble_reuses_classic_path_and_has_a_turkey(self):
        map_name = "Gobble Gobble"
        game = Game(main.get_map_path(map_name), map_name=map_name)
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        self.assertEqual(game.path_points, MAPS["Classic"])
        self.assertIsNotNone(game.turkey)
        game.draw(surface)
        self.assertEqual(surface.get_at((420, 330))[:3], (125, 70, 42))

        game.spawn_enemy()
        self.assertEqual(game.enemies[0].type, "ground")

    def test_turkey_eats_touching_towers_and_enemies(self):
        turkey = main.Turkey()
        turkey.x, turkey.y = 200, 200
        tower = Tower(200, 200, "basic")
        enemy = Enemy([(100, 100), (300, 100)], speed=0, hp=100, reward=1)
        enemy.x, enemy.y = 200, 200
        towers = [tower]
        enemies = [enemy]
        turkey.target_timer = 100
        turkey.target = tower

        turkey.update(0.1, towers, enemies)
        self.assertEqual(towers, [])
        self.assertEqual(enemies, [enemy])
        self.assertIsNone(turkey.target)
        self.assertEqual(turkey.eating_timer, turkey.eating_duration)

        turkey.update(0.4, towers, enemies)
        self.assertAlmostEqual(turkey.eating_timer, turkey.eating_duration - 0.4)
        turkey.eat_cooldown = 0
        turkey.target_timer = 100
        turkey.target = enemy
        turkey.eating_timer = 0
        turkey.update(0.1, towers, enemies)
        self.assertLessEqual(enemy.hp, 0)
        self.assertEqual(turkey.eating_timer, turkey.eating_duration)

    def test_turkey_draws_a_different_pose_during_eating_animation(self):
        turkey = main.Turkey()
        turkey.x, turkey.y = 200, 200
        idle_surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        eating_surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        turkey.draw(idle_surface)
        turkey.eating_timer = turkey.eating_duration * 0.75
        turkey.draw(eating_surface)

        self.assertNotEqual(
            pygame.image.tobytes(idle_surface, "RGB"),
            pygame.image.tobytes(eating_surface, "RGB"),
        )

    def test_calendar_month_navigation_wraps_year_boundaries(self):
        self.assertEqual(main.shift_calendar_month(date(2026, 12, 1), 1), date(2027, 1, 1))
        self.assertEqual(main.shift_calendar_month(date(2027, 1, 1), -1), date(2026, 12, 1))
        self.assertEqual(main.shift_calendar_month(date(2026, 6, 1), 12), date(2027, 6, 1))

    def test_seasonal_date_panel_draws_calendar_days_and_month_controls(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        buttons = main.draw_seasonal_date_panel(
            surface, date(2028, 2, 25), date(2028, 2, 1)
        )

        self.assertEqual(set(buttons), {"previous_month", "next_month", "close", "days"})
        self.assertEqual(len(buttons["days"]), 29)
        self.assertTrue(buttons["days"][25].collidepoint(buttons["days"][25].center))
        self.assertTrue(buttons["previous_month"].collidepoint(buttons["previous_month"].center))
        self.assertTrue(buttons["next_month"].collidepoint(buttons["next_month"].center))

    def test_backstory_trailer_draws_animated_scenes(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        frames = []
        self.assertEqual(
            main.BACKSTORY_STORY_LINES,
            (
                "Another great war has occured, and the only survivors are",
                "You and, sick-man stickman?!? Anyway, with the enemies",
                "marching in, you have to stop them. Or else, they will",
                "quickly end you. Let's hope sick-man stickman can help!",
            ),
        )

        for scene_index in range(main.BACKSTORY_SCENE_COUNT):
            elapsed = scene_index * main.BACKSTORY_SCENE_DURATION
            self.assertEqual(main.draw_backstory(surface, elapsed), scene_index)
            frames.append(pygame.image.tobytes(surface, "RGB"))
            if scene_index == 1:
                self.assertEqual(surface.get_at((480, 296))[:3], (255, 220, 90))

        self.assertEqual(len(set(frames)), main.BACKSTORY_SCENE_COUNT)
        first_scene_frame = frames[0]
        main.draw_backstory(surface, 1.0)
        self.assertNotEqual(pygame.image.tobytes(surface, "RGB"), first_scene_frame)
        self.assertEqual(
            main.draw_backstory(surface, main.BACKSTORY_DURATION - 0.01),
            main.BACKSTORY_SCENE_COUNT - 1,
        )

    def test_seasonal_maps_menu_shows_present_maze_when_closed(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        buttons = main.draw_seasonal_maps_menu(surface, date(2026, 12, 25))

        self.assertEqual(
            set(buttons),
            {
                "present maze", "Gobble Gobble", "paint dash",
                "birthday rush", "ThRiLlErO", "muddy mud", "homework",
                "1 fish, 2 fish, pi fish, pie fish", "select_date",
            },
        )
        self.assertNotIn("hat's away!", buttons)
        self.assertNotIn("circle of lamps", buttons)
        self.assertIn("select_date", buttons)
        self.assertEqual(buttons["select_date"], main.SEASONAL_MAPS_DATE_RECT)
        self.assertEqual(main.SEASONAL_MAPS["present maze"]["holiday"], "Christmas")
        self.assertEqual(main.SEASONAL_MAPS["present maze"]["start"], (12, 24))
        self.assertEqual(main.SEASONAL_MAPS["present maze"]["end"], (12, 26))
        self.assertEqual(main.SEASONAL_MAPS["Gobble Gobble"]["holiday"], "Thanksgiving")
        self.assertEqual(main.SEASONAL_MAPS["paint dash"]["holiday"], "Holi")
        self.assertEqual(main.SEASONAL_MAPS["birthday rush"]["holiday"], "Birthday")
        self.assertEqual(main.SEASONAL_MAPS["ThRiLlErO"]["holiday"], "Halloween")
        self.assertEqual(main.SEASONAL_MAPS["muddy mud"]["holiday"], "Earth Day")
        self.assertEqual(main.SEASONAL_MAPS["homework"]["holiday"], "Back to School")
        self.assertEqual(main.SEASONAL_MAPS["1 fish, 2 fish, pi fish, pie fish"]["holiday"], "Pi Day")
        self.assertEqual(main.SEASONAL_MAPS["hat's away!"]["holiday"], "St. Patrick's Day")
        self.assertEqual(main.SEASONAL_MAPS["circle of lamps"]["holiday"], "Diwali")
        self.assertEqual(main.SEASONAL_MAPS["boom boom"]["holiday"], "Lunar New Year")
        self.assertEqual(main.SEASONAL_MAPS["Independence!"]["holiday"], "Independence Day")
        self.assertEqual(main.SEASONAL_MAPS["That's the easter bunny!"]["holiday"], "Easter")

    def test_seasonal_maps_menu_scroll_reveals_bottom_entries_inside_viewport(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        scroll_limit = main.seasonal_maps_scroll_limit(len(main.SEASONAL_MAPS))
        self.assertGreater(scroll_limit, 0)

        top_buttons = main.draw_seasonal_maps_menu(surface, date(2026, 12, 25))
        bottom_buttons = main.draw_seasonal_maps_menu(
            surface,
            date(2026, 12, 25),
            scroll_offset=scroll_limit + 100,
        )

        map_name = "That's the easter bunny!"
        self.assertNotIn(map_name, top_buttons)
        self.assertEqual(bottom_buttons[map_name].height, 52)
        self.assertEqual(bottom_buttons[map_name].bottom, main.SEASONAL_MAPS_VIEWPORT_RECT.bottom)
        self.assertLess(bottom_buttons[map_name].bottom, main.SEASONAL_MAPS_BACK_RECT.top)

    def test_present_maze_reuses_spiral_path_and_draws_side_presents(self):
        map_name = "present maze"
        game = Game(main.get_map_path(map_name), map_name=map_name)
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        self.assertEqual(game.path_points, MAPS["Spiral"])
        self.assertNotEqual(game.background_color, main.MAP_BACKGROUNDS["Spiral"])
        game.draw(surface)

        self.assertEqual(surface.get_at((166, 162))[:3], (205, 55, 60))

    def test_present_enemies_sometimes_emerge_from_a_present_box(self):
        map_name = "present maze"
        game = Game(main.get_map_path(map_name), map_name=map_name)
        game.wave_index = 0
        game.spawned = 0
        box_x, box_y = main.SEASONAL_MAPS[map_name]["present_boxes"][0]

        with patch.object(main.random, "random", return_value=0.0):
            with patch.object(main.random, "choice", return_value=(box_x, box_y)):
                game.spawn_enemy()

        present = game.enemies[0]
        self.assertEqual(present.type, "present")
        self.assertEqual(present.segment, 0)
        self.assertAlmostEqual(present.x, box_x)
        self.assertEqual(present.y, 120)

    def test_save_file_is_stored_with_game(self):
        self.assertTrue(os.path.isabs(main.SAVE_FILE))
        self.assertEqual(
            os.path.dirname(main.SAVE_FILE),
            os.path.dirname(os.path.abspath(main.__file__)),
        )

    def test_gunner_unlocks_after_wave_six(self):
        self.assertEqual(TOWER_UNLOCK_WAVES["gunner"], 6)

        game = Game(MAPS["Classic"])
        game.highest_cleared_wave = 6
        game.wave_six_cleared = True
        game._apply_unlocks_from_progress()

        self.assertTrue(game.is_tower_unlocked("gunner"))

    def test_invalid_saved_wave_does_not_unlock_gunner(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic", "gunner"], "highest_cleared_wave": 99}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertFalse(game.is_tower_unlocked("gunner"))
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_gunner_moves_along_path_and_shoots(self):
        path = MAPS["Classic"]
        gunner = Tower(40, 200, "gunner", path)
        enemy = Enemy(path, speed=0, hp=100, reward=1)

        shot = gunner.update(0.7, [enemy])

        self.assertGreater(gunner.x, 40)
        self.assertIsNotNone(shot)

    def test_gunner_follows_path_forward_from_a_corner(self):
        path = MAPS["Classic"]
        gunner = Tower(280, 200, "gunner", path)

        gunner.update(1.0, [])

        self.assertGreater(gunner.y, 200)

    def test_shooter_ignores_unupgraded_nova_tower(self):
        path = [(40, 100), (300, 100)]
        shooter = Enemy(path, speed=0, hp=100, reward=1, enemy_type="shooter")
        nova = Tower(80, 100, "nova")
        basic = Tower(180, 100, "basic")

        shooter.update(1.0, [nova, basic])

        self.assertFalse(nova.shooter_immunity)
        self.assertEqual(len(shooter.projectiles), 1)
        self.assertIs(shooter.projectiles[0].target, basic)

        shooter.projectiles.clear()
        shooter.time_since_shot = 0.0
        shooter.update(1.0, [nova])
        self.assertEqual(shooter.projectiles, [])

    def test_tower_keeps_target_until_it_dies_or_leaves_range(self):
        path = [(40, 100), (800, 100)]
        tower = Tower(100, 100, "basic")
        tower.range = 100
        closest = Enemy(path, speed=0, hp=200, reward=1)
        next_closest = Enemy(path, speed=0, hp=200, reward=1)
        new_closest = Enemy(path, speed=0, hp=200, reward=1)
        closest.x, closest.y = 140, 100
        next_closest.x, next_closest.y = 160, 100
        new_closest.x, new_closest.y = 110, 100

        first_shot = tower.update(tower.cooldown, [closest, next_closest])
        self.assertIs(first_shot.target, closest)

        self.assertIsNone(tower.update(0.1, [closest, next_closest, new_closest]))
        self.assertIs(tower.target, closest)
        continued_shot = tower.update(tower.cooldown, [closest, next_closest, new_closest])
        self.assertIs(continued_shot.target, closest)

        closest.x = 250
        self.assertIsNone(tower.update(0.1, [closest, next_closest, new_closest]))
        self.assertIs(tower.target, new_closest)

        new_closest.hp = 0
        self.assertIsNone(tower.update(0.1, [closest, next_closest, new_closest]))
        self.assertIs(tower.target, next_closest)

    def test_independence_map_converts_a_random_shooter_every_ten_seconds(self):
        game = Game(main.get_map_path("Independence!"), map_name="Independence!", sandbox=True)
        game.wave_ready = True
        shooter = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="shooter")
        other_shooter = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="shooter")
        game.enemies = [shooter, other_shooter]

        with patch.object(main.random, "choice", return_value=other_shooter):
            game.update(9.9)
            self.assertEqual(other_shooter.independence_ally_timer, 0)
            game.update(0.11)

        self.assertEqual(other_shooter.independence_ally_timer, 20.0)
        self.assertEqual(shooter.independence_ally_timer, 0)

    def test_independence_shooter_targets_enemies_and_towers_ignore_it(self):
        path = [(40, 100), (800, 100)]
        shooter = Enemy(path, speed=0, hp=100, reward=1, enemy_type="shooter")
        target = Enemy(path, speed=0, hp=100, reward=1)
        shooter.x, shooter.y = 100, 100
        target.x, target.y = 120, 100
        shooter.independence_ally_timer = 20
        shooter.update(1.0, [Tower(110, 110)], [shooter, target])

        self.assertEqual(len(shooter.projectiles), 1)
        self.assertIs(shooter.projectiles[0].target, target)

        ally = Enemy(path, speed=0, hp=100, reward=1, enemy_type="shooter")
        ally.x, ally.y = 110, 100
        ally.independence_ally_timer = 20
        regular = Enemy(path, speed=0, hp=100, reward=1)
        regular.x, regular.y = 120, 100
        tower = Tower(100, 100, "basic")
        tower.update(1.0, [ally, regular])

        self.assertIs(tower.target, regular)
        player_shot = main.Projectile(100, 100, ally, 20, (255, 255, 255))
        self.assertFalse(player_shot.update(0.1))

    def test_independence_shooter_has_distinct_animated_ally_graphics(self):
        normal = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="shooter")
        ally = Enemy(MAPS["Classic"], speed=0, hp=100, reward=1, enemy_type="shooter")
        normal.x = ally.x = 200
        normal.y = ally.y = 200
        ally.independence_ally_timer = 20
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        normal.draw(surface)
        normal_frame = pygame.image.tobytes(surface, "RGB")

        surface.fill((0, 0, 0))
        ally.draw(surface)
        ally_frame = pygame.image.tobytes(surface, "RGB")
        self.assertNotEqual(normal_frame, ally_frame)

        first_frame = pygame.image.tobytes(surface, "RGB")
        ally.independence_animation_time = 0.5
        surface.fill((0, 0, 0))
        ally.draw(surface)
        second_frame = pygame.image.tobytes(surface, "RGB")
        self.assertNotEqual(first_frame, second_frame)

    def test_independence_shooter_disappears_after_twenty_seconds_without_reward(self):
        game = Game(main.get_map_path("Independence!"), map_name="Independence!", sandbox=True)
        game.wave_ready = True
        game.independence_shooter_timer = 9.0
        shooter = Enemy(MAPS["Classic"], speed=0, hp=100, reward=50, enemy_type="shooter")
        shooter.independence_ally_timer = 0.1
        game.enemies = [shooter]
        money = game.money

        game.update(0.11)

        self.assertNotIn(shooter, game.enemies)
        self.assertEqual(game.money, money)

    def test_easter_bunny_throws_eggs_that_hatch_into_chocolate_monsters(self):
        map_name = "That's the easter bunny!"
        game = Game(main.get_map_path(map_name), map_name=map_name, sandbox=True)
        classic = Game(MAPS["Classic"], map_name="Classic", sandbox=True)
        game.easter_bunny.throw_timer = 0.1
        game.wave_ready = True

        with patch.object(main.random, "randrange", return_value=2):
            with patch.object(main.random, "uniform", return_value=0.5):
                game.update_easter_bunny(0.11)

        self.assertEqual(len(game.easter_eggs), 1)
        egg = game.easter_eggs[0]
        self.assertEqual(egg.segment, 2)
        self.assertFalse(egg.landed)

        egg.landed = True
        egg.hatch_timer = 0.1
        game.update_easter_bunny(0.1)

        self.assertEqual(game.easter_eggs, [])
        self.assertEqual(len(game.enemies), 1)
        chocolate = game.enemies[0]
        self.assertEqual(chocolate.type, "chocolate")
        self.assertEqual(chocolate.segment, 2)
        self.assertEqual((chocolate.x, chocolate.y), (egg.target_x, egg.target_y))
        self.assertIsNotNone(game.easter_bunny)
        self.assertIsNone(classic.easter_bunny)
        self.assertIn("chocolate", main.BESTIARY)

    def test_easter_bunny_draws_a_woven_basket_with_eggs(self):
        bunny = main.EasterBunny()
        bunny.x, bunny.y = 200, 200
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        surface.fill((0, 0, 0))

        bunny.draw(surface)

        self.assertEqual(surface.get_at((220, 212))[:3], (165, 112, 62))
        self.assertEqual(surface.get_at((215, 203))[:3], (245, 215, 90))

    def test_walker_crossing_freeze_tower_unlocks_and_saves_cactus(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic", "freeze"], "highest_cleared_wave": 4}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            path = [(20, 100), (200, 100)]
            game = Game(path)
            game.towers.append(Tower(70, 100, "freeze"))
            game.walkers.append(main.Walker(100, 100, path))

            game.update(0.5)

            self.assertTrue(game.is_tower_unlocked("cactus"))
            self.assertIn("cactus", main.load_progress()[0])
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_cactus_damages_touching_enemies_without_moving(self):
        path = [(100, 100), (200, 100)]
        cactus = Tower(100, 100, "cactus")
        enemy = Enemy(path, speed=0, hp=100, reward=1)

        cactus.update(0.6, [enemy])

        self.assertEqual((cactus.x, cactus.y), (100, 100))
        self.assertLess(enemy.hp, 100)

    def test_maps_have_distinct_backgrounds(self):
        classic = Game(MAPS["Classic"], map_name="Classic")
        loop = Game(MAPS["Loop"], map_name="Loop")
        spiral = Game(MAPS["Spiral"], map_name="Spiral")

        self.assertNotEqual(classic.background_color, loop.background_color)
        self.assertNotEqual(loop.background_color, spiral.background_color)
        self.assertEqual(classic.map_name, "Classic")

    def test_game_has_nine_waves(self):
        self.assertEqual(len(WAVES), 9)

    def test_phantom_tower_unlocks_after_beating_wave_seven(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "highest_cleared_wave": 6}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            game = Game(MAPS["Classic"])
            self.assertFalse(game.is_tower_unlocked("phantom"))

            game.wave_index = 6
            game.spawned = WAVES[6]["count"]
            game.complete_wave_unlocks()

            self.assertEqual(game.highest_cleared_wave, 7)
            self.assertTrue(game.is_tower_unlocked("phantom"))
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_saved_phantom_unlock_does_not_bypass_wave_seven(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic", "phantom"], "highest_cleared_wave": 6}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            game = Game(MAPS["Classic"])
            self.assertFalse(game.is_tower_unlocked("phantom"))
            self.assertNotIn("phantom", game.unlocked_towers)
            self.assertFalse(
                next(
                    entry for entry in main.get_tower_directory_entries(
                        game.unlocked_towers, game.highest_cleared_wave, game.win_coins
                    )
                    if entry["tower_id"] == "phantom"
                )["unlocked"]
            )

            game.selected_tower = "phantom"
            game.place_tower((100, 100))
            self.assertFalse(any(tower.type == "phantom" for tower in game.towers))
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_wave_eight_has_many_flyer_enemies(self):
        game = Game(MAPS["Classic"])
        game.wave_index = 7

        for _ in range(20):
            game.spawn_enemy()

        flyer_count = sum(enemy.type == "flyer" for enemy in game.enemies)
        self.assertEqual(flyer_count, 10)
        self.assertEqual(WAVES[7]["count"], 30)

    def test_lightning_enemy_first_appears_in_wave_six_at_three_times_speed(self):
        game = Game(MAPS["Classic"])
        game.wave_index = 5
        game.spawned = 0

        game.spawn_enemy()

        self.assertEqual(len(game.enemies), 1)
        self.assertEqual(game.enemies[0].type, "lightning")
        self.assertAlmostEqual(game.enemies[0].base_speed, WAVES[5]["speed"] * 3.0)

    def test_shielder_enemy_first_appears_in_wave_six_and_blocks_projectiles(self):
        game = Game(MAPS["Classic"])
        game.wave_index = 5
        game.spawned = 5

        game.spawn_enemy()

        self.assertEqual(len(game.enemies), 1)
        self.assertEqual(game.enemies[0].type, "shielder")

        enemy = game.enemies[0]
        original_hp = enemy.hp
        enemy.x, enemy.y = 200, 200
        projectile = main.Projectile(200, 200 - 35, enemy, 12, (255, 255, 255), speed=100)
        self.assertTrue(projectile.update(0.05))
        self.assertTrue(projectile.active)
        self.assertEqual(enemy.hp, original_hp)

        shield_hit = main.Projectile(247, 200, enemy, 12, (255, 255, 255), speed=100)
        self.assertFalse(shield_hit.update(0.01))
        self.assertFalse(shield_hit.active)
        self.assertEqual(enemy.hp, original_hp)

    def test_bestiary_lists_all_enemy_types(self):
        self.assertIn("ground", main.BESTIARY)
        self.assertIn("flyer", main.BESTIARY)
        self.assertIn("shooter", main.BESTIARY)
        self.assertIn("lightning", main.BESTIARY)
        self.assertIn("medic", main.BESTIARY)
        self.assertIn("wave 6", main.BESTIARY["lightning"]["notes"].lower())

    def test_bestiary_scroll_reaches_last_enemy_entry(self):
        surface = pygame.Surface((600, 560))

        scroll_offset = main.draw_bestiary_window(surface, 1000)

        self.assertEqual(scroll_offset, main.bestiary_scroll_limit(560))
        self.assertGreater(scroll_offset, 0)

    def test_every_bestiary_enemy_has_visible_face_details(self):
        surface = pygame.Surface((600, 123 + len(main.BESTIARY) * 90))
        main.draw_bestiary_window(surface)

        for index, enemy_id in enumerate(main.BESTIARY):
            with self.subTest(enemy_id=enemy_id):
                self.assertEqual(surface.get_at((55, 123 + index * 90))[:3], (35, 25, 25))

    def test_bestiary_pi_and_pie_have_their_own_portraits(self):
        surface = pygame.Surface((600, 123 + len(main.BESTIARY) * 90))
        main.draw_bestiary_window(surface)

        def count_color_in_portrait(enemy_id, color):
            index = list(main.BESTIARY).index(enemy_id)
            center_x = 60
            center_y = 92 + index * 90 + 34
            return sum(
                surface.get_at((x, y))[:3] == color
                for x in range(center_x - 20, center_x + 21)
                for y in range(center_y - 20, center_y + 21)
            )

        self.assertGreater(count_color_in_portrait("pi", (255, 242, 211)), 20)
        self.assertGreater(count_color_in_portrait("pie", (170, 75, 45)), 20)
        pie_index = list(main.BESTIARY).index("pie")
        pie_center_x = 60
        pie_center_y = 92 + pie_index * 90 + 34
        self.assertEqual(surface.get_at((pie_center_x - 15, pie_center_y))[:3], (190, 105, 48))
        self.assertEqual(surface.get_at((pie_center_x - 9, pie_center_y))[:3], (245, 195, 115))

    def test_ghost_enemy_appears_in_wave_seven_and_turns_invisible(self):
        game = Game(MAPS["Classic"])
        game.wave_index = 6
        game.spawned = 0

        game.spawn_enemy()

        self.assertEqual(len(game.enemies), 1)
        self.assertEqual(game.enemies[0].type, "ghost")
        self.assertTrue(game.enemies[0].is_visible())
        game.enemies[0].ghost_visible = False
        self.assertFalse(game.enemies[0].is_visible())

    def test_medic_enemy_first_appears_in_wave_nine(self):
        game = Game(MAPS["Classic"])
        game.wave_index = 8

        game.spawn_enemy()
        self.assertEqual(game.enemies[-1].type, "medic")

        game.spawned = 5
        game.spawn_enemy()
        self.assertEqual(game.enemies[-1].type, "medic")

    def test_medic_sprite_draws_doctor_coat_and_scrubs(self):
        medic = Enemy([(80, 80), (200, 80)], speed=0, hp=100, reward=1, enemy_type="medic")
        surface = pygame.Surface((240, 160))
        surface.fill((0, 0, 0))

        medic.draw(surface)

        self.assertEqual(surface.get_at((69, 88))[:3], (225, 235, 240))
        self.assertEqual(surface.get_at((80, 90))[:3], (105, 165, 185))

    def test_medic_heals_touching_allies_without_exceeding_max_health(self):
        path = [(100, 100), (300, 100)]
        medic = Enemy(path, speed=0, hp=100, reward=1, enemy_type="medic")
        ally = Enemy(path, speed=0, hp=100, reward=1)
        distant_ally = Enemy(path, speed=0, hp=100, reward=1)
        medic.x, medic.y = 100, 100
        ally.x, ally.y = 120, 100
        ally.hp = 50
        distant_ally.x, distant_ally.y = 200, 100
        distant_ally.hp = 50

        medic.heal_touching_allies([medic, ally, distant_ally], 1.0)
        self.assertEqual(ally.hp, 80)
        self.assertEqual(distant_ally.hp, 50)
        self.assertEqual(medic.hp, medic.max_hp)

        ally.hp = 95
        medic.heal_touching_allies([medic, ally], 1.0)
        self.assertEqual(ally.hp, ally.max_hp)

    def test_phantom_tower_targets_invisible_ghosts(self):
        path = [(100, 100), (300, 100)]
        ghost = Enemy(path, speed=0, hp=210, reward=36, enemy_type="ghost")
        ghost.ghost_visible = False
        phantom = Tower(100, 120, "phantom")
        basic = Tower(100, 120, "basic")

        self.assertIsNone(basic.update(1.0, [ghost]))

        projectile = phantom.update(1.0, [ghost])

        self.assertIsNotNone(projectile)
        self.assertIs(projectile.target, ghost)
        projectile.update(1.0)
        self.assertLess(ghost.hp, ghost.max_hp)

    def test_milk_bob_unlocks_after_beating_wave_eight(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "highest_cleared_wave": 7}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            game = Game(MAPS["Classic"])
            self.assertFalse(game.is_tower_unlocked("milk_bob"))

            game.wave_index = 7
            game.spawned = WAVES[7]["count"]
            game.complete_wave_unlocks()

            self.assertEqual(game.highest_cleared_wave, 8)
            self.assertTrue(game.is_tower_unlocked("milk_bob"))
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_milk_bob_milk_balls_deal_splash_damage(self):
        path = [(150, 100), (300, 100)]
        target = Enemy(path, speed=0, hp=200, reward=1)
        nearby = Enemy(path, speed=0, hp=200, reward=1)
        distant = Enemy(path, speed=0, hp=200, reward=1)
        nearby.x = 190
        distant.x = 240
        milk_bob = Tower(100, 100, "milk_bob")

        projectile = milk_bob.update(1.6, [target, nearby, distant])
        self.assertIsInstance(projectile, main.BombProjectile)
        self.assertEqual(projectile.explosion_color, (235, 245, 255))

        projectile.update(1.0)

        self.assertLess(target.hp, 200)
        self.assertLess(nearby.hp, 200)
        self.assertEqual(distant.hp, 200)

    def test_map_unlock_costs_20_win_coins_and_persists(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 25}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                unlocked_maps = load_unlocked_maps()
                self.assertNotIn("Spiral", unlocked_maps)
                _, win_coins = main.load_progress()
                self.assertGreaterEqual(win_coins, MAP_UNLOCK_COST)
                win_coins -= MAP_UNLOCK_COST
                unlocked_maps.add("Spiral")
                save_unlocks({"basic"}, win_coins, unlocked_maps)
                self.assertIn("Spiral", load_unlocked_maps())
                self.assertEqual(main.load_progress()[1], 5)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_roundabout_is_a_buyable_regular_map_for_30_win_coins(self):
        self.assertIn("Roundabout", MAPS)
        game = Game(MAPS["Roundabout"], map_name="Roundabout")
        self.assertEqual(game.path_points, MAPS["Roundabout"])
        self.assertNotEqual(game.background_color, main.MAP_BACKGROUNDS["Classic"])
        self.assertEqual(main.MAP_UNLOCK_COSTS["Roundabout"], 30)

        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        game.draw(surface)
        self.assertEqual(surface.get_at((420, 350))[:3], (67, 129, 75))
        self.assertEqual(surface.get_at((150, 320))[:3], (75, 79, 83))

        main.draw_map_selection(
            surface,
            "Classic",
            False,
            {"Classic", "Loop", "Cross"},
            30,
            set(),
            "classic",
        )
        self.assertEqual(
            surface.get_at((main.ROUNDABOUT_BUY_RECT.x + 5, main.ROUNDABOUT_BUY_RECT.y + 5))[:3],
            (80, 150, 95),
        )

        unlocked_maps = {"Classic", "Loop", "Cross"}
        remaining_coins, purchased = main.purchase_map("Roundabout", 29, unlocked_maps)
        self.assertFalse(purchased)
        self.assertEqual(remaining_coins, 29)
        self.assertNotIn("Roundabout", unlocked_maps)
        remaining_coins, purchased = main.purchase_map("Roundabout", 45, unlocked_maps)
        self.assertTrue(purchased)
        self.assertEqual(remaining_coins, 15)
        self.assertIn("Roundabout", unlocked_maps)
        self.assertEqual(main.purchase_map("Roundabout", remaining_coins, unlocked_maps), (15, False))

        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": remaining_coins}, save_file)
            save_path = save_file.name
        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                save_unlocks({"basic"}, remaining_coins, unlocked_maps)
                self.assertIn("Roundabout", load_unlocked_maps())
                self.assertEqual(main.load_progress()[1], 15)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_roundabout_towers_can_be_placed_on_the_road(self):
        game = Game(MAPS["Roundabout"], map_name="Roundabout", sandbox=True)
        game.money = 500
        game.selected_tower = "basic"

        game.place_tower((60, 300))
        self.assertEqual(len(game.towers), 1)
        self.assertEqual((game.towers[0].x, game.towers[0].y), (80, 320))
        self.assertEqual(game.money, 425)

        game.place_tower((480, 200))
        self.assertEqual(len(game.towers), 2)
        self.assertEqual((game.towers[1].x, game.towers[1].y), (480, 200))

        self.assertFalse(game.can_place(480, 200))

    def test_menu_key_five_selects_roundabout_when_unlocked(self):
        self.assertEqual(main.map_selection_for_hotkey(pygame.K_5, {"Roundabout"}), "Roundabout")
        self.assertIsNone(main.map_selection_for_hotkey(pygame.K_5, {"Classic", "Loop", "Cross"}))
        self.assertEqual(main.map_selection_for_hotkey(pygame.K_4, {"Spiral"}), "Spiral")
        self.assertEqual(main.MAP_SELECTION_HOTKEYS[pygame.K_5], "Roundabout")

    def test_main_menu_buttons_do_not_overlap_tower_unlock_text(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        main.draw_map_selection(
            surface,
            "Classic",
            False,
            {"Classic", "Loop", "Cross", "Spiral", "Roundabout"},
            0,
            set(),
            "classic",
        )
        unlock_rules = [
            "Basic: start",
            "Rapid: wave 2",
            "Mine: wave 2",
            "Sniper: wave 3",
            "Freeze: wave 4",
            "Boinger: wave 5",
            "Walker: wave 6",
            "Runny Pew-Pew: wave 6",
            "  Mine Tower: ???",
            "   cactus: ???",
        ]
        menu_buttons = (
            main.ACHIEVEMENTS_BUTTON_RECT,
            main.BESTIARY_BUTTON_RECT,
            main.WIKI_BUTTON_RECT,
        )
        self.assertEqual(
            [button.top for button in menu_buttons],
            [340, 395, 450],
        )
        self.assertLessEqual(menu_buttons[-1].bottom, main.HEIGHT)
        for index, rule in enumerate(unlock_rules):
            text_rect = main.FONT.render(rule, True, (220, 220, 220)).get_rect(
                topleft=(440, 70 + index * 22)
            )
            for button_rect in menu_buttons:
                self.assertFalse(
                    text_rect.colliderect(button_rect),
                    f"{rule!r} overlaps {button_rect}",
                )

    def test_roundabout_enemies_complete_a_loop_before_exiting_east(self):
        path = MAPS["Roundabout"]
        entry = (290, 320)
        first_entry_index = path.index(entry)
        completed_loop_index = path.index(entry, first_entry_index + 1)
        loop_length = sum(
            math.hypot(end[0] - start[0], end[1] - start[1])
            for start, end in zip(path[first_entry_index:completed_loop_index], path[first_entry_index + 1:completed_loop_index + 1])
        )
        self.assertGreater(loop_length, 600)
        self.assertLess(loop_length, 800)

        exit_index = path.index((550, 320), completed_loop_index + 1)
        self.assertEqual(path[exit_index + 1], (840, 320))
        self.assertIn((440, 433), path[first_entry_index:completed_loop_index])

    def test_saving_stale_progress_does_not_lower_highest_cleared_wave(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "highest_cleared_wave": 5}, save_file)
            save_path = save_file.name

        original_save_file = main.SAVE_FILE
        main.SAVE_FILE = save_path
        try:
            save_unlocks({"basic"}, highest_cleared_wave=2)
            self.assertEqual(main.load_highest_cleared_wave(), 5)

            save_unlocks({"basic"})
            self.assertEqual(main.load_highest_cleared_wave(), 5)
        finally:
            main.SAVE_FILE = original_save_file
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_achievements_are_saved_and_unlocked(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                self.assertEqual(main.load_achievements(), set())
                game = Game(MAPS["Classic"])
                self.assertTrue(game.unlock_achievement("first_wave"))
                self.assertFalse(game.unlock_achievement("first_wave"))
                self.assertTrue(game.unlock_achievement("developer_mode"))
                self.assertFalse(game.unlock_achievement("developer_mode"))
                self.assertIn("developer_mode", main.load_achievements())
                with open(save_path, "r", encoding="utf-8") as save_handle:
                    saved = json.load(save_handle)
                self.assertIn("developer_mode", saved["achievements"])
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_first_successful_tower_placement_unlocks_achievement(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                self.assertEqual(main.ACHIEVEMENTS["the_beginning"]["name"], "The Beginning")
                game = Game(MAPS["Classic"])
                game.place_tower((280, 200))
                self.assertNotIn("the_beginning", main.load_achievements())

                game.place_tower((100, 100))
                self.assertIn("the_beginning", main.load_achievements())
                self.assertEqual(len(game.towers), 1)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_sandbox_tower_placement_does_not_unlock_campaign_achievement(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"], sandbox=True)
                game.place_tower((100, 100))
                self.assertNotIn("the_beginning", main.load_achievements())
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_saved_progress_reconciles_achievements(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 0,
                "highest_cleared_wave": 6,
                "unlocked_maps": ["Classic", "Spiral"],
                "developer_mode_opened": True,
                "stickman_suits": ["classic", "fish"],
                "achievements": ["the_beginning", "bullet_time", "matrix_dodge", "exit_construct"],
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                main.ACHIEVEMENT_POPUPS.clear()
                earned = main.check_achievements()
                self.assertEqual(earned, set(main.ACHIEVEMENTS) - {"slaver", "poor_choice"})
                self.assertEqual(main.load_achievements(), earned)
                queued_ids = {popup["achievement_id"] for popup in main.ACHIEVEMENT_POPUPS}
                self.assertIn("first_wave", queued_ids)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_achievements_are_rechecked_every_ten_seconds(self):
        with patch("main.check_achievements") as check:
            elapsed = main.update_achievement_check_timer(0.0, 9.9)
            check.assert_not_called()

            elapsed = main.update_achievement_check_timer(elapsed, 0.1)
            check.assert_called_once_with(None)
            self.assertAlmostEqual(elapsed, 0.0)

    def test_campaign_end_rechecks_achievements_on_win_and_loss(self):
        for outcome in ("loss", "win"):
            with self.subTest(outcome=outcome):
                with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
                    json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
                    save_path = save_file.name

                try:
                    original_save_file = main.SAVE_FILE
                    main.SAVE_FILE = save_path
                    try:
                        game = Game(MAPS["Classic"])
                        game.highest_cleared_wave = 6
                        if outcome == "loss":
                            game.lives = 0
                        else:
                            game.wave_index = len(WAVES)
                        game.update(0)
                        self.assertTrue(game.game_over)
                        self.assertIn("wave_six", main.load_achievements())
                    finally:
                        main.SAVE_FILE = original_save_file
                finally:
                    if os.path.exists(save_path):
                        os.remove(save_path)

    def test_win_and_loss_screens_show_home_button(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        game = Game(MAPS["Classic"])
        game.game_over = True

        for victory in (False, True):
            with self.subTest(victory=victory):
                game.victory = victory
                game.draw(surface)
                button_color = surface.get_at((main.HOME_BUTTON_RECT.left + 2, main.HOME_BUTTON_RECT.top + 2))[:3]
                self.assertNotEqual(button_color, game.background_color)
                self.assertTrue(surface.get_rect().contains(main.HOME_BUTTON_RECT))

    def test_slaver_requires_campaign_win_with_only_one_placed_tower_type(self):
        for tower_types, expected_unlock in ((["basic"], True), (["basic", "rapid"], False)):
            with self.subTest(tower_types=tower_types):
                with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
                    json.dump({"unlocked_towers": ["basic", "rapid"], "win_coins": 0}, save_file)
                    save_path = save_file.name

                original_save_file = main.SAVE_FILE
                main.SAVE_FILE = save_path
                try:
                    game = Game(MAPS["Classic"])
                    game.money = 1000
                    for tower_index, tower_type in enumerate(tower_types):
                        game.selected_tower = tower_type
                        game.place_tower((100 + tower_index * 100, 100))

                    game.wave_index = len(WAVES)
                    game.update(0)

                    self.assertEqual("slaver" in main.load_achievements(), expected_unlock)
                finally:
                    main.SAVE_FILE = original_save_file
                    if os.path.exists(save_path):
                        os.remove(save_path)

    def test_poor_choice_requires_winning_without_any_tower_upgrades(self):
        for upgrade_method, expected_unlock in ((None, True), ("single", False), ("all", False)):
            with self.subTest(upgrade_method=upgrade_method):
                with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
                    json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
                    save_path = save_file.name

                original_save_file = main.SAVE_FILE
                main.SAVE_FILE = save_path
                try:
                    game = Game(MAPS["Classic"])
                    game.money = 1000
                    game.place_tower((120, 120))
                    if upgrade_method == "single":
                        self.assertTrue(game.upgrade_tower((120, 120)))
                    elif upgrade_method == "all":
                        game.upgrade_all_towers()

                    game.wave_index = len(WAVES)
                    game.update(0)

                    self.assertEqual("poor_choice" in main.load_achievements(), expected_unlock)
                finally:
                    main.SAVE_FILE = original_save_file
                    if os.path.exists(save_path):
                        os.remove(save_path)

    def test_matrix_themed_achievements_track_campaign_milestones(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                game.wave_index = 3
                game.spawned = WAVES[3]["count"]
                game.complete_wave_unlocks()
                self.assertIn("code_rain", main.load_achievements())
                self.assertIn("bullet_time", main.load_achievements())

                game.victory = True
                game.game_over = True
                main.check_achievements(game)
                self.assertIn("exit_construct", main.load_achievements())
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_matrix_dodge_is_awarded_when_flyer_evades_tower(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            main.ACHIEVEMENT_POPUPS.clear()
            try:
                game = Game(MAPS["Classic"])
                game.wave_ready = True
                game.enemies.append(Enemy(MAPS["Classic"], speed=6, hp=100, reward=1, enemy_type="flyer"))
                game.towers.append(Tower(40, 200, "basic"))

                game.update(0.01)

                self.assertIn("matrix_dodge", main.load_achievements())
                self.assertTrue(any(popup["achievement_id"] == "matrix_dodge" for popup in main.ACHIEVEMENT_POPUPS))

                with open(save_path, "w", encoding="utf-8") as save_handle:
                    json.dump({"unlocked_towers": ["basic"], "win_coins": 0}, save_handle)
                sandbox_game = Game(MAPS["Classic"], sandbox=True)
                sandbox_game.wave_ready = True
                sandbox_game.enemies.append(Enemy(MAPS["Classic"], speed=6, hp=100, reward=1, enemy_type="flyer"))
                sandbox_game.towers.append(Tower(40, 200, "basic"))
                sandbox_game.update(0.01)
                self.assertNotIn("matrix_dodge", sandbox_game.achievements)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_achievements_window_renders_and_launches_separately(self):
        locked_surface = pygame.Surface((600, 560))
        unlocked_surface = pygame.Surface((600, 560))
        main.draw_achievements_window(locked_surface, set())
        main.draw_achievements_window(unlocked_surface, set(main.ACHIEVEMENTS))
        self.assertEqual(unlocked_surface.get_size(), (600, 560))
        locked_icon_colors = {tuple(locked_surface.get_at((x, y))) for x in range(38, 74) for y in range(98, 126)}
        unlocked_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(98, 126)}
        beginning_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(143, 171)}
        code_rain_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(368, 396)}
        bullet_time_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(413, 441)}
        matrix_dodge_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(458, 486)}
        exit_construct_icon_colors = {tuple(unlocked_surface.get_at((x, y))) for x in range(38, 74) for y in range(503, 531)}
        self.assertEqual(len(locked_icon_colors), 1)
        self.assertGreater(len(unlocked_icon_colors), 1)
        self.assertGreater(len(beginning_icon_colors), 1)
        self.assertGreater(len(code_rain_icon_colors), 1)
        self.assertGreater(len(bullet_time_icon_colors), 1)
        self.assertGreater(len(matrix_dodge_icon_colors), 1)
        self.assertGreater(len(exit_construct_icon_colors), 1)

        with patch("main.subprocess.Popen") as popen:
            main.open_achievements_window()

        command = popen.call_args.args[0]
        self.assertEqual(command[-1], "--achievements")
        self.assertEqual(command[0], main.sys.executable)

    def test_achievements_scroll_reaches_last_entry(self):
        surface = pygame.Surface((600, 560))

        scroll_offset = main.draw_achievements_window(surface, set(main.ACHIEVEMENTS), scroll_offset=1000)

        self.assertEqual(scroll_offset, main.achievements_scroll_limit(560))
        self.assertGreater(scroll_offset, 0)

    def test_wiki_window_scrolls_and_launches_separately(self):
        surface = pygame.Surface((500, 300))
        pages = main.get_wiki_pages()

        self.assertEqual(
            [title for title, _ in pages],
            ["Basics", "Towers", "Enemies", "Waves", "Seasonal Maps", "Extras"],
        )
        scroll_offset = main.draw_wiki_window(surface, 1000, page=1)

        self.assertEqual(scroll_offset, main.wiki_scroll_limit(300, surface_width=500, page=1))
        self.assertGreater(scroll_offset, 0)

        custom_pages = main.get_default_wiki_documents()
        custom_pages["Community Notes"] = "## Community Notes\nShared page text"
        custom_titles = main.get_wiki_page_titles(custom_pages)
        self.assertEqual(
            len(custom_titles),
            len(pages) + 1,
        )
        visible_tabs = main.wiki_page_tab_rects(surface, custom_titles, len(custom_titles) - 1)
        self.assertIn(len(custom_titles) - 1, [index for index, _ in visible_tabs])
        main.draw_wiki_window(pygame.Surface((760, 680)), page=len(pages), documents=custom_pages)

        with patch("main.subprocess.Popen") as popen:
            main.open_wiki_window()

        command = popen.call_args.args[0]
        self.assertEqual(command[-1], "--wiki")

    def test_wiki_seasonal_maps_page_lists_every_map_and_availability(self):
        page = main.get_default_wiki_documents()["Seasonal Maps"]

        for map_name, seasonal_map in main.SEASONAL_MAPS.items():
            with self.subTest(map_name=map_name):
                self.assertIn(map_name, page)
                self.assertIn(seasonal_map["holiday"], page)
                self.assertIn(seasonal_map["availability_label"], page)

    def test_wiki_button_is_only_drawn_on_the_home_screen(self):
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        game = Game(MAPS["Classic"])

        with patch.object(main, "draw_wiki_button") as draw_wiki_button:
            game.draw(surface)
            draw_wiki_button.assert_not_called()

            main.draw_map_selection(
                surface,
                "Classic",
                False,
                {"Classic", "Loop", "Cross"},
                0,
                set(),
                "classic",
            )
            draw_wiki_button.assert_called_once_with(surface)

    def test_wiki_edit_persists_locally_without_cloud_settings(self):
        defaults = {"Basics": "Default basics", "Towers": "Default towers"}
        with tempfile.TemporaryDirectory() as temp_dir:
            local_path = os.path.join(temp_dir, "wiki.json")
            with patch.object(wiki_sync, "LOCAL_WIKI_PATH", local_path), patch.dict(
                os.environ,
                {"TOWER_WIKI_SUPABASE_URL": "", "TOWER_WIKI_SUPABASE_ANON_KEY": ""},
            ):
                local_pages = {**defaults, "Community Notes": "New community page"}
                local_pages["Basics"] = "Player-edited basics"
                saved, status = wiki_sync.save_wiki_page("Basics", local_pages["Basics"], local_pages)
                wiki_sync.save_wiki_page("Community Notes", local_pages["Community Notes"], local_pages)
                pages, loaded_status = wiki_sync.load_wiki_pages(defaults)

        self.assertTrue(saved)
        self.assertEqual(status, "Local only")
        self.assertEqual(loaded_status, "Local only")
        self.assertEqual(pages["Basics"], "Player-edited basics")
        self.assertEqual(pages["Community Notes"], "New community page")

    def test_wiki_edits_sync_through_configured_cloud_service(self):
        defaults = {"Basics": "Default basics", "Towers": "Default towers"}
        remote_rows = [
            {"page_id": "Basics", "content": "Shared basics"},
            {"page_id": "Community Notes", "content": "Shared custom page"},
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(wiki_sync, "LOCAL_WIKI_PATH", os.path.join(temp_dir, "wiki.json")), patch.dict(
                os.environ,
                {
                    "TOWER_WIKI_SUPABASE_URL": "https://example.supabase.co",
                    "TOWER_WIKI_SUPABASE_ANON_KEY": "public-test-key",
                },
            ), patch("wiki_sync._request", side_effect=[remote_rows, None, None]) as request:
                pages, status = wiki_sync.load_wiki_pages(defaults)
                saved, save_status = wiki_sync.save_wiki_page("Basics", "Updated shared basics", pages)

        self.assertEqual(pages["Basics"], "Shared basics")
        self.assertEqual(pages["Community Notes"], "Shared custom page")
        self.assertEqual(status, "Shared")
        self.assertTrue(saved)
        self.assertEqual(save_status, "Shared")
        self.assertEqual(request.call_count, 3)
        self.assertEqual(request.call_args_list[-1].args[2], "POST")
        self.assertEqual(request.call_args_list[-1].args[3][0]["content"], "Updated shared basics")

    def test_every_achievement_icon_animates_over_time(self):
        for achievement_id in main.ACHIEVEMENTS:
            with self.subTest(achievement_id=achievement_id):
                first_frame = pygame.Surface((64, 64), pygame.SRCALPHA)
                second_frame = pygame.Surface((64, 64), pygame.SRCALPHA)
                main.draw_achievement_icon(first_frame, achievement_id, (32, 32), 0.0)
                main.draw_achievement_icon(second_frame, achievement_id, (32, 32), 1.3)

                self.assertNotEqual(
                    pygame.image.tobytes(first_frame, "RGBA"),
                    pygame.image.tobytes(second_frame, "RGBA"),
                )

    def test_achievement_popup_renders_and_expires(self):
        main.ACHIEVEMENT_POPUPS.clear()
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))
        self.assertTrue(main.queue_achievement_popup("the_beginning"))
        main.draw_achievement_popups(surface)
        self.assertNotEqual(surface.get_at((main.WIDTH - 310, main.HEIGHT - 70)), (0, 0, 0, 255))

        main.update_achievement_popups(main.ACHIEVEMENT_POPUP_SECONDS)
        self.assertEqual(main.ACHIEVEMENT_POPUPS, [])

    def test_stickman_costumes_are_saved_and_equipable(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 30,
                "stickman_costumes": ["classic"],
                "equipped_stickman_costume": "classic",
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertEqual(game.unlocked_stickman_costumes, {"classic"})
                self.assertEqual(game.equipped_stickman_costume, "classic")
                self.assertTrue(game.buy_stickman_costume("classic"))
                self.assertEqual(game.equipped_stickman_costume, "classic")
                self.assertEqual(game.win_coins, 30)
                with open(save_path, "r", encoding="utf-8") as save_handle:
                    saved = json.load(save_handle)
                self.assertEqual(saved["stickman_costumes"], ["classic"])
                self.assertEqual(saved["equipped_stickman_costume"], "classic")
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_hat_text_can_be_purchased_in_costume_window(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 10,
                "stickman_hat_text": "sick-man",
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertEqual(game.stickman_hat_text, "sick-man")
                self.assertTrue(game.buy_hat_text("sick-man-2"))
                self.assertEqual(game.stickman_hat_text, "sick-man-2")
                self.assertEqual(game.win_coins, 5)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_loser_hat_costs_10_win_coins_and_persists(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 12}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertEqual(game.stickman_hat, "classic")
                self.assertTrue(game.buy_stickman_hat("loser"))
                self.assertEqual(game.stickman_hat, "loser")
                self.assertEqual(game.win_coins, 2)
                self.assertTrue(game.buy_stickman_hat("classic"))
                self.assertTrue(game.buy_stickman_hat("loser"))
                self.assertEqual(game.win_coins, 2)
                with open(save_path, "r", encoding="utf-8") as save_handle:
                    saved = json.load(save_handle)
                self.assertEqual(saved["stickman_hat"], "loser")
                self.assertEqual(saved["win_coins"], 2)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_additional_hat_prices(self):
        self.assertEqual(main.STICKMAN_HATS["war"]["price"], 5)
        self.assertEqual(main.STICKMAN_HATS["wizard"]["price"], 15)
        self.assertEqual(main.STICKMAN_HATS["headphones"]["price"], 10)
        self.assertEqual(main.STICKMAN_HATS["graduation"]["price"], 10)
        self.assertEqual(main.STICKMAN_HATS["bicycle"]["price"], 10)
        self.assertEqual(main.STICKMAN_HATS["cardboard"]["price"], 15)
        self.assertEqual(main.STICKMAN_HATS["powder"]["price"], 10)

    def test_legs_prices(self):
        self.assertEqual(main.STICKMAN_LEGS["hermes"]["price"], 10)
        self.assertEqual(main.STICKMAN_LEGS["boots"]["price"], 5)

    def test_suit_prices(self):
        self.assertEqual(main.STICKMAN_SUITS["fish"]["price"], 70)
        self.assertEqual(main.STICKMAN_SUITS["cactus"]["price"], 45)
        self.assertEqual(main.STICKMAN_SUITS["jetpack"]["price"], 50)

    def test_object_prices(self):
        self.assertEqual(main.STICKMAN_OBJECTS["magic_hat"]["price"], 75)
        self.assertEqual(main.STICKMAN_OBJECTS["sword"]["price"], 50)

    def test_magic_hat_emits_moving_random_particles(self):
        game = Game(MAPS["Classic"])
        game.developer_stickman_active = True
        game.stickman_object = "magic_hat"

        game.update_developer_stickman(0.16)

        self.assertTrue(game.magic_hat_particles)
        first_particle = game.magic_hat_particles[0]
        self.assertIn(first_particle["shape"], {"star", "coin", "cube", "orb", "house", "hut"})
        first_position = (first_particle["x"], first_particle["y"])

        game.update_developer_stickman(0.1)

        self.assertNotEqual((first_particle["x"], first_particle["y"]), first_position)

    def test_magic_hat_can_emit_and_draw_buildings_and_dancing_cats(self):
        for shape in ("house", "hut", "office_building", "dancing_cat"):
            with self.subTest(shape=shape):
                game = Game(MAPS["Classic"])
                game.developer_stickman_active = True
                game.stickman_object = "magic_hat"
                with patch("main.random.choices", return_value=[shape]):
                    game.update_developer_stickman(0.01)

                self.assertEqual(game.magic_hat_particles[0]["shape"], shape)
                if shape == "dancing_cat":
                    old_phase = game.magic_hat_particles[0]["dance_phase"]
                    game.update_developer_stickman(0.01)
                    self.assertNotEqual(game.magic_hat_particles[0]["dance_phase"], old_phase)
                game.draw_developer_stickman(pygame.Surface((main.WIDTH, main.HEIGHT)))

    def test_jetpack_suit_emits_flame_trail(self):
        game = Game(MAPS["Classic"])
        game.developer_stickman_active = True
        game.stickman_suit = "jetpack"

        game.update_developer_stickman(0.05)

        self.assertTrue(game.jetpack_flames)
        first_flame = game.jetpack_flames[0]
        first_position = (first_flame["x"], first_flame["y"])

        game.update_developer_stickman(0.05)

        self.assertNotEqual((first_flame["x"], first_flame["y"]), first_position)

    def test_tower_placement_preview_shows_validity(self):
        game = Game(MAPS["Classic"], sandbox=True)
        surface = pygame.Surface((main.WIDTH, main.HEIGHT))

        game.selected_tower = "basic"
        self.assertTrue(game.draw_placement_preview(surface, (80, 320)))
        self.assertFalse(game.draw_placement_preview(surface, (280, 200)))

        game.selected_tower = "mine"
        self.assertTrue(game.draw_placement_preview(surface, (80, 200)))
        game.money = 0
        self.assertFalse(game.draw_placement_preview(surface, (80, 200)))

    def test_towers_can_be_placed_in_the_top_right_area_on_every_map(self):
        map_paths = dict(MAPS)
        map_paths.update({
            map_name: main.get_map_path(map_name)
            for map_name in main.SEASONAL_MAPS
        })

        for map_name, path in map_paths.items():
            with self.subTest(map_name=map_name):
                game = Game(path, sandbox=True, map_name=map_name)
                game.selected_tower = "basic"
                placement = (760, 80)
                self.assertTrue(game.can_place(*placement))
                self.assertTrue(game.draw_placement_preview(
                    pygame.Surface((main.WIDTH, main.HEIGHT)),
                    placement,
                ))
                game.place_tower(placement)
                self.assertEqual(len(game.towers), 1)
                self.assertEqual((game.towers[0].x, game.towers[0].y), placement)

    def test_path_mines_can_be_placed_in_the_rightmost_map_area(self):
        game = Game(MAPS["Classic"], sandbox=True)
        game.selected_tower = "mine"
        placement = (720, 160)

        self.assertTrue(game.can_place_mine(*placement))
        game.place_tower(placement)

        self.assertEqual(len(game.mines), 1)
        self.assertEqual((game.mines[0].x, game.mines[0].y), placement)

    def test_object_selection_is_saved_and_loaded(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 80,
                "stickman_object": "none",
                "stickman_objects": ["none"],
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertEqual(game.stickman_object, "none")
                self.assertEqual(main.load_stickman_object(), "none")
                self.assertTrue(game.buy_stickman_object("magic_hat"))
                self.assertEqual(game.stickman_object, "magic_hat")
                self.assertEqual(game.win_coins, 5)
                self.assertEqual(main.load_stickman_object(), "magic_hat")
                with open(save_path, "r", encoding="utf-8") as save_handle:
                    saved = json.load(save_handle)
                self.assertEqual(saved["stickman_object"], "magic_hat")
                self.assertEqual(saved["win_coins"], 5)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_preview_renderer_supports_suit_graphics(self):
        surface = pygame.Surface((200, 200))
        main.draw_stickman_preview(surface, 100, 100, "classic", hat_id="classic", hat_text="sick-man", leg_id="boots", suit_id="fish")
        self.assertEqual(surface.get_size(), (200, 200))

    def test_stickman_costume_button_unlocks_after_first_developer_mode(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 0,
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertFalse(game.stickman_costume_menu_unlocked)
                self.assertFalse(game.stickman_costume_menu_open)

                for key in "sick_man":
                    game.register_key(key)

                self.assertTrue(game.developer_mode)
                self.assertTrue(game.stickman_costume_menu_unlocked)
                self.assertFalse(game.stickman_costume_menu_open)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_developer_mode_flag_persists_in_save_file(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({
                "unlocked_towers": ["basic"],
                "win_coins": 0,
                "developer_mode_opened": True,
            }, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"])
                self.assertTrue(game.stickman_costume_menu_unlocked)
                for key in "sick_man":
                    game.register_key(key)
                with open(save_path, "r", encoding="utf-8") as save_handle:
                    saved = json.load(save_handle)
                self.assertTrue(saved["developer_mode_opened"])
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_sandbox_mode_keeps_towers_available_without_unlocking(self):
        game = Game(MAPS["Classic"], sandbox=True)

        self.assertTrue(game.sandbox)
        self.assertGreater(game.money, 100000)
        self.assertGreater(game.lives, 10)
        self.assertEqual(game.unlocked_towers, {"basic"})
        for tower in [
            "basic",
            "rapid",
            "sniper",
            "mine",
            "freeze",
            "boinger",
            "walker",
            "mine_tower",
            "milk_bob",
        ]:
            self.assertTrue(game.is_tower_unlocked(tower), tower)

        game.wave_index = 0
        game.spawned = WAVES[0]["count"]
        game.complete_wave_unlocks()
        game.unlock_towers()

        self.assertEqual(game.highest_cleared_wave, 0)
        self.assertFalse(game.wave_six_cleared)
        self.assertEqual(game.unlocked_towers, {"basic"})
        game.lives = 0
        game.update(0.016)
        self.assertFalse(game.game_over)

    def test_tower_directory_lists_every_tower_and_hides_secret_lock_state(self):
        entries = main.get_tower_directory_entries({"basic"}, 0, 0)

        self.assertEqual(len(entries), 15)
        self.assertEqual(entries[0]["shortcut"], "1")
        self.assertEqual(entries[0]["name"], "Basic")
        phantom = next(entry for entry in entries if entry["tower_id"] == "phantom")
        self.assertEqual(phantom["shortcut"], "D")
        self.assertFalse(phantom["unlocked"])
        milk_bob = next(entry for entry in entries if entry["tower_id"] == "milk_bob")
        self.assertEqual(milk_bob["shortcut"], "E")
        self.assertFalse(milk_bob["unlocked"])
        self.assertEqual(milk_bob["unlock_hint"], "Unlock: wave 8")
        cactus = next(entry for entry in entries if entry["tower_id"] == "cactus")
        self.assertFalse(cactus["unlocked"])
        self.assertEqual(cactus["unlock_hint"], "Secret tower")
        mine_tower = next(entry for entry in entries if entry["tower_id"] == "mine_tower")
        self.assertEqual(mine_tower["unlock_hint"], "Secret tower")
        wiki_text = " ".join(text for text, _ in main.get_wiki_rows())
        self.assertNotIn("Walker over a Freeze tower", wiki_text)
        self.assertNotIn("arrange towers around a mine", wiki_text)
        self.assertTrue(
            next(entry for entry in main.get_tower_directory_entries(set(), 0, 0, sandbox=True)
                 if entry["tower_id"] == "cactus")["unlocked"]
        )

    def test_tower_directory_filters_locked_towers_and_scrolls(self):
        entries = main.get_tower_directory_entries({"basic", "rapid", "sniper", "freeze", "boinger", "walker"}, 6, 0, unlocked_only=True)

        self.assertTrue(entries)
        self.assertTrue(all(entry["unlocked"] for entry in entries))
        self.assertNotIn("phantom", {entry["tower_id"] for entry in entries})

        all_entries = main.get_tower_directory_entries(set(), 0, 0, sandbox=True)
        surface = pygame.Surface((760, 240))
        scroll_offset = main.draw_tower_directory_window(surface, all_entries, 1000)

        self.assertEqual(scroll_offset, main.tower_directory_scroll_limit(240, len(all_entries)))
        self.assertGreater(scroll_offset, 0)

    def test_sandbox_mode_does_not_update_saved_win_coins(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as save_file:
            json.dump({"unlocked_towers": ["basic"], "win_coins": 12}, save_file)
            save_path = save_file.name

        try:
            original_save_file = main.SAVE_FILE
            main.SAVE_FILE = save_path
            try:
                game = Game(MAPS["Classic"], sandbox=True)
                self.assertEqual(game.win_coins, 12)
                game.win_coins += 5
                self.assertEqual(game.win_coins, 17)
                with open(save_path, "r", encoding="utf-8") as handle:
                    saved = json.load(handle)
                self.assertEqual(saved["win_coins"], 12)
            finally:
                main.SAVE_FILE = original_save_file
        finally:
            if os.path.exists(save_path):
                os.remove(save_path)

    def test_dev_code_activates_developer_mode(self):
        game = Game(MAPS["Classic"])
        for key in [
            "s",
            "i",
            "c",
            "k",
            "_",
            "m",
            "a",
            "n",
        ]:
            game.register_key(key)
        self.assertTrue(game.developer_mode)

    def test_cheat_codes_work_on_seasonal_maps(self):
        game = Game(main.get_map_path("Gobble Gobble"), map_name="Gobble Gobble")

        for key in "sick_man":
            game.register_cheat_key(key)
        self.assertTrue(game.developer_mode)

        with patch.object(game, "upgrade_all_towers") as upgrade_all_towers:
            for key in "soft&ball":
                game.register_cheat_key(key)

        upgrade_all_towers.assert_called_once_with()

    def test_developer_mode_only_controls_enemy_pause(self):
        game = Game(MAPS["Classic"])
        starting_money = game.money
        starting_lives = game.lives
        for key in "sick_man":
            game.register_key(key)

        self.assertTrue(game.developer_mode)
        self.assertEqual(game.money, starting_money)
        self.assertEqual(game.lives, starting_lives)
        self.assertFalse(game.enemies_paused)

        game.spawn_enemy()
        enemy = game.enemies[0]
        starting_position = (enemy.x, enemy.y)
        game.toggle_enemy_pause()
        game.update(1.0)

        self.assertTrue(game.enemies_paused)
        self.assertEqual((enemy.x, enemy.y), starting_position)

        game.toggle_enemy_pause()
        game.update(1.0)
        self.assertNotEqual((enemy.x, enemy.y), starting_position)

    def test_only_developer_mode_can_move_enemies_manually(self):
        game = Game(MAPS["Classic"])
        game.spawn_enemy()
        enemy = game.enemies[0]
        starting_position = (enemy.x, enemy.y)

        game.move_enemies(20, 0)
        self.assertEqual((enemy.x, enemy.y), starting_position)

        for key in "sick_man":
            game.register_key(key)
        game.move_enemies(20, 0)
        self.assertEqual(enemy.x, starting_position[0] + 20)

    def test_developer_mode_can_spawn_enemy(self):
        game = Game(MAPS["Classic"])
        self.assertEqual(len(game.enemies), 0)

        for key in "sick_man":
            game.register_key(key)

        game.set_developer_spawn_type("ground")
        game.developer_spawn_enemy()
        self.assertEqual(len(game.enemies), 1)

        game.set_developer_spawn_type("flyer")
        game.developer_spawn_enemy()
        self.assertEqual(len(game.enemies), 2)
        self.assertEqual(game.enemies[-1].type, "flyer")

    def test_developer_controls_window_draws_controls_and_routes_actions(self):
        surface = pygame.Surface(main.DEVELOPER_CONTROLS_SIZE)
        buttons = main.draw_developer_controls(surface, "ghost", True)
        self.assertEqual(
            set(buttons),
            {
                "ground", "flyer", "shooter", "lightning", "shielder", "ghost", "medic",
                "spawn", "toggle_pause", "toggle_insta_cash", "move_up", "move_left",
                "move_down", "move_right",
            },
        )
        self.assertTrue(buttons["ghost"].collidepoint(buttons["ghost"].center))
        self.assertTrue(buttons["spawn"].collidepoint(buttons["spawn"].center))
        self.assertTrue(buttons["toggle_insta_cash"].collidepoint(buttons["toggle_insta_cash"].center))

        game = Game(MAPS["Classic"])
        game.developer_mode = True
        self.assertTrue(main.apply_developer_control_command(
            game, {"action": "select_enemy", "enemy_type": "ghost"}
        ))
        self.assertTrue(main.apply_developer_control_command(game, {"action": "spawn"}))
        self.assertEqual(game.enemies[-1].type, "ghost")

        enemy = game.enemies[-1]
        start_y = enemy.y
        main.apply_developer_control_command(game, {"action": "move", "direction": "up"})
        self.assertEqual(enemy.y, start_y - 20)
        main.apply_developer_control_command(game, {"action": "toggle_pause"})
        self.assertTrue(game.enemies_paused)
        game.money = 0
        self.assertTrue(main.apply_developer_control_command(game, {"action": "toggle_insta_cash"}))
        self.assertTrue(game.insta_cash)
        self.assertTrue(game.can_afford_cash(80))
        main.apply_developer_control_command(game, {"action": "toggle_insta_cash"})
        self.assertFalse(game.insta_cash)
        self.assertFalse(game.can_afford_cash(80))
        self.assertFalse(main.apply_developer_control_command(game, {"action": "close"}))

    def test_insta_cash_allows_tower_placement_and_upgrades_without_spending_cash(self):
        game = Game(MAPS["Classic"], sandbox=True)
        game.developer_mode = True
        game.money = 0
        game.win_coins = 0
        self.assertFalse(game.can_buy_win_tower("warden"))
        self.assertTrue(main.apply_developer_control_command(game, {"action": "toggle_insta_cash"}))
        self.assertTrue(game.can_buy_win_tower("warden"))
        self.assertTrue(game.can_afford_win_coins(5))

        placement = next(
            (x, y)
            for x in range(main.GRID_SIZE // 2, main.WIDTH, main.GRID_SIZE)
            for y in range(main.GRID_SIZE // 2, main.HEIGHT, main.GRID_SIZE)
            if game.can_place(x, y)
        )
        game.place_tower(placement)
        self.assertEqual(len(game.towers), 1)
        self.assertEqual(game.money, 0)

        self.assertTrue(game.upgrade_tower(placement))
        self.assertTrue(game.towers[0].shooter_immunity)
        self.assertEqual(game.money, 0)

        game.selected_tower = "warden"
        win_tower_placement = next(
            (x, y)
            for x in range(main.GRID_SIZE // 2, main.WIDTH, main.GRID_SIZE)
            for y in range(main.GRID_SIZE // 2, main.HEIGHT, main.GRID_SIZE)
            if game.can_place(x, y)
        )
        game.place_tower(win_tower_placement)
        self.assertEqual(game.towers[-1].type, "warden")
        self.assertEqual(game.win_coins, 0)

    def test_developer_mode_can_drag_one_enemy(self):
        game = Game(MAPS["Classic"])
        game.spawn_enemy()
        enemy = game.enemies[0]
        original_position = (enemy.x, enemy.y)

        self.assertFalse(game.begin_enemy_drag(original_position))
        for key in "sick_man":
            game.register_key(key)

        self.assertTrue(game.begin_enemy_drag(original_position))
        target_segment = 2
        start = game.path_points[target_segment]
        end = game.path_points[target_segment + 1]
        target = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 17)
        game.drag_enemy(target)
        game.end_enemy_drag()

        self.assertEqual(enemy.segment, target_segment)
        self.assertEqual((enemy.x, enemy.y), ((start[0] + end[0]) / 2, start[1]))
        enemy.update(0.1, [], [])
        self.assertGreater(enemy.x, (start[0] + end[0]) / 2)


if __name__ == "__main__":
    unittest.main()

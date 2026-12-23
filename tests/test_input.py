import pygame

from game.data import load_game_data
from game.input import Action, Input


def test_keyboard_edges_and_move_vector(display, fake_keys):
    controls = Input(load_game_data().keybinds)

    fake_keys.press(pygame.K_SPACE)
    controls.begin_frame()
    assert controls.just_pressed(Action.ATTACK)
    assert controls.held(Action.ATTACK)
    assert not controls.just_released(Action.ATTACK)

    controls.begin_frame()
    assert not controls.just_pressed(Action.ATTACK)
    assert controls.held(Action.ATTACK)

    fake_keys.release(pygame.K_SPACE)
    controls.begin_frame()
    assert controls.just_released(Action.ATTACK)
    assert not controls.held(Action.ATTACK)

    fake_keys.press(pygame.K_w, pygame.K_d)
    controls.begin_frame()
    assert controls.move_vector() == pygame.Vector2(1, -1)

    fake_keys.press(pygame.K_s)
    controls.begin_frame()
    assert controls.move_vector() == pygame.Vector2(1, -1)

    fake_keys.release(pygame.K_w, pygame.K_d, pygame.K_s)
    fake_keys.press(pygame.K_a, pygame.K_d)
    controls.begin_frame()
    assert controls.move_vector() == pygame.Vector2(1, 0)


def test_key_events_count_without_get_pressed(display, fake_keys):
    controls = Input(load_game_data().keybinds)
    controls.process(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f))
    controls.begin_frame()
    assert controls.just_pressed(Action.INTERACT)
    controls.process(pygame.event.Event(pygame.KEYUP, key=pygame.K_f))
    controls.begin_frame()
    assert controls.just_released(Action.INTERACT)

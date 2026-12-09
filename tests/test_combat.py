"""Combat, magic, upgrades and the game-over flow."""

import pygame
import pytest

from game.assets import AssetManager
from game.audio import AudioManager
from game.data import load_game_data
from game.entities.enemy import Enemy
from game.fx.particles import AnimationPlayer, ParticleEffect


def _enemy(game, name: str) -> Enemy:
    return next(enemy for enemy in game.level.enemies if enemy.name == name)


def _place_beside(player, enemy: Enemy, gap: int = 36) -> None:
    enemy.pos.update(player.hitbox.centerx + gap, player.hitbox.centery)
    enemy.hitbox.center = (round(enemy.pos.x), round(enemy.pos.y))
    enemy.rect.center = enemy.hitbox.center


def test_spawn_counts_match_the_map(game):
    # 392 (plain raccoon) was replaced by the two unique Elders, 397 and 398.
    counts = {390: 0, 391: 0, 393: 0, 397: 0, 398: 0}
    for spawn in game.level.spawns:
        if spawn.tile_id in counts:
            counts[spawn.tile_id] += 1
    assert counts == {390: 17, 391: 4, 393: 12, 397: 1, 398: 1}
    assert len(game.level.enemies) == 35
    elders = [enemy for enemy in game.level.enemies if enemy.stats.unique]
    assert sorted(enemy.stats.unique for enemy in elders) == ["elder_north", "elder_south"]


def test_weapon_hit_damages_enemy_once_per_swing(game, fake_keys):
    player = game.level.player
    enemy = _enemy(game, "bamboo")
    _place_beside(player, enemy)
    before = enemy.health
    fake_keys.press(pygame.K_RIGHT)
    game.step()
    fake_keys.release(pygame.K_RIGHT)
    fake_keys.press(pygame.K_SPACE)
    game.step()
    fake_keys.release(pygame.K_SPACE)
    for _ in range(12):
        game.step()
    assert enemy.health < before
    damaged = enemy.health
    game.step()
    assert enemy.health == damaged
    assert enemy.invincible


def test_killing_an_enemy_grants_exp_and_removes_it(game, fake_keys):
    player = game.level.player
    enemy = _enemy(game, "bamboo")
    enemy.health = 1
    _place_beside(player, enemy)
    fake_keys.press(pygame.K_RIGHT)
    game.step()
    fake_keys.release(pygame.K_RIGHT)
    fake_keys.press(pygame.K_SPACE)
    game.step()
    fake_keys.release(pygame.K_SPACE)
    for _ in range(12):
        game.step()
    assert player.exp == enemy.stats.exp
    assert enemy not in game.level.enemies


def test_grass_is_cut_into_a_leaf(game, fake_keys):
    grasses = [
        sprite for sprite in game.level.attackables if getattr(sprite, "sprite_type", "") == "grass"
    ]
    grass = grasses[0]
    grass.hitbox = game.level.player.hitbox.inflate(400, 400)
    fake_keys.press(pygame.K_SPACE)
    game.step()
    fake_keys.release(pygame.K_SPACE)
    for _ in range(12):
        game.step()
    assert not grass.alive()
    assert any(isinstance(sprite, ParticleEffect) for sprite in game.level.visible)


def test_enemy_attacks_inside_its_radius(game):
    player = game.level.player
    enemy = _enemy(game, "squid")
    _place_beside(player, enemy, gap=20)
    health = player.health
    for _ in range(5):
        game.step()
    assert player.health < health


def test_enemy_idles_outside_its_notice_radius(game):
    enemy = _enemy(game, "elder_north")
    start = enemy.pos.x
    for _ in range(10):
        game.step()
    assert enemy.action.name == "IDLE"
    assert enemy.pos.x == start


def test_heal_restores_health_and_flame_spends_energy(game, fake_keys):
    player = game.level.player
    player.vitals.health.current = 40
    player.spell_index = player.spell_names.index("heal")
    energy = player.energy
    fake_keys.press(pygame.K_LCTRL)
    game.step()
    fake_keys.release(pygame.K_LCTRL)
    healed = player.spells["heal"].strength + player.magic_power
    assert player.health == 40 + healed
    assert player.energy == pytest.approx(energy - player.spells["heal"].cost, abs=1)

    while player.attacking:
        game.step()
    player.vitals.health.current = player.vitals.health.maximum
    player.spell_index = player.spell_names.index("flame")
    before = len(game.level.attacks)
    fake_keys.press(pygame.K_LCTRL)
    game.step()
    assert len(game.level.attacks) > before
    assert player.health == player.vitals.health.maximum


def test_magic_does_not_cast_without_energy(game, fake_keys):
    player = game.level.player
    player.vitals.energy.current = 0
    fake_keys.press(pygame.K_LCTRL)
    game.step()
    assert not player.attacking
    assert player.energy < player.spells[player.spell].cost


def test_energy_regenerates(game):
    player = game.level.player
    player.vitals.energy.current = 10
    for _ in range(60):
        game.step()
    assert player.energy > 10
    assert player.energy <= player.vitals.energy.maximum


def test_upgrade_spends_exp_and_caps_the_stat(game, fake_keys):
    player = game.level.player
    player.vitals.exp = 500
    fake_keys.press(pygame.K_TAB)
    game.step()
    fake_keys.release(pygame.K_TAB)
    assert game.scenes.top is not game.scenes._stack[0]
    attack = player.attack_power

    def tap(key: int) -> None:
        fake_keys.press(key)
        game.step()
        fake_keys.release(key)
        game.step()

    tap(pygame.K_RIGHT)
    tap(pygame.K_RIGHT)
    fake_keys.press(pygame.K_RETURN)
    game.step()
    assert player.attack_power == attack + player.stats.attack.step
    assert player.exp < 500
    fake_keys.press(pygame.K_TAB)
    game.step()
    assert game.scenes.top is game.scenes._stack[0]


def test_game_over_retry_and_quit(game, fake_keys):
    player = game.level.player
    player.take_damage(player.health)
    game.level.update(0.016)
    assert game.scenes.top.__class__.__name__ == "GameOverScene"
    fake_keys.press(pygame.K_RETURN)
    game.step()
    fake_keys.release(pygame.K_RETURN)
    assert game.scenes.top.__class__.__name__ == "GameplayScene"
    assert game.level.player.health == game.level.player.vitals.health.maximum

    game.level.player.take_damage(game.level.player.health)
    game.level.update(0.016)
    fake_keys.press(pygame.K_DOWN)
    game.step()
    fake_keys.release(pygame.K_DOWN)
    fake_keys.press(pygame.K_RETURN)
    game.step()
    assert game.running is False


def _mixer_unavailable(*_args: object, **_kwargs: object) -> None:
    raise pygame.error("no device")


def test_audio_falls_back_to_silence(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "init", _mixer_unavailable)
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    audio = AudioManager(AssetManager(), load_game_data().audio)
    assert audio.silent
    audio.play("sword")
    audio.play_music()


def test_particle_plays_once_and_dies(display):
    group = pygame.sprite.Group()
    player = AnimationPlayer(AssetManager(), group)
    effect = player.spawn("slash", (10, 10))
    for _ in range(30):
        effect.update(0.1)
        if not effect.alive():
            break
    assert not effect.alive()

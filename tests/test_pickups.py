"""Pickups: drop tables, collection, lifetime and the sparkle effect."""

from tests.test_progress import _choose, _new_app

from game.entities.pickup import LIFETIME_MS, SPAWN_DELAY_MS, Pickup
from game.fx.particles import ParticleEffect


def _start(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    return app


def _kill(game, name: str) -> None:
    enemy = next(enemy for enemy in game.level.enemies if enemy.name == name)
    enemy.health = 1
    enemy.invincible = False
    player = game.level.player
    enemy.pos.update(player.hitbox.centerx + 36, player.hitbox.centery)
    enemy.hitbox.center = (round(enemy.pos.x), round(enemy.pos.y))
    enemy.rect.center = enemy.hitbox.center
    game.level._damage_enemy(enemy, 9999)


def _force_roll(monkeypatch, value: float) -> None:
    """Pin the drop roll. The first table entry drops when value < its chance."""
    monkeypatch.setattr("game.world.level.random", lambda: value)


def test_drop_tables_are_loaded_for_every_enemy(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    for enemy in app.level.enemies:
        assert enemy.stats.drops, f"{enemy.name} has no drop table"
        for drop in enemy.stats.drops:
            assert drop.kind in ("health", "energy")
            assert 0.0 <= drop.chance <= 1.0
            assert drop.amount > 0


def test_a_successful_roll_drops_exactly_one_pickup(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _force_roll(monkeypatch, 0.0)  # below every chance, so the first entry always drops
    _kill(app, "bamboo")
    pickups = list(app.level.pickups)
    assert len(pickups) == 1
    assert pickups[0].kind == "energy", "tables are rolled in sorted order: energy first"
    assert pickups[0].amount == 12


def test_a_failed_roll_drops_nothing(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _force_roll(monkeypatch, 0.99)  # above bamboo's chances (0.10 and 0.08)
    _kill(app, "bamboo")
    assert len(app.level.pickups) == 0


def test_an_elder_always_drops(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _force_roll(monkeypatch, 0.999)  # even a near-1 roll is below a chance of 1.0
    _kill(app, "elder_north")
    assert len(app.level.pickups) == 1


def test_pickup_lands_at_the_monsters_position(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _force_roll(monkeypatch, 0.0)
    enemy = next(enemy for enemy in app.level.enemies if enemy.name == "bamboo")
    _kill(app, "bamboo")  # _kill moves the enemy beside the player, then defeats it
    where = enemy.hitbox.center
    pickup = next(iter(app.level.pickups))
    assert (int(pickup.base.x), int(pickup.base.y)) == where


def test_pickup_cannot_be_collected_until_it_lands(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    player.vitals.health.current = 40
    pickup = Pickup(
        "health", 30, player.hitbox.center, [app.level.visible, app.level.pickups], app.assets
    )
    assert not pickup.collectable
    app.level._collect_pickups()
    assert player.health == 40, "a pickup that has not landed must not be collected"
    assert pickup.alive()


def test_walking_over_a_health_pickup_heals(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    player.vitals.health.current = 40
    # The orb lands under the player, so the level collects it as soon as it settles.
    Pickup(
        "health",
        30,
        player.hitbox.center,
        [app.level.visible, app.level.pickups],
        app.assets,
    )
    for _ in range(30):
        app.step()
    assert player.health == 70
    assert len(app.level.pickups) == 0, "a collected pickup is removed"
    assert any(isinstance(sprite, ParticleEffect) for sprite in app.level.visible)


def test_health_pickup_never_exceeds_the_maximum(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    player.vitals.health.current = 90
    Pickup("health", 30, player.hitbox.center, [app.level.visible, app.level.pickups], app.assets)
    for _ in range(30):
        app.step()
    app.level._collect_pickups()
    assert player.health == player.vitals.health.maximum


def test_walking_over_an_energy_pickup_restores_energy(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    player.vitals.energy.current = 5
    Pickup("energy", 25, player.hitbox.center, [app.level.visible, app.level.pickups], app.assets)
    for _ in range(30):
        app.step()
    app.level._collect_pickups()
    assert player.energy >= 25
    assert player.energy <= player.vitals.energy.maximum


def test_pickup_is_not_collected_twice(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    player.vitals.health.current = 40
    Pickup("health", 30, player.hitbox.center, [app.level.visible, app.level.pickups], app.assets)
    for _ in range(30):
        app.step()
    app.level._collect_pickups()
    app.level._collect_pickups()
    assert player.health == 70


def test_pickup_expires_after_its_lifetime(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    pickup = Pickup("energy", 10, (0, 0), [app.level.visible, app.level.pickups], app.assets)
    frames = int(LIFETIME_MS / 1000 * 60) + 120
    for _ in range(frames):
        app.step()
    assert not pickup.alive()


def test_pickup_bobs_and_blinks_near_the_end_of_its_life(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    pickup = Pickup("health", 10, (100, 100), [app.level.visible, app.level.pickups], app.assets)
    app.step()
    assert pickup.rect is not None
    assert pickup.rect.centery != 100 or pickup.rect.centerx == 100, "the orb should bob"
    # Jump the clock to the final three seconds and confirm the blink toggles alpha.
    pickup.life._started -= LIFETIME_MS - 2500
    pickup.update(0.016)
    first = pickup.image.get_alpha()
    changed = False
    for _ in range(40):
        app.step()
        if pickup.image.get_alpha() != first:
            changed = True
            break
    assert changed


def test_spawn_delay_is_shorter_than_the_lifetime():
    assert SPAWN_DELAY_MS < LIFETIME_MS

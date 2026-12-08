from game.timers import Cooldown


def test_cooldown_with_a_fake_clock():
    now = {"ticks": 0}
    cooldown = Cooldown(100, now=lambda: now["ticks"])

    assert cooldown.ready
    assert not cooldown.active

    cooldown.start()
    assert cooldown.active
    assert not cooldown.ready

    now["ticks"] = 99
    assert cooldown.active
    now["ticks"] = 100
    assert cooldown.ready
    assert not cooldown.active


def test_cooldown_restart_replaces_the_duration():
    now = {"ticks": 0}
    cooldown = Cooldown(50, now=lambda: now["ticks"])
    cooldown.start()
    now["ticks"] = 40
    cooldown.start(200)
    now["ticks"] = 239
    assert cooldown.active
    now["ticks"] = 240
    assert cooldown.ready

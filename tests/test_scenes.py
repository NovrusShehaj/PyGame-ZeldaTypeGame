import pygame

from game.scenes.base import Scene, SceneManager


class RecordingScene(Scene):
    """Scene that records update and draw calls."""

    def __init__(self, app, name: str, log: list[tuple[str, str]]) -> None:
        super().__init__(app)
        self.name = name
        self.log = log

    def update(self, dt: float) -> None:
        self.log.append(("update", self.name))

    def draw(self, surface: pygame.Surface) -> None:
        self.log.append(("draw", self.name))


def test_stack_blocks_update_and_draws_below(display):
    log: list[tuple[str, str]] = []
    manager = SceneManager()
    world = RecordingScene(object(), "world", log)
    menu = RecordingScene(object(), "menu", log)
    menu.blocks_update = False
    menu.draws_below = True
    manager.push(world)
    manager.push(menu)

    manager.update(0.016)
    manager.draw(pygame.Surface((1, 1)))

    assert log == [
        ("update", "world"),
        ("update", "menu"),
        ("draw", "world"),
        ("draw", "menu"),
    ]


def test_blocking_scene_hides_the_scene_below(display):
    log: list[tuple[str, str]] = []
    manager = SceneManager()
    manager.push(RecordingScene(object(), "world", log))
    manager.push(RecordingScene(object(), "title", log))
    manager.update(0.016)
    manager.draw(pygame.Surface((1, 1)))
    assert log == [("update", "title"), ("draw", "title")]


def test_pop_and_replace_call_enter_and_exit():
    seen: list[str] = []

    class Marked(Scene):
        def __init__(self, name: str) -> None:
            super().__init__(object())
            self.name = name

        def on_enter(self) -> None:
            seen.append(f"enter {self.name}")

        def on_exit(self) -> None:
            seen.append(f"exit {self.name}")

    manager = SceneManager()
    manager.push(Marked("a"))
    manager.replace(Marked("b"))
    manager.pop()
    assert seen == ["enter a", "exit a", "enter b", "exit b"]
    assert len(manager) == 0

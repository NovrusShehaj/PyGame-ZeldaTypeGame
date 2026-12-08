"""Runtime health, energy and upgradeable stats."""

from game.data import PlayerStats

STAT_NAMES = ("health", "energy", "attack", "magic", "speed")


class Resource:
    """A pool with a current value and an upgradeable maximum."""

    def __init__(
        self,
        current: float,
        maximum: float,
        ceiling: float,
        step: float,
        cost: int,
    ) -> None:
        self.current = current
        self.maximum = maximum
        self.ceiling = ceiling
        self.step = step
        self.cost = cost


class Stat:
    """A single upgradeable number such as attack or speed."""

    def __init__(self, value: float, ceiling: float, step: float, cost: int) -> None:
        self.value = value
        self.ceiling = ceiling
        self.step = step
        self.cost = cost


class Vitals:
    """The player's live resources. The TOML file supplies the starting numbers."""

    def __init__(self, stats: PlayerStats) -> None:
        cost = stats.upgrade_cost
        self.cost_growth = stats.upgrade_cost_growth
        self.regen = stats.energy_regen_per_s
        self.exp = stats.exp
        self.health = Resource(
            stats.health.base, stats.health.base, stats.health.max, stats.health.step, cost
        )
        self.energy = Resource(
            stats.energy.base, stats.energy.base, stats.energy.max, stats.energy.step, cost
        )
        self.attack = Stat(stats.attack.base, stats.attack.max, stats.attack.step, cost)
        self.magic = Stat(stats.magic.base, stats.magic.max, stats.magic.step, cost)
        self.speed = Stat(stats.speed.base, stats.speed.max, stats.speed.step, cost)

    def regenerate(self, dt: float) -> None:
        """Restore a fraction of maximum energy. Health does not regenerate."""
        if self.health.current <= 0:
            return
        gain = self.energy.maximum * self.regen * dt
        self.energy.current = min(self.energy.maximum, self.energy.current + gain)

    def heal(self, amount: float) -> None:
        """Restore health without passing the current maximum."""
        self.health.current = min(self.health.maximum, self.health.current + amount)

    def can_upgrade(self, name: str) -> bool:
        """True when the player can afford ``name`` and it is below its ceiling."""
        if self.exp < self._cost(name):
            return False
        return self._value(name) < self._ceiling(name)

    def snapshot(self) -> tuple[dict[str, float], dict[str, int]]:
        """Return the current value and cost of every stat, for the save file."""
        values = {name: self._value(name) for name in STAT_NAMES}
        costs = {name: self._cost(name) for name in STAT_NAMES}
        return values, costs

    def restore(self, values: dict[str, float], costs: dict[str, int]) -> None:
        """Set every stat's value and cost from a save, clamped to its ceiling."""
        for name in STAT_NAMES:
            if name in values:
                self._set_value(name, min(self._ceiling(name), max(0.0, values[name])))
            if name in costs:
                self._set_cost(name, max(1, costs[name]))

    def _set_value(self, name: str, value: float) -> None:
        if name == "health":
            self.health.maximum = value
            self.health.current = min(self.health.current, value)
        elif name == "energy":
            self.energy.maximum = value
            self.energy.current = min(self.energy.current, value)
        elif name == "attack":
            self.attack.value = value
        elif name == "magic":
            self.magic.value = value
        else:
            self.speed.value = value

    def upgrade(self, name: str) -> bool:
        """Spend EXP to raise ``name``. The next purchase costs more."""
        if not self.can_upgrade(name):
            return False
        cost = self._cost(name)
        self.exp -= cost
        self._raise(name)
        grown = max(cost + 1, int(cost * self.cost_growth))
        self._set_cost(name, grown)
        return True

    def _value(self, name: str) -> float:
        if name == "health":
            return self.health.maximum
        if name == "energy":
            return self.energy.maximum
        if name == "attack":
            return self.attack.value
        if name == "magic":
            return self.magic.value
        return self.speed.value

    def _ceiling(self, name: str) -> float:
        if name == "health":
            return self.health.ceiling
        if name == "energy":
            return self.energy.ceiling
        if name == "attack":
            return self.attack.ceiling
        if name == "magic":
            return self.magic.ceiling
        return self.speed.ceiling

    def _cost(self, name: str) -> int:
        if name == "health":
            return self.health.cost
        if name == "energy":
            return self.energy.cost
        if name == "attack":
            return self.attack.cost
        if name == "magic":
            return self.magic.cost
        return self.speed.cost

    def _set_cost(self, name: str, cost: int) -> None:
        if name == "health":
            self.health.cost = cost
        elif name == "energy":
            self.energy.cost = cost
        elif name == "attack":
            self.attack.cost = cost
        elif name == "magic":
            self.magic.cost = cost
        else:
            self.speed.cost = cost

    def _raise(self, name: str) -> None:
        if name == "health":
            self.health.maximum = min(self.health.ceiling, self.health.maximum + self.health.step)
            self.health.current = min(self.health.maximum, self.health.current + self.health.step)
            return
        if name == "energy":
            self.energy.maximum = min(self.energy.ceiling, self.energy.maximum + self.energy.step)
            self.energy.current = min(self.energy.maximum, self.energy.current + self.energy.step)
            return
        if name == "attack":
            self.attack.value = min(self.attack.ceiling, self.attack.value + self.attack.step)
            return
        if name == "magic":
            self.magic.value = min(self.magic.ceiling, self.magic.value + self.magic.step)
            return
        self.speed.value = min(self.speed.ceiling, self.speed.value + self.speed.step)

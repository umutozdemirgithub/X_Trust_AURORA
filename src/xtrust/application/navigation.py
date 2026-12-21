from xtrust.navigation import Mode, validate_module

class NavigationController:
    def __init__(self):
        self.module = "Overview"
        self.mode = Mode.GUIDED

    def navigate(self, name: str) -> bool:
        name = validate_module(name)
        changed = name != self.module
        self.module = name
        return changed

    def select_mode(self, name: str) -> bool:
        mode = Mode(name)
        changed = mode != self.mode
        self.mode = mode
        return changed

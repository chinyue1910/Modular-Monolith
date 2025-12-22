class CoreContainer:
    _annotations: dict[type, object]

    def __init__(self, annotations: dict[type, object]) -> None:
        self._annotations = annotations

    @property
    def annotations(self):
        return self._annotations

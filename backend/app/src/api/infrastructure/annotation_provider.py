from src.modules.authentication.dependencies import Container as AuthenticationContainer
from src.modules.identity.dependencies import Container as IdentityContainer
from src.modules.iot_infra.dependencies import Container as IotInfraContainer
from src.modules.shared.dependencies import Container as SharedContainer
from src.modules.third_party.dependencies import Container as ThirdPartyContainer
from src.modules.time_of_use.dependencies import Container as TimeOfUseContainer


class AnnotationProvider:
    def __init__(self):
        self._annotations: dict[type, object] = {
            **AuthenticationContainer().annotations,
            **IdentityContainer().annotations,
            **IotInfraContainer().annotations,
            **ThirdPartyContainer().annotations,
            **TimeOfUseContainer().annotations,
            **SharedContainer().annotations,
        }

    @property
    def annotations(self):
        return self._annotations

    def add_annotation(self, annotation: type, value: object) -> None:
        self._annotations[annotation] = value

    def get_annotation(self, annotation: type) -> object:
        if annotation in self._annotations:
            return self._annotations[annotation]

        raise Exception(f"Cannot resolve annotation: {annotation}")

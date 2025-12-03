from src.modules.authentication.dependencies import Container as AuthenticationContainer
from src.modules.identity.dependencies import Container as IdentityContainer
from src.modules.iot_infra.dependencies import Container as IotInfraContainer
from src.modules.shared.dependencies import Container as SharedContainer
from src.modules.third_party.dependencies import Container as ThirdPartyContainer
from src.modules.time_of_use.dependencies import Container as TimeOfUseContainer
from typing import Annotated, Type, TypeVar

TAnnotation = TypeVar("TAnnotation")


class AnnotationProvider:
    def __init__(self):
        self._annotations = {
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

    def add_annotation(self, annotation: Type[TAnnotation], value: Annotated) -> None:
        self._annotations[annotation] = value

    def get_annotation(self, annotation: Type[TAnnotation]) -> Annotated[TAnnotation, ...]:
        if annotation in self._annotations:
            return self._annotations[annotation]

        raise Exception(f"Cannot resolve annotation: {annotation}")

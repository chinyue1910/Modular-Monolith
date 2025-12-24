from src.modules.authentication.dependencies import Container as AuthenticationContainer
from src.modules.identity.dependencies import Container as IdentityContainer
from src.modules.iot_infra.dependencies import Container as IotInfraContainer
from src.modules.shared.dependencies import Container as SharedContainer
from src.modules.notification.dependencies import Container as ThirdPartyContainer
from src.modules.time_of_use.dependencies import Container as TimeOfUseContainer
from src.modules.work_order.dependencies import Container as WorkOrderContainer
from src.seedwork.dependencies import CoreContainer


class AnnotationProvider(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                **AuthenticationContainer().annotations,
                **IdentityContainer().annotations,
                **IotInfraContainer().annotations,
                **ThirdPartyContainer().annotations,
                **TimeOfUseContainer().annotations,
                **SharedContainer().annotations,
                **WorkOrderContainer().annotations,
            }
        )

    def add_annotation(self, annotation: type, value: object) -> None:
        self._annotations[annotation] = value

    def get_annotation(self, annotation: type) -> object:
        if annotation in self._annotations:
            return self._annotations[annotation]

        raise Exception(f"Cannot resolve annotation: {annotation}")

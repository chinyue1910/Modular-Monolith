from src.seedwork.domain.services import DomainService
from src.seedwork.domain.value_objects import GenericUUID

class UserService(DomainService):
    def access_user_data(self, user_id: GenericUUID, current_user_id: GenericUUID):
        pass
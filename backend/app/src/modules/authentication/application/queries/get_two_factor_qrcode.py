from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OtpProvider
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.application.queries import Query
from src.seedwork.domain.value_objects import CurrentUser

from ...domain.repositories import UserRepository


@dataclass
class GetTwoFactorQRcodeQuery(Query[str]): ...


@authentication_module.register_handler(GetTwoFactorQRcodeQuery)
async def get_two_factor_qrcode(
    otp_provider: OtpProvider, user_repository: UserRepository, current_user: CurrentUser
) -> str:
    if (user := await user_repository.get_by_id(current_user.id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    if not user.first_login:
        raise ApplicationException("不允許重複驗證", 400)

    file_path = otp_provider.generate_totp_qrcode(
        secret=user.two_factor.secret,
        name=user.profile.name,
        account=user.account,
    )

    return file_path

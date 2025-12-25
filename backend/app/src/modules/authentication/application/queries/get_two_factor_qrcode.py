from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OtpProvider
from src.seedwork.application.exceptions import ApplicationException, NotFoundException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository


@dataclass
class GetTwoFactorQRcodeQuery(Query[str]): ...


@authentication_module.add_query_handler(GetTwoFactorQRcodeQuery)
async def get_two_factor_qrcode(
    query: GetTwoFactorQRcodeQuery,
    otp_provider: OtpProvider,
    user_repository: UserRepository,
) -> str:
    assert query.trigger_by_id is not None

    if (current_user := await user_repository.get_by_id(query.trigger_by_id)) is None:
        raise NotFoundException("使用者不存在。", 404)

    if not current_user.first_login:
        raise ApplicationException("不允許重複驗證", 400)

    file_path = otp_provider.generate_totp_qrcode(
        secret=current_user.two_factor.secret,
        name=current_user.profile.name,
        account=current_user.account,
    )

    return file_path

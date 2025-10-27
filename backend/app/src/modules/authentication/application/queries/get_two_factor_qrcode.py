from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.modules.shared.application.providers import OAuth2Provider
from src.seedwork.application.exceptions import ApplicationException
from ...domain.repositories import UserRepository
from src.seedwork.application.queries import Query

from ..providers import OtpProvider


@dataclass
class GetTwoFactorQRcodeQuery(Query[str]): ...


@authentication_module.handler(GetTwoFactorQRcodeQuery)
async def get_two_factor_qrcode(
    otp_provider: OtpProvider, oauth2_provider: OAuth2Provider, user_repository: UserRepository
) -> str:
    current_user = await oauth2_provider.get_current_user()
    current_user = await user_repository.get_by_id(current_user.id)
    if current_user is None:
        raise ApplicationException("使用者不存在。", 404)

    if not current_user.first_login:
        raise ApplicationException("不允許重複驗證", 400)

    file_path = otp_provider.generate_totp_qrcode(
        secret=current_user.two_factor.secret,
        name=current_user.profile.name,
        account=current_user.account,
    )

    return file_path

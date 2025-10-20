from dataclasses import dataclass

from src.modules.authentication.application import authentication_module
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ..providers import CurrentUserProvider, OtpProvider


@dataclass
class GetTwoFactorQRcodeQuery(Query[str]): ...


@authentication_module.handler(GetTwoFactorQRcodeQuery)
async def get_two_factor_qrcode(
    otp_provider: OtpProvider, current_user_provider: CurrentUserProvider
) -> str:
    current_user = await current_user_provider.get_current_user()

    if current_user.ip is not None:
        raise ApplicationException(message="不允許重複驗證", status_code=400)

    file_path = otp_provider.generate_totp_qrcode(
        secret=current_user.two_factor, name=current_user.name, account=current_user.account
    )

    return file_path

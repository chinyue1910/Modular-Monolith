from dataclasses import dataclass


from src.modules.shared.domain.value_objects import UserId
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import Query

from ...domain.repositories import UserRepository
from ..providers import OtpProvider


@dataclass
class GetTwoFactorQRcodeQuery(Query[str]):
    current_user_id: UserId



async def get_two_factor_qrcode(
    query: GetTwoFactorQRcodeQuery, user_repository: UserRepository, otp_provider: OtpProvider
) -> str:
    current_user = await user_repository.get_by_id(query.current_user_id)

    if current_user.ip is not None:
        raise ApplicationException(message="不允許重複驗證", status_code=400)

    file_path = await otp_provider.generate_totp_qrcode(
        secret=current_user.two_factor, name=current_user.account
    )

    return file_path

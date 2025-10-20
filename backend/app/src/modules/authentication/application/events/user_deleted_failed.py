import logging



from ...domain.events import UserDeleteFailedEvent
from ...domain.repositories import UserRepository



async def user_deleted(
    event: UserDeleteFailedEvent, user_repository: UserRepository, logger: logging.Logger
):
    try:
        users = [await user_repository.get_by_id(user_id) for user_id in event.user_ids]
        for user in users:
            user.created_by_id = event.original_created_by_id
        deleted_user = await user_repository.get_by_id(
            event.original_created_by_id, skip_filter=True
        )
        await user_repository.restore(deleted_user)
        await user_repository.persist_all()
    except Exception as ex:
        logger.error(f"Failed to handle UserDeleteFailedEvent: {ex}")

from .email import get_settings as get_email_settings
from .database import get_settings as get_database_settings
from .redis import get_settings as get_redis_settings
from .minio import get_settings as get_minio_settings
from .default import get_settings as get_default_settings

email_settings = get_email_settings()
database_settings = get_database_settings()
redis_settings = get_redis_settings()
minio_settings = get_minio_settings()
default_settings = get_default_settings()

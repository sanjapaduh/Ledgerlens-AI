from docuflow.core import config
from docuflow.infrastructure.database.db import Base

config.set_main_option("sqlalchemy.url", config.get_settings().database_url)
target_metadata = Base.metadata
from sqlalchemy import create_engine, select
import backoff

from helpers import MySQLSettings


@backoff.on_exception(backoff.expo, exception=ValueError, max_time=60)
def is_pinging(engine):
    with engine.connect() as connection:
        result = connection.execute(select(1))
        if not result:
            raise ValueError("Connection failed")


if __name__ == "__main__":
    mysql_settings = MySQLSettings()
    mysql_engine = create_engine(mysql_settings.get_dsn_sync())
    is_pinging(mysql_engine)
    mysql_engine.dispose()

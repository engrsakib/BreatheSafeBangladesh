from alembic import context
from app.models import Base
target_metadata = Base.metadata
def run_migrations_online():
    from sqlalchemy import create_engine
    import os
    engine = create_engine(os.environ["DATABASE_URL"].replace("+asyncpg", ""))
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction(): context.run_migrations()
run_migrations_online()

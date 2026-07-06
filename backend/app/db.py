from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from pgvector.psycopg import register_vector_async
from sqlalchemy import event
import os

pguser = os.environ['POSTGRES_USER']
pgpass = os.environ['POSTGRES_PASSWORD']
pgdb = os.environ['POSTGRES_DB']
pghost = os.environ['POSTGRES_HOST']
url = f"postgresql+psycopg://{pguser}:{pgpass}@{pghost}:5432/{pgdb}"
engine = create_async_engine(url, echo=os.getenv('SQL_ECHO', '').lower() in ('1', 'true', 'yes'))
async_session = async_sessionmaker(engine, expire_on_commit=False)

@event.listens_for(engine.sync_engine, "connect")
def connect(dbapi_connection, _):
    dbapi_connection.run_async(register_vector_async)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


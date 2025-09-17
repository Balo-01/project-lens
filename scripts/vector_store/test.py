from sqlalchemy import text
from database import Database

with Database.get_session() as session:
    result = session.execute(text("SELECT current_database(), current_user, now()"))
    print(result.fetchall())
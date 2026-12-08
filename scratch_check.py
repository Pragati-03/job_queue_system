from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from app.models import Job

print(CreateTable(Job.__table__).compile(dialect=postgresql.dialect()))
for index in Job.__table__.indexes:
    print(CreateIndex(index).compile(dialect=postgresql.dialect()))
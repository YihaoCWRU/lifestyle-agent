from sqlalchemy import inspect, text
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings
from app.db.session import Base, engine


def upgrade_local_sqlite_schema() -> None:
    """Apply additive development migrations without touching user data."""
    if engine.dialect.name != "sqlite" or "feedback" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("feedback")}
    additions = {"feedback_id": "VARCHAR", "model_suggestion": "JSON", "final_modifications": "JSON"}
    with engine.begin() as connection:
        for name, sql_type in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE feedback ADD COLUMN {name} {sql_type}"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_feedback_user_feedback_id_runtime ON feedback (user_id, feedback_id)"))


Base.metadata.create_all(bind=engine)
upgrade_local_sqlite_schema()

app = FastAPI(title="Lifestyle-Agent", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

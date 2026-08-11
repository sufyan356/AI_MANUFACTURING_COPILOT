# from sqlalchemy import create_engine
# from sqlalchemy.orm import declarative_base, sessionmaker

# from BACKEND.app.config import DATABASE_URL


# # ============================================================
# # DATABASE ENGINE
# # ============================================================

# engine = create_engine(
#     DATABASE_URL,
#     pool_pre_ping=True
# )


# # ============================================================
# # DATABASE SESSION
# # ============================================================

# SessionLocal = sessionmaker(
#     autocommit=False,
#     autoflush=False,
#     bind=engine
# )


# # ============================================================
# # BASE
# # ============================================================

# Base = declarative_base()


# # ============================================================
# # DATABASE DEPENDENCY
# # ============================================================

# def get_db():
#     db = SessionLocal()

#     try:
#         yield db
#     finally:
#         db.close()


from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from BACKEND.app.config import DATABASE_URL


# ============================================================
# DATABASE ENGINE
# ============================================================

engine = create_engine(
    DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    ),
    pool_pre_ping=True
)


# ============================================================
# DATABASE SESSION
# ============================================================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ============================================================
# BASE
# ============================================================

Base = declarative_base()


# ============================================================
# DATABASE DEPENDENCY
# ============================================================

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
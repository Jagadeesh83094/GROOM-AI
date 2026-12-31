"""Database access for GROOM AI. SQLite locally; PostgreSQL via DATABASE_URL in deployment."""
import json
import os
from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, MetaData, String, Table, Text, UniqueConstraint, create_engine, select, update, delete

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if not DATABASE_URL:
    try:
        import streamlit as st
        DATABASE_URL = st.secrets.get("DATABASE_URL", "")
    except Exception:
        DATABASE_URL = ""
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
if not DATABASE_URL:
    DATABASE_URL = "sqlite:///groom_ai.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}, pool_pre_ping=True)
metadata = MetaData()
users = Table("users", metadata, Column("id", Integer, primary_key=True), Column("email", String(320), nullable=False, unique=True, index=True), Column("password_hash", String(512), nullable=False), Column("created_at", DateTime(timezone=True), nullable=False))
profiles = Table("profiles", metadata, Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True), Column("name", String(60), nullable=False, default=""), Column("audience", String(40), nullable=False, default="Prefer not to say"), Column("skin_type", String(30), nullable=False, default="Not sure"), Column("skin_concerns", Text, nullable=False, default="[]"), Column("hair_type", String(30), nullable=False, default="Not sure"), Column("hair_concern", String(40), nullable=False, default="No specific concern"), Column("budget", String(30), nullable=False, default="Under ₹500"), Column("pincode", String(6), nullable=False, default=""))
routine_entries = Table("routine_entries", metadata, Column("id", Integer, primary_key=True), Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False), Column("task_date", Date, nullable=False), Column("task", String(180), nullable=False), Column("completed", Boolean, nullable=False, default=False), UniqueConstraint("user_id", "task_date", "task", name="uq_routine_user_day_task"))
saved_products = Table("saved_products", metadata, Column("id", Integer, primary_key=True), Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False), Column("product_id", String(180), nullable=False), Column("name", String(300), nullable=False), Column("brand", String(160)), Column("price", String(40)), Column("currency", String(8), nullable=False, default="INR"), Column("platform", String(60)), Column("product_url", Text), Column("image_url", Text), Column("saved_at", DateTime(timezone=True), nullable=False), UniqueConstraint("user_id", "product_id", "platform", name="uq_saved_user_product_platform"))
grooming_blueprints = Table("grooming_blueprints", metadata, Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True), Column("profile_snapshot", Text, nullable=False), Column("blueprint_json", Text, nullable=False), Column("updated_at", DateTime(timezone=True), nullable=False))
chat_messages = Table("chat_messages", metadata, Column("id", Integer, primary_key=True), Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False), Column("role", String(20), nullable=False), Column("content", Text, nullable=False), Column("created_at", DateTime(timezone=True), nullable=False))

def init_db():
    metadata.create_all(engine)

def create_user(email, password_hash):
    with engine.begin() as conn:
        result = conn.execute(users.insert().values(email=email, password_hash=password_hash, created_at=datetime.now(timezone.utc)))
        return result.inserted_primary_key[0]

def find_user(email):
    with engine.connect() as conn:
        row = conn.execute(select(users).where(users.c.email == email)).mappings().first()
        return dict(row) if row else None

def find_user_by_id(user_id):
    with engine.connect() as conn:
        row = conn.execute(select(users.c.id, users.c.email).where(users.c.id == user_id)).mappings().first()
        return dict(row) if row else None

def load_profile(user_id):
    defaults = {"name":"", "audience":"Prefer not to say", "skin_type":"Not sure", "skin_concerns":["Dullness"], "hair_type":"Not sure", "hair_concern":"No specific concern", "budget":"Under ₹500", "pincode":""}
    with engine.connect() as conn:
        row = conn.execute(select(profiles).where(profiles.c.user_id == user_id)).mappings().first()
    if not row:
        return defaults
    result = dict(row)
    try:
        result["skin_concerns"] = json.loads(result.get("skin_concerns") or "[]")
    except (TypeError, json.JSONDecodeError):
        result["skin_concerns"] = []
    return result

def save_profile(user_id, profile):
    values = {"name":profile.get("name","").strip()[:60], "audience":profile.get("audience","Prefer not to say"), "skin_type":profile.get("skin_type","Not sure"), "skin_concerns":json.dumps(profile.get("skin_concerns",[])), "hair_type":profile.get("hair_type","Not sure"), "hair_concern":profile.get("hair_concern","No specific concern"), "budget":profile.get("budget","Under ₹500"), "pincode":profile.get("pincode","")}
    with engine.begin() as conn:
        exists = conn.execute(select(profiles.c.user_id).where(profiles.c.user_id == user_id)).first()
        if exists:
            conn.execute(update(profiles).where(profiles.c.user_id == user_id).values(**values))
        else:
            conn.execute(profiles.insert().values(user_id=user_id, **values))

def get_routine(user_id, task_date):
    with engine.connect() as conn:
        rows = conn.execute(select(routine_entries.c.task, routine_entries.c.completed).where(routine_entries.c.user_id == user_id, routine_entries.c.task_date == task_date)).all()
    return {row.task:row.completed for row in rows}

def set_routine_task(user_id, task_date, task, completed):
    with engine.begin() as conn:
        exists = conn.execute(select(routine_entries.c.id).where(routine_entries.c.user_id == user_id, routine_entries.c.task_date == task_date, routine_entries.c.task == task)).first()
        if exists:
            conn.execute(update(routine_entries).where(routine_entries.c.user_id == user_id, routine_entries.c.task_date == task_date, routine_entries.c.task == task).values(completed=completed))
        else:
            conn.execute(routine_entries.insert().values(user_id=user_id, task_date=task_date, task=task, completed=completed))

def get_saved_products(user_id):
    with engine.connect() as conn:
        rows = conn.execute(select(saved_products).where(saved_products.c.user_id == user_id).order_by(saved_products.c.saved_at.desc())).mappings().all()
    return [dict(row) for row in rows]

def save_product(user_id, product):
    product_id = str(product.get("id") or product.get("name") or "")[:180]
    platform = str(product.get("platform") or "Unknown")[:60]
    if not product_id:
        return
    with engine.begin() as conn:
        exists = conn.execute(select(saved_products.c.id).where(saved_products.c.user_id == user_id, saved_products.c.product_id == product_id, saved_products.c.platform == platform)).first()
        if not exists:
            conn.execute(saved_products.insert().values(user_id=user_id, product_id=product_id, name=str(product.get("name") or "Unnamed product")[:300], brand=str(product.get("brand") or "")[:160], price=str(product.get("price") or ""), currency=str(product.get("currency") or "INR")[:8], platform=platform, product_url=product.get("url"), image_url=product.get("image"), saved_at=datetime.now(timezone.utc)))

def remove_saved_product(user_id, saved_id):
    with engine.begin() as conn:
        conn.execute(delete(saved_products).where(saved_products.c.id == saved_id, saved_products.c.user_id == user_id))

def get_chat_history(user_id, limit=40):
    with engine.connect() as conn:
        rows = conn.execute(select(chat_messages.c.role, chat_messages.c.content).where(chat_messages.c.user_id == user_id).order_by(chat_messages.c.id.desc()).limit(limit)).all()
    return [{"role":row.role, "content":row.content} for row in reversed(rows)]

def add_chat_message(user_id, role, content):
    with engine.begin() as conn:
        conn.execute(chat_messages.insert().values(user_id=user_id, role=role, content=content[:12000], created_at=datetime.now(timezone.utc)))

def get_grooming_blueprint(user_id):
    with engine.connect() as conn:
        row = conn.execute(select(grooming_blueprints).where(grooming_blueprints.c.user_id == user_id)).mappings().first()
    if not row:
        return None
    try:
        return {"profile_snapshot":json.loads(row["profile_snapshot"]), "blueprint":json.loads(row["blueprint_json"]), "updated_at":row["updated_at"]}
    except (TypeError, json.JSONDecodeError):
        return None

def save_grooming_blueprint(user_id, profile_snapshot, blueprint):
    with engine.begin() as conn:
        values = {"profile_snapshot":json.dumps(profile_snapshot, sort_keys=True), "blueprint_json":json.dumps(blueprint), "updated_at":datetime.now(timezone.utc)}
        exists = conn.execute(select(grooming_blueprints.c.user_id).where(grooming_blueprints.c.user_id == user_id)).first()
        if exists:
            conn.execute(update(grooming_blueprints).where(grooming_blueprints.c.user_id == user_id).values(**values))
        else:
            conn.execute(grooming_blueprints.insert().values(user_id=user_id, **values))

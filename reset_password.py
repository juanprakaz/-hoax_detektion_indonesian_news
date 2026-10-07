# reset_password.py — taruh di root project (C:\hoax_project\reset_password.py)
# Cara pakai: python reset_password.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os

from auth import hash_password
from main import User  # pakai model User yang sama dari main.py

load_dotenv()

DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "hoax_db")

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def reset_password():
    db = SessionLocal()

    username = input("Username yang mau direset: ").strip()
    user = db.query(User).filter(User.username == username).first()

    if not user:
        print(f"User '{username}' tidak ditemukan.")
        db.close()
        return

    new_password = input(f"Password baru untuk '{username}': ").strip()
    if len(new_password) < 6:
        print("Password minimal 6 karakter, coba lagi.")
        db.close()
        return

    user.password_hash = hash_password(new_password)
    db.commit()
    db.close()
    print(f"Password untuk '{username}' berhasil direset.")


if __name__ == "__main__":
    reset_password()

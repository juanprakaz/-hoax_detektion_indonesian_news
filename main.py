from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import relationship
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import io
import textwrap
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from ml.classifier import HoaxClassifier
from auth import hash_password, verify_password

# ============================================================
# SETUP
# ============================================================
load_dotenv()  # baca file .env

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


SESSION_SECRET = os.getenv("SESSION_SECRET")
if not SESSION_SECRET:
    raise RuntimeError("SESSION_SECRET belum diatur di file .env")

app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, max_age=None)

SESSION_TIMEOUT_MINUTES = 30

# ============================================================
# DATABASE
# ============================================================
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "hoax_db")

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    histories = relationship("History", back_populates="user")


class History(Base):
    __tablename__ = "history"
    id = Column(Integer, primary_key=True, index=True)
    text = Column(String(1000))
    label = Column(String(50))
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.now)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="histories")


class Cetak(Base):
    __tablename__ = "cetak"
    id = Column(Integer, primary_key=True, index=True)
    history_id = Column(Integer, ForeignKey("history.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    history = relationship("History")
    user = relationship("User")


Base.metadata.create_all(bind=engine)

# ============================================================
# LOAD MODEL
# ============================================================
classifier = HoaxClassifier()

# ============================================================
# AUTH HELPER
# ============================================================
def get_current_user(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return None

    # cek idle timeout: kalau sudah lebih dari SESSION_TIMEOUT_MINUTES sejak
    # aktivitas terakhir, anggap session kadaluarsa dan paksa login ulang
    last_activity_str = request.session.get("last_activity")
    if last_activity_str:
        last_activity = datetime.fromisoformat(last_activity_str)
        if datetime.now() - last_activity > timedelta(minutes=SESSION_TIMEOUT_MINUTES):
            request.session.clear()
            return None

    # request ini dianggap "aktivitas" -> perpanjang idle timer
    request.session["last_activity"] = datetime.now().isoformat()

    db = SessionLocal()
    user = db.query(User).filter(User.id == user_id).first()
    db.close()
    return user


# ============================================================
# PDF HELPER
# ============================================================
def generate_pdf(record: History, username: str) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(2 * cm, height - 2 * cm, "Hasil Klasifikasi Berita")

    c.setFont("Helvetica", 10)
    c.drawString(2 * cm, height - 2.8 * cm, f"Dianalisis oleh: {username}")
    c.drawString(2 * cm, height - 3.3 * cm, f"Waktu analisis: {record.created_at.strftime('%d/%m/%Y %H:%M')}")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, height - 4.3 * cm, "Teks Berita:")

    c.setFont("Helvetica", 10)
    text_obj = c.beginText(2 * cm, height - 5 * cm)
    text_obj.setLeading(14)
    wrapped_lines = textwrap.wrap(record.text or "", width=95)
    for line in wrapped_lines:
        text_obj.textLine(line)
    c.drawText(text_obj)

    y = height - 5 * cm - (len(wrapped_lines) * 14) - 30

    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, y, f"Label: {record.label}")
    c.drawString(2 * cm, y - 20, f"Tingkat Keyakinan: {record.confidence}%")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


# ============================================================
# ROUTES — AUTH
# ============================================================
@app.get("/register", response_class=HTMLResponse)
async def register_form(request: Request):
    return templates.TemplateResponse(request, "register.html", {"error": None})


@app.post("/register", response_class=HTMLResponse)
async def register(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    existing = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing:
        db.close()
        return templates.TemplateResponse(request, "register.html", {
            "error": "Username atau email sudah terdaftar"
        })

    new_user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(new_user)
    db.commit()
    db.close()
    return RedirectResponse(url="/login?registered=1", status_code=303)


@app.get("/login", response_class=HTMLResponse)
async def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    db.close()

    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(request, "login.html", {
            "error": "Username atau password salah"
        })

    request.session["user_id"] = user.id
    request.session["last_activity"] = datetime.now().isoformat()
    return RedirectResponse(url="/?login_success=1", status_code=303)


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# ============================================================
# ROUTES — APLIKASI UTAMA (sekarang wajib login)
# ============================================================
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "index.html", {"result": None, "input_text": "", "history_id": None})


@app.post("/classify", response_class=HTMLResponse)
async def classify(request: Request, text: str = Form(...)):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    result = classifier.predict(text)

    db = SessionLocal()
    history = History(
        text=text[:500],
        label=result['label'],
        confidence=result['confidence'],
        user_id=user.id,
    )
    db.add(history)
    db.commit()
    db.refresh(history)  # pastikan history.id sudah terisi setelah INSERT
    history_id = history.id
    db.close()

    return templates.TemplateResponse(request, "index.html", {
        "result": result,
        "input_text": text,
        "history_id": history_id
    })


@app.get("/history", response_class=HTMLResponse)
async def history(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    db = SessionLocal()
    records = db.query(History).filter(History.user_id == user.id).order_by(History.created_at.desc(), History.id.desc()).limit(50).all()
    db.close()
    return templates.TemplateResponse(request, "history.html", {
        "records": records
    })


@app.get("/cetak/{history_id}")
async def cetak_pdf(request: Request, history_id: int):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    db = SessionLocal()
    # filter user_id juga -> mencegah user A mengunduh/mencetak riwayat milik user B
    # cuma dengan menebak-nebak history_id di URL
    record = db.query(History).filter(History.id == history_id, History.user_id == user.id).first()

    if not record:
        db.close()
        return RedirectResponse(url="/", status_code=303)

    pdf_bytes = generate_pdf(record, user.username)

    cetak_log = Cetak(history_id=record.id, user_id=user.id)
    db.add(cetak_log)
    db.commit()
    db.close()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=hasil_klasifikasi_{history_id}.pdf"}
    )
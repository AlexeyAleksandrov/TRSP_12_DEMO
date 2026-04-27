from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

app = FastAPI()

# настройка подключения к sqlite
DATABASE_URL = "sqlite:///./users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# модель таблицы пользователей
class UserModel(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    email = Column(String)

Base.metadata.create_all(bind=engine)

# временное хранилище активных сессий
sessions = {}

# pydantic модели для валидации
class UserCredentials(BaseModel):
    username: str
    password: str

class UserData(BaseModel):
    user_id: int
    username: str
    email: str

# получение сессии базы данных
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# вспомогательная функция для добавления тестового пользователя
def init_test_user():
    db = SessionLocal()
    existing_user = db.query(UserModel).filter(UserModel.username == "user123").first()
    if not existing_user:
        test_user = UserModel(
            user_id=1,
            username="user123",
            password="secretpassword",
            email="user@example.com"
        )
        db.add(test_user)
        db.commit()
    db.close()

init_test_user()

# эндпоинт для аутентификации пользователя
@app.post("/login/")
def login(user_creds: UserCredentials, response: Response):
    db = SessionLocal()
    user = db.query(UserModel).filter(UserModel.username == user_creds.username).first()
    db.close()
    
    if user and user.password == user_creds.password:
        response.set_cookie(key="session_cookie", value="my_random_cookie")
        sessions[user_creds.username] = "my_random_cookie"
        return {"message": "Login successful"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

# эндпоинт для получения защищенных данных пользователя
@app.get("/protected_data/", response_model=UserData)
def protected_data(request: Request):
    for username, cookie in sessions.items():
        if request.cookies.get("session_cookie") and cookie == request.cookies.get("session_cookie"):
            user = get_user_by_username(username)
            return UserData(**user)
    raise HTTPException(status_code=401, detail="Bad cookie")

# получение пользователя по имени из базы данных
def get_user_by_username(username: str):
    db = SessionLocal()
    user = db.query(UserModel).filter(UserModel.username == username).first()
    db.close()
    
    if user:
        return {
            "user_id": user.user_id,
            "username": user.username,
            "email": user.email
        }
    else:
        raise HTTPException(status_code=404, detail="User not found")

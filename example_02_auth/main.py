from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# настройка sqlite для хранения пользователей
DATABASE_URL = "sqlite:///./auth_users.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# модель пользователя в базе данных
class UserModel(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    role = Column(String)

Base.metadata.create_all(bind=engine)

# секретный ключ для подписи jwt токенов
SECRET_KEY = "a7f3d9e8b2c4a1f6e5d8b9c2a3f4e7d1b8c5a2f9e6d3b7c4a1f8e5d2b9c6a3f7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# pydantic модели
class User(BaseModel):
    username: str
    role: str

class Token(BaseModel):
    access_token: str
    token_type: str

# инициализация тестовых пользователей в базе
def init_test_users():
    db = SessionLocal()
    if db.query(UserModel).count() == 0:
        users_data = [
            {"username": "user1", "password": "password1", "role": "admin"},
            {"username": "user2", "password": "password2", "role": "user"},
        ]
        for user_data in users_data:
            user = UserModel(**user_data)
            db.add(user)
        db.commit()
    db.close()

init_test_users()

# создание jwt токена доступа
def create_access_token(data: dict, expires_delta: timedelta = timedelta(minutes=15)):
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# получение пользователя из базы данных
def get_user_from_db(username: str):
    db = SessionLocal()
    user = db.query(UserModel).filter(UserModel.username == username).first()
    db.close()
    if user:
        return {"username": user.username, "password": user.password, "role": user.role}
    return None

# извлечение текущего пользователя из токена
def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token is invalid")
        user = get_user_from_db(username)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token is invalid")

# эндпоинт для получения токена доступа
@app.post("/token", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user_from_db(form_data.username)
    if not user or user["password"] != form_data.password:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    access_token = create_access_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

# защищенный эндпоинт доступный только администраторам
@app.get("/protected")
def protected_route(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="You do not have access to this resource")
    return {"message": "Protected content"}

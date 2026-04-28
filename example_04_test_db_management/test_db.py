from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .main import Base

# url тестовой базы данных sqlite
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_products.db"

# создание движка для тестовой базы данных
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

# создание фабрики сессий для тестов
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# создание всех таблиц в тестовой базе данных
def init_db():
    Base.metadata.create_all(bind=engine)

# удаление всех таблиц из тестовой базы данных
def drop_db():
    Base.metadata.drop_all(bind=engine)

from fastapi.testclient import TestClient
from .main import app

client = TestClient(app)

# тестирование процесса логина и доступа к защищенным данным
def test_login_and_access_data():
    # отправляем учетные данные для авторизации
    login_data = {
        "username": "user123",
        "password": "secretpassword"
    }
    response = client.post("/login/", json=login_data)
    assert response.status_code == 200
    assert "session_cookie" in response.cookies
    
    # извлекаем cookie из ответа сервера
    cookies = response.cookies
    cookie_value = cookies["session_cookie"]
    
    # проверяем доступ к защищенному эндпоинту с полученным cookie
    headers = {
        "Cookie": f"session_cookie={cookie_value}"
    }
    response = client.get("/protected_data/", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "user_id" in data
    assert "username" in data
    assert "email" in data
    assert data["username"] == "user123"

# тестирование попытки логина с неверными данными
def test_login_invalid_credentials():
    login_data = {
        "username": "wronguser",
        "password": "wrongpassword"
    }
    response = client.post("/login/", json=login_data)
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}

# тестирование доступа к защищенным данным без cookie
def test_protected_data_without_cookie():
    fresh_client = TestClient(app)
    response = fresh_client.get("/protected_data/")
    assert response.status_code == 401
    assert response.json() == {"detail": "Bad cookie"}

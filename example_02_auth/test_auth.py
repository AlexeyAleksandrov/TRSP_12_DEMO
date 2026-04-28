from fastapi.testclient import TestClient
from .main import app

client = TestClient(app)

# тестирование доступа к защищенному ресурсу для администратора
def test_access_protected_route():
    # выполняем логин и получаем токен доступа
    login_data = {"username": "user1", "password": "password1"}
    response = client.post("/token", data=login_data)
    assert response.status_code == 200
    token = response.json().get("access_token")
    
    # отправляем запрос к защищенному ресурсу с токеном
    response = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"message": "Protected content"}

# тестирование попытки доступа пользователя с недостаточными правами
def test_access_protected_route_forbidden():
    # логинимся под обычным пользователем
    login_data = {"username": "user2", "password": "password2"}
    response = client.post("/token", data=login_data)
    assert response.status_code == 200
    token = response.json().get("access_token")
    
    # пытаемся получить доступ к защищенному ресурсу
    response = client.get("/protected", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json() == {"detail": "You do not have access to this resource"}

# тестирование попытки логина с неверными учетными данными
def test_invalid_login():
    login_data = {"username": "nonexistent", "password": "wrong"}
    response = client.post("/token", data=login_data)
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid credentials"}

# тестирование доступа без токена
def test_access_protected_without_token():
    response = client.get("/protected")
    assert response.status_code == 401

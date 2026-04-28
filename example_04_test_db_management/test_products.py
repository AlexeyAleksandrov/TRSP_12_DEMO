from fastapi.testclient import TestClient
import pytest
from .main import app, SessionLocal, Product
from .test_db import init_db, drop_db, TestingSessionLocal

client = TestClient(app)

# фикстура для инициализации и очистки тестовой базы данных
@pytest.fixture(scope="module", autouse=True)
def setup_and_teardown():
    # создание тестовой базы данных перед запуском тестов
    init_db()
    
    yield
    
    # удаление тестовой базы данных после завершения всех тестов
    drop_db()

# фикстура для очистки таблицы продуктов перед каждым тестом
@pytest.fixture(autouse=True)
def clear_products():
    db = SessionLocal()
    db.query(Product).delete()
    db.commit()
    db.close()

# тестирование создания продукта
def test_create_product():
    response = client.post("/products/", json={"name": "Laptop", "price": 999.99, "category": "Electronics"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Laptop"
    assert data["price"] == 999.99
    assert data["category"] == "Electronics"
    assert "id" in data

# тестирование получения продукта по идентификатору
def test_read_product():
    # создаем продукт через api
    create_response = client.post("/products/", json={"name": "Mouse", "price": 25.50, "category": "Electronics"})
    product_id = create_response.json()["id"]
    
    # получаем продукт по идентификатору
    response = client.get(f"/products/{product_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == product_id
    assert data["name"] == "Mouse"

# тестирование получения списка продуктов
def test_list_products():
    # создаем несколько продуктов
    products_data = [
        {"name": "Keyboard", "price": 50.0, "category": "Electronics"},
        {"name": "Chair", "price": 150.0, "category": "Furniture"},
        {"name": "Monitor", "price": 300.0, "category": "Electronics"}
    ]
    
    for product in products_data:
        client.post("/products/", json=product)
    
    # получаем весь список продуктов
    response = client.get("/products/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3

# тестирование фильтрации продуктов по категории
def test_list_products_by_category():
    # создаем продукты разных категорий
    products_data = [
        {"name": "Desk", "price": 200.0, "category": "Furniture"},
        {"name": "Tablet", "price": 400.0, "category": "Electronics"},
        {"name": "Sofa", "price": 800.0, "category": "Furniture"}
    ]
    
    for product in products_data:
        client.post("/products/", json=product)
    
    # фильтруем по категории мебели
    response = client.get("/products/?category=Furniture")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert all(item["category"] == "Furniture" for item in data)

# тестирование обновления продукта
def test_update_product():
    # создаем продукт
    create_response = client.post("/products/", json={"name": "Old Phone", "price": 500.0, "category": "Electronics"})
    product_id = create_response.json()["id"]
    
    # обновляем информацию о продукте
    update_data = {"name": "New Phone", "price": 800.0, "category": "Electronics"}
    response = client.put(f"/products/{product_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Phone"
    assert data["price"] == 800.0
    
    # проверяем что изменения сохранены в базе
    db = SessionLocal()
    updated_product = db.query(Product).filter(Product.id == product_id).first()
    assert updated_product.name == "New Phone"
    assert updated_product.price == 800.0
    db.close()

# тестирование удаления продукта
def test_delete_product():
    # создаем продукт
    create_response = client.post("/products/", json={"name": "To Delete", "price": 100.0, "category": "Test"})
    product_id = create_response.json()["id"]
    
    # удаляем продукт
    response = client.delete(f"/products/{product_id}")
    assert response.status_code == 200
    assert response.json() == {"message": "Product deleted successfully"}
    
    # проверяем что продукт удален из базы
    db = SessionLocal()
    deleted_product = db.query(Product).filter(Product.id == product_id).first()
    assert deleted_product is None
    db.close()

# тестирование попытки получить несуществующий продукт
def test_product_not_found():
    response = client.get("/products/99999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}

# тестирование попытки обновить несуществующий продукт
def test_update_nonexistent_product():
    response = client.put("/products/99999", json={"name": "Test", "price": 100.0, "category": "Test"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}

# тестирование попытки удалить несуществующий продукт
def test_delete_nonexistent_product():
    response = client.delete("/products/99999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}

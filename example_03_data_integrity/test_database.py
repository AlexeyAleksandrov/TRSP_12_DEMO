from fastapi.testclient import TestClient
from .main import app, SessionLocal, Item, Base, engine

client = TestClient(app)

# подготовка базы данных перед тестами
def setup_module(module):
    Base.metadata.create_all(bind=engine)

# очистка базы данных после тестов
def teardown_module(module):
    db = SessionLocal()
    db.query(Item).delete()
    db.commit()
    db.close()

# тестирование создания товара через api
def test_create_item():
    response = client.post("/items/", json={"name": "Test Item", "description": "Test Description"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Item"
    assert data["description"] == "Test Description"
    assert "id" in data

# тестирование получения товара по идентификатору
def test_read_item():
    # создаем товар напрямую через базу данных
    db = SessionLocal()
    test_item = Item(name="Direct Item", description="Direct Description")
    db.add(test_item)
    db.commit()
    db.refresh(test_item)
    item_id = test_item.id
    db.close()
    
    # проверяем получение через api
    response = client.get(f"/items/{item_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["name"] == "Direct Item"

# тестирование обновления товара
def test_update_item():
    # создаем товар для обновления
    db = SessionLocal()
    test_item = Item(name="Old Name", description="Old Description")
    db.add(test_item)
    db.commit()
    db.refresh(test_item)
    item_id = test_item.id
    db.close()
    
    # обновляем товар через api
    response = client.put(f"/items/{item_id}", json={"name": "New Name", "description": "New Description"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Name"
    assert data["description"] == "New Description"
    
    # проверяем что изменения сохранились в базе
    db = SessionLocal()
    updated_item = db.query(Item).filter(Item.id == item_id).first()
    assert updated_item.name == "New Name"
    db.close()

# тестирование удаления товара
def test_delete_item():
    # создаем товар для удаления
    db = SessionLocal()
    test_item = Item(name="To Delete", description="Will be deleted")
    db.add(test_item)
    db.commit()
    db.refresh(test_item)
    item_id = test_item.id
    db.close()
    
    # удаляем через api
    response = client.delete(f"/items/{item_id}")
    assert response.status_code == 200
    assert response.json() == {"message": "Item deleted successfully"}
    
    # проверяем что товар действительно удален из базы
    db = SessionLocal()
    deleted_item = db.query(Item).filter(Item.id == item_id).first()
    assert deleted_item is None
    db.close()

# тестирование попытки получить несуществующий товар
def test_item_not_found():
    response = client.get("/items/99999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}

# тестирование получения списка всех товаров
def test_list_items():
    # очищаем базу и создаем несколько товаров
    db = SessionLocal()
    db.query(Item).delete()
    db.commit()
    
    items_data = [
        {"name": "Item 1", "description": "Description 1"},
        {"name": "Item 2", "description": "Description 2"},
        {"name": "Item 3", "description": "Description 3"}
    ]
    
    for item_data in items_data:
        item = Item(**item_data)
        db.add(item)
    db.commit()
    db.close()
    
    # получаем список через api
    response = client.get("/items/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3

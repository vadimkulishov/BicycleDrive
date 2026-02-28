
CREATE TABLE IF NOT EXISTS shop_userrole (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'client'
);

CREATE TABLE IF NOT EXISTS shop_category (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS shop_producer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL UNIQUE,
    contact_info TEXT,
    is_active BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS shop_supplier (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL UNIQUE,
    contact_info TEXT,
    is_active BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS shop_unitofmeasure (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) NOT NULL,
    abbreviation VARCHAR(10) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS shop_pickuppoint (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    work_hours VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS shop_product (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    category_id INTEGER NOT NULL,
    producer_id INTEGER NOT NULL,
    supplier_id INTEGER NOT NULL,
    unit_of_measure_id INTEGER NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    discount_percent DECIMAL(5, 2) NOT NULL DEFAULT 0,
    quantity_in_stock INTEGER NOT NULL DEFAULT 0,
    image VARCHAR(255),
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    FOREIGN KEY (category_id) REFERENCES shop_category(id),
    FOREIGN KEY (producer_id) REFERENCES shop_producer(id),
    FOREIGN KEY (supplier_id) REFERENCES shop_supplier(id),
    FOREIGN KEY (unit_of_measure_id) REFERENCES shop_unitofmeasure(id)
);

CREATE TABLE IF NOT EXISTS shop_orderstatus (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status VARCHAR(20) NOT NULL UNIQUE,
    description VARCHAR(255),
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS shop_order (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    status_id INTEGER NOT NULL,
    pickup_point_id INTEGER NOT NULL,
    order_number VARCHAR(50),
    total_amount DECIMAL(12, 2),
    final_cost DECIMAL(12, 2),
    order_date DATETIME NOT NULL,
    created_at DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES auth_user(id),
    FOREIGN KEY (status_id) REFERENCES shop_orderstatus(id),
    FOREIGN KEY (pickup_point_id) REFERENCES shop_pickuppoint(id)
);

CREATE TABLE IF NOT EXISTS shop_orderitem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES shop_order(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES shop_product(id)
);

CREATE TABLE IF NOT EXISTS shop_cart (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    created_at DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES auth_user(id) ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS shop_cartitem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cart_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (cart_id) REFERENCES shop_cart(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES shop_product(id)
);

CREATE INDEX idx_product_category ON shop_product(category_id);
CREATE INDEX idx_product_producer ON shop_product(producer_id);
CREATE INDEX idx_product_supplier ON shop_product(supplier_id);
CREATE INDEX idx_product_active ON shop_product(is_active);
CREATE INDEX idx_order_user ON shop_order(user_id);
CREATE INDEX idx_order_status ON shop_order(status_id);
CREATE INDEX idx_orderitem_order ON shop_orderitem(order_id);
CREATE INDEX idx_orderitem_product ON shop_orderitem(product_id);
CREATE INDEX idx_cartitem_cart ON shop_cartitem(cart_id);
CREATE INDEX idx_cartitem_product ON shop_cartitem(product_id);

INSERT OR IGNORE INTO shop_orderstatus (status, description, name) VALUES
('pending', 'Ожидание обработки', 'Новый заказ'),
('processing', 'В обработке', 'Обработка'),
('ready', 'Готово к отправке', 'Готово'),
('shipped', 'Отправлено', 'Отправлено'),
('delivered', 'Доставлено', 'Доставлено'),
('cancelled', 'Отменено', 'Отменено');

INSERT OR IGNORE INTO shop_unitofmeasure (name, abbreviation) VALUES
('штука', 'шт'),
('комплект', 'комп'),
('упаковка', 'уп');

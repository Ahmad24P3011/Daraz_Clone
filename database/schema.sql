-- =====================================================================
-- Daraz Clone — full database schema + seed data
--
-- Setup: mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS daraz_clone;"
-- Then:  mysql -u root -p daraz_clone < database/schema.sql
--
-- WARNING: running this file DROPS and recreates every table,
-- so any existing data in these tables will be lost.
-- =====================================================================

SET NAMES utf8mb4;

-- Drop tables in reverse dependency order so foreign keys don't block us.
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS recently_viewed;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS coupons;
DROP TABLE IF EXISTS wishlist;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. users — customers and admins
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(50)  NOT NULL,
    email       VARCHAR(120) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,            -- bcrypt hash, never plain text
    role        ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 2. categories
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    id    INT AUTO_INCREMENT PRIMARY KEY,
    name  VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 3. products
-- ---------------------------------------------------------------------
CREATE TABLE products (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(200)  NOT NULL,
    description     TEXT,
    price           DECIMAL(10,2) NOT NULL,
    discount_price  DECIMAL(10,2) NULL,           -- NULL means "not on sale"
    image           VARCHAR(255),
    stock           INT NOT NULL DEFAULT 0,
    category_id     INT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(id)
        ON DELETE SET NULL,                       -- keep product if category is removed
    CONSTRAINT chk_products_price CHECK (price >= 0),
    CONSTRAINT chk_products_stock CHECK (stock >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 4. cart_items — one row per product in a user's cart
-- ---------------------------------------------------------------------
CREATE TABLE cart_items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    product_id  INT NOT NULL,
    quantity    INT NOT NULL DEFAULT 1,
    CONSTRAINT fk_cart_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_cart_product
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT uq_cart_user_product UNIQUE (user_id, product_id),
    CONSTRAINT chk_cart_quantity CHECK (quantity > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 5. wishlist
-- ---------------------------------------------------------------------
CREATE TABLE wishlist (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    product_id  INT NOT NULL,
    CONSTRAINT fk_wishlist_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_wishlist_product
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT uq_wishlist_user_product UNIQUE (user_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 9. coupons (created before orders because orders reference it)
-- ---------------------------------------------------------------------
CREATE TABLE coupons (
    id                   INT AUTO_INCREMENT PRIMARY KEY,
    code                 VARCHAR(50) NOT NULL UNIQUE,
    discount_percentage  TINYINT NOT NULL,
    expiry_date          DATE NOT NULL,
    is_active            BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chk_coupon_percentage CHECK (discount_percentage BETWEEN 1 AND 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 6. orders
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    user_id           INT NOT NULL,
    total_amount      DECIMAL(10,2) NOT NULL,
    delivery_address  TEXT NOT NULL,
    status            ENUM('Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled')
                      NOT NULL DEFAULT 'Pending',
    coupon_id         INT NULL,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_orders_coupon
        FOREIGN KEY (coupon_id) REFERENCES coupons(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 7. order_items — price is copied at purchase time so later price
--    changes don't rewrite order history
-- ---------------------------------------------------------------------
CREATE TABLE order_items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    order_id    INT NOT NULL,
    product_id  INT NOT NULL,
    quantity    INT NOT NULL,
    price       DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT chk_order_items_quantity CHECK (quantity > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 8. reviews — one review per user per product
-- ---------------------------------------------------------------------
CREATE TABLE reviews (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    product_id  INT NOT NULL,
    rating      TINYINT NOT NULL,
    comment     TEXT,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reviews_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_product
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT uq_reviews_user_product UNIQUE (user_id, product_id),
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 10. recently_viewed — one row per user/product, viewed_at refreshed
-- ---------------------------------------------------------------------
CREATE TABLE recently_viewed (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    product_id  INT NOT NULL,
    viewed_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_recent_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_recent_product
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT uq_recent_user_product UNIQUE (user_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================================
-- SEED DATA
-- =====================================================================

-- 6 categories (ids 1–6 in this order)
INSERT INTO categories (name) VALUES
    ('Electronics'),
    ('Fashion'),
    ('Home'),
    ('Beauty'),
    ('Sports'),
    ('Groceries');

-- 12 products, 2 per category. Prices in PKR.
-- discount_price NULL = no discount. Product 4 is out of stock (stock = 0).
INSERT INTO products (name, description, price, discount_price, image, stock, category_id) VALUES
    ('Wireless Bluetooth Earbuds',
     'True wireless earbuds with noise isolation, 24-hour battery life with charging case, and touch controls.',
     4999.00, 3999.00, '/static/images/product1.jpg', 45, 1),
    ('Android Smartphone 128GB',
     '6.5-inch display, 128GB storage, 6GB RAM, 50MP triple camera and 5000mAh battery.',
     49999.00, NULL, '/static/images/product2.jpg', 12, 1),

    ('Men''s Cotton Kurta',
     'Comfortable lawn cotton kurta, ideal for summer and casual wear. Available in white.',
     2499.00, 1899.00, '/static/images/product3.jpg', 60, 2),
    ('Women''s Embroidered Lawn Suit',
     'Three-piece unstitched embroidered lawn suit with chiffon dupatta.',
     6500.00, NULL, '/static/images/product4.jpg', 0, 2),

    ('Non-Stick Cookware Set (5 pcs)',
     'Durable non-stick frying pan, saucepan and wok set with heat-resistant handles.',
     8999.00, 7499.00, '/static/images/product5.jpg', 20, 3),
    ('Cotton Bedsheet Set — King Size',
     'Soft 100% cotton king-size bedsheet with two matching pillow covers.',
     3200.00, NULL, '/static/images/product6.jpg', 35, 3),

    ('Vitamin C Face Serum 30ml',
     'Brightening serum with Vitamin C and hyaluronic acid for daily skincare.',
     1500.00, 1199.00, '/static/images/product7.jpg', 80, 4),
    ('Matte Lipstick Set (4 shades)',
     'Long-lasting, smudge-proof matte lipsticks in four everyday shades.',
     1800.00, NULL, '/static/images/product8.jpg', 50, 4),

    ('Professional Cricket Bat',
     'English willow cricket bat with full cane handle, suitable for hard-ball matches.',
     12500.00, 10999.00, '/static/images/product9.jpg', 8, 5),
    ('Yoga Mat 6mm Anti-Slip',
     'Lightweight 6mm yoga and exercise mat with anti-slip texture and carry strap.',
     2200.00, NULL, '/static/images/product10.jpg', 100, 5),

    ('Basmati Rice 5kg',
     'Premium aged long-grain basmati rice, perfect for biryani and pulao.',
     2400.00, 2150.00, '/static/images/product11.jpg', 70, 6),
    ('Pure Desi Ghee 1kg',
     'Traditional pure desi ghee made from cow milk, rich aroma and taste.',
     3100.00, NULL, '/static/images/product12.jpg', 25, 6);

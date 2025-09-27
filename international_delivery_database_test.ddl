CREATE TABLE IF NOT EXISTS delivery_type (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modified_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_delivery_type_name (name)
);

CREATE TABLE IF NOT EXISTS delivery (
    id VARCHAR(36) PRIMARY KEY DEFAULT (UUID()),
    name VARCHAR(255) NOT NULL,
    weight DECIMAL(10, 2) NOT NULL,
    delivery_type INT,
    FOREIGN KEY (delivery_type) REFERENCES delivery_type(id),
    content_cost DECIMAL(10, 2) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    shipping_cost DECIMAL(10, 2),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modified_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_delivery_user_id (user_id),
    INDEX idx_delivery_delivery_type (delivery_type),
    INDEX idx_delivery_created_at (created_at),
    INDEX idx_delivery_shipping_cost (shipping_cost),
    INDEX idx_delivery_user_created (user_id, created_at),
    INDEX idx_delivery_user_type (user_id, delivery_type),
    INDEX idx_delivery_user_shipping (user_id, shipping_cost)
);

INSERT INTO delivery_type (name) VALUES ('clothes'), ('electronics'), ('misc');
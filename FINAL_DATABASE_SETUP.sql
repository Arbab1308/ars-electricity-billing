-- =====================================================================
-- ARS ELECTRICITY BILLING SYSTEM - FINAL DATABASE SETUP
-- =====================================================================
-- This is the ONLY database file you need to run
-- It contains everything: schema, data, fixes, and test setup
-- =====================================================================

-- Create database if it doesn't exist
CREATE DATABASE IF NOT EXISTS electricity_billing_db;
USE electricity_billing_db;

-- Set proper SQL mode and character set
SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
SET AUTOCOMMIT = 0;
START TRANSACTION;
SET time_zone = "+00:00";

-- Set character set
ALTER DATABASE electricity_billing_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- =====================================================================
-- 1. DROP EXISTING TABLES (Clean Start)
-- =====================================================================
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS alerts;
DROP TABLE IF EXISTS meter_readings;
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS user;
DROP TABLE IF EXISTS dept;
SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================================
-- 2. CREATE DEPARTMENT TABLE
-- =====================================================================
CREATE TABLE dept (
    dept_no INT PRIMARY KEY,
    deptname VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert departments
INSERT INTO dept (dept_no, deptname) VALUES
(6969, 'ADMIN'),
(145759, 'BILL GENERATION'),
(145761, 'BILL DELIVERY'),
(15675813, 'CUSTOMER SERVICE'),
(987654, 'TECHNICAL SUPPORT'),
(123456, 'ACCOUNTS'),
(555666, 'FIELD OPERATIONS');

-- =====================================================================
-- 3. CREATE USER TABLE (Operators/Staff)
-- =====================================================================
CREATE TABLE user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    branch VARCHAR(100) NOT NULL,
    dept_no INT NOT NULL,
    useradmin_id VARCHAR(150) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (dept_no) REFERENCES dept(dept_no),
    INDEX idx_useradmin_id (useradmin_id),
    INDEX idx_dept_no (dept_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert system users
INSERT INTO user (username, password, branch, dept_no, useradmin_id) VALUES
('Admin', '0192023a7bbd73250516f069df18b500', 'ADMIN', 6969, '1234'),
('Bill Generator', '5d41402abc4b2a76b9719d911017c592', 'BILL GENERATION', 145759, '21bi#BILL GENERATION'),
('Bill Delivery', '5d41402abc4b2a76b9719d911017c592', 'BILL DELIVERY', 145761, '31de#BILL DELIVERY'),
('Customer Service', '5d41402abc4b2a76b9719d911017c592', 'CUSTOMER SERVICE', 15675813, '41su#CUSTOMER SERVICE'),
('Tech Support', '5d41402abc4b2a76b9719d911017c592', 'TECHNICAL SUPPORT', 987654, '51te#TECHNICAL SUPPORT');

-- =====================================================================
-- 4. CREATE CUSTOMER TABLE (Enhanced)
-- =====================================================================
CREATE TABLE customer (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meterno BIGINT NOT NULL,
    consumerno BIGINT NOT NULL,
    consumername VARCHAR(255) NOT NULL,
    load_con VARCHAR(50) DEFAULT '5',
    unit_consumed DECIMAL(10,2) DEFAULT 0,
    previous_reading DECIMAL(10,2) DEFAULT 0,
    current_reading DECIMAL(10,2) DEFAULT 0,
    reading_date DATE,
    month VARCHAR(20) NOT NULL,
    year INT NOT NULL,
    email VARCHAR(255),
    mobileno VARCHAR(20),
    address TEXT,
    amountgen DECIMAL(10,2) DEFAULT 0,
    green_points INT DEFAULT 0,
    payment_status ENUM('Pending', 'Paid', 'Overdue', 'Partial') DEFAULT 'Pending',
    connection_status ENUM('Active', 'Disconnected', 'Suspended') DEFAULT 'Active',
    tariff_category ENUM('Domestic', 'Commercial', 'Industrial', 'Agricultural') DEFAULT 'Domestic',
    sanctioned_load DECIMAL(8,2) DEFAULT 5.0,
    security_deposit DECIMAL(10,2) DEFAULT 2000.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_consumerno (consumerno),
    INDEX idx_meterno (meterno),
    INDEX idx_month_year (month, year),
    INDEX idx_payment_status (payment_status),
    INDEX idx_tariff_category (tariff_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================================
-- 5. CREATE METER READINGS TABLE
-- =====================================================================
CREATE TABLE meter_readings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    consumerno BIGINT NOT NULL,
    meterno BIGINT,
    previous_reading DECIMAL(10,2) DEFAULT 0,
    current_reading DECIMAL(10,2) NOT NULL,
    units_consumed DECIMAL(10,2) AS (current_reading - previous_reading) STORED,
    reading_date DATE NOT NULL,
    reading_time TIME DEFAULT (CURRENT_TIME),
    month VARCHAR(20) NOT NULL,
    year INT NOT NULL,
    image_filename VARCHAR(500),
    extracted_reading TEXT,
    ocr_confidence INT DEFAULT 0,
    extraction_method ENUM('Manual', 'OpenCV', 'GoogleVision', 'Fallback', 'Manual_Verified') DEFAULT 'Manual',
    status ENUM('Pending', 'Confirmed', 'Rejected', 'Billed') DEFAULT 'Pending',
    operator_id VARCHAR(150),
    notes TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMP NULL,
    INDEX idx_consumerno_date (consumerno, reading_date),
    INDEX idx_status (status),
    INDEX idx_month_year (month, year),
    INDEX idx_extraction_method (extraction_method)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================================
-- 6. CREATE ALERTS TABLE
-- =====================================================================
CREATE TABLE alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    consumerno BIGINT NOT NULL,
    alert_type ENUM('High Usage', 'Payment Due', 'System', 'Maintenance', 'Disconnection') NOT NULL,
    priority ENUM('Low', 'Medium', 'High', 'Critical') DEFAULT 'Medium',
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP NULL,
    expires_at TIMESTAMP NULL,
    INDEX idx_consumerno (consumerno),
    INDEX idx_alert_type (alert_type),
    INDEX idx_is_read (is_read),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================================
-- 7. INSERT COMPREHENSIVE TEST DATA
-- =====================================================================

-- Main Test Customer (800100200) - 6 months history with varying consumption
INSERT INTO customer (meterno, consumerno, consumername, load_con, unit_consumed, previous_reading, current_reading, reading_date, month, year, email, mobileno, address, amountgen, green_points, payment_status, tariff_category, sanctioned_load, security_deposit) VALUES 
-- February 2025 (oldest)
(55502, 800100200, 'Ravi Kumar', '5', 120, 12000.00, 12120.00, '2025-02-15', 'February', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 685.00, 15, 'Paid', 'Domestic', 5.0, 2000.00),
-- March 2025
(55502, 800100200, 'Ravi Kumar', '5', 140, 12120.00, 12260.00, '2025-03-15', 'March', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 785.00, 20, 'Paid', 'Domestic', 5.0, 2000.00),
-- April 2025
(55502, 800100200, 'Ravi Kumar', '5', 100, 12260.00, 12360.00, '2025-04-15', 'April', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 585.00, 25, 'Paid', 'Domestic', 5.0, 2000.00),
-- May 2025
(55502, 800100200, 'Ravi Kumar', '5', 180, 12360.00, 12540.00, '2025-05-15', 'May', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 985.00, 30, 'Paid', 'Domestic', 5.0, 2000.00),
-- June 2025
(55502, 800100200, 'Ravi Kumar', '5', 160, 12540.00, 12700.00, '2025-06-15', 'June', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 885.00, 35, 'Paid', 'Domestic', 5.0, 2000.00),
-- July 2025 (current - unpaid for testing)
(55502, 800100200, 'Ravi Kumar', '5', 150, 12700.00, 12850.00, '2025-07-15', 'July', 2025, 'ravi.kumar@email.com', '9876543210', '123 Main Street, Delhi', 0, 40, 'Pending', 'Domestic', 5.0, 2000.00);

-- High Usage Test Customer (800100300) - Commercial tariff
INSERT INTO customer (meterno, consumerno, consumername, load_con, unit_consumed, previous_reading, current_reading, reading_date, month, year, email, mobileno, address, amountgen, green_points, payment_status, tariff_category, sanctioned_load, security_deposit) VALUES 
-- February 2025
(55503, 800100300, 'Priya Sharma', '10', 320, 14500.00, 14820.00, '2025-02-15', 'February', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 2150.00, 0, 'Paid', 'Commercial', 10.0, 5000.00),
-- March 2025
(55503, 800100300, 'Priya Sharma', '10', 350, 14820.00, 15170.00, '2025-03-15', 'March', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 2350.00, 0, 'Paid', 'Commercial', 10.0, 5000.00),
-- April 2025
(55503, 800100300, 'Priya Sharma', '10', 280, 15170.00, 15450.00, '2025-04-15', 'April', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 1950.00, 5, 'Paid', 'Commercial', 10.0, 5000.00),
-- May 2025
(55503, 800100300, 'Priya Sharma', '10', 400, 15450.00, 15850.00, '2025-05-15', 'May', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 2650.00, 5, 'Paid', 'Commercial', 10.0, 5000.00),
-- June 2025
(55503, 800100300, 'Priya Sharma', '10', 380, 15850.00, 16230.00, '2025-06-15', 'June', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 2550.00, 5, 'Paid', 'Commercial', 10.0, 5000.00),
-- July 2025 (current - unpaid for testing)
(55503, 800100300, 'Priya Sharma', '10', 370, 16230.00, 16600.00, '2025-07-15', 'July', 2025, 'priya.sharma@email.com', '9876543211', '456 Business Street, Mumbai', 0, 5, 'Pending', 'Commercial', 10.0, 5000.00);

-- Low Usage Test Customer (800100400) - Domestic tariff
INSERT INTO customer (meterno, consumerno, consumername, load_con, unit_consumed, previous_reading, current_reading, reading_date, month, year, email, mobileno, address, amountgen, green_points, payment_status, tariff_category, sanctioned_load, security_deposit) VALUES 
-- February 2025
(55504, 800100400, 'MISS SNEHA', '3', 45, 8200.00, 8245.00, '2025-02-15', 'February', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 320.00, 10, 'Paid', 'Domestic', 3.0, 1500.00),
-- March 2025
(55504, 800100400, 'MISS SNEHA', '3', 55, 8245.00, 8300.00, '2025-03-15', 'March', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 390.00, 15, 'Paid', 'Domestic', 3.0, 1500.00),
-- April 2025
(55504, 800100400, 'MISS SNEHA', '3', 35, 8300.00, 8335.00, '2025-04-15', 'April', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 280.00, 20, 'Paid', 'Domestic', 3.0, 1500.00),
-- May 2025
(55504, 800100400, 'MISS SNEHA', '3', 65, 8335.00, 8400.00, '2025-05-15', 'May', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 420.00, 25, 'Paid', 'Domestic', 3.0, 1500.00),
-- June 2025
(55504, 800100400, 'MISS SNEHA', '3', 40, 8400.00, 8440.00, '2025-06-15', 'June', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 310.00, 30, 'Paid', 'Domestic', 3.0, 1500.00),
-- July 2025 (current - unpaid for testing)
(55504, 800100400, 'MISS SNEHA', '3', 50, 8440.00, 8490.00, '2025-07-15', 'July', 2025, 'sneha.miss@email.com', '9876543212', '789 Residential Colony, Bangalore', 0, 35, 'Pending', 'Domestic', 3.0, 1500.00);

-- Additional Test Customers (Current month only for variety)
INSERT INTO customer (meterno, consumerno, consumername, load_con, unit_consumed, previous_reading, current_reading, reading_date, month, year, email, mobileno, address, amountgen, green_points, payment_status, tariff_category, sanctioned_load, security_deposit) VALUES 
(55505, 800100500, 'Rajesh Kumar', '5', 280, 9800.00, 10080.00, '2025-07-15', 'July', 2025, 'rajesh.kumar@email.com', '9876543213', '321 Park Avenue, Chennai', 0, 25, 'Pending', 'Domestic', 5.0, 2000.00),
(55506, 800100600, 'Amit Singh Commercial', '15', 450, 18500.00, 18950.00, '2025-07-15', 'July', 2025, 'amit.singh@business.com', '9876543214', '654 Industrial Area, Pune', 0, 0, 'Pending', 'Commercial', 15.0, 10000.00),
(55507, 800100700, 'Sunita Devi', '4', 85, 7200.00, 7285.00, '2025-07-15', 'July', 2025, 'sunita.devi@email.com', '9876543215', '987 Village Road, Jaipur', 0, 40, 'Pending', 'Domestic', 4.0, 1800.00),
(55508, 800100800, 'Industrial Corp', '50', 1200, 25000.00, 26200.00, '2025-07-15', 'July', 2025, 'contact@industrial.com', '9876543216', '147 Factory Complex, Hyderabad', 0, 0, 'Pending', 'Industrial', 50.0, 25000.00),
(55509, 800100900, 'Farm House', '8', 180, 6500.00, 6680.00, '2025-07-15', 'July', 2025, 'farmer@agriculture.com', '9876543217', '258 Rural Area, Nashik', 0, 15, 'Pending', 'Agricultural', 8.0, 3000.00),
(55510, 800101000, 'Tech Solutions', '20', 520, 22000.00, 22520.00, '2025-07-15', 'July', 2025, 'admin@techsolutions.com', '9876543218', '369 IT Park, Bangalore', 0, 0, 'Pending', 'Commercial', 20.0, 15000.00);

-- =====================================================================
-- 8. INSERT BASELINE METER READINGS
-- =====================================================================
INSERT INTO meter_readings (consumerno, meterno, previous_reading, current_reading, reading_date, month, year, extraction_method, status, notes) VALUES
(800100200, 55502, 12700.00, 12850.00, '2025-07-15', 'July', 2025, 'Manual', 'Confirmed', 'Test baseline reading'),
(800100300, 55503, 16230.00, 16600.00, '2025-07-15', 'July', 2025, 'Manual', 'Confirmed', 'Test baseline reading'),
(800100400, 55504, 8440.00, 8490.00, '2025-07-15', 'July', 2025, 'Manual', 'Confirmed', 'Test baseline reading');

-- =====================================================================
-- 9. CREATE STORED PROCEDURES FOR BILL CALCULATION
-- =====================================================================
DELIMITER //

CREATE PROCEDURE CalculateCustomerBill(
    IN p_consumerno BIGINT,
    IN p_units DECIMAL(10,2)
)
BEGIN
    DECLARE v_tariff VARCHAR(20) DEFAULT 'Domestic';
    DECLARE v_amount DECIMAL(10,2) DEFAULT 0;
    
    -- Get customer tariff category
    SELECT tariff_category INTO v_tariff 
    FROM customer 
    WHERE consumerno = p_consumerno 
    ORDER BY id DESC LIMIT 1;
    
    -- Calculate bill based on tariff category
    CASE v_tariff
        WHEN 'Domestic' THEN
            CASE 
                WHEN p_units <= 50 THEN SET v_amount = p_units * 4.89 + 100 + 10 + 60;
                WHEN p_units <= 150 THEN SET v_amount = (50 * 4.89) + ((p_units - 50) * 5.40) + 100 + 10 + 60;
                WHEN p_units <= 250 THEN SET v_amount = (50 * 4.89) + (100 * 5.40) + ((p_units - 150) * 6.41) + 100 + 10 + 60;
                ELSE SET v_amount = (50 * 4.89) + (100 * 5.40) + (100 * 6.41) + ((p_units - 250) * 7.16) + 100 + 10 + 60;
            END CASE;
        WHEN 'Commercial' THEN
            CASE 
                WHEN p_units <= 100 THEN SET v_amount = p_units * 6.50 + 200 + 10 + 60;
                ELSE SET v_amount = (100 * 6.50) + ((p_units - 100) * 7.80) + 200 + 10 + 60;
            END CASE;
        WHEN 'Industrial' THEN SET v_amount = p_units * 8.50 + 500 + 10 + 60;
        WHEN 'Agricultural' THEN SET v_amount = p_units * 3.50 + 50 + 10 + 60;
        ELSE SET v_amount = 0;
    END CASE;
    
    SELECT ROUND(v_amount, 2) as calculated_amount;
END//

DELIMITER ;

-- =====================================================================
-- 10. CREATE VIEWS FOR REPORTING
-- =====================================================================

-- Customer Summary View
CREATE VIEW customer_summary AS
SELECT 
    c.consumerno,
    c.consumername,
    c.tariff_category,
    c.connection_status,
    c.current_reading,
    c.unit_consumed,
    c.amountgen,
    c.payment_status,
    c.month,
    c.year,
    c.green_points,
    CASE 
        WHEN c.payment_status = 'Pending' AND c.amountgen > 0 THEN 'Payment Due'
        WHEN c.payment_status = 'Pending' AND c.amountgen = 0 THEN 'Bill Not Generated'
        ELSE 'Up to Date'
    END as account_status
FROM customer c
WHERE c.id IN (
    SELECT MAX(id) FROM customer GROUP BY consumerno
);

-- Monthly Consumption View
CREATE VIEW monthly_consumption AS
SELECT 
    month,
    year,
    tariff_category,
    COUNT(*) as customer_count,
    SUM(unit_consumed) as total_units,
    AVG(unit_consumed) as avg_units,
    SUM(amountgen) as total_revenue
FROM customer
GROUP BY month, year, tariff_category
ORDER BY year DESC, 
         STR_TO_DATE(CONCAT('01 ', month, ' ', year), '%d %M %Y') DESC;

-- =====================================================================
-- 11. CREATE INDEXES FOR PERFORMANCE
-- =====================================================================
CREATE INDEX idx_customer_consumerno_month_year ON customer(consumerno, month, year);
CREATE INDEX idx_customer_payment_status_amount ON customer(payment_status, amountgen);
CREATE INDEX idx_meter_readings_consumerno_date ON meter_readings(consumerno, reading_date);
CREATE INDEX idx_alerts_consumerno_read ON alerts(consumerno, is_read);

-- =====================================================================
-- 12. FINAL DATA VERIFICATION AND SUMMARY
-- =====================================================================

-- Show summary of created data
SELECT 'SETUP COMPLETE - DATABASE SUMMARY' as status;

SELECT 
    'Departments' as table_name,
    COUNT(*) as record_count
FROM dept
UNION ALL
SELECT 
    'Users/Operators' as table_name,
    COUNT(*) as record_count
FROM user
UNION ALL
SELECT 
    'Customers' as table_name,
    COUNT(*) as record_count
FROM customer
UNION ALL
SELECT 
    'Meter Readings' as table_name,
    COUNT(*) as record_count
FROM meter_readings
UNION ALL
SELECT 
    'Alerts' as table_name,
    COUNT(*) as record_count
FROM alerts;

-- Show test customer summary
SELECT 
    'TEST CUSTOMERS READY' as status,
    consumerno,
    consumername,
    tariff_category,
    COUNT(*) as months_of_data,
    SUM(CASE WHEN amountgen = 0 THEN 1 ELSE 0 END) as unpaid_bills
FROM customer 
WHERE consumerno IN ('800100200', '800100300', '800100400')
GROUP BY consumerno, consumername, tariff_category
ORDER BY consumerno;

-- Commit all changes
COMMIT;

-- =====================================================================
-- SETUP COMPLETE!
-- =====================================================================
-- 
-- LOGIN CREDENTIALS:
-- 
-- ADMIN:
-- Department: 6969
-- User ID: 1234
-- Password: admin123
-- 
-- BILL GENERATION:
-- Department: 145759
-- User ID: 21bi#BILL GENERATION
-- Password: hello
-- 
-- CUSTOMER (Main Test):
-- Consumer No: 800100200
-- Meter No: 55502
-- 
-- CUSTOMER (High Usage):
-- Consumer No: 800100300
-- Meter No: 55503
-- 
-- CUSTOMER (Low Usage):
-- Consumer No: 800100400
-- Meter No: 55504
-- 
-- =====================================================================
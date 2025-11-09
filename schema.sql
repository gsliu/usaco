-- USACO USA Student Progress Tracking Database Schema
-- Track USA students' progression from Gold to Platinum and to Finalist

CREATE DATABASE IF NOT EXISTS usaco_promotions;
USE usaco_promotions;

-- Drop old tables if they exist
DROP TABLE IF EXISTS finalists;
DROP TABLE IF EXISTS gold_to_platinum;
DROP TABLE IF EXISTS usa_students;

-- USA students basic information table
CREATE TABLE IF NOT EXISTS usa_students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    
    -- Basic information
    name VARCHAR(255) NOT NULL COMMENT 'Student name',
    graduation_year INT NOT NULL COMMENT 'Graduation year',
    school_name VARCHAR(255) COMMENT 'School name',
    state VARCHAR(50) COMMENT 'State',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_name (name),
    INDEX idx_graduation_year (graduation_year),
    INDEX idx_school (school_name),
    
    -- Unique constraint: name + graduation year
    UNIQUE KEY uk_name_year (name, graduation_year)
    
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='USA USACO students basic information table';

-- Gold to Platinum promotion records table
CREATE TABLE IF NOT EXISTS gold_to_platinum (
    id INT AUTO_INCREMENT PRIMARY KEY,
    
    student_id INT NOT NULL COMMENT 'Student ID',
    year INT NOT NULL COMMENT 'Year (2023, 2024, 2025, etc.)',
    month VARCHAR(20) NOT NULL COMMENT 'Month (Jan, Feb, Open, Dec)',
    score INT NOT NULL COMMENT 'Promotion score',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign key
    FOREIGN KEY (student_id) REFERENCES usa_students(id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_student_id (student_id),
    INDEX idx_year (year),
    INDEX idx_year_month (year, month),
    
    -- Unique constraint: one student can only have one promotion record per year per month
    UNIQUE KEY uk_student_year_month (student_id, year, month)
    
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Gold to Platinum promotion records table';

-- Finalist records table
CREATE TABLE IF NOT EXISTS finalists (
    id INT AUTO_INCREMENT PRIMARY KEY,
    
    student_id INT NOT NULL COMMENT 'Student ID',
    year INT NOT NULL COMMENT 'Year (2023, 2024, 2025, etc.)',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign key
    FOREIGN KEY (student_id) REFERENCES usa_students(id) ON DELETE CASCADE,
    
    -- Indexes
    INDEX idx_student_id (student_id),
    INDEX idx_year (year),
    
    -- Unique constraint: one student can only have one Finalist record per year
    UNIQUE KEY uk_student_year (student_id, year)
    
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='Finalist records table';

-- View: Display all promotion records (with student information)
CREATE OR REPLACE VIEW v_promotions AS
SELECT 
    s.name,
    s.graduation_year,
    s.school_name,
    s.state,
    gp.year,
    gp.month,
    gp.score
FROM usa_students s
JOIN gold_to_platinum gp ON s.id = gp.student_id
ORDER BY gp.year, gp.month, s.name;

-- View: Display all Finalists (with student information)
CREATE OR REPLACE VIEW v_finalists AS
SELECT 
    s.name,
    s.graduation_year,
    s.school_name,
    s.state,
    f.year AS finalist_year
FROM usa_students s
JOIN finalists f ON s.id = f.student_id
ORDER BY f.year, s.graduation_year, s.name;

-- View: Display promotion statistics
CREATE OR REPLACE VIEW v_promotion_stats AS
SELECT 
    gp.year,
    gp.month,
    COUNT(*) as promotion_count,
    AVG(gp.score) as avg_score,
    MIN(gp.score) as min_score,
    MAX(gp.score) as max_score
FROM gold_to_platinum gp
GROUP BY gp.year, gp.month
ORDER BY gp.year, 
    CASE gp.month 
        WHEN 'Jan' THEN 1 
        WHEN 'Feb' THEN 2 
        WHEN 'Open' THEN 3 
        WHEN 'Dec' THEN 4 
    END;

-- Həftə 3: Ulduz Sxemi (Star Schema) DDL — Domen: onlayn_kurs
-- Tələbə ID: 2026201239

CREATE TABLE IF NOT EXISTS dim_date (
    date_key    INTEGER PRIMARY KEY,
    full_date   DATE NOT NULL UNIQUE,
    year        INTEGER NOT NULL,
    quarter     INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month       INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name  VARCHAR NOT NULL,
    day         INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7)
);

CREATE TABLE IF NOT EXISTS dim_branch (
    branch_sk   INTEGER PRIMARY KEY,
    branch_name VARCHAR NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_course (
    course_sk   INTEGER PRIMARY KEY,
    item_id     INTEGER NOT NULL UNIQUE,
    title       VARCHAR NOT NULL,
    category    VARCHAR NOT NULL CHECK (category IN ('A', 'B', 'C', 'D')),
    price       DECIMAL(10, 2) NOT NULL CHECK (price > 0)
);

CREATE TABLE IF NOT EXISTS dim_student (
    student_sk  INTEGER PRIMARY KEY,
    person_id   INTEGER NOT NULL,
    name        VARCHAR NOT NULL,
    branch      VARCHAR NOT NULL,
    plan        VARCHAR NOT NULL CHECK (plan IN ('standart', 'premium')),
    valid_from  DATE NOT NULL,
    valid_to    DATE NOT NULL,
    is_current  BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_registrations (
    event_id     INTEGER PRIMARY KEY,
    student_sk   INTEGER NOT NULL REFERENCES dim_student(student_sk),
    course_sk    INTEGER NOT NULL REFERENCES dim_course(course_sk),
    branch_sk    INTEGER NOT NULL REFERENCES dim_branch(branch_sk),
    date_key     INTEGER NOT NULL REFERENCES dim_date(date_key),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   DECIMAL(10, 2) NOT NULL CHECK (unit_price > 0),
    total_amount DECIMAL(12, 2) NOT NULL CHECK (total_amount > 0)
);

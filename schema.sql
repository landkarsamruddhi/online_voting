-- Run this in MySQL *after* creating the database `online_voting_db`
-- Example:
--   CREATE DATABASE online_voting_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- SQLAlchemy will create tables automatically on first run.
-- This file is included in case you want to inspect or initialize manually.
-- If you use this file, also disable `db.create_all()` in app.py.

-- CREATE TABLE IF NOT EXISTS users (
--   id INT PRIMARY KEY AUTO_INCREMENT,
--   name VARCHAR(100) NOT NULL,
--   email VARCHAR(120) NOT NULL UNIQUE,
--   password_hash VARCHAR(255) NOT NULL,
--   otp VARCHAR(10),
--   is_verified BOOLEAN DEFAULT FALSE,
--   has_voted BOOLEAN DEFAULT FALSE,
--   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
-- );

-- CREATE TABLE IF NOT EXISTS candidates (
--   id INT PRIMARY KEY AUTO_INCREMENT,
--   name VARCHAR(100) NOT NULL,
--   party VARCHAR(100) DEFAULT NULL,
--   vote_count INT DEFAULT 0
-- );

-- CREATE TABLE IF NOT EXISTS votes (
--   id INT PRIMARY KEY AUTO_INCREMENT,
--   user_id INT NOT NULL,
--   candidate_id INT NOT NULL,
--   vote_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
--   FOREIGN KEY (user_id) REFERENCES users(id),
--   FOREIGN KEY (candidate_id) REFERENCES candidates(id)
-- );


-- USERS TABLE
CREATE TABLE IF NOT EXISTS users (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(120) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  otp VARCHAR(10),
  is_verified BOOLEAN DEFAULT FALSE,
  has_voted BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- CANDIDATES TABLE
CREATE TABLE IF NOT EXISTS candidates (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  party VARCHAR(100) DEFAULT NULL,
  vote_count INT DEFAULT 0
);

-- VOTES TABLE
CREATE TABLE IF NOT EXISTS votes (
  id INT PRIMARY KEY AUTO_INCREMENT,
  user_id INT NOT NULL,
  candidate_id INT NOT NULL,
  vote_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (candidate_id) REFERENCES candidates(id),
  UNIQUE KEY unique_vote_per_user (user_id, candidate_id)
);

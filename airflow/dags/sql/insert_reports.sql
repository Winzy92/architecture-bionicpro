INSERT INTO user_reports (user_id, user_name, email, total_usage, avg_usage, last_activity) VALUES
(1, 'User One', 'user1@example.com', 120, 30.5, parseDateTimeBestEffort('2024-01-01 10:00:00')),
(2, 'User Two', 'user2@example.com', 200, 50.2, parseDateTimeBestEffort('2024-01-01 11:00:00'));
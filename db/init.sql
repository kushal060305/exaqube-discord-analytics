CREATE ROLE analytics_reader LOGIN PASSWORD 'analytics_reader';
GRANT CONNECT ON DATABASE exaqube TO analytics_reader;
GRANT USAGE ON SCHEMA public TO analytics_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analytics_reader;

-- DB-F51: runtime logins and databases for the local development environment.
-- Run once by setup.sh against a freshly initialized cluster as the bootstrap
-- superuser over the local socket. Passwords arrive from the environment and
-- are never written to this file.
--
-- Isolation contract:
--   * Each runtime login connects only to its own database and has no
--     superuser, CREATEDB, CREATEROLE, replication or BYPASSRLS authority.
--   * The bootstrap superuser owns every database and schema and is the
--     migration/admin authority; runtime logins get no DDL rights.
--   * Tables created later by the migration authority in the public schema
--     grant the owning runtime login row read/write only.
--   * PUBLIC gets no CONNECT or TEMP on the delivered databases.

\set ON_ERROR_STOP 1
\getenv lore_library_dev_pw F51_PW_LORE_LIBRARY_DEV
\getenv lore_library_test_pw F51_PW_LORE_LIBRARY_TEST
\getenv ai_compose_kit_dev_pw F51_PW_AI_COMPOSE_KIT_DEV
\getenv ai_compose_kit_test_pw F51_PW_AI_COMPOSE_KIT_TEST

BEGIN;

CREATE ROLE lore_library_dev LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
	NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5 PASSWORD :'lore_library_dev_pw';
CREATE ROLE lore_library_test LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
	NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5 PASSWORD :'lore_library_test_pw';
CREATE ROLE ai_compose_kit_dev LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
	NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5 PASSWORD :'ai_compose_kit_dev_pw';
CREATE ROLE ai_compose_kit_test LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
	NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5 PASSWORD :'ai_compose_kit_test_pw';

COMMIT;

-- The maintenance database and template1 would otherwise still accept any
-- login over PUBLIC's default CONNECT.
REVOKE ALL ON DATABASE postgres FROM PUBLIC;
REVOKE ALL ON DATABASE template1 FROM PUBLIC;

CREATE DATABASE lore_library_dev OWNER postgres ENCODING 'UTF8'
	TEMPLATE template0 LC_COLLATE 'C.UTF-8' LC_CTYPE 'C.UTF-8';
CREATE DATABASE lore_library_test OWNER postgres ENCODING 'UTF8'
	TEMPLATE template0 LC_COLLATE 'C.UTF-8' LC_CTYPE 'C.UTF-8';
CREATE DATABASE ai_compose_kit_dev OWNER postgres ENCODING 'UTF8'
	TEMPLATE template0 LC_COLLATE 'C.UTF-8' LC_CTYPE 'C.UTF-8';
CREATE DATABASE ai_compose_kit_test OWNER postgres ENCODING 'UTF8'
	TEMPLATE template0 LC_COLLATE 'C.UTF-8' LC_CTYPE 'C.UTF-8';

\connect lore_library_dev
REVOKE ALL ON DATABASE lore_library_dev FROM PUBLIC;
GRANT CONNECT ON DATABASE lore_library_dev TO lore_library_dev;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO lore_library_dev;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO lore_library_dev;
ALTER ROLE lore_library_dev SET search_path = public;

\connect lore_library_test
REVOKE ALL ON DATABASE lore_library_test FROM PUBLIC;
GRANT CONNECT ON DATABASE lore_library_test TO lore_library_test;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO lore_library_test;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO lore_library_test;
ALTER ROLE lore_library_test SET search_path = public;

\connect ai_compose_kit_dev
REVOKE ALL ON DATABASE ai_compose_kit_dev FROM PUBLIC;
GRANT CONNECT ON DATABASE ai_compose_kit_dev TO ai_compose_kit_dev;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO ai_compose_kit_dev;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ai_compose_kit_dev;
ALTER ROLE ai_compose_kit_dev SET search_path = public;

\connect ai_compose_kit_test
REVOKE ALL ON DATABASE ai_compose_kit_test FROM PUBLIC;
GRANT CONNECT ON DATABASE ai_compose_kit_test TO ai_compose_kit_test;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO ai_compose_kit_test;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ai_compose_kit_test;
ALTER ROLE ai_compose_kit_test SET search_path = public;

-- ==========================================================
-- PFMS reference SQL: finance.account
-- Generated with pg_dump --schema-only after migration 53422a095225.
-- For reading only; Alembic migrations are the source of truth.
-- ==========================================================

--
-- PostgreSQL database dump
--

\restrict FfTX0NXaBk7s7t6NN6zOmCta6xORzBS9X0cm1z0Y8RfQBmOHLRgpzJo8eeStGRK

-- Dumped from database version 18.6
-- Dumped by pg_dump version 18.6

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: account; Type: TABLE; Schema: finance; Owner: -
--

CREATE TABLE finance.account (
    account_id bigint NOT NULL,
    account_name character varying(18) NOT NULL,
    account_type finance.account_type_enum NOT NULL,
    is_primary boolean NOT NULL,
    is_salary_account boolean NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    CONSTRAINT ck_account_primary_equals_salary CHECK ((is_primary = is_salary_account)),
    CONSTRAINT ck_account_salary_account_active CHECK (((NOT is_salary_account) OR is_active))
);


--
-- Name: account_account_id_seq; Type: SEQUENCE; Schema: finance; Owner: -
--

ALTER TABLE finance.account ALTER COLUMN account_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME finance.account_account_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: account pk_account; Type: CONSTRAINT; Schema: finance; Owner: -
--

ALTER TABLE ONLY finance.account
    ADD CONSTRAINT pk_account PRIMARY KEY (account_id);


--
-- Name: account uq_account_account_name; Type: CONSTRAINT; Schema: finance; Owner: -
--

ALTER TABLE ONLY finance.account
    ADD CONSTRAINT uq_account_account_name UNIQUE (account_name);


--
-- Name: ux_account_one_salary_holder; Type: INDEX; Schema: finance; Owner: -
--

CREATE UNIQUE INDEX ux_account_one_salary_holder ON finance.account USING btree (is_salary_account) WHERE (is_salary_account = true);


--
-- Name: TABLE account; Type: ACL; Schema: finance; Owner: -
--

GRANT SELECT,INSERT,UPDATE ON TABLE finance.account TO pf_user;


--
-- Name: SEQUENCE account_account_id_seq; Type: ACL; Schema: finance; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE finance.account_account_id_seq TO pf_user;


--
-- PostgreSQL database dump complete
--

\unrestrict FfTX0NXaBk7s7t6NN6zOmCta6xORzBS9X0cm1z0Y8RfQBmOHLRgpzJo8eeStGRK


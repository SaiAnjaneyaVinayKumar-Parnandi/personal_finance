GRANT SELECT,INSERT ON TABLE finance.budget TO pf_user;
REVOKE UPDATE ON TABLE finance.budget FROM pf_user;
GRANT SELECT,USAGE ON SEQUENCE finance.budget_budget_id_seq TO pf_user;

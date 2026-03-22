CLICKHOUSE_CONFIG = {
    "host": "clickhouse-server",
    "port": 8123,
    "database": "reports",
    "user": "report_user",
    "password": "report_password"
}

KEYCLOAK_CONFIG = {
    "server_url": "http://localhost:8080/",
    "realm_name": "reports-realm",
    "client_id": "reports-frontend",
    "client_secret_key": "",
}
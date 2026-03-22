from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import io
import csv
import os
import requests
from jwt import PyJWKClient, decode
import clickhouse_connect
from config import CLICKHOUSE_CONFIG

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "reports-realm")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "reports-frontend")

def get_report_db_connection():
    client = clickhouse_connect.get_client(
        host=CLICKHOUSE_CONFIG['host'],
        port=CLICKHOUSE_CONFIG['port'],
        username=CLICKHOUSE_CONFIG['user'],
        password=CLICKHOUSE_CONFIG['password'],
        database=CLICKHOUSE_CONFIG['database']
    )
    return client

# --- Проверка пользователя через JWT ---
def get_current_user(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid auth header")

    token = authorization[len("Bearer "):]

    try:
        jwks_url = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"
        jwks_client = PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(token).key

        payload = decode(
            token,
            signing_key,
            algorithms=["RS256"],
            options={"verify_aud": False}
        )

        if payload.get("azp") != KEYCLOAK_CLIENT_ID:
            raise HTTPException(status_code=401, detail="Invalid client")

        username = payload.get("preferred_username")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")

        return username

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=401, detail=f"JWT error: {str(e)}")

# --- Эндпоинт CSV отчёта ---
@app.get("/reports")
def download_report(current_user: str = Depends(get_current_user)):
    client = get_report_db_connection()

    query = f"""
        SELECT user_id, user_name, email, total_usage, avg_usage, last_activity
        FROM user_reports
        WHERE email = '{current_user}@example.com'
        LIMIT 1
    """
    result = client.query(query)
    rows = result.result_rows
    client.close()

    if not rows:
        raise HTTPException(status_code=404, detail="Report not found")

    row = rows[0]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["user_id", "user_name", "email", "total_usage", "avg_usage", "last_activity"])
    writer.writerow([row[0], row[1], row[2], row[3], row[4], row[5]])  # ClickHouse возвращает datetime как строку
    output.seek(0)

    filename = f"report_{current_user}.csv"
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
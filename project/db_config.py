"""اتصال موحد بـ Azure SQL — بيقرا من environment variables بدل hardcode."""
import os


def get_connection_string() -> str:
    driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={os.environ['DB_SERVER']}",
        f"DATABASE={os.environ['DB_NAME']}",
        f"UID={os.environ['DB_USER']}",
        f"PWD={os.environ['DB_PASSWORD']}",
        "Encrypt=yes",
        "TrustServerCertificate=yes",
        "Connection Timeout=60",
    ]
    auth = os.getenv("DB_AUTH")  # مثال: ActiveDirectoryServicePrincipal
    if auth:
        parts.append(f"Authentication={auth}")
    return ";".join(parts) + ";"

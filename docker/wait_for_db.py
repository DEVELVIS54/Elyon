"""Attend que PostgreSQL accepte les connexions avant de lancer Django."""
import os
import sys
import time

import psycopg

for _ in range(60):
    try:
        psycopg.connect(
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ.get("POSTGRES_USER", "postgres"),
            password=os.environ.get("POSTGRES_PASSWORD", ""),
            host=os.environ.get("POSTGRES_HOST", "db"),
            port=os.environ.get("POSTGRES_PORT", "5432"),
            connect_timeout=3,
        ).close()
        print("PostgreSQL prêt.")
        sys.exit(0)
    except psycopg.OperationalError:
        time.sleep(1)

sys.exit("PostgreSQL injoignable après 60 s.")

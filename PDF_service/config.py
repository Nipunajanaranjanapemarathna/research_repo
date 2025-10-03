import os

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'root'),
    'database': os.getenv('DB_NAME', 'pdf_recommendation_db')
}

EMBEDDING_MODEL = 'all-MiniLM-L6-v2'
CORS_ORIGINS = ["http://localhost:3000"]
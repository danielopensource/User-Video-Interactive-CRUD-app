# User Video Interaction System (KuaiRand Dataset)

A simple CRUD web application built with **Python**, **Streamlit**, and **Python DB-API** (`sqlite3` and `pymysql`) supporting both **SQLite** and **MySQL**.

## Files

- `app.py` — Streamlit web interface (Database selector and Create, Read, Update, Delete views)
- `db.py` — DB-API database helper functions with parameterized SQL queries and transaction management (`commit` / `rollback`)
- `kuairand.db` — SQLite database file (`video_interactions` table)
- `requirements.txt` — Python dependencies

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## MySQL Configuration (Optional)

By default, MySQL connects using `localhost`, user `labuser`, password `labpass123`, and database `kuairand_db`.
You can override these with environment variables (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`) or Streamlit secrets (`.streamlit/secrets.toml` under `[mysql]`).

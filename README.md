# INST427 Project

This is my INST427 project at UMD. It's a Streamlit app that pulls from the Wide World Importers database in PostgreSQL, using the `sales` and `application` schemas.

## Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate with `.venv\Scripts\activate` instead.

2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Restore `database_backup.sql` into your PostgreSQL instance.

4. Create `.streamlit/secrets.toml` and add your database connection string. This file isn't in the repo, so you'll need to make it yourself.

## Run it

```bash
streamlit run app/main.py
```
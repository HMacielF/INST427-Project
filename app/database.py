"""PostgreSQL connection and safe query helper."""
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text


@st.cache_resource
def get_engine():
    return create_engine(st.secrets["postgres"]["url"])


@st.cache_data(ttl=600)
def run_query(sql, params=None):
    """Run a query with bound parameters. Cached per SQL text and parameter values."""
    with get_engine().connect() as connection:
        return pd.read_sql(text(sql), connection, params=params)

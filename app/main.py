import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text

@st.cache_resource
def get_engine():
    return create_engine(st.secrets["postgres"]["url"])

engine = get_engine()

SQL = text("""
    ENTER QUERY HERE
""")

@st.cache_data(ttl=600)
def load_data():
    with engine.connect() as conn:
        return pd.read_sql(SQL, conn)

df = load_data()

st.header("TITLE")
if not df.empty:
    st.dataframe(df)
else:
    st.info("No results.")
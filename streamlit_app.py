
import streamlit as st
import pandas as pd
import requests
from urllib.parse import quote
from cryptography.hazmat.primitives import serialization

st.title("Smoothies App")

# Snowflake authentication using RSA key pair
encrypted_key = st.secrets["snowflake_auth"]["private_key_pem"]
passphrase = st.secrets["snowflake_auth"]["private_key_passphrase"]

private_key = serialization.load_pem_private_key(
    encrypted_key.encode("utf-8"),
    password=passphrase.encode("utf-8")
)

private_key_der = private_key.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)

# Connect to Snowflake
conn = st.connection(
    "snowflake",
    private_key=private_key_der,
    authenticator="SNOWFLAKE_JWT"
)

session = conn.session()

# Customer name
name_on_order = st.text_input("Name on smoothie:")

# Fetch fruit options from Snowflake
my_dataframe = session.table(
    "SMOOTHIES.PUBLIC.FRUIT_OPTIONS"
).select("FRUIT_NAME", "SEARCH_ON")

pd_df = my_dataframe.to_pandas()

# Select ingredients
ingredients = st.multiselect(
    "Choose up to 5 ingredients:",
    pd_df["FRUIT_NAME"].tolist(),
    max_selections=5
)

if ingredients:
    ingredients_string = ""

    for fruit_chosen in ingredients:
        ingredients_string += fruit_chosen

        # Get API search name
        search_on = pd_df.loc[
            pd_df["FRUIT_NAME"] == fruit_chosen,
            "SEARCH_ON"
        ].iloc[0]

        st.write(
            "The search value for",
            fruit_chosen,
            "is",
            search_on
        )

        # Call SmoothieFroot API
        fruit_url = (
            "https://my.smoothiefroot.com/api/fruit/"
            + quote(search_on.lower(), safe="")
        )

        try:
            response = requests.get(fruit_url, timeout=15)
            response.raise_for_status()

            fruit_data = response.json()

            sf_df = pd.DataFrame.from_dict(
                fruit_data["nutrition"],
                orient="index",
                columns=["Amount"]
            )

            st.write("Nutrition information for", fruit_chosen)
            st.dataframe(sf_df)

        except (
            requests.RequestException,
            ValueError,
            KeyError
        ) as e:
            st.warning(
                f"Could not retrieve nutrition data for "
                f"{fruit_chosen}: {e}"
            )

    # Prepare order
    safe_name = name_on_order.replace("'", "''")
    safe_ingredients = ingredients_string.replace("'", "''")

    my_insert_stmt = f"""
        INSERT INTO SMOOTHIES.PUBLIC.ORDERS
        (INGREDIENTS, NAME_ON_ORDER)
        VALUES ('{safe_ingredients}', '{safe_name}')
    """

    st.write("Your ingredients string:", ingredients_string)

    # Submit order
    if st.button("Submit Order"):
        if not name_on_order.strip():
            st.warning("Please enter your name.")
        else:
            session.sql(my_insert_stmt).collect()
            st.success(
                name_on_order + ", your Smoothie is ordered!",
                icon="✅"
            )

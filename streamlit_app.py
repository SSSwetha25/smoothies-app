
import streamlit as st
import pandas as pd
import requests
from urllib.parse import quote

st.title("Smoothies App")

name_on_order = st.text_input("Name on smoothie:")

# Connect to Snowflake from outside Snowflake
conn = st.connection("snowflake")
session = conn.session()

# Fetch fruit names and their API search names
my_dataframe = session.table("SMOOTHIES.PUBLIC.FRUIT_OPTIONS").select(
    "FRUIT_NAME",
    "SEARCH_ON"
)

pd_df = my_dataframe.to_pandas()

ingredients = st.multiselect(
    "Choose up to 5 ingredients:",
    pd_df["FRUIT_NAME"].tolist(),
    max_selections=5
)

if ingredients:

    ingredients_string = ""

    for fruit_chosen in ingredients:
        ingredients_string += fruit_chosen

        # Find the API search name for the selected fruit
        search_on = pd_df.loc[
            pd_df["FRUIT_NAME"] == fruit_chosen,
            "SEARCH_ON"
        ].iloc[0]

        st.write("The search value for", fruit_chosen, "is", search_on)

        # Call the SmoothieFroot API
        fruit_url = (
            "https://my.smoothiefroot.com/api/fruit/"
            + quote(search_on.lower(), safe="")
        )

        try:
            smoothiefroot_response = requests.get(
                fruit_url,
                timeout=15
            )
            smoothiefroot_response.raise_for_status()

            fruit_data = smoothiefroot_response.json()

            # Convert nutrition JSON into a dataframe
            sf_df = pd.DataFrame.from_dict(
                fruit_data["nutrition"],
                orient="index",
                columns=["Amount"]
            )

            st.write("Nutrition information for", fruit_chosen)
            st.dataframe(sf_df)

        except (requests.RequestException, ValueError, KeyError) as e:
            st.warning(
                f"Could not retrieve nutrition data for {fruit_chosen}: {e}"
            )

    my_insert_stmt = """INSERT INTO SMOOTHIES.PUBLIC.ORDERS
        (INGREDIENTS, NAME_ON_ORDER)
        VALUES ('""" + ingredients_string + """','""" + name_on_order + """')"""

    st.write("Your ingredients string:", ingredients_string)
    st.write(my_insert_stmt)

    if st.button("Submit Order"):
        session.sql(my_insert_stmt).collect()
        st.success(name_on_order + ", your Smoothie is ordered!", icon="✅")

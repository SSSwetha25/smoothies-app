
import streamlit as st
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import col

st.title("Smoothies App")

name_on_order = st.text_input("Name on smoothie:")

session = get_active_session()

my_dataframe = session.table("smoothies.public.fruit_options").select(
    col("FRUIT_NAME")
)

ingredients_list = my_dataframe.collect()

ingredients = st.multiselect(
    "Choose up to 5 ingredients:",
    [row["FRUIT_NAME"] for row in ingredients_list],
    max_selections=5
)

if ingredients:
    ingredients_string = ""

    for fruit_chosen in ingredients:
        ingredients_string += fruit_chosen

    my_insert_stmt = """ INSERT INTO smoothies.public.orders(ingredients, name_on_order)
                    VALUES ('""" + ingredients_string + """','""" + name_on_order + """')"""

    st.write("Your ingredients string:", ingredients_string)
    st.write(my_insert_stmt)

    if st.button('Submit Order'):
        session.sql(my_insert_stmt).collect()
        st.success(name_on_order + ', your Smoothie is ordered!', icon="✅")

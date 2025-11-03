import streamlit as st 
import pandas as pd 
import plotly.express as px
import json
import os

st.set_page_config(page_title="Simple Finance App", page_icon="👌", layout="wide")

category_file = "categories.json"

if "categories" not in st.session_state:
    st.session_state.categories = {
        "Uncategorised": []
    }

if os.path.exists(category_file):
    with open(category_file, "r") as f:
        st.session_state.categories = json.load(f) 

def save_categories():
    with open ("categories.json", "w") as f:
        json.dump(st.session_state.categories, f)

def categorise_transactions(df):
    df["Category"] = "Uncategorised"

    for category, keywords in st.session_state.categories.items():
        if category == "Uncategorised" or not keywords:
            continue 

        lowered_keywords = [keyword.lower().strip() for keyword in keywords]
        
        for idx, row in df.iterrows():
            trans_desc = row["Transaction Description"].lower().strip()
            if trans_desc in lowered_keywords:
                df.at[idx, "Category"] = category
    return df

def load_transactions(file):
    try:
        df = pd.read_csv(file)
        df.columns = [col.strip() for col in df.columns]
        df["Debit Amount"] = df["Debit Amount"].astype(str).str.replace(",", "").astype(float)
        #st.write(df)
        return categorise_transactions(df) 
    except Exception as e:
        st.error(f"WEE WOO: {str(e)}")
        return None 

def add_keyword_to_category (category, keyword):
    keyword = keyword.strip()
    if keyword and keyword not in st.session_state.categories[category]:
        st.session_state.categories[category].append(keyword)
        save_categories()
        return True
    
    return False
    
def main():
    st.title("Jake's fiannce planner")

    uploaded_file = st.file_uploader("upload your transaction CSV file", type=["csv"])

    if uploaded_file is not None:
        df = load_transactions(uploaded_file)

        if df is not None:
            debit_df = df[df["Debit Amount"].notna()].copy()
            credit_df = df[df["Credit Amount"].notna()].copy()

            st.session_state.debits_df = debit_df.copy()

            tab1,tab2 = st.tabs(["Expenses (DEBIT)", "Incoming (CREDIT)"]) 
            
            with tab1:
                new_category = st.text_input("New category name")
                add_button = st.button("Add category")
                
                if add_button and new_category:
                    if new_category not in st.session_state.categories:
                        st.session_state.categories[new_category] = [] 
                        save_categories()
                        st.rerun()
                    
                st.subheader("Your Expenses")
                edited_df = st.data_editor(
                    st.session_state.debits_df[["Transaction Date","Transaction Description", "Transaction Type", "Debit Amount", "Category"]],    
                    column_config={
                        "Debit Amount": st.column_config.NumberColumn("Debit Amount", format="%.2f GBP"),
                        "Category": st.column_config.SelectboxColumn(
                            "Category", 
                            options=list(st.session_state.categories.keys())
                        )
                    },
                    hide_index=True,
                    use_container_width=True,
                    key= "catagory_editor"        
                )
                
                save_button = st.button("Apply  Changes", type="primary")
                if save_button:
                    for idx, row in edited_df.iterrows():
                        new_category = row["Category"]
                        if row["Category"] == st.session_state.debits_df.at[idx, "Category"]:
                            continue

                        details = row["Transaction Description"]
                        st.session_state.debits_df.at[idx, "Category"] = new_category
                        add_keyword_to_category(new_category, details) 

                    
                st.subheader("Expense Summary")
                category_totals = st.session_state.debits_df.groupby("Category")["Debit Amount"].sum().reset_index()
                category_totals = category_totals.sort_values("Debit Amount", ascending=False)

                st.dataframe(
                    category_totals,
                    column_config={
                    "Debit Amount": st.column_config.NumberColumn("Debit Amount", format="%.2f GBP")

                    },
                    use_container_width=True,
                    hide_index=True 
                )

                fig = px.pie(
                    category_totals,
                    values="Debit Amount",
                    names="Category",
                    title="Expenses by Category"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    config={"displayModeBar": True, "responsive": True}
                )


            with tab2:
                st.write(credit_df)


main()
    
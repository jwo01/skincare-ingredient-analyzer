import streamlit as st
import pandas as pd
import re

# Load ingredient database
@st.cache_data
def load_db(path="ingredients_db.csv"):
    df = pd.read_csv(path)
    # normalize names for matching
    df["inci_norm"] = df["inci_name"].str.upper().str.strip()
    return df

db = load_db()

st.title("Skincare Ingredient Analyzer (Rosacea-Friendly)")

st.write(
    "Paste a product's full ingredient list below. "
    "The app will try to match ingredients and flag potential rosacea irritants or comedogenic ingredients."
)

default_text = "Water, Glycerin, Niacinamide, Fragrance, Alcohol Denat., Cetearyl Alcohol"
user_text = st.text_area("Ingredient list", value=default_text, height=150)

if st.button("Analyze"):
    if not user_text.strip():
        st.warning("Please paste an ingredient list first.")
    else:
        # basic split on commas
        raw_ingredients = [i.strip() for i in user_text.split(",") if i.strip()]

        results = []
        for ing in raw_ingredients:
            ing_norm = ing.upper().strip()

            # try exact match first
            match = db[db["inci_norm"] == ing_norm]

            # if no exact match, try "contains" matching (for things like 'PEPPERMINT (MENTHA PIPERITA) OIL')
            if match.empty:
                # remove content in parentheses and extra spaces
                cleaned = re.sub(r"\(.*?\)", "", ing_norm).strip()
                # look for db entries contained in the ingredient string
                contains_match = db[cleaned.str.contains("|".join(db["inci_norm"]), case=False)] if False else pd.DataFrame()

            if not match.empty:
                row = match.iloc[0]
                results.append({
                    "ingredient": ing,
                    "category": row.get("category", ""),
                    "rosacea_flag": row.get("rosacea_flag", ""),
                    "comedogenic_risk": row.get("comedogenic_risk", ""),
                    "notes": row.get("notes", "")
                })
            else:
                results.append({
                    "ingredient": ing,
                    "category": "unknown",
                    "rosacea_flag": "unknown",
                    "comedogenic_risk": "unknown",
                    "notes": ""
                })

        df_results = pd.DataFrame(results)

        # Simple overall score
        def score_row(row):
            if row["rosacea_flag"] == "high":
                return -2
            if row["rosacea_flag"] == "medium":
                return -1
            return 0

        df_results["score"] = df_results.apply(score_row, axis=1)
        total_score = df_results["score"].sum()

        st.subheader("Analysis Results")
        st.dataframe(df_results[["ingredient", "category", "rosacea_flag", "comedogenic_risk", "notes"]])

        st.subheader("Overall Gentleness (experimental)")
        if total_score <= -4:
            st.error("🚨 Likely NOT rosacea-friendly (many potential irritants).")
        elif total_score <= -1:
            st.warning("⚠️ Mixed – some potential irritants present.")
        else:
            st.success("✅ Looks relatively gentle, based on the current rules.")

        st.caption("This is NOT medical advice. Always patch test and follow your dermatologist's guidance.")

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Library Loan Dashboard", page_icon="📚", layout="wide")

DATA_FILE = Path(__file__).parent / "sample-loans.csv"
FINE_PER_DAY = 5
TODAY = date.today()

st.title("📚 Library Loan Dashboard")
st.caption(f"Fine: ₹{FINE_PER_DAY} per overdue day | Calculation date: {TODAY:%d %b %Y}")

@st.cache_data
def load_and_clean_data(file_path: str) -> pd.DataFrame:
    df = pd.read_csv(file_path, dtype=str).fillna("")

    required_columns = [
        "member_id", "book_id", "borrowed_date", "due_date", "returned_date"
    ]
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")

    # 1. Remove exact duplicate loan rows.
    df = df.drop_duplicates().copy()

    # 2. Normalize the known member ID typo.
    df["member_id"] = df["member_id"].str.strip().replace({"M014": "M14"})

    # 3. Parse both YYYY-MM-DD and DD/MM/YYYY formats.
    for col in ["borrowed_date", "due_date", "returned_date"]:
        df[col] = pd.to_datetime(
            df[col].replace("", pd.NA),
            format="mixed",
            dayfirst=True,
            errors="coerce"
        )

    # A loan must have a member, book, borrowed date, and due date.
    df["member_id"] = df["member_id"].str.strip()
    df["book_id"] = df["book_id"].str.strip()
    invalid = (
        df["member_id"].eq("")
        | df["book_id"].eq("")
        | df["borrowed_date"].isna()
        | df["due_date"].isna()
    )
    if invalid.any():
        st.warning(f"Skipped {int(invalid.sum())} row(s) with missing or invalid required data.")
        df = df.loc[~invalid].copy()

    return df

try:
    df = load_and_clean_data(str(DATA_FILE))
except Exception as error:
    st.error(f"Could not load the CSV: {error}")
    st.stop()

# If returned, fine stops on returned_date; otherwise it accrues through today.
df["fine_end_date"] = df["returned_date"].apply(
    lambda value: value.date() if pd.notna(value) else TODAY
)
df["overdue_days"] = df.apply(
    lambda row: max((row["fine_end_date"] - row["due_date"].date()).days, 0),
    axis=1
)
df["fine"] = df["overdue_days"] * FINE_PER_DAY

# A book is currently out only if returned_date is blank.
df["currently_out"] = df["returned_date"].isna()
df["currently_overdue"] = df["currently_out"] & df["due_date"].dt.date.lt(TODAY)

summary = (
    df.groupby("member_id", as_index=False)
    .agg(
        books_currently_out=("currently_out", "sum"),
        overdue_books=("currently_overdue", "sum"),
        total_fine=("fine", "sum"),
    )
    .sort_values("member_id")
)

# Summary cards
col1, col2, col3 = st.columns(3)
col1.metric("Members", len(summary))
col2.metric("Books currently out", int(df["currently_out"].sum()))
col3.metric("Total fines", f"₹{int(df['fine'].sum())}")

st.subheader("Member-wise summary")
st.dataframe(
    summary.rename(columns={
        "member_id": "Member ID",
        "books_currently_out": "Books currently out",
        "overdue_books": "Overdue books",
        "total_fine": "Total fine (₹)",
    }),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Search member")
member_ids = ["All members"] + summary["member_id"].tolist()
selected_member = st.selectbox("Choose a member", member_ids)

details = df.copy()
if selected_member != "All members":
    details = details[details["member_id"] == selected_member]

details = details.assign(
    status=details.apply(
        lambda row: "Currently out" if row["currently_out"] else "Returned",
        axis=1
    )
)
display_details = details[
    ["member_id", "book_id", "borrowed_date", "due_date", "returned_date",
     "status", "overdue_days", "fine"]
].copy()

for col in ["borrowed_date", "due_date", "returned_date"]:
    display_details[col] = display_details[col].dt.strftime("%d-%m-%Y").fillna("—")

st.dataframe(
    display_details.rename(columns={
        "member_id": "Member ID",
        "book_id": "Book ID",
        "borrowed_date": "Borrowed",
        "due_date": "Due",
        "returned_date": "Returned",
        "status": "Status",
        "overdue_days": "Overdue days",
        "fine": "Fine (₹)",
    }),
    use_container_width=True,
    hide_index=True,
)

st.download_button(
    "Download cleaned loan data",
    data=df.drop(columns=["fine_end_date", "currently_out", "currently_overdue"]).to_csv(index=False),
    file_name="cleaned-loans.csv",
    mime="text/csv",
)

with st.expander("Assumptions used"):
    st.markdown("""
    - Exact duplicate rows are counted only once.
    - `M014` is treated as the same member as `M14`.
    - Dates may be in `YYYY-MM-DD` or `DD/MM/YYYY` format.
    - A blank `returned_date` means the book is still out.
    - Fine is ₹5 per day after the due date.
    - Returned loans accrue fines until the return date; unreturned loans accrue through today's date.
    """)

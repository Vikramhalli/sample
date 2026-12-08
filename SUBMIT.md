# Library Loan Dashboard

## How to run
1. Install Python 3.10 or newer.
2. Run `python -m pip install -r requirements.txt`.
3. Run `streamlit run app.py`.
4. Open the local URL shown in the terminal.

## Assumptions I made
- Exact duplicate rows represent the same loan and are counted once.
- `M014` is a typo for `M14`.
- Dates use either `YYYY-MM-DD` or `DD/MM/YYYY`.
- A blank `returned_date` means the book is still out.
- Fine is ₹5 per day after the due date. Returned books accrue fine through the return date; unreturned books accrue through today's date.

## One thing the AI got wrong and how I caught it
Write one specific example from your own AI-assisted work. Verify it by testing the code or checking the data.

## One bug I hit and how I fixed it
Write the actual bug you encountered, its cause, and the fix.

## What I would do with more time
- Add validation for conflicting duplicate loans.
- Add filters and a downloadable member report.
- Add tests for date parsing and fine calculation.

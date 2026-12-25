# File formats

## inputs.json

Money in billions of dollars, shares in millions, rates and margins in percent. The example is a made-up company.

```json
{
  "company": "Example Corp",
  "price": 50.0,
  "price_date": "2026-12-22",
  "shares_m": 1000,
  "first_year": 2027,
  "first_year_left": 0.75,
  "last_sales": 20.0,
  "net_cash_items": [
    {"item": "Cash and debt securities", "amount": 8.0, "source": "10-Q p. 5"},
    {"item": "Debt", "amount": -5.0, "source": "10-Q p. 14"}
  ],
  "debt": 5.0,
  "cost_of_debt": 5.5,
  "risk_free": 5.0,
  "equity_premium": 5.0,
  "beta": 1.2,
  "tax": 21,
  "long_run_growth": 3.0,
  "return_on_new_investment": 15,
  "normal_year": 2028,
  "paths": {
    "bear": {"sales": [21, 21, 22, 23, 24], "margin": [18, 15, 15, 15, 15], "net_investment": [0.5, 0.3, 0.5, 0.6, 0.6], "multiple": 13},
    "base": {"sales": [22, 24, 26, 28, 30], "margin": [20, 20, 20, 20, 20], "net_investment": [0.9, 1.2, 1.4, 1.6, 1.8], "multiple": 17},
    "bull": {"sales": [23, 26, 30, 34, 38], "margin": [21, 22, 23, 24, 24], "net_investment": [1.1, 1.8, 2.4, 2.8, 3.0], "multiple": 21}
  },
  "tests": [
    {"label": "Biggest customer leaves in 2028", "path": "base", "sales": [22, 20, 21, 23, 25]},
    {"label": "Beta 0.8", "path": "base", "beta": 0.8}
  ]
}
```

- `first_year`: the fiscal year now running. `sales` and `margin` for it cover the whole year. `first_year_left` is the part of the year after the balance sheet date, so cash already on the balance sheet is not counted twice.
- `first_year_cash` (optional): cash still to come in the first year, when the company has guided it or the remaining quarters are unusual.
- `last_sales` (optional): sales of the last full fiscal year. Used only for a warning. Leave it out if the papers do not show it.
- `beta`: the published figure. The script uses 1/3 + 2/3 x beta.
- `net_cash_items`: plus for what the company owns, minus for what it owes. Put each item in once.
- `debt`: total debt again, used only to weigh the discount rate.
- `net_investment`: capital spending plus extra working capital, minus depreciation.
- `return_on_new_investment`: yearly after-tax profit on each new dollar invested, used after your last year. Near the discount rate for ordinary businesses, higher only with a reason.
- `multiple`: put on operating profit after tax, per share. Interest is left out because cash and debt are counted separately. For a company with little debt a normal P/E works. With a lot of debt use enterprise value divided by after-tax operating profit.
- After your last year, growth moves in a straight line to `long_run_growth` by year ten and the margin stays where you left it.
- `tests`: start from the named path and replace any of its fields, or `beta`, `tax`, `shares_m`, `net_cash_items`, `long_run_growth`, `return_on_new_investment`, `normal_year` or `first_year_cash`.

## quotes.json

```json
[{"quote": "exact words from the paper", "file": "path/to/10q.pdf", "supports": "deposits are owed back"}]
```

PDF, text and HTML files work. The page is printed for PDFs. For a text file, read the page number or section from the text.

## A business with booms and busts

In a fall, a path can look like this (made-up numbers): sales 100, 90, 60, 50, 55; margin 50, 42, 25, 18, 22; net_investment 12, 6, -6, -3, 3. Normal year: the fifth, the first one after the low.

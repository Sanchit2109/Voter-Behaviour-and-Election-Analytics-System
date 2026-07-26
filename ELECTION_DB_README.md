# election_voter_data.db

Real, publicly available Indian election results, sourced from the [datameet/india-election-data](https://github.com/datameet/india-election-data) repository (originally compiled from Election Commission of India statistical reports). Candidate-level, not individual voter registration records — that's the level of detail publicly released.

## Tables

### `lok_sabha_winners_1962_2019` (8,046 rows) — **newly added**
Winner-only Lok Sabha results, one row per constituency per election, 1962–2019. Uploaded by you (cleaned from raw CSV — stripped a stray header row, converted Indian-format numbers like `4,04,283` to integers, converted `%` strings to numeric).

| Column | Description |
|---|---|
| id | Row id |
| year | Election year |
| state | State (some entries carry historical labels e.g. "Andhra Pradesh [2014 Onwards]" — see note below) |
| constituency | Parliamentary constituency name |
| constituency_no | Constituency number |
| seat_type | GEN / SC / ST |
| winner_name | Winning candidate's name |
| party | Party name (full name, not abbreviation — differs from the 1951–2009 table which uses abbreviations like `INC`) |
| electors | Total registered electors |
| votes | Votes received by the winner |
| vote_share_pct | Derived: votes ÷ electors × 100 |
| turnout_pct | Constituency turnout % |
| margin | Winning margin (votes) |
| margin_pct | Winning margin as % |

### `lok_sabha_results` (74,930 rows)
Candidate-level national (Lok Sabha) election results, 1951–2009.

| Column | Description |
|---|---|
| id | Row id |
| year | Election year |
| state | State/old constituency-list name |
| constituency | Parliamentary constituency (PC) name |
| candidate_name | Candidate name |
| sex | M / F (often missing for older elections) |
| party | Party abbreviation (INC, BJP, IND, etc.) |
| age | Candidate age (often missing pre-1990s) |
| category | Seat reservation category (GEN/SC/ST), where recorded |
| votes | Votes received |
| electors | Total registered electors in that constituency |
| position | Rank by votes in that constituency (1 = winner) |
| is_winner | 1 if this candidate won the seat |

### `assembly_results` (398,702 rows)
Candidate-level state assembly election results.

| Column | Description |
|---|---|
| id | Row id |
| state | State name |
| year | Numeric election year |
| year_label | Original year label (a few states had two elections in one year, e.g. `feb2005`, `oct2005`) |
| ac_no | Assembly constituency number |
| constituency | Assembly constituency (AC) name |
| ac_type | Seat type (GEN/SC/ST) |
| candidate_name | Candidate name |
| sex | M / F |
| age | Candidate age |
| category | Category, where recorded |
| party | Party abbreviation |
| votes | Votes received |
| position | Rank by votes |
| is_winner | 1 if this candidate won the seat |

## Convenience views

- `party_seats_by_year` — seats won per party per year, from the 1962–2019 winners table
- `state_party_seats_by_year` — seats won per party per state per year, from the 1962–2019 winners table
- `lok_sabha_winners` — one row per constituency-year, winner only, with vote share % (from the 1951–2009 candidate-level table)
- `lok_sabha_party_seats` — seats won per party per year (from the 1951–2009 candidate-level table)
- `assembly_winners` — one row per constituency-year-state, winner only
- `assembly_party_seats` — seats won per party per year per state

## Example queries

```sql
-- Seats won by each party in the 2009 Lok Sabha election
SELECT * FROM lok_sabha_party_seats WHERE year = 2009 ORDER BY seats_won DESC;

-- Closest Lok Sabha contests (smallest winning margin) in a given year
SELECT constituency, candidate_name, party, votes
FROM lok_sabha_results
WHERE year = 2009 AND position <= 2
ORDER BY constituency, position;

-- Trend of a party's national seat count over time
SELECT year, seats_won FROM lok_sabha_party_seats WHERE party = 'BJP' ORDER BY year;

-- Voter turnout proxy: total votes / total electors per constituency-year
SELECT year, constituency, SUM(votes) AS total_votes, MAX(electors) AS electors,
       ROUND(100.0 * SUM(votes) / MAX(electors), 2) AS turnout_pct
FROM lok_sabha_results
GROUP BY year, constituency;
```

## Known limitations

- This is **election result data**, not individual voter rolls — India's electoral roll (with names/addresses of registered voters) is not publicly redistributable in bulk; only aggregate/candidate-level results are.
- Lok Sabha data covers 1951–2009 (not 2014/2019/2024). Let me know if you want me to add more recent years — I found a few sources with 2014–2024 results and can merge them in.
- `age`, `sex`, and `category` are frequently missing for early decades, since the ECI didn't record them consistently.
- State names/constituency boundaries changed over time (e.g. states split, seats delimited in 2008) — direct year-over-year comparisons by constituency name should account for this.

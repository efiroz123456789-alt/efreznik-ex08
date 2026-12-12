# Nobel laureates per million inhabitants

**Question:** Which 10 countries have the most Nobel laureates per million inhabitants?

**Method:** per million = laureates / (population / 1,000,000). The candidates are the top 25 countries by laureate count in the kg-b graph. 25th place is a three-way tie at 6 laureates, so all three are included, giving 27 countries.

## Top 10

| Rank | Country | Laureates (kg-b) | Population (kg-a) | Population date (kg-a) | Laureates per million |
|---:|---|---:|---:|---|---:|
| 1 | Sweden | 34 | 10,623,148 | 31 Oct 2026 | 3.20 |
| 2 | Switzerland | 27 | 9,175,991 | 30 Sep 2026 | 2.94 |
| 3 | Austria | 25 | 9,228,795 | 1 Oct 2026 | 2.71 |
| 4 | Norway | 14 | 5,646,598 | 30 Oct 2026 | 2.48 |
| 5 | Denmark | 14 | 6,047,010 | 1 Nov 2026 | 2.32 |
| 6 | United Kingdom | 143 | 69,487,000 | 30 Jun 2025 | 2.06 |
| 7 | Ireland | 11 | 5,525,600 | 1 Apr 2026 | 1.99 |
| 8 | Hungary | 16 | 9,488,428 | 1 Jan 2026 | 1.69 |
| 9 | Germany | 116 | 83,298,787 | 30 Jun 2026 | 1.39 |
| 10 | Israel | 14 | 10,310,300 | 31 Oct 2026 | 1.36 |

## All 27 candidates

| Rank | Country | Laureates (kg-b) | Population (kg-a) | Population date (kg-a) | Laureates per million |
|---:|---|---:|---:|---|---:|
| 1 | Sweden | 34 | 10,623,148 | 31 Oct 2026 | 3.20 |
| 2 | Switzerland | 27 | 9,175,991 | 30 Sep 2026 | 2.94 |
| 3 | Austria | 25 | 9,228,795 | 1 Oct 2026 | 2.71 |
| 4 | Norway | 14 | 5,646,598 | 30 Oct 2026 | 2.48 |
| 5 | Denmark | 14 | 6,047,010 | 1 Nov 2026 | 2.32 |
| 6 | United Kingdom | 143 | 69,487,000 | 30 Jun 2025 | 2.06 |
| 7 | Ireland | 11 | 5,525,600 | 1 Apr 2026 | 1.99 |
| 8 | Hungary | 16 | 9,488,428 | 1 Jan 2026 | 1.69 |
| 9 | Germany | 116 | 83,298,787 | 30 Jun 2026 | 1.39 |
| 10 | Israel | 14 | 10,310,300 | 31 Oct 2026 | 1.36 |
| 11 | United States | 426 | 341,784,857 | 1 Jul 2025 | 1.25 |
| 12 | Netherlands | 22 | 18,192,693 | 30 Sep 2026 | 1.21 |
| 13 | France | 78 | 69,081,996 | 1 Jan 2026 | 1.13 |
| 14 | Belgium | 12 | 11,956,868 | 1 Oct 2026 | 1.00 |
| 15 | Canada | 30 | 41,798,407 | 1 Jul 2026 | 0.72 |
| 16 | Belarus | 6 | 9,056,080 | 1 Jan 2026 | 0.66 |
| 17 | Czech Republic | 6 | 10,903,655 | 30 Jun 2026 | 0.55 |
| 18 | Australia | 15 | 27,921,150 | 31 Mar 2026 | 0.54 |
| 19 | Poland | 19 | 37,212,000 | 30 Sep 2026 | 0.51 |
| 20 | Italy | 21 | 58,946,570 | 31 Aug 2026 | 0.36 |
| 21 | Japan | 34 | 122,430,000 | 1 Nov 2026 | 0.28 |
| 22 | Ukraine | 7 | 28,500,000 | 1 Jul 2026 | 0.25 |
| 23 | Russia | 30 | 146,028,325 | 1 Jan 2025 | 0.21 |
| 24 | South Africa | 12 | 63,522,380 | 30 Jun 2026 | 0.19 |
| 25 | Spain | 8 | 49,935,642 | 1 Oct 2026 | 0.16 |
| 26 | Egypt | 6 | 108,613,296 | 1 Jan 2026 | 0.06 |
| 27 | India | 13 | 1,429,404,000 | 1 Jul 2026 | 0.01 |

## Where each number came from

- **Laureates:** kg-b session (coordinator). Taken from the Nobel graph in `kg-b/graphify-out/graph.json`. The counts come from its ByCountry sheet (`graphify-out/converted/nobel_622da880.md`), which was built from nobel.xlsx, scraped from Wikipedia's *List of Nobel laureates by country*. The command `graphify query "Top 25 countries by number of Nobel laureates" --budget 1500` returned only node names, with no counts, because of the token budget.
- **Population and population date:** kg-a session (countries graph). It answered over a cross-session message from the `population_date` attribute of the country nodes in its `graphify-out/graph.json`, citing lines in `countries_22812207.md` on its Population sheet. kg-b never read kg-a's files directly.
- **Laureates per million:** computed by the kg-b session.

## Missing data and caveats

- **Population:** none missing. kg-a found 27 of 27 countries, all under the same names.
- **Laureates:** Taiwan has a row in kg-b's ByCountry sheet but no count, so it has no laureate number and could not be ranked. With a count of 6 or more it would have been a candidate.
- Only the top 25 countries by laureate count were checked. Small countries with only a few laureates could still have a high per-million rate and are not in this table. For example, Saint Lucia has 2 laureates and a population of about 180,000, roughly 11 per million (population estimated, not from kg-a), and Faroe Islands, Iceland and Luxembourg could also qualify. Ask kg-a for populations of all laureate countries to settle this.
- The population dates differ between countries, from January 2025 to November 2026.
- Laureate counts follow Wikipedia's by-country list, so a laureate may be counted for more than one country.

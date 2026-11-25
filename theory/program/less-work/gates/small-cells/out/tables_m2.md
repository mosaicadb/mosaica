## T2. Time under the provisional model [model]: seed means, in units of one row read

Flat routing: best size and its time (order μ+ψσ with a spread per scored cell, or μ alone, whichever is less); routing-free: rows + e·cells of μ+ψσ at each size; prize = flat optimum / routing-free at that size; nested lazy = best-first parent opening (spreads charged too).

| dataset, queries | model (c, e) | recall | flat optimum: size, time, order | routing-free at 2,000 / 500 / 125 / 31 | prize at 125 / 62 / 31 | nested lazy best: size, time |
|---|---|---|---|---|---|---|
| yahoo item | parity (20.8, 0) | 0.9 | 2000, 22,816, mu | 13,271 / 5,088 / 2,254 / 794 | 10.1 / 15.5 / 28.7 | 500, 22,606 |
| yahoo item | parity (20.8, 0) | 0.95 | 1000, 35,269, mu | 24,898 / 11,093 / 5,004 / 1,624 | 7.0 / 11.8 / 21.7 | 500, 31,332 |
| yahoo item | parity (20.8, 0) | 0.99 | 1000, 90,655, mupsi | 92,993 / 44,258 / 25,389 / 5,645 | 3.6 / 6.5 / 16.1 | 250, 76,899 |
| yahoo item | parity (20.8, 20) | 0.9 | 2000, 22,968, mu | 13,401 / 5,283 / 2,600 / 1,293 | 8.8 / 11.8 / 17.8 | 500, 22,882 |
| yahoo item | parity (20.8, 20) | 0.95 | 1000, 35,677, mu | 25,147 / 11,534 / 5,807 / 2,714 | 6.1 / 9.0 / 13.1 | 500, 31,902 |
| yahoo item | parity (20.8, 20) | 0.99 | 1000, 91,915, mupsi | 93,937 / 46,084 / 29,569 / 9,645 | 3.1 / 4.9 / 9.5 | 250, 80,159 |
| yahoo item | stream (3.8, 0) | 0.9 | 500, 12,404, mu | 13,271 / 5,088 / 2,254 / 794 | 5.5 / 8.4 / 15.6 | 62, 7,386 |
| yahoo item | stream (3.8, 0) | 0.95 | 500, 20,153, mu | 24,898 / 11,093 / 5,004 / 1,624 | 4.0 / 6.8 / 12.4 | 125, 11,579 |
| yahoo item | stream (3.8, 0) | 0.99 | 250, 53,084, mupsi | 92,993 / 44,258 / 25,389 / 5,645 | 2.1 / 3.8 / 9.4 | 62, 33,505 |
| yahoo item | stream (3.8, 20) | 0.9 | 500, 12,671, mu | 13,401 / 5,283 / 2,600 / 1,293 | 4.9 / 6.5 / 9.8 | 125, 8,080 |
| yahoo item | stream (3.8, 20) | 0.95 | 500, 20,725, mu | 25,147 / 11,534 / 5,807 / 2,714 | 3.6 / 5.2 / 7.6 | 125, 12,639 |
| yahoo item | stream (3.8, 20) | 0.99 | 250, 55,724, mupsi | 93,937 / 46,084 / 29,569 / 9,645 | 1.9 / 3.0 / 5.8 | 62, 38,165 |

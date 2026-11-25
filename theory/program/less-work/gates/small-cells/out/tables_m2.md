## T2. Time under the provisional model [model], flat cells, leave-out keys (seed means; unit = one row read)

| dataset, queries | model (c, e) | recall | flat optimum: size, time (order) | routing-free μ+ψσ at 2,000 / 500 / 125 / 31 | prize at 125 / 62 / 31 |
|---|---|---|---|---|---|
| laion image | parity (27.7, 0) | 0.9 | 2000, 35,442 (mu) | 10,780 / nan / nan / nan | nan / nan / nan |
| laion image | parity (27.7, 0) | 0.95 | 2000, 47,964 (mupsi) | 20,288 / nan / nan / nan | nan / nan / nan |
| laion image | parity (27.7, 0) | 0.99 | 2000, 94,847 (mupsi) | 67,171 / nan / nan / nan | nan / nan / nan |
| laion image | parity (27.7, 20) | 0.9 | 2000, 35,442 (mu) | 10,878 / nan / nan / nan | nan / nan / nan |
| laion image | parity (27.7, 20) | 0.95 | 2000, 48,153 (mupsi) | 20,477 / nan / nan / nan | nan / nan / nan |
| laion image | parity (27.7, 20) | 0.99 | 2000, 95,482 (mupsi) | 67,806 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 0) | 0.9 | 2000, 15,900 (mupsi) | 10,780 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 0) | 0.95 | 2000, 25,408 (mupsi) | 20,288 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 0) | 0.99 | 2000, 72,291 (mupsi) | 67,171 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 20) | 0.9 | 2000, 15,998 (mupsi) | 10,878 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 20) | 0.95 | 2000, 25,597 (mupsi) | 20,477 / nan / nan / nan | nan / nan / nan |
| laion image | stream (5.1, 20) | 0.99 | 2000, 72,926 (mupsi) | 67,806 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 0) | 0.9 | 2000, 55,972 (mupsi) | 28,297 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 0) | 0.95 | 2000, 82,782 (mupsi) | 55,106 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 0) | 0.99 | 2000, 178,238 (mupsi) | 150,563 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 20) | 0.9 | 2000, 56,241 (mupsi) | 28,565 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 20) | 0.95 | 2000, 83,305 (mupsi) | 55,629 / nan / nan / nan | nan / nan / nan |
| laion text | parity (27.7, 20) | 0.99 | 2000, 179,730 (mupsi) | 152,055 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 0) | 0.9 | 2000, 33,417 (mupsi) | 28,297 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 0) | 0.95 | 2000, 60,226 (mupsi) | 55,106 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 0) | 0.99 | 2000, 155,683 (mupsi) | 150,563 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 20) | 0.9 | 2000, 33,685 (mupsi) | 28,565 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 20) | 0.95 | 2000, 60,749 (mupsi) | 55,629 / nan / nan / nan | nan / nan / nan |
| laion text | stream (5.1, 20) | 0.99 | 2000, 157,175 (mupsi) | 152,055 / nan / nan / nan | nan / nan / nan |
| yahoo item | parity (20.8, 0) | 0.9 | 2000, 22,931 (mu) | 13,833 / 5,830 / 3,246 / 1,740 | 7.1 / 9.2 / 13.2 |
| yahoo item | parity (20.8, 0) | 0.95 | 1000, 35,661 (mu) | 25,748 / 12,579 / 7,729 / 4,143 | 4.6 / 6.1 / 8.6 |
| yahoo item | parity (20.8, 0) | 0.99 | 1000, 96,391 (mupsi) | 99,144 / 55,994 / 43,343 / 22,868 | 2.2 / 2.7 / 4.2 |
| yahoo item | parity (20.8, 20) | 0.9 | 2000, 22,931 (mu) | 13,969 / 6,054 / 3,730 / 2,730 | 6.1 / 7.1 / 8.4 |
| yahoo item | parity (20.8, 20) | 0.95 | 1000, 35,661 (mu) | 26,004 / 13,075 / 8,944 / 6,679 | 4.0 / 4.6 / 5.3 |
| yahoo item | parity (20.8, 20) | 0.99 | 500, 97,528 (mu) | 100,149 / 58,294 / 50,463 / 37,538 | 1.9 / 2.0 / 2.6 |
| yahoo item | stream (3.8, 0) | 0.9 | 500, 12,590 (mu) | 13,833 / 5,830 / 3,246 / 1,740 | 3.9 / 5.1 / 7.2 |
| yahoo item | stream (3.8, 0) | 0.95 | 500, 20,497 (mu) | 25,748 / 12,579 / 7,729 / 4,143 | 2.7 / 3.5 / 4.9 |
| yahoo item | stream (3.8, 0) | 0.99 | 250, 61,125 (mu) | 99,144 / 55,994 / 43,343 / 22,868 | 1.4 / 1.7 / 2.7 |
| yahoo item | stream (3.8, 20) | 0.9 | 500, 12,590 (mu) | 13,969 / 6,054 / 3,730 / 2,730 | 3.4 / 3.9 / 4.6 |
| yahoo item | stream (3.8, 20) | 0.95 | 500, 20,497 (mu) | 26,004 / 13,075 / 8,944 / 6,679 | 2.3 / 2.7 / 3.1 |
| yahoo item | stream (3.8, 20) | 0.99 | 250, 61,125 (mu) | 100,149 / 58,294 / 50,463 / 37,538 | 1.2 / 1.3 / 1.6 |

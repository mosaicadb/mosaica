
#### laion965

| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 3,107 | 68.4 - 178.1 | r=32: D/K 0.127, 16.2 - 43.5 us, rows x1.035; 99.9%: D/K 0.355, 30.8 us | r=32: D/K 0.127, 16.2 - 43.5 us, rows x1.035; 99.9%: D/K 0.355, 30.8 us | 16 B (iso): D/K 0.082, 15.7 - 39.1 us, rows x1.027; 99.9%: D/K 0.259, 27.8 us | 16 B: D/K 0.161, 19.8 - 49.8 us, rows x1.108; 99.9%: D/K 0.445, 39.3 us | 8 B: D/K 0.111, 30.6 - 65.2 us, rows x1.040; 99.9%: D/K 0.325, 45.3 us |
| 3,107 (image) | 68.4 - 178.1 | r=32: D/K 0.042, 10.8 - 29.4 us, rows x1.044; 99.9%: D/K 0.133, 16.6 us | r=32: D/K 0.042, 10.8 - 29.4 us, rows x1.044; 99.9%: D/K 0.133, 16.6 us | 8 B (qs): D/K 0.062, 10.8 - 27.8 us, rows x1.029; 99.9%: D/K 0.194, 19.8 us | 16 B: D/K 0.078, 14.2 - 35.0 us, rows x1.013; 99.9%: D/K 0.178, 21.0 us | 8 B: D/K 0.061, 27.2 - 56.3 us, rows x1.021; 99.9%: D/K 0.152, 33.4 us |
| 3,107 (text) | 68.4 - 178.1 | r=32: D/K 0.218, 22.0 - 58.7 us, rows x1.017; 99.9%: D/K 0.453, 37.1 us | r=64: D/K 0.118, 20.1 - 53.6 us, rows x1.005; 99.9%: D/K 0.312, 31.7 us | 16 B (iso): D/K 0.151, 20.4 - 51.4 us, rows x0.993; 99.9%: D/K 0.366, 35.1 us | 32 B: D/K 0.168, 25.7 - 61.9 us, rows x0.993; 99.9%: D/K 0.378, 40.0 us | 8 B: D/K 0.194, 36.3 - 80.0 us, rows x0.989; 99.9%: D/K 0.455, 54.2 us |

#### glove

| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 4,734 | 20.3 - 53.0 | r=32: D/K 0.300, 15.5 - 42.3 us, rows x1.019; 99.9%: D/K 0.535, 18.8 us | r=32: D/K 0.300, 15.5 - 42.3 us, rows x1.019; 99.9%: D/K 0.535, 18.8 us | 8 B (iso): D/K 0.358, 16.3 - 42.0 us, rows x1.017; 99.9%: D/K 0.600, 21.3 us | 8 B (pca): D/K 0.356, 16.6 - 42.7 us, rows x1.025; 99.9%: D/K 0.588, 21.3 us | 8 B: D/K 0.278, 33.3 - 64.6 us, rows x1.016; 99.9%: D/K 0.464, 37.1 us |
| 1,184 | 5.1 - 13.3 | r=32: D/K 0.348, 4.2 - 11.3 us, rows x1.049; 99.9%: D/K 0.604, 5.0 us | r=32: D/K 0.348, 4.2 - 11.3 us, rows x1.049; 99.9%: D/K 0.604, 5.0 us | 8 B (iso): D/K 0.424, 4.6 - 11.8 us, rows x1.055; 99.9%: D/K 0.674, 5.8 us | 8 B (pca): D/K 0.411, 4.8 - 12.4 us, rows x1.024; 99.9%: D/K 0.635, 5.9 us | 8 B: D/K 0.309, 9.3 - 18.8 us, rows x1.028; 99.9%: D/K 0.480, 10.2 us |

#### laion

| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 4,002 | 88.0 - 229.4 | r=32: D/K 0.182, 25.2 - 67.4 us, rows x1.077; 99.9%: D/K 0.391, 42.5 us | r=64: D/K 0.095, 23.7 - 63.4 us, rows x1.014; 99.9%: D/K 0.252, 35.8 us | 16 B (iso): D/K 0.121, 23.3 - 58.3 us, rows x1.023; 99.9%: D/K 0.305, 39.5 us | 32 B: D/K 0.135, 30.1 - 71.9 us, rows x1.025; 99.9%: D/K 0.350, 49.0 us | 8 B: D/K 0.145, 40.8 - 87.6 us, rows x1.061; 99.9%: D/K 0.343, 58.3 us |
| 1,000 | 22.0 - 57.3 | r=32: D/K 0.199, 7.2 - 19.1 us, rows x1.013; 99.9%: D/K 0.429, 11.9 us | r=32: D/K 0.199, 7.2 - 19.1 us, rows x1.013; 99.9%: D/K 0.429, 11.9 us | 16 B (iso): D/K 0.148, 7.6 - 19.2 us, rows x1.017; 99.9%: D/K 0.322, 11.4 us | 32 B: D/K 0.181, 8.8 - 21.3 us, rows x1.000; 99.9%: D/K 0.365, 12.8 us | 8 B: D/K 0.176, 15.1 - 34.7 us, rows x0.996; 99.9%: D/K 0.324, 18.4 us |

#### sift

| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 3,988 | 21.9 - 57.2 | r=32: D/K 0.044, 10.4 - 28.6 us, rows x1.006; 99.9%: D/K 0.084, 11.0 us | r=16: D/K 0.118, 9.1 - 25.2 us, rows x1.059; 99.9%: D/K 0.197, 10.6 us | 8 B (qs): D/K 0.083, 9.6 - 24.6 us, rows x1.009; 99.9%: D/K 0.144, 10.9 us | 8 B (pca): D/K 0.095, 10.3 - 26.4 us, rows x1.077; 99.9%: D/K 0.156, 11.6 us | 8 B: D/K 0.092, 25.8 - 48.4 us, rows x1.001; 99.9%: D/K 0.155, 27.2 us |
| 997 | 5.5 - 14.3 | r=32: D/K 0.054, 2.8 - 7.6 us, rows x1.015; 99.9%: D/K 0.088, 2.9 us | r=16: D/K 0.129, 2.4 - 6.6 us, rows x1.056; 99.9%: D/K 0.202, 2.7 us | 8 B (iso): D/K 0.113, 2.7 - 6.8 us, rows x1.029; 99.9%: D/K 0.170, 3.0 us | 8 B: D/K 0.181, 2.9 - 7.5 us, rows x1.040; 99.9%: D/K 0.280, 3.5 us | 8 B: D/K 0.101, 7.5 - 15.0 us, rows x1.022; 99.9%: D/K 0.158, 7.9 us |

#### yahoo

| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 2,698 | 44.5 - 116.0 | r=32: D/K 0.060, 9.4 - 25.5 us, rows x1.051; 99.9%: D/K 0.148, 13.0 us | r=32: D/K 0.060, 9.4 - 25.5 us, rows x1.051; 99.9%: D/K 0.148, 13.0 us | 8 B (iso): D/K 0.061, 8.5 - 21.9 us, rows x1.074; 99.9%: D/K 0.157, 12.8 us | 8 B: D/K 0.079, 8.8 - 22.7 us, rows x1.033; 99.9%: D/K 0.160, 12.4 us | 8 B: D/K 0.043, 21.3 - 42.7 us, rows x1.052; 99.9%: D/K 0.078, 22.8 us |
| 674 | 11.1 - 29.0 | r=32: D/K 0.071, 2.9 - 7.7 us, rows x1.049; 99.9%: D/K 0.145, 3.6 us | r=16: D/K 0.128, 2.8 - 7.5 us, rows x1.047; 99.9%: D/K 0.251, 4.1 us | 8 B (data): D/K 0.083, 2.8 - 7.3 us, rows x1.029; 99.9%: D/K 0.151, 3.6 us | 8 B: D/K 0.099, 2.6 - 6.8 us, rows x1.022; 99.9%: D/K 0.191, 3.6 us | 8 B: D/K 0.061, 8.7 - 19.4 us, rows x1.005; 99.9%: D/K 0.102, 9.1 us |

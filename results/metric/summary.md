# Wyniki metryk (średnia ± odchylenie standardowe po seedach, dane testowe)

## S1 — x1_nd128

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 89.5 ± 0.0 | 74.1 ± 0.1 | 167.4 ± 0.2 | 0.9 ± 0.0 | 93.8 ± 0.0 | 246/250, 171/250, 78/250 | `{'block_size': 9, 'filter_radius': 5, 'filter_niter': 2}` |
| SGM (HH4) | 3 | 77.1 ± 1.1 | 83.0 ± 0.6 | 185.4 ± 3.7 | 2.1 ± 0.1 | 89.3 ± 0.1 | 236/250, 236/250, 197/250 | `{'p1': 17, 'p2': 57, 'uniqueness_ratio': 1, 'filter_radius': 7, 'filter_niter': 1}` |
| SGM (HH) | 3 | 76.2 ± 0.1 | 88.9 ± 1.2 | 198.3 ± 7.8 | 1.7 ± 0.0 | 90.2 ± 0.0 | 241/250, 241/250, 195/250 | `{'p1': 49, 'p2': 53, 'uniqueness_ratio': 2, 'filter_radius': 2, 'filter_niter': 3}` |
| CSBP | 3 | 73.9 ± 2.2 | 93.5 ± 1.9 | 204.2 ± 5.1 | 3.3 ± 1.2 | 91.9 ± 0.1 | 14/125, 40/125, 35/125 | `{'iters': 2, 'levels': 5, 'nr_plane': 5}` |

## S2 — x1_nd128

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 88.6 ± 0.0 | 70.8 ± 0.0 | 170.3 ± 0.0 | 1.6 ± 0.0 | 127.0 ± 0.0 | 170/250, 233/250, 82/250 | `{'block_size': 13, 'filter_radius': 1, 'filter_niter': 1}` |
| SGM (HH4) | 3 | 16.9 ± 14.0 | 42.9 ± 12.0 | 267.1 ± 48.7 | 10.6 ± 6.5 | 50.6 ± 2.3 | 50/250, 48/250, 183/250 | `{'p1': 1, 'p2': 1, 'uniqueness_ratio': 24, 'filter_radius': 2, 'filter_niter': 3}` |
| SGM (HH) | 3 | 7.9 ± 6.4 | 41.1 ± 15.2 | 558.5 ± 139.3 | 37.5 ± 9.6 | 26.4 ± 3.2 | 199/250, 245/250, 240/250 | `{'p1': 9, 'p2': 192, 'uniqueness_ratio': 25, 'filter_radius': 7, 'filter_niter': 5}` |
| CSBP | 3 | 68.7 ± 3.7 | 92.0 ± 2.2 | 220.6 ± 14.0 | 3.8 ± 1.4 | 114.0 ± 2.3 | 11/125, 11/125, 2/125 | `{'iters': 5, 'levels': 5, 'nr_plane': 12}` |

## S3 — x0.5_nd64

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 91.8 ± 0.0 | 21.3 ± 0.6 | 52.5 ± 1.5 | 0.3 ± 0.1 | 35.3 ± 0.2 | 232/250, 141/250, 173/250 | `{'block_size': 3, 'filter_radius': 1, 'filter_niter': 7}` |
| SGM (HH4) | 3 | 74.6 ± 0.0 | 26.1 ± 0.2 | 61.2 ± 0.5 | 2.1 ± 0.1 | 38.5 ± 0.3 | 235/250, 219/250, 211/250 | `{'p1': 12, 'p2': 24, 'uniqueness_ratio': 1, 'filter_radius': 1, 'filter_niter': 5}` |
| SGM (HH) | 3 | 74.0 ± 0.5 | 27.1 ± 0.2 | 66.7 ± 2.8 | 2.7 ± 0.1 | 39.6 ± 1.1 | 132/250, 226/250, 220/250 | `{'p1': 15, 'p2': 21, 'uniqueness_ratio': 5, 'filter_radius': 1, 'filter_niter': 6}` |
| CSBP | 3 | 76.1 ± 4.2 | 30.0 ± 4.4 | 67.3 ± 9.8 | 1.4 ± 0.5 | 45.5 ± 0.2 | 5/125, 40/125, 21/125 | `{'iters': 2, 'levels': 3, 'nr_plane': 11}` |

## S3 — x0.75_nd64

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 93.7 ± 0.0 | 37.6 ± 0.0 | 88.2 ± 0.0 | 0.1 ± 0.0 | 68.8 ± 0.1 | 215/250, 223/250, 124/250 | `{'block_size': 5, 'filter_radius': 2, 'filter_niter': 1}` |
| SGM (HH4) | 3 | 79.9 ± 0.1 | 46.2 ± 1.2 | 114.0 ± 2.3 | 0.4 ± 0.1 | 78.2 ± 0.2 | 211/250, 166/250, 168/250 | `{'p1': 24, 'p2': 34, 'uniqueness_ratio': 5, 'filter_radius': 1, 'filter_niter': 7}` |
| SGM (HH) | 3 | 77.8 ± 0.8 | 49.6 ± 0.6 | 119.1 ± 1.3 | 0.4 ± 0.0 | 80.4 ± 0.4 | 228/250, 154/250, 112/250 | `{'p1': 30, 'p2': 34, 'uniqueness_ratio': 6, 'filter_radius': 1, 'filter_niter': 3}` |
| CSBP | 3 | 74.5 ± 0.0 | 55.0 ± 0.0 | 132.8 ± 0.0 | 4.0 ± 0.0 | 82.5 ± 0.0 | 37/125, 24/125, 43/125 | `{'iters': 3, 'levels': 4, 'nr_plane': 2}` |

## S3 — x1_nd128

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 89.3 ± 0.0 | 71.0 ± 0.1 | 173.7 ± 0.1 | 0.9 ± 0.0 | 179.3 ± 0.0 | 245/250, 135/250, 235/250 | `{'block_size': 11, 'filter_radius': 3, 'filter_niter': 2}` |
| SGM (HH4) | 3 | 75.5 ± 0.1 | 84.4 ± 1.4 | 199.1 ± 2.6 | 1.9 ± 0.0 | 158.0 ± 4.8 | 245/250, 96/250, 201/250 | `{'p1': 41, 'p2': 46, 'uniqueness_ratio': 5, 'filter_radius': 7, 'filter_niter': 1}` |
| SGM (HH) | 3 | 73.9 ± 0.4 | 89.5 ± 4.3 | 204.7 ± 17.2 | 1.8 ± 0.0 | 147.6 ± 2.5 | 206/250, 115/250, 92/250 | `{'p1': 38, 'p2': 52, 'uniqueness_ratio': 8, 'filter_radius': 7, 'filter_niter': 1}` |
| CSBP | 3 | 68.6 ± 3.7 | 92.0 ± 2.2 | 228.2 ± 23.4 | 3.7 ± 1.2 | 164.1 ± 5.9 | 64/141, 11/125, 2/125 | `{'iters': 5, 'levels': 5, 'nr_plane': 15}` |

## S3 — x1_nd128_pre

| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |
|---|---|---|---|---|---|---|---|---|
| BM | 3 | 87.8 ± 1.3 | 70.4 ± 4.0 | 167.8 ± 5.0 | 1.8 ± 0.0 | 139.2 ± 0.8 | 213/250, 247/250, 236/250 | `{'block_size': 15, 'sigma': 99.91741402476377, 'filter_radius': 5, 'filter_niter': 4}` |
| SGM (HH4) | 3 | 75.6 ± 0.3 | 79.5 ± 1.0 | 199.9 ± 2.1 | 1.8 ± 0.0 | 136.1 ± 2.4 | 225/250, 233/250, 197/250 | `{'p1': 24, 'p2': 44, 'uniqueness_ratio': 3, 'sigma': 73.5520468884711, 'filter_radius': 7, 'filter_niter': 1}` |
| SGM (HH) | 3 | 74.9 ± 0.2 | 82.0 ± 2.2 | 193.2 ± 5.5 | 1.7 ± 0.1 | 134.0 ± 2.8 | 235/250, 84/250, 213/250 | `{'p1': 25, 'p2': 48, 'uniqueness_ratio': 5, 'sigma': 65.17247358878201, 'filter_radius': 3, 'filter_niter': 1}` |
| CSBP | 3 | 68.4 ± 1.7 | 94.5 ± 4.5 | 241.5 ± 34.6 | 4.3 ± 0.1 | 157.5 ± 2.5 | 85/125, 97/125, 86/125 | `{'iters': 8, 'levels': 5, 'nr_plane': 2, 'sigma': 99.13151467734086}` |

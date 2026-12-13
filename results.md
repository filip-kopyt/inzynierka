# Metric benchmarks
## Scale x1
### Mean coverage
 - SGM HH4
   - acc = 85.8799%
   - trials = 500
   - time = 46m 14.5s
   - params = {'p1': 16, 'p2': 60, 'uniqness_ratio': 0, 'filter_radius': 2, 'filter_niter': 1}
 - SGM HH
   - acc = 85.2642%
   - trials = 500
   - time = 60m 5.4s
   - params = {'p1': 16, 'p2': 51, 'uniqness_ratio': 2, 'filter_radius': 1, 'filter_niter': 4}
 - BM
   - acc = 94.9575%
   - trials = 250
   - time = 20m 36.4s
   - params = {'block_size': 19, 'filter_radius': 7, 'filter_niter': 2}
   - notes:
     - Most block sizes have similar results, can be reduced if slow
 - BP
   - acc = 86.7795%
   - trials = 250
   - time = 58m 15.7s
   - params = {'iters': 3, 'levels': 5, 'nr_plane': 7, 'filter_radius': 2, 'filter_niter': 1}
### STDs of diffs
 - SGM HH4
   - std = 35.4676px
   - trials = 500
   - time = 53m 40.9s
   - params = {'p1': 0, 'p2': 0, 'uniqness_ratio': 25, 'filter_radius': 7, 'filter_niter': 7}
   - notes:
    - ultra degenerated
 - SGM HH
   - std = 45.4061px
   - trials = 500
   - time = 67m 15.3s
   - params = {'p1': 14, 'p2': 196, 'uniqness_ratio': 25, 'filter_radius': 7, 'filter_niter': 7}
   - notes:
    - ultra degenerated
 - BM
   - std = 117.8499px
   - trials = 250
   - time = 21m 26.4s
   - params = {'block_size': 13, 'filter_radius': 1, 'filter_niter': 1}
   - notes:
    - close to "mean coverage" version
 - BP
   - std = 136.8936
   - trails = 230
   - time = 53m 29.3s
   - params = {'iters': 3, 'levels': 5, 'nr_plane': 6, 'filter_radius': 2, 'filter_niter': 4}

# New metric
## Scale x1
### Without prefiltering
 - SGM_HH4
   - value = 204.31344332319395
   - params = {'p1': 20, 'p2': 70, 'uniqness_ratio': 3, 'filter_radius': 1, 'filter_niter': 3}
 - SGM_HH
   - value = 203.02960030028717
   - params = {'p1': 28, 'p2': 61, 'uniqness_ratio': 0, 'filter_radius': 1, 'filter_niter': 1}
 - BM
   - value = 10.30040861623599
   - params = {'block_size': 5, 'filter_radius': 3, 'filter_niter': 1}
 - BP
   - value = 5.870488343471945
   - params = {'iters': 5, 'levels': 1, 'nr_plane': 1}
 - notes:
   - commit id: 8d3fa1a9ab310a4d7a5e6ce17c503d946a672bcf

### With prefiltering
 - SGM_HH4
   - value = 187.9508710672959
   - params = {'p1': 22, 'p2': 85, 'uniqness_ratio': 1, 'sigma': 82.07950894571266, 'filter_radius': 6, 'filter_niter': 1}
 - SGM_HH
   - value = 190.67971430571853
   - params = {'p1': 34, 'p2': 54, 'uniqness_ratio': 1, 'sigma': 49.774939357556015, 'filter_radius': 7, 'filter_niter': 1}
 - BM
   - value = 9.529895495974316
   - params = {'block_size': 13, 'sigma': 90.35183045468726, 'filter_radius': 4, 'filter_niter': 6}
   - notes:
     - post filter doesn't matter
 - BP
   - value = 11.615384298072627
   - params = {'iters': 2, 'levels': 6, 'nr_plane': 6, 'sigma': 98.3857600793065}
   - notes:
     - Degenerated algorithm
 - notes:
   - commit id: 7452ee5416f9a83a9879632da4e2d6c51f11a44e

## Scale 0.75
 - SGM_HH4
   - value = 110.62262166473096
   - params = {'p1': 16, 'p2': 35, 'uniqness_ratio': 3, 'filter_radius': 1, 'filter_niter': 7}
 - SGM_HH
   - value = 111.42122747314264
   - params = ...
 - BM
   - value = 5.507981029247054
   - params = {'block_size': 3, 'filter_radius': 1, 'filter_niter': 1}
 - BP
   - value = 4.628984438450526
   - params = {'iters': 4, 'levels': 1, 'nr_plane': 1}
   - notes:
     - Degenerated algorithm
 - notes:
   - commit id: 103aeb4b033d71e00b4de42e96c631b3c618321a

## Scale 0.50
 - SGM_HH4
   - value = 52.6921399534787
   - params = {'p1': 13, 'p2': 26, 'uniqness_ratio': 5, 'filter_radius': 1, 'filter_niter': 2}
 - SGM_HH
   - value = 56.14396602915348
   - params = {'p1': 15, 'p2': 20, 'uniqness_ratio': 4, 'filter_radius': 1, 'filter_niter': 1}
 - BM
   - value = 3.0122508950582483
   - params = {'block_size': 5, 'filter_radius': 2, 'filter_niter': 1}
 - BP
   - value = 3.1891398035794962
   - params = {'iters': 4, 'levels': 1, 'nr_plane': 1}
   - notes:
     - Degenerated algorithm
 - notes:
   - commit id: 31710ccd71be5577edc28ea75ce8c3cb1d069cd1


# Jetson benchmarks
## ndisp = 128
### Scale x1
```
SGM_HH4         avg= 31.79ms std= 12.96ms
SGM_HH4+filter  avg= 59.51ms std=  8.21ms
SGM_HH          avg= 61.61ms std= 39.43ms
SGM_HH+filter   avg= 95.57ms std= 27.70ms
BM              avg= 30.09ms std=  1.69ms
BM+filter       avg= 35.11ms std=  0.13ms
BP              avg=344.01ms std= 11.09ms
BP+filter       avg=341.32ms std=  6.27ms
```
### Scale x0.75
```
SGM_HH4         avg= 19.14ms std= 10.05ms
SGM_HH4+filter  avg= 34.58ms std=  7.37ms
SGM_HH          avg= 34.72ms std= 13.15ms
SGM_HH+filter   avg= 54.02ms std= 13.24ms
BM              avg= 16.73ms std=  0.17ms
BM+filter       avg= 19.46ms std=  0.13ms
BP              avg=205.38ms std=  7.75ms
BP+filter       avg=203.48ms std=  4.25ms
```
### Scale x0.5
```
SGM_HH4         avg=  8.62ms std=  4.86ms
SGM_HH4+filter  avg= 15.25ms std=  3.73ms
SGM_HH          avg= 16.26ms std=  6.61ms
SGM_HH+filter   avg= 24.66ms std=  6.57ms
BM              avg=  7.47ms std=  0.17ms
BM+filter       avg=  8.44ms std=  0.06ms
BP              avg= 73.81ms std=  4.26ms
BP+filter       avg= 71.51ms std=  2.50ms
```
### Scale x0.25
```
SGM_HH4         avg=  2.38ms std=  1.30ms
SGM_HH4+filter  avg=  4.29ms std=  1.16ms
SGM_HH          avg=  4.36ms std=  2.14ms
SGM_HH+filter   avg=  6.71ms std=  2.12ms
BM              avg=  2.21ms std=  0.13ms
BM+filter       avg=  2.29ms std=  0.09ms
BP              avg= 18.67ms std=  1.49ms
BP+filter       avg= 17.86ms std=  0.78ms
```

## ndisp = 64
### Scale x1
```
SGM_HH4         avg= 20.20ms std=  9.86ms
SGM_HH4+filter  avg= 43.13ms std=  6.10ms
SGM_HH          avg= 35.69ms std= 11.21ms
SGM_HH+filter   avg= 62.20ms std= 12.74ms
BM              avg= 17.62ms std=  0.33ms
BM+filter       avg= 23.32ms std=  0.21ms
```
### Scale x0.75
```
SGM_HH4         avg= 10.95ms std=  5.64ms
SGM_HH4+filter  avg= 23.93ms std=  3.92ms
SGM_HH          avg= 19.53ms std=  5.40ms
SGM_HH+filter   avg= 34.92ms std=  6.08ms
BM              avg=  9.46ms std=  0.12ms
BM+filter       avg= 12.52ms std=  0.09ms
```
### Scale x0.5
```
SGM_HH4         avg=  5.04ms std=  1.68ms
SGM_HH4+filter  avg= 10.82ms std=  1.82ms
SGM_HH          avg=  9.22ms std=  2.82ms
SGM_HH+filter   avg= 15.98ms std=  3.17ms
BM              avg=  4.29ms std=  0.06ms
BM+filter       avg=  5.63ms std=  0.08ms
```
### Scale x0.25
```
SGM_HH4         avg=  1.53ms std=  0.41ms
SGM_HH4+filter  avg=  3.07ms std=  0.20ms
SGM_HH          avg=  2.65ms std=  0.46ms
SGM_HH+filter   avg=  4.53ms std=  0.70ms
BM              avg=  1.36ms std=  0.02ms
BM+filter       avg=  1.66ms std=  0.02ms
```

## ndisp = 256
### Scale x1
```
SGM_HH4         avg= 58.90ms std= 24.96ms
SGM_HH4+filter  avg= 99.12ms std= 31.54ms
BM              avg= 52.75ms std=  0.38ms
BM+filter       avg= 56.96ms std=  0.23ms
BP              avg=356.29ms std= 12.91ms
BP+filter       avg=355.42ms std=  7.28ms
```
### Scale x0.75
```
SGM_HH4         avg= 33.55ms std= 17.26ms
SGM_HH4+filter  avg= 56.43ms std= 14.82ms
BM              avg= 29.39ms std=  0.27ms
BM+filter       avg= 30.61ms std=  0.25ms
BP              avg=212.76ms std= 10.31ms
BP+filter       avg=209.94ms std=  5.27ms
```
### Scale x0.5
```
SGM_HH4         avg= 15.27ms std=  8.99ms
SGM_HH4+filter  avg= 25.04ms std=  6.58ms
BM              avg= 11.95ms std=  0.24ms
BM+filter       avg= 12.23ms std=  0.19ms
BP              avg= 76.26ms std=  4.81ms
BP+filter       avg= 74.78ms std=  2.89ms
```
### Scale x0.25
```
SGM_HH4         avg=  3.83ms std=  2.36ms
SGM_HH4+filter  avg=  6.62ms std=  2.15ms
BM              avg=  3.29ms std=  0.13ms
BM+filter       avg=  3.22ms std=  0.01ms
BP              avg= 19.55ms std=  1.64ms
BP+filter       avg= 18.83ms std=  0.95ms
```

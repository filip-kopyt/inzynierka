# Engineering thesis repository

Collection of tools and script used in my engineering thesis.

## Collection Pipeline

Main C++ app tasked with synchronizing stereo camera, collecting and writing frames onto the disk.

TODO: on-CUDA frames rectifying, on-CUDA disparity calculation, drone detection

## Tools

Collection of tools used for offline processing/one time generation. List include:
 - `compress_frames.sh <folder>` will compress all subfolders of `folder` into `.7z` archives
 - `get_camera_intrisics.py <folder>` will generate `calibration.ext` file containing stereo camera parameters used in rectification based on images in `<folder>/left/` and `<folder>/right`
 - `raw2png.py <input> <output>` will convert raw camera frame in `<input>` to png image in `<output>`. To convert multiple frames, supply directories as both `<input>` and `<output>`.
 - `repack_matlab_mat.py <*.mat file>` will convert `*.mat` file containing rectification parameters into `calibration.ext` file used by this repository

## Disparity metric (`metric.py`, `metric.ipynb`)

Hyperparameters are tuned with Optuna on `OPT_SERIES` and the reported values are computed on the disjoint `TEST_SERIES`. Each run is repeated for several seeds:

```
python metric.py optimize --metric s3 --scale 1 --seeds 0 1 2 --trials 250
python metric.py optimize --metric s3 --scale 0.75            # 64 disparities by default
python metric.py optimize --metric s3 --scale 1 --prefilter   # bilateral filter before matching
python metric.py summarize                                    # results/metric/summary.{md,tex}
python metric.py plot --metric s3 --scale 1                   # results/metric/deltas_*.png
```

Overnight: `python metric.py overnight [--seeds 0 1 2] [--trials 250]` runs the whole queue from `OVERNIGHT_PLAN` (all tables used in the thesis), each job in its own process, with CSBP jobs last. After a CUDA error the process first tries `cv.cuda.resetDevice()`; if the GPU still does not respond, it exits with code 75 and the job is restarted, resuming the Optuna study from the database. A job is abandoned after 5 consecutive crashes without new trials. Finished jobs are skipped, so the same command can be run again on the next night. Use `--dry-run` to print the queue; the progress log is in `results/metric/overnight.log`.

Results go to `results/metric/` (one JSON per run). Optuna studies are stored in `results/metric/optuna.db`, so an interrupted run resumes when the same command is run again. Frames are read from `$JETSON_DATA` (default `/home/filip-kopyt/jetson-data`).

## Performance tests

Build with `PERF_TEST 1` in `include/config.h`, then run `cam_reader [ndisp...]` (default `64 128 256`) from the repository root. Frames are read from `$PERF_DATA_FOLDER`. Results are printed and written to `perf_results.csv`.

## Requirements
 - OpenCV 5.0.0 compiled with CUDA support and python bindings
 - Python 3.14 enviroment with above OpenCV version and extra libraries: numpy, optuna, matplotlib
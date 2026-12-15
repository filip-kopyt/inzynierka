#pragma once

#include <chrono>
#include <cmath>
#include <cstddef>
#include <numeric>
#include <opencv2/cudastereo.hpp>
#include <utility>
#include <vector>

// How many times to time each frame of the dataset
extern const size_t RUNS;
// How many untimed passes over the dataset to make first (CUDA context
// initialisation, kernel loading and buffer allocation happen on first use)
extern const size_t WARMUP_RUNS;

using Dataset = std::vector<std::pair<cv::Mat, cv::Mat>>;

struct TimingResult {
  double mean_ms;
  double std_ms;
};

Dataset load_dataset(float scale = 1);

// Times `matcher` (optionally followed by `filter`) on every frame pair of the
// dataset. Both steps run in the same CUDA stream; the timed region covers
// only the computation, uploads happen before it and the output buffers are
// reused between iterations.
template <typename Matcher>
TimingResult time_matcher(Matcher matcher,
                          cv::Ptr<cv::cuda::DisparityBilateralFilter> filter,
                          const Dataset &dataset) {
  cv::cuda::Stream stream;
  cv::cuda::GpuMat left_gpu, right_gpu, disp_gpu, disp_filtered_gpu;
  std::vector<double> times;
  times.reserve(RUNS * dataset.size());

  for (size_t run = 0; run < WARMUP_RUNS + RUNS; run++) {
    for (const auto &[left, right] : dataset) {
      left_gpu.upload(left, stream);
      right_gpu.upload(right, stream);
      stream.waitForCompletion();

      const auto start_time = std::chrono::steady_clock::now();
      matcher->compute(left_gpu, right_gpu, disp_gpu, stream);
      if (filter) {
        filter->apply(disp_gpu, left_gpu, disp_filtered_gpu, stream);
      }
      stream.waitForCompletion();
      const std::chrono::duration<double, std::milli> elapsed =
          std::chrono::steady_clock::now() - start_time;

      if (run >= WARMUP_RUNS) {
        times.push_back(elapsed.count());
      }
    }
  }

  const double mean =
      std::reduce(times.begin(), times.end()) / static_cast<double>(times.size());
  double squares = 0;
  for (const auto time : times) {
    squares += (time - mean) * (time - mean);
  }
  const double std =
      times.size() > 1 ? std::sqrt(squares / static_cast<double>(times.size() - 1)) : 0;
  return {mean, std};
}

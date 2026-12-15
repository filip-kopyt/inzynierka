#include <chrono>
#include <fstream>
#include <string>
#include <vector>
#include <iomanip>
#include <ios>
#include <iostream>
#include <opencv2/cudastereo.hpp>
#include <opencv2/stereo.hpp>
#include <signal.h>
#include <thread>

#include "camera_rectify.h"
#include "config.h"
#include "cuda_algs.h"
#include "disparity_calculation.h"
#include "exposure_regulator.h"
#include "file_stream.h"
#include "frame_writer.h"
#include "performance_tests.h"
#include "stereo_camera.h"
#include "video_display.h"

static bool running = true;

void signal_handler(int) {
  std::cout << "stopping\n";
  running = false;
}

void run(std::vector<PipelineElementBase *> parts) {
  std::vector<std::thread> threads;
  signal(SIGINT, &signal_handler);

  std::cout << "Starting\n";

  for (const auto &part : parts) {
    threads.push_back(part->start());
  }

  while (running)
    std::this_thread::sleep_for(std::chrono::milliseconds(250));

  for (const auto &part : parts) {
    part->stop();
  }

  for (auto &thread : threads) {
    thread.join();
  }
}

#if PERF_TEST == 0

int main() {
  auto matcher = cv::StereoSGBM::create(0, 128, 1, 10, 40, 2, 16, 15, 50, 1);

  auto file_stream = StereoCamera();
  auto rectify = CameraRectify(file_stream.output(), "calibration.ext");
  auto disparity = DisparityCalculation(matcher, rectify.output());
  auto display = VideoDisplay(disparity.output());

  run({&file_stream, &rectify, &disparity, &display});
}

#else

// Times one algorithm with and without the CUDA disparity post-processing
// filter. `filter_ndisp` is the number of disparities in the units of the
// algorithm's output (StereoSGM returns disparities multiplied by 16).
template <typename MakeMatcher>
static void run_test(const std::string &name, MakeMatcher make_matcher,
                     int ndisp, int filter_ndisp, float scale,
                     const Dataset &dataset, std::ostream &csv) {
  for (const bool use_filter : {false, true}) {
    const std::string label = name + (use_filter ? "+filter" : "");
    try {
      auto filter =
          use_filter ? cv::cuda::createDisparityBilateralFilter(filter_ndisp)
                     : cv::Ptr<cv::cuda::DisparityBilateralFilter>();
      const auto [mean, std] = time_matcher(make_matcher(), filter, dataset);
      std::cout << std::left << std::setw(16) << label << std::right
                << "avg=" << std::setw(7) << mean << "ms std=" << std::setw(7)
                << std << "ms\n";
      csv << ndisp << ',' << scale << ',' << name << ',' << use_filter << ','
          << mean << ',' << std << '\n';
    } catch (const cv::Exception &e) {
      std::cout << std::left << std::setw(16) << label << std::right
                << "FAILED: " << e.what() << '\n';
      csv << ndisp << ',' << scale << ',' << name << ',' << use_filter
          << ",nan,nan\n";
    }
  }
}

// Usage: cam_reader [ndisp...]   (default: 64 128 256)
// Results are printed and written to perf_results.csv.
int main(int argc, char **argv) {
  std::cout << std::fixed << std::setprecision(2);

  std::vector<int> ndisps;
  for (int i = 1; i < argc; i++) {
    ndisps.push_back(std::stoi(argv[i]));
  }
  if (ndisps.empty()) {
    ndisps = {64, 128, 256};
  }

  std::ofstream csv("perf_results.csv");
  csv << "ndisp,scale,algorithm,postfilter,mean_ms,std_ms\n";

  for (const float scale : {1.0f, 0.75f, 0.5f, 0.25f}) {
    const auto dataset = load_dataset(scale);

    for (const int ndisp : ndisps) {
      std::cout << "\n=== ndisp = " << ndisp << ", scale x" << scale
                << " ===\n\n";

      run_test(
          "SGM_HH4",
          [&] {
            return cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
                                             cv::cuda::StereoSGM::MODE_HH4);
          },
          ndisp, ndisp * 16, scale, dataset, csv);
      run_test(
          "SGM_HH",
          [&] {
            return cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
                                             cv::cuda::StereoSGM::MODE_HH);
          },
          ndisp, ndisp * 16, scale, dataset, csv);
      run_test(
          "BM", [&] { return cv::cuda::createStereoBM(ndisp); }, ndisp, ndisp,
          scale, dataset, csv);
      run_test(
          "BP", [&] { return cv::cuda::createStereoConstantSpaceBP(ndisp); },
          ndisp, ndisp, scale, dataset, csv);
    }
  }
}

#endif

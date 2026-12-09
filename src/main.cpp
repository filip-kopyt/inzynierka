#include <chrono>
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

#define TEST_MATCHER_FILTER(name, matcher, filter, dataset)                    \
  {                                                                            \
    auto [average, std] = test_matcher(matcher, filter, dataset);              \
    std::cout << name "+filter\tavg=" << std::setw(6) << average               \
              << "ms std=" << std::setw(6) << std << "ms\n";                   \
  }

#define TEST_MATCHER(name, matcher, dataset)                                   \
  {                                                                            \
    auto [average, std] = test_matcher(matcher, dataset);                      \
    std::cout << name "\t\tavg=" << std::setw(6) << average                    \
              << "ms std=" << std::setw(6) << std << "ms\n";                   \
  }

int main() {
  std::cout << std::fixed << std::setprecision(2);

  const int ndisp = 256;
  for (float scale : {1.0f, 0.75f, 0.5f, 0.25f}) {
    std::cout << "\n=== Scale x" << scale << " ===\n\n";
    auto dataset = load_dataset(scale);
    std::cout << "\n";

    TEST_MATCHER("SGM_HH4",
                 cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
                                           cv::cuda::StereoSGM::MODE_HH4),
                 dataset);

    TEST_MATCHER_FILTER(
        "SGM_HH4",
        cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
                                  cv::cuda::StereoSGM::MODE_HH4),
        cv::cuda::createDisparityBilateralFilter(ndisp), dataset);
    // TEST_MATCHER("SGM_HH",
    //              cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
    //                                        cv::cuda::StereoSGM::MODE_HH),
    //              dataset);

    // TEST_MATCHER_FILTER("SGM_HH",
    //                     cv::cuda::createStereoSGM(0, ndisp, 10, 120, 5,
    //                                               cv::cuda::StereoSGM::MODE_HH),
    //                     cv::cuda::createDisparityBilateralFilter(ndisp),
    //                     dataset);

    TEST_MATCHER("BM", cv::cuda::createStereoBM(ndisp), dataset);

    TEST_MATCHER_FILTER("BM", cv::cuda::createStereoBM(ndisp),
                        cv::cuda::createDisparityBilateralFilter(ndisp),
                        dataset);

    TEST_MATCHER("BP", cv::cuda::createStereoConstantSpaceBP(ndisp), dataset);

    TEST_MATCHER_FILTER("BP", cv::cuda::createStereoConstantSpaceBP(ndisp),
                        cv::cuda::createDisparityBilateralFilter(ndisp),
                        dataset);
  }
}

#endif

#pragma once

#include <atomic>
#include <condition_variable>
#include <filesystem>
#include <mutex>
#include <opencv2/core.hpp>
#include <queue>
#include <utility>

#include "pipeline_element.hpp"

// Writes frames to the specified folder
class FrameWriter : public PipelineElement<std::pair<cv::Mat, cv::Mat>, void> {
private:
  std::atomic<int> _counter = 0;
  size_t _max_size = 100;
  size_t _workers_no = 4;

  std::filesystem::path _save_loc;
  std::mutex _mutex;
  std::condition_variable _cv;
  std::queue<std::pair<cv::Mat, cv::Mat>> _queue;
  std::vector<std::thread> _workers;

  // std::mutex _times_mutex;
  // std::vector<double> _encoding_times_msec;
  // std::vector<double> _writing_times_msec;

public:
  FrameWriter(std::filesystem::path save_loc,
              Channel<std::pair<cv::Mat, cv::Mat>> input);

  virtual void work(std::pair<cv::Mat, cv::Mat> &&in) override;

  std::pair<cv::Mat, cv::Mat> get_frames();

  void worker_thread();

  virtual std::thread start() override;

  virtual void stop() override;
};

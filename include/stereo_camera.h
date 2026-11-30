#pragma once

#include <cstdint>
#include <gpiod.hpp>
#include <opencv2/core/mat.hpp>
#include <thread>
#include <utility>

#include "pipeline_element.hpp"
#include "config.h"

using FileDescriptor = int;
using BufferPtr = void *;
using Timestamp = uint64_t;

// Synchronizes two cameras and publishes their frames as a `std::pair`
class StereoCamera : public PipelineElement<void, std::pair<cv::Mat, cv::Mat>> {
private:
  struct MonoCamera {
    std::thread collection_thread;
    Channel<cv::Mat> sink = make_channel<cv::Mat>();
    BufferPtr buffer;
    FileDescriptor fd;
    bool running = true;

    void loop();
  };

  MonoCamera left, right;

#if ENABLE_PWM_CONTROL
  gpiod::chip _gpio_chip{"/dev/gpiochip0"};
  gpiod::line _gpio_line;

  void disable_pwm();
  void enable_pwm();
#endif

public:
  StereoCamera();
  void update_exposure(int value);

  virtual void stop() override;
  virtual std::pair<cv::Mat, cv::Mat> work() override;
};

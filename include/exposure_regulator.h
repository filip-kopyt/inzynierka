
#pragma once

#include <MiniPID.h>
#include <opencv2/core.hpp>
#include <utility>

#include "stereo_camera.h"

// PID regulator for camera exposure control
class ExposureRegulator
    : public PipelineElement<std::pair<cv::Mat, cv::Mat>, void> {
private:
  MiniPID _pid;
  StereoCamera &_cams;

  double _exposure = 400;

public:
  ExposureRegulator(Channel<std::pair<cv::Mat, cv::Mat>> input,
                    StereoCamera &cams, double p, double i, double d);

  virtual void work(std::pair<cv::Mat, cv::Mat> &&frames) override;

  static int to_pidspace(int color);

  virtual void stop() override;
};

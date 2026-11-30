#pragma once

#include <opencv2/core.hpp>

#include "pipeline_element.hpp"

// Displays received frames on the monitor
class VideoDisplay : public PipelineElement<cv::Mat, void> {
public:
  VideoDisplay(Channel<cv::Mat> in) : PipelineElement(std::move(in)) {}

  virtual void work(cv::Mat &&input) override;
};

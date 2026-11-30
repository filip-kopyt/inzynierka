#pragma once

#include <filesystem>
#include <opencv2/core/mat.hpp>
#include <utility>

#include "pipeline_element.hpp"

// Rectifies camera frames for later use
class CameraRectify : public PipelineElement<std::pair<cv::Mat, cv::Mat>,
                                             std::pair<cv::Mat, cv::Mat>> {
private:
  cv::Mat map_x_left, map_y_left;
  cv::Mat map_x_right, map_y_right;

public:
  CameraRectify(Channel<PipelineElement::Input> input,
                std::filesystem::path calibration_file);

  virtual PipelineElement::Output
  work(PipelineElement::Input &&frames) override;
};
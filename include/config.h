#pragma once

// Cameras' configurable parameters IDs
// via `v4l2-ctl -d /dev/video0 --list-ctrls
#define CTRL_ID_EXPOSURE 0x00980911
#define CTRL_ID_FRAMERATE 0x00981906
#define CTRL_ID_DISABLE_FRAME_TIMEOUT 0x00981902
#define CTRL_ID_FRAME_TIMEOUT 0x00981903
#define CTRL_ID_TRIGGER_MODE 0x00981901

// GPIO related constants
#define GPIO_PWM_LINE_OFFSET 110
// Enables PWM control of stereo cameras
// TODO: Force version of libgpio available on Jetson in CMakeFiles and remove
// this switch.
#define ENABLE_PWM_CONTROL 1

// Camera Parameters
#define CAM_TARGET_BRIGHTNESS 100
#define CAM_WIDTH 1600
#define CAM_HEIGHT 1300
#define CAM_BUF_SIZE (CAM_WIDTH * CAM_HEIGHT)

// Run performance tests for different disparity algorithms
#define PERF_TEST 1
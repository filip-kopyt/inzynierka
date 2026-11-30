#pragma once

#include <chrono>
#include <condition_variable>
#include <memory>
#include <mutex>
#include <optional>
#include <thread>
#include <type_traits>

// Implementation for tranfering the data between the threads
template <typename T> class ChannelInner {
  static_assert(!std::is_void_v<T>);

private:
  std::mutex _guard;
  std::condition_variable _cv;
  std::optional<T> _result;

public:
  // tries to send the `value` to another thread
  // returns if operation was successful
  bool push(T &&value) {
    std::unique_lock _lock{_guard};
    if (_result.has_value()) {
      // timed wait to prevent indefinite wait when eg. one of threads exits
      // early
      if (!_cv.wait_for(_lock, std::chrono::seconds(1),
                        [&]() { return !_result.has_value(); })) {
        return false;
      }
    }
    _result.emplace(std::move(value));
    _cv.notify_all();
    return true;
  }

  // tries to read value from another thread, returns
  // std::nullopt if no value was received
  std::optional<T> pull() {
    std::unique_lock _lock{_guard};
    if (!_result.has_value()) {
      // timed wait to prevent indefinite wait when eg. one of threads exits
      // early
      if (!_cv.wait_for(_lock, std::chrono::seconds(1),
                        [&]() { return _result.has_value(); })) {
        return std::nullopt;
      }
    }
    T ret = std::move(*_result);
    _result.reset();
    _cv.notify_all();
    return ret;
  };
};

// Implementation for tranfering the messages between the threads.
// `void` can't be send between the threads.
template <> class ChannelInner<void> {};

// Object for safe sending of data between the threads
template <typename T> using Channel = std::shared_ptr<ChannelInner<T>>;

template <typename T> Channel<T> make_channel() {
  return std::make_shared<ChannelInner<T>>();
}

// Object that is runnable and stoppable
class PipelineElementBase {
private:
  bool _running = true;

public:
  virtual void stop() { _running = false; }
  bool is_running() { return _running; }

  // Starts another thread on which whole working loop in run. Returns handle to
  // this thread.
  virtual std::thread start() = 0;
};

// Object that can receive, process and/or send value of particular type. The
// input and output values doesn't have to be of same type. If input (output)
// template parameter is `void`, then objects acts as source (sink).
template <typename In, typename Out>
class PipelineElement : public PipelineElementBase {
private:
  Channel<In> _input;
  Channel<Out> _output;

public:
  using Output = Out;
  using Input = In;

  PipelineElement(Channel<In> input, Channel<Out> output = make_channel<Out>())
      : _input(std::move(input)), _output(std::move(output)) {}

  virtual Out work(In &&) = 0;

  Channel<Out> output() const { return _output; }
  Channel<In> input() const { return _input; }

  void loop() {
    while (is_running()) {
      std::optional<In> item = _input->pull();
      if (!item)
        continue;

      Out result = work(std::move(*item));
      _output->push(std::move(result));
    }
  }

  virtual std::thread start() override {
    return std::thread(&PipelineElement::loop, this);
  }
};

// Object that can receive, process and/or send value of particular type. The
// input and output values doesn't have to be of same type. If input (output)
// template parameter is `void`, then objects acts as source (sink).
template <typename Out>
class PipelineElement<void, Out> : public PipelineElementBase {
private:
  Channel<Out> _output;

public:
  using Output = Out;

  PipelineElement(Channel<Out> output = make_channel<Out>())
      : _output(std::move(output)) {}

  virtual Out work() = 0;

  Channel<Out> output() const { return _output; }

  void loop() {
    while (is_running()) {
      Out result = work();
      _output->push(std::move(result));
    }
  }

  virtual std::thread start() override {
    return std::thread(&PipelineElement::loop, this);
  }
};

// Object that can receive, process and/or send value of particular type. The
// input and output values doesn't have to be of same type. If input (output)
// template parameter is `void`, then objects acts as source (sink).
template <typename In>
class PipelineElement<In, void> : public PipelineElementBase {
private:
  Channel<In> _input;

public:
  using Input = In;

  PipelineElement(Channel<In> input) : _input(std::move(input)) {}

  virtual void work(In &&) = 0;

  Channel<In> input() const { return _input; }

  void loop() {
    while (is_running()) {
      std::optional<In> item = _input->pull();
      if (!item)
        continue;
      work(std::move(*item));
    }
  }

  virtual std::thread start() override {
    return std::thread(&PipelineElement::loop, this);
  }
};

// Splits the stream into two, copying the values from source to both sinks
template <typename T> class Tee : public PipelineElementBase {
private:
  Channel<T> _in;
  Channel<T> _out1, _out2;

public:
  Tee(Channel<T> in, Channel<T> out1 = make_channel<T>(),
      Channel<T> out2 = make_channel<T>())
      : _in(std::move(in)), _out1(std::move(out1)), _out2(std::move(out2)) {}

  void loop() {
    while (is_running()) {
      std::optional<T> item = _in->pull();
      if (!item)
        continue;
      _out1->push({*item}); // copy
      _out2->push(std::move(*item));
    }
  }

  Channel<T> out1() const { return _out1; }
  Channel<T> out2() const { return _out2; }
  Channel<T> in() const { return _in; }

  virtual std::thread start() override { return std::thread(&Tee::loop, this); }
};
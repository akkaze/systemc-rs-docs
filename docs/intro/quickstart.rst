快速开始
========

最小模型：方法进程
------------------

``examples/hello.rs`` 注册一个方法进程，在仿真开始时打印时间戳：

.. code-block:: rust

   use systemc_rs::{Module, Simulator, Time};

   fn main() {
       let hello = Module::new("helloworld");
       hello.method("say_hello", &[], false, || {
           println!(">>> {} - hello from Rust", Simulator::time_stamp());
       });

       Simulator::run(Time::from_ns(1.0));
       Simulator::stop();
   }

.. code-block:: bash

   cargo run --example hello

.. code-block:: text

   >>> 0 s - hello from Rust
   Info: /OSCI/SystemC: Simulation stopped by user.

带时钟、复位与 VCD 的计数器
---------------------------

``examples/counter.rs`` 在时钟上升沿计数，并把波形写入 ``counter.vcd``：

.. code-block:: rust

   use systemc_rs::{Clock, Module, Signal, Simulator, Time, TraceFile};

   fn main() {
       let clock = Clock::new("clock", Time::from_ns(10.0));
       let reset = Signal::<bool>::with_initial("reset", true);
       let enable = Signal::<bool>::with_initial("enable", true);
       let count = Signal::<u32>::new("count");

       let counter = Module::new("counter");
       counter.method("increment", &[clock.posedge_event()], true, {
           let reset = reset.clone();
           let enable = enable.clone();
           let count = count.clone();
           move || {
               if reset.read() {
                   count.write(0);
               } else if enable.read() {
                   count.write(count.read().wrapping_add(1));
               }
           }
       });

       let trace = TraceFile::new("counter");
       trace.trace_clock(&clock, "clock");
       trace.trace(&reset, "reset");
       trace.trace(&enable, "enable");
       trace.trace(&count, "count");

       Simulator::run(Time::from_ns(25.0));
       reset.write(false);
       Simulator::run(Time::from_ns(100.0));
       println!("final count = {}", count.read());
   }

.. code-block:: bash

   cargo run --example counter
   # 用 GTKWave 查看波形
   gtkwave counter.vcd

关键约定
--------

* **写信号在下一个 delta 周期生效**：``write`` 之后立即 ``read`` 仍得到旧值，
  这与 SystemC 语义一致。
* **``dont_initialize = true``** 表示进程不在 0 时刻额外执行一次，只由敏感事件
  触发；对时钟上升沿采样的逻辑应当设为 ``true``。
* **结构必须在第一次 ``Simulator::run`` 之前建立**：信号、时钟、模块和进程注册
  都属于 elaboration 阶段。
* **一个进程只能进行一次完整仿真**：SystemC 内核状态是进程级单例，测试中请把
  一次仿真放在一个测试进程里。

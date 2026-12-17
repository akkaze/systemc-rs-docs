示例
====

仓库中的示例都可以独立运行：

.. list-table::
   :header-rows: 1
   :widths: 26 34 40

   * - 示例
     - 命令
     - 演示内容
   * - ``hello``
     - ``cargo run --example hello``
     - 方法进程、时间戳、``sc_stop``
   * - ``counter``
     - ``cargo run --example counter``
     - 时钟、复位、方法进程、VCD 追踪
   * - ``tlm_lt``
     - ``cargo run --example tlm_lt``
     - TLM-2.0 阻塞传输：Rust 目标端内存 + Rust 发起端读写
   * - ``rtl_ports``
     - ``cargo run --example rtl_ports``
     - 端口互连、时序逻辑、FIFO 缓冲
   * - ``tlm1_analysis``
     - ``cargo run --example tlm1_analysis``
     - TLM-1 analysis 发布/订阅与 quantum keeper
   * - ``pipeline``
     - ``cargo run --example pipeline``
     - 三级时序流水线与端口互连
   * - ``fifo_producer_consumer``
     - ``cargo run --example fifo_producer_consumer``
     - FIFO 背压与阻塞握手
   * - ``interop``
     - ``cargo run --example interop --features interop-example``
     - Rust 主程序与 C++ SystemC 模型双向互操作（LT/AT、端口与信号）

``counter`` 的输出（截选）：

.. code-block:: text

   Info: (I703) tracing timescale unit set: 1 fs (counter.vcd)
   @30 ns count = 0
   @40 ns count = 1
   @50 ns count = 2
   ...
   @120 ns count = 9
   final count = 10 at 125 ns

VCD 文件默认写出到当前工作目录，文件名由 ``TraceFile::new("counter")`` 指定。
``TraceFile`` 在离开作用域时关闭文件并刷新，因此需要让它存活到仿真结束：

.. code-block:: rust

   let trace = TraceFile::new("counter");   // 不要提前 drop
   trace.trace(&count, "count");
   Simulator::run(Time::from_ns(100.0));
   // trace 在此处析构，波形落盘

线程进程与等待
--------------

``SC_THREAD`` 适合描述时序行为，可以在回调中等待时间或事件：

.. code-block:: rust

   use systemc_rs::{Event, Module, Simulator, Time};

   let wake = Event::new("wake");
   let logger = Module::new("logger");
   logger.thread("waiter", &[], move || {
       systemc_rs::wait(Time::from_ns(10.0));       // 等到 10ns
       wake.notify_delayed(Time::from_ns(5.0));    // 15ns 触发
       systemc_rs::wait_event(wake);               // 等到 15ns
       println!("woke at {}", Simulator::time_stamp());
   });

   Simulator::run(Time::from_ns(50.0));

等待函数只能在 ``Module::thread`` 的回调内调用；在方法进程里调用会触发
SystemC 的运行时错误。

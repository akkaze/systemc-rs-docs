计数器：时钟、复位与波形
========================

完整代码：``systemc-rs/examples/counter.rs``。

建模目标
--------

一个 10 ns 时钟驱动的计数器：

* ``reset = true`` 时清零；
* ``reset = false`` 后每个上升沿加一；
* 需要观察波形，并在不同时间段切换复位。

.. code-block:: rust
   :caption: examples/counter.rs

   use systemc_rs::{Clock, Module, Signal, Simulator, Time, TraceFile};

   fn main() {
       let clock = Clock::new("clock", Time::from_ns(10.0));
       let reset = Signal::<bool>::with_initial("reset", true);
       let count = Signal::<u32>::new("count");

       let counter = Module::new("counter");
       counter.method("increment", &[clock.posedge_event()], true, {
           let (reset, count) = (reset.clone(), count.clone());
           move || {
               if reset.read() {
                   count.write(0);
               } else {
                   count.write(count.read().wrapping_add(1));
               }
           }
       });

       let mut trace = TraceFile::create_vcd("counter.vcd");
       trace.signal("reset", &reset);
       trace.signal("count", &count);
       trace.clock("clock", &clock);
       trace.open();

       Simulator::run(Time::from_ns(25.0));
       reset.write(false);
       Simulator::run(Time::from_ns(100.0));
       trace.close();

       println!("count = {}", count.read());
   }

逐段讲解
--------

**1. 时钟与静态敏感表**

``Clock::new`` 创建周期 10 ns、占空比 50% 的时钟。``posedge_event`` 对应
``sc_clock::pos``，只在上升沿触发。``dont_initialize = true`` 避免 elaboration
结束时额外执行一次。

**2. 信号所有权**

``Signal::clone`` 只复制句柄，指向同一个 ``sc_signal``。因此闭包内外的
``reset`` / ``count`` 是同一硬件对象，而不是值拷贝。

**3. 为什么先运行 25 ns**

25 ns 内包含两个上升沿（10 ns、20 ns），复位保持有效；25 ns 不在上升沿上，
此时写 ``reset = false`` 不会被截断。之后 100 ns 覆盖 10 个上升沿。

**4. 波形追踪**

``TraceFile`` 必须在 ``open`` 之前注册完所有变量。VCD 文件可以直接用
GTKWave 打开：

.. code-block:: bash

   gtkwave counter.vcd

时序对照表
----------

.. list-table::
   :header-rows: 1
   :widths: 20 20 20 40

   * - 时间
     - 时钟沿
     - reset
     - 说明
   * - 10 ns
     - 上升
     - 1
     - count ← 0
   * - 20 ns
     - 上升
     - 1
     - count ← 0
   * - 25 ns
     - 无
     - 1 → 0
     - 主程序释放复位
   * - 30 ns
     - 上升
     - 0
     - count ← 1
   * - 120 ns
     - 上升
     - 0
     - count ← 10

常见错误
--------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - 现象
     - 原因与修复
   * - ``signal must exist before sc_start``
     - 在仿真推进后又创建了信号；把结构移到 ``run`` 之前
   * - 进程从未执行
     - 敏感表为空且没有 ``wait``；检查是否忘记时钟事件
   * - 读到的计数少一次
     - 在 update 之前采样；延后一个 delta 或时钟沿再读
   * - ``time resolution must be set before any module is created``
     - ``set_time_resolution`` 调用太晚

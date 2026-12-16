VCD 波形追踪
============

``TraceFile`` 对应 ``sc_trace_file``，析构时关闭文件并刷盘。

使用
----

.. code-block:: rust

   use systemc_rs::{Clock, Signal, Time, TraceFile};

   let clock = Clock::new("clock", Time::from_ns(10.0));
   let count = Signal::<u32>::new("count");

   let trace = TraceFile::new("counter");   // 生成 counter.vcd
   trace.trace_clock(&clock, "clock");
   trace.trace(&count, "count");

   // 让 trace 活到仿真结束
   Simulator::run(Time::from_ns(100.0));

要点
----

* 时间刻度固定为 1 fs，与内核时间精度无关；
* ``trace`` 接受任意实现了 ``SignalValue`` 的信号；
* 追踪文件不要提前 ``drop``，否则后续波形不会被记录；
* 追踪同样是结构操作，必须在第一次 ``Simulator::run`` 之前建立。

可用工具
--------

``counter.vcd`` 可以用 GTKWave、Surfer 或任何 VCD 查看器打开：

.. code-block:: bash

   gtkwave counter.vcd

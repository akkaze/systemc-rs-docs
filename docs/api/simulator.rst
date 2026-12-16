仿真控制
========

``Simulator`` 没有实例状态，全部是关联函数。SystemC 内核是进程级单例，因此
一个进程只能完成一次完整仿真。

时间推进
--------

.. code-block:: rust

   Simulator::run(Time::from_ns(100.0));   // 推进 100ns
   Simulator::run_delta();                 // 只推进一个 delta 周期

生命周期控制
------------

.. code-block:: rust

   Simulator::pause();     // 暂停，可再次 run 继续
   Simulator::stop();      // 请求结束仿真
   Simulator::is_running();

``is_running`` 的语义需要留意：在 ``sc_start`` 返回后它通常仍为 ``true``，
只有调用过 ``stop`` 之后才变为 ``false``。不要用它判断“本次 ``run`` 是否
已经结束”，需要判断时用返回值或自行记录时间。

查询
----

.. code-block:: rust

   Simulator::now();               // 当前仿真时间（Time）
   Simulator::time_stamp();        // "10 ns"
   Simulator::delta_count();       // 当前时刻累计 delta 数
   Simulator::version();           // 例如 "3.0.3-Accellera"
   Simulator::time_resolution();   // 全局时间精度

时间精度
--------

.. code-block:: rust

   // 必须在创建任何 Time / 信号 / 时钟之前调用
   Simulator::set_time_resolution(Time::from_ps(1.0));

默认精度通常为 1 ps；VCD 追踪使用 1 fs 的时间刻度，与内核精度相互独立。

线程等待函数
------------

以下自由函数只能在 ``Module::thread`` 的回调内调用：

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 函数
     - 语义
   * - ``wait(time)``
     - 等待指定时长
   * - ``wait_event(event)``
     - 等待事件
   * - ``wait_timeout(event, timeout)``
     - 等待事件或超时，返回 ``bool``
   * - ``wait_delta(cycles)``
     - 等待若干 delta 周期

单仿真约束
----------

.. code-block:: rust

   #[test]
   fn one_simulation_per_process() {
       // 所有断言都放在同一个测试进程内的一次仿真里
   }

如果需要在多个场景间切换，请用多个测试可执行文件（每个集成测试文件是独立
进程）或独立的小程序，而不是在同一进程里反复 ``sc_start``。

模块与进程
==========

``Module`` 对应 ``sc_module``，负责注册方法进程与线程进程。每个 Rust 回调都由
一个独立的 SystemC 子模块承载，因此可以动态注册任意数量的进程。

创建
----

.. code-block:: rust

   let counter = Module::new("counter");
   counter.name();   // "counter"

方法进程（``SC_METHOD``）
-------------------------

.. code-block:: rust

   counter.method(
       "increment",                       // 进程名
       &[clock.posedge_event()],          // 静态敏感表
       true,                              // dont_initialize
       move || { /* 每个上升沿执行一次 */ },
   );

* 回调是 ``FnMut()``，可以持有可变状态，但更推荐通过 ``Signal`` 共享状态；
* ``sensitivity`` 为空且 ``dont_initialize = false`` 时，进程在 0 时刻执行一次；
* 方法进程不能被 ``wait`` 挂起。

线程进程（``SC_THREAD``）
-----------------------------

.. code-block:: rust

   counter.thread("stimulus", &[], move || {
       reset.write(true);
       systemc_rs::wait(Time::from_ns(25.0));
       reset.write(false);
       systemc_rs::wait(Time::from_ns(100.0));
       Simulator::stop();
   });

线程回调中可以调用：

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 函数
     - 语义
   * - ``wait(time)``
     - 等待指定时长
   * - ``wait_event(event)``
     - 等待事件触发
   * - ``wait_timeout(event, time)``
     - 等待事件或超时，返回是否被事件唤醒
   * - ``wait_delta(n)``
     - 等待 ``n`` 个 delta 周期

线程回调返回即表示该线程结束，不会自动重启。

生命周期
--------

* 模块与进程必须在第一次 ``Simulator::run`` 之前注册完毕；
* 进程承载的子模块与仿真进程同生命周期，不提供显式释放；
* 回调中的 panic 会被捕获（不允许跨 C++ 栈展开），随后请求 ``sysc_stop``，
  仿真结束。

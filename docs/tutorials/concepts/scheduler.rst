调度器与 delta cycle
====================

SystemC 不是按“时钟周期”推进的模拟器，而是一个离散事件调度器。理解它的
三个阶段，是写出正确 RTL 与 TLM 模型的前提。

一个 delta cycle 的三个阶段
---------------------------

.. list-table::
   :header-rows: 1
   :widths: 18 45 37

   * - 阶段
     - 发生什么
     - Rust 侧的可观察行为
   * - evaluate
     - 所有就绪的 ``SC_METHOD`` / ``SC_THREAD`` 依次执行
     - 闭包被调用；``Signal::write`` 只写“下一值”
   * - update
     - 通道提交挂起的更新（``request_update``）
     - 信号新值生效；FIFO 可读计数刷新
   * - delta notification
     - 值变化事件、delta 事件触发新的进程
     - 敏感表匹配的进程进入下一轮 evaluate

只有当前时间没有任何进程可运行时，仿真时间才前进到下一个事件时刻。

对信号读写的影响
----------------

.. code-block:: rust

   let a = Signal::<u32>::with_initial("a", 1);
   let b = Signal::<u32>::new("b");

   // 在某个 SC_METHOD 中：
   b.write(a.read() + 1);   // 读到的是 a 的当前值
   assert_eq!(b.read(), 0); // 同一 evaluate 阶段仍读到旧值
   // update 之后 b.read() 才是 2

因此：

* **不要在同一进程内写完立刻断言新值**；
* 采样时序逻辑的结果，应放到下一个 delta 或下一个时钟沿之后；
* ``Simulator::run_delta()`` 会推进一个完整 delta cycle，适合做单元级检查。

对 FIFO 的影响
--------------

``tlm_fifo`` 的 ``put`` 只登记写入并请求更新，可读计数在 update 阶段刷新：

.. code-block:: rust

   fifo.write(10);
   fifo.write(20);
   wait(Time::from_ns(1.0));          // 跨过 update 阶段
   assert_eq!(fifo.num_available(), 2);

.. note::

   ``read`` / ``get`` 是阻塞语义，不需要手动等待 update；只有
   ``num_available`` / ``nb_read`` 这类“立即查询”才受 update 时机影响。

时间推进与停止
--------------

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - 调用
     - 行为
   * - ``Simulator::run(t)``
     - 从当前时间推进 ``t``；可能提前被 ``stop`` 截断
   * - ``Simulator::run_delta()``
     - 只推进一个 delta cycle
   * - ``Simulator::stop()``
     - 在当前 delta cycle 结束后停止
   * - ``Simulator::pause()``
     - 暂停，可用 ``run`` 继续
   * - ``wait(t)``
     - 线程让出，直到 ``t`` 之后（或进程被杀）
   * - ``wait_delta(n)``
     - 线程让出 ``n`` 个 delta cycle

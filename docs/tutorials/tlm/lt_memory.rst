LT 内存模型与时间解耦
=====================

完整代码：``systemc-rs/examples/tlm_lt.rs``、``examples/tlm1_analysis.rs``。

LT（Loosely Timed）模型只关心事务功能和总延迟，不关心每个时钟周期。
它通常由三部分组成：通用负载、目标端延迟、发起端时间解耦。

1. 目标端：接收事务并给出延迟
-------------------------------

.. code-block:: rust

   let target = TlmTarget::new("mem");
   target.on_b_transport(|txn: TransactionRef<'_>, delay: &mut Time| {
       // 按 txn.command() / txn.address() / txn.data() 完成读写
       txn.set_response(Response::Ok);
       *delay = *delay + Time::from_ns(10.0);
   });

``delay`` 是 SystemC 的 ``sc_time`` 注解：目标端把本次访问的耗时写回去，
发起端决定何时、如何消耗这段延迟。

2. 发起端：直接等待（不解耦）
-----------------------------

.. code-block:: rust

   let mut delay = Time::ZERO;
   initiator.b_transport(&mut txn, &mut delay);
   wait(delay);   // 发起端自己等待，绝对时间与目标端一致

这是最简单的 LT 用法，仿真时间精确，但每个事务都会触发调度切换。

3. 发起端：quantum keeper 解耦
------------------------------

当处理器模型一次要发出大量事务时，可以把延迟先累加在本地，超过量子再同步：

.. code-block:: rust

   let keeper = QuantumKeeper::new();
   keeper.set_global_quantum(Time::from_ns(100.0));

   // 在 SC_THREAD 中执行：inc 超过量子时也会隐式同步
   keeper.reset();
   for _ in 0..10 {
       let mut delay = Time::ZERO;
       initiator.b_transport(&mut txn, &mut delay);
       keeper.inc(delay);            // 本地累加，不一定立即让出
   }
   keeper.sync();                    // 一次性同步回调度器

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - 方法
     - 作用
   * - ``QuantumKeeper::new()``
     - 创建 keeper，使用前设置全局量子
   * - ``set_global_quantum(Time)``
     - 设置允许的最大本地偏移
   * - ``reset()``
     - 清零本地偏移（每个线程周期开始时调用）
   * - ``inc(Time)``
     - 累加延迟；超过量子时自动 ``sync``
   * - ``sync()``
     - 把本地时间同步回调度器，只能在 ``SC_THREAD`` 中调用
   * - ``local_time()``
     - 当前本地偏移
   * - ``current_time()``
     - 本地时间对应的绝对仿真时间

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - 方式
     - 适用场景
   * - ``wait(delay)``
     - 事务少、需要精确到每次访问的仿真时间
   * - ``QuantumKeeper::inc`` + ``sync``
     - 事务密集、追求 LT 仿真速度，允许一定时间松弛

4. 事务所有权
-------------

``Transaction`` 拥有数据缓冲；``TransactionRef`` 是回调内的借用视图：

.. code-block:: rust

   let mut txn = Transaction::write(0x100, vec![0xde, 0xad, 0xbe, 0xef]);
   txn.set_streaming_width(4);
   txn.set_dmi_allowed(true);

   initiator.b_transport(&mut txn, &mut delay);
   assert_eq!(txn.response(), Response::Ok);

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 字段
     - 说明
   * - ``command``
     - ``Read`` / ``Write`` / ``Ignore``
   * - ``address``
     - 目标端自定义寻址
   * - ``data`` / ``data_length``
     - Rust ``Vec<u8>`` 承载的有效载荷
   * - ``byte_enable``
     - 字节级掩码，长度与使能类型
   * - ``streaming_width``
     - 流式传输宽度
   * - ``response``
     - ``Ok`` / ``Incomplete`` / ``GenericError`` / ``AddressError`` 等

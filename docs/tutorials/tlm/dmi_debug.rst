DMI 与 debug transport
======================

DMI（Direct Memory Interface）让发起端绕过 TLM 事务路径，直接读写目标端内存，
适合取指、DMA 这类高频访问。

目标端：授予 DMI 区域
---------------------

.. code-block:: rust

   target.on_get_direct_mem_ptr(|txn: TransactionRef<'_>, dmi: &mut Dmi| {
       dmi.set_dmi_ptr(0x1000);       // 在 C++ 侧对应目标内存基址
       dmi.set_start_address(0);
       dmi.set_end_address(0x3ff);
       dmi.allow_read_write();
       dmi.set_read_latency(Time::from_ns(1.0));
       dmi.set_write_latency(Time::from_ns(1.0));
       true
   });

发起端：获取并使用
------------------

.. code-block:: rust

   let mut txn = Transaction::read(0x10, 4);
   let mut dmi = Dmi::new();
   if initiator.get_direct_mem_ptr(&mut txn, &mut dmi) {
       assert_eq!(dmi.start_address(), 0);
       assert_eq!(dmi.end_address(), 0x3ff);
       assert!(dmi.is_read_allowed());
       println!("DMI read latency = {:?}", dmi.read_latency());
   }

失效通知
--------

当目标端内存映射发生变化时，会调用发起端注册的失效回调：

.. code-block:: rust

   initiator.on_invalidate_dmi(|start, end| {
       println!("invalidate DMI range {start:#x}..{end:#x}");
       // 丢弃缓存的 DMI 指针
   });

debug transport
---------------

``transport_dbg`` 与 ``b_transport`` 使用相同负载，但**不能等待、不能改变
仿真状态**，用于调试器读写：

.. code-block:: rust

   target.on_transport_dbg(|txn: TransactionRef<'_>| {
       // 直接访问内存，不增加延迟、不触发事件
       txn.data_length()
   });

   let mut txn = Transaction::write(0x10, vec![1, 2, 3, 4]);
   let bytes = initiator.transport_dbg(&mut txn);
   assert_eq!(bytes, 4);

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 路径
     - 约束与用途
   * - ``b_transport``
     - 可等待、可累加延迟；正常 LT 建模
   * - ``nb_transport_fw/bw``
     - AT 状态机；不能阻塞
   * - ``transport_dbg``
     - 不等待、不产生时序；调试与检查
   * - DMI
     - 直接内存访问；必须处理失效通知

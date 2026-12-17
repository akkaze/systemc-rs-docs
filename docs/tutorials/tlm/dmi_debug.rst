DMI 与 debug transport
======================

DMI（Direct Memory Interface）让发起端绕过 TLM 事务路径，直接读写目标端内存，
适合取指、DMA 这类高频访问。它属于通用 TLM-2.0 机制，与模型由 Rust 还是 C++
实现无关。

授权与直接访存流程
------------------

.. figure:: /_static/diagrams/dmi_flow.svg
   :width: 100%
   :alt: DMI 授权、直接访存与失效流程

目标端：授予 DMI 区域
---------------------

``Dmi`` 使用公开字段描述授权区间、内存指针、权限与访问延迟。回调返回 ``true``
表示授权成功，返回 ``false`` 时发起端应回退到 ``b_transport``：

.. code-block:: rust

   let mut memory = vec![0u8; 0x400];
   target.on_get_direct_mem_ptr(move |txn: TransactionRef<'_>, dmi: &mut Dmi| {
       if txn.address() >= memory.len() as u64 {
           return false;
       }
       dmi.start_address = 0;
       dmi.end_address = memory.len() as u64 - 1;
       dmi.pointer = memory.as_mut_ptr();
       dmi.read_allowed = true;
       dmi.write_allowed = true;
       dmi.read_latency = Time::from_ns(1.0);
       dmi.write_latency = Time::from_ns(1.0);
       true
   });

发起端：获取并使用
------------------

``pointer`` 指向授权区间起点，地址偏移用 ``address - start_address`` 计算：

.. code-block:: rust

   let mut probe = Transaction::read(0x30, 4);
   let mut dmi = Dmi::default();
   if initiator.get_direct_mem_ptr(&mut probe, &mut dmi) {
       assert!(dmi.read_allowed && dmi.write_allowed);
       assert_eq!(dmi.start_address, 0);
       assert_eq!(dmi.end_address, 0x3ff);

       unsafe {
           let payload = [0x11u8, 0x22, 0x33, 0x44];
           std::ptr::copy_nonoverlapping(payload.as_ptr(), dmi.pointer.add(0x30), 4);
       }
   }

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 字段
     - 含义
   * - ``start_address`` / ``end_address``
     - 授权的闭区间，越界访问属于未定义行为
   * - ``pointer``
     - 直接访问指针，指向 ``start_address``
   * - ``read_allowed`` / ``write_allowed``
     - 读写权限，由目标端授权决定
   * - ``read_latency`` / ``write_latency``
     - 命中时的近似延迟，可由发起端按需累加

.. warning::

   ``Dmi::pointer`` 的生命周期由目标端决定。不要把它保存到仿真结束后，也不要在
   收到失效通知后继续使用。

失效通知
--------

当目标端内存映射发生变化时，会调用发起端注册的失效回调：

.. code-block:: rust

   initiator.on_invalidate_dmi(|start, end| {
       println!("invalidate DMI range {start:#x}..={end:#x}");
       // 丢弃缓存的 DMI 指针，重新申请或回退到 b_transport
   });

debug transport
---------------

``transport_dbg`` 与 ``b_transport`` 使用相同负载，但**不能等待、不能改变
仿真状态**，用于调试器读写：

.. code-block:: rust

   target.on_transport_dbg(|txn: TransactionRef<'_>| {
       // 直接访问内存，不增加延迟、不触发事件
       txn.data_length() as u32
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

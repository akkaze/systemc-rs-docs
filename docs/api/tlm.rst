TLM-2.0
=======

``systemc_rs::tlm`` 提供 TLM-2.0 的套接字、通用负载与三种传输方式：

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - 能力
     - 说明
   * - 阻塞传输（LT）
     - ``b_transport``：目标端在调用返回前完成读写，延迟通过 ``&mut Time`` 累加
   * - 非阻塞传输（AT）
     - ``nb_transport_fw`` / ``nb_transport_bw``：阶段推进与 ``Sync`` 返回码
   * - DMI
     - ``get_direct_mem_ptr`` 授权、``invalidate_dmi`` 失效通知
   * - Debug transport
     - ``transport_dbg``，返回实际传输字节数
   * - 通用负载
     - 命令、地址、数据、字节使能、streaming width、响应状态

.. figure:: /_static/diagrams/tlm_classes.svg
   :width: 100%
   :alt: TlmInitiator、TlmTarget 与 Transaction 的 UML 类型关系

   发起端拥有事务并调用传输接口；目标端通过回调接收借用的 ``TransactionRef``。

发起端与目标端
--------------

* ``TlmTarget`` 承载 ``tlm_target_socket``，实现前向接口回调；
* ``TlmInitiator`` 承载 ``tlm_initiator_socket``，实现后向接口回调；
* ``TlmInitiator::bind(&target)`` 完成绑定，必须在第一次推进仿真之前调用。

LT 示例
-------

.. code-block:: rust

   use std::cell::RefCell;
   use std::rc::Rc;

   use systemc_rs::tlm::{
       Command, Response, TlmInitiator, TlmTarget, Transaction, TransactionRef,
   };
   use systemc_rs::{Module, Simulator, Time};

   let memory = Rc::new(RefCell::new(vec![0u8; 256]));
   let target = TlmTarget::new("mem");

   target.on_b_transport({
       let memory = memory.clone();
       move |mut txn: TransactionRef<'_>, delay: &mut Time| {
           let start = txn.address() as usize;
           let length = txn.data_length();
           let mut memory = memory.borrow_mut();
           if start + length > memory.len() {
               txn.set_response(Response::AddressError);
               return;
           }
           match txn.command() {
               Command::Write => {
                   memory[start..start + length].copy_from_slice(txn.data())
               }
               Command::Read => txn
                   .data_mut()
                   .copy_from_slice(&memory[start..start + length]),
               Command::Ignore => {}
           }
           txn.set_response(Response::Ok);
           *delay = *delay + Time::from_ns(10.0);
       }
   });

   let initiator = TlmInitiator::new("cpu");
   initiator.bind(&target);

   let stimulus = Module::new("stimulus");
   stimulus.thread("run", &[], move || {
       let mut write = Transaction::write(0x10, vec![0xde, 0xad, 0xbe, 0xef]);
       let mut delay = Time::ZERO;
       initiator.b_transport(&mut write, &mut delay);

       let mut read = Transaction::read(0x10, 4);
       let mut delay = Time::ZERO;
       initiator.b_transport(&mut read, &mut delay);
       assert_eq!(read.data(), &[0xde, 0xad, 0xbe, 0xef]);
       Simulator::stop();
   });

   Simulator::run(Time::from_ns(100.0));

负载
----

``Transaction`` 由发起端拥有，内部持有 Rust 的 ``Vec<u8>`` 数据缓冲区，调用传输
接口前自动把指针同步给 C++ 负载：

.. code-block:: rust

   let mut txn = Transaction::write(0x1000, vec![1, 2, 3, 4]);
   txn.set_byte_enable(vec![0b1111]);
   txn.set_streaming_width(2);

回调中拿到的是借用的 ``TransactionRef<'a>``，生命周期限定在本次调用内，可以用
``data()`` / ``data_mut()`` 访问目标端或发起端的内存。

非阻塞传输
----------

.. code-block:: rust

   use systemc_rs::tlm::{Phase, Sync};

   target.on_nb_transport_fw(move |txn, phase, delay| {
       match *phase {
           Phase::BeginReq => {
               // 处理请求，直接推进到 END_REQ
               *phase = Phase::EndReq;
               *delay = *delay + Time::from_ns(2.0);
               Sync::Updated
           }
           Phase::EndReq => Sync::Accepted,
           _ => Sync::Completed,
       }
   });

   initiator.on_nb_transport_bw(move |txn, phase, delay| {
       // 目标端通过后向路径回送响应
       Sync::Completed
   });

   let mut txn = Transaction::read(0x10, 4);
   let mut phase = Phase::BeginReq;
   let mut delay = Time::ZERO;
   let sync = initiator.nb_transport_fw(&mut txn, &mut phase, &mut delay);

DMI 与 Debug
------------

.. code-block:: rust

   target.on_get_direct_mem_ptr({
       let memory = memory.clone();
       move |_txn, dmi| {
           let mut memory = memory.borrow_mut();
           *dmi = Dmi {
               start_address: 0,
               end_address: (memory.len() - 1) as u64,
               pointer: memory.as_mut_ptr(),
               read_allowed: true,
               write_allowed: true,
               read_latency: Time::from_ns(1.0),
               write_latency: Time::from_ns(1.0),
           };
           true
       }
   });

   target.on_transport_dbg(|mut txn| {
       let length = txn.data_length();
       // 直接搬运数据……
       length as u32
   });

   initiator.on_invalidate_dmi(|start, end| {
       // 目标端内存布局变化，之前的 DMI 指针失效
   });

约束
----

* 套接字宽度固定为 32 位，与 SystemC 默认值一致；
* 传输必须发生在仿真时间推进之后（例如在 ``Module::thread`` 中），绑定则必须在
  ``Simulator::run`` 之前；
* ``TransactionRef`` 不允许保存到回调之外，数据指针由发起端或目标端持有；
* 目前只包装了通用负载（GP），扩展（``tlm_extension``）与自定义协议尚未暴露。

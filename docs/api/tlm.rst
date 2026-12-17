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

自定义扩展
----------

``Transaction`` 与 ``TransactionRef`` 支持按 Rust 类型区分的扩展：

* ``set_extension<T: Clone + 'static>(value)``：设置或替换扩展；
* ``extension::<T>()`` / ``extension_mut::<T>()``：读取扩展；
* ``remove_extension::<T>()``：移除并释放扩展。

一个负载可以同时携带多种扩展。扩展值由负载拥有，在 GP 深拷贝时通过 ``Clone``
复制。实现使用已注册的 shim ``tlm_extension`` 容器，不会为每个 Rust 类型生成独立的
C++ ``T::ID``；既有 C++ 扩展类型需要显式适配，不能按 Rust ``TypeId`` 自动互认。

原生 ``tlm_extension<T>`` 则必须在 C++ 编译单元中定义并实现 ``clone()`` /
``copy_from()``。C++ 适配层可包含 ``systemc_tlm_extension.hpp``，通过
``get_native_extension<T>()`` / ``set_native_extension()`` 使用真实 ``T::ID``。

Rust 可为扩展中的 C 布局数据实现 ``NativeExtension``，再调用
``native_extension::<T>()`` / ``native_extension_mut::<T>()`` 取得借用视图。该视图不拥有
C++ 对象；可变视图直接写回原生数据，创建、释放和深拷贝仍由 C++ 负责。

自定义协议
----------

``CustomProtocol`` 通过协议 ID 和 Rust 标记类型隔离不同协议；
``CustomTransaction`` 提供地址、数据和 ``metadata``，``CustomPhase`` 保存协议自定义的
数值相位。``CustomTlmInitiator<P>`` 与 ``CustomTlmTarget<P>`` 支持 LT 和 AT，
不同标记类型无法在 Rust API 中误绑定，C ABI 也会检查协议 ID。

这里的 socket 使用独立的 shim payload / ``unsigned int`` phase 类型，不是默认 GP。
协议 ID 只用于 C ABI 误绑定检查，不代表原生 C++ 类型身份，Rust 标记也不会生成新的
traits。已有 C++ 自定义协议若采用其它 C++ 类型，仍需在门面层显式适配。

完整示例见 :doc:`/tutorials/tlm/custom`。

约束
----

* 套接字宽度固定为 32 位，与 SystemC 默认值一致；
* 传输必须发生在仿真时间推进之后（例如在 ``Module::thread`` 中），绑定则必须在
  ``Simulator::run`` 之前；
* ``TransactionRef`` 不允许保存到回调之外，数据指针由发起端或目标端持有。

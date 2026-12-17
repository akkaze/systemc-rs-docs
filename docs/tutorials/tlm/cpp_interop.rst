与 C++ SystemC 模块互操作
=========================

完整示例：``systemc-rs/examples/interop.rs`` 与 ``examples/interop/cpp_model.cpp``；
自动验证：``systemc-rs/tests/interop.rs``。示例覆盖 LT、AT、DMI、debug transport
与 quantum keeper。

已有的 C++ 模型（无论是自研还是第三方 IP）不需要改造成 Rust：Rust 主程序创建它、
按层次名绑定端口和套接字，然后双方在同一个 SystemC 调度器里运行。顶层入口始终是
Rust 的 ``main``，C++ 模型只是被链接进同一个二进制的普通 ``sc_module``。

为什么按层次名绑定
------------------

C++ 对象的指针无法安全地跨 FFI 传递，但 SystemC 维护着一棵全局对象树。
互操作层因此只传一个层次名字符串：

#. ``sc_core::sc_find_object(path)`` 在对象树中查找；
#. 按目标类型做 ``dynamic_cast`` 校验；
#. 用标准的 ``bind`` 建立连接。

.. figure:: /_static/diagrams/interop_flow.svg
   :width: 100%
   :alt: Rust 与 C++ 模块的绑定与事务流程

   绑定发生在 elaboration 阶段；事务在 ``Simulator::run`` 之后由调度器驱动。

绑定 API 一览
-------------

.. list-table::
   :header-rows: 1
   :widths: 26 30 26 18

   * - Rust 对象
     - 目标 C++ 类型
     - 方法
     - 返回
   * - ``Signal<T>``
     - ``sc_in<T>`` / ``sc_out<T>`` / ``sc_inout<T>``
     - ``bind_external_port(path)``
     - ``BindStatus``
   * - ``Port<T>``
     - ``sc_signal<T>``
     - ``bind_external_signal(path)``
     - ``BindStatus``
   * - ``Clock``
     - ``sc_in<bool>``
     - ``bind_external_port(path)``
     - ``BindStatus``
   * - ``TlmInitiator``
     - ``tlm_target_socket<>`` 及其派生类
     - ``bind_external(path)``
     - ``BindStatus``
   * - ``TlmTarget``
     - ``tlm_initiator_socket<>`` 及其派生类
     - ``bind_external(path)``
     - ``BindStatus``

``T`` 支持 ``bool``、``i32``、``u32``、``i64``、``u64``、``f32``、``f64``。
``tlm_utils::simple_target_socket`` 等派生类同样可以直接绑定。

最小示例
--------

C++ 侧只需要导出工厂函数，模型本身仍是普通的 ``sc_module``：

.. code-block:: cpp

   class example_target : public sc_core::sc_module,
                          public tlm::tlm_fw_transport_if<> {
    public:
     tlm::tlm_target_socket<> target;
     sc_core::sc_in<bool> clk;
     sc_core::sc_out<uint32_t> value;

     explicit example_target(sc_core::sc_module_name name)
         : sc_core::sc_module(name),
           target("target"),
           clk("clk"),
           value("value") {
       target.bind(*this);
       SC_THREAD(run);
     }
     // b_transport / nb_transport_fw / get_direct_mem_ptr / transport_dbg
   };

   extern "C" void* sysc_example_target_new(const char* name) {
     return new example_target(name);
   }

Rust 侧在第一次推进仿真之前完成创建与绑定：

.. code-block:: rust

   // 1. C++ 模型（elaboration 阶段创建）
   let target = unsafe { sysc_example_target_new(cstr("cpp_mem").as_ptr()) };
   assert!(!target.is_null());

   // 2. 端口与信号
   let clock = Clock::new("clk", Time::from_ns(10.0));
   let value = Signal::<u32>::new("cpp_value");
   assert_eq!(clock.bind_external_port("cpp_mem.clk"), BindStatus::Ok);
   assert_eq!(value.bind_external_port("cpp_mem.value"), BindStatus::Ok);

   // 3. 套接字
   let initiator = TlmInitiator::new("rust_cpu");
   assert_eq!(initiator.bind_external("cpp_mem.target"), BindStatus::Ok);

   // 4. 运行仿真
   Simulator::run(Time::from_ns(100.0));

LT：双向阻塞传输
----------------

Rust 发起端调用 C++ 目标端，延迟由目标端写回：

.. code-block:: rust

   let mut txn = Transaction::write(0x20, vec![0xde, 0xad, 0xbe, 0xef]);
   let mut delay = Time::ZERO;
   initiator.b_transport(&mut txn, &mut delay);
   assert_eq!(txn.response(), Response::Ok);
   assert_eq!(delay, Time::from_ns(10.0));

反方向由 C++ 发起端调用 Rust 目标端，只需注册 ``on_b_transport``：

.. code-block:: rust

   let target = TlmTarget::new("rust_mem");
   target.on_b_transport(|mut txn: TransactionRef<'_>, delay: &mut Time| {
       let address = txn.address() as usize;
       if txn.command() == Command::Write {
           memory[address..address + txn.data().len()].copy_from_slice(txn.data());
       } else {
           txn.data_mut().copy_from_slice(&memory[address..address + txn.data().len()]);
       }
       txn.set_response(Response::Ok);
       *delay = *delay + Time::from_ns(5.0);
   });
   assert_eq!(target.bind_external("cpp_cpu.initiator"), BindStatus::Ok);

DMI：直接访存授权
-----------------

DMI（Direct Memory Interface）让发起端拿到目标端内存的裸指针，后续读写绕过
``b_transport``。互操作层把 C++ 目标端的 ``tlm_dmi`` 原样映射成 ``Dmi``，
不复制、不中转：

.. figure:: /_static/diagrams/interop_dmi_flow.svg
   :width: 100%
   :alt: DMI 授权、直接访存与失效流程

.. code-block:: rust

   let mut probe = Transaction::read(0x30, 4);
   let mut dmi = Dmi::default();
   assert!(initiator.get_direct_mem_ptr(&mut probe, &mut dmi));
   assert!(dmi.read_allowed && dmi.write_allowed);

   // pointer 指向授权区间起点，偏移用 address - start_address 计算
   unsafe {
       let payload = [0x11u8, 0x22, 0x33, 0x44];
       std::ptr::copy_nonoverlapping(payload.as_ptr(), dmi.pointer.add(0x30), 4);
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
     - 读写权限，由目标端的 ``allow_read_write()`` 等决定
   * - ``read_latency`` / ``write_latency``
     - 命中时的近似延迟，可交给 quantum keeper 累加

目标端收回授权时，C++ 的 ``invalidate_dmi`` 会调到 Rust 回调：

.. code-block:: rust

   initiator.on_invalidate_dmi(|start, end| {
       // 丢弃缓存的 dmi.pointer，重新申请或回退到 b_transport
       println!("DMI 失效：{start:#x}..={end:#x}");
   });

debug transport 不推进仿真时间，适合调试器、寄存器检查与快照：

.. code-block:: rust

   let mut dbg = Transaction::read(0x30, 4);
   let transferred = initiator.transport_dbg(&mut dbg);
   assert_eq!(transferred, 4);
   assert_eq!(dbg.data(), &[0x11, 0x22, 0x33, 0x44]);

.. warning::

   ``Dmi::pointer`` 的生命周期由 C++ 目标端决定。不要把它保存到仿真结束后，
   也不要在 ``on_invalidate_dmi`` 之后继续使用。

用 QuantumKeeper 做时间解耦
------------------------------------

处理器模型一次发出大量 LT 事务时，不必每个事务都让出调度器。``QuantumKeeper``
把目标端返回的延迟先累加在本地，超过全局量子后再统一同步：

.. code-block:: rust

   use systemc_rs::tlm::QuantumKeeper;

   let keeper = QuantumKeeper::new();
   keeper.set_global_quantum(Time::from_ns(200.0));

   // 必须在 SC_THREAD 中执行
   keeper.reset();
   for offset in 0..16u64 {
       let mut txn = Transaction::write(0x100 + offset, vec![offset as u8; 4]);
       let mut delay = Time::ZERO;
       initiator.b_transport(&mut txn, &mut delay);
       keeper.inc(delay);                   // 本地累加，超过量子会自动同步
   }
   println!("本地偏移 {}", keeper.local_time());
   keeper.sync();                           // 一次性同步回调度器

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - 方法
     - 作用
   * - ``QuantumKeeper::new()``
     - 创建 keeper，默认全局量子为 1 ns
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

.. tip::

   ``QuantumKeeper`` 与互操作无关，也可以用于纯 Rust 的 LT 模型。示例见
   ``systemc-rs/examples/tlm1_analysis.rs``。

AT：四阶段握手
--------------

AT 事务需要前向与后向两条路径。C++ 目标端收到 ``BEGIN_REQ`` 后可以立即回
``END_REQ``，再在稍后的时钟沿发出 ``BEGIN_RESP``：

.. figure:: /_static/diagrams/interop_sequence.svg
   :width: 100%
   :alt: Rust 与 C++ 模块的 LT/AT 交互时序

Rust 侧发起 AT 请求并注册后向回调：

.. code-block:: rust

   initiator.on_nb_transport_bw(|_txn: TransactionRef<'_>, phase: &mut Phase, _delay| {
       match *phase {
           Phase::EndReq => { /* 请求已被接受 */ }
           Phase::BeginResp => { /* 此时读数据才有效 */ }
           _ => {}
       }
       Sync::Accepted
   });

   let mut txn = Transaction::read(0x20, 4);
   let mut phase = Phase::BeginReq;
   let mut delay = Time::ZERO;
   let sync = initiator.nb_transport_fw(&mut txn, &mut phase, &mut delay);
   assert_eq!(sync, Sync::Updated);
   assert_eq!(phase, Phase::EndReq);

   wait(Time::from_ns(35.0));
   assert_eq!(txn.response(), Response::Ok);
   assert_eq!(txn.data(), &[0xde, 0xad, 0xbe, 0xef]);

.. warning::

   按 TLM-2.0 语义，读数据在 ``BeginResp`` 之后才有效。不要在前向调用刚返回时
   就断言负载内容。

端口与信号的时序要求
--------------------

所有绑定都必须在第一次 ``Simulator::run`` 之前完成。原因与普通 Rust 对象相同：
SystemC 在 ``sc_start`` 时冻结层次结构并完成端口连接。

.. code-block:: rust

   let clock = Clock::new("clk", Time::from_ns(10.0));
   let value = Signal::<u32>::new("cpp_value");
   clock.bind_external_port("cpp_mem.clk");
   value.bind_external_port("cpp_mem.value");

   let stimulus = Module::new("stimulus");
   stimulus.thread("run", &[], move || {
       wait(Time::from_ns(50.0));
       assert!(value.read() > 0);   // C++ 模块在时钟沿驱动 sc_out
       Simulator::stop();
   });
   Simulator::run(Time::from_ns(100.0));

错误处理
--------

绑定失败不会 panic，而是返回 ``BindStatus``：

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - 状态
     - 含义
   * - ``BindStatus::Ok``
     - 绑定成功
   * - ``BindStatus::NotFound``
     - 对象树中没有该层次名，检查路径拼写与创建顺序
   * - ``BindStatus::WrongKind``
     - 对象存在但类型不匹配，例如把时钟绑到了 ``sc_out<uint32_t>``

构建与打包
----------

C++ 模型放在示例目录，由 ``build.rs`` 用 ``cc`` 编译。``systemc-sys`` 通过
``links = "systemc"`` 导出 ``DEP_SYSTEMC_INCLUDE``，下游构建脚本可以直接复用同一套
SystemC 头文件：

.. code-block:: rust

   // systemc-rs/build.rs
   let include = env::var("DEP_SYSTEMC_INCLUDE").expect("需要配套的 systemc-sys");
   cc::Build::new()
       .cpp(true)
       .std("c++17")
       .define("SC_DISABLE_API_VERSION_CHECK", None)
       .include(include)
       .file("examples/interop/cpp_model.cpp")
       .compile("systemc_rs_interop_example");

示例与测试通过 feature 开启，默认构建（以及下游依赖、docs.rs）不会编译 C++：

.. code-block:: bash

   cargo run --example interop --features interop-example
   cargo test --test interop --features interop-example

常见问题
--------

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - 现象
     - 处理
   * - ``NotFound``
     - 确认 C++ 模型已在绑定前创建，路径用点号连接父子名
   * - ``WrongKind``
     - 确认端口方向与值类型；``sc_out<T>`` 用 ``Signal<T>`` 绑定
   * - 运行时出现 ``sc_export instance has no interface``
     - C++ 发起端套接字没有绑定后向接口，让模块实现 ``tlm_bw_transport_if<>``
       并在构造中 ``initiator.bind(*this)``
   * - 绑定时 SystemC 报端口已绑定
     - 每个端口只能绑定一次；避免同时调用 Rust 侧 ``bind`` 与
       ``bind_external``

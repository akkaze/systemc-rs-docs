TLM-1 与时间解耦
================

TLM-1 FIFO
----------

``tlm::TlmFifo<T>`` 提供 ``tlm_fifo`` 的 put/get/peek 语义，与 RTL 的 ``Fifo``
共用底层通道：

.. code-block:: rust

   use systemc_rs::tlm::TlmFifo;
   use systemc_rs::{wait, Module, Simulator, Time};

   let fifo = TlmFifo::<u32>::new("tlm_fifo", 4);
   let producer = Module::new("producer");
   producer.thread("run", &[], move || {
       fifo.put(1);
       fifo.put(2);
       wait(Time::from_ns(1.0));
       assert_eq!(fifo.num_available(), 2);
       assert_eq!(fifo.peek(), 1);
       assert_eq!(fifo.get(), 1);
       assert_eq!(fifo.nb_get(), Some(2));
       assert!(fifo.nb_put(3));
       Simulator::stop();
   });

   Simulator::run(Time::from_ns(10.0));

Analysis 发布/订阅
------------------

``AnalysisPort<T>`` 对应 ``tlm_analysis_port``，``AnalysisSubscriber<T>`` 用 Rust
闭包实现 ``tlm_analysis_if<T>::write``：

.. code-block:: rust

   use systemc_rs::{AnalysisPort, AnalysisSubscriber, Module, Simulator, Time};

   let analysis = AnalysisPort::<u32>::new("analysis");
   let subscriber = AnalysisSubscriber::<u32>::new(|value| {
       println!("received {value} at {}", Simulator::time_stamp());
   });
   analysis.bind(&subscriber);

   let stimulus = Module::new("stimulus");
   stimulus.thread("run", &[], move || {
       analysis.write(42);
       Simulator::stop();
   });

   Simulator::run(Time::from_ns(10.0));

* ``write`` 会同步调用所有订阅者；
* 支持 ``i32`` / ``u32`` / ``i64`` / ``u64`` / ``f32`` / ``f64``；
* analysis 端口也是 SystemC 端口，必须在仿真开始前创建并绑定。

Quantum Keeper（LT 时间解耦）
-----------------------------

``tlm::QuantumKeeper`` 对应 ``tlm_utils::tlm_quantumkeeper``，用于松散时序模型中
累积本地延迟并按量子同步：

.. code-block:: rust

   use systemc_rs::tlm::QuantumKeeper;
   use systemc_rs::{Module, Simulator, Time};

   let keeper = QuantumKeeper::new();
   keeper.set_global_quantum(Time::from_ns(100.0));

   let stimulus = Module::new("stimulus");
   stimulus.thread("run", &[], move || {
       keeper.reset();
       for _ in 0..3 {
           // 执行若干 LT 事务……
           keeper.inc(Time::from_ns(10.0));
       }
       assert_eq!(keeper.local_time(), Time::from_ns(30.0));
       keeper.sync();                       // 把本地时间交还给调度器
       assert_eq!(keeper.local_time(), Time::ZERO);
       Simulator::stop();
   });

   Simulator::run(Time::from_ns(50.0));

``current_time()`` 返回本地时间对应的绝对仿真时间。

TLM 负载引用计数
----------------

``TransactionRef`` 增加 ``acquire`` / ``release`` / ``ref_count``，用于在多个
传输阶段之间共享同一负载：

.. code-block:: rust

   target.on_nb_transport_fw(|txn, phase, delay| {
       txn.acquire();                    // 持有负载，延后处理
       // ...
       txn.release();
       Sync::Accepted
   });

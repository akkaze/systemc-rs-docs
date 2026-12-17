Analysis 监控器
===============

analysis 接口适合“只观察、不响应”的组件：覆盖率收集、日志、协议检查器、
事务监视器等。

.. figure:: /_static/diagrams/tlm1_analysis_flow.svg
   :width: 100%
   :alt: analysis 端口向多个订阅者广播

   一个发布端可以把同一事务同步广播给任意数量的订阅者。

发布端与订阅端
--------------

.. code-block:: rust

   use systemc_rs::{AnalysisPort, AnalysisSubscriber};

   let analysis = AnalysisPort::<u32>::new("analysis");
   let subscriber = AnalysisSubscriber::<u32>::new(|value| {
       println!("monitor saw {value}");
   });
   analysis.bind(&subscriber);

   // 在任意进程中广播
   analysis.write(42);

与 TLM-2.0 的区别
-----------------

.. list-table::
   :header-rows: 1
   :widths: 25 37 38

   * - 特性
     - analysis
     - TLM-2.0 传输
   * - 方向
     - 发布端 → 所有订阅者
     - 发起端 ↔ 目标端
   * - 返回值
     - 无
     - 响应/同步状态
   * - 延迟
     - 不携带
     - ``delay`` 参数
   * - 典型用途
     - 监控、覆盖率、日志
     - 总线事务

多个订阅者
----------

一个 ``AnalysisPort`` 可以绑定多个订阅者；每个订阅者拥有独立闭包：

.. code-block:: rust

   let logger = AnalysisSubscriber::<u32>::new(|v| println!("log {v}"));
   let coverage = AnalysisSubscriber::<u32>::new(|v| { /* 更新覆盖率 */ });
   analysis.bind(&logger);
   analysis.bind(&coverage);

生命周期
--------

* 订阅者对象必须比发布端活得更久，通常直接放在 ``main`` 或测试函数作用域；
* 闭包中捕获的 ``Rc<RefCell<_>>`` 适合收集结果，仿真结束后再断言；
* analysis 端口属于结构，必须在仿真开始前创建并绑定。

.. code-block:: rust

   let received = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
   let subscriber = AnalysisSubscriber::<u32>::new({
       let received = received.clone();
       move |value| received.borrow_mut().push(value)
   });
   // ……运行仿真……
   assert_eq!(*received.borrow(), vec![42, 43]);

与 quantum keeper 配合
----------------------

analysis 本身不携带时间，但发布端通常运行在 LT 模型中，可以用
``QuantumKeeper`` 把多次广播与传输压在同一个量子内，减少调度切换：

.. code-block:: rust

   use systemc_rs::tlm::QuantumKeeper;

   let keeper = QuantumKeeper::new();
   keeper.set_global_quantum(Time::from_ns(100.0));

   let stimulus = Module::new("stimulus");
   stimulus.thread("run", &[], move || {
       keeper.reset();
       for value in 0..3 {
           analysis.write(value);
           keeper.inc(Time::from_ns(10.0));
       }
       keeper.sync();
       Simulator::stop();
   });
   Simulator::run(Time::from_ns(50.0));

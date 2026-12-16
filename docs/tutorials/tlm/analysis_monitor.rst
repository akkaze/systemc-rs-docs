Analysis 监控器
===============

analysis 接口适合“只观察、不响应”的组件：覆盖率收集、日志、协议检查器、
事务监视器等。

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

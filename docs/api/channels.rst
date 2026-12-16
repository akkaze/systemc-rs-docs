端口与 FIFO
===========

端口（``sc_in`` / ``sc_out`` / ``sc_inout``）
---------------------------------------------

``Port<T>`` 对应 SystemC 的三种端口方向，支持与信号绑定：

.. code-block:: rust

   use systemc_rs::{Clock, Module, Port, Signal, Simulator, Time};

   let source = Signal::<u32>::with_initial("source", 41);
   let result = Signal::<u32>::new("result");
   let clock = Clock::new("clock", Time::from_ns(10.0));

   let input = Port::<u32>::input("input");
   input.bind(&source);
   let output = Port::<u32>::output("output");
   output.bind(&result);

   let logic = Module::new("logic");
   logic.method("increment", &[clock.posedge_event()], true, move || {
       output.write(input.read() + 1);
   });

   Simulator::run(Time::from_ns(30.0));
   assert_eq!(result.read(), 42);

* ``Port::input`` / ``Port::output`` / ``Port::inout`` 对应 ``sc_in`` / ``sc_out`` /
  ``sc_inout``；
* ``bind`` 必须在第一次推进仿真之前调用；
* ``default_event()`` 返回所绑定信号的值变化事件，可用于进程敏感表；
* 端口在内部由独立的宿主模块承载，满足 SystemC “端口必须属于模块”的约束。

FIFO（``sc_fifo`` / ``tlm_fifo``）
----------------------------------

``Fifo<T>`` 提供阻塞与非阻塞读写、窥探与占用量查询，底层使用 ``tlm_fifo``，
同时覆盖 ``sc_fifo`` 与 TLM-1 语义：

.. code-block:: rust

   use systemc_rs::{wait, Fifo, Module, Simulator, Time};

   let fifo = Fifo::<u32>::new("fifo", 2);   // 容量 2，负数表示无界
   let producer = Module::new("producer");
   producer.thread("run", &[], move || {
       fifo.write(10);
       fifo.write(20);
       wait(Time::from_ns(1.0));             // 可读计数在 update 阶段刷新
       assert_eq!(fifo.num_available(), 2);
       assert_eq!(fifo.peek(), 10);
       assert_eq!(fifo.read(), 10);
       assert_eq!(fifo.nb_read(), Some(20));
       assert_eq!(fifo.nb_read(), None);
       assert!(fifo.nb_write(30));
       Simulator::stop();
   });

   Simulator::run(Time::from_ns(10.0));

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 方法
     - 语义
   * - ``read`` / ``write``
     - 阻塞读写，只能在 ``SC_THREAD`` 中调用
   * - ``nb_read`` / ``nb_write``
     - 非阻塞，返回 ``Option<T>`` / ``bool``
   * - ``peek`` / ``nb_peek``
     - 读取队首但不移除
   * - ``num_available``
     - 当前可读元素数（update 阶段刷新）
   * - ``num_free``
     - 剩余容量，无界 FIFO 返回 -1

通道与端口一样属于结构，必须在仿真开始前创建。
